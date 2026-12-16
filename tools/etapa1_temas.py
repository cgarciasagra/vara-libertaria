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


# ------------------------------------------------------------------ Prioridad 2 · Vía B referentes
RECIENTES_REF = []   # todos los videos de los canales de referentes de las últimas 72 hs (para buscar quién habló de cada tema)


def via_b():
    out = []
    for handle, quien in CANALES_REFERENTES.items():
        try:
            c = canal(handle)
            if not c:
                log("Vía B: no encontré el canal", handle); continue
            vs = subidas(c, 150)
            for v in vs:
                if v["horas"] <= 72 and v["dur"] >= 60:
                    RECIENTES_REF.append(dict(v, origen=quien))
            viejos = [v["vistas"] for v in vs if v["horas"] > 24]
            media = statistics.median(viejos) if viejos else 0
            for v in vs:
                if v["horas"] <= 48 and media and v["vistas"] >= 2 * media and v["dur"] >= 60:
                    v.update(origen=quien, media_canal=int(media), veces_media=round(v["vistas"] / media, 1))
                    out.append(v)
            log("Vía B: %s · mediana %d vistas · %d videos sobre el doble de la media" % (c["nombre"], media,
                                                                                          sum(1 for v in out if v["origen"] == quien)))
        except Exception as e:
            log("Vía B: %s sin respuesta (%s)" % (handle, str(e)[:100]))
    return sorted(out, key=lambda v: -v["veces_media"])[:25]


def termometro():
    try:
        return [v for v in subidas(canal(TERMOMETRO), 50) if v["horas"] <= 72]
    except Exception as e:
        log("Termómetro: sin datos (%s)" % e)
        return []


# ------------------------------------------------------------------ Armar la lista (Gemini)
PEDIDO = """Sos el editor de Vara Libertaria (canal argentino de humor político oficialista, pro Milei). Hoy es {hoy}.
Armá la LISTA DE TEMAS para que el dueño elija, siguiendo ESTRICTAMENTE este orden de prioridad:

PRIORIDAD 1 (absoluta): material reciente de JAVIER MILEI HABLANDO (discurso, entrevista, conferencia, acto, declaración)
en audio o video. Solo videos donde se lo ve/oye a él (no análisis de otros sobre él). Agrupá los que son del mismo evento y
elegí el mejor video de cada evento (preferí el canal oficial o el más completo).
PRIORIDAD 2 · Vía A: noticias de POLÍTICA NACIONAL que aparecen en VARIOS diarios a la vez. Agrupá titulares que hablan de
lo mismo y contá en cuántos diarios distintos aparece (más diarios = más importante).
PRIORIDAD 2 · Vía B: videos de los canales de referentes que superan claramente la media del canal (solo POLÍTICA NACIONAL;
nada de policiales sueltos, deportes, espectáculos o internacionales sin relación con Argentina).

Para cada opción decí quién es el PROTAGONISTA que va a hablar en cámara y si es Milei, referente/oficialista u opositor
(eso define cómo se arma el video).
Para CADA opción de la Vía A buscá en "Videos recientes de los canales de referentes" los que tratan ESE MISMO tema (leé
los títulos con cuidado: mismo hecho, no uno parecido). Elegí el mejor como fuente (preferí uno donde hable un referente
—Majul, Trebucq, Feinmann, Rossi, Laje, Viale, Fantino— o el protagonista del hecho entrevistado) y poné en "referentes"
TODOS los que encontraste, con canal, título corto y vistas. Si no hay ninguno, fuente "falta video" y referentes "ninguno".
Para las opciones de prioridad 1 y Vía B, en "referentes" poné si algún canal de referentes ya trató ese tema, o "ninguno".
Además, para cada opción, si el canal de referencia (Agarrá la Pala) ya hizo un video del mismo tema, poné cuál y sus vistas.

Devolvé SOLO JSON:
{{"opciones": [{{"n": <1..>, "prioridad": "1" | "2A" | "2B", "tema": "<titular corto>",
  "protagonista": "<quién habla en cámara>", "tipo": "milei" | "referente" | "oficialista" | "opositor",
  "fuente": "<url del video, o 'falta video'>", "motivo": "<por qué: evento y fecha / en N diarios: cuáles / X veces la media>",
  "referentes": "<qué referente/canal habló del tema: canal · título corto · vistas, separados por ' / '; o 'ninguno'>",
  "agarra_la_pala": "<título y vistas, o 'no lo hizo'>"}}]}}
Máximo 10 opciones, primero TODAS las de prioridad 1, después las mejores de prioridad 2.

DATOS
P1 · Videos de Milei (48 hs): {p1}
P2-A · Titulares por diario: {via_a}
P2-B · Videos de referentes sobre su media: {via_b}
Videos recientes de los canales de referentes (72 hs): {recientes}
Canal de referencia (Agarrá la Pala, 72 hs): {termo}"""


