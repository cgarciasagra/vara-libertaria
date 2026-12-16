# -*- coding: utf-8 -*-
"""
CIRCUITO "REFERENTES" (formato del 16/12/2026, ver datos/sala/formato_referentes.md). Corre solo en GitHub Actions:

  pedido (datos/referentes/pedido.json: url + referente + tema)
   → 1 bajar la nota (mejor calidad) y transcribirla con Whisper (tiempo por palabra)
   → 2 mapa: planos por cambio de cámara; Gemini mira un cuadro por plano con la foto del referente
        (¿está en cámara? ¿solo? caja de su cara) y con la transcripción decide quién habla en cada tramo
   → 3 guion de los tramos nuestros (Gemini, reglas del formato) + voz Fenrir por bloque, sin la ráfaga final
   → 4 montaje (montar.py): referente ponchado por su cara o en recuadro; tramos nuestros con planos en movimiento
   → 5 portada (receta del 14-15/12 que aprobó el dueño)
   → 6 control automático de cuadros (Gemini) y mail (Issue) con video, portada y chequeos

Uso: python tools/montaje_referente/circuito.py [datos/referentes/pedido.json]
"""
import base64, glob, json, math, os, random, re, subprocess, sys, time, wave

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, RAIZ)
sys.path.insert(0, AQUI)
import montar          # noqa: E402
import karaoke         # noqa: E402

TRABAJO = os.environ.get("VL_REFERENTE_TMP", os.path.join(RAIZ, "datos", "pruebas", "referente"))
FOTOS = os.path.join(RAIZ, "fotos", "referentes")
TOPE_TRAMO, TOPE_TOTAL = 14, 30        # segundos del conductor: por tramo y en total (él no puede pasar el ~45% del video)
LOG = []


def log(*a):
    s = " ".join(str(x) for x in a)
    LOG.append(s)
    print(s, flush=True)


def sh(cmd, timeout=1800):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if r.returncode:
        raise RuntimeError(" ".join(cmd)[:200] + "\n" + (r.stderr or r.stdout)[-1500:])
    return r.stdout


def dur(f):
    return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).strip())


def cfg():
    from vl.comun import cfg as _c
    return _c()


def gemini(partes, salto=0):
    from vl import portadas
    return portadas._gemini_vision(partes, cfg(), salto)


def gemini_json(partes, salto=0, intentos=2):
    err = None
    for k in range(intentos):
        try:
            txt = gemini(partes, salto + k)
            i = min([x for x in (txt.find("{"), txt.find("[")) if x >= 0])
            return json.JSONDecoder().raw_decode(txt[i:])[0]
        except Exception as e:
            err = e
            log("Gemini (intento %d): %s" % (k + 1, str(e)[:200]))
    raise RuntimeError("Gemini no devolvió JSON: %s" % err)


def img_parte(ruta):
    return {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(open(ruta, "rb").read()).decode()}}


def es_broll(p):
    """Planos del programa que pueden ir de imagen en NUESTROS tramos: fotos, lugares, gráficos o videos sin gente de estudio.
    Nunca el conductor ni panelistas."""
    if p.get("referente"):
        return False
    d = (p.get("describe") or "").lower()
    if any(x in d for x in ("estudio", "panel", "conductor", "periodista", "mesa")):
        return False
    t = p.get("tipo")
    return t in ("foto", "exterior", "grafico") or (t == "video" and int(p.get("personas") or 0) == 0)


def nombre_lindo(slug):
    return " ".join(w.capitalize() for w in slug.split("-"))


# ------------------------------------------------------------------ 1. bajar y transcribir
class EsperandoNotebook(Exception):
    pass


def bajar(url, carpeta, desde=None, hasta=None, fuente_repo=None):
    """La nota la baja la NOTEBOOK (YouTube frena a GitHub): queda en la rama 'fuentes'. Si el pedido todavía no la
    tiene, se intenta una vez desde acá; si YouTube pide verificación, no se esquiva: se espera a la notebook."""
    os.makedirs(carpeta, exist_ok=True)
    destino = os.path.join(carpeta, "fuente.mp4")
    if os.path.exists(destino):
        return destino
    if fuente_repo:
        sh(["git", "fetch", "--depth", "1", "origin", "+refs/heads/fuentes:refs/remotes/origin/fuentes"], 1800)
        with open(destino, "wb") as f:
            f.write(subprocess.run(["git", "show", "origin/fuentes:" + fuente_repo], capture_output=True, check=True).stdout)
        log("Nota traída de la rama fuentes (la bajó la notebook): %s (%.0f s)" % (fuente_repo, dur(destino)))
        return destino
    args = [sys.executable, "-m", "yt_dlp", "--no-warnings", "-f", "bv*[height<=1080]+ba/b", "--merge-output-format", "mp4",
            "-o", os.path.join(carpeta, "fuente.%(ext)s"), url]
    if desde is not None and hasta is not None:
        args[5:5] = ["--download-sections", "*%s-%s" % (desde, hasta), "--force-keyframes-at-cuts"]
    try:
        sh(args, 1500)
    except RuntimeError as e:
        if "not a bot" in str(e) or "Sign in" in str(e):
            raise EsperandoNotebook("YouTube no deja bajar desde GitHub: la nota la baja la notebook (bajador_referentes.py)")
        raise
    if not os.path.exists(destino):
        raise RuntimeError("no se pudo bajar %s" % url)
    log("Bajada: %s (%.0f s)" % (url, dur(destino)))
    return destino


def transcribir(fuente, carpeta):
    destino = os.path.join(carpeta, "palabras.json")
    if os.path.exists(destino):
        return json.load(open(destino, encoding="utf-8"))
    import numpy as np
    from faster_whisper import WhisperModel
    modelo = WhisperModel(os.environ.get("VL_WHISPER_REFERENTE", "small"), device="cpu", compute_type="int8")
    crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", fuente, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                           capture_output=True, check=True, stdin=subprocess.DEVNULL).stdout
    segs, _ = modelo.transcribe(np.frombuffer(crudo, dtype=np.float32), language="es", word_timestamps=True,
                                beam_size=2, vad_filter=True)
    pal = [[w.word.strip(), round(float(w.start), 2), round(float(w.end), 2)] for s in segs for w in (s.words or []) if w.word.strip()]
    json.dump(pal, open(destino, "w", encoding="utf-8"), ensure_ascii=False)
    log("Transcripción: %d palabras" % len(pal))
    return pal


def frases(pal, pausa=0.45, maxp=30):
    """Agrupa palabras en frases por pausas o puntuación: [{i, a, b, texto}]."""
    out, cur = [], []
    for k, (w, a, b) in enumerate(pal):
        if cur and (a - cur[-1][2] > pausa or len(cur) >= maxp):
            out.append(cur); cur = []
        cur.append((w, a, b))
        if re.search(r"[.?!]$", w) and len(cur) >= 4:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return [{"i": i, "a": f[0][1], "b": f[-1][2], "texto": " ".join(w for w, _, _ in f)} for i, f in enumerate(out)]


