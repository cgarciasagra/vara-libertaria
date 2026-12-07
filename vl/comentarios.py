# -*- coding: utf-8 -*-
"""
RESPUESTAS A COMENTARIOS · conversa con los que comentan (Instagram y Facebook)
==============================================================================
Cada respuesta es educada, con ironía suave, y termina con una pregunta concreta: así el que comentó
(sobre todo el que no está de acuerdo) vuelve a escribir, y cada vuelta suma comentarios y alcance.
- Prioriza los comentarios con más "me gusta" (son los que más gente ve).
- NO responde insultos, amenazas, spam ni odio: discutir con eso no suma y puede traer reportes.
- Sigue la charla como máximo 'max_por_hilo' veces por persona (después se corta, para no quedar en una pelea eterna).
- Límites por reel y por día, y pausas entre respuestas, para que Meta no lo tome como spam.
- Cada respuesta pasa por el verificador: sin insultos, sin datos inventados, corta y con pregunta.
- Modo ENSAYO (config.json → respuestas.ensayo = true): no publica nada, te muestra en un aviso de GitHub lo que habría
  respondido. Cuando te guste cómo responde, pasalo a false.
No se guarda el texto de nadie: solo los identificadores de los comentarios ya vistos.
"""
import os, re, json, time, random
from .comun import cfg, leer_estado, guardar_estado, ahora, iso, desde_iso, norm, log
from . import meta, guion, github

SISTEMA_R = """Sos quien maneja los comentarios de VARA LIBERTARIA, página argentina de humor político a favor de Javier Milei.
Respondés comentarios en castellano rioplatense (voseo), con educación, humor e ironía suave. Nunca agresivo.
Objetivo: que la persona vuelva a responder y que los demás lectores vean que la página tiene argumentos.
REGLAS:
1. Máximo 2 oraciones y 220 caracteres.
2. Ironía sobre IDEAS y políticos, nunca sobre la persona: nada de burlas por ortografía, edad, aspecto, barrio o nivel de estudio. Cero insultos.
3. Terminá con una pregunta concreta y abierta sobre el tema, que dé ganas de contestar (ej: "¿Qué medida hubieras tomado vos?").
   Nunca pidas 'comentá', 'like' o 'compartí'.
4. Solo datos que estén en la noticia que te paso. Si no tenés el dato, preguntá en vez de afirmar.
5. NO respondas (responder=false) si el comentario insulta, amenaza, es spam, es discurso de odio, o no se entiende.
6. A los que apoyan a la página: agradecé corto, con onda, y sumá una pregunta. A los neutros: invitalos a opinar.
7. Cada respuesta hecha a medida: respondé a lo que ESA persona dijo, con sus palabras y su argumento. Podés usar su nombre a veces.
   Nunca repitas arranques ni frases de las respuestas anteriores de la página (te paso las últimas).
8. Si alguien pregunta si las respuestas son automáticas, decí con naturalidad que la página se ayuda con una IA para responder.
Devolvé SOLO un JSON: [{"i": <número del comentario>, "tipo": "opositor|aliado|neutro|agresivo|spam", "responder": true|false, "respuesta": "..."}]"""

AGRESIVOS = ["te voy a", "ojala te mueras", "ojala se mueran", "hdp", "hijo de puta", "la concha", "matar", "te cago", "forro", "pelotudo", "boludo de mierda"]
OBJ = {"activo": True, "ensayo": True, "max_por_reel": 6, "max_por_dia": 30, "max_por_hilo": 2, "horas": 72, "pausa_segundos": [8, 18]}


def _apto(txt):
    t = norm(txt)
    if len(re.findall(r"[a-z]{2,}", t)) < 3:          # emojis sueltos, "jaja", una palabra: no hay de qué charlar
        return False
    if re.search(r"https?://|www\.|\bwhatsapp\b|\bganar dinero\b", t):
        return False
    return not any(a in t for a in AGRESIVOS)


