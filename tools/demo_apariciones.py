# -*- coding: utf-8 -*-
"""DEMO (14/12): las apariciones propuestas, una por una, sobre el clip de Vanoli en Radio 10, para que el dueño las vea.
Cada una dura lo necesario para LEERLA (regla del dueño) y suena al aparecer."""
import os, sys, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from fx import apariciones as A

F = os.path.join(RAIZ, "motor/fuentes/anton.ttf")
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
SRC = os.path.join(RAIZ, "clips/_auto/clip-radio10-20261214-0826-0.mp4")
TMP = "/tmp/demo_ap"
W, H, FPS, SR = 1280, 720, 25, 44100
AMA = (255, 212, 0, 255); ROJO = (215, 25, 35, 255); NEG = (0, 0, 0, 255); BLA = (255, 255, 255, 255)
VCARA = (180, 502)       # foto de Vanoli
SCARA = (790, 235)       # cara de Sylvestre
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-c:a", "aac", "-ar", str(SR), "-ac", "2", "-b:a", "160k"]
os.makedirs(TMP, exist_ok=True)


def sh(a):
    subprocess.run(a, check=True, stdin=subprocess.DEVNULL)


def f(z):
    return ImageFont.truetype(F, z)


def wav(nombre, y):
    p = os.path.join(TMP, nombre + ".wav"); A._wav(p, y); return p


def tt(s):
    return np.arange(int(SR * s)) / SR


rng = np.random.default_rng(3)
S = {
    "golpe": wav("golpe", 0.9 * np.sin(2 * np.pi * (70 - 30 * tt(0.35)) * tt(0.35)) * np.exp(-10 * tt(0.35)) + 0.25 * rng.standard_normal(len(tt(0.35))) * np.exp(-50 * tt(0.35))),
    "marcador": wav("marcador", 0.35 * np.convolve(rng.standard_normal(len(tt(0.45))), np.ones(6) / 6, "same") * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * tt(0.45)))),
    "boing": wav("boing", 0.6 * np.sin(2 * np.pi * np.cumsum(180 + 120 * np.sin(2 * np.pi * 9 * tt(0.7)) * np.exp(-3 * tt(0.7))) / SR) * np.exp(-3 * tt(0.7))),
    "ding": wav("ding", 0.45 * (np.sin(2 * np.pi * 1320 * tt(0.8)) + 0.5 * np.sin(2 * np.pi * 2640 * tt(0.8))) * np.exp(-4 * tt(0.8))),
    "alarma": wav("alarma", 0.35 * np.sign(np.sin(2 * np.pi * np.where((tt(1.2) * 4).astype(int) % 2 == 0, 880, 660) * tt(1.2)))),
    "whoosh": wav("whoosh", 0.5 * np.convolve(rng.standard_normal(len(tt(0.5))), np.ones(20) / 20, "same") * np.sin(np.pi * tt(0.5) / 0.5) ** 2),
    "jingle": wav("jingle", np.concatenate([0.4 * np.sin(2 * np.pi * fr * tt(0.16)) * np.exp(-6 * tt(0.16)) for fr in (784, 988, 1175, 1568)])),
    "pip": A.pip_wav(os.path.join(TMP, "pip.wav")),
    "pop": A.pop_wav(os.path.join(TMP, "pop.wav")),
}

segs = []


def etiqueta(d, n, nombre, que):
    """Rótulo de la demo (arriba a la izquierda): número, nombre y para qué sirve."""
    w = d.textlength("%d · %s" % (n, nombre), font=f(40))
    d.rounded_rectangle((24, 22, 24 + w + 32, 82), 10, fill=(20, 20, 20, 230))
    d.text((40, 28), "%d · %s" % (n, nombre), font=f(40), fill=AMA)
    w2 = d.textlength(que, font=f(24))
    d.rounded_rectangle((24, 88, 24 + w2 + 28, 126), 8, fill=(20, 20, 20, 200))
    d.text((38, 92), que, font=f(24), fill=BLA)


