# -*- coding: utf-8 -*-
"""
PORTADAS (guía maestra v5.2 §4): una 16:9 y una 9:16 por video.
  16:9 → contraste panorámico: a la izquierda el opositor EN GRIS (cuadro del clip con la expresión propicia), a la
         derecha la realidad EN COLOR; el gancho en 2 líneas abajo sobre base oscura; la frase de él, corta, arriba.
  9:16 → apilada nativa: gancho amarillo arriba (zona segura), el choque al centro (él gris / la realidad color) y la
         zona de abajo despejada (ahí van los botones de la app).
Regla 3-2-1: hasta 3 palabras de golpe, 2 elementos (cara + prueba), 1 contraste fuerte. Las caras salen de cuadros de los
clips (nunca inventadas). test_movil(): la achica al 25% para ver si el gancho se lee en el celular.
"""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance, ImageFilter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUENTES = os.path.join(RAIZ, "motor", "fuentes")
LOGO = os.path.join(RAIZ, "motor", "logo.png")
AMA, BLA, NEG, ROJO = (255, 212, 0), (255, 255, 255), (0, 0, 0), (215, 25, 35)


def f(z, nombre="anton.ttf"):
    return ImageFont.truetype(os.path.join(FUENTES, nombre), z)


Image.MAX_IMAGE_PIXELS = 60_000_000


def logo_redondo(tam):
    """El logo de Vara Libertaria redondo con aro amarillo (guía v5.2: siempre arriba a la izquierda)."""
    lg = Image.open(LOGO).convert("RGBA").resize((tam - 8, tam - 8), Image.LANCZOS)
    m = Image.new("L", lg.size, 0); ImageDraw.Draw(m).ellipse((0, 0, lg.width - 1, lg.height - 1), fill=255); lg.putalpha(m)
    aro = Image.new("RGBA", (tam, tam), (0, 0, 0, 0)); ImageDraw.Draw(aro).ellipse((0, 0, tam - 1, tam - 1), fill=AMA + (255,))
    aro.alpha_composite(lg, (4, 4))
    return aro


def _poner_logo(lienzo, tam, x=24, y=22):
    lg = logo_redondo(tam)
    lienzo.paste(lg, (x, y), lg)


def cuadro(video, seg, recorte=None):
    """Un cuadro del clip (la expresión elegida); recorte = (x, y, w, h) en proporciones."""
    tmp = "/tmp/_cuadro_%d.jpg" % (abs(hash((video, seg))) % 10 ** 8)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % seg, "-i", video, "-frames:v", "1", tmp], check=True)
    im = Image.open(tmp).convert("RGB")
    if recorte:
        x, y, w, h = recorte
        im = im.crop((int(x * im.width), int(y * im.height), int((x + w) * im.width), int((y + h) * im.height)))
    return im


def _gris(im):
    g = ImageOps.grayscale(im).convert("RGB")
    return ImageEnhance.Contrast(g).enhance(1.25)


def _color(im):
    return ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.12)).enhance(1.25)


def _texto_ajustado(d, texto, ancho, z0, minimo=40):
    z = z0
    while d.textlength(texto, font=f(z)) > ancho and z > minimo:
        z -= 4
    return f(z)


def _logo(lienzo, x, y, alto):
    try:
        lg = Image.open(LOGO).convert("RGBA")
        lg = lg.resize((int(lg.width * alto / lg.height), alto))
        lienzo.paste(lg, (x - (lg.width if x < 0 else 0) + (lienzo.width if x < 0 else 0), y), lg)
    except Exception:
        pass


def _frase(d, texto, x, y, ancho, z=46):
    """La frase de él, corta y entre comillas, sobre un cartel blanco (como un subtítulo pegado)."""
    fz = _texto_ajustado(d, texto, ancho, z, 28)
    tw = d.textlength(texto, font=fz)
    d.rectangle((x - 14, y - 8, x + tw + 14, y + fz.size + 18), fill=BLA)
    d.text((x, y), texto, font=fz, fill=NEG)