# ------------------------------------------------------------------ 2. mapa de la nota
def planos(fuente, carpeta, total):
    """Cambios de cámara (ffmpeg scene) → planos; los largos se parten cada 5 s para volver a mirar."""
    salida = subprocess.run(["ffmpeg", "-v", "info", "-i", fuente, "-an", "-vf", "select='gt(scene,0.14)',showinfo", "-f", "null", "-"],
                            capture_output=True, text=True).stderr
    cortes = sorted(set(round(float(x), 2) for x in re.findall(r"pts_time:([\d.]+)", salida)))
    bordes = [0.0] + [c for c in cortes if 0.4 < c < total - 0.4] + [total]
    pl = []
    for a, b in zip(bordes, bordes[1:]):
        if b - a < 0.35:
            continue
        n = max(1, int(math.ceil((b - a) / 5.0)))
        for k in range(n):
            pa, pb = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            pl.append({"a": round(pa, 2), "b": round(pb, 2), "corte": k == 0})
    os.makedirs(os.path.join(carpeta, "planos"), exist_ok=True)
    for i, p in enumerate(pl):
        p["i"] = i
        p["cuadro"] = os.path.join(carpeta, "planos", "p%03d.jpg" % i)
        if not os.path.exists(p["cuadro"]):
            sh(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % ((p["a"] + p["b"]) / 2), "-i", fuente, "-frames:v", "1",
                "-vf", "scale=640:-2", "-q:v", "4", p["cuadro"]])
    log("Planos: %d (cortes de cámara: %d)" % (len(pl), len(cortes)))
    return pl


PEDIDO_PLANOS = """La primera imagen es la foto de referencia de {nombre}, periodista argentino que conduce el programa.
Después vienen cuadros de un programa de TV numerados. Para CADA cuadro devolvé un objeto JSON:
{{"i": <número>, "referente": true si {nombre} está en cámara (compará con la foto: cara, pelo, edad; OJO: hay panelistas
parecidos, por ejemplo otros pelados o canosos; si dudás, false), "solo": true si es la única persona visible,
"caja": [ymin, xmin, ymax, xmax] de la CARA de {nombre} en escala 0-1000 (null si no está),
"personas": cantidad de personas visibles,
"sujeto": [ymin, xmin, ymax, xmax] 0-1000 de lo principal del cuadro (la cara de la persona protagonista, o el objeto/lugar),
evitando zócalos, textos y gráficos del canal, "tipo": "estudio" (gente en el estudio) | "foto" (foto o placa de una persona) |
"exterior" (calle, lugar, objetos) | "grafico" (texto, gráfico) | "video" (otro video, móvil, conferencia),
"describe": "<6-10 palabras de lo que se ve, sin interpretar>"}}
Devolvé SOLO una lista JSON con un objeto por cuadro."""


def etiquetar(pl, referente):
    nombre = nombre_lindo(referente)
    foto = glob.glob(os.path.join(FOTOS, referente + ".*"))
    if not foto:
        raise RuntimeError("falta la foto de referencia fotos/referentes/%s.jpg" % referente)
    for k in range(0, len(pl), 10):
        lote = pl[k:k + 10]
        partes = [img_parte(foto[0]), {"text": "Foto de referencia: %s" % nombre}]
        for p in lote:
            partes += [{"text": "Cuadro %d" % p["i"]}, img_parte(p["cuadro"])]
        partes.append({"text": PEDIDO_PLANOS.format(nombre=nombre)})
        try:
            res = gemini_json(partes)
        except Exception as e:
            log("Mapa: lote %d sin respuesta (%s); se marca como no-referente" % (k, str(e)[:120]))
            res = []
        por_i = {int(x.get("i", -1)): x for x in res if isinstance(x, dict)}
        for p in lote:
            x = por_i.get(p["i"], {})
            p.update(referente=bool(x.get("referente")), solo=bool(x.get("solo")), caja=x.get("caja"),
                     personas=int(x.get("personas") or 0), tipo=x.get("tipo") or "estudio", describe=x.get("describe") or "",
                     sujeto=x.get("sujeto"))
        time.sleep(2)
    n = sum(1 for p in pl if p["referente"])
    log("Mapa: %s en cámara en %d de %d planos" % (nombre, n, len(pl)))
    for p in pl:
        log("  plano %5.1f-%5.1f ref=%-5s solo=%-5s n=%d %-8s caja=%s | %s" % (p["a"], p["b"], p["referente"], p["solo"],
                                                                           p["personas"], p["tipo"], p.get("caja"), p["describe"][:60]))
    return pl


PEDIDO_TRAMOS = """Sos editor de Vara Libertaria. Formato: se ve y se oye SOLO a {nombre} (el conductor) cuando dice algo largo e
importante; todo lo demás (panelistas, invitados, clips, móviles) lo contamos nosotros con voz en off.

Abajo: (A) la transcripción en frases numeradas con tiempos; cada frase dice si {nombre} está EN CÁMARA mientras se
dice (CAM=sí / CAM=no / CAM=con otros), (B) los planos con quién está en cámara.
Tarea: elegí los TRAMOS DE {nombre_mayus} que van en el video. Reglas:
- Solo frases que dice {nombre}. Usá el contenido para saber quién habla: el que hace preguntas, presenta, da el pase
  ("¿no, Cris?", "¿Me explicás, Damián?") suele ser el conductor; quien responde o es nombrado justo antes es otro.
  Un clip de un político (audio de otro lugar) NUNCA es {nombre}.
- SOLO podés elegir frases marcadas CAM=sí o CAM=con otros, y consecutivas. Las CAM=no NUNCA (ahí habla un clip,
  un audio, un móvil u otra persona). Con CAM=con otros, fijate por el contenido que la diga {nombre} y no el de al lado.
- Cada tramo: entre 5 y 20 segundos, empieza y termina en frase completa. Entre 2 y 5 tramos en total.
- Sumados no pueden pasar el 45% de la nota.
- Elegí lo más fuerte, gracioso o importante. Nada de pases técnicos ("poneme a…", "en unos minutos lo vamos a escuchar").
Además resumí, en orden, lo que pasa ENTRE esos tramos (lo que vamos a contar nosotros): quién habla y qué dice, con
los datos concretos (cifras, nombres, lugares) tal como se dijeron.

Devolvé SOLO JSON:
{{"tema": "<de qué trata la nota, 1 línea>",
 "tramos": [{{"desde_frase": <i>, "hasta_frase": <i>, "por_que": "<breve>"}}],
 "huecos": [{{"antes_del_tramo": <0..n, n = después del último>, "quien": "<nombre y rol si se dijo>",
             "resumen": "<qué se dijo, con los datos>", "desde": <seg>, "hasta": <seg>}}],
 "personas": [{{"nombre": "<persona nombrada>", "rol": "<cargo tal como se dijo en la nota, o vacío>"}}]}}

(A) FRASES
{frases}

(B) PLANOS
{planos}"""


