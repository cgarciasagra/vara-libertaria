# -*- coding: utf-8 -*-
"""INFORME 14/12 · Milei en el G20 de Miami (prueba del formato con las reglas nuevas del dueño; NO publica).
Gancho en gris con lo nuestro en color · nunca se frena · modo pauta en el pecho mientras se cita lo que dijo · subtítulo
irónico · antes y después · zoom brusco · último momento · karaoke · música abajo · cierre con logo · miniatura con fórmula.

Lo de Radio 10 (mañana): no hay video (YouTube frenó la notebook), así que su frase va como CITA escrita con hora y fuente,
sobre la imagen de su propio estudio de esa mañana; no se inventa nada."""
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prueba_informe as P
from fx import apariciones as A

RAIZ, TMP = P.RAIZ, os.path.join(P.RAIZ, "_g20")
P.TMP = TMP
os.makedirs(TMP, exist_ok=True)
W, H, FPS, SR, F = P.W, P.H, P.FPS, P.SR, P.F
AMA_T = (255, 212, 0, 255); ROJO = (215, 25, 35, 255); NEG = (0, 0, 0, 255); BLA = (255, 255, 255, 255); VERDE = (40, 200, 90, 255)
SALIDA = os.path.join(RAIZ, "datos/pruebas/informe-g20-14-12.mp4")
SRC = {"obs": "clips/_auto/clip-observador-20261214-1557-0.mp4", "viale": "clips/_auto/clip-rivadavia-20261214-1621-2.mp4",
       "amoroso": "clips/_auto/clip-rivadavia-20261214-1620-0.mp4", "r10": "clips/_auto/clip-radio10-20261214-0826-0.mp4"}   # Sylvestre en cámara (misma mañana)
# recorte: se saca la franja de abajo de cada canal (sus letras molestan debajo de nuestros subtítulos)
CROP = {"obs": "crop=iw*0.84:ih*0.84:iw*0.08:0", "viale": "crop=iw*0.84:ih*0.84:iw*0.08:0",
        "amoroso": "crop=iw*0.84:ih*0.84:iw*0.08:0", "r10": "crop=iw*0.8:ih*0.8:0:0"}
OBS_PECHO, VIALE_CARA, SYLV_PECHO = (640, 400), (190, 215), (850, 500)

P.VOZ = "Fenrir"
P.LOCUCION = {
    "contexto": "Esta mañana, en Radio 10, se burlaban de Milei: decían que en Miami no tenía ni una bilateral y que estaba "
                "desesperado por conseguir una foto con Trump. Bueno. A la tarde salió la foto oficial del G20.",
    "antes": "Y ojo, que hace dos años, en la foto de cierre del G20 de Río, Milei ni siquiera estuvo. Esta vez, miren dónde quedó.",
    "puente": "Y después de la foto, el discurso: Milei habló de desregular, delante de los líderes del mundo.",
    "remate": "Desesperado por una foto, decían. La foto la consiguió. Lo que todavía no consigue Radio 10 es una bilateral con la realidad.",
}
segs = P.segs


def fA(z):
    return ImageFont.truetype(F, z)


def ease(x):
    x = max(0, min(1, x)); return 1 - (1 - x) ** 3


def back(x):
    x = max(0, min(1, x)); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2


def capas(nombre, dur, dibujar):
    carp = os.path.join(TMP, "c_" + nombre); os.makedirs(carp, exist_ok=True)
    for i in range(int(dur * FPS) + 1):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dibujar(im, ImageDraw.Draw(im), i / FPS)
        im.save(os.path.join(carp, "%03d.png" % i), compress_level=1)
    return os.path.join(carp, "%03d.png")


def wav(nombre, y):
    p = os.path.join(TMP, nombre + ".wav"); A._wav(p, y); return p


def tt(s):
    return np.arange(int(SR * s)) / SR