def portada_16x9(destino, opositor, realidad, gancho, frase=None, sello=None):
    """opositor/realidad: imágenes PIL (cuadros de los clips). gancho: 1-2 líneas (máx. ~3 palabras de golpe)."""
    W, H = 1280, 720
    lienzo = Image.new("RGB", (W, H), (12, 12, 16))
    izq = ImageOps.fit(_gris(opositor), (700, H), centering=(0.5, 0.1))
    der = ImageOps.fit(_color(realidad), (720, H), centering=(0.5, 0.3))
    lienzo.paste(der, (W - 720, 0))
    # la izquierda corta en diagonal sobre la derecha, con una franja amarilla en el corte
    masc = Image.new("L", (W, H), 0)
    ImageDraw.Draw(masc).polygon([(0, 0), (690, 0), (560, H), (0, H)], fill=255)
    lienzo.paste(izq, (0, 0), masc.crop((0, 0, 700, H)))
    d = ImageDraw.Draw(lienzo)
    d.polygon([(690, 0), (706, 0), (576, H), (560, H)], fill=AMA)
    # base oscura abajo con el gancho (2 líneas máximo)
    sombra = Image.new("L", (W, 260), 0)
    for y in range(260):
        ImageDraw.Draw(sombra).line((0, y, W, y), fill=int(235 * min(1, y / 120)))
    lienzo.paste(Image.new("RGB", (W, 260), (8, 8, 10)), (0, H - 260), sombra)
    d = ImageDraw.Draw(lienzo)
    lineas = gancho if isinstance(gancho, list) else [gancho]
    y = H - 40 - len(lineas) * 108
    for i, l in enumerate(lineas[:2]):
        fz = _texto_ajustado(d, l.upper(), W - 80, 112)
        d.text((40, y), l.upper(), font=fz, fill=AMA if i == 0 else BLA, stroke_width=6, stroke_fill=NEG)
        y += fz.size + 8
    if frase:   # sobre el pecho, nunca sobre la cara
        _frase(d, "“%s”" % frase.upper(), 34, H - 40 - min(2, len(lineas)) * 108 - 86, 520, 40)
    if sello:
        fs = f(44)
        tw = d.textlength(sello.upper(), font=fs)
        capa = Image.new("RGBA", (int(tw) + 40, 80), (0, 0, 0, 0)); dc = ImageDraw.Draw(capa)
        dc.rounded_rectangle((3, 3, tw + 37, 77), 10, outline=(40, 200, 90, 255), width=6, fill=(0, 0, 0, 150))
        dc.text((20, 10), sello.upper(), font=fs, fill=(40, 200, 90, 255))
        capa = capa.rotate(-6, expand=True, resample=Image.BICUBIC)
        lienzo.paste(capa, (W - capa.width - 30, 30), capa)
    _poner_logo(lienzo, 96)
    lienzo.save(destino, quality=93)
    return destino


def portada_9x16(destino, opositor, realidad, gancho, frase=None):
    """Apilada: gancho arriba (zona segura), él en gris arriba del choque, la realidad en color abajo, zona inferior libre."""
    W, H = 1080, 1920
    lienzo = Image.new("RGB", (W, H), (12, 12, 16))
    arriba = ImageOps.fit(_gris(opositor), (W, 720), centering=(0.5, 0.1))
    abajo = ImageOps.fit(_color(realidad), (W, 720), centering=(0.5, 0.3))
    lienzo.paste(arriba, (0, 470))
    lienzo.paste(abajo, (0, 1190))
    d = ImageDraw.Draw(lienzo)
    d.rectangle((0, 1182, W, 1198), fill=AMA)
    lineas = gancho if isinstance(gancho, list) else [gancho]
    y = 200          # arriba a la izquierda va el logo
    for i, l in enumerate(lineas[:2]):
        fz = _texto_ajustado(d, l.upper(), W - 80, 150)
        fz = f(min(fz.size, 150))
        tw = d.textlength(l.upper(), font=fz)
        d.text(((W - tw) / 2, y), l.upper(), font=fz, fill=AMA if i == 0 else BLA, stroke_width=7, stroke_fill=NEG)
        y += fz.size + 10
    if frase:
        _frase(d, "“%s”" % frase.upper(), 50, 1090, W - 100, 52)
    # zona de abajo (1820-1920) despejada: ahí van los botones de la app
    _poner_logo(lienzo, 150, 36, 36)
    lienzo.save(destino, quality=93)
    return destino