def armar_lista(p1, via_a, vb, termo):
    from vl import portadas
    from vl.comun import cfg
    corto = lambda vs, extra=(): [{k: v[k] for k in ("titulo", "canal", "url", "vistas", "horas", "dur") + tuple(extra) if k in v} for v in vs]
    txt = PEDIDO.format(hoy=dt.datetime.now().strftime("%d/%m/%Y %H:%M"),
                        p1=json.dumps(corto(p1, ("origen",)), ensure_ascii=False),
                        via_a=json.dumps({d: [t["titulo"] for t in ts] for d, ts in via_a.items()}, ensure_ascii=False),
                        via_b=json.dumps(corto(vb, ("origen", "veces_media", "media_canal")), ensure_ascii=False),
                        recientes=json.dumps([{"titulo": v["titulo"], "canal": v["origen"], "url": v["url"], "vistas": v["vistas"],
                                               "horas": v["horas"]} for v in RECIENTES_REF], ensure_ascii=False),
                        termo=json.dumps([{"titulo": v["titulo"], "vistas": v["vistas"], "horas": v["horas"]} for v in termo], ensure_ascii=False))
    for k in range(3):
        try:
            r = portadas._gemini_vision([{"text": txt}], cfg(), k)
            i = min(x for x in (r.find("{"), r.find("[")) if x >= 0)
            return json.JSONDecoder().raw_decode(r[i:])[0].get("opciones", [])
        except Exception as e:
            log("Lista: Gemini intento %d: %s" % (k + 1, str(e)[:150]))
            time.sleep(5)
    return []


def mail(opciones):
    from vl import github
    if not github.activo():
        log("Mail: sin GITHUB_TOKEN"); return None
    nombre_p = {"1": "🟢 P1 · Milei", "2A": "🔵 P2 · Diarios", "2B": "🟣 P2 · Referentes"}
    t = ["**Temas para elegir** (%s)" % dt.datetime.now().strftime("%d/%m %H:%M"), "",
         "Respondé este mail **solo con el número** del tema (por ejemplo: `3`). Hasta que respondas, no se baja ni se arma nada.", "",
         "| # | Prioridad | Tema | Protagonista | Motivo | Qué referente habló | Agarrá la Pala |", "|---|---|---|---|---|---|---|"]
    for o in opciones:
        o = {k: (str(v).replace("|", "–") if isinstance(v, str) else v) for k, v in o.items()}   # una "|" en un título rompe la tabla
        fuente = o.get("fuente") or ""
        tema = "[%s](%s)" % (o.get("tema", ""), fuente) if fuente.startswith("http") else "%s (%s)" % (o.get("tema", ""), fuente)
        t.append("| **%s** | %s | %s | %s (%s) | %s | %s | %s |" % (o.get("n"), nombre_p.get(str(o.get("prioridad")), o.get("prioridad")), tema,
                                                            o.get("protagonista", ""), o.get("tipo", ""), o.get("motivo", ""),
                                                            o.get("referentes", "ninguno"), o.get("agarra_la_pala", "")))
    t += ["", "<details><summary>Registro de la búsqueda</summary>", "", "```"] + LOG[-60:] + ["```", "</details>"]
    try:
        github._req("POST", "/repos/%s/labels" % github.repo(), json={"name": "temas", "color": "0e8a16"})
    except Exception:
        pass
    iss = github.crear_issue("🗳️ Elegí el tema (%s)" % dt.datetime.now().strftime("%d/%m %H:%M"), "\n".join(t), ["temas"])
    log("Mail: Issue #%s" % iss.get("number"))
    return iss


def main():
    if not _key():
        log("Falta YOUTUBE_API_KEY: solo se usan los diarios")
    p1 = prioridad_1() if _key() else []
    via_a = titulares()
    vb = via_b() if _key() else []
    termo = termometro() if _key() else []
    opciones = armar_lista(p1, via_a, vb, termo)
    os.makedirs(SALIDA, exist_ok=True)
    marca = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    log("Videos recientes de referentes revisados: %d" % len(RECIENTES_REF))
    json.dump({"opciones": opciones, "p1": p1, "via_a": via_a, "via_b": vb, "termometro": termo, "registro": LOG},
              open(os.path.join(SALIDA, "temas_%s.json" % marca), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not opciones:
        log("No salió ninguna opción: no se manda mail"); return
    iss = mail(opciones)
    if iss:
        json.dump({"issue": iss.get("number"), "archivo": "temas_%s.json" % marca, "opciones": opciones},
                  open(os.path.join(SALIDA, "ultima_lista.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
