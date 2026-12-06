# -*- coding: utf-8 -*-
"""
GUIONISTA · convierte la noticia en un guion irónico, picante y verificable
==========================================================================
1. El aprendizaje elige el TONO, el TIPO DE GANCHO, el CIERRE y la DURACIÓN que más rinden (y sigue probando otros).
2. Gemini (gratis) recibe las mejores noticias del radar, elige la más jugosa y escribe el guion en JSON,
   con ejemplos reales de los ganchos que mejor y peor funcionaron en la página y los motivos de tus descartes:
   así cada día escribe mejor.
3. VERIFICADOR antes de aceptar el guion:
   - todo número, porcentaje o monto tiene que estar en la noticia (nada inventado),
   - toda frase entre comillas tiene que estar en la noticia (nada de citas falsas),
   - nada de insultos ni palabras prohibidas (config.json → ia.palabras_prohibidas),
   - largo acorde a la duración.
   Si falla, se lo devuelve a la IA con el error (hasta 3 veces). Si no hay IA o falla todo, usa plantillas.
"""
import os, re, json, random, requests
from .comun import cfg, norm, log
from . import aprender

TONOS = {
    "ironia_seca": "ironía seca y elegante, tipo humorista de stand-up que no se ríe de su propio chiste",
    "burla_exagerada": "burla exagerada y teatral, dramatizando la reacción del kirchnerismo como si fuera una telenovela",
    "dato_frio": "datos fríos primero y una sola frase irónica letal al final de cada bloque",
    "relato_suspenso": "relato con suspenso, como un tráiler de película, con giros y remate irónico",
}
GANCHOS = {
    "pregunta_incomoda": "una pregunta incómoda dirigida a los peronistas o kirchneristas",
    "dato_shock": "el dato más fuerte de la noticia, dicho de golpe en la primera frase",
    "mientras_tanto": "un contraste 'Mientras X..., Y...' que deje en evidencia la contradicción",
    "te_acordas": "un '¿Te acordás cuando decían que...?' contrastado con lo que pasó hoy (solo si la noticia lo permite)",
    "spoiler": "un spoiler del final: 'Esto no le va a gustar a ...' o 'Spoiler: ...'",
}
CIERRES = {
    "pregunta_directa": "una pregunta abierta que obligue a opinar (sin decir 'comentá')",
    "eleccion_binaria": "dos opciones opuestas para que elijan bando, por ejemplo '¿X o Y?'",
    "desafio_dato": "un desafío: 'Si tenés un dato que diga lo contrario, te leo'",
}
DUR_PALABRAS = {"corto": (45, 75), "medio": (80, 120), "largo": (150, 200), "extendido": (230, 300)}
VISUALES = ["titular", "dato", "comparacion", "ironia", "lista"]

SISTEMA = """Sos el guionista de VARA LIBERTARIA, una página argentina de humor político a favor del gobierno de Javier Milei y de las ideas de la libertad.
Escribís reels verticales en castellano rioplatense (voseo), con ironía filosa contra el kirchnerismo, el peronismo, los sindicalistas y "la casta".
Tu objetivo: que los que piensan distinto no puedan evitar responder en los comentarios, y que los libertarios lo compartan.

REGLAS QUE NUNCA SE ROMPEN (si se rompen, el reel se descarta):
1. SOLO hechos que estén en las noticias que te paso. Cero datos, cifras, fechas, nombres o hechos inventados. Si un número no está en la noticia, no lo uses.
2. Nada de citas textuales entre comillas salvo que la frase esté LITERAL en la noticia. Nunca pongas palabras en boca de una persona real.
3. La burla es contra ideas, políticos y dirigentes públicos: JAMÁS contra gente común, pobres, trabajadores, por su aspecto, origen, religión, género o barrio. Nada de insultos ni groserías: la ironía pega más que el insulto.
4. Nada de amenazas, violencia ni pedidos de acosar a nadie.
5. No pidas 'comentá', 'dale like', 'compartí' ni 'etiquetá' (Meta castiga eso). La pregunta final tiene que dar ganas de opinar por sí sola.
6. Frases cortas, para decirse en voz alta. Números escritos como se leen en la noticia (ej: "2,1%" o "300 mil").
"""

