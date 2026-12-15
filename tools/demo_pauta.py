# -*- coding: utf-8 -*-
"""DEMO (14/12): formas distintas de mostrar la pauta (regla del dueño: "no debe hacerse de la misma forma en todos").
Mismo dato verificado (Radio 10: $669 millones de pauta bonaerense en 2025, fuente Chequeado), cuatro presentaciones nuevas."""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demo_apariciones as D

W, H, FPS = D.W, D.H, D.FPS
AMA, ROJO, NEG, BLA = D.AMA, D.ROJO, D.NEG, D.BLA
f, ease, back = D.f, D.ease, D.back
SC = (790, 235)          # cara de Sylvestre
FUENTE = "Fuente: Chequeado"
tt = D.tt
caja = D.wav("caja", np.concatenate([0.5 * np.sin(2 * np.pi * 2093 * tt(0.08)) * np.exp(-20 * tt(0.08)), np.zeros(800),
                                    0.6 * np.sin(2 * np.pi * 2637 * tt(0.5)) * np.exp(-6 * tt(0.5))]))
D.S["caja"] = caja
imp = D.wav("impresora", 0.3 * np.sign(np.sin(2 * np.pi * 60 * tt(1.2))) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 9 * tt(1.2)))))
D.S["impresora"] = imp


def fuente(d, x, y):
    d.text((x, y), FUENTE, font=f(18), fill=(230, 230, 230, 255), stroke_width=2, stroke_fill=NEG)