def _parecida(a, b):
    pa, pb = set(re.findall(r"[a-z]{3,}", norm(a))), set(re.findall(r"[a-z]{3,}", norm(b)))
    arranque = norm(a).split()[:3] == norm(b).split()[:3]
    return arranque or (pa and pb and len(pa & pb) / min(len(pa), len(pb)) >= 0.6)


def _verificar(resp, noticia, c, ultimas=()):
    if any(_parecida(resp, u) for u in ultimas):
        return "se parece a una respuesta anterior"
    t = " " + norm(resp) + " "
    if not resp or len(resp) > 300:
        return "largo"
    if "?" not in resp:
        return "sin pregunta"
    for p in c["ia"]["palabras_prohibidas"]:
        if re.search(r"\b%s(s|es)?\b" % re.escape(norm(p)), t):
            return "palabra prohibida"
    if any(p in t for p in ("comenta", "dale like", "comparti", "seguinos")):
        return "pide interacción"
    fuente = noticia.get("titulo", "") + " " + " ".join(noticia.get("fuentes", [])) + " " + (noticia.get("_contexto") or "")
    nums = {re.sub(r"[.,]", "", n) for n in guion.NUM.findall(fuente)}
    for n in guion.NUM.findall(resp):
        if re.sub(r"[.,]", "", n) not in nums and len(n) > 1:
            return "número que no está en la noticia"
    return None


def _nombre(x):
    a = (x.get("autor") or "").strip()
    return ("@" + a) if x.get("red") == "ig" else (a.split()[0] if a else "")


def _ia(r, lote, c, ultimas=()):
    """Pide las respuestas de un lote de comentarios de un mismo reel."""
    beats = " / ".join(b["voz"] for b in r["guion"]["beats"])[:900]
    lineas = ["NOTICIA DEL REEL: " + r["noticia"]["titulo"], "LO QUE DIJO EL REEL: " + beats, ""]
    if ultimas:
        lineas += ["ÚLTIMAS RESPUESTAS DE LA PÁGINA (no repitas ni su arranque ni sus frases):"] + ["- " + u for u in ultimas[-15:]] + [""]
    lineas.append("COMENTARIOS:")
    for i, x in enumerate(lote):
        if x.get("previo"):
            lineas.append("[%d] (seguimiento, %s) La página le había respondido: \"%s\" → y contestó: \"%s\"" % (i, _nombre(x), x["previo"], x["texto"][:400]))
        else:
            lineas.append("[%d] (%s, %d me gusta) %s" % (i, _nombre(x), x.get("likes") or 0, x["texto"][:400]))
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    import requests
    for modelo in c["ia"]["modelos_gemini"]:
        url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % modelo
        body = {"systemInstruction": {"parts": [{"text": SISTEMA_R}]}, "contents": [{"role": "user", "parts": [{"text": "\n".join(lineas)}]}],
                "generationConfig": {"temperature": 0.9, "responseMimeType": "application/json"}}
        try:
            rr = requests.post(url, json=body, headers={"x-goog-api-key": key}, timeout=120)
            if rr.status_code in (400, 404, 429):
                continue
            rr.raise_for_status()
            txt = "".join(p.get("text", "") for p in rr.json()["candidates"][0]["content"]["parts"] if not p.get("thought"))
            out = json.loads(re.sub(r"^```(?:json)?|```$", "", txt.strip()).strip())
            return out if isinstance(out, list) else out.get("respuestas", [])
        except Exception as e:
            log("IA respuestas (%s): %s" % (modelo, str(e)[:150]))
    return []


