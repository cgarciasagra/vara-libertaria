# -*- coding: utf-8 -*-
"""
ETAPA 1 · DETECCIÓN DE TEMAS (hoja de ruta del dueño, 16/12/2026: datos/sala/hoja_de_ruta.md). Corre sola en GitHub Actions.

Orden estricto de prioridad:
  PRIORIDAD 1 · Material reciente de Javier Milei (audio o video: discursos, entrevistas, conferencias, actos; 48 hs).
  PRIORIDAD 2 (si no hay material nuevo de Milei, y además como alternativa):
     Vía A · Radar de diarios: titulares de política nacional de Clarín, La Nación, Infobae, Página/12 y Perfil;
             cuántos diarios coinciden en la misma noticia.
     Vía B · Radar de referentes: videos de las últimas 48 hs de los canales de los referentes que superan claramente
             la media del canal (solo política nacional).

16/12 v2 (dueño aprobó): lo que manda es la DEMANDA en YouTube (vistas por hora), que haya CLIP de alguien hablando y que
tengamos ÁNGULO. Se suma la Vía C (opositores: frases contradecibles) y el radar de demanda (los videos políticos que más
rápido juntan vistas en Argentina). Los diarios quedan como confirmación. Máximo 5 opciones, cada una con el ángulo de Vara.

FRENO OBLIGATORIO: este programa SOLO manda la lista por mail (Issue con la etiqueta "temas"). No baja, no guiona, no hace
portadas ni monta nada. Recién cuando el dueño responde con el número sigue el resto (otras etapas).
"""
import datetime as dt, json, os, re, statistics, sys, time
import xml.etree.ElementTree as ET

import requests

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, RAIZ)
SALIDA = os.path.join(RAIZ, "datos", "temas")
YT = "https://www.googleapis.com/youtube/v3/"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36"}
AHORA = dt.datetime.now(dt.timezone.utc)
LOG = []

# Canales oficiales / de los referentes (handle de YouTube → a quién representa)
CANAL_MILEI = "@OPRArg"                      # Oficina del Presidente
CANALES_REFERENTES = {
    "@lanacion": "LN+ (Majul, Trebucq)",
    "@A24com": "A24 (Feinmann, Rossi, Laje)",
    "@todonoticias": "TN (Viale)",
    "@NeuraMedia": "Neura (Fantino)",
}
# Vía C · opositores (handle → nombre para buscarlo si el @ no existe)
CANALES_OPOSITORES = {
    "@c5n": "C5N",
    "@pagina12": "Página/12",
}
# (16/12: @Argentina12, @CFKArgentina y @Kicillofok apuntaban a canales equivocados; a los opositores se los encuentra por búsqueda)
# Radar de demanda: búsquedas de videos políticos que más vistas juntan en Argentina (36 hs)
BUSQUEDAS_DEMANDA = ["Milei", "Caputo economía", "Kicillof", "Cristina Kirchner", "kirchnerismo", "peronismo", "Grabois",
                     "Carlos Bianco", "Mayra Mendoza", "Massa"]
TERMOMETRO = "@AgarraLaPala"                 # canal de referencia: si ya lo hizo y con cuántas vistas
DIARIOS = {
    "Clarín": ["https://www.clarin.com/rss/politica/"],
    "La Nación": ["https://www.lanacion.com.ar/arc/outboundfeeds/rss/category/politica/"],
    "Infobae": ["https://www.infobae.com/arc/outboundfeeds/rss/category/politica/", "https://www.infobae.com/feeds/rss/politica/"],
    "Página/12": ["https://www.pagina12.com.ar/rss/secciones/el-pais/notas", "https://www.pagina12.com.ar/rss/portada"],
    "Perfil": ["https://www.perfil.com/feed/politica", "https://www.perfil.com/feed"],
}


def log(*a):
    s = " ".join(str(x) for x in a)
    LOG.append(s)
    print(s, flush=True)


# ------------------------------------------------------------------ YouTube (API oficial)
def _key():
    return (os.environ.get("YOUTUBE_API_KEY") or "").strip()


