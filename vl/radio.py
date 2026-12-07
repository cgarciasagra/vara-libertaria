"""
RADIO EN VIVO → CLIPS REALES, 100 % AUTOMÁTICO
==============================================
Es "grabar la pantalla", pero con la radio: en el horario de cada programa el sistema graba unos minutos de la
transmisión pública en vivo (la misma que escucha cualquiera en la web), la pasa a texto con marcas de tiempo,
la IA elige el fragmento más jugoso (7 a 25 s), lo recorta y lo deja en el catálogo de clips. Después el guionista
arma el "¿Escuchaste lo que se dijo en…?" con la respuesta irónica.

No se esquiva ningún control: si una radio corta la transmisión fuera de Argentina o pide algo, se saltea.

A quién se le atribuye: al PROGRAMA y la radio ("lo que se dijo en Alguien tiene que decirlo, Radio Mitre"),
porque en una grabación de radio hablan conductores, columnistas y entrevistados. Solo se nombra a la persona
si en el propio audio se identifica.

⚠️ Riesgo de derechos: las radios pueden reclamar. Por eso fragmentos cortos, comentario propio, crédito en pantalla.

Uso:  python -m vl.radio grabar      (graba los programas que están al aire ahora)
      python -m vl.radio prueba      (15 s de cada radio, para ver cuáles se pueden grabar desde el servidor)
"""
import os, sys, json, time, subprocess, datetime
import requests
from .comun import RAIZ, DATOS, cfg, log, slug, iso, duracion
from . import clips

# Horarios en hora argentina. dias: 0=lunes … 6=domingo. Se puede pisar todo desde config.json → "radios".
RADIOS = [
    {"id": "mitre", "radio": "Radio Mitre", "programa": "Alguien tiene que decirlo", "conductor": "Eduardo Feinmann",
     "bando": "afin", "dias": [0, 1, 2, 3, 4], "desde": "06:00", "hasta": "10:00", "buscar": "Mitre",
     "urls": ["https://playerservices.streamtheworld.com/api/livestream-redirect/AM790_56AAC.aac",
              "https://playerservices.streamtheworld.com/api/livestream-redirect/AM790_56.mp3",
              "https://buecrplb01.cienradios.com.ar/Mitre790.aac"]},
    {"id": "rivadavia", "radio": "Radio Rivadavia", "programa": "Pan y circo", "conductor": "Jonatan Viale",
     "bando": "afin", "dias": [0, 1, 2, 3, 4], "desde": "15:00", "hasta": "17:00", "buscar": "Rivadavia",
     "urls": ["https://playerservices.streamtheworld.com/api/livestream-redirect/RIVADAVIAAAC.aac",
              "https://playerservices.streamtheworld.com/api/livestream-redirect/RIVADAVIA.mp3"]},
    {"id": "radio10", "radio": "Radio 10", "programa": "la mañana de Radio 10", "conductor": "",
     "bando": "opositor", "dias": [0, 1, 2, 3, 4], "desde": "06:00", "hasta": "12:00", "buscar": "Radio 10",
     "urls": []},
    {"id": "am750", "radio": "AM 750", "programa": "la tarde de la AM 750", "conductor": "",
     "bando": "opositor", "dias": [0, 1, 2, 3, 4], "desde": "13:00", "hasta": "19:00", "buscar": "AM 750",
     "urls": ["https://playerservices.streamtheworld.com/api/livestream-redirect/AM750AAC.aac"]},
]
ESPEJOS = ["https://de1.api.radio-browser.info", "https://de2.api.radio-browser.info",
           "https://fi1.api.radio-browser.info", "https://all.api.radio-browser.info"]
TMP = os.path.join(RAIZ, "clips", "_radio_tmp")


def radios(c=None):
    c = c or cfg()
    return c.get("radios") or RADIOS


def hora_ar():
    return datetime.datetime.utcnow() - datetime.timedelta(hours=3)


def al_aire(r, t=None):
    t = t or hora_ar()
    if t.weekday() not in r.get("dias", range(7)):
        return False
    hm = t.strftime("%H:%M")
    return r["desde"] <= hm < r["hasta"]


def _directorio(nombre):
    """Busca la URL actual de la transmisión en radio-browser.info (directorio público y gratuito)."""
    for base in ESPEJOS:
        try:
            r = requests.get(base + "/json/stations/search", timeout=20,
                             params={"name": nombre, "countrycode": "AR", "hidebroken": "true",
                                     "order": "clickcount", "reverse": "true", "limit": 6},
                             headers={"User-Agent": "VaraLibertaria/1.0"})
            if r.status_code == 200:
                return [s.get("url_resolved") or s.get("url") for s in r.json() if (s.get("url_resolved") or s.get("url"))]
        except Exception:
            continue
    return []


def _grabar_url(url, seg, destino):
    """Graba 'seg' segundos de una transmisión. Devuelve True si quedó audio real."""
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-user_agent", "Mozilla/5.0", "-rw_timeout", "15000000",
                        "-i", url, "-t", str(seg), "-vn", "-ac", "1", "-ar", "16000", "-b:a", "32k", destino],
                       timeout=seg + 90, capture_output=True)
    except Exception:
        return False
    return os.path.exists(destino) and duracion(destino) >= min(seg * 0.6, seg - 5)


