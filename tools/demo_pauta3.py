# -*- coding: utf-8 -*-
"""DEMO (14/12): "modo pauta" y "cargando pauta" con PAUSA (pedido del dueño): justo cuando el periodista va a hablar,
el video se congela, se carga la pauta / se prende el modo, y recién ahí sigue. El chiste es la espera."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demo_apariciones as D
import demo_pauta2 as P2
from fx import apariciones as A

TMP, FPS, SR = D.TMP, D.FPS, D.SR


def base_con_pausa(nombre, desde, antes, pausa, despues):
    """Video: 'antes' s normales → congelado 'pausa' s (sin sonido de origen) → sigue desde el mismo cuadro 'despues' s."""
    out = os.path.join(TMP, "bp_%s.mp4" % nombre)
    b = os.path.join(TMP, "base.mp4")
    t_cong = desde + antes
    D.sh(["ffmpeg", "-v", "error", "-y", "-ss", str(desde), "-t", str(antes + despues), "-i", b, "-ss", str(t_cong), "-i", b,
          "-filter_complex",
          "[0:v]trim=0:%.2f,setpts=PTS-STARTPTS[v1];[0:a]atrim=0:%.2f,asetpts=PTS-STARTPTS[a1];"
          "[1:v]trim=end_frame=1,loop=%d:1:0,setpts=N/%d/TB,eq=saturation=0.85[v2];"
          "anullsrc=r=%d:cl=stereo,atrim=0:%.2f[a2];"
          "[0:v]trim=%.2f:%.2f,setpts=PTS-STARTPTS[v3];[0:a]atrim=%.2f:%.2f,asetpts=PTS-STARTPTS[a3];"
          "[v1][a1][v2][a2][v3][a3]concat=n=3:v=1:a=1[v][a]"
          % (antes, antes, int(pausa * FPS), FPS, SR, pausa, antes, antes + despues, antes, antes + despues),
          "-map", "[v]", "-map", "[a]"] + D.ENC + [out])
    return out


def con_capa_sobre(base, nombre, dur, capa, sonidos):
    out = os.path.join(TMP, "s_%s.mp4" % nombre)
    ins = ["-i", base, "-framerate", str(FPS), "-i", capa]
    for k, _ in sonidos:
        ins += ["-i", D.S[k]]
    fc = "[0:v][1:v]overlay=0:0:shortest=1[v]" + A.mezcla_sonidos("0:a", [(2 + j, s) for j, (_, s) in enumerate(sonidos)], 2)
    D.sh(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", str(dur)] + D.ENC + [out])
    D.segs.append(out)


def main():
    D.segs.clear()
    ANTES, PAUSA, DESPUES = 1.2, 2.6, 2.6
    # el gag empieza con la pausa (t = ANTES): se corre el reloj de las animaciones
    def modo(im, d, t):

        if t < ANTES:
            return
        u = t - ANTES + 0.4                      # la animación de modo pauta arranca en 0,4 s
        P2_modo(im, d, u, prendido_en=1.3)
    def carga(im, d, t):
        if t < ANTES:
            return
        P2_carga(im, d, t - ANTES + 0.4, lleno_en=PAUSA - 0.3)
    total = ANTES + PAUSA + DESPUES
    capa = D.capas("q1", total, modo, 1, "MODO PAUTA · CON PAUSA", "Se congela, se prende el modo pauta y recién ahí sigue")
    con_capa_sobre(base_con_pausa("q1", 3.6, ANTES, PAUSA, DESPUES), "q1", total, capa,
                   [("pip", ANTES), ("click", ANTES + 0.9)])
    capa = D.capas("q2", total, carga, 2, "CARGANDO PAUTA · CON PAUSA", "Se congela hasta que la pauta carga al 100%, y sigue")
    con_capa_sobre(base_con_pausa("q2", 1.6, ANTES, PAUSA, DESPUES), "q2", total, capa,
                   [("pip", ANTES), ("carga", ANTES + PAUSA - 0.6)])
    inp = []
    for s_ in D.segs:
        inp += ["-i", s_]
    n = len(D.segs)
    fc = "".join("[%d:v][%d:a]" % (i, i) for i in range(n)) + "concat=n=%d:v=1:a=1[v][a]" % n
    salida = os.path.join(D.RAIZ, "datos/pruebas/demo-pauta-con-pausa.mp4")
    D.sh(["ffmpeg", "-v", "error", "-y"] + inp + ["-filter_complex", fc, "-map", "[v]", "-map", "[a]"] + D.ENC + ["-movflags", "+faststart", salida])
    print("LISTO", salida)


# --- las mismas animaciones de demo_pauta2, con el momento de "prendido" / "lleno" ajustable ---
from PIL import ImageDraw
AMA, NEG, BLA, VERDE, GRIS = D.AMA, D.NEG, D.BLA, P2.VERDE, P2.GRIS
f, ease, back = D.f, D.ease, D.back
X0, Y0 = P2.X0, P2.Y0


def _caja(d, t):
    s = back(min(1, (t - 0.4) / 0.25)) if t >= 0.4 else 0
    bw, bh = int(330 * s), int(150 * s)
    if bw >= 20:
        d.rounded_rectangle((X0, Y0, X0 + bw, Y0 + bh), 18, fill=(15, 15, 15, 235), outline=AMA, width=4)
    return s, bh


def P2_modo(im, d, t, prendido_en=1.3):
    s, bh = _caja(d, t)
    if s < 0.95:
        return
    d.text((X0 + 22, Y0 + 14), "MODO PAUTA", font=f(46), fill=BLA)
    on = t > prendido_en
    k = ease((t - prendido_en) / 0.2) if on else 0
    sx, sy = X0 + 22, Y0 + 82
    d.rounded_rectangle((sx, sy, sx + 110, sy + 50), 25, fill=VERDE if on else GRIS)
    cx = sx + 25 + 60 * k
    d.ellipse((cx - 21, sy + 4, cx + 21, sy + 46), fill=BLA)
    d.text((sx + 128, sy + 2), "ACTIVADO" if on else "OFF", font=f(44), fill=VERDE if on else GRIS)


def P2_carga(im, d, t, lleno_en=2.4):
    s, bh = _caja(d, t)
    if s < 0.95:
        return
    k = ease((t - 0.7) / max(0.3, lleno_en - 0.7)) if t > 0.7 else 0
    txt = "CARGA COMPLETA" if k >= 1 else "CARGANDO PAUTA" + "." * (1 + int(t * 3) % 3)
    d.text((X0 + 20, Y0 + 12), txt, font=f(38), fill=VERDE if k >= 1 else BLA)
    bx, by = X0 + 20, Y0 + 70
    d.rounded_rectangle((bx, by, bx + 250, by + 58), 10, outline=BLA, width=5)
    d.rectangle((bx + 250, by + 18, bx + 264, by + 40), fill=BLA)
    if k > 0:
        d.rounded_rectangle((bx + 7, by + 7, bx + 7 + int(236 * k), by + 51), 6, fill=VERDE if k > 0.6 else AMA)
    d.text((bx + 100, by + 8), "%d%%" % int(100 * k), font=f(40), fill=NEG if k > 0.45 else BLA)


if __name__ == "__main__":
    main()