def main():
    import subprocess
    if not os.path.exists(os.path.join(D.TMP, "base.mp4")):
        D.sh(["ffmpeg", "-v", "error", "-y", "-i", D.SRC, "-vf", "crop=iw*0.8:ih*0.8:0:0,scale=1280:720,setsar=1,fps=25",
              "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "aac", os.path.join(D.TMP, "base.mp4")])
    D.segs.clear()

    # A · ETIQUETA DE PRECIO colgando del hombro (como en el súper), se balancea
    def etiqueta(im, d, t):
        if t < 0.5:
            return
        u = t - 0.5
        ang = 18 * math.sin(u * 6) * math.exp(-u * 1.2) - 6
        tag = Image.new("RGBA", (300, 190), (0, 0, 0, 0)); dt = ImageDraw.Draw(tag)
        dt.polygon([(40, 0), (300, 0), (300, 190), (40, 190), (0, 95)], fill=AMA, outline=NEG)
        dt.ellipse((18, 83, 42, 107), fill=NEG)
        dt.text((60, 14), "PRECIO RADIO 10", font=f(28), fill=ROJO)
        dt.text((60, 48), "$669 M", font=f(80), fill=NEG)
        dt.text((60, 144), "PAUTA DE KICILLOF · 2025", font=f(22), fill=NEG)
        tag = tag.rotate(ang, resample=D.Image.BICUBIC, expand=True, center=(30, 95))
        hx, hy = 880, 400                       # hombro de Sylvestre
        d.line([(hx - 20, hy - 70), (hx + 10, hy + 20)], fill=(240, 240, 240, 255), width=4)   # hilito
        im.alpha_composite(tag, (hx, hy))
        fuente(d, hx + 120, hy + 215)
    capa = D.capas("pa", 4.5, etiqueta, 1, "PAUTA · ETIQUETA DE PRECIO", "Le cuelga el precio como en el súper")
    D.con_capa("pa", 1.0, 4.5, capa, [("pip", 0.5)])

    # B · AUSPICIO: franja tipo "este programa es auspiciado por..."
    def auspicio(im, d, t):
        k = ease((t - 0.4) / 0.45) if t > 0.4 else 0
        if k <= 0:
            return
        y = int(H - 150 * k)
        d.rectangle((0, y, W, y + 150), fill=(12, 12, 12, 235))
        d.rectangle((0, y, W, y + 6), fill=AMA)
        d.text((40, y + 18), "ESTE PROGRAMA ES AUSPICIADO POR", font=f(30), fill=(200, 200, 200, 255))
        d.text((40, y + 56), "AXEL KICILLOF", font=f(70), fill=AMA)
        d.text((560, y + 70), "· $669 MILLONES DE PAUTA A RADIO 10 EN 2025", font=f(34), fill=BLA)
        fuente(d, W - 200, y + 120)
    capa = D.capas("pb", 4.8, auspicio, 2, "PAUTA · AUSPICIO", "Como el auspiciante de la tanda, pero es el gobernador")
    D.con_capa("pb", 2.0, 4.8, capa, [("jingle", 0.4)])

    # C · CAJA REGISTRADORA: el número cuenta hasta $669 M y suena ka-ching
    def registradora(im, d, t):
        if t < 0.3:
            return
        k = ease((t - 0.3) / 1.4)
        n = int(669 * k)
        s = back(min(1, (t - 0.3) / 0.3))
        bw, bh = int(380 * s), int(190 * s)
        if bw < 10:
            return
        x0, y0 = 1070 - bw // 2, 60
        if s > 0.95:     # colita hacia la cabeza (primero, así no tapa el texto)
            d.polygon([(x0 + 4, y0 + bh - 70), (x0 + 4, y0 + bh - 20), (SC[0] + 85, SC[1] - 40)], fill=(20, 20, 20, 240))
        d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), 14, fill=(20, 20, 20, 240), outline=AMA, width=5)
        if s > 0.95:
            d.text((x0 + 20, y0 + 12), "PAUTA A RADIO 10 · 2025", font=f(26), fill=AMA)
            d.rectangle((x0 + 18, y0 + 50, x0 + bw - 18, y0 + 130), fill=(10, 40, 10, 255))
            d.text((x0 + 30, y0 + 58), "$ %3d MILLONES" % n, font=f(58), fill=(80, 255, 120, 255))
            if k >= 1:
                d.text((x0 + 20, y0 + 142), "LOS PAGA KICILLOF", font=f(30), fill=BLA)
                fuente(d, x0 + bw - 175, y0 + bh + 6)
    capa = D.capas("pc", 4.5, registradora, 3, "PAUTA · CAJA REGISTRADORA", "La cifra sube sola y cierra con ka-ching")
    D.con_capa("pc", 3.0, 4.5, capa, [("pip", 0.3), ("caja", 1.75)])

    # D · TICKET que se imprime al costado
    def ticket(im, d, t):
        if t < 0.3:
            return
        k = ease((t - 0.3) / 1.2)
        lineas = [("RECIBO DE PAUTA", 30, NEG), ("-------------------------", 20, NEG), ("CLIENTE: RADIO 10", 26, NEG),
                  ("PAGA: KICILLOF (PBA)", 26, NEG), ("AÑO: 2025", 26, NEG), ("-------------------------", 20, NEG),
                  ("TOTAL $669.000.000", 36, ROJO), ("GRACIAS POR SU", 24, NEG), ("«INDEPENDENCIA»", 30, ROJO)]
        alto_total = 400
        alto = int(alto_total * k)
        tk = Image.new("RGBA", (300, alto_total), (0, 0, 0, 0)); dk = ImageDraw.Draw(tk)
        dk.rectangle((0, 0, 300, alto_total), fill=(250, 250, 245, 255))
        for i in range(0, 300, 20):
            dk.polygon([(i, alto_total), (i + 10, alto_total - 10), (i + 20, alto_total)], fill=(0, 0, 0, 0))
        y = 14
        for txt, z, c in lineas:
            dk.text((150 - dk.textlength(txt, font=f(z)) / 2, y), txt, font=f(z), fill=c); y += z + 10
        x0, y0 = 960, 60
        d.rectangle((x0 - 20, y0 - 14, x0 + 320, y0 + 4), fill=(40, 40, 40, 255))      # la "impresora"
        if alto > 2:
            im.alpha_composite(tk.crop((0, alto_total - alto, 300, alto_total)), (x0, y0))
        if k >= 1:
            fuente(d, x0 + 120, y0 + alto_total + 8)
    capa = D.capas("pd", 5.0, ticket, 4, "PAUTA · TICKET", "Se imprime el recibo de la pauta al costado")
    D.con_capa("pd", 5.0, 5.0, capa, [("impresora", 0.3), ("ding", 1.5)])

    inp = []
    for s_ in D.segs:
        inp += ["-i", s_]
    n = len(D.segs)
    fc = "".join("[%d:v][%d:a]" % (i, i) for i in range(n)) + "concat=n=%d:v=1:a=1[v][a]" % n
    salida = os.path.join(D.RAIZ, "datos/pruebas/demo-pauta.mp4")
    D.sh(["ffmpeg", "-v", "error", "-y"] + inp + ["-filter_complex", fc, "-map", "[v]", "-map", "[a]"] + D.ENC + ["-movflags", "+faststart", salida])
    print("LISTO", salida)


if __name__ == "__main__":
    main()
