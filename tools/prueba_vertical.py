# -*- coding: utf-8 -*-
"""PRUEBA (14/12): el MISMO informe de Vanoli en VERTICAL (1080x1920) para Shorts / Reels / TikTok.
No es un recorte del horizontal: se arma de nuevo con todos los efectos acomodados a la pantalla del celular
(pedido del dueño: "que no se pierda nada, que nada se pise ni salga del cuadro").

Zonas (pensadas para la interfaz de Reels/Shorts, que tapa arriba, abajo y la columna derecha de botones):
  · 0-230       arriba: libre (la tapa el nombre de la cuenta / buscador)
  · 240-600     zona de títulos: zócalo de quién habla, globos de pauta y pensamiento, citas
  · 620-1228    VENTANA de video 16:9 (o cuadro grande 1080x1080 de la cara, en 450-1530, cuando el chiste es la cara)
  · 1290-1460   subtítulo karaoke
  · 1500-1920   abajo: libre (descripción, botones)
  Todo el texto entra en 60..1020 de ancho: lo que no entra se achica o pasa a dos líneas.
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prueba_informe as P
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
P.W, P.H = W, H                      # karaoke, cierre_logo, etc. leen estas medidas
FPS, SR, AMA, F, TMP = P.FPS, P.SR, P.AMA, P.F, P.TMP
SALIDA = os.path.join(P.RAIZ, "datos/pruebas/informe-vanoli-14-12-vertical.mp4")
VY, VH = 620, 608                    # ventana 16:9
CY, CS = 450, 1080                   # cuadro grande de la cara
SUB_Y = 1300
ZONA_T = 250                         # arriba de todo lo que se lee
VCARA, SYLV = P.VCARA, P.SYLV        # en coordenadas del cuadro de origen recortado (1280x720)
MARCA = ("drawtext=fontfile=%s:textfile=%s:fontsize=34:fontcolor=%s:borderw=3:bordercolor=black:x=w-text_w-60:y=%d"
         % (F, P.tf("VARA LIBERTARIA"), AMA, ZONA_T - 60))
_FK = {}


def ancho(texto, size):
    if size not in _FK:
        _FK[size] = ImageFont.truetype(F, size)
    return _FK[size].getlength(texto)


def titulo(texto, y, size=70, color="white", extra="", maxw=940):
    """Texto centrado que NUNCA sale del cuadro: si no entra, se parte en dos líneas y, si hace falta, se achica."""
    lineas = [texto]
    if ancho(texto, size) > maxw:
        pal = texto.split()
        mejor = None
        for i in range(1, len(pal)):
            a, b = " ".join(pal[:i]), " ".join(pal[i:])
            m = max(ancho(a, size), ancho(b, size))
            if mejor is None or m < mejor[0]:
                mejor = (m, [a, b])
        lineas = mejor[1]
    while max(ancho(l, size) for l in lineas) > maxw and size > 30:
        size -= 4
    out = []
    for i, l in enumerate(lineas):
        out.append("drawtext=fontfile=%s:textfile=%s:fontsize=%d:fontcolor=%s:borderw=8:bordercolor=black:"
                   "x=(w-text_w)/2:y=%d:expansion=none%s" % (F, P.tf(l), size, color, y + i * int(size * 1.15), extra))
    return ",".join(out)


def zocalo(nombre, cargo, y=ZONA_T, extra=""):
    """Quién habla, arriba a la izquierda. El cargo, si es largo, en dos renglones (nada sale del cuadro)."""
    zn = 64
    while ancho(nombre, zn) > 880:
        zn -= 4
    wn = int(ancho(nombre, zn)) + 48
    partes, cur = [], ""
    for p in cargo.split():
        if ancho((cur + " " + p).strip(), 30) > 470 and cur:
            partes.append(cur); cur = p
        else:
            cur = (cur + " " + p).strip()
    partes.append(cur)
    f = ["drawbox=x=40:y=%d:w=%d:h=%d:color=%s@1:t=fill%s" % (y, wn, zn + 26, AMA, extra),
         "drawtext=fontfile=%s:textfile=%s:fontsize=%d:fontcolor=black:x=64:y=%d:expansion=none%s" % (F, P.tf(nombre), zn, y + 12, extra)]
    yc = y + zn + 26
    for p in partes:
        wc = int(ancho(p, 30)) + 40
        f.append("drawbox=x=40:y=%d:w=%d:h=46:color=black@0.85:t=fill%s" % (yc, wc, extra))
        f.append("drawtext=fontfile=%s:textfile=%s:fontsize=30:fontcolor=white:x=60:y=%d:expansion=none%s" % (F, P.tf(p), yc + 7, extra))
        yc += 46
    return ",".join(f)


def z16(z, cx, cy):
    """Zoom dentro del cuadro de origen (1280x720), sin salirse."""
    w, h = int(1280 / z) // 2 * 2, int(720 / z) // 2 * 2
    x, y = max(0, min(1280 - w, cx - w // 2)), max(0, min(720 - h, cy - h // 2))
    return "crop=%d:%d:%d:%d,scale=1280:720,setsar=1" % (w, h, x, y)


def cara(cx, cy, lado):
    """Recorte CUADRADO alrededor de la cara, para el cuadro grande."""
    x, y = max(0, min(1280 - lado, cx - lado // 2)), max(0, min(720 - lado, cy - lado // 2))
    return "crop=%d:%d:%d:%d,scale=%d:%d,setsar=1" % (lado, lado, x, y, CS, CS)


def congelar(frames, idx=0):
    return "[%d:v]trim=end_frame=1,scale=1280:720,setsar=1,loop=%d:1:0,setpts=N/%d/TB" % (idx, frames, FPS)


def vivo(idx=0):
    return "[%d:v]scale=1280:720,setsar=1,fps=%d" % (idx, FPS)


def armar(fuente, fg, grande=False):
    """fuente: cadena que da el cuadro de origen 1280x720. fg: filtros para el primer plano (zoom, recorte de cara).
    Devuelve el cuadro vertical: fondo = el mismo video agrandado, desenfocado y oscuro (nunca hay barras negras);
    encima, la ventana 16:9 o el cuadro grande de la cara."""
    if grande:
        pos = "0:%d" % CY
        fgf = fg
    else:
        pos = "0:%d" % VY
        fgf = (fg + "," if fg else "") + "scale=%d:%d,setsar=1" % (W, VH)
    return ("%s,split[a_][b_];[a_]scale=-2:%d,crop=%d:%d,boxblur=30:2,eq=brightness=-0.38:saturation=0.7[bg_];"
            "[b_]%s[fg_];[bg_][fg_]overlay=%s,setsar=1" % (fuente, H, W, H, fgf or "null", pos))


def pulso(idx, x, y, t0, t1, escala=1.25):
    return ("[pz%d];[%d:v]format=rgba,scale=w='trunc(iw*%.2f*(1+0.04*abs(sin(2*PI*1.6*t)))/2)*2':h=-2:eval=frame[pb%d];"
            "[pz%d][pb%d]overlay=x=%d:y=%d:enable='between(t,%.2f,%.2f)':eval=frame" % (idx, idx, escala, idx, idx, idx, x, y, t0, t1))


def subs_v(palabras, desde=0.0, hasta=None):
    return P.karaoke(palabras, desde, hasta, por=3, size=72, y=SUB_Y)


segs = []


def run(nombre, args):
    out = os.path.join(TMP, "v%02d-%s.mp4" % (len(segs), nombre))
    P.sh(["ffmpeg", "-v", "error", "-y"] + args + P.ENC + [out])
    segs.append(out)
    return out


def con_voz(nombre, imagen_args, filtro_v, voz_wav, extra_audio="", subt=None):
    d = P.dur(voz_wav)
    k = imagen_args.count("-i")
    if subt:
        filtro_v += "," + subs_v(subt, 0, d + 1)
    run(nombre, imagen_args + ["-i", voz_wav, "-filter_complex",
        "%s[v];[%d:a]aresample=%d[a0]%s" % (filtro_v, k, SR, extra_audio or ";[a0]anull[a]"),
        "-map", "[v]", "-map", "[a]", "-t", "%.2f" % d])


def main():
    os.makedirs(TMP, exist_ok=True)
    P.recursos()
    for nombre, src, x in (("van", P.VAN, "0"), ("bol", P.BOL, "iw*0.1")):
        dst = os.path.join(TMP, nombre + ".mp4")
        if not os.path.exists(dst):
            P.sh(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", "crop=iw*0.8:ih*0.8:%s:0,scale=1280:720,setsar=1,fps=%d" % (x, FPS),
                  "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "aac", "-b:a", "192k", dst])
    VAN, BOL = os.path.join(TMP, "van.mp4"), os.path.join(TMP, "bol.mp4")
    P.VAN, P.BOL = VAN, BOL
    vo, ti = P.voces()
    from vl import clips
    cat = {k: v for k, v, _ in clips.ranking(horas=72, reel=False)}
    cv = [(p[0], p[1], p[2]) for p in cat["clip-radio10-20261214-0826-0"]["palabras"]]
    cb = [(p[0], p[1], p[2]) for p in cat["clip-mitre-20261214-0806-0"]["palabras"]]
    # dónde cae la cabeza de Sylvestre dentro de la ventana (para que la colita del globo lo apunte)
    sx = int(SYLV[0] * W / 1280)

    # 1 · CONTEXTO: estudio de Radio 10 en la ventana; el globo de pauta arriba, apuntando a Sylvestre; después zoom a Vanoli
    d = P.dur(vo["contexto"]); fr = int(d * FPS) + 5
    tc = ti["contexto"]
    t_sy = next((a for w, a, b in tc if w.startswith("Gustavo")), 0.5)
    t_va = next((a for w, a, b in tc if w.startswith("Alejandro")), 3.5)
    t_fin = min(d - 2.5, max(t_va + 1.5, t_sy + 3.5))
    zoom_v = ("zoompan=z='if(lt(on,%d),1,min(2.2,1+1.2*(on-%d)/%d))':x='%d-iw/zoom/2':y='%d-ih/zoom/2':d=1:s=1280x720:fps=%d"
              % (int(t_fin * FPS), int(t_fin * FPS), max(1, fr - int(t_fin * FPS)), VCARA[0], VCARA[1], FPS))
    con_voz("contexto", ["-ss", "1", "-i", VAN, "-loop", "1", "-i", f"{TMP}/pauta.png"],
            armar(congelar(fr), zoom_v) + "," + zocalo("ALEJANDRO VANOLI", "PRESIDENTE DEL BANCO CENTRAL DE CRISTINA (2014-2015)")
            + pulso(1, 580, 330, t_sy, t_fin) + "," + MARCA,
            vo["contexto"], subt=tc)

    # 2 · FRAGMENTO: ventana con el estudio; globo de pauta y después la nube de pensamiento, arriba, apuntando a Sylvestre
    run("fragmento", ["-i", VAN, "-loop", "1", "-i", f"{TMP}/pauta.png", "-loop", "1", "-i", f"{TMP}/piensa.png", "-filter_complex",
        armar(vivo(), "") + "," + zocalo("ALEJANDRO VANOLI", "RADIO 10 · 14/12")
        + pulso(1, 580, 330, 0, 8.0) + pulso(2, 600, 330, 9.0, 15.5)
        + "," + MARCA + "," + subs_v(cv, 0, 17.9) + "[v];[0:a]aresample=%d[a]" % SR,
        "-map", "[v]", "-map", "[a]", "-t", "17.9"])

    # 3 · REBOBINAR y repetir: la cara GRANDE (cuadro de 1080)
    run("rebobina", ["-ss", "4.9", "-t", "2.2", "-i", VAN, "-i", f"{TMP}/scratch.wav", "-filter_complex",
        armar(vivo(), cara(VCARA[0], VCARA[1] - 20, 330) + ",reverse,setpts=PTS/2.5,eq=saturation=0.3:contrast=1.2,noise=alls=25:allf=t", True)
        + "," + titulo("<< REBOBINANDO", ZONA_T + 20, 84) + "[v];"
        "[0:a]aresample=%d,areverse,atempo=2.5,volume=0.6[r];[1:a]aresample=%d[s];[r][s]amix=inputs=2:duration=first:normalize=0[a]" % (SR, SR),
        "-map", "[v]", "-map", "[a]"])
    for i, lado in enumerate((300, 210)):
        run("repite%d" % i, ["-ss", "4.9", "-t", "2.15", "-i", VAN, "-filter_complex",
            armar(vivo(), cara(VCARA[0], VCARA[1] - 20, lado), True) + "," + titulo("«DE INDEPENDIENTE NO TIENE NADA»", ZONA_T + 10, 78, AMA)
            + "," + MARCA + "[v];[0:a]aresample=%d[a]" % SR, "-map", "[v]", "-map", "[a]"])

    # 4 · SELLO sobre la cara congelada
    run("sello", ["-ss", "6.9", "-i", VAN, "-i", f"{TMP}/sello.png", "-i", f"{TMP}/stamp.wav", "-i", f"{TMP}/drama.wav",
        "-filter_complex",
        armar(congelar(70), cara(VCARA[0], VCARA[1] - 20, 210) + ",eq=saturation=0.5", True) + "[f];"
        "[1:v]format=rgba,split[s1][s2];[s1]scale=1000:-2[sg];[s2]scale=820:-2[sn];"
        "[f][sg]overlay=x=(W-w)/2:y=%d-h/2:enable='between(t,0.36,0.44)':eval=init[f2];"
        "[f2][sn]overlay=x=(W-w)/2:y=%d-h/2:enable='gte(t,0.44)'[v];"
        "[2:a]aresample=%d,adelay=420|420[s1a];[3:a]aresample=%d,volume=0.9[d];[s1a][d]amix=inputs=2:duration=longest:normalize=0,apad=whole_dur=2.8[a]"
        % (CY + CS * 2 // 3, CY + CS * 2 // 3, SR, SR),
        "-map", "[v]", "-map", "[a]", "-t", "2.8"])

    # 5 · LA FICHA, apilada: foto arriba, cargos abajo (cada uno entra cuando la voz lo nombra)
    d = P.dur(vo["repaso"]); fr = int(d * FPS) + 5
    tr = ti["repaso"]
    t1 = next((a for w, a, b in tr if w.startswith("2014")), 2.2)
    t16 = next((a for w, a, b in tr if w.startswith("2016")), 5.0)
    t2 = next((a for w, a, b in tr if w.startswith("Alberto")), 7.0)
    t3 = next((a for w, a, b in reversed(tr) if w.lower().startswith("independiente")), d - 2.6)
    def linea(texto, y, z, col, t_):
        return titulo(texto, y, z, col, extra=":enable='gte(t,%.2f)'" % t_)
    con_voz("repaso", ["-ss", "1", "-i", VAN, "-i", f"{TMP}/ding.wav"],
            ("color=c=%s:s=%dx%d:r=%d:d=%.2f[bg];%s,%s,scale=520:-2,hue=s=0,pad=iw+20:ih+20:10:10:black,"
            "rotate=-0.04:c=none:ow=rotw(iw):oh=roth(ih)[m];[bg][m]overlay=(W-w)/2:%d,%s,%s,%s,%s,%s,%s,%s,%s" % (
                AMA, W, H, FPS, d, congelar(fr), cara(VCARA[0], VCARA[1] - 10, 300).replace("scale=%d:%d" % (CS, CS), "scale=520:520"),
                ZONA_T,
                titulo("¿INDEPENDIENTE?", 830, 96, "white"),
                linea("2014-2015", 960, 60, "black", t1), linea("PRESIDENTE DEL BANCO CENTRAL · CRISTINA", 1030, 40, "0x333333", t1),
                linea("2016 · PROCESADO POR DÓLAR FUTURO", 1100, 54, "0xD01E1E", t16), linea("JUNTO A CRISTINA Y KICILLOF", 1165, 40, "0x333333", t16),
                linea("2019-2021", 1225, 60, "black", t2), linea("JEFE DE LA ANSES · ALBERTO", 1290, 40, "0x333333", t2),
                linea("MUY INDEPENDIENTE", 1345, 66, "0xD01E1E", t3))).replace("fontcolor=black:borderw=8:bordercolor=black", "fontcolor=black:borderw=0:bordercolor=black")
            .replace("fontcolor=0x333333:borderw=8", "fontcolor=0x333333:borderw=0").replace("fontcolor=0xD01E1E:borderw=8", "fontcolor=0xD01E1E:borderw=0")
            + "," + P.karaoke(tr, 0, d + 1, por=3, size=60, y=1440),
            vo["repaso"],
            extra_audio=";[1:a]aresample=%d,volume=0.8,asplit=3[x1][x2][x3];[x1]adelay=%d|%d[d1];[x2]adelay=%d|%d[d2];[x3]adelay=%d|%d[d3];"
                        "[a0][d1][d2][d3]amix=inputs=4:duration=first:normalize=0[a]" % (SR, t1 * 1000, t1 * 1000, t16 * 1000, t16 * 1000, t2 * 1000, t2 * 1000))
    # (en la ficha el karaoke iría encima de los cargos: va en la franja libre de más abajo)

    # 6 · PUENTE a Mitre
    d = P.dur(vo["puente"]); fr = int(d * FPS) + 5
    con_voz("puente", ["-ss", "2", "-i", BOL],
            armar(congelar(fr), "zoompan=z='1+0.15*on/%d':x='640-iw/zoom/2':y='360-ih/zoom/2':d=1:s=1280x720:fps=%d" % (fr, FPS))
            + "," + zocalo("JAVIER BOLZICO", "PRESIDENTE DE ADEBA (BANCOS ARGENTINOS) · RADIO MITRE") + "," + MARCA,
            vo["puente"], subt=ti["puente"])

    # 7 · FRAGMENTO de Bolzico
    run("bolzico", ["-ss", "6.0", "-t", "16.6", "-i", BOL, "-filter_complex",
        armar(vivo(), "") + "," + zocalo("JAVIER BOLZICO", "PRESIDENTE DE ADEBA · RADIO MITRE · 14/12") + "," + MARCA + ","
        + subs_v(cb, 6.0, 22.6) + "[v];[0:a]aresample=%d[a]" % SR, "-map", "[v]", "-map", "[a]"])

    # 8 · "COMO HA OCURRIDO EN EL PASADO" sobre la cara de Vanoli, cada vez más cerca
    run("rebobina2", ["-ss", "18.6", "-t", "1.9", "-i", BOL, "-i", f"{TMP}/scratch.wav", "-filter_complex",
        armar(vivo(), "reverse,setpts=PTS/2.5,eq=saturation=0.3:contrast=1.2,noise=alls=25:allf=t") + "," + titulo("<< REBOBINANDO", ZONA_T + 20, 84)
        + "[v];[0:a]aresample=%d,areverse,atempo=2.5,volume=0.6[r];[1:a]aresample=%d[s];[r][s]amix=inputs=2:duration=first:normalize=0[a]" % (SR, SR),
        "-map", "[v]", "-map", "[a]"])
    for i, lado in enumerate((300, 200)):
        run("pasado%d" % i, ["-ss", "20.75", "-t", "1.75", "-i", BOL, "-ss", "1", "-i", VAN, "-filter_complex",
            armar(congelar(60, 1), cara(VCARA[0], VCARA[1] - 20, lado) + (",hue=s=0" if i else ""), True)
            + "," + titulo("«COMO HA OCURRIDO EN EL PASADO»", ZONA_T + 10, 78, AMA) + "[v];[0:a]aresample=%d[a]" % SR,
            "-map", "[v]", "-map", "[a]", "-t", "1.75"])

    # 9 · REMATE (karaoke grande, arriba de todo lo de abajo)
    d = P.dur(vo["remate"]); fr = int(d * FPS) + 20
    run("remate", ["-ss", "1", "-i", VAN, "-i", vo["remate"], "-i", f"{TMP}/boing.wav", "-filter_complex",
        armar(congelar(fr), cara(VCARA[0], VCARA[1] - 20, 260) + ",eq=brightness=-0.12", True) + ","
        + P.karaoke(ti["remate"], 0, d + 0.6, por=3, size=84, y=ZONA_T + 10) + "," + MARCA
        + "[v];[1:a]aresample=%d[vo];[2:a]aresample=%d,adelay=%d|%d[b];[vo][b]amix=inputs=2:duration=longest:normalize=0,apad=whole_dur=%.2f[a]"
        % (SR, SR, int(d * 1000) - 250, int(d * 1000) - 250, d + 0.6),
        "-map", "[v]", "-map", "[a]", "-t", "%.2f" % (d + 0.6)])

    # 10 · CALLBACK
    run("callback", ["-ss", "11.4", "-t", "2.5", "-i", VAN, "-filter_complex",
        armar(vivo(), cara(VCARA[0], VCARA[1] - 20, 260), True) + "," + titulo("«SALTANDO Y ABRAZÁNDOSE COMO MILITANTES»", ZONA_T + 10, 74, AMA)
        + "[v];[0:a]aresample=%d[a]" % SR, "-map", "[v]", "-map", "[a]"])

    # 11 · CIERRE: el logo animado de los reels (este es su formato original)
    P.sh(["ffmpeg", "-v", "error", "-y", "-ss", "2.4", "-i", segs[-1], "-frames:v", "1", f"{TMP}/vfondo_fin.jpg"])
    P.cierre_logo(f"{TMP}/vfin", 2.4, f"{TMP}/vfondo_fin.jpg")
    run("cierre", ["-framerate", str(FPS), "-i", f"{TMP}/vfin_f/%03d.jpg", "-f", "lavfi", "-t", "2.4", "-i", "anullsrc=r=%d:cl=stereo" % SR,
                   "-map", "0:v", "-map", "1:a", "-t", "2.4"])

    inp = []
    for x in segs:
        inp += ["-i", x]
    n = len(segs)
    fc = ("".join("[%d:v][%d:a]" % (i, i) for i in range(n)) + "concat=n=%d:v=1:a=1[v][a0];" % n +
          "[a0]asplit=2[voz][llave];[%d:a]aresample=%d,volume=0.32[mus];"
          "[mus][llave]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[musd];"
          "[voz][musd]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]" % (n, SR))
    P.sh(["ffmpeg", "-v", "error", "-y"] + inp + ["-stream_loop", "-1", "-i", P.MUSICA, "-filter_complex", fc,
          "-map", "[v]", "-map", "[a]"] + P.ENC + ["-movflags", "+faststart", SALIDA])
    print("LISTO", SALIDA, "%.1f s" % P.dur(SALIDA))


if __name__ == "__main__":
    main()