def tramos(fr, pl, referente, total):
    nombre = nombre_lindo(referente)
    def cam(f):
        d = max(0.01, f["b"] - f["a"])
        solo = sum(max(0, min(f["b"], p["b"]) - max(f["a"], p["a"])) for p in pl if p["referente"] and p["personas"] <= 1)
        con = sum(max(0, min(f["b"], p["b"]) - max(f["a"], p["a"])) for p in pl if p["referente"] and p["personas"] > 1)
        return "sí" if solo / d >= 0.6 else ("con otros" if (solo + con) / d >= 0.6 else "no")
    for f in fr:
        f["cam"] = cam(f)
    tx = "\n".join("%d [%.1f-%.1f] CAM=%s · %s" % (f["i"], f["a"], f["b"], f["cam"], f["texto"]) for f in fr)
    tp = "\n".join("[%.1f-%.1f] referente=%s solo=%s personas=%d tipo=%s · %s" % (p["a"], p["b"], p["referente"], p["solo"],
                                                                                p["personas"], p["tipo"], p["describe"]) for p in pl)
    pedido_txt = PEDIDO_TRAMOS.format(nombre=nombre, nombre_mayus=nombre.upper(), frases=tx, planos=tp)
    for intento in range(3):
        r = gemini_json([{"text": pedido_txt}], salto=intento)
        elegidos = elegir_tramos(r, fr, pl, nombre, total)
        if len(elegidos) >= 2 or not any(f.get("cam") != "no" for f in fr):
            break
        log("Mapa: quedaron %d tramos válidos; se vuelve a pedir (intento %d)" % (len(elegidos), intento + 2))
        pedido_txt += ("\n\nOJO: la vez anterior elegiste tramos inválidos (muy cortos o con frases CAM=no). Elegí AL MENOS 2 "
                       "tramos de 5 a 20 segundos, solo con frases CAM=sí o CAM=con otros.")
    r["tramos"] = elegidos
    r["frases"] = fr
    log("Tramos propuestos de %s: %s" % (nombre, ", ".join("%.1f-%.1f" % (t["desde"], t["hasta"]) for t in elegidos)))
    return r


def elegir_tramos(r, fr, pl, nombre, total):
    elegidos = []
    for t in r.get("tramos", []):
        a, b = int(t["desde_frase"]), int(t["hasta_frase"])
        if not (0 <= a <= b < len(fr)):
            continue
        while a <= b and fr[a].get("cam") == "no":
            a += 1
        while b >= a and fr[b].get("cam") == "no":
            b -= 1
        if a > b or any(f.get("cam") == "no" for f in fr[a:b + 1]):
            log("Mapa: descarto tramo de frases %s-%s (tiene frases sin %s en cámara)" % (t["desde_frase"], t["hasta_frase"], nombre))
            continue
        ta, tb = fr[a]["a"] - 0.08, fr[b]["b"] + 0.15
        # filtro grueso con los planos (la verificación fina, cuadro por cuadro, es verificar_tramos)
        en_cam = sum(max(0, min(tb, p["b"]) - max(ta, p["a"])) for p in pl if p["referente"])
        if en_cam < 0.45 * (tb - ta):
            log("Mapa: descarto tramo %.1f-%.1f (%s no está en cámara: %.0f%%)" % (ta, tb, nombre, 100 * en_cam / (tb - ta)))
            continue
        if tb - ta > TOPE_TRAMO:
            log("Mapa: tramo %.1f-%.1f muy largo, se corta en %d s en frase completa" % (ta, tb, TOPE_TRAMO))
            while b > a and fr[b]["b"] - fr[a]["a"] > TOPE_TRAMO:
                b -= 1
            tb = fr[b]["b"] + 0.15
        if tb - ta < 4.5:
            log("Mapa: descarto tramo %.1f-%.1f (muy corto)" % (ta, tb)); continue
        if any(not (tb <= e["desde"] or ta >= e["hasta"]) for e in elegidos):
            continue
        elegidos.append({"desde": round(max(0, ta), 2), "hasta": round(min(total, tb), 2),
                         "texto": " ".join(f["texto"] for f in fr[a:b + 1]), "por_que": t.get("por_que", "")})
    elegidos.sort(key=lambda t: t["desde"])
    tot = sum(t["hasta"] - t["desde"] for t in elegidos)
    while len(elegidos) > 1 and (tot > 0.5 * total or tot > TOPE_TOTAL):
        mas = max(elegidos, key=lambda t: t["hasta"] - t["desde"])
        elegidos.remove(mas); tot -= mas["hasta"] - mas["desde"]
    return elegidos


PEDIDO_VERIFICAR = """La primera imagen es la foto de referencia de {nombre}. Después vienen cuadros numerados de un programa.
Para CADA cuadro: ¿se ve a {nombre} (compará cara, pelo y edad; hay panelistas parecidos: si dudás, false)?
Devolvé SOLO una lista JSON: [{{"i": <n>, "referente": true|false, "caja": [ymin, xmin, ymax, xmax] de SU cara en escala 0-1000 o null,
"otros": cantidad de otras personas visibles}}]"""


def verificar_tramos(info, fuente, referente, carpeta, pl=()):
    """Mira 3 cuadros DENTRO de cada tramo elegido: si el referente no está en todos, el tramo se recorta o se descarta.
    Las cajas de esos cuadros dan el recorte exacto de su cara (más preciso que el del plano)."""
    foto = glob.glob(os.path.join(FOTOS, referente + ".*"))[0]
    cuadros = []
    for k, t in enumerate(info["tramos"]):
        n = max(3, int((t["hasta"] - t["desde"]) / 2.0) + 1)
        for j in range(n):
            q = 0.06 + 0.88 * j / max(1, n - 1)
            tt = t["desde"] + (t["hasta"] - t["desde"]) * q
            f = os.path.join(carpeta, "ver_%02d_%02d.jpg" % (k, j))
            sh(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % tt, "-i", fuente, "-frames:v", "1", "-vf", "scale=640:-2", "-q:v", "4", f])
            cuadros.append((len(cuadros), k, tt, f))
    res = {}
    for j in range(0, len(cuadros), 12):
        lote = cuadros[j:j + 12]
        partes = [img_parte(foto)] + sum([[{"text": "Cuadro %d" % n}, img_parte(f)] for n, _, _, f in lote], [])
        partes.append({"text": PEDIDO_VERIFICAR.format(nombre=nombre_lindo(referente))})
        try:
            for x in gemini_json(partes, salto=1):
                res[int(x.get("i", -1))] = x
        except Exception as e:
            log("Verificación: sin respuesta (%s); se confía en el mapa" % str(e)[:120])
    nuevos = []
    for k, t in enumerate(info["tramos"]):
        vs = [(tt, res.get(n)) for n, kk, tt, _ in cuadros if kk == k]
        if all(v is None for _, v in vs):
            nuevos.append(t); continue
        # se lo ve si Gemini lo reconoce en ese cuadro O el mapa de planos dice que está (un cuadro suelto puede fallar);
        # solo se recortan los BORDES (transiciones), nunca el medio del tramo
        def en_mapa(tt):
            return any(p["a"] <= tt < p["b"] and p["referente"] for p in pl)
        marcas = [(tt, bool(v and v.get("referente")) or en_mapa(tt)) for tt, v in vs]
        while marcas and not marcas[0][1]:
            marcas.pop(0)
        while marcas and not marcas[-1][1]:
            marcas.pop()
        if len(marcas) < 2:
            log("Verificación: descarto el tramo %.1f-%.1f (no se lo ve)" % (t["desde"], t["hasta"])); continue
        paso = (t["hasta"] - t["desde"]) / max(1, len(vs))
        va, vb = marcas[0][0] - paso * 0.6, marcas[-1][0] + paso * 0.6
        fr = info.get("frases", [])
        dentro = [f for f in fr if f["a"] >= max(t["desde"], va) - 0.5 and f["b"] <= min(t["hasta"], vb) + 0.5]
        if not dentro or dentro[-1]["b"] - dentro[0]["a"] < 4.5:
            log("Verificación: descarto el tramo %.1f-%.1f (se lo ve muy poco)" % (t["desde"], t["hasta"])); continue
        if dentro[0]["a"] - 0.08 > t["desde"] + 0.3 or dentro[-1]["b"] + 0.15 < t["hasta"] - 0.3:
            log("Verificación: tramo %.1f-%.1f recortado a %.1f-%.1f (donde se lo ve)" % (t["desde"], t["hasta"], dentro[0]["a"], dentro[-1]["b"]))
            t["desde"], t["hasta"] = round(dentro[0]["a"] - 0.08, 2), round(dentro[-1]["b"] + 0.15, 2)
            t["texto"] = " ".join(f["texto"] for f in dentro)
        si = [(tt, v) for tt, v in vs if v and v.get("referente") and t["desde"] - 0.5 <= tt <= t["hasta"] + 0.5]
        t["cajas"] = [[round(tt, 2), v.get("caja"), int(v.get("otros") or 0)] for tt, v in si if v.get("caja")]
        nuevos.append(t)
    info["tramos"] = nuevos
    log("Tramos verificados: %s" % ", ".join("%.1f-%.1f" % (t["desde"], t["hasta"]) for t in nuevos))
    return info