def _recolectar(r, red, tok, c, est, propio):
    """Comentarios nuevos y seguimientos de un reel en una red."""
    R = {**OBJ, **c.get("respuestas", {})}
    vistos = set(est.setdefault("comentarios_vistos", []))
    hilos = est.setdefault("hilos", {})
    mid = r.get("media_id") if red == "ig" else r.get("facebook_id")
    if not mid:
        return []
    leer, respuestas = (meta.ig_comentarios, meta.ig_respuestas) if red == "ig" else (meta.fb_comentarios, meta.fb_respuestas)
    out = []
    for cm in leer(mid, tok):
        k = red + ":" + cm["id"]
        if propio(cm):
            continue
        if k in hilos:                       # ya le respondimos: ¿contestó?
            h = hilos[k]
            if h["n"] >= R["max_por_hilo"]:
                continue
            for rp in respuestas(cm["id"], tok):
                kr = red + ":" + rp["id"]
                if kr in vistos or propio(rp) or rp["autor"] != cm["autor"]:
                    continue
                if not _apto(rp["texto"]):
                    est["comentarios_vistos"].append(kr); continue
                out.append({"red": red, "id": cm["id"], "hilo": k, "visto": kr, "texto": rp["texto"], "previo": h["ultima"], "likes": 99, "autor": cm["autor"]})
            continue
        if k in vistos:
            continue
        if not _apto(cm["texto"]):
            est["comentarios_vistos"].append(k); continue
        # se marca como visto recién cuando se responde o la IA decide no responder; si la IA falla, se reintenta (hasta 3 veces)
        out.append({"red": red, "id": cm["id"], "hilo": k, "visto": k, "texto": cm["texto"], "likes": cm.get("likes") or 0, "autor": cm["autor"]})
    return out