def grabar(r, seg):
    os.makedirs(TMP, exist_ok=True)
    destino = os.path.join(TMP, "%s-%s.mp3" % (r["id"], hora_ar().strftime("%Y%m%d-%H%M")))
    candidatas = list(r.get("urls") or []) + _directorio(r.get("buscar") or r["radio"])
    vistas = set()
    for u in candidatas:
        if u in vistas:
            continue
        vistas.add(u)
        if _grabar_url(u, seg, destino):
            return destino, u
    return None, None


def _transcribir_largo(ruta):
    """Texto con marcas de tiempo, local (sin gastar cuota de IA): [(segundo, texto)]."""
    from faster_whisper import WhisperModel
    m = WhisperModel(os.environ.get("VL_WHISPER", "base"), device="cpu", compute_type="int8")
    segs, _ = m.transcribe(ruta, language="es", vad_filter=True, beam_size=1)
    return [(s.start, s.text.strip()) for s in segs if s.text.strip()]


def procesar(r, ruta, c):
    segs = _transcribir_largo(ruta)
    if len(segs) < 8:
        log("Radio %s: casi no hay palabras (¿música o tanda?)" % r["radio"]); return None
    quien_prog = ("%s (%s)" % (r["programa"], r["conductor"])) if r.get("conductor") else r["programa"]
    meta = {"title": "%s, %s, en vivo %s" % (quien_prog, r["radio"], hora_ar().strftime("%d/%m %H:%M"))}
    fuente = {"nombre": r["radio"], "bando": r.get("bando", "afin")}
    elec = clips._elegir_fragmento(meta, fuente, segs, c)
    if elec.get("nada"):
        log("Radio %s: nada político que valga la pena en este tramo" % r["radio"]); return None
    a, b = float(elec["inicio"]), float(elec["fin"])
    # el fin se ajusta al final de la frase en la transcripción
    sig = [s for s, _ in segs if s > b]
    if sig and sig[0] - b < 6:
        b = sig[0]
    if not (5 <= b - a <= 32):
        log("Radio %s: fragmento de largo raro (%.0f s), descartado" % (r["radio"], b - a)); return None
    cid = "clip-%s-%s" % (r["id"], hora_ar().strftime("%Y%m%d-%H%M"))
    mp3 = os.path.join(clips.AUTO, cid + ".mp3")
    os.makedirs(clips.AUTO, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % max(0, a - 0.25), "-to", "%.2f" % (b + 0.5),
                    "-i", ruta, "-ac", "1", "-b:a", "96k", mp3], check=True)
    try:
        texto = clips.transcribir(mp3, c)
    except Exception:
        texto = elec.get("texto", "")
    quien = (elec.get("quien") or "").strip()      # solo si el audio mismo lo deja clarísimo
    canal = "%s, %s" % (quien_prog, r["radio"])
    ind = clips.catalogo()
    ind[cid] = {"archivo": os.path.relpath(mp3, RAIZ), "quien": quien, "canal": canal, "bando": r.get("bando", "afin"),
                "titulo": meta["title"], "url": "", "texto": texto, "tema": elec.get("tema", ""),
                "dur": round(duracion(mp3), 1), "fecha": iso(), "licencia": "radio en vivo · fragmento con comentario"}
    clips._guardar(ind)
    log("Clip de radio listo: %s → \"%s\"" % (canal, texto[:100]))
    return cid


def grabar_ahora(c=None, seg=None):
    """Graba en paralelo todas las radios al aire y deja los clips listos."""
    c = c or cfg()
    seg = seg or int(c.get("clips", {}).get("radio_seg", 720))
    activas = [r for r in radios(c) if al_aire(r)] or ([r for r in radios(c) if r["id"] == os.environ.get("VL_RADIO")])
    if not activas:
        log("Radio: ningún programa configurado está al aire ahora (%s)" % hora_ar().strftime("%a %H:%M"))
        return 0
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(len(activas)) as ex:
        res = list(ex.map(lambda r: (r, grabar(r, seg)), activas))
    n = 0
    for r, (ruta, url) in res:
        if not ruta:
            log("Radio %s: no pude grabar la transmisión desde el servidor" % r["radio"]); continue
        try:
            if procesar(r, ruta, c):
                n += 1
        except Exception as e:
            log("Radio %s: falló el procesado (%s)" % (r["radio"], str(e)[:200]))
        finally:
            try:
                os.remove(ruta)
            except Exception:
                pass
    return n


def prueba(c=None):
    c = c or cfg()
    os.makedirs(TMP, exist_ok=True)
    salida = {}
    for r in radios(c):
        ruta, url = grabar(r, 15)
        salida[r["id"]] = {"radio": r["radio"], "ok": bool(ruta), "url": url or "", "fecha": iso(),
                           "candidatas": len(set(list(r.get("urls") or []) + _directorio(r.get("buscar") or r["radio"])))}
        if ruta:
            try:
                salida[r["id"]]["muestra"] = clips.transcribir(ruta, c)[:200]
            except Exception as e:
                salida[r["id"]]["muestra"] = "(sin transcripción: %s)" % str(e)[:80]
            os.remove(ruta)
        log("Radio %s: %s" % (r["radio"], "OK " + (url or "") if ruta else "NO se pudo grabar"))
    os.makedirs(DATOS, exist_ok=True)
    json.dump(salida, open(os.path.join(DATOS, "radios_prueba.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return salida


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "grabar"
    if a == "prueba":
        prueba()
    else:
        print(grabar_ahora())