def test_movil(portada, destino=None):
    """La guía §4: achicada al 25% tiene que leerse el gancho. Devuelve la ruta de la versión chica para mirarla."""
    im = Image.open(portada)
    chica = im.resize((im.width // 4, im.height // 4), Image.LANCZOS)
    destino = destino or portada.replace(".jpg", "-25.jpg")
    chica.save(destino, quality=90)
    return destino


def elegir_cuadro(video, descripcion, n=8):
    """Gemini mira n cuadros del clip y elige el que mejor muestra 'descripcion' (la expresión propicia de alguien, o la
    prueba) y el recorte. Devuelve (segundo, (x, y, w, h)) o None."""
    import base64, json
    from fx import ia
    from vl.comun import cfg
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                               capture_output=True, text=True).stdout.strip() or 10)
    partes, segs = [], []
    for k in range(n):
        t = 0.4 + (dur - 0.8) * k / max(1, n - 1)
        tmp = "/tmp/_elige_%d.jpg" % k
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % t, "-i", video, "-frames:v", "1", "-vf", "scale=480:-2", tmp], check=True)
        partes += [{"text": "Cuadro %d (segundo %.1f):" % (k, t)},
                   {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(open(tmp, "rb").read()).decode()}}]
        segs.append(t)
    partes.append({"text": ("Elegí el cuadro que mejor muestra: %s. Para una portada: expresión fuerte y clara, cara visible, sin "
                            "nada tapándola. Si la persona o la cosa pedida NO aparece en ningún cuadro, devolvé {\"cuadro\": -1}. Marcá la caja de ESA persona (cabeza y hombros) o de la cosa que se ve, en el formato "
                            "box_2d de siempre: [ymin, xmin, ymax, xmax] normalizado a 0-1000. "
                            'JSON: {"cuadro": <n>, "box_2d": [ymin, xmin, ymax, xmax]}') % descripcion})
    try:
        j, _ = ia.llamar(cfg(), partes, tipo="texto", temperatura=0.2, timeout=120)
        if isinstance(j, list):
            j = j[0]
        if int(j.get("cuadro", 0)) < 0:
            return "no_esta"
        k = max(0, min(len(segs) - 1, int(j["cuadro"])))
        y0, x0, y1, x1 = [max(0.0, min(1000.0, float(v))) / 1000 for v in j["box_2d"]]
        if x1 - x0 < 0.03 or y1 - y0 < 0.03:
            return segs[k], None
        # se agranda la caja para que entren hombros/contexto, con proporción 4:3 aprox., y se recorta al cuadro
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        w = max(0.30, min(1.0, (x1 - x0) * 1.8))
        h = max(0.40, min(1.0, w * 16 / 9 * 0.75))
        x = max(0.0, min(1 - w, cx - w / 2)); y = max(0.0, min(1 - h, cy - h * 0.42))
        return segs[k], (x, y, w, h)
    except Exception as e:
        print("elegir_cuadro: %s" % str(e)[:150])
        return None


def _norm(t):
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFD", (t or "").lower()) if unicodedata.category(ch) != "Mn")


def otros_clips_de(persona, cat, cat_video, excluir=()):
    """Dueño 15/12: si el personaje no está en el clip, se lo busca en OTROS videos donde aparezca (más nuevos primero)."""
    if not persona or not cat:
        return []
    claves = [w for w in _norm(persona).split() if len(w) > 3]
    out = []
    for cid, v in sorted(cat.items(), key=lambda kv: kv[1].get("fecha") or "", reverse=True):
        if cid in excluir or not v.get("video"):
            continue
        q = _norm(" ".join(str(v.get(k) or "") for k in ("quien", "titulo")))
        if claves and all(w in q for w in claves[-1:]):
            try:
                ruta = cat_video(cid)
            except Exception:
                continue
            if ruta and os.path.exists(ruta):
                out.append(ruta)
    return out[:4]


def _cuadro_de(parte, defecto, cat, cat_video):
    """La imagen de 'parte' ({"clip", "persona", "expresion"/"que_se_ve"}): primero su clip; si ahí no está la persona
    (o no hay clip), los otros videos donde aparece."""
    desc = parte.get("expresion") or parte.get("que_se_ve") or defecto
    if parte.get("persona"):
        desc = "%s — %s" % (parte["persona"], desc)
    rutas = []
    if parte.get("clip"):
        try:
            rutas.append(cat_video(parte["clip"]))
        except Exception:
            pass
    rutas += otros_clips_de(parte.get("persona"), cat, cat_video, excluir=(parte.get("clip"),))
    for r in rutas:
        if not r or not os.path.exists(r):
            continue
        e = elegir_cuadro(r, desc)
        if e == "no_esta":
            print("portada: %s no aparece en %s, busco en otro video" % (parte.get("persona") or desc[:30], os.path.basename(r)))
            continue
        e = e or (1.0, None)
        return cuadro(r, e[0], e[1])
    return None


def portadas_del_video(carpeta, nombre, mini, cat_video, cat=None):
    """Arma las dos portadas desde la escaleta: mini = {"gancho": [l1, l2], "frase": "...",
    "opositor": {"clip", "persona", "expresion"}, "realidad": {"clip", "persona", "que_se_ve"}}. cat_video(cid) → ruta del video.
    Devuelve las rutas (y las de 25% para el test)."""
    op, re_ = mini.get("opositor") or {}, mini.get("realidad") or {}
    im1 = _cuadro_de(op, "la cara del que habla con la expresión más fuerte", cat, cat_video)
    im2 = _cuadro_de(re_, "la prueba de lo que se cuenta", cat, cat_video)
    if im1 is None or im2 is None:
        print("portadas: falta la imagen de %s" % ("el opositor" if im1 is None else "la realidad"))
        return []
    g = mini.get("gancho") or [mini.get("titular") or ""]
    a = portada_16x9(os.path.join(carpeta, nombre + "-portada-16x9.jpg"), im1, im2, g, frase=mini.get("frase"))
    b = portada_9x16(os.path.join(carpeta, nombre + "-portada-9x16.jpg"), im1, im2, g, frase=mini.get("frase"))
    return [a, b, test_movil(a), test_movil(b)]