def yt(recurso, **params):
    params["key"] = _key()
    r = requests.get(YT + recurso, params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def canal(handle):
    j = yt("channels", part="id,contentDetails,snippet", forHandle=handle)
    it = (j.get("items") or [None])[0]
    if not it:
        j = yt("search", part="snippet", type="channel", q=handle.lstrip("@"), maxResults=1)
        cid = (j.get("items") or [{}])[0].get("snippet", {}).get("channelId")
        if not cid:
            return None
        it = yt("channels", part="id,contentDetails,snippet", id=cid)["items"][0]
    return {"id": it["id"], "uploads": it["contentDetails"]["relatedPlaylists"]["uploads"], "nombre": it["snippet"]["title"]}


def duracion_s(iso):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return sum(int(x or 0) * f for x, f in zip(m.groups(), (3600, 60, 1))) if m else 0


def videos(ids):
    out = []
    for k in range(0, len(ids), 50):
        j = yt("videos", part="snippet,statistics,contentDetails", id=",".join(ids[k:k + 50]))
        for it in j.get("items", []):
            pub = dt.datetime.fromisoformat(it["snippet"]["publishedAt"].replace("Z", "+00:00"))
            out.append({"id": it["id"], "url": "https://www.youtube.com/watch?v=" + it["id"], "titulo": it["snippet"]["title"],
                        "canal": it["snippet"]["channelTitle"], "vistas": int(it["statistics"].get("viewCount", 0)),
                        "horas": round((AHORA - pub).total_seconds() / 3600, 1), "dur": duracion_s(it.get("contentDetails", {}).get("duration") or "PT0S")})
    return out


def subidas(c, n=50):
    ids, tok = [], None
    while len(ids) < n:
        j = yt("playlistItems", part="contentDetails", playlistId=c["uploads"], maxResults=min(50, n - len(ids)),
               **({"pageToken": tok} if tok else {}))
        ids += [it["contentDetails"]["videoId"] for it in j.get("items", [])]
        tok = j.get("nextPageToken")
        if not tok:
            break
    return videos(ids)


# ------------------------------------------------------------------ Prioridad 1 · Milei
def prioridad_1():
    cand = []
    try:
        c = canal(CANAL_MILEI)
        for v in subidas(c, 15):
            if v["horas"] <= 48:
                v["origen"] = "Oficina del Presidente (canal oficial)"
                cand.append(v)
    except Exception as e:
        log("P1: canal oficial sin respuesta:", e)
    try:
        desde = (AHORA - dt.timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%SZ")
        j = yt("search", part="snippet", q="Javier Milei discurso OR entrevista OR conferencia", type="video", order="viewCount",
               publishedAfter=desde, regionCode="AR", relevanceLanguage="es", maxResults=25)
        ids = [it["id"]["videoId"] for it in j.get("items", []) if it.get("id", {}).get("videoId")]
        for v in videos(ids):
            if v["id"] not in {x["id"] for x in cand}:
                v["origen"] = "búsqueda en YouTube (48 hs)"
                cand.append(v)
    except Exception as e:
        log("P1: búsqueda sin respuesta:", e)
    log("P1: %d videos candidatos de Milei" % len(cand))
    return cand


# ------------------------------------------------------------------ Prioridad 2 · Vía A diarios
def titulares():
    out = {}
    for diario, urls in DIARIOS.items():
        for u in urls:
            try:
                r = requests.get(u, headers=UA, timeout=25)
                r.raise_for_status()
                raiz = ET.fromstring(r.content)
                items = []
                for it in raiz.iter("item"):
                    t = (it.findtext("title") or "").strip()
                    if t:
                        items.append({"titulo": t, "link": (it.findtext("link") or "").strip()})
                if items:
                    out[diario] = items[:40]
                    break
            except Exception as e:
                log("Vía A: %s sin RSS en %s (%s)" % (diario, u, str(e)[:80]))
    log("Vía A: titulares de %d diarios" % len(out))
    return out



# ------------------------------------------------------------------ Ritmo de un canal (vistas por hora vs. lo normal)
RECIENTES_REF = []   # videos de referentes de las últimas 72 hs (quién habló de cada tema)
RECIENTES_OPO = []   # videos de opositores de las últimas 48 hs (frases para desarmar)


def escanear(canales, etiqueta, guardar, horas_guardar):
    """Videos de las últimas 36 hs que juntan vistas por hora claramente más rápido que lo normal del canal."""
    out = []
    for handle, quien in canales.items():
        try:
            c = canal(handle)
            if not c:
                log("%s: no encontré el canal %s" % (etiqueta, handle)); continue
            vs = [v for v in subidas(c, 150) if v["dur"] >= 60]          # dur 0 = vivo en curso: no cuenta
            for v in vs:
                if v["horas"] <= horas_guardar:
                    guardar.append(dict(v, origen=quien))
            viejos = [v["vistas"] / min(v["horas"], 48.0) for v in vs if v["horas"] > 24]
            normal = statistics.median(viejos) if viejos else 0           # vistas por hora de un video típico del canal      # vistas por hora de un video típico en sus 2 primeros días
            n = 0
            for v in vs:
                if v["horas"] <= 36 and normal:
                    vph = v["vistas"] / max(v["horas"], 2.0)
                    if vph >= 2 * normal:
                        v.update(origen=quien, vistas_hora=int(vph), veces_ritmo=round(vph / normal, 1)); out.append(v); n += 1
            log("%s: %s (%s) · ritmo normal %d vistas/h · %d videos que vuelan" % (etiqueta, c["nombre"], handle, normal, n))
        except Exception as e:
            log("%s: %s sin respuesta (%s)" % (etiqueta, handle, str(e)[:100]))
    return sorted(out, key=lambda v: -v["veces_ritmo"])[:25]


def demanda():
    """Los videos políticos de Argentina que más rápido juntan vistas (de cualquier canal): es lo que la gente quiere ver."""
    desde = (AHORA - dt.timedelta(hours=36)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids = []
    for q in BUSQUEDAS_DEMANDA:
        try:
            j = yt("search", part="snippet", q=q, type="video", order="viewCount", publishedAfter=desde,
                   regionCode="AR", relevanceLanguage="es", maxResults=15)
            ids += [it["id"]["videoId"] for it in j.get("items", []) if it.get("id", {}).get("videoId")]
        except Exception as e:
            log("Demanda: búsqueda '%s' sin respuesta (%s)" % (q, str(e)[:80]))
    vs = [v for v in videos(list(dict.fromkeys(ids))) if v["dur"] >= 60]
    for v in vs:
        v["vistas_hora"] = int(v["vistas"] / max(v["horas"], 2.0))
    vs.sort(key=lambda v: -v["vistas_hora"])
    log("Demanda: %d videos políticos de 36 hs" % len(vs))
    return vs[:30]


def termometro():
    try:
        return [v for v in subidas(canal(TERMOMETRO), 50) if v["horas"] <= 72]
    except Exception as e:
        log("Termómetro: sin datos (%s)" % e)
        return []


def nuestro_canal():
    """Qué nos funcionó a nosotros: últimos videos del canal con sus vistas (públicas)."""
    try:
        cid = json.load(open(os.path.join(RAIZ, "config.json"), encoding="utf-8")).get("youtube", {}).get("canal_id") or ""
    except Exception:
        cid = ""
    cid = cid or "UC0H9CVJ8AjLQ1AiAsl4iXSA"
    try:
        it = yt("channels", part="contentDetails,snippet", id=cid)["items"][0]
        vs = subidas({"uploads": it["contentDetails"]["relatedPlaylists"]["uploads"]}, 50)
        log("Nuestro canal: %s · %d videos" % (it["snippet"]["title"], len(vs)))
        return vs
    except Exception as e:
        log("Nuestro canal: sin datos (%s)" % str(e)[:80])
        return []


# ------------------------------------------------------------------ Armar la lista (Gemini)
PEDIDO = """Sos el editor de Vara Libertaria (canal argentino de humor político oficialista, pro Milei: chicana + datos
verificables contra el kirchnerismo). Hoy es {hoy}. Armá la LISTA DE TEMAS para que el dueño elija. MÁXIMO 5 OPCIONES.

SON VIDEOS LARGOS (horizontales, para monetizar), NO reels: el protagonista habla en cámara, nosotros comentamos/apoyamos/
refutamos cada cosa que dice, vuelve a hablar, y así hasta el final. Por eso el clip ideal es LARGO y con MUCHO del
protagonista hablando: discurso completo, entrevista, editorial, conferencia, programa (5 minutos o más; mejor 10-60).
Un recorte de 1 minuto sirve poco: si existe la versión completa del mismo hecho, elegí la completa ("dur" en segundos).

Un tema sirve SOLO si cumple las tres cosas:
 1. DEMANDA: hay hambre en YouTube ahora (videos del tema juntando vistas por hora rápido, sobre todo en el radar de demanda
    y en canales parecidos al nuestro). Que salga en varios diarios es confirmación, no razón suficiente.
 2. CLIP: hay un video concreto donde HABLA el protagonista (Milei, un referente, un oficialista o un opositor) que vamos a
    mostrar en cámara. Sin clip, el tema NO va en la lista.
 3. ÁNGULO: tenemos algo propio para decir. El mejor material es un OPOSITOR diciendo algo contradecible (lo que dijo vs.
    lo que hizo / los datos). Para Milei o un referente: apoyar su punto y sumar el dato que nadie dio.
 Ventana: solo cosas de las últimas 36 hs. Nada de policiales sueltos, espectáculos, deportes ni temas porteños chicos.

Orden (hoja de ruta del dueño): PRIORIDAD 1 = Milei hablando (discurso, entrevista, conferencia, acto); va primero si hay.
Después PRIORIDAD 2 ordenada por demanda: "2C" opositor contradecible, "2B" referente que vuela, "2A" noticia de diarios con
clip de un referente. Agrupá videos del mismo hecho y elegí el mejor clip (el protagonista hablando, completo, del canal
original). Si Agarrá la Pala ya lo hizo y le fue bien, el tema está PROBADO: igual puede ir si tenemos otro ángulo; decilo.

ÁNGULO EN UNA LÍNEA: "dijo: <frase o postura del protagonista, según el título del clip> · dato: <qué dato verificable lo
contradice o lo refuerza> · remate: <chicana corta>". El dato es una PROPUESTA: si no estás seguro de un número escribí
"(a verificar)"; nunca lo inventes. PROHIBIDO poner un número que no esté en los DATOS de abajo sin "(a verificar)".
Nada de nombres de víctimas ni de menores. "demanda": explicá en palabras dónde vuela (canales, diarios); los números de
vistas los pone el sistema, no los escribas vos.

Devolvé SOLO JSON:
{{"opciones": [{{"n": <1..5>, "prioridad": "1" | "2C" | "2B" | "2A", "tema": "<titular corto>",
  "protagonista": "<quién habla en cámara>", "tipo": "milei" | "referente" | "oficialista" | "opositor",
  "fuente": "<url del clip>", "angulo": "<dijo · dato · remate>",
  "demanda": "<por qué ahora: vistas/hora, en qué canales vuela, en cuántos diarios>",
  "referentes": "<qué referente habló: canal · título corto · vistas, separados por ' / '; o 'ninguno'>",
  "agarra_la_pala": "<título y vistas, o 'no lo hizo'>"}}]}}

DATOS
P1 · Videos de Milei (48 hs): {p1}
Radar de demanda (videos políticos de Argentina, 36 hs, por vistas/hora): {demanda}
Opositores que vuelan (36 hs, veces su ritmo normal): {opo}
Todos los videos recientes de opositores (48 hs): {opo_todos}
Referentes que vuelan (36 hs): {ref}
Todos los videos recientes de referentes (72 hs): {ref_todos}
Titulares por diario (confirmación): {via_a}
Agarrá la Pala (72 hs): {termo}
Nuestro canal, últimos videos con vistas (qué nos funcionó; dale más peso a temas parecidos a los que anduvieron): {nuestro}"""


def armar_lista(d):
    from vl import portadas
    from vl.comun import cfg
    c = lambda vs, extra=(): json.dumps([{k: v[k] for k in ("titulo", "canal", "origen", "url", "vistas", "horas", "dur") + tuple(extra) if k in v}
                                         for v in vs], ensure_ascii=False)
    txt = PEDIDO.format(hoy=dt.datetime.now().strftime("%d/%m/%Y %H:%M"), p1=c(d["p1"]), demanda=c(d["demanda"], ("vistas_hora",)),
                        opo=c(d["opo"], ("vistas_hora", "veces_ritmo")), opo_todos=c(RECIENTES_OPO),
                        ref=c(d["ref"], ("vistas_hora", "veces_ritmo")), ref_todos=c(RECIENTES_REF),
                        via_a=json.dumps({k: [t["titulo"] for t in ts] for k, ts in d["via_a"].items()}, ensure_ascii=False),
                        termo=json.dumps([{"titulo": v["titulo"], "vistas": v["vistas"], "horas": v["horas"]} for v in d["termo"]], ensure_ascii=False),
                        nuestro=json.dumps([{"titulo": v["titulo"], "vistas": v["vistas"]} for v in d["nuestro"]], ensure_ascii=False))
    for k in range(3):
        try:
            r = portadas._gemini_vision([{"text": txt}], cfg(), k)
            i = min(x for x in (r.find("{"), r.find("[")) if x >= 0)
            ops = json.JSONDecoder().raw_decode(r[i:])[0].get("opciones", [])
            return [controlar(o, txt) for o in ops if str(o.get("fuente", "")).startswith("http")][:5]
        except Exception as e:
            log("Lista: Gemini intento %d: %s" % (k + 1, str(e)[:150]))
            time.sleep(5)
    return []


TODOS = {}   # id de video → datos reales (para poner los números del clip desde el sistema, no desde Gemini)


def controlar(o, txt):
    """Números reales del clip desde YouTube y marca de 'a verificar' en cualquier número que Gemini no sacó de los datos."""
    m = re.search(r"v=([\w-]{11})", o.get("fuente", ""))
    v = TODOS.get(m.group(1)) if m else None
    if not v and m:
        try:
            v = (videos([m.group(1)]) or [None])[0]
        except Exception:
            v = None
    if v:
        o["clip"] = "%s · dura %d:%02d · %s vistas en %s hs (%s por hora)" % (v["canal"], v["dur"] // 60, v["dur"] % 60,
                                                               format(v["vistas"], ",").replace(",", "."),
                                                               int(v["horas"]), format(int(v["vistas"] / max(v["horas"], 2.0)), ",").replace(",", "."))
    norm = lambda n: re.sub(r"\D", "", n).lstrip("0")
    limpio = {norm(n) for n in re.findall(r"\d[\d.,]*\d|\d", txt)}   # números que SÍ están en los datos
    for campo in ("angulo", "demanda"):
        val = o.get(campo, "")
        dudosos = [n.strip(".,") for n in re.findall(r"\d[\d.,]*", val) if len(norm(n)) >= 2 and norm(n) not in limpio]
        if campo == "demanda" and dudosos:
            frases = re.split(r"(?<=[.;])\s+", val)
            val = " ".join(f for f in frases if not any(n in f for n in dudosos)).strip() or "ver números del clip"
        elif dudosos and "verificar" not in val:
            val += " ⚠️ (números a verificar: %s)" % ", ".join(dudosos)
        o[campo] = val
    return o


def mail(opciones):
    from vl import github
    if not github.activo():
        log("Mail: sin GITHUB_TOKEN"); return None
    nombre_p = {"1": "🟢 Milei", "2C": "🔴 Opositor", "2B": "🟣 Referente", "2A": "🔵 Diarios"}
    t = ["**Temas para elegir** (%s)" % dt.datetime.now().strftime("%d/%m %H:%M"), "",
         "Respondé este mail **solo con el número** del tema (por ejemplo: `3`). Hasta que respondas, no se baja ni se arma nada.", ""]
    for o in opciones:
        o = {k: (v.replace("|", "–") if isinstance(v, str) else v) for k, v in o.items()}
        t += ["### %s · %s · [%s](%s)" % (o.get("n"), nombre_p.get(str(o.get("prioridad")), o.get("prioridad")), o.get("tema", ""), o.get("fuente", "")),
              "- **Protagonista:** %s (%s)" % (o.get("protagonista", ""), o.get("tipo", "")),
              "- **Clip:** %s" % o.get("clip", "sin datos"),
              "- **Ángulo Vara:** %s" % o.get("angulo", ""),
              "- **Por qué ahora:** %s" % o.get("demanda", ""),
              "- **Referentes:** %s" % o.get("referentes", "ninguno"),
              "- **Agarrá la Pala:** %s" % o.get("agarra_la_pala", ""), ""]
    t += ["<details><summary>Registro de la búsqueda</summary>", "", "```"] + LOG[-60:] + ["```", "</details>"]
    try:
        github._req("POST", "/repos/%s/labels" % github.repo(), json={"name": "temas", "color": "0e8a16"})
    except Exception:
        pass
    iss = github.crear_issue("🗳️ Elegí el tema (%s)" % dt.datetime.now().strftime("%d/%m %H:%M"), "\n".join(t), ["temas"])
    log("Mail: Issue #%s" % iss.get("number"))
    return iss


def main():
    hay = bool(_key())
    if not hay:
        log("Falta YOUTUBE_API_KEY: no hay clips, no se puede armar la lista")
    d = {"p1": prioridad_1() if hay else [], "demanda": demanda() if hay else [],
         "opo": escanear(CANALES_OPOSITORES, "Vía C", RECIENTES_OPO, 48) if hay else [],
         "ref": escanear(CANALES_REFERENTES, "Vía B", RECIENTES_REF, 72) if hay else [],
         "via_a": titulares(), "termo": termometro() if hay else [], "nuestro": nuestro_canal() if hay else []}
    for grupo in (d["p1"], d["demanda"], d["opo"], d["ref"], RECIENTES_OPO, RECIENTES_REF):
        for v in grupo:
            TODOS.setdefault(v["id"], v)
    log("Revisados: %d de referentes · %d de opositores" % (len(RECIENTES_REF), len(RECIENTES_OPO)))
    opciones = armar_lista(d)
    os.makedirs(SALIDA, exist_ok=True)
    marca = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    json.dump(dict(d, opciones=opciones, registro=LOG), open(os.path.join(SALIDA, "temas_%s.json" % marca), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    if not opciones:
        log("No salió ninguna opción: no se manda mail"); return
    iss = mail(opciones)
    if iss:
        json.dump({"issue": iss.get("number"), "archivo": "temas_%s.json" % marca, "opciones": opciones},
                  open(os.path.join(SALIDA, "ultima_lista.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
