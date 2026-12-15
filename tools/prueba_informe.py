# -*- coding: utf-8 -*-
"""PRUEBA (14/12): un informe completo estilo Bendita armado con material REAL del día, para que el dueño lo vea.
No se publica. Sale en datos/pruebas/. Corre en GitHub (voz de Gemini) o local con PRUEBA_SIN_VOZ=1 (silencio).

Informe: Vanoli (ex presidente del Central de Cristina) dice en Radio 10 que el Central "de independiente no tiene nada";
en Mitre, el presidente de ADEBA explica qué pasa cuando el Central NO es independiente: "como ha pasado en el pasado".
"""
import os, re, sys, json, subprocess, shutil, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
F = os.path.join(RAIZ, "motor/fuentes/anton.ttf")
FM = os.path.join(RAIZ, "motor/fuentes/montserrat.ttf")
VAN = os.path.join(RAIZ, "clips/_auto/clip-radio10-20261214-0826-0.mp4")
BOL = os.path.join(RAIZ, "clips/_auto/clip-mitre-20261214-0806-0.mp4")
TMP = os.path.join(RAIZ, "_prueba")
os.makedirs(TMP, exist_ok=True)
SALIDA = os.path.join(RAIZ, "datos/pruebas/informe-vanoli-14-12-v3.mp4")
LOGO = os.path.join(RAIZ, "motor/logo.png")
MUSICA = os.path.join(RAIZ, "musica/slick.mp3")
AMA = "0xFFD400"
W, H, FPS, SR = 1280, 720, 25, 44100
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-c:a", "aac", "-ar", str(SR), "-ac", "2", "-b:a", "160k"]
BASE = "scale=%d:%d,setsar=1,fps=%d" % (W, H, FPS)
BASE0 = "scale=%d:%d,setsar=1" % (W, H)          # para congelados (fps con un solo cuadro no emite nada)
VOZ = "Fenrir"      # 14/12 (dueño): la voz rioplatense de los últimos videos (la que más rindió: 24 usos)

# ---------------------------------------------------------------- guion (la voz del canal)
LOCUCION = {
    "contexto": "Esta mañana, en Radio 10, Gustavo Sylvestre llamó a Alejandro Vanoli para hablar de la independencia "
                "del Banco Central. Sí: Vanoli. El que presidió el Banco Central de Cristina. Escuchen.",
    "repaso": "A ver, repasemos. Entre 2014 y 2015, Vanoli fue el presidente del Banco Central de Cristina. "
              "En 2016 terminó procesado en la causa dólar futuro, junto con Cristina y Kicillof. "
              "Y cuando volvió el peronismo, Alberto lo puso al frente de la ANSES. Independiente, lo que se dice independiente...",
    "puente": "Pero la misma mañana, en Radio Mitre, el presidente de los bancos argentinos explicó qué pasa "
              "cuando el Central no es independiente. Atención.",
    "remate": "En el pasado. ¿Qué pasado será, Alejandro? ¿Te suena de algún lado?",
}


def sh(args):
    subprocess.run(args, check=True, stdin=subprocess.DEVNULL)


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout.strip())


def voces():
    """Una grabación por bloque. 14/12 (dueño): sin huecos de silencio (se recortan las pausas largas) y con el tiempo de
    cada palabra para el subtítulo karaoke."""
    out, tiempos = {}, {}
    c = json.load(open(os.path.join(RAIZ, "config.json"), encoding="utf-8"))
    # 14/12: en las pruebas, la nota mínima de naturalidad baja a 6 (las tomas venían con 6 y 7, rioplatenses, y se
    # rechazaban una tras otra: 30 minutos sin voz). El acento rioplatense se sigue exigiendo.
    c.setdefault("voz", {}).setdefault("calidad", {})["natural_minima"] = 6
    for k, texto in LOCUCION.items():
        wav = os.path.join(TMP, "voz-%s.wav" % k)
        if os.environ.get("PRUEBA_SIN_VOZ"):
            # prueba local: "habla" con tonos por palabra y pausas, para poder ver el karaoke y los recortes
            partes = []
            for i, w in enumerate(texto.split()):
                partes.append(0.25 * np.sin(2 * np.pi * (180 + 20 * (i % 5)) * t(0.08 * len(w) + 0.12)))
                partes.append(np.zeros(int(SR * (0.6 if w.endswith((".", ",", "?", ":")) else 0.05))))
            guardar_wav(wav, np.concatenate([np.zeros(int(SR * 0.5))] + partes + [np.zeros(int(SR * 0.6))]))
        else:
            import hashlib
            cache = os.path.join(RAIZ, "datos/pruebas/voces", hashlib.sha1((VOZ + texto).encode()).hexdigest()[:16] + ".wav")
            if os.path.exists(cache):
                shutil.copyfile(cache, wav)
            else:
                from vl import voz
                voz.guion_actuado([{"voz": texto}], VOZ, wav, c)
                os.makedirs(os.path.dirname(cache), exist_ok=True)
                shutil.copyfile(wav, cache)
        fin = wav.replace(".wav", "-n.wav")
        sh(["ffmpeg", "-v", "error", "-y", "-i", wav, "-af",
            "aresample=%d,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.05:"
            "stop_periods=-1:stop_duration=0.28:stop_threshold=-42dB:stop_silence=0.18,"
            "loudnorm=I=-15:TP=-1.5:LRA=9,aresample=%d" % (SR, SR), "-ac", "2", fin])
        out[k] = fin
        tiempos[k] = tiempos_palabras(fin, texto)
    return out, tiempos