FORMATO = """Devolvé SOLO un JSON con esta forma:
{
 "elegida": <número de la noticia elegida>,
 "gancho_pantalla": "<3 a 7 palabras, MAYÚSCULAS permitidas, lo que se ve gigante en el primer segundo>",
 "beats": [
   {"visual": "gancho", "voz": "<primera frase: el gancho, máximo 14 palabras>"},
   {"visual": "titular", "voz": "<qué pasó, contado claro>", "titular": "<la noticia en 6 a 12 palabras>"},
   {"visual": "dato", "voz": "...", "valor": "<el número tal cual está en la noticia>", "etiqueta": "<qué es, 2 a 5 palabras>", "direccion": "sube|baja|igual"},
   {"visual": "comparacion", "voz": "...", "izq": {"titulo": "...", "valor": "..."}, "der": {"titulo": "...", "valor": "..."}},
   {"visual": "ironia", "voz": "<el remate irónico>", "pantalla": "<4 a 9 palabras>", "sello": "<1 a 2 palabras tipo sello: 'CHAN', 'SORPRESA', 'MOTOSIERRA'>"},
   {"visual": "lista", "voz": "...", "items": ["<3 a 5 palabras>", "...", "..."]},
   {"visual": "pregunta", "voz": "<la pregunta final>", "pantalla": "<la pregunta en 4 a 10 palabras>"}
 ],
 "caption": "<texto de la publicación: 2 a 4 líneas con emojis, termina con la pregunta. Sin hashtags>",
 "hashtags": ["#...", "... máximo 5, específicos de la noticia"],
 "titulo_youtube": "<título para YouTube Shorts, máximo 80 caracteres>",
 "foto_que_falta": "<persona y gesto (o lugar) cuya foto le hubiera sumado a ESTE video y no está en IMÁGENES DISPONIBLES, ej. 'Adorni riéndose'. Vacío si no hace falta>"
}
Si hay IMÁGENES DISPONIBLES, podés agregar "imagen": "<nombre>" a cualquier bloque (exactamente como figura en la lista).
Usá entre 4 y 8 beats (hasta 12 si la duración pide más de 200 palabras; en ese caso desarrollá contexto, antecedentes y un segundo remate, sin relleno). El primero siempre 'gancho' y el último siempre 'pregunta'. 'dato' y 'comparacion' solo si la noticia trae los números.
La última frase tiene que poder conectar con la primera (así la gente lo mira dos veces)."""


# ---------------------------------------------------------------------------
# VERIFICADOR
# ---------------------------------------------------------------------------
NUM = re.compile(r"\d+(?:[.,]\d+)*")


def _numeros(t):
    return [n for n in NUM.findall(t or "")]


def _num_norm(n):
    return re.sub(r"[.,]", "", n)


def textos_del_guion(g):
    out = [g.get("gancho_pantalla", "")]
    for b in g.get("beats", []):
        for k in ("voz", "pantalla", "titular", "valor", "etiqueta", "sello"):
            out.append(str(b.get(k, "") or ""))
        for k in ("izq", "der"):
            if isinstance(b.get(k), dict):
                out += [str(b[k].get("titulo", "")), str(b[k].get("valor", ""))]
        out += [str(x) for x in b.get("items", []) or []]
    return out