def capas(nombre, dur, dibujar, n, titulo, que):
    """Genera la capa transparente cuadro por cuadro (Pillow) y devuelve el patrón de archivos."""
    carp = os.path.join(TMP, nombre); os.makedirs(carp, exist_ok=True)
    for i in range(int(dur * FPS)):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        dibujar(im, d, i / FPS)
        etiqueta(d, n, titulo, que)
        im.save(os.path.join(carp, "%03d.png" % i), compress_level=1)
    return os.path.join(carp, "%03d.png")


def con_capa(nombre, desde, dur, capa, sonidos, vf_base="null"):
    """Video de origen (desde, dur) + capa + sonidos [(clave, segundo)]."""
    out = os.path.join(TMP, "s_%s.mp4" % nombre)
    ins = ["-ss", str(desde), "-t", str(dur), "-i", os.path.join(TMP, "base.mp4"), "-framerate", str(FPS), "-i", capa]
    for k, _ in sonidos:
        ins += ["-i", S[k]]
    fc = "[0:v]%s[b];[b][1:v]overlay=0:0:shortest=1[v]" % vf_base
    fc += A.mezcla_sonidos("0:a", [(2 + j, s) for j, (_, s) in enumerate(sonidos)], 2)
    sh(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", str(dur)] + ENC + [out])
    segs.append(out)


def ease(x):
    x = max(0, min(1, x)); return 1 - (1 - x) ** 3


def back(x):
    x = max(0, min(1, x)); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2


def zoomc(z, cx, cy):
    w, h = int(W / z) // 2 * 2, int(H / z) // 2 * 2
    x, y = max(0, min(W - w, cx - w // 2)), max(0, min(H - h, cy - h // 2))
    return "crop=%d:%d:%d:%d,scale=%d:%d,setsar=1" % (w, h, x, y, W, H)


def main():
    sh(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-vf", "crop=iw*0.8:ih*0.8:0:0,scale=1280:720,setsar=1,fps=25",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "aac", os.path.join(TMP, "base.mp4")])

    # 1 · ZOOM BRUSCO: corte seco a la cara + golpe
    capa = capas("z", 3.5, lambda im, d, t: None, 1, "ZOOM BRUSCO", "Acercamiento de golpe a la cara, con un golpe seco")
    con_capa("zoom", 4.4, 3.5, capa, [("golpe", 1.3)],
             vf_base="split[a][b];[b]%s[z];[a][z]overlay=enable='gte(t,1.3)'" % zoomc(2.6, VCARA[0], VCARA[1] - 20))

    # 2 · SUBTÍTULO IRÓNICO: se tacha y se reescribe con lo que "quiso decir"
    def sub_ir(im, d, t):
        a, b = "«DE INDEPENDIENTE NO TIENE NADA»", "«DE INDEPENDIENTE NO TENGO NADA»"
        z = 60; wa = d.textlength(a, font=f(z)); x = (W - wa) / 2; y = 560
        d.rounded_rectangle((x - 18, y - 8, x + wa + 18, y + z + 22), 10, fill=(0, 0, 0, 170))
        d.text((x, y), a, font=f(z), fill=BLA, stroke_width=5, stroke_fill=NEG)
        if t > 1.4:      # tachón rojo que se dibuja
            k = ease((t - 1.4) / 0.45)
            d.line([(x - 10, y + z * 0.62), (x - 10 + (wa + 20) * k, y + z * 0.55)], fill=ROJO, width=12)
        if t > 2.0:      # lo que "quiso decir", en amarillo, con rebote
            s = back((t - 2.0) / 0.3); zz = max(8, int(64 * s)); wb = d.textlength(b, font=f(zz))
            d.text(((W - wb) / 2, y - 95 + (64 - zz) / 2), b, font=f(zz), fill=AMA, stroke_width=6, stroke_fill=NEG)
    capa = capas("s", 5.5, sub_ir, 2, "SUBTÍTULO IRÓNICO", "Se tacha lo que dijo y aparece lo que 'quiso decir'")
    con_capa("subir", 4.9, 5.5, capa, [("marcador", 1.4), ("pop", 2.0)], vf_base=zoomc(1.7, VCARA[0] + 120, VCARA[1] - 60))

    # 3 · STICKER QUE REBOTA: 🤡 cae sobre la cabeza
    em = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(em).text((0, 0), "🤡", font=ImageFont.truetype(EMOJI, 109), embedded_color=True)
    em = em.crop(em.getbbox()).resize((150, 150), Image.LANCZOS)
    def sticker(im, d, t):
        if t < 0.8:
            return
        u = t - 0.8
        y_fin = VCARA[1] - 240
        if u < 0.35:
            y = -150 + (y_fin + 150) * (u / 0.35) ** 2
        else:
            y = y_fin - abs(math.sin((u - 0.35) * 9)) * 60 * math.exp(-(u - 0.35) * 5)
        ang = 12 * math.sin(u * 7) * math.exp(-u * 1.5)
        e = em.rotate(ang, resample=Image.BICUBIC, expand=True)
        im.alpha_composite(e, (VCARA[0] - e.width // 2, int(y)))
    capa = capas("e", 4.0, sticker, 3, "STICKER QUE REBOTA", "Un emoji cae sobre la cabeza del opositor y rebota")
    con_capa("sticker", 2.0, 4.0, capa, [("boing", 1.15)])

    # 4 · CÍRCULO Y FLECHA a mano
    def circulo(im, d, t):
        if t < 0.6:
            return
        k = ease((t - 0.6) / 0.6)
        cx, cy, rx, ry = VCARA[0], VCARA[1] - 10, 150, 175
        pts = [(cx + rx * math.cos(a) * (1 + 0.04 * math.sin(3 * a)), cy + ry * math.sin(a)) for a in np.linspace(-1.9, -1.9 + 2 * math.pi * 1.05 * k, 80)]
        if len(pts) > 1:
            d.line(pts, fill=ROJO, width=11, joint="curve")
        if t > 1.3:
            k2 = ease((t - 1.3) / 0.35)
            x1, y1, x2, y2 = 520, 300, cx + rx + 10, cy - 40
            xe, ye = x1 + (x2 - x1) * k2, y1 + (y2 - y1) * k2
            d.line([(x1, y1), (xe, ye)], fill=ROJO, width=11)
            if k2 > 0.95:
                ang = math.atan2(y2 - y1, x2 - x1)
                d.polygon([(xe, ye), (xe - 36 * math.cos(ang - 0.45), ye - 36 * math.sin(ang - 0.45)),
                           (xe - 36 * math.cos(ang + 0.45), ye - 36 * math.sin(ang + 0.45))], fill=ROJO)
                d.text((x1 - 40, y1 - 80), "EL «INDEPENDIENTE»", font=f(54), fill=AMA, stroke_width=6, stroke_fill=NEG)
    capa = capas("c", 4.5, circulo, 4, "CÍRCULO Y FLECHA", "Se dibuja a mano sobre lo que hay que mirar")
    con_capa("circulo", 1.0, 4.5, capa, [("marcador", 0.6), ("marcador", 1.3)])

    # 5 · HIPOCRESÍMETRO
    def hipo(im, d, t):
        cx, cy, r = 1050, 520, 150
        s = back(min(1, t / 0.3)) if t > 0 else 0
        caja = Image.new("RGBA", (360, 300), (0, 0, 0, 0)); dc = ImageDraw.Draw(caja)
        dc.rounded_rectangle((0, 0, 359, 299), 18, fill=(15, 15, 15, 235), outline=AMA, width=5)
        for i in range(60):                         # arco verde → amarillo → rojo
            a0 = math.pi + math.pi * i / 60; a1 = math.pi + math.pi * (i + 1) / 60
            col = (int(min(255, 510 * i / 60)), int(min(255, 510 * (1 - i / 60))), 0, 255)
            dc.pieslice((30, 50, 330, 350), math.degrees(a0), math.degrees(a1) + 0.5, fill=col)
        dc.pieslice((75, 95, 285, 305), 180, 360, fill=(15, 15, 15, 255))
        k = ease((t - 0.6) / 1.4) if t > 0.6 else 0
        ang = math.pi + math.pi * min(0.97, k * 0.97) + (0.03 * math.sin(t * 40) if k > 0.9 else 0)
        dc.line([(180, 200), (180 + 125 * math.cos(ang), 200 + 125 * math.sin(ang))], fill=BLA, width=8)
        dc.ellipse((166, 186, 194, 214), fill=BLA)
        dc.text((180 - dc.textlength("HIPOCRESÍMETRO", font=f(34)) / 2, 222), "HIPOCRESÍMETRO", font=f(34), fill=AMA)
        if k > 0.9 and int(t * 6) % 2 == 0:
            dc.text((180 - dc.textlength("¡NIVEL VANOLI!", font=f(30)) / 2, 258), "¡NIVEL VANOLI!", font=f(30), fill=ROJO)
        caja = caja.resize((max(2, int(360 * s)), max(2, int(300 * s))), Image.BICUBIC)
        im.alpha_composite(caja, (cx - caja.width // 2, cy - caja.height // 2))
    capa = capas("h", 5.0, hipo, 5, "HIPOCRESÍMETRO", "Sube al rojo cuando critica lo mismo que él hizo")
    con_capa("hipo", 3.0, 5.0, capa, [("pip", 0.0), ("alarma", 2.0)])

    # 6 · CONTADOR
    def contador(im, d, t):
        n = 1 + (t > 1.6) + (t > 2.8)
        caja_w = 580
        d.rounded_rectangle((W - caja_w - 40, 150, W - 40, 300), 16, fill=(15, 15, 15, 235), outline=AMA, width=5)
        d.text((W - caja_w - 16, 166), "VECES QUE DIJO", font=f(34), fill=BLA)
        d.text((W - caja_w - 16, 210), "«INDEPENDIENTE»:", font=f(52), fill=AMA)
        ult = [0.4, 1.6, 2.8][n - 1]
        s = back((t - ult) / 0.25) if t >= ult else 1
        z = int(110 * (0.5 + 0.5 * s))
        d.text((W - 125, 200 - (z - 110) // 2 - 30), str(n), font=f(z), fill=ROJO, stroke_width=6, stroke_fill=BLA)
    capa = capas("n", 4.6, contador, 6, "CONTADOR", "Suma cada vez que repite la palabra")
    con_capa("contador", 4.4, 4.6, capa, [("ding", 0.4), ("ding", 1.6), ("ding", 2.8)])

    # 7 · ANTES Y DESPUÉS (pantalla dividida con barrido)
    sh(["ffmpeg", "-v", "error", "-y", "-ss", "3", "-i", os.path.join(TMP, "base.mp4"), "-frames:v", "1",
        "-vf", "crop=300:300:%d:%d,scale=640:640,hue=s=0" % (VCARA[0] - 150, VCARA[1] - 170), os.path.join(TMP, "antes.png")])
    antes = Image.open(os.path.join(TMP, "antes.png")).convert("RGBA")
    def antdes(im, d, t):
        k = ease((t - 0.5) / 0.5) if t > 0.5 else 0
        if k <= 0:
            return
        x = int(W - (W / 2) * k)
        im.paste(Image.new("RGBA", (W - x, H), (20, 20, 20, 255)), (x, 0))
        im.alpha_composite(antes.crop((0, 0, min(640, W - x), 640)), (x, 40))
        d.rectangle((x - 6, 0, x + 6, H), fill=AMA)
        if k > 0.9:
            d.rounded_rectangle((W // 2 + 30, 560, W // 2 + 330, 640), 10, fill=ROJO)
            d.text((W // 2 + 48, 566), "ANTES · 2015", font=f(54), fill=BLA)
            d.rounded_rectangle((30, 560, 250, 640), 10, fill=AMA)
            d.text((48, 566), "HOY", font=f(54), fill=NEG)
    capa = capas("a", 4.5, antdes, 7, "ANTES Y DESPUÉS", "Lo que dice hoy contra lo que decía antes (sale del archivo)")
    con_capa("antdes", 1.0, 4.5, capa, [("whoosh", 0.45)])

    # 8 · LUPA sobre un dato de la pantalla
    m = Image.new("L", (360, 360), 0); ImageDraw.Draw(m).ellipse((0, 0, 359, 359), fill=255); m.save(os.path.join(TMP, "mascara.png"))
    aro = Image.new("RGBA", (420, 520), (0, 0, 0, 0)); da = ImageDraw.Draw(aro)
    da.line([(330, 330), (410, 500)], fill=(60, 40, 20, 255), width=34)
    da.ellipse((24, 24, 396, 396), outline=(30, 30, 30, 255), width=22); da.ellipse((30, 30, 390, 390), outline=(200, 200, 200, 255), width=6)
    aro.save(os.path.join(TMP, "aro.png"))
    capa = capas("l", 4.5, lambda im, d, t: None, 8, "LUPA", "Agranda un dato: un cargo, una causa, una pauta")
    out = os.path.join(TMP, "s_lupa.mp4")
    lx, ly = 400, 470      # centro del vidrio: se apoya sobre el cartel "EX PRESIDENTE DEL BANCO CENTRAL" del canal
    sh(["ffmpeg", "-v", "error", "-y", "-ss", "2", "-t", "4.5", "-i", os.path.join(TMP, "base.mp4"), "-framerate", str(FPS), "-i", capa,
        "-loop", "1", "-i", os.path.join(TMP, "mascara.png"), "-loop", "1", "-i", os.path.join(TMP, "aro.png"), "-i", S["whoosh"],
        "-filter_complex",
        "[0:v]split[a][b];[b]pad=1280:820:0:0,crop=210:210:%d:%d,scale=360:360,format=rgba[z];[2:v]format=gray[mk];[z][mk]alphamerge[zl];"
        "[a][zl]overlay=x=%d-180:y=%d-180:enable='gte(t,0.6)'[c];[c][3:v]overlay=x=%d-210:y=%d-210:enable='gte(t,0.6)':shortest=0[d];"
        "[d][1:v]overlay=0:0:shortest=1[v];[0:a]anull[a0];[4:a]adelay=600|600[w];[a0][w]amix=inputs=2:duration=first:normalize=0[a]"
        % (300, 600, lx, ly, lx, ly),
        "-map", "[v]", "-map", "[a]", "-t", "4.5"] + ENC + [out])
    segs.append(out)

    # 9 · ÚLTIMO MOMENTO irónico
    def ultimo(im, d, t):
        k = ease(t / 0.4)
        x = int(-W + W * k)
        d.rectangle((x, 500, x + W, 640), fill=(200, 20, 30, 240))
        d.rectangle((x, 500, x + 330, 560), fill=BLA)
        d.text((x + 18, 503), "ÚLTIMO MOMENTO", font=f(46), fill=(200, 20, 30, 255))
        d.text((x + 24, 566), "VANOLI DESCUBRIÓ LA INDEPENDENCIA DEL BANCO CENTRAL", font=f(52), fill=BLA)
        if int(t * 3) % 2 == 0 and t > 0.4:
            d.ellipse((x + 1210, 515, x + 1240, 545), fill=BLA)
    capa = capas("u", 5.0, ultimo, 9, "ÚLTIMO MOMENTO", "Franja de noticiero irónica, con su jingle")
    con_capa("ultimo", 5.0, 5.0, capa, [("jingle", 0.0)])

    lista = os.path.join(TMP, "lista.txt")
    inp = []
    for s_ in segs:
        inp += ["-i", s_]
    fc = "".join("[%d:v][%d:a]" % (i, i) for i in range(len(segs))) + "concat=n=%d:v=1:a=1[v][a]" % len(segs)
    salida = os.path.join(RAIZ, "datos/pruebas/demo-apariciones.mp4")
    sh(["ffmpeg", "-v", "error", "-y"] + inp + ["-filter_complex", fc, "-map", "[v]", "-map", "[a]"] + ENC + ["-movflags", "+faststart", salida])
    print("LISTO", salida)


if __name__ == "__main__":
    main()