def tiempos_palabras(wav, texto):
    """Reparte las palabras sobre los tramos con voz (las pausas no se cuentan), en proporción a sus letras."""
    r = subprocess.run(["ffmpeg", "-i", wav, "-af", "silencedetect=noise=-38dB:d=0.12", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    import re as _re
    ini = [float(x) for x in _re.findall(r"silence_start: ([\d.]+)", r)]
    fin = [float(x) for x in _re.findall(r"silence_end: ([\d.]+)", r)]
    total = dur(wav)
    tramos, cur = [], 0.0
    for a, b in zip(ini, fin + [total] * (len(ini) - len(fin))):
        if a > cur + 0.05:
            tramos.append((cur, a))
        cur = b
    if total > cur + 0.05:
        tramos.append((cur, total))
    tramos = tramos or [(0, total)]
    palabras = texto.split()
    pesos = [len(w) + 1 for w in palabras]
    hablado = sum(b - a for a, b in tramos)
    out, acc = [], 0.0
    for w, p in zip(palabras, pesos):
        d = hablado * p / sum(pesos)
        out.append((w, acc, acc + d)); acc += d

    def real(x):          # tiempo "hablado" → tiempo del audio
        for a, b in tramos:
            if x <= b - a:
                return a + x
            x -= (b - a)
        return total
    return [(w, real(a), real(b - 0.001)) for w, a, b in out]


# ---------------------------------------------------------------- recursos propios (sin derechos)
def guardar_wav(path, y):
    y = np.clip(y, -1, 1)
    s = (np.stack([y, y], 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(s.tobytes())


def t(sec):
    return np.arange(int(SR * sec)) / SR


def recursos():
    rng = np.random.default_rng(7)
    x = t(0.6); k = np.convolve(rng.standard_normal(len(x)), np.ones(12) / 12, "same")
    guardar_wav(f"{TMP}/whoosh.wav", 0.55 * k * np.sin(np.pi * x / 0.6) ** 2 * (0.5 + 0.5 * np.sin(2 * np.pi * (3 + 9 * x) * x)))
    x = t(0.45); fr = 300 + 900 * np.abs(np.sin(2 * np.pi * 3.3 * x)); ph = 2 * np.pi * np.cumsum(fr) / SR
    guardar_wav(f"{TMP}/scratch.wav", 0.5 * (0.18 * np.sign(np.sin(ph)) + 0.4 * rng.standard_normal(len(x)) * np.abs(np.sin(ph))) * np.exp(-1.5 * x))
    x = t(0.5)
    guardar_wav(f"{TMP}/stamp.wav", 0.95 * np.sin(2 * np.pi * (90 - 50 * x) * x) * np.exp(-9 * x) + 0.3 * rng.standard_normal(len(x)) * np.exp(-40 * x))
    guardar_wav(f"{TMP}/drama.wav", np.concatenate([0.5 * np.sin(2 * np.pi * f0 * t(d)) * np.exp(-1.2 * t(d)) * (1 + 0.5 * np.sin(2 * np.pi * 2 * f0 * t(d)))
                                                    for f0, d in ((147, 0.32), (139, 0.32), (110, 1.4))]))
    x = t(1.0)
    guardar_wav(f"{TMP}/ding.wav", 0.45 * (np.sin(2 * np.pi * 1320 * x) + 0.5 * np.sin(2 * np.pi * 2640 * x)) * np.exp(-4 * x))
    x = t(0.7); fr = 180 + 120 * np.sin(2 * np.pi * 9 * x) * np.exp(-3 * x)
    guardar_wav(f"{TMP}/boing.wav", 0.6 * np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-3 * x))
    # cama musical suave (para que la voz no quede "en el aire"): acordes graves con pulso
    x = t(8.0); cama = np.zeros(len(x))
    for f0 in (110, 138.6, 164.8):
        cama += np.sin(2 * np.pi * f0 * x) * 0.06
    cama *= 0.6 + 0.4 * (np.sin(2 * np.pi * 2 * x) > 0)
    guardar_wav(f"{TMP}/cama.wav", cama)
    sello(f"{TMP}/sello.png", ("LO DICE", "VANOLI"))
    sello(f"{TMP}/sello_proc.png", ("CAUSA", "DÓLAR FUTURO"))
    globo(f"{TMP}/pauta.png", "dialogo", [("$669 MILLONES", 52, "black"), ("DE PAUTA DE KICILLOF EN 2025", 22, "black")],
          etiqueta="PAUTA OFICIAL · RADIO 10", fuente="Fuente: Chequeado", ancho=290)
    globo(f"{TMP}/piensa.png", "pensamiento", [("INDEPENDIENTE...", 34, "black"), ("COMO NOSOTROS CON", 26, "black"),
                                               ("LA PAUTA DE AXEL", 26, (208, 30, 30))], ancho=270)


def globo(path, tipo, lineas, etiqueta=None, fuente=None, ancho=340):
    """14/12 (dueño): globo chico AL COSTADO de la cabeza, nunca tapando la cara.
    tipo "dialogo": cuadro de diálogo (la pauta: SOLO cifras oficiales o de un chequeo publicado, con la fuente).
    tipo "pensamiento": nube con burbujitas, para chicanas (lo que "piensa" el que habla).
    lineas = [(texto, tamaño, color)]. La colita sale abajo a la izquierda, hacia la cabeza."""
    fA = lambda z: ImageFont.truetype(F, z)
    alto = 22 + (34 if etiqueta else 0) + sum(z + 6 for _, z, _ in lineas) + (24 if fuente else 0) + 10
    pad = 60
    im = Image.new("RGBA", (ancho + pad, alto + pad), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x0, y0 = pad - 4, 4
    fondo = (255, 255, 255, 255) if tipo == "pensamiento" else (255, 212, 0, 255)
    if tipo == "pensamiento":
        d.ellipse((x0 - 20, y0 - 2, x0 + ancho + 4, y0 + alto + 8), fill=fondo, outline=(0, 0, 0, 255), width=5)
        for cx, cy, r in ((x0 - 8, y0 + alto + 14, 13), (x0 - 30, y0 + alto + 34, 9), (x0 - 46, y0 + alto + 50, 6)):
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fondo, outline=(0, 0, 0, 255), width=4)
        tx = x0 + 22
    else:
        d.polygon([(x0 + 14, y0 + alto - 30), (x0 + 50, y0 + alto - 8), (x0 - 40, y0 + alto + 44)], fill=fondo, outline=(0, 0, 0, 255))
        d.rounded_rectangle((x0, y0, x0 + ancho, y0 + alto), 16, fill=fondo, outline=(0, 0, 0, 255), width=5)
        d.polygon([(x0 + 10, y0 + alto - 34), (x0 + 52, y0 + alto - 5), (x0 + 8, y0 + alto - 4)], fill=fondo)
        tx = x0 + 16
    y = y0 + 14
    if etiqueta:
        w = d.textlength(etiqueta, font=fA(22))
        d.rounded_rectangle((tx - 4, y, tx + w + 12, y + 30), 6, fill=(208, 30, 30, 255))
        d.text((tx + 4, y + 1), etiqueta, font=fA(22), fill="white"); y += 36
    for texto, z, col in lineas:
        while d.textlength(texto, font=fA(z)) > ancho - 34 and z > 14:
            z -= 2
        d.text((tx, y), texto, font=fA(z), fill=col); y += z + 6
    if fuente:
        d.text((x0 + ancho - 12 - d.textlength(fuente, font=fA(16)), y + 2), fuente, font=fA(16), fill=(70, 70, 70, 255))
    im.save(path)


def cierre_logo(path, dur_s=2.4, fondo=None):
    """El cierre de marca de los reels (fx/motor/reel.html #fin), en horizontal: el logo entra girando y rebota, el nombre
    sube y la línea del color del canal se estira. Sin voz."""
    from PIL import ImageFilter
    os.makedirs(path + "_f", exist_ok=True)
    logo = Image.open(LOGO).convert("RGBA").resize((300, 300), Image.LANCZOS)
    m = Image.new("L", (300, 300), 0); ImageDraw.Draw(m).ellipse((0, 0, 299, 299), fill=255); logo.putalpha(m)
    aro = Image.new("RGBA", (320, 320), (0, 0, 0, 0)); ImageDraw.Draw(aro).ellipse((0, 0, 319, 319), fill=(255, 212, 0, 255))
    aro.alpha_composite(logo, (10, 10))
    base = Image.open(fondo).convert("RGB").resize((W, H)).filter(ImageFilter.GaussianBlur(14)) if fondo else Image.new("RGB", (W, H), (11, 11, 11))
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H * .46) / (H / 2)) ** 2)
    oscuro = np.clip(0.55 + (0.92 - 0.55) * r, 0, 0.95)[..., None]
    cl = lambda x: max(0.0, min(1.0, x))
    prog = lambda t, a, d: cl((t - a) / d)
    ease = lambda x: 1 - (1 - x) ** 3
    back = lambda x: 1 + 2.9 * (cl(x) - 1) ** 3 + 1.9 * (cl(x) - 1) ** 2
    fN = ImageFont.truetype(F, 96)
    nombre = "VARA LIBERTARIA"
    for i in range(int(dur_s * FPS)):
        t_ = i / FPS
        qf = prog(t_, 0.0, .35)
        fr = (np.asarray(base, dtype=np.float32) * (1 - oscuro * qf)).astype(np.uint8)
        im = Image.fromarray(fr).convert("RGBA")
        ql = back(prog(t_, .05, .45))
        sc = .4 + .6 * ql
        a = aro.resize((max(2, int(320 * sc)), max(2, int(320 * sc))), Image.BICUBIC).rotate((1 - ql) * 25, resample=Image.BICUBIC, expand=True)
        a.putalpha(a.getchannel("A").point(lambda v: int(v * qf)))
        cy = H // 2 - 80
        im.alpha_composite(a, (W // 2 - a.width // 2, cy - a.height // 2))
        d = ImageDraw.Draw(im)
        on = prog(t_, .25, .3); dy = (1 - ease(prog(t_, .25, .35))) * 60
        if on > 0:
            capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dc = ImageDraw.Draw(capa)
            w_ = dc.textlength(nombre, font=fN)
            dc.text((W / 2 - w_ / 2, cy + 175 + dy), nombre, font=fN, fill=(255, 255, 255, int(255 * on)))
            im.alpha_composite(capa)
        lw = 520 * ease(prog(t_, .4, .6))
        if lw > 2:
            d.rounded_rectangle((W / 2 - lw / 2, cy + 300, W / 2 + lw / 2, cy + 310), 5, fill=(255, 212, 0, 255))
        im.convert("RGB").save(os.path.join(path + "_f", "%03d.jpg" % i), quality=92)


def recorte_persona(nombre, respaldo_png=None):
    """Foto de la persona SIN fondo: primero una foto libre y verificada (fx.caras) recortada con rembg; si no hay
    (o no hay red), el respaldo recortado con GrabCut."""
    try:
        from fx import caras
        from vl import bancos, imagenes
        k = caras.buscar(nombre)
        if k:
            ruta = os.path.join(RAIZ, bancos.catalogo()[k]["archivo"])
            cortar = imagenes._rembg()
            if cortar:
                im = cortar(Image.open(ruta).convert("RGB"))
                return im.crop(im.getbbox())
    except Exception as e:
        print("recorte_persona:", str(e)[:150])
    try:
        # Commons (todo lo que hay ahí tiene licencia libre): un archivo con el nombre y apellido en el título
        import requests, io
        api = "https://commons.wikimedia.org/w/api.php"
        hd = {"User-Agent": "VaraLibertaria/1.0 (prueba de miniatura)"}
        # 1º Wikidata: la foto oficial de la persona (propiedad P18): la identidad la da Wikidata, no hay que adivinar
        wd = requests.get("https://www.wikidata.org/w/api.php", params={"action": "wbsearchentities", "search": nombre,
                          "language": "es", "format": "json", "limit": 3}, headers=hd, timeout=30).json()
        r = {"query": {"search": []}}
        for ent in wd.get("search", []):
            c_ = requests.get("https://www.wikidata.org/wiki/Special:EntityData/%s.json" % ent["id"], headers=hd, timeout=30).json()
            p18 = c_["entities"][ent["id"]]["claims"].get("P18")
            if p18:
                r["query"]["search"].append({"title": "File:" + p18[0]["mainsnak"]["datavalue"]["value"], "p18": True})
                break
        if not r["query"]["search"]:
            r = requests.get(api, params={"action": "query", "list": "search", "srnamespace": 6, "srsearch": nombre,
                                          "format": "json", "srlimit": 10}, headers=hd, timeout=30).json()
        ap = nombre.split()[-1].lower()
        print("recorte_persona: Commons busca", nombre, [it["title"] for it in r.get("query", {}).get("search", [])][:5], str(r.get("error", ""))[:120], flush=True)
        for it in r.get("query", {}).get("search", []):
            tit = it["title"]
            if (it.get("p18") or (ap in tit.lower() and nombre.split()[0].lower() in tit.lower())) and re.search(r"\.(jpe?g|png)$", tit, re.I):
                ii = requests.get(api, params={"action": "query", "titles": tit, "prop": "imageinfo", "iiprop": "url",
                                               "iiurlwidth": 1400, "format": "json"}, headers=hd, timeout=30).json()
                url = list(ii["query"]["pages"].values())[0]["imageinfo"][0]["thumburl"]
                img = Image.open(io.BytesIO(requests.get(url, headers=hd, timeout=60).content)).convert("RGB")
                from vl import imagenes
                cortar = imagenes._rembg()
                if cortar:
                    im = cortar(img)
                    print("recorte_persona: Commons", tit)
                    return im.crop(im.getbbox())
    except Exception as e:
        print("recorte_persona (Commons):", str(e)[:300], flush=True)
    if respaldo_png is None:
        return None
    import cv2
    img = cv2.imread(respaldo_png)
    h, w = img.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    cv2.grabCut(img, mask, (int(w * .08), int(h * .04), int(w * .84), h - int(h * .04)), np.zeros((1, 65), np.float64),
                np.zeros((1, 65), np.float64), 6, cv2.GC_INIT_WITH_RECT)
    alfa = np.where((mask == 1) | (mask == 3), 255, 0).astype(np.uint8)
    alfa = cv2.GaussianBlur(alfa, (5, 5), 0)
    rgba = np.dstack([img[:, :, ::-1], alfa])
    im = Image.fromarray(rgba, "RGBA")
    return im.crop(im.getbbox())


def miniatura(destino):
    """14/12 (dueño): la placa NO va al principio del video: es la miniatura, y tiene que ser bien lograda. Personas
    recortadas que cuentan la historia (Vanoli adelante, Cristina atrás), pregunta irónica grande y el sello rojo."""
    from PIL import ImageFilter, ImageEnhance
    sh(["ffmpeg", "-v", "error", "-y", "-ss", "3", "-i", VAN, "-frames:v", "1", f"{TMP}/mini_fondo.jpg"])
    fondo = Image.open(f"{TMP}/mini_fondo.jpg").convert("RGB").resize((W, H)).filter(ImageFilter.GaussianBlur(16))
    fondo = ImageEnhance.Brightness(fondo).enhance(0.45).convert("RGBA")
    d = ImageDraw.Draw(fondo)
    d.polygon([(0, 0), (520, 0), (380, H), (0, H)], fill=(255, 212, 0, 235))         # franja de la marca
    # foto de Vanoli del cuadro de Radio 10 como respaldo
    sh(["ffmpeg", "-v", "error", "-y", "-ss", "3", "-i", VAN, "-frames:v", "1", "-vf",
        "crop=300:300:%d:%d" % (VCARA[0] - 150, VCARA[1] - 160), f"{TMP}/mini_van.png"])
    van = recorte_persona("Alejandro Vanoli", f"{TMP}/mini_van.png")
    cfk = Image.open(os.path.join(RAIZ, "fotos/_recortes/cristina-kirchner-sonriendo-c02.png")).convert("RGBA")
    def poner(im, alto, x_centro, sombra=True, brillo=1.0):
        im = im.resize((int(im.width * alto / im.height), alto), Image.LANCZOS)
        if brillo != 1.0:
            im = ImageEnhance.Brightness(im).enhance(brillo)
        if sombra:     # contorno blanco grueso tipo sticker (se despega del fondo)
            a = im.getchannel("A").filter(ImageFilter.MaxFilter(15))
            borde = Image.new("RGBA", im.size, (255, 255, 255, 255)); borde.putalpha(a)
            fondo.alpha_composite(borde, (x_centro - im.width // 2, H - im.height))
        fondo.alpha_composite(im, (x_centro - im.width // 2, H - im.height))
    poner(cfk, 520, 640, brillo=0.85)
    if van is not None:
        poner(van, 690, 1010)
    fA = lambda z: ImageFont.truetype(F, z)
    def texto(t_, xy, z, fill, stroke=8):
        ImageDraw.Draw(fondo).text(xy, t_, font=fA(z), fill=fill, stroke_width=stroke, stroke_fill="black")
    texto("¿INDEPENDIENTE?", (34, 40), 112, (255, 212, 0, 255), 10)
    texto("EL DEL CENTRAL", (40, 182), 66, "white")
    texto("DE CRISTINA", (40, 254), 66, "white")
    # sello rojo
    sello_img = Image.new("RGBA", (470, 150), (0, 0, 0, 0)); ds = ImageDraw.Draw(sello_img)
    ds.rounded_rectangle((6, 6, 464, 144), 18, outline=(220, 20, 30, 255), width=12)
    w_ = ds.textlength("PROCESADO", font=fA(100))
    ds.text(((470 - w_) / 2, 12), "PROCESADO", font=fA(100), fill=(220, 20, 30, 255))
    sello_img = sello_img.rotate(9, expand=True, resample=Image.BICUBIC)
    fondo.alpha_composite(sello_img, (40, 400))
    fondo.convert("RGB").save(destino, quality=92)
    return destino


def sello(path, lineas, color=(220, 20, 30)):
    Wd, Hd = 900, 330
    im = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, Wd - 10, Hd - 10), 28, outline=color + (255,), width=16)
    d.rounded_rectangle((34, 34, Wd - 34, Hd - 34), 18, outline=color + (255,), width=5)
    for (txt, sz, y) in ((lineas[0], 70, 62), (lineas[1], 120, 140)):
        f = ImageFont.truetype(F, sz); w = d.textlength(txt, font=f)
        d.text(((Wd - w) / 2, y), txt, font=f, fill=color + (255,))
    a = np.array(im); m = np.random.default_rng(3).random(a.shape[:2]) < 0.10
    a[m, 3] = (a[m, 3] * 0.25).astype(np.uint8)
    Image.fromarray(a).rotate(-9, expand=True, resample=Image.BICUBIC).save(path)


# ---------------------------------------------------------------- piezas de edición
n = [0]


def tf(s):
    n[0] += 1
    p = os.path.join(TMP, "t%02d.txt" % n[0]); open(p, "w", encoding="utf-8").write(s)
    return p


def txt(s, y="h-150", size=72, color="white", extra=""):
    return ("drawtext=fontfile=%s:textfile=%s:fontsize=%d:fontcolor=%s:borderw=7:bordercolor=black:"
            "x=(w-text_w)/2:y=%s:expansion=none%s" % (F, tf(s), size, color, y, extra))


def zoom(z, cx, cy):
    w, h = int(W / z) // 2 * 2, int(H / z) // 2 * 2
    x, y = max(0, min(W - w, cx - w // 2)), max(0, min(H - h, cy - h // 2))
    return "crop=%d:%d:%d:%d,scale=%d:%d,setsar=1" % (w, h, x, y, W, H)


VCARA = (180, 502)      # la foto de Vanoli (en el cuadro ya recortado, 1280x720)
SYLV = (850, 188)       # la cabeza de Sylvestre en el estudio de Radio 10
PULSO = "[pz];[%d:v]format=rgba,scale=w='trunc(iw*(1+0.04*abs(sin(2*PI*1.6*t)))/2)*2':h=-2:eval=frame[pb];[pz][pb]overlay=x=%d:y=%d:enable='between(t,%.2f,%.2f)':eval=frame"   # globo que late, al costado de la cabeza
MARCA = "drawtext=fontfile=%s:textfile=%s:fontsize=30:fontcolor=%s:borderw=3:bordercolor=black:x=w-text_w-28:y=h-52" % (F, tf("VARA LIBERTARIA"), AMA)


def zocalo(nombre, cargo):
    return ("drawbox=x=0:y=36:w=%d:h=86:color=%s@1:t=fill,drawbox=x=0:y=122:w=%d:h=44:color=black@0.85:t=fill,"
            "drawtext=fontfile=%s:textfile=%s:fontsize=56:fontcolor=black:x=24:y=48,"
            "drawtext=fontfile=%s:textfile=%s:fontsize=25:fontcolor=white:x=24:y=131" % (
                min(W, 60 + 33 * len(nombre)), AMA, min(W, 60 + 14 * len(cargo)), F, tf(nombre), FM, tf(cargo)))


_FK = {}


def _ancho(texto, size):
    if size not in _FK:
        _FK[size] = ImageFont.truetype(F, size)
    return _FK[size].getlength(texto)


def karaoke(palabras, desde=0.0, hasta=None, por=4, size=58, y=None):
    """14/12 (dueño): subtítulo karaoke: la línea en blanco y la palabra que se está diciendo, en amarillo.
    palabras = [(palabra, inicio, fin)] en segundos del audio; desde/hasta recortan (y corren el cero a 'desde')."""
    hasta = 1e9 if hasta is None else hasta
    pal = [(w.upper().strip(), a - desde, b - desde) for w, a, b in palabras if desde - 0.05 <= a < hasta and w.strip()]
    grupos, g = [], []
    for p in pal:
        g.append(p)
        if len(g) >= por or p[0].endswith((",", ".", "?", "!", ":")):
            grupos.append(g); g = []
    if g:
        grupos.append(g)
    y = y or "h-150"
    if isinstance(y, str) and y.startswith("h-"):
        y = H - int(y[2:])
    y = int(y)
    f = []
    for i, g in enumerate(grupos):
        ini = max(0, g[0][1])
        fin = (grupos[i + 1][0][1]) if i + 1 < len(grupos) else min(hasta - desde, g[-1][2] + 0.6)
        linea = " ".join(w for w, _, _ in g)
        sz = size
        while _ancho(linea, sz) > W - 80 and sz > 30:
            sz -= 4
        ancho = _ancho(linea, sz)
        x0 = (W - ancho) / 2
        fin = max(ini + 0.05, fin - 0.03)      # 15/12: que dos líneas nunca se vean a la vez en el corte
        en = "enable='between(t,%.2f,%.2f)'" % (ini, fin)
        # franja oscura detrás (que se lea aunque abajo haya letras del canal de origen)
        f.append("drawbox=x=%d:y=%d:w=%d:h=%d:color=black@0.6:t=fill:%s" % (x0 - 16, y - 10, ancho + 32, sz * 1.3 + 14, en))
        # 14/12: cada palabra se dibuja sola, en blanco y encima en amarillo cuando se dice: así coinciden exacto
        # (antes la línea entera y la palabra sola quedaban a distinta altura si había tildes: se veía "doble")
        for j, (w, a_, b_) in enumerate(g):
            off = _ancho(" ".join(x for x, _, _ in g[:j]) + (" " if j else ""), sz)
            b2 = g[j + 1][1] if j + 1 < len(g) else fin
            for col, e in (("white", en), (AMA, "enable='between(t,%.2f,%.2f)'" % (max(0, a_), b2))):
                f.append("drawtext=fontfile=%s:textfile=%s:fontsize=%d:fontcolor=%s:borderw=7:bordercolor=black:x=%d:y=%d:"
                         "y_align=baseline:expansion=none:%s" % (F, tf(w), sz, col, x0 + off, y + int(sz * 1.05), e))
    return ",".join(f) if f else "null"


def subs_de(clip_json, desde, hasta, por=4):
    return karaoke([(p[0], p[1], p[2]) for p in clip_json["palabras"]], desde, hasta, por)


segs = []


def run(nombre, args):
    out = os.path.join(TMP, "s%02d-%s.mp4" % (len(segs), nombre))
    sh(["ffmpeg", "-v", "error", "-y"] + args + ENC + [out])
    segs.append(out)
    return out


def con_voz(nombre, imagen_args, filtro_v, voz_wav, extra_audio="", subt=None):
    """Bloque de locución: imagen + la voz (+ sonidos). subt = tiempos de las palabras → karaoke abajo."""
    d = dur(voz_wav)
    k = imagen_args.count("-i")
    if subt:
        filtro_v = filtro_v + "," + karaoke(subt, 0, d + 1, size=54, y="h-120")
    run(nombre, imagen_args + ["-i", voz_wav, "-filter_complex",
        "%s[v];[%d:a]aresample=%d[a0]%s" % (filtro_v, k, SR, extra_audio or ";[a0]anull[a]"),
        "-map", "[v]", "-map", "[a]", "-t", "%.2f" % d])


def congelado(src, seg, extra, frames):
    return "[0:v]trim=end_frame=1,%s,loop=%d:1:0,setpts=N/%d/TB%s" % (BASE0, frames, FPS, extra)


def kenburns(z0, z1, cx, cy, frames):
    """Zoom lento hacia un punto (sobre un congelado)."""
    return ("scale=%d:%d,zoompan=z='%.3f+(%.3f-%.3f)*on/%d':x='%d-iw/zoom/2':y='%d-ih/zoom/2':d=1:s=%dx%d:fps=%d" % (
        W * 2, H * 2, z0, z1, z0, frames, cx * 2, cy * 2, W, H, FPS))


def main():
    os.makedirs(TMP, exist_ok=True)
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    recursos()
    # 14/12 (dueño): los subtítulos y zócalos de abajo del canal de origen molestan debajo de los nuestros: se recorta el
    # 20% de abajo (y se mantiene 16:9). Radio 10: desde la izquierda (queda la foto de Vanoli y Sylvestre); Mitre: centrado.
    global VAN, BOL
    for nombre, src, x in (("van", VAN, "0"), ("bol", BOL, "iw*0.1")):
        dst = os.path.join(TMP, nombre + ".mp4")
        sh(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", "crop=iw*0.8:ih*0.8:%s:0,scale=%d:%d,setsar=1,fps=%d" % (x, W, H, FPS),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "aac", "-b:a", "192k", dst])
        if nombre == "van":
            VAN = dst
        else:
            BOL = dst
    vo, ti = voces()
    from vl import clips
    cat = {k: v for k, v, _ in clips.ranking(horas=72, reel=False)}
    cv = cat["clip-radio10-20261214-0826-0"]
    cb = cat["clip-mitre-20261214-0806-0"]

    # 1 · (14/12, dueño) NO hay placa al arranque: el video empieza directo con la voz. La "placa" es la MINIATURA,
    #     que se sube aparte a YouTube (ver miniatura()).

    # 2 · CONTEXTO (10-15 s): quién es, dónde lo dijo, por qué importa
    fr = int(dur(vo["contexto"]) * FPS) + 5
    tc = ti["contexto"]
    t_sy = next((a for w, a, b in tc if w.startswith("Gustavo")), 0.5)
    t_va = next((a for w, a, b in tc if w.startswith("Alejandro")), 3.5)
    t_fin = min(dur(vo["contexto"]) - 2.5, max(t_va + 1.5, t_sy + 3.5))   # el cuadro late al menos 3,5 s; después, zoom a Vanoli
    con_voz("contexto", ["-ss", "1", "-i", VAN, "-loop", "1", "-i", f"{TMP}/pauta.png"],
            "%s,%s%s,%s" % (congelado(VAN, 1, "", fr) + ",zoompan=z='if(lt(on,%d),1,min(1.9,1+0.9*(on-%d)/%d))':x='%d-iw/zoom/2':y='%d-ih/zoom/2':d=1:s=%dx%d:fps=%d" % (
                                     int(t_fin * FPS), int(t_fin * FPS), max(1, fr - int(t_fin * FPS)), VCARA[0], VCARA[1], W, H, FPS),
                               zocalo("ALEJANDRO VANOLI", "PRESIDENTE DEL BANCO CENTRAL DE CRISTINA (2014-2015)"),
                                 PULSO % (1, SYLV[0] + 75, 10, t_sy, t_fin),
                               MARCA),
            vo["contexto"], subt=ti["contexto"])

    # 3 · EL FRAGMENTO, completo y con subtítulos
    run("fragmento", ["-i", VAN, "-loop", "1", "-i", f"{TMP}/pauta.png", "-loop", "1", "-i", f"{TMP}/piensa.png", "-filter_complex",
        "[0:v]%s,%s%s,%s,%s[v];[0:a]aresample=%d[a]" % (
            BASE, zocalo("ALEJANDRO VANOLI", "RADIO 10 · 14/12"), PULSO % (1, SYLV[0] + 75, 10, 0, 8.0) + PULSO.replace('[pz];', '[pz2];', 1).replace('[pz][pb]', '[pz2][pb2]').replace('[pb]', '[pb2]') % (2, SYLV[0] + 90, 10, 9.0, 15.5), MARCA, subs_de(cv, 0, 17.9), SR),
        "-map", "[v]", "-map", "[a]", "-t", "17.9"])

    # 4 · REBOBINAR y repetir la frase, más cerca
    run("rebobina", ["-ss", "4.9", "-t", "2.2", "-i", VAN, "-i", f"{TMP}/scratch.wav", "-filter_complex",
        "[0:v]%s,%s,reverse,setpts=PTS/2.5,eq=saturation=0.3:contrast=1.2,noise=alls=25:allf=t,%s[v];"
        "[0:a]aresample=%d,areverse,atempo=2.5,volume=0.6[r];[1:a]aresample=%d[s];[r][s]amix=inputs=2:duration=first:normalize=0[a]" % (
            BASE, zoom(1.6, *VCARA), txt("<< REBOBINANDO", y="40", size=60), SR, SR),
        "-map", "[v]", "-map", "[a]"])
    for i, z in enumerate((1.9, 2.6)):
        run("repite%d" % i, ["-ss", "4.9", "-t", "2.15", "-i", VAN, "-filter_complex",
            "[0:v]%s,%s,%s,%s[v];[0:a]aresample=%d[a]" % (
                BASE, zoom(z, *VCARA), MARCA, txt("«DE INDEPENDIENTE NO TIENE NADA»", size=62, color=AMA), SR),
            "-map", "[v]", "-map", "[a]"])

    # 5 · CONGELADO + SELLO + música dramática
    run("sello", ["-ss", "6.9", "-i", VAN, "-i", f"{TMP}/sello.png", "-i", f"{TMP}/stamp.wav", "-i", f"{TMP}/drama.wav",
        "-filter_complex",
        "%s,%s,eq=saturation=0.5[f];[1:v]format=rgba,split[s1][s2];[s1]scale=iw*1.3:-2[sg];[s2]scale=iw*0.8:-2[sn];"
        "[f][sg]overlay=x=(W-w)/2:y=(H-h)/2+30:enable='between(t,0.36,0.44)':eof_action=repeat[f2];"
        "[f2][sn]overlay=x=(W-w)/2:y=(H-h)/2+30:enable='gte(t,0.44)':eof_action=repeat[v];"
        "[2:a]aresample=%d,adelay=420|420[s1a];[3:a]aresample=%d,volume=0.9[d];[s1a][d]amix=inputs=2:duration=longest:normalize=0,apad=whole_dur=2.8[a]" % (
            congelado(VAN, 1, "", 70), zoom(2.6, *VCARA), SR, SR),
        "-map", "[v]", "-map", "[a]", "-t", "2.8"])

    # 6 · EL REPASO (la chicana con datos): ficha propia de la marca, los cargos entran con un "ding"
    d = dur(vo["repaso"]); fr = int(d * FPS) + 5
    tr = ti["repaso"]
    t1 = next((a for w, a, b in tr if w.startswith("2014")), 2.2)        # cada cargo entra cuando la voz lo nombra
    t2 = next((a for w, a, b in tr if w.startswith("Alberto")), 7.0)
    t16 = next((a for w, a, b in tr if w.startswith("2016")), 5.0)
    t3 = next((a for w, a, b in reversed(tr) if w.lower().startswith("independiente")), d - 2.6)
    con_voz("repaso", ["-ss", "1", "-i", VAN, "-i", f"{TMP}/ding.wav"],
            "color=c=%s:s=%dx%d:r=%d:d=%.2f[bg];%s,%s,scale=420:-2,hue=s=0,pad=iw+16:ih+16:8:8:black,"
            "rotate=-0.05:c=none:ow=rotw(iw):oh=roth(ih)[m];[bg][m]overlay=50:170,"
            "drawtext=fontfile=%s:textfile=%s:fontsize=58:fontcolor=black:x=590:y=110,"
            "drawtext=fontfile=%s:textfile=%s:fontsize=44:fontcolor=black:x=590:y=190:enable='gte(t,%.2f)',"
            "drawtext=fontfile=%s:textfile=%s:fontsize=36:fontcolor=0x333333:x=590:y=240:enable='gte(t,%.2f)',"
            "drawtext=fontfile=%s:textfile=%s:fontsize=44:fontcolor=0xD01E1E:x=590:y=295:enable='gte(t,%.2f)',"
            "drawtext=fontfile=%s:textfile=%s:fontsize=30:fontcolor=0x333333:x=590:y=352:enable='gte(t,%.2f)',"
            "drawtext=fontfile=%s:textfile=%s:fontsize=44:fontcolor=black:x=590:y=412:enable='gte(t,%.2f)',"
            "drawtext=fontfile=%s:textfile=%s:fontsize=36:fontcolor=0x333333:x=590:y=462:enable='gte(t,%.2f)',"
            "drawtext=fontfile=%s:textfile=%s:fontsize=56:fontcolor=0xD01E1E:x=590:y=530:enable='gte(t,%.2f)'" % (
                AMA, W, H, FPS, d, congelado(VAN, 1, "", fr), zoom(2.6, *VCARA), F, tf("¿INDEPENDIENTE?"),
                F, tf("2014-2015"), t1, F, tf("PRESIDENTE DEL BANCO CENTRAL · CRISTINA"), t1,
                F, tf("2016 · PROCESADO POR DÓLAR FUTURO"), t16, F, tf("JUNTO A CRISTINA Y KICILLOF"), t16,
                F, tf("2019-2021"), t2, F, tf("JEFE DE LA ANSES · ALBERTO"), t2,
                F, tf("MUY INDEPENDIENTE"), t3),
            vo["repaso"], subt=tr,
            extra_audio=";[1:a]aresample=%d,volume=0.8,asplit=2[x1][x2];[x1]adelay=%d|%d[d1];[x2]adelay=%d|%d[d2];"
                        "[a0][d1][d2]amix=inputs=3:duration=first:normalize=0[a]" % (SR, t1 * 1000, t1 * 1000, t2 * 1000, t2 * 1000))

    # 7 · PUENTE al otro fragmento
    fr = int(dur(vo["puente"]) * FPS) + 5
    con_voz("puente", ["-ss", "2", "-i", BOL],
            "%s,%s,%s,%s" % (congelado(BOL, 2, "", fr), kenburns(1.0, 1.15, 640, 360, fr),
                             zocalo("JAVIER BOLZICO", "PRESIDENTE DE ADEBA (BANCOS ARGENTINOS) · RADIO MITRE"), MARCA),
            vo["puente"], subt=ti["puente"])

    # 8 · EL OTRO FRAGMENTO
    run("bolzico", ["-ss", "6.0", "-t", "16.6", "-i", BOL, "-filter_complex",
        "[0:v]%s,%s,%s,%s[v];[0:a]aresample=%d[a]" % (
            BASE, zocalo("JAVIER BOLZICO", "PRESIDENTE DE ADEBA · RADIO MITRE · 14/12"), MARCA, subs_de(cb, 6.0, 22.6), SR),
        "-map", "[v]", "-map", "[a]"])

    # 9 · "EN EL PASADO" x2, cada vez más cerca de la cara de Vanoli (montaje: lo que dice uno, sobre la cara del otro)
    run("rebobina2", ["-ss", "18.6", "-t", "1.9", "-i", BOL, "-i", f"{TMP}/scratch.wav", "-filter_complex",
        "[0:v]%s,reverse,setpts=PTS/2.5,eq=saturation=0.3:contrast=1.2,noise=alls=25:allf=t,%s[v];"
        "[0:a]aresample=%d,areverse,atempo=2.5,volume=0.6[r];[1:a]aresample=%d[s];[r][s]amix=inputs=2:duration=first:normalize=0[a]" % (
            BASE, txt("<< REBOBINANDO", y="40", size=60), SR, SR),
        "-map", "[v]", "-map", "[a]"])
    for i, z in enumerate((1.8, 2.8)):
        run("pasado%d" % i, ["-ss", "20.75", "-t", "1.75", "-i", BOL, "-ss", "1", "-i", VAN, "-filter_complex",
            "[1:v]trim=end_frame=1,%s,%s,loop=60:1:0,setpts=N/%d/TB%s,%s[v];[0:a]aresample=%d[a]" % (
                BASE0, zoom(z, *VCARA), FPS, ",hue=s=0" if i else "", txt("«COMO HA OCURRIDO EN EL PASADO»", size=60, color=AMA), SR),
            "-map", "[v]", "-map", "[a]", "-t", "1.75"])

    # 10 · REMATE
    d = dur(vo["remate"]); fr = int(d * FPS) + 20
    run("remate", ["-ss", "1", "-i", VAN, "-i", vo["remate"], "-i", f"{TMP}/boing.wav", "-filter_complex",
        "%s,%s,eq=brightness=-0.15,%s,%s[v];[1:a]aresample=%d[vo];[2:a]aresample=%d,adelay=%d|%d[b];"
        "[vo][b]amix=inputs=2:duration=longest:normalize=0,apad=whole_dur=%.2f[a]" % (
            congelado(VAN, 1, "", fr), kenburns(2.2, 3.0, *VCARA, fr), karaoke(ti["remate"], 0, d + 0.6, size=70, y="h-170"),
            MARCA, SR, SR, int(d * 1000) - 250, int(d * 1000) - 250, d + 0.6),
        "-map", "[v]", "-map", "[a]", "-t", "%.2f" % (d + 0.6)])

    # 11 · CALLBACK + CIERRE
    run("callback", ["-ss", "11.4", "-t", "2.5", "-i", VAN, "-filter_complex",
        "[0:v]%s,%s,%s[v];[0:a]aresample=%d[a]" % (BASE, zoom(2.0, *VCARA), txt("«SALTANDO Y ABRAZÁNDOSE COMO MILITANTES»", size=54, color=AMA), SR),
        "-map", "[v]", "-map", "[a]"])
    # 12 · CIERRE: solo el logo animado de los reels, sin voz
    sh(["ffmpeg", "-v", "error", "-y", "-ss", "2.4", "-i", segs[-1], "-frames:v", "1", f"{TMP}/fondo_fin.jpg"])
    cierre_logo(f"{TMP}/fin", 2.4, f"{TMP}/fondo_fin.jpg")
    run("cierre", ["-framerate", str(FPS), "-i", f"{TMP}/fin_f/%03d.jpg", "-f", "lavfi", "-t", "2.4", "-i", "anullsrc=r=%d:cl=stereo" % SR,
                   "-map", "0:v", "-map", "1:a", "-t", "2.4"])

    inp = []
    for x in segs:
        inp += ["-i", x]
    n = len(segs)
    # 14/12 (dueño): "todo activo": música por debajo de TODO el informe (nunca hay aire muerto); baja sola cuando alguien habla
    fc = ("".join("[%d:v][%d:a]" % (i, i) for i in range(n)) + "concat=n=%d:v=1:a=1[v][a0];" % n +
          "[a0]asplit=2[voz][llave];[%d:a]aresample=%d,volume=0.32[mus];"
          "[mus][llave]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[musd];"
          "[voz][musd]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]" % (n, SR))
    sh(["ffmpeg", "-v", "error", "-y"] + inp + ["-stream_loop", "-1", "-i", MUSICA, "-filter_complex", fc,
        "-map", "[v]", "-map", "[a]"] + ENC + ["-movflags", "+faststart", SALIDA])
    print("LISTO", SALIDA, "%.1f s" % dur(SALIDA))
    print("MINIATURA", miniatura(SALIDA.replace(".mp4", "-miniatura.jpg")))


if __name__ == "__main__":
    main()
