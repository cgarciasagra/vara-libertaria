# -*- coding: utf-8 -*-
"""DEMO (14/12): la foto "en comunicación" del que le pega a Milei, maquillada de payaso (idea del dueño).
Peluca de colores que cae, nariz roja que se prende con bocina, cachetes. Dibujado en vector, sobre la cara."""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demo_apariciones as D

W, H, FPS, SR = D.W, D.H, D.FPS, D.SR
tt = D.tt
# bocina de payaso (dos "honk")
def honk(d=0.22):
    t = tt(d); y = np.sign(np.sin(2 * np.pi * 330 * t)) * 0.5 + np.sign(np.sin(2 * np.pi * 415 * t)) * 0.3
    return 0.22 * y * np.exp(-3 * t) * (1 - np.exp(-60 * t))
D.S["honk"] = D.wav("honk", np.concatenate([honk(), np.zeros(1500), honk(0.3)]))
NARIZ = (182, 488); FRENTE = (182, 400); ANCHO_CARA = 150      # en el cuadro recortado 1280x720 (foto de Vanoli)


def nariz(r):
    im = Image.new("RGBA", (r * 4, r * 4), (0, 0, 0, 0))
    yy, xx = np.mgrid[0:r * 4, 0:r * 4]
    d = np.sqrt((xx - 2 * r) ** 2 + (yy - 2 * r) ** 2) / r
    a = np.clip((1.02 - d) * 40, 0, 1)
    luz = np.clip(1 - np.sqrt((xx - 1.55 * r) ** 2 + (yy - 1.55 * r) ** 2) / (0.9 * r), 0, 1)
    rgb = np.stack([200 + 55 * luz, 10 + 120 * luz ** 3, 20 + 100 * luz ** 3], -1)
    arr = np.dstack([rgb, a * 255]).astype(np.uint8)
    sombra = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sombra).ellipse((r * 0.9, r * 1.2, r * 3.2, r * 3.4), fill=(0, 0, 0, 110))
    sombra = sombra.filter(ImageFilter.GaussianBlur(r * 0.25))
    sombra.alpha_composite(Image.fromarray(arr, "RGBA"))
    return sombra


def peluca(ancho):
    """Rulos de colores: círculos con sombreado, a los costados y arriba de la cabeza (deja libre la cara)."""
    w, h = int(ancho * 2.1), int(ancho * 1.25)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cols = [(255, 60, 60), (255, 170, 0), (60, 200, 255), (120, 230, 60), (230, 80, 220)]
    rng = np.random.default_rng(4)
    cx, cy = w / 2, h * 0.78
    puntos = []
    for a in np.linspace(math.pi * 1.02, math.pi * 1.98, 26):          # arco arriba de la cabeza
        for capa in (0, 1):
            rr = ancho * (0.62 + 0.2 * capa)
            puntos.append((cx + rr * 1.15 * math.cos(a), cy + rr * math.sin(a) * 1.05, ancho * (0.17 - 0.03 * capa)))
    for lado in (-1, 1):                                                 # mechones a los costados
        for k in range(4):
            puntos.append((cx + lado * ancho * (0.88 + 0.08 * k), cy - ancho * 0.05 + k * ancho * 0.1, ancho * 0.15))
    for i, (x, y, r) in enumerate(puntos):
        c = cols[int(rng.integers(0, len(cols)))]
        d.ellipse((x - r, y - r, x + r, y + r), fill=c + (255,))
        d.ellipse((x - r * 0.55, y - r * 0.65, x - r * 0.05, y - r * 0.15), fill=tuple(min(255, v + 70) for v in c) + (255,))
    return im.filter(ImageFilter.GaussianBlur(0.6))


def main():
    if not os.path.exists(os.path.join(D.TMP, "base.mp4")):
        D.sh(["ffmpeg", "-v", "error", "-y", "-i", D.SRC, "-vf", "crop=iw*0.8:ih*0.8:0:0,scale=1280:720,setsar=1,fps=25",
              "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "aac", os.path.join(D.TMP, "base.mp4")])
    D.segs.clear()
    pel = peluca(ANCHO_CARA)
    nz = nariz(17)
    def payaso(im, d, t):
        # cachetes rosados (aparecen con la nariz)
        if t > 1.4:
            a = min(1, (t - 1.4) / 0.3)
            c = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dc = ImageDraw.Draw(c)
            for dx in (-48, 48):
                dc.ellipse((NARIZ[0] + dx - 20, NARIZ[1] + 2, NARIZ[0] + dx + 20, NARIZ[1] + 30), fill=(255, 60, 90, int(120 * a)))
            im.alpha_composite(c.filter(ImageFilter.GaussianBlur(7)))
        # la peluca cae desde arriba y rebota
        if t > 0.5:
            u = t - 0.5
            y_fin = FRENTE[1] - pel.height * 0.78 + 30
            y = -pel.height + (y_fin + pel.height) * min(1, (u / 0.35) ** 2)
            if u > 0.35:
                y = y_fin - abs(math.sin((u - 0.35) * 10)) * 18 * math.exp(-(u - 0.35) * 6)
            im.alpha_composite(pel, (int(FRENTE[0] - pel.width / 2), int(y)))
        # la nariz se prende con rebote
        if t > 1.4:
            s = D.back((t - 1.4) / 0.25)
            n_ = nz.resize((max(2, int(nz.width * s)), max(2, int(nz.height * s))), Image.BICUBIC)
            im.alpha_composite(n_, (NARIZ[0] - n_.width // 2, NARIZ[1] - n_.height // 2 + 4))
    capa = D.capas("py", 4.5, payaso, 1, "EN COMUNICACIÓN... DE PAYASO", "Cuando le pega a Milei: peluca que cae y nariz con bocina")
    out = os.path.join(D.TMP, "s_py.mp4")
    D.sh(["ffmpeg", "-v", "error", "-y", "-ss", "2", "-t", "4.5", "-i", os.path.join(D.TMP, "base.mp4"), "-framerate", str(FPS), "-i", capa,
          "-i", D.S["boing"], "-i", D.S["honk"], "-filter_complex",
          "[0:v][1:v]overlay=0:0:shortest=1,split[a][b];[b]crop=426:240:0:330,scale=1280:720[z];[a][z]overlay=enable='gte(t,2.9)'[v];"
          "[0:a]anull[a0];[2:a]aresample=%d,volume=0.5,adelay=850|850[s1];[3:a]aresample=%d,adelay=1400|1400[s2];"
          "[a0][s1][s2]amix=inputs=3:duration=first:normalize=0[a]" % (SR, SR),
          "-map", "[v]", "-map", "[a]", "-t", "4.5"] + D.ENC + [os.path.join(D.RAIZ, "datos/pruebas/demo-payaso.mp4")])
    print("LISTO")


if __name__ == "__main__":
    main()