rng = np.random.default_rng(5)
SND = {
    "golpe": wav("golpe", 0.8 * np.sin(2 * np.pi * (70 - 30 * tt(0.35)) * tt(0.35)) * np.exp(-10 * tt(0.35)) + 0.2 * rng.standard_normal(len(tt(0.35))) * np.exp(-50 * tt(0.35))),
    "marcador": wav("marcador", 0.25 * np.convolve(rng.standard_normal(len(tt(0.45))), np.ones(6) / 6, "same") * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * tt(0.45)))),
    "whoosh": wav("whoosh", 0.4 * np.convolve(rng.standard_normal(len(tt(0.5))), np.ones(20) / 20, "same") * np.sin(np.pi * tt(0.5) / 0.5) ** 2),
    "jingle": wav("jingle", np.concatenate([0.3 * np.sin(2 * np.pi * fr * tt(0.16)) * np.exp(-6 * tt(0.16)) for fr in (784, 988, 1175, 1568)])),
    "click": wav("click", 0.2 * np.exp(-90 * tt(0.06)) * np.sign(np.sin(2 * np.pi * 900 * tt(0.06)))),
    "pip": A.pip_wav(os.path.join(TMP, "pip.wav")),
    "ding": wav("ding", 0.35 * (np.sin(2 * np.pi * 1320 * tt(0.8)) + 0.5 * np.sin(2 * np.pi * 2640 * tt(0.8))) * np.exp(-4 * tt(0.8))),
}