PEDIDO_VOZ = """El primer audio es una muestra de la voz de {nombre}. Después vienen audios numerados de un programa de TV.
Para CADA audio: ¿habla {nombre} (la MISMA voz de la muestra: timbre, tono, forma de hablar)? Si se oyen dos personas y la
que más habla no es {nombre}, es false. Devolvé SOLO una lista JSON: [{{"i": <n>, "misma_voz": true|false}}]"""


def audio_parte(fuente, a, b, destino):
    sh(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % a, "-t", "%.2f" % max(0.5, b - a), "-i", fuente, "-vn", "-ac", "1",
        "-ar", "16000", "-b:a", "48k", destino])
    return {"inlineData": {"mimeType": "audio/mp3", "data": base64.b64encode(open(destino, "rb").read()).decode()}}


def verificar_voz(info, fuente, referente, carpeta):
    """Quién HABLA (no solo quién se ve): Gemini escucha cada frase del tramo y la compara con una muestra de la voz del
    conductor tomada de una frase suya solo en cámara. El tramo se corta en la primera frase que no es él."""
    fr = info.get("frases", [])
    solos = [f for f in fr if f.get("cam") == "sí" and 3.0 <= f["b"] - f["a"] <= 12 and
             any(t["desde"] - 0.3 <= f["a"] and f["b"] <= t["hasta"] + 0.3 for t in info["tramos"])]
    if not solos or not info["tramos"]:
        log("Voz: sin muestra del conductor; se sigue sin verificar la voz"); return info
    ref = max(solos, key=lambda f: f["b"] - f["a"])
    partes = [audio_parte(fuente, ref["a"], min(ref["b"], ref["a"] + 8), os.path.join(carpeta, "voz_ref.mp3")),
              {"text": "Muestra de la voz de %s" % nombre_lindo(referente)}]
    dentro = {}
    for k, t in enumerate(info["tramos"]):
        for f in fr:
            if f["a"] >= t["desde"] - 0.3 and f["b"] <= t["hasta"] + 0.3:
                dentro.setdefault(k, []).append(f)
                partes += [{"text": "Audio %d" % f["i"]},
                           audio_parte(fuente, f["a"], min(f["b"], f["a"] + 10), os.path.join(carpeta, "voz_%03d.mp3" % f["i"]))]
    partes.append({"text": PEDIDO_VOZ.format(nombre=nombre_lindo(referente))})
    try:
        res = {int(x.get("i", -1)): bool(x.get("misma_voz")) for x in gemini_json(partes, salto=2) if isinstance(x, dict)}
    except Exception as e:
        log("Voz: sin respuesta (%s); se sigue sin verificar la voz" % str(e)[:120]); return info
    nuevos = []
    for k, t in enumerate(info["tramos"]):
        fs = dentro.get(k, [])
        ok = []
        for f in fs:
            if res.get(f["i"], True):
                ok.append(f)
            else:
                log("Voz: en %.1f-%.1f no habla %s: el tramo se corta ahí" % (f["a"], f["b"], nombre_lindo(referente)))
                break
        if not ok or ok[-1]["b"] - ok[0]["a"] < 4.5:
            log("Voz: descarto el tramo %.1f-%.1f" % (t["desde"], t["hasta"])); continue
        t["desde"], t["hasta"] = round(ok[0]["a"] - 0.08, 2), round(ok[-1]["b"] + 0.15, 2)
        t["texto"] = " ".join(f["texto"] for f in ok)
        nuevos.append(t)
    info["tramos"] = nuevos
    log("Tramos con la voz verificada: %s" % ", ".join("%.1f-%.1f" % (t["desde"], t["hasta"]) for t in nuevos))
    return info


# ------------------------------------------------------------------ 3. guion, voz
def leer_formato():
    try:
        return open(os.path.join(RAIZ, "datos", "sala", "formato_referentes.md"), encoding="utf-8").read()
    except Exception:
        return ""


def tomas_disponibles():
    import collections
    d = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(RAIZ, "tomas_hd", "*.mp4"))):
        b = os.path.basename(f)[:-4]
        if "__" in b and "kicillof__riendo-o6c33a9" not in b:       # toma equivocada (ver formato §6)
            d[b.split("__")[0]].append(b.split("__")[1])
    return dict(d)


