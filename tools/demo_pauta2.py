# -*- coding: utf-8 -*-
"""DEMO (14/12): la pauta SIN plata (regla del dueño: "no siempre la pauta con el dinero, quizás 'modo pauta activado'").
Tres alusiones sin cifra, al costado de la cabeza del periodista, con sonidos bajos."""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demo_apariciones as D

W, H = D.W, D.H
AMA, ROJO, NEG, BLA = D.AMA, D.ROJO, D.NEG, D.BLA
VERDE = (40, 200, 90, 255); GRIS = (120, 120, 120, 255)
f, ease, back, tt = D.f, D.ease, D.back, D.tt
D.S["click"] = D.wav("click", 0.25 * np.exp(-90 * tt(0.06)) * np.sign(np.sin(2 * np.pi * 900 * tt(0.06))))
D.S["carga"] = D.wav("carga", np.concatenate([0.12 * np.sin(2 * np.pi * fr * tt(0.09)) * np.exp(-10 * tt(0.09)) for fr in (523, 659, 784, 1047)]))
X0, Y0 = 905, 60          # arriba a la derecha de la cabeza de Sylvestre, sin taparle la cara


def main():
    if not os.path.exists(os.path.join(D.TMP, "base.mp4")):
        D.sh(["ffmpeg", "-v", "error", "-y", "-i", D.SRC, "-vf", "crop=iw*0.8:ih*0.8:0:0,scale=1280:720,setsar=1,fps=25",
              "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "aac", os.path.join(D.TMP, "base.mp4")])
    D.segs.clear()

    # 1 · MODO PAUTA: ACTIVADO (interruptor que se prende)
    def modo(im, d, t):
        if t < 0.4:
            return
        s = back(min(1, (t - 0.4) / 0.25))
        bw, bh = int(330 * s), int(150 * s)
        if bw < 20:
            return
        x0, y0 = X0, Y0
        d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), 18, fill=(15, 15, 15, 235), outline=AMA, width=4)
        if s < 0.95:
            return
        d.text((x0 + 22, y0 + 14), "MODO PAUTA", font=f(46), fill=BLA)
        on = t > 1.3
        k = ease((t - 1.3) / 0.2) if on else 0
        sx, sy = x0 + 22, y0 + 82
        d.rounded_rectangle((sx, sy, sx + 110, sy + 50), 25, fill=VERDE if on else GRIS)
        cx = sx + 25 + 60 * k
        d.ellipse((cx - 21, sy + 4, cx + 21, sy + 46), fill=BLA)
        if on and (int(t * 4) % 2 == 0 or t > 2.6):
            d.text((sx + 128, sy + 2), "ACTIVADO", font=f(44), fill=VERDE)
        elif not on:
            d.text((sx + 128, sy + 2), "OFF", font=f(44), fill=GRIS)
        # una sola colita discreta hacia la cabeza
        d.polygon([(x0 + 10, y0 + bh - 50), (x0 + 10, y0 + bh - 16), (x0 - 40, y0 + bh + 30)], fill=(15, 15, 15, 235))
    capa = D.capas("m1", 4.5, modo, 1, "PAUTA SIN PLATA · MODO PAUTA", "Se le prende el modo pauta cuando habla")
    D.con_capa("m1", 1.0, 4.5, capa, [("pip", 0.4), ("click", 1.3)])

    # 2 · CONTENIDO PATROCINADO (como las publicaciones pagas de las redes)
    def patro(im, d, t):
        if t < 0.4:
            return
        a = min(1, (t - 0.4) / 0.25)
        x0, y0 = X0 - 25, Y0 + 20
        w_ = 375
        d.rounded_rectangle((x0, y0, x0 + w_, y0 + 104), 14, fill=(255, 255, 255, int(240 * a)))
        if a < 1:
            return
        d.text((x0 + 18, y0 + 10), "Contenido patrocinado", font=f(36), fill=(30, 30, 30, 255))
        d.text((x0 + 18, y0 + 58), "por la Provincia de Buenos Aires", font=f(24), fill=(90, 90, 90, 255))
        d.polygon([(x0 + 20, y0 + 104), (x0 + 60, y0 + 104), (x0 - 10, y0 + 150)], fill=(255, 255, 255, 240))
    capa = D.capas("m2", 4.5, patro, 2, "PAUTA SIN PLATA · CONTENIDO PATROCINADO", "Como una publicación paga de las redes")
    D.con_capa("m2", 2.0, 4.5, capa, [("pip", 0.4)])

    # 3 · CARGANDO PAUTA... (batería que se llena)
    def carga(im, d, t):
        if t < 0.4:
            return
        s = back(min(1, (t - 0.4) / 0.25))
        bw, bh = int(330 * s), int(150 * s)
        if bw < 20:
            return
        x0, y0 = X0, Y0
        d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), 18, fill=(15, 15, 15, 235), outline=AMA, width=4)
        if s < 0.95:
            return
        k = ease((t - 0.8) / 1.6) if t > 0.8 else 0
        txt = "CARGA COMPLETA" if k >= 1 else "CARGANDO PAUTA" + "." * (1 + int(t * 3) % 3)
        d.text((x0 + 20, y0 + 12), txt, font=f(38), fill=VERDE if k >= 1 else BLA)
        bx, by = x0 + 20, y0 + 70
        d.rounded_rectangle((bx, by, bx + 250, by + 58), 10, outline=BLA, width=5)
        d.rectangle((bx + 250, by + 18, bx + 264, by + 40), fill=BLA)
        if k > 0:
            col = VERDE if k > 0.6 else AMA
            d.rounded_rectangle((bx + 7, by + 7, bx + 7 + int(236 * k), by + 51), 6, fill=col)
        d.text((bx + 100, by + 8), "%d%%" % int(100 * k), font=f(40), fill=NEG if k > 0.45 else BLA)
        d.polygon([(x0 + 10, y0 + bh - 50), (x0 + 10, y0 + bh - 16), (x0 - 40, y0 + bh + 30)], fill=(15, 15, 15, 235))
    capa = D.capas("m3", 4.8, carga, 3, "PAUTA SIN PLATA · CARGANDO PAUTA", "La batería se carga mientras habla a favor")
    D.con_capa("m3", 3.0, 4.8, capa, [("pip", 0.4), ("carga", 2.4)])

    inp = []
    for s_ in D.segs:
        inp += ["-i", s_]
    n = len(D.segs)
    fc = "".join("[%d:v][%d:a]" % (i, i) for i in range(n)) + "concat=n=%d:v=1:a=1[v][a]" % n
    salida = os.path.join(D.RAIZ, "datos/pruebas/demo-pauta-sin-plata.mp4")
    D.sh(["ffmpeg", "-v", "error", "-y"] + inp + ["-filter_complex", fc, "-map", "[v]", "-map", "[a]"] + D.ENC + ["-movflags", "+faststart", salida])
    print("LISTO", salida)


if __name__ == "__main__":
    main()