def verificar(g, noticia, dur_tipo, c):
    """Devuelve lista de problemas (vacía = guion aprobado)."""
    prob = []
    beats = g.get("beats") or []
    if len(beats) < 3:
        return ["El guion necesita al menos 3 beats."]
    if beats[0].get("visual") != "gancho":
        prob.append("El primer beat tiene que ser 'gancho'.")
    if beats[-1].get("visual") != "pregunta":
        prob.append("El último beat tiene que ser 'pregunta'.")
    fuente = " ".join([noticia["titulo"], noticia.get("resumen", "")] + noticia.get("otros_titulos", []))
    nums_fuente = {_num_norm(n) for n in _numeros(fuente)}
    textos = textos_del_guion(g)
    todo = " ".join(textos)
    for m in NUM.finditer(todo):
        n = m.group(0)
        suelto = len(n) == 1 and not todo[m.end():m.end() + 2].strip().startswith("%")
        if _num_norm(n) not in nums_fuente and not suelto:   # 0-9 sueltos se permiten ("3 cosas", "1 de cada 2")
            prob.append("El número '%s' no está en la noticia: sacalo o usá uno que esté." % n)
    for cita in re.findall(r"[\"“«]([^\"”»]{8,})[\"”»]", todo):
        if norm(cita) not in norm(fuente):
            prob.append("La cita \"%s\" no está literal en la noticia: no uses comillas." % cita[:60])
    t = " " + norm(todo) + " "
    for p in c["ia"]["palabras_prohibidas"]:
        if re.search(r"\b%s(s|es)?\b" % re.escape(norm(p)), t):
            prob.append("Palabra prohibida: '%s'." % p)
    for p in ("comenta", "comentame", "dale like", "compartilo", "comparti ", "etiqueta a", "segui la pagina", "seguinos"):
        if p in t:
            prob.append("No pidas '%s' (Meta baja el alcance de eso)." % p)
    palabras = sum(len(str(b.get("voz", "")).split()) for b in beats)
    lo, hi = DUR_PALABRAS[dur_tipo]
    if palabras < lo * 0.75 or palabras > hi * 1.15:
        prob.append("La voz tiene %d palabras y para un reel '%s' tienen que ser entre %d y %d." % (palabras, dur_tipo, lo, hi))
    for b in beats:
        if not str(b.get("voz", "")).strip():
            prob.append("Hay un beat sin 'voz'.")
        if b.get("visual") not in VISUALES + ["gancho", "pregunta"]:
            b["visual"] = "ironia"
        if b.get("visual") == "dato" and not b.get("valor"):
            b["visual"] = "ironia"
        if b.get("visual") == "comparacion" and not (isinstance(b.get("izq"), dict) and isinstance(b.get("der"), dict)):
            b["visual"] = "ironia"
        if b.get("visual") == "lista" and not b.get("items"):
            b["visual"] = "ironia"
    return sorted(set(prob), key=prob.index)