PEDIDO_GUION = """Sos el guionista de Vara Libertaria (humor político oficialista, argentino, voseo, chicana con datos).
Reglas del formato (resumen; el detalle abajo):
- Escribimos SOLO los tramos nuestros: lo que pasa entre los tramos del conductor, contado con nuestras palabras.
- El video EMPIEZA con el conductor hablando: NO hay bloque antes del primer tramo ("antes_del_tramo" siempre >= 1).
  Si antes del primer tramo pasó algo importante, se cuenta en el primer bloque, después del primer tramo.
- UN bloque por cada hueco (en orden) y al final el remate. Cada bloque: 2 o 3 frases, 30 a 50 palabras, filoso y
  gracioso: chicana, contraste o ironía, nunca tono de noticiero. Primero se entiende qué dijo el otro (en nuestras
  palabras), después el golpe. Sin insultos.
- DATOS: SOLO los que están en la TRANSCRIPCIÓN TEXTUAL de ese hueco, copiados exactos (lugares, cifras, cargos). Si un
  dato no está claro en la transcripción, no lo pongas. Nunca mezcles lugares o hechos entre sí.
- Víctimas de delitos: tono serio, sin chicana y SIN NOMBRES de víctimas (ni nombre ni apellido). Menores: nunca.
- Nuestra voz tiene que durar MÁS que los tramos del conductor (él no puede pasar el 45% del video).
- Placa "quién es" SOLO para políticos y funcionarios (nunca periodistas ni panelistas), la primera vez que aparecen, con el
  rol TAL COMO SE DIJO en la nota.
- Último bloque: remate corto (máx. 25 palabras). NUNCA decir "Vara Libertaria", "suscribite" ni nada de cierre de canal.
- Para cada bloque elegí imágenes que acompañen lo que se dice, de esta lista:
  (P) planos del mismo video (por su rango de tiempo; solo los que NO son estudio con gente),
  (T) tomas de archivo por persona: {tomas}
  Oposición en gris (gris=true); Milei y oficialismo en color.

Tema: {tema}
Conductor: {nombre}
Tramos del conductor (van tal cual): {tramos}
Huecos a contar (en orden), con la TRANSCRIPCIÓN TEXTUAL de cada uno: {huecos}
Personas nombradas: {personas}
Planos disponibles para imágenes: {planos}

Devolvé SOLO JSON:
{{"titulo": "<título YouTube estilo referentes, MAYÚSCULAS, gancho, sin insultos, máx. 95 caracteres>",
 "bloques": [{{"antes_del_tramo": <0..n>, "voz": "<texto a leer>", "actuacion": "<cómo decirlo>",
   "imagenes": [{{"plano_desde": <seg> }} o {{"toma": "<persona-slug de la lista T>", "gris": true|false}}],
   "placa": null o {{"titulo": "<NOMBRE>", "cuerpo": "<rol tal como se dijo>", "fuente": "<programa y fecha>"}},
   "sello": null o "<1 a 3 palabras, ej. ¿EN SERIO?>"}}],
 "victimas": ["<nombre completo de CADA víctima de delitos nombrada en la nota (para NO nombrarla)>"],
 "portada": {{"pregunta": "<1 a 3 palabras, amarillo gigante, irónico>", "lineas": ["<línea 2>", "<línea 3>"],
   "sello": "<1 palabra para el sello rojo>", "atras": "<persona-slug de la lista T que va atrás, o vacío>"}}}}

FORMATO COMPLETO:
{formato}"""


def huecos_textuales(info):
    """Lo que se dice ENTRE los tramos del conductor, textual (para que el guion no invente ni cambie datos)."""
    fr, tr = info.get("frases", []), info["tramos"]
    bordes = [0.0] + sum([[t["desde"], t["hasta"]] for t in tr], []) + [1e9]
    out = []
    for k in range(len(tr) + 1):
        a, b = bordes[2 * k], bordes[2 * k + 1]
        txt = " ".join(f["texto"] for f in fr if f["a"] >= a - 0.2 and f["b"] <= b + 0.2)
        if len(txt.split()) >= 6:
            out.append({"antes_del_tramo": k, "transcripcion": txt[:2500]})
    return out


def guion(info, pl, referente, pedido):
    nombre = nombre_lindo(referente)
    info["huecos_textuales"] = huecos_textuales(info)
    planos_br = [p for p in pl if es_broll(p)]
    tp = "\n".join("[%.1f-%.1f] %s · %s" % (p["a"], p["b"], p["tipo"], p["describe"]) for p in planos_br) or "(ninguno)"
    tomas = ", ".join("%s (%s)" % (k, "/".join(sorted(set(x.split("-")[0] for x in v)))) for k, v in tomas_disponibles().items())
    txt = PEDIDO_GUION.format(tomas=tomas, tema=pedido.get("tema") or info.get("tema"), nombre=nombre,
                              tramos=json.dumps([{"n": i, "texto": t["texto"]} for i, t in enumerate(info["tramos"])], ensure_ascii=False),
                              huecos=json.dumps([dict(h, resumen=next((x.get("resumen") for x in info.get("huecos", [])
                                                                          if int(x.get("antes_del_tramo", -1)) == h["antes_del_tramo"]), ""))
                                                 for h in info["huecos_textuales"]], ensure_ascii=False),
                              personas=json.dumps(info.get("personas", []), ensure_ascii=False), planos=tp, formato=leer_formato()[:9000])
    g = gemini_json([{"text": txt}])
    limpiar_guion(g)
    log("Guion: %d bloques · título: %s" % (len(g.get("bloques", [])), g.get("titulo")))
    return g


VICTIMA = re.compile(r"v[ií]ctima|asesinad|matad|vecin[oa]|jubilad|baleado|herid|muert|fallec", re.I)


def limpiar_guion(g):
    """Regla dura (no depende de que la IA la cumpla): sin nombres de víctimas en la voz ni en placas, y sin placas de víctimas."""
    nombres = [n.strip() for n in (g.get("victimas") or []) if isinstance(n, str) and len(n.strip()) > 3]
    for b in g.get("bloques", []):
        for n in sorted(nombres, key=len, reverse=True):
            partes = [re.escape(x) for x in n.split() if len(x) > 2]
            if not partes:
                continue
            patron = re.compile(r"\b" + r"\s+".join(partes) + r"\b", re.I)
            if patron.search(b.get("voz", "")):
                b["voz"] = patron.sub("un vecino", b["voz"])
                log("Guion: saqué el nombre de una víctima de la voz")
        pc = b.get("placa")
        if pc and (VICTIMA.search(" ".join(str(pc.get(k, "")) for k in ("titulo", "cuerpo"))) or
                   any(n.split()[-1].lower() in str(pc.get("titulo", "")).lower() for n in nombres if n.split())):
            b["placa"] = None
            log("Guion: saqué una placa sobre una víctima")
    return g


DIRECCION = ("Sos el narrador de Vara Libertaria. Locutor varón argentino de Buenos Aires, 30 a 40 años, acento porteño "
             "marcado (ll/y como 'sh', voseo). Estilo streamer político: canchero, sobrador, irónico, con sonrisa en la voz. "
             "Ritmo rápido (unas 185 palabras por minuto), micro pausas antes de cada remate. Nunca suena a noticiero. "
             "Leé SOLO el texto, sin agregar nada. Indicación de este bloque (NO se lee): ")
MODELOS_TTS = ["gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"]