def main():
    c, est = cfg(), leer_estado()
    R = {**OBJ, **c.get("respuestas", {})}
    if c.get("pausado") or not R["activo"]:
        log("Respuestas desactivadas."); return
    if not os.environ.get("GEMINI_API_KEY"):
        log("Sin GEMINI_API_KEY no respondo comentarios (las respuestas fijas parecen spam)."); return
    hoy = ahora().date().isoformat()
    cont = est.setdefault("respuestas_dia", {})
    if cont.get("fecha") != hoy:
        cont.update({"fecha": hoy, "n": 0})
    tok = meta.token_pagina()
    yo_ig = c.get("usuario_instagram", "").lstrip("@").lower()
    yo_fb = c["meta"].get("pagina_id", "")
    propio = lambda x: (x.get("autor", "").lower() == yo_ig) or (yo_fb and x.get("autor_id") == yo_fb)
    reels = [r for r in est["reels"].values() if r["estado"] == "publicado" and r.get("publicado")
             and (ahora() - desde_iso(r["publicado"])).total_seconds() < R["horas"] * 3600]
    # las placas también reciben comentarios: se responden igual (su "guion" es el texto de la placa)
    for x in est.get("placas", {}).values():
        if x.get("estado") == "publicado" and x.get("publicado") and (ahora() - desde_iso(x["publicado"])).total_seconds() < R["horas"] * 3600:
            pl = x.get("placa") or {}
            textos = [str(pl.get(k)) for k in ("titulo", "titular", "frase", "valor", "etiqueta", "opcion_a", "opcion_b", "pregunta") if pl.get(k)]
            textos += [str(v.get("valor", v)) if isinstance(v, dict) else str(v) for v in (pl.get("izq"), pl.get("der")) if v]
            x.setdefault("guion", {"beats": [{"voz": t.replace("*", "")} for t in textos] or [{"voz": x.get("caption", "")}]})
            reels.append(x)
    reint = est.setdefault("comentarios_reintentos", {})
    if not est.get("vistos_v2"):   # una sola vez: antes se marcaban como vistos aunque la IA fallara; se reintentan
        est["comentarios_vistos"] = [k for k in est.get("comentarios_vistos", []) if k in est.get("hilos", {})]
        est["vistos_v2"] = True

    def _cerrar(cm):   # ya se resolvió (respondido o descartado a propósito): no se vuelve a mirar
        k = cm.get("visto")
        if k and k not in est["comentarios_vistos"]:
            est["comentarios_vistos"].append(k)
        reint.pop(k, None)

    def _fallo(cm):    # la IA falló o la respuesta no pasó el verificador: se reintenta en la próxima vuelta
        k = cm.get("visto")
        if not k:
            return
        reint[k] = reint.get(k, 0) + 1
        if reint[k] >= 3:
            _cerrar(cm)
    ensayo, informe = R["ensayo"], []
    for r in sorted(reels, key=lambda x: x["publicado"], reverse=True):
        if cont["n"] >= R["max_por_dia"]:
            break
        cands = []
        for red in ("ig", "fb"):
            try:
                cands += _recolectar(r, red, tok, c, est, propio)
            except meta.ErrorMeta as e:
                log("No pude leer comentarios %s de %s: %s" % (red, r["id"], e))
        hechos = r.setdefault("respuestas", 0)
        lugar = max(0, min(R["max_por_reel"] - hechos, R["max_por_dia"] - cont["n"]))
        cands = sorted(cands, key=lambda x: -(x.get("likes") or 0))[:lugar]
        if not cands:
            continue
        ultimas = est.setdefault("ultimas_respuestas", [])
        if "_contexto" not in r["noticia"]:   # los números que dijo el propio reel también valen en la respuesta
            r["noticia"]["_contexto"] = " ".join(str(b.get("voz", "")) + " " + json.dumps({k: v for k, v in b.items() if k != "voz"}, ensure_ascii=False)
                                                 for b in (r.get("guion") or {}).get("beats", []))[:6000]
        propuestas = _ia(r, cands, c, ultimas)
        resueltos = set()
        for x in propuestas:
            i = x.get("i")
            if not isinstance(i, int) or not (0 <= i < len(cands)):
                continue
            if not x.get("responder"):
                _cerrar(cands[i]); resueltos.add(i); continue
            cm, resp = cands[i], str(x.get("respuesta", "")).strip()
            err = _verificar(resp, r["noticia"], c, ultimas)
            if err:
                log("Respuesta descartada (%s): %s" % (err, resp[:80])); continue
            ultimas.append(resp); del ultimas[:-60]
            if ensayo:
                informe.append("- **[%s · %s]** %s\n  → _%s_" % (cm["red"].upper(), x.get("tipo", "?"), cm["texto"][:200], resp))
                _cerrar(cm); resueltos.add(i); continue
            try:
                (meta.ig_responder if cm["red"] == "ig" else meta.fb_responder)(cm["id"], resp, tok)
            except meta.ErrorMeta as e:
                log("No pude responder:", e); continue
            h = est["hilos"].setdefault(cm["hilo"], {"n": 0, "reel": r["id"]})
            h.update({"n": h["n"] + 1, "ultima": resp, "t": iso()})
            r["respuestas"] = r.get("respuestas", 0) + 1
            cont["n"] += 1
            _cerrar(cm); resueltos.add(i)
            log("Respondí (%s, %s): %s" % (cm["red"], x.get("tipo"), resp))
            guardar_estado(est)
            time.sleep(random.uniform(*R["pausa_segundos"]))
        for j, cm in enumerate(cands):
            if j not in resueltos:
                _fallo(cm)
    est["comentarios_vistos"] = est.get("comentarios_vistos", [])[-6000:]
    for k in list(reint):
        if k in est["comentarios_vistos"]:
            reint.pop(k, None)
    for x in est.get("placas", {}).values():
        x.pop("guion", None)
    for r in est["reels"].values():
        (r.get("noticia") or {}).pop("_contexto", None)
    guardar_estado(est)
    if ensayo and informe:
        github.avisar_o_sumar("🧪 Ensayo de respuestas a comentarios",
                              "Esto es lo que **habría respondido** (no se publicó nada). Si te gusta, poné `\"ensayo\": false` en config.json → respuestas.\n\n"
                              + "\n".join(informe))
        log("Ensayo: %d respuestas propuestas (no se publicó nada)" % len(informe))


if __name__ == "__main__":
    main()