def preparar():
    for k, src in SRC.items():
        dst = os.path.join(TMP, k + ".mp4")
        if not os.path.exists(dst):
            P.sh(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(RAIZ, src), "-vf", "%s,scale=%d:%d,setsar=1,fps=%d" % (CROP[k], W, H, FPS),
                  "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "aac", "-b:a", "192k", dst])
    return {k: os.path.join(TMP, k + ".mp4") for k in SRC}


def con_capa(nombre, ins, vbase, capa, sonidos, audio_base="0:a", dur=None):
    """ins: entradas de video (lista de args); vbase: filtro que deja [b]; capa: patrón de PNGs; sonidos: [(clave, s)]."""
    out = os.path.join(TMP, "s%02d-%s.mp4" % (len(segs), nombre))
    args = list(ins) + ["-framerate", str(FPS), "-i", capa]
    nk = args.count("-i")
    for k, _ in sonidos:
        args += ["-i", SND[k]]
    fc = vbase + ";[b][%d:v]overlay=0:0:eof_action=pass[v]" % (nk - 1)
    fc += A.mezcla_sonidos(audio_base, [(nk + j, s) for j, (_, s) in enumerate(sonidos)], nk)
    P.sh(["ffmpeg", "-v", "error", "-y"] + args + ["-filter_complex", fc, "-map", "[v]", "-map", "[a]"] + (["-t", "%.2f" % dur] if dur else []) + P.ENC + [out])
    segs.append(out)


def caja_modo(im, d, t, x0, y0, t_on):
    """MODO PAUTA en el pecho, sin frenar nada: entra con rebote, el interruptor se prende."""
    s = back((t - 0.0) / 0.25)
    bw, bh = int(300 * s), int(120 * s)
    if bw < 20:
        return
    d.rounded_rectangle((x0 - bw // 2, y0 - bh // 2, x0 + bw // 2, y0 + bh // 2), 16, fill=(15, 15, 15, 230), outline=AMA_T, width=4)
    if s < 0.95:
        return
    xa, ya = x0 - 140, y0 - 52
    d.text((xa + 14, ya + 6), "MODO PAUTA", font=fA(40), fill=BLA)
    on = t > t_on
    k = ease((t - t_on) / 0.2) if on else 0
    sx, sy = xa + 14, ya + 58
    d.rounded_rectangle((sx, sy, sx + 96, sy + 42), 21, fill=VERDE if on else (120, 120, 120, 255))
    cx = sx + 21 + 54 * k
    d.ellipse((cx - 17, sy + 4, cx + 17, sy + 38), fill=BLA)
    d.text((sx + 112, sy), "ACTIVADO" if on else "OFF", font=fA(38), fill=VERDE if on else (150, 150, 150, 255))


def main():
    V = preparar()
    P.recursos()
    vo, ti = P.voces()
    from vl import clips
    cat = {k: v for k, v, _ in clips.ranking(horas=72, reel=False)}
    pal = lambda cid: [(p[0], p[1], p[2]) for p in cat[cid]["palabras"]]
    p_obs, p_viale, p_amo = pal("clip-observador-20261214-1557-0"), pal("clip-rivadavia-20261214-1621-2"), pal("clip-rivadavia-20261214-1620-0")

    # 0 · GANCHO (2,6 s): EN GRIS "se lo ve a Milei atrás de Donald Trump"; EN COLOR, lo nuestro: el sello "FOTO CONSEGUIDA"
    def g_sello(im, d, t):
        if t < 0.9:
            return
        s = back((t - 0.9) / 0.2)
        sz = max(10, int(118 * (2.2 - 1.2 * min(1, s))))
        lbl = "FOTO CONSEGUIDA"
        w_ = d.textlength(lbl, font=fA(sz))
        capa_ = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dc = ImageDraw.Draw(capa_)
        dc.rounded_rectangle(((W - w_) / 2 - 30, 300 - 20, (W + w_) / 2 + 30, 300 + sz + 30), 20, outline=(40, 210, 90, 255), width=12)
        dc.text(((W - w_) / 2, 300), lbl, font=fA(sz), fill=(40, 210, 90, 255))
        im.alpha_composite(capa_.rotate(-6, resample=Image.BICUBIC, center=(W / 2, 360)))
        d.text((40, 40), "y en Radio 10 decían que estaba «desesperado» por una...", font=fA(40), fill=AMA_T, stroke_width=5, stroke_fill=NEG)
    capa = capas("gancho", 2.6, g_sello)
    con_capa("gancho", ["-ss", "18.4", "-t", "2.6", "-i", V["obs"]],
             "[0:v]hue=s=0,eq=contrast=1.1[b]", capa, [("golpe", 0.9)])

    # 1 · CONTEXTO: estudio de Radio 10 de esa mañana; MODO PAUTA en el pecho de Sylvestre MIENTRAS se cita lo que dijeron;
    #     la cita (escrita, con hora y fuente) y su tachón cuando la voz dice "a la tarde salió la foto oficial"
    d = P.dur(vo["contexto"]); tc = ti["contexto"]
    t_cita = next((a for w, a, b in tc if w.startswith("decían")), 2.5)
    t_tarde = next((a for w, a, b in tc if w.startswith("tarde")), d - 2.5)
    def ctx(im, d_, t):
        if t > t_cita - 0.3:
            caja_modo(im, d_, t - (t_cita - 0.3), 770, 520, 0.9)      # en el pecho de Sylvestre (cuadro ya encuadrado)
        if t > t_cita:
            a = min(1, (t - t_cita) / 0.25)
            x0, y0 = 24, 120
            d_.rounded_rectangle((x0, y0, x0 + 470, y0 + 170), 14, fill=(250, 250, 245, int(240 * a)))
            if a >= 1:
                d_.text((x0 + 18, y0 + 12), "RADIO 10 · ESTA MAÑANA, 10:06", font=fA(24), fill=ROJO)
                d_.text((x0 + 18, y0 + 44), "«UNA BILATERAL CONFIRMADA,", font=fA(34), fill=NEG)
                d_.text((x0 + 18, y0 + 84), "PERO NI UNA. DESESPERADO POR", font=fA(34), fill=NEG)
                d_.text((x0 + 18, y0 + 124), "BUSCAR UNA FOTO CON TRUMP»", font=fA(34), fill=NEG)
                if t > t_tarde:
                    k = ease((t - t_tarde) / 0.4)
                    d_.line([(x0 + 10, y0 + 150), (x0 + 10 + 450 * k, y0 + 60)], fill=ROJO, width=12)
    capa = capas("ctx", d, ctx)
    con_capa("contexto", ["-ss", "3", "-i", V["r10"], "-i", vo["contexto"]],
             "[0:v]trim=end_frame=1,loop=%d:1:0,setpts=N/%d/TB,zoompan=z='1.45+0.08*on/%d':x='760-iw/zoom/2':y='330-ih/zoom/2':d=1:s=%dx%d:fps=%d,%s,%s[b]"
             % (int(d * FPS) + 5, FPS, int(d * FPS) + 5, W, H, FPS, P.MARCA, P.karaoke(tc, 0, d + 1, size=52, y="h-95")),
             capa, [("pip", t_cita - 0.3), ("click", t_cita + 0.6), ("marcador", t_tarde)], audio_base="1:a", dur=d)

    # 2 · EL FRAGMENTO: la foto oficial, contada en El Observador
    P.run("observador", ["-ss", "10.3", "-t", "19.6", "-i", V["obs"], "-filter_complex",
          "[0:v]%s,%s,%s[v];[0:a]aresample=%d[a]" % (P.zocalo("LA FOTO OFICIAL DEL G20", "EL OBSERVADOR 107.9 · 14/12"), P.MARCA,
                                                       P.karaoke(p_obs, 10.3, 29.9), SR), "-map", "[v]", "-map", "[a]"])

    # 3 · ANTES Y DESPUÉS: Río 2024 (no estuvo en la foto de cierre) / Miami 2026 (atrás de Trump)
    d = P.dur(vo["antes"]); ta = ti["antes"]
    t_esta = next((a for w, a, b in ta if w.startswith("Esta")), d * 0.6)
    def antdes(im, d_, t):
        izq = Image.new("RGBA", (W // 2, H), (25, 25, 25, 255)); di = ImageDraw.Draw(izq)
        di.text((40, 150), "G20 RÍO · 2024", font=fA(62), fill=(170, 170, 170, 255))
        di.text((40, 250), "FOTO DE CIERRE:", font=fA(50), fill=BLA)
        di.text((40, 315), "MILEI NO ESTUVO", font=fA(70), fill=ROJO)
        di.text((40, 420), "Fuente: Perfil, 19/11/2024", font=fA(22), fill=(150, 150, 150, 255))
        k = ease(t / 0.5)
        im.alpha_composite(izq.crop((W // 2 - int(W // 2 * k), 0, W // 2, H)), (0, 0))
        if t > t_esta:
            k2 = ease((t - t_esta) / 0.4)
            d_.rectangle((W // 2 - 5, 0, W // 2 + 5, H), fill=AMA_T)
            if k2 >= 1:
                d_.rounded_rectangle((W // 2 + 30, 120, W // 2 + 560, 210), 12, fill=AMA_T)
                d_.text((W // 2 + 50, 128), "G20 MIAMI · 2026", font=fA(64), fill=NEG)
                d_.text((W // 2 + 40, 560), "ATRÁS DE TRUMP", font=fA(84), fill=(40, 210, 90, 255), stroke_width=7, stroke_fill=NEG)
    capa = capas("antes", d, antdes)
    con_capa("antes", ["-ss", "21.0", "-i", V["obs"], "-i", vo["antes"]],
             "[0:v]trim=end_frame=1,crop=640:720:0:0,scale=760:-2,crop=640:720:60:0,pad=1280:720:640:0:black,setsar=1,loop=%d:1:0,setpts=N/%d/TB,%s,%s[b]" % (int(d * FPS) + 5, FPS, P.MARCA,
                                                                            P.karaoke(ta, 0, d + 1, size=50, y="h-110")),
             capa, [("whoosh", 0.0), ("whoosh", t_esta)], audio_base="1:a", dur=d)

    # 4 · VIALE: "o tuvo mucha suerte, o lo ubicaron muy bien" + ZOOM BRUSCO en "muy bien"
    # (sin zoom brusco: con modo pauta, antes/después y último momento ya está la dosis de apariciones)
    P.run("viale", ["-i", V["viale"], "-filter_complex",
          "[0:v]%s,%s,%s[v];[0:a]anull[a]" % (P.zocalo("JONATAN VIALE", "PAN Y CIRCO · RADIO RIVADAVIA · 14/12"),
                                              P.MARCA, P.karaoke(p_viale, 0, 10.4)), "-map", "[v]", "-map", "[a]", "-t", "10.4"])

    # 5 · PUENTE al discurso
    d = P.dur(vo["puente"])
    P.con_voz("puente", ["-ss", "6", "-i", V["amoroso"]],
              "[0:v]trim=end_frame=1,loop=%d:1:0,setpts=N/%d/TB,%s,%s" % (int(d * FPS) + 5, FPS, P.zocalo("EL DISCURSO EN EL G20", "MIAMI · 14/12"), P.MARCA),
              vo["puente"], subt=ti["puente"])

    # 6 · AMOROSO: lo que dijo Milei
    P.run("amoroso", ["-ss", "5.3", "-t", "17.4", "-i", V["amoroso"], "-filter_complex",
          "[0:v]%s,%s,%s[v];[0:a]aresample=%d[a]" % (P.zocalo("CAROLINA AMOROSO", "PERIODISTA · RADIO RIVADAVIA · 14/12"), P.MARCA,
                                                       P.karaoke(p_amo, 5.3, 22.7), SR), "-map", "[v]", "-map", "[a]"])

    # 7 · REMATE con ÚLTIMO MOMENTO irónico
    d = P.dur(vo["remate"]); tr = ti["remate"]
    t_ult = next((a for w, a, b in tr if w.startswith("Lo")), d * 0.5)
    def ultimo(im, d_, t):
        if t < t_ult:
            return
        k = ease((t - t_ult) / 0.4)
        x = int(-W + W * k)
        d_.rectangle((x, 470, x + W, 600), fill=(200, 20, 30, 240))
        d_.rectangle((x, 470, x + 320, 525), fill=BLA)
        d_.text((x + 16, 473), "ÚLTIMO MOMENTO", font=fA(44), fill=(200, 20, 30, 255))
        d_.text((x + 22, 532), "RADIO 10 PIDE UNA BILATERAL CON LA REALIDAD", font=fA(52), fill=BLA)
    capa = capas("remate", d + 1.2, ultimo)
    con_capa("remate", ["-ss", "3", "-i", V["r10"], "-i", vo["remate"]],
             "[0:v]trim=end_frame=1,loop=%d:1:0,setpts=N/%d/TB,zoompan=z='1.45+0.3*on/%d':x='%d-iw/zoom/2':y='%d-ih/zoom/2':d=1:s=%dx%d:fps=%d,%s[b]"
             % (int((d + 1.2) * FPS) + 5, FPS, int((d + 1.2) * FPS) + 5, 800, 300, W, H, FPS,
                P.karaoke(tr, 0, d + 0.6, size=58, y=130)),
             capa, [("jingle", t_ult)], audio_base="1:a", dur=d + 1.2)

    # 8 · CIERRE: solo el logo animado
    P.sh(["ffmpeg", "-v", "error", "-y", "-ss", "2", "-i", segs[-1], "-frames:v", "1", os.path.join(TMP, "fondo_fin.jpg")])
    P.cierre_logo(os.path.join(TMP, "fin"), 2.4, os.path.join(TMP, "fondo_fin.jpg"))
    P.run("cierre", ["-framerate", str(FPS), "-i", os.path.join(TMP, "fin_f/%03d.jpg"), "-f", "lavfi", "-t", "2.4", "-i", "anullsrc=r=%d:cl=stereo" % SR,
                     "-map", "0:v", "-map", "1:a", "-t", "2.4"])

    inp = []
    for x in segs:
        inp += ["-i", x]
    n = len(segs)
    fc = ("".join("[%d:v][%d:a]" % (i, i) for i in range(n)) + "concat=n=%d:v=1:a=1[v][a0];" % n +
          "[a0]asplit=2[voz][llave];[%d:a]aresample=%d,volume=0.32[mus];"
          "[mus][llave]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[musd];"
          "[voz][musd]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]" % (n, SR))
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    P.sh(["ffmpeg", "-v", "error", "-y"] + inp + ["-stream_loop", "-1", "-i", P.MUSICA, "-filter_complex", fc,
          "-map", "[v]", "-map", "[a]"] + P.ENC + ["-movflags", "+faststart", SALIDA])
    print("LISTO", SALIDA, "%.1f s" % P.dur(SALIDA))
    print("MINIATURA", miniatura(V))


def miniatura(V):
    """Fórmula del dueño: adelante el periodista militante (Sylvestre, del estudio de Radio 10), atrás Trump y Milei
    celebrando (fotos oficiales, licencia libre), titular corto y rimbombante. Sin palabras de doble sentido."""
    from PIL import ImageEnhance
    P.sh(["ffmpeg", "-v", "error", "-y", "-ss", "3", "-i", V["r10"], "-frames:v", "1", os.path.join(TMP, "m_r10.jpg")])
    fondo = Image.new("RGBA", (W, H), (12, 12, 20, 255))
    grad = Image.new("RGBA", (W, H)); dg = ImageDraw.Draw(grad)
    for y in range(H):
        dg.line([(0, y), (W, y)], fill=(20 + y // 12, 30 + y // 20, 80 + y // 10, 255))
    fondo.alpha_composite(grad)
    def pegar(im, alto, cx, brillo=1.0, borde=True):
        im = im.resize((int(im.width * alto / im.height), alto), Image.LANCZOS)
        if brillo != 1.0:
            im = ImageEnhance.Brightness(im).enhance(brillo)
        if borde:
            a = im.getchannel("A").filter(ImageFilter.MaxFilter(13))
            b = Image.new("RGBA", im.size, (255, 255, 255, 255)); b.putalpha(a)
            fondo.alpha_composite(b, (cx - im.width // 2, H - im.height))
        fondo.alpha_composite(im, (cx - im.width // 2, H - im.height))
    trump = P.recorte_persona("Donald Trump")
    milei = P.recorte_persona("Javier Milei")
    if trump is not None:
        pegar(trump, 470, 980, 0.8)
    if milei is not None:
        pegar(milei, 560, 1120, 1.0)
    # Sylvestre adelante a la izquierda, del estudio de Radio 10 (recorte del cuadro)
    sy = Image.open(os.path.join(TMP, "m_r10.jpg")).convert("RGB")
    sy = sy.crop((int(sy.width * 0.40), 0, int(sy.width * 0.82), int(sy.height * 0.8)))
    try:
        from vl import imagenes
        cortar = imagenes._rembg()
        sy = cortar(sy) if cortar else sy.convert("RGBA")
        sy = sy.crop(sy.getbbox())
    except Exception:
        sy = sy.convert("RGBA")
    pegar(sy, 600, 330, 1.0)
    dd = ImageDraw.Draw(fondo)
    dd.text((40, 30), "LA FOTO QUE", font=fA(110), fill=AMA_T, stroke_width=10, stroke_fill=NEG)
    dd.text((40, 150), "«NO IBA A CONSEGUIR»", font=fA(84), fill=BLA, stroke_width=9, stroke_fill=NEG)
    s = Image.new("RGBA", (420, 120), (0, 0, 0, 0)); ds = ImageDraw.Draw(s)
    ds.rounded_rectangle((5, 5, 415, 115), 16, outline=(40, 210, 90, 255), width=10)
    ds.text((210 - ds.textlength("CONSEGUIDA", font=fA(80)) / 2, 12), "CONSEGUIDA", font=fA(80), fill=(40, 210, 90, 255))
    fondo.alpha_composite(s.rotate(8, expand=True, resample=Image.BICUBIC), (760, 250))
    out = SALIDA.replace(".mp4", "-miniatura.jpg")
    fondo.convert("RGB").save(out, quality=92)
    return out


if __name__ == "__main__":
    main()
# relanzado 21:40
# relanzado 22:12
# relanzado 22:12