def tts(texto, actuacion, destino):
    import requests
    claves = [k for k in (os.environ.get(n, "").strip() for n in ("GEMINI_API_KEY_3", "GEMINI_API_KEY_2", "GEMINI_API_KEY")) if k]
    ultimo = ""
    for k in claves:
        for m in MODELOS_TTS:
            body = {"systemInstruction": {"parts": [{"text": DIRECCION + (actuacion or "natural, canchero")}]},
                    "contents": [{"parts": [{"text": texto}]}],
                    "generationConfig": {"responseModalities": ["AUDIO"],
                                         "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Fenrir"}}}}}
            try:
                r = requests.post("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % m, json=body,
                                  headers={"x-goog-api-key": k}, timeout=180)
                if r.status_code == 400 and "nstruction" in r.text:
                    body.pop("systemInstruction")
                    r = requests.post("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % m, json=body,
                                      headers={"x-goog-api-key": k}, timeout=180)
                if r.status_code != 200:
                    ultimo = "%s %s" % (m, r.text[:150]); continue
                parte = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                rate = int((re.search(r"rate=(\d+)", parte.get("mimeType", "")) or [0, 24000])[1])
                with wave.open(destino, "wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(base64.b64decode(parte["data"]))
                if dur(destino) > len(texto.split()) / 1.8 + 4:
                    ultimo = "%s: leyó de más" % m; continue
                return destino
            except Exception as e:
                ultimo = "%s %s" % (m, str(e)[:150])
    raise RuntimeError("TTS: " + ultimo)


def voces(g, carpeta):
    crudo, limpio = os.path.join(carpeta, "voz_cruda"), os.path.join(carpeta, "voz")
    os.makedirs(crudo, exist_ok=True); os.makedirs(limpio, exist_ok=True)
    for i, b in enumerate(g["bloques"]):
        b["id"] = "v%d" % i
        dest = os.path.join(crudo, b["id"] + ".wav")
        if not os.path.exists(dest):
            tts(b["voz"], b.get("actuacion"), dest)
            time.sleep(1)
    sh([sys.executable, os.path.join(AQUI, "limpiar_voz.py"), crudo, limpio])
    log("Voz: %d bloques grabados y limpios" % len(g["bloques"]))
    return limpio


# ------------------------------------------------------------------ 4. guion de montaje
def rect_de(p, otros=0):
    """Recorte 16:9 alrededor de la cara (caja 0-1000): cabeza y hombros, sin el borde de abajo (zócalos).
    Si hay otras personas en cuadro, el recorte se cierra sobre él (que no entre el panelista de al lado)."""
    c = p.get("caja")
    if not c or len(c) != 4:
        return None
    ymin, xmin, ymax, xmax = [v / 1000.0 for v in c]
    fh, cx = max(0.02, ymax - ymin), (xmin + xmax) / 2
    w = min(0.70, max(0.30, fh * 3.4))
    if otros:
        w = min(w, max(0.36, fh * 2.8), 0.42)
    x = min(max(0.0, cx - w / 2), 1 - w)
    y = min(max(0.0, ymin - 0.55 * fh), max(0.0, 0.70 - w))
    return [round(x, 3), round(y, 3), round(w, 3)], (fh < 0.085)


def bloque_referente(t, pl, fondo_t):
    if t.get("cajas"):
        # recorte con las cajas verificadas; si dos cuadros seguidos dan recortes parecidos, queda uno solo (sin saltos)
        cortes, ventana = [], False
        cajas = t["cajas"]
        for j, (tt, caja, otros) in enumerate(cajas):
            r = rect_de({"caja": caja}, otros)
            if not r:
                continue
            rect, chico = r
            ventana = ventana or chico
            if j == len(cajas) - 1:
                hasta = t["hasta"]
            else:       # si hay un cambio de cámara entre los dos cuadros, el recorte cambia justo ahí
                entre = [p["a"] for p in pl if p.get("corte") and tt < p["a"] < cajas[j + 1][0]]
                hasta = round(entre[0] if entre else (tt + cajas[j + 1][0]) / 2, 2)
            if cortes and max(abs(a - b) for a, b in zip(cortes[-1][1], rect)) < 0.06:
                cortes[-1][0] = hasta
            else:
                cortes.append([hasta, rect])
        if cortes:
            cortes[-1][0] = t["hasta"]
            b = dict(tipo="majul", desde=t["desde"], hasta=t["hasta"], texto=t["texto"], planos=cortes)
            if ventana and fondo_t is not None:
                b.update(ventana=True, fondo=fondo_t, rect=cortes[0][1], planos=[[t["hasta"], cortes[0][1]]])
            return b
    cortes, ventana = [], False
    for p in pl:
        if p["b"] <= t["desde"] or p["a"] >= t["hasta"]:
            continue
        r = rect_de(p, max(0, p.get("personas", 1) - 1)) if p["referente"] else None
        if r is None:
            r = (cortes[-1][1], False) if cortes else ([0.13, 0.0, 0.74], False)
        rect, chico = r
        ventana = ventana or chico
        hasta = min(t["hasta"], p["b"])
        if cortes and cortes[-1][1] == rect:
            cortes[-1][0] = hasta
        else:
            cortes.append([hasta, rect])
    if not cortes:
        cortes = [[t["hasta"], [0.13, 0.0, 0.74]]]
    cortes[-1][0] = t["hasta"]
    b = dict(tipo="majul", desde=t["desde"], hasta=t["hasta"], texto=t["texto"], planos=cortes)
    if ventana and fondo_t is not None:
        b.update(ventana=True, fondo=fondo_t, rect=cortes[0][1], planos=[[t["hasta"], cortes[0][1]]])
    return b


def bloques_montaje(info, g, pl, total):
    random.seed(7)
    br = [p for p in pl if es_broll(p)]
    fondo_t = br[0]["a"] if br else None
    tomas = tomas_disponibles()
    por_tramo = {}
    n = len(info["tramos"])
    huecos = [h["antes_del_tramo"] for h in info.get("huecos_textuales", [])] or list(range(n + 1))
    for j, b in enumerate(g["bloques"]):
        try:
            k = int(b.get("antes_del_tramo"))
        except (TypeError, ValueError):
            k = huecos[j] if j < len(huecos) else n         # sin indicación: en orden; el remate al final
        por_tramo.setdefault(max(1, min(n, k)), []).append(b)     # REGLA: el video empieza con el conductor (nunca voz en off antes)
    out = []
    for k in range(n + 1):
        for b in por_tramo.get(k, []):
            out.append(bloque_vara(b, br, tomas))
        if k < n:
            out.append(bloque_referente(info["tramos"][k], pl, fondo_t))
    return out


def bloque_vara(b, br, tomas):
    vis = []
    movs = [(1.0, 1.35, 0.5, 0.5), (1.4, 1.15, 0.35, 0.6), (1.2, 1.5, 0.6, 0.45), (1.6, 1.6, 0.3, 0.7), (1.0, 1.25, 0.5, 0.5)]
    for im in (b.get("imagenes") or [])[:4]:
        if "plano_desde" in im and br:
            p = min(br, key=lambda q: abs(q["a"] - float(im["plano_desde"])))
            z0, z1, x0, x1 = random.choice(movs)
            y0 = 0.45
            suj = p.get("sujeto")
            if suj and len(suj) == 4:     # el movimiento se centra en lo principal (no en el gráfico o el zócalo)
                ymin, xmin, ymax, xmax = [v / 1000.0 for v in suj]
                cx, cy = (xmin + xmax) / 2, min(0.66, (ymin + ymax) / 2) / 0.72
                lado = max(ymax - ymin, (xmax - xmin) * 9 / 16)
                zz = max(1.0, min(2.4, 0.55 / max(0.05, lado)))
                if p.get("tipo") == "foto":         # placas de otros canales: siempre cerca de la cara, sin sus textos
                    zz = min(1.9, max(zz, 1.5))
                    cy = min(cy, 0.5)
                z0, z1 = (zz, zz * 1.12) if random.random() < 0.5 else (zz * 1.12, zz)
                x0, x1, y0 = cx - 0.02, cx + 0.02, cy
            vis.append(dict(tipo="mov", desde=p["a"] + 0.1, z0=z0, z1=z1, x0=x0, x1=x1, y0=y0, peso=1, gris=True))
        elif im.get("toma") in tomas:
            per = im["toma"]
            arch = "tomas_hd/%s__%s.mp4" % (per, random.choice(tomas[per]))
            vis.append(dict(tipo="toma", archivo=arch, z0=1.0, z1=1.18, x0=0.5, x1=0.5, y0=0.4, y1=0.4, peso=1,
                            gris=bool(im.get("gris", per != "javier-milei"))))
    if not vis:
        per = "kicillof" if "kicillof" in tomas else (sorted(tomas)[0] if tomas else None)
        for cand in ("javier-milei", "kicillof", "cristina-kirchner"):
            if cand in tomas and cand.split("-")[-1] in b["voz"].lower():
                per = cand
        if per:
            vis = [dict(tipo="toma", archivo="tomas_hd/%s__%s.mp4" % (per, random.choice(tomas[per])), z0=1.0, z1=1.18,
                        x0=0.5, x1=0.5, y0=0.4, y1=0.4, peso=1, gris=(per != "javier-milei"))]
        else:
            vis = [dict(tipo="negro")]
    d = dict(tipo="vara", voz=b["id"], texto=b["voz"], visual=vis)
    if b.get("placa"):
        # la placa va SOLO sobre la imagen de esa persona: un plano del programa que la muestre o su toma de archivo
        apellido = (str(b["placa"].get("titulo", "")).split() or [""])[-1].lower()
        suya = None
        if apellido:
            pp = [p for p in br if apellido in (p.get("describe") or "").lower()]
            if pp:
                p = pp[0]
                suya = dict(tipo="mov", desde=p["a"] + 0.1, z0=1.5, z1=1.6, x0=0.5, x1=0.5, y0=0.42, peso=1, gris=True)
                suj = p.get("sujeto")
                if suj and len(suj) == 4:
                    suya.update(x0=(suj[1] + suj[3]) / 2000.0, x1=(suj[1] + suj[3]) / 2000.0 + 0.01,
                                y0=min(0.5, (suj[0] + suj[2]) / 2000.0 / 0.72))
            else:
                for per in tomas:
                    if apellido in per:
                        suya = dict(tipo="toma", archivo="tomas_hd/%s__%s.mp4" % (per, random.choice(tomas[per])), z0=1.3,
                                    z1=1.35, x0=0.5, x1=0.5, y0=0.4, y1=0.4, peso=1, gris=(per != "javier-milei"))
                        break
        if suya is None:
            log("Montaje: no hay imagen de '%s': va sin placa (nunca sobre otra cara)" % b["placa"].get("titulo"))
            b["placa"] = None
        else:
            vis.insert(0, suya)
            d["visual"] = vis[:4]
    if b.get("placa"):
        pc = b["placa"]
        d["placas"] = [dict(titulo=pc.get("titulo", ""), cuerpo=pc.get("cuerpo", ""), fuente=pc.get("fuente", ""),
                            desde=0.0, hasta=0.45, lado="izq")]
        v0 = vis[0]
        if v0.get("tipo") in ("mov", "toma"):       # la persona queda a la derecha, la placa a la izquierda
            z = max(1.3, v0.get("z0", 1.0))
            sx = v0.get("x0", 0.5) - 0.22 / z         # el centro del encuadre se corre: el sujeto cae en el tercio derecho
            v0.update(x0=sx, x1=sx - 0.01, z0=z, z1=z * 1.05)
    if b.get("sello"):
        d["sellos"] = [dict(texto=str(b["sello"]).upper()[:22], desde=0.55, hasta=0.75)]
    return d


# ------------------------------------------------------------------ 5. portada (receta 14-15/12)
def recorte_rgba(ruta_img, caja=None):
    from PIL import Image
    from vl import imagenes
    im = Image.open(ruta_img).convert("RGB")
    if caja:
        ymin, xmin, ymax, xmax = [v / 1000.0 for v in caja]
        fh, cx = ymax - ymin, (xmin + xmax) / 2
        x0, x1 = max(0, cx - fh * 1.7), min(1, cx + fh * 1.7)
        y0, y1 = max(0, ymin - fh * 0.6), min(0.74, ymax + fh * 2.6)      # nunca el zócalo del canal
        im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
    cortar = imagenes._rembg()
    out = cortar(im) if cortar else im.convert("RGBA")
    return out.crop(out.getbbox()) if out.getbbox() else out


def portada(fuente, pl, g, referente, destino):
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
    W_, H_ = 1280, 720
    F = os.path.join(RAIZ, "motor", "fuentes", "anton.ttf")
    p = g.get("portada") or {}
    br = [q for q in pl if es_broll(q)]
    tf = (br[0]["a"] + br[0]["b"]) / 2 if br else 1.0
    fondo_jpg = os.path.join(TRABAJO, "port_fondo.jpg")
    sh(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % tf, "-i", fuente, "-frames:v", "1", fondo_jpg])
    fondo = Image.open(fondo_jpg).convert("RGB").resize((W_, H_)).filter(ImageFilter.GaussianBlur(14))
    fondo = ImageEnhance.Brightness(fondo).enhance(0.45).convert("RGBA")
    d = ImageDraw.Draw(fondo)
    d.polygon([(0, 0), (540, 0), (400, H_), (0, H_)], fill=(255, 212, 0, 235))

    def poner(im, alto, x_centro, brillo=1.0, gris=False):
        im = im.resize((max(1, int(im.width * alto / im.height)), alto), Image.LANCZOS)
        if gris:
            a = im.getchannel("A"); im = im.convert("L").convert("RGBA"); im.putalpha(a)
        if brillo != 1.0:
            im = ImageEnhance.Brightness(im).enhance(brillo)
        a = im.getchannel("A").filter(ImageFilter.MaxFilter(15))
        borde = Image.new("RGBA", im.size, (255, 255, 255, 255)); borde.putalpha(a)
        x = x_centro - im.width // 2
        fondo.alpha_composite(borde, (x, H_ - im.height))
        fondo.alpha_composite(im, (x, H_ - im.height))
    atras = p.get("atras")
    if atras and atras in tomas_disponibles():
        t = glob.glob(os.path.join(RAIZ, "tomas_hd", atras + "__*.mp4"))[0]
        fj = os.path.join(TRABAJO, "port_atras.jpg")
        sh(["ffmpeg", "-v", "error", "-y", "-ss", "1.2", "-i", t, "-frames:v", "1", fj])
        try:
            poner(recorte_rgba(fj), 500, 690, 0.85, gris=(atras != "javier-milei"))
        except Exception as e:
            log("Portada: sin recorte de %s (%s)" % (atras, str(e)[:100]))
    cand = [q for q in pl if q["referente"] and q.get("caja")]
    if cand:
        q = max(cand, key=lambda q: (q["caja"][2] - q["caja"][0]))
        fj = os.path.join(TRABAJO, "port_ref.jpg")
        sh(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % ((q["a"] + q["b"]) / 2), "-i", fuente, "-frames:v", "1", fj])
        try:
            poner(recorte_rgba(fj, q["caja"]), 650, 1010)
        except Exception as e:
            log("Portada: sin recorte del referente (%s)" % str(e)[:100])
    fA = lambda z: ImageFont.truetype(F, z)
    def texto(t_, xy, z, fill, stroke=8):
        ImageDraw.Draw(fondo).text(xy, t_, font=fA(z), fill=fill, stroke_width=stroke, stroke_fill="black")
    preg = (p.get("pregunta") or "¿EN SERIO?").upper()
    z = 112
    while z > 60 and ImageDraw.Draw(fondo).textlength(preg, font=fA(z)) > 640:
        z -= 6
    texto(preg, (34, 40), z, (255, 212, 0, 255), 10)
    for i, l in enumerate((p.get("lineas") or [])[:2]):
        texto(l.upper()[:24], (40, 60 + z + 12 + i * 74), 66, "white")
    sello = (p.get("sello") or "PAPELÓN").upper()[:12]
    s = Image.new("RGBA", (500, 150), (0, 0, 0, 0)); ds = ImageDraw.Draw(s)
    ds.rounded_rectangle((6, 6, 494, 144), 18, outline=(220, 20, 30, 255), width=12)
    zz = 100
    while zz > 50 and ds.textlength(sello, font=fA(zz)) > 460:
        zz -= 6
    ds.text(((500 - ds.textlength(sello, font=fA(zz))) / 2, 12 + (100 - zz) // 2), sello, font=fA(zz), fill=(220, 20, 30, 255))
    fondo.alpha_composite(s.rotate(9, expand=True, resample=Image.BICUBIC), (40, 410))
    fondo.convert("RGB").save(destino, quality=92)
    log("Portada: %s" % destino)
    return destino


# ------------------------------------------------------------------ 6. control y mail
PEDIDO_CONTROL = """Son cuadros de un video de Vara Libertaria, numerados. Reglas: en los tramos con una persona en un estudio
de TV hablando a cámara tiene que verse SOLO a {nombre} (foto de referencia arriba), nunca a otros panelistas (las tomas
de políticos fuera del estudio, en gris o color, son imágenes NUESTRAS y están bien); no se
tiene que ver el zócalo/franja ROJA del canal abajo (con su logo o titular); OJO: los subtítulos grandes en letras
blancas/amarillas con borde negro son NUESTROS y están bien, no los marques; tampoco el logo redondo arriba a la izquierda;
las placas de texto (recuadro negro con título amarillo) no pueden tapar una cara; las caras tienen que verse completas. Devolvé SOLO JSON: {{"ok": true|false, "problemas": ["cuadro N: <qué está mal>"]}}"""


def control(video, referente, carpeta):
    t = dur(video)
    hoja = []
    for i in range(16):
        f = os.path.join(carpeta, "ctrl%02d.jpg" % i)
        sh(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % (t * (i + 0.5) / 16), "-i", video, "-frames:v", "1", "-vf", "scale=480:-2", f])
        hoja.append(f)
    foto = glob.glob(os.path.join(FOTOS, referente + ".*"))
    partes = ([img_parte(foto[0])] if foto else []) + sum([[{"text": "Cuadro %d" % i}, img_parte(f)] for i, f in enumerate(hoja)], [])
    partes.append({"text": PEDIDO_CONTROL.format(nombre=nombre_lindo(referente))})
    try:
        r = gemini_json(partes, salto=1)
    except Exception as e:
        r = {"ok": None, "problemas": ["control no disponible: %s" % str(e)[:100]]}
    log("Control: %s %s" % (r.get("ok"), r.get("problemas")))
    return r


def mail(pedido, g, info, video, port, ctrl, total_ref, total):
    from vl import github
    from fx.aprobacion import _subir
    if not github.activo():
        log("Mail: sin GITHUB_TOKEN"); return None
    pid = pedido.get("id") or "nota"
    v2, p2 = os.path.join(os.path.dirname(video), "%s-video.mp4" % pid), os.path.join(os.path.dirname(port), "%s-portada.jpg" % pid)
    import shutil
    shutil.copy(video, v2); shutil.copy(port, p2)
    uv, up = _subir(v2), _subir(p2)
    t = ["**%s**" % g.get("titulo", pedido.get("tema", "")), "",
         "🎬 [Ver el video (%d:%02d)](%s)" % (int(dur(video)) // 60, int(dur(video)) % 60, uv), "",
         "![portada](%s)" % up if up else "", "",
         "Nota original: %s · referente: **%s**" % (pedido["url"], nombre_lindo(pedido["referente"])), "",
         "| Chequeo automático | |", "|---|---|",
         "| %s en pantalla: %.0f%% del video (máx. 50%%) | %s |" % (nombre_lindo(pedido["referente"]), 100 * total_ref / max(1, total),
                                                                    "✅" if total_ref <= 0.5 * total else "❌"),
         "| Control de cuadros (caras, panelistas, zócalos, placas) | %s |" % ("✅" if ctrl.get("ok") else "⚠️"), ""]
    for pr in ctrl.get("problemas") or []:
        t.append("- %s" % pr)
    t += ["", "**Guion de los tramos nuestros:**"] + ["- %s" % b["voz"] for b in g["bloques"]]
    t += ["", "---", "Respondé este mail:", "- **ok** → aprobado para subir", "- **cambios: …** → lo que hay que cambiar",
          "- **descartar: motivo**"]
    try:
        github._req("POST", "/repos/%s/labels" % github.repo(), json={"name": "referente", "color": "f2c200"})
    except Exception:
        pass
    pre = "🧪 PRUEBA del circuito automático: " if pedido.get("prueba") else "🎬 Para aprobar: "
    iss = github.crear_issue(pre + g.get("titulo", pedido.get("tema", ""))[:90], "\n".join(t), ["referente"])
    log("Mail: Issue #%s" % iss.get("number"))
    return iss


# ------------------------------------------------------------------ todo junto
def main(ruta_pedido):
    pedido = json.load(open(ruta_pedido, encoding="utf-8"))
    slug = pedido.get("id") or re.sub(r"\W+", "-", pedido["url"].split("=")[-1])[:20]
    carpeta = os.path.join(TRABAJO, slug)
    os.makedirs(carpeta, exist_ok=True)
    globals()["TRABAJO"] = carpeta
    montar.TMP = os.path.join(carpeta, "tmp")
    try:
        fuente = bajar(pedido["url"], carpeta, pedido.get("desde"), pedido.get("hasta"), pedido.get("fuente"))
    except EsperandoNotebook as e:
        log("Esperando a la notebook: %s" % e)
        return None
    total = dur(fuente)
    pal = transcribir(fuente, carpeta)
    fr = frases(pal)
    pl = etiquetar(planos(fuente, carpeta, total), pedido["referente"])
    json.dump(pl, open(os.path.join(carpeta, "planos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    info = tramos(fr, pl, pedido["referente"], total)
    info = verificar_voz(info, fuente, pedido["referente"], carpeta)
    info = verificar_tramos(info, fuente, pedido["referente"], carpeta, pl)
    if not info["tramos"]:
        raise RuntimeError("no hay tramos del referente en cámara: no se arma")
    g = guion(info, pl, pedido["referente"], pedido)
    voz_dir = voces(g, carpeta)
    gm = bloques_montaje(info, g, pl, total)
    json.dump({"info": info, "guion": g, "montaje": gm}, open(os.path.join(carpeta, "guion.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    video = os.path.join(carpeta, "video.mp4")
    montar.montar(fuente, voz_dir, video, gm, 0.0)
    port = portada(fuente, pl, g, pedido["referente"], os.path.join(carpeta, "portada.jpg"))
    total_ref = sum(t["hasta"] - t["desde"] for t in info["tramos"])
    ctrl = control(video, pedido["referente"], carpeta)
    mail(pedido, g, info, video, port, ctrl, total_ref, dur(video))
    open(os.path.join(carpeta, "registro.txt"), "w", encoding="utf-8").write("\n".join(LOG))
    return video


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "datos", "referentes", "pedido.json"))