# ---------------------------------------------------------------------------
# IA (Gemini, gratis)
# ---------------------------------------------------------------------------
def _gemini(prompt, c, sistema=None):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("sin GEMINI_API_KEY")
    errores = []
    for modelo in c["ia"]["modelos_gemini"]:
      for vuelta in range(2):   # si el modelo está saturado (503/500) se reintenta una vez
        url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % modelo
        body = {"systemInstruction": {"parts": [{"text": sistema or SISTEMA}]},
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": c["ia"].get("temperatura", 0.9), "responseMimeType": "application/json"}}
        try:
            r = requests.post(url, json=body, headers={"x-goog-api-key": key}, timeout=120)
            if r.status_code in (404, 400) and "model" in r.text.lower():
                errores.append("%s no existe" % modelo); break
            if r.status_code == 429:
                errores.append("%s: cupo gratis agotado" % modelo); break
            if r.status_code in (500, 502, 503) and vuelta == 0:
                errores.append("%s: saturado (%d), reintento" % (modelo, r.status_code))
                import time; time.sleep(20); continue
            r.raise_for_status()
            partes = r.json()["candidates"][0]["content"]["parts"]
            txt = "".join(p.get("text", "") for p in partes if not p.get("thought"))
            txt = re.sub(r"^```(?:json)?|```$", "", txt.strip()).strip()
            return json.loads(txt), modelo
        except Exception as e:
            errores.append("%s: %s" % (modelo, str(e)[:160])); break
    raise RuntimeError(" | ".join(errores) or "Gemini no respondió")


def _aprendido_para_prompt(est):
    pub = [r for r in est["reels"].values() if r.get("estado") == "publicado" and r.get("puntaje") is not None and r.get("guion")]
    pub.sort(key=lambda r: -r["puntaje"])
    lin = []
    if len(pub) >= 4:
        lin.append("GANCHOS QUE MEJOR FUNCIONARON EN LA PÁGINA (imitá la energía, no el texto):")
        lin += ['- "%s" (puntaje %.2f, %s comentarios)' % (r["guion"]["beats"][0]["voz"], r["puntaje"],
                (r.get("metricas_72h") or r.get("metricas_24h") or {}).get("comments", "?")) for r in pub[:5]]
        lin.append("GANCHOS QUE PEOR FUNCIONARON (evitá ese estilo):")
        lin += ['- "%s" (puntaje %.2f)' % (r["guion"]["beats"][0]["voz"], r["puntaje"]) for r in pub[-3:]]
    desc = [r for r in est["reels"].values() if r.get("estado") == "descartado" and r.get("motivo_descarte")]
    if desc:
        lin.append("EL DUEÑO DE LA PÁGINA RECHAZÓ ESTOS GUIONES (tenelo en cuenta):")
        for r in desc[-6:]:
            lin.append('- "%s" → motivo: %s' % ((r.get("guion") or {}).get("beats", [{}])[0].get("voz", "?"), r["motivo_descarte"][:150]))
    return "\n".join(lin)


def _prompt(cands, elec, est, problemas=None, previo=None):
    lo, hi = DUR_PALABRAS[elec["duracion"]]
    partes = ["NOTICIAS DE HOY (elegí la que más debate va a generar y que mejor deje parado al gobierno o peor parado al kirchnerismo):"]
    for i, n in enumerate(cands):
        partes.append("[%d] %s · %s (%d diarios) · tema: %s\n    Bajada: %s\n    Otros títulos: %s" % (
            i, n["titulo"], ", ".join(n["fuentes"][:4]), len(n["fuentes"]), n["tema"], n.get("resumen") or "-", " | ".join(n.get("otros_titulos", [])) or "-"))
    partes += ["",
               "ESTILO PARA ESTE REEL (lo eligió el sistema según lo que viene funcionando):",
               "- Tono: " + TONOS[elec["tono"]],
               "- Gancho: " + GANCHOS[elec["gancho"]],
               "- Cierre: " + CIERRES[elec["cierre"]],
               "- Duración: entre %d y %d palabras de voz en total." % (lo, hi), ""]
    if elec.get("imagenes") == "con":
        from . import imagenes
        bl = imagenes.para_el_guion(imagenes.catalogo())
        if bl:
            partes += [bl, ""]
    from . import termometro
    tm = termometro.para_el_guion()
    if tm:
        partes += [tm, ""]
    ap = _aprendido_para_prompt(est)
    if ap:
        partes += [ap, ""]
    partes.append(FORMATO)
    if problemas:
        partes += ["", "TU GUION ANTERIOR FUE RECHAZADO POR EL VERIFICADOR. Corregí esto y devolvé el JSON completo:"] + ["- " + p for p in problemas]
        partes += ["Guion anterior:", json.dumps(previo, ensure_ascii=False)[:4000]]
    return "\n".join(partes)


# ---------------------------------------------------------------------------
# PLANTILLAS (si no hay IA)
# ---------------------------------------------------------------------------
REMATES = {
    "economia": ["Y en algún lugar, un economista K está recalculando su pronóstico de hiperinflación. Por décima vez.",
                 "Los que decían que esto era imposible hoy están muy callados.",
                 "Spoiler: no hizo falta emitir un solo peso para esto."],
    "kirchnerismo": ["Veinte años explicándonos cómo se hacía. Y mirá.",
                     "Lo raro no es la noticia. Lo raro es que todavía les sorprenda.",
                     "La memoria es selectiva, pero los archivos no."],
    "gremios": ["Paran para defender a los trabajadores. Los trabajadores, mientras tanto, quieren trabajar.",
                "Curioso: los mismos dirigentes desde hace treinta años.",
                "Nunca un paro por la inflación del 200%. Qué casualidad."],
    "estado": ["Si cerrás algo y nadie lo extraña, quizás no hacía falta.",
               "Motosierra, capítulo nuevo. Y la casta, nerviosa.",
               "Cada peso que no gasta el Estado es un peso que no te sacan a vos."],
    "seguridad": ["Orden. Una palabra que a algunos todavía les da alergia.",
                  "Protocolo cumplido. Lloriqueo también."],
    "politica": ["La casta tiene miedo. Y se nota.",
                 "Mientras unos gobiernan, otros hacen comunicados.",
                 "Y pensar que hace poco nadie daba dos pesos por esto."],
}
GANCHOS_PLANTILLA = {
    "pregunta_incomoda": "¿Alguien le avisa al kirchnerismo de esto?",
    "dato_shock": "Ojo con esta noticia, porque a más de uno le va a doler.",
    "mientras_tanto": "Mientras unos lloran, otros trabajan. Mirá esto.",
    "te_acordas": "¿Te acordás cuando decían que esto no iba a pasar?",
    "spoiler": "Spoiler: esto no le va a gustar a la casta.",
}
PREGUNTAS = {
    "pregunta_directa": ("¿Vos qué pensás? ¿Vamos bien o vamos mal?", "¿VAMOS BIEN O VAMOS MAL?"),
    "eleccion_binaria": ("Motosierra o volver al pasado. ¿Vos de qué lado estás?", "¿MOTOSIERRA O PASADO?"),
    "desafio_dato": ("Si tenés un dato que diga lo contrario, te leo.", "¿TENÉS UN DATO MEJOR?"),
}


def plantilla(n, elec):
    remates = REMATES.get(n["tema"], REMATES["politica"])
    voz_p, pant_p = PREGUNTAS[elec["cierre"]]
    beats = [{"visual": "gancho", "voz": GANCHOS_PLANTILLA[elec["gancho"]]},
             {"visual": "titular", "voz": "%s. Lo publicó %s." % (n["titulo"].rstrip("."), n["fuente"]), "titular": n["titulo"]}]
    if len(n["fuentes"]) > 1:
        beats.append({"visual": "lista", "voz": "Y no lo dice un solo diario: lo levantaron %d medios." % min(9, len(n["fuentes"])),
                      "items": n["fuentes"][:3]})
    beats.append({"visual": "ironia", "voz": random.choice(remates), "pantalla": "MIENTRAS TANTO…", "sello": "CHAN"})
    beats.append({"visual": "pregunta", "voz": voz_p, "pantalla": pant_p})
    return {"elegida": 0, "gancho_pantalla": GANCHOS_PLANTILLA[elec["gancho"]].upper()[:48], "beats": beats,
            "caption": "%s 👀\n\n%s\n\n%s 👇" % (n["titulo"], random.choice(remates), voz_p), "hashtags": [],
            "titulo_youtube": n["titulo"][:80], "_plantilla": True}


# ---------------------------------------------------------------------------
def elegir_estilo(est, c, forzar=None):
    durs = list(c["video"]["duraciones"])
    for k, v in c["video"].get("ventaja_inicial", {}).items():   # ventaja de arranque (una sola vez)
        b = aprender._brazo(est, "duracion", k)
        if not b.get("sembrado"):
            b["ok"] += v; b["sembrado"] = True
    e = {"tono": aprender.elegir(est, "tono", list(TONOS)),
         "gancho": aprender.elegir(est, "gancho_tipo", list(GANCHOS)),
         "cierre": aprender.elegir(est, "cierre", list(CIERRES)),
         "duracion": aprender.elegir(est, "duracion", durs)}
    e.update(forzar or {})
    return e


class SinIA(RuntimeError):
    pass


def escribir(est, cands, elec, c=None, permitir_plantilla=True):
    """Devuelve (guion, noticia, info). Si no hay IA: plantilla, o SinIA si no se permite (en producción
    un reel de plantilla rinde poco: es mejor esperar al próximo turno)."""
    c = c or cfg()
    if not cands:
        raise RuntimeError("No hay noticias candidatas (¿corrió el radar?)")
    problemas, previo = None, None
    for intento in range(3):
        try:
            g, modelo = _gemini(_prompt(cands, elec, est, problemas, previo), c)
        except RuntimeError as e:
            if not permitir_plantilla:
                raise SinIA(str(e))
            log("IA no disponible (%s): uso plantilla" % e)
            break
        idx = g.get("elegida", 0)
        n = cands[idx] if isinstance(idx, int) and 0 <= idx < len(cands) else cands[0]
        problemas = verificar(g, n, elec["duracion"], c)
        from . import imagenes
        imagenes.validar(g, imagenes.catalogo() if elec.get("imagenes") == "con" else {})
        if not problemas:
            log("Guion aprobado por el verificador (%s, intento %d)" % (modelo, intento + 1))
            try:
                from . import fotos
                fotos.registrar_pedido(est, g.get("foto_que_falta"))
            except Exception as e:
                log("Pedido de foto no registrado:", e)
            return g, n, {"motor": modelo, "intentos": intento + 1}
        log("Verificador rechazó el guion (intento %d): %s" % (intento + 1, "; ".join(problemas[:4])))
        previo = g
    if not permitir_plantilla:
        raise SinIA("el verificador rechazó los 3 guiones de la IA")
    n = cands[0]
    g = plantilla(n, elec)
    pr = [p for p in verificar(g, n, elec["duracion"], c) if "palabras" not in p]
    if pr:
        log("Aviso plantilla:", pr)
    return g, n, {"motor": "plantilla", "intentos": 0}
