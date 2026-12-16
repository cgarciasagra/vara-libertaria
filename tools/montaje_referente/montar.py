# -*- coding: utf-8 -*-
"""Montaje "Axel no es candidato" (nota de Majul, LN+ 14/12).
Alterna: MAJUL ponchado (audio original) / VARA (voz en off Fenrir + imágenes relacionadas + placas).
Uso: python3 montar.py FUENTE.mp4 CARPETA_VOZ SALIDA.mp4 --guion GUION.json [--offset SEG] [--hd FUENTE_HD.mp4 DESFASE_HD]
Formato y reglas: datos/sala/formato_referentes.md"""
import json, os, subprocess, sys, textwrap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import karaoke
from PIL import Image, ImageDraw, ImageFont

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
F_ANTON = REPO + "/motor/fuentes/anton.ttf"
F_MONT = REPO + "/motor/fuentes/montserrat.ttf"
LOGO = REPO + "/motor/logo.png"
MUSICA = REPO + "/musica/slick.mp3"
W, H, FPS = 1920, 1080, 30
FUENTES = {}          # "hd" → (archivo, desfase): si una pieza pide src="hd" y existe, se usa esa
TMP = os.environ.get("VL_MONTAJE_TMP", os.path.abspath("tmp_montaje"))
AMARILLO = (255, 212, 0)

def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(" ".join(cmd)[:300] + "\n" + r.stderr[-1500:])
    return r.stdout

def dur(f):
    return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).strip())

def png_texto(lineas, destino, tam=64, caja=True, color=(255, 255, 255), fondo=(0, 0, 0, 190), fuente=F_ANTON,
              ancho_max=1600, y=None, resaltar=None):
    """PNG transparente 1920x1080 con texto centrado abajo (subtítulo) o en y dado (placa)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(fuente, tam)
    txt = []
    for l in lineas:
        txt += textwrap.wrap(l, width=max(10, int(ancho_max / (tam * 0.52))))
    alto = len(txt) * int(tam * 1.18)
    y0 = (H - alto - 70) if y is None else y
    for i, l in enumerate(txt):
        bw = d.textlength(l, font=f)
        x = (W - bw) / 2
        yy = y0 + i * int(tam * 1.18)
        if caja:
            d.rectangle([x - 22, yy - 8, x + bw + 22, yy + int(tam * 1.12)], fill=fondo)
        c = AMARILLO if (resaltar and resaltar.lower() in l.lower()) else color
        d.text((x, yy), l, font=f, fill=c, stroke_width=0 if caja else 4, stroke_fill=(0, 0, 0))
    im.save(destino)
    return destino

def png_placa(titulo, cuerpo, fuente_txt, destino, lado="arriba"):
    """Placa de dato. lado: 'izq' / 'der' (columna angosta al costado, la persona va encuadrada del otro lado) o 'arriba'."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ft, fc, ff = ImageFont.truetype(F_ANTON, 70), ImageFont.truetype(F_MONT, 46), ImageFont.truetype(F_MONT, 32)
    if lado in ("izq", "der"):
        ancho, cols = 760, 27
    else:
        ancho, cols = W - 240, 52
    x0 = 90 if lado != "der" else W - 90 - ancho
    lineas = textwrap.wrap(cuerpo, cols)
    tl = textwrap.wrap(titulo.upper(), 22 if lado in ("izq", "der") else 44)
    fl = textwrap.wrap("Fuente: " + fuente_txt, 40 if lado in ("izq", "der") else 80)
    alto = 30 + len(tl) * 84 + 10 + len(lineas) * 60 + 18 + len(fl) * 40 + 24
    y0 = 150 if lado == "arriba" else max(120, (H - 230 - alto) // 2)
    d.rectangle([x0, y0, x0 + ancho, y0 + alto], fill=(10, 10, 10, 228))
    d.rectangle([x0, y0, x0 + 14, y0 + alto], fill=AMARILLO + (255,))
    y = y0 + 22
    for l in tl:
        d.text((x0 + 44, y), l, font=ft, fill=AMARILLO); y += 84
    y += 10
    for l in lineas:
        d.text((x0 + 44, y), l, font=fc, fill=(255, 255, 255), stroke_width=1, stroke_fill=(255, 255, 255)); y += 60
    y += 18
    for l in fl:
        d.text((x0 + 44, y), l, font=ff, fill=(220, 220, 220)); y += 40
    im.save(destino)
    return destino

def subtitulos_estimados(texto, d, base, n=6):
    """Parte el texto en frases de ~n palabras y reparte el tiempo según la cantidad de letras."""
    ws = texto.split()
    grupos = [" ".join(ws[i:i + n]) for i in range(0, len(ws), n)]
    tot = sum(len(g) for g in grupos) or 1
    t, out = 0.0, []
    for g in grupos:
        dd = d * len(g) / tot
        out.append((g, base + t, base + t + dd))
        t += dd
    return out

def _mov(seg, d):
    """Expresión de zoompan con acercamiento/paneo suave entre (z0,x0,y0) y (z1,x1,y1)."""
    n = max(1, int(d * FPS))
    z0, z1 = seg.get("z0", 1.0), seg.get("z1", 1.15)
    x0, x1 = seg.get("x0", 0.5), seg.get("x1", seg.get("x0", 0.5))
    y0, y1 = seg.get("y0", 0.5), seg.get("y1", seg.get("y0", 0.5))
    e = "(1-cos(PI*min(on/%d\\,1)))/2" % n
    Z = "(%f+(%f-%f)*%s)" % (z0, z1, z0, e)
    return ("z='%s':x='max(0\\,min(iw-iw/zoom\\,iw*(%f+(%f-%f)*%s)-iw/zoom/2))':y='max(0\\,min(ih-ih/zoom\\,ih*(%f+(%f-%f)*%s)-ih/zoom/2))'"
            % (Z, x0, x1, x0, e, y0, y1, y0, e))


def video_base(seg, fuente, offset, destino, d):
    if seg.get("archivo") and not os.path.isabs(seg["archivo"]):
        seg = dict(seg, archivo=os.path.join(REPO, seg["archivo"]))
    if seg.get("src") in FUENTES:
        fuente, offset = FUENTES[seg["src"]]
    """Arma el video (sin overlays) de un segmento: 'prog' (tramo del programa), 'toma' (archivo HD), 'foto' (still)."""
    vf_gris = ",hue=s=0,eq=contrast=1.05:brightness=-0.02" if seg.get("gris") else ""
    if seg["tipo"] == "prog" and seg.get("ventana"):
        a = seg["desde"] - offset
        x, y, w = seg["rect"]
        fa = seg["fondo"] - offset
        ancho = seg.get("ancho_ventana", 1240)
        alto = int(ancho * 9 / 16)
        fc = ("[1:v]crop=iw:ih*0.78:0:0,scale=%d:%d,boxblur=18:2,eq=brightness=-0.18:saturation=0.4,fps=%d[bg];"
              "[0:v]crop=iw*%.4f:iw*%.4f*9/16:iw*%.4f:ih*%.4f,scale=%d:%d:flags=lanczos,unsharp=5:5:0.5,"
              "pad=iw+16:ih+16:8:8:color=0xFFD400,fps=%d[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2-40,setsar=1,format=yuv420p"
              % (W, H, FPS, w, w, x, y, ancho, alto, FPS))
        sh(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % a, "-t", "%.3f" % d, "-i", fuente, "-ss", "%.3f" % fa, "-t", "%.3f" % d,
            "-i", fuente, "-filter_complex", fc, "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", destino])
    elif seg["tipo"] == "prog" and seg.get("rect"):
        # recorte fijo [x, y, ancho] en fracciones del cuadro (alto = ancho 16:9): poncha a Majul solo
        a = seg["desde"] - offset
        x, y, w = seg["rect"]
        vf = "crop=iw*%.4f:iw*%.4f*9/16:iw*%.4f:ih*%.4f,scale=%d:%d:flags=lanczos,unsharp=5:5:0.6,setsar=1,fps=%d%s" % (w, w, x, y, W, H, FPS, vf_gris)
        sh(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % a, "-t", "%.3f" % d, "-i", fuente, "-vf", vf,
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", destino])
    elif seg["tipo"] == "prog":
        a = seg["desde"] - offset
        cx = seg.get("cx", 0.5)          # centro horizontal del recorte (0-1), para ponchar a Majul
        zoom = seg.get("zoom", 1.0)      # 1.0 = recorte que saca el zócalo; >1 acerca más
        ch = 0.78 / zoom                 # alto del recorte (fracción) → saca la franja roja de abajo
        cw = ch                          # misma proporción 16:9
        vf = ("crop=iw*%.4f:ih*%.4f:max(0\\,min(iw-iw*%.4f\\,iw*%.4f-iw*%.4f/2)):ih*%.4f,scale=%d:%d,setsar=1,fps=%d%s"
              % (cw, ch, cw, cx, cw, seg.get("cy", 0.0), W, H, FPS, vf_gris))
        sh(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % a, "-t", "%.3f" % d, "-i", fuente, "-vf", vf,
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", destino])
    elif seg["tipo"] == "mov":
        # material del programa con movimiento NUESTRO: zoom y paneo de (z0,x0,y0) a (z1,x1,y1); x/y = centro (0-1)
        a = seg["desde"] - offset
        n = max(1, int(d * FPS))
        z0, z1 = seg.get("z0", 1.0), seg.get("z1", 1.3)
        x0, x1 = seg.get("x0", 0.5), seg.get("x1", seg.get("x0", 0.5))
        y0, y1 = seg.get("y0", 0.45), seg.get("y1", seg.get("y0", 0.45))
        ease = "(1-cos(PI*min(on/%d\\,1)))/2" % n          # arranca y termina suave
        Z = "(%f+(%f-%f)*%s)" % (z0, z1, z0, ease)
        X = "(%f+(%f-%f)*%s)" % (x0, x1, x0, ease)
        Y = "(%f+(%f-%f)*%s)" % (y0, y1, y0, ease)
        vf = ("crop=iw:ih*0.78:0:0,scale=%d:%d,setsar=1,fps=%d,"
              "zoompan=z='%s':x='max(0\\,min(iw-iw/zoom\\,iw*%s-iw/zoom/2))':y='max(0\\,min(ih-ih/zoom\\,ih*%s-ih/zoom/2))':d=1:s=%dx%d:fps=%d%s"
              % (W, H, FPS, Z, X, Y, W, H, FPS, vf_gris))
        sh(["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % a, "-t", "%.3f" % d, "-i", fuente, "-vf", vf,
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", destino])
    elif seg["tipo"] == "toma":
        vf = ("scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,fps=%d,zoompan=%s:d=1:s=%dx%d:fps=%d%s"
              % (W, H, W, H, FPS, _mov(seg, d), W, H, FPS, vf_gris))
        sh(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", seg["archivo"], "-t", "%.3f" % d, "-vf", vf,
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", destino])
    elif seg["tipo"] == "foto":
        vf = ("scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,zoompan=%s:d=1:s=%dx%d:fps=%d%s"
              % (W, H, W, H, _mov(seg, d), W, H, FPS, vf_gris))
        sh(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i", seg["archivo"], "-t", "%.3f" % d, "-vf", vf,
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", destino])
    elif seg["tipo"] == "negro":
        sh(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x101010:s=%dx%d:r=%d" % (W, H, FPS), "-t", "%.3f" % d,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", destino])

def bloque(i, b, fuente, offset, voz_dir):
    """Devuelve un mp4 1920x1080 con audio para el bloque b."""
    os.makedirs(TMP, exist_ok=True)
    out = os.path.join(TMP, "b%02d.mp4" % i)
    capas = []         # (png, desde, hasta)
    if b["tipo"] == "majul":
        d = b["hasta"] - b["desde"]
        cortes = b.get("planos") or [[b["hasta"], b["rect"]]]
        vis, t0 = [], b["desde"]
        for hasta, rect in cortes:
            vis.append((dict(tipo="prog", desde=t0, rect=rect, ventana=b.get("ventana"), fondo=b.get("fondo"),
                             src=b.get("src")), hasta - t0)); t0 = hasta
        fa, oa = (FUENTES[b["src"]] if b.get("src") in FUENTES else (fuente, offset))
        audio = ["-ss", "%.3f" % (b["desde"] - oa), "-t", "%.3f" % d, "-i", fa]
        pal = karaoke.tiempos(b["texto"], karaoke.envolvente(["-ss", "%.3f" % (b["desde"] - oa), "-t", "%.3f" % d, "-i", fa]))
        fade = True
    else:
        wav = os.path.join(voz_dir, b["voz"] + ".wav")
        dv = dur(wav)
        d = dv + b.get("cola", 0.35)
        audio = ["-i", wav]
        # reparto del tiempo entre las imágenes del bloque (en proporción a 'peso')
        tot = sum(v.get("peso", 1) for v in b["visual"])
        vis = [(v, d * v.get("peso", 1) / tot) for v in b["visual"]]
        pal = karaoke.tiempos(b["texto"], karaoke.envolvente(["-i", wav]))
        for k, p in enumerate(b.get("placas", [])):
            capas.append((png_placa(p["titulo"], p["cuerpo"], p["fuente"], os.path.join(TMP, "p%02d_%02d.png" % (i, k)), p.get("lado", "arriba")),
                          p["desde"] * dv, p["hasta"] * dv))
        for k, p in enumerate(b.get("sellos", [])):
            capas.append((png_texto([p["texto"]], os.path.join(TMP, "x%02d_%02d.png" % (i, k)), tam=120, caja=False,
                                    color=AMARILLO, y=380), p["desde"] * dv, p["hasta"] * dv))
    # video base: concatenar las imágenes del bloque
    piezas = []
    for k, (v, dd) in enumerate(vis):
        p = os.path.join(TMP, "v%02d_%02d.mp4" % (i, k))
        video_base(v, fuente, offset, p, dd)
        piezas.append(p)
    lista = os.path.join(TMP, "l%02d.txt" % i)
    open(lista, "w").write("".join("file '%s'\n" % p for p in piezas))
    base = os.path.join(TMP, "base%02d.mp4" % i)
    sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", base])
    # overlays + audio
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", base] + audio
    fc, last = [], "[0:v]"
    for k, (png, x, y) in enumerate(capas):
        cmd += ["-i", png]
        fc.append("%s[%d:v]overlay=0:0:enable='between(t,%.3f,%.3f)'[o%d]" % (last, k + 2, x, y, k))
        last = "[o%d]" % k
    fc.append("[1:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur=%.3f,afade=t=in:d=0.06,afade=t=out:st=%.3f:d=0.12,loudnorm=I=-16:TP=-1.5:LRA=11[a]" % (d, max(0, d - 0.12)))
    cmd += ["-filter_complex", ";".join(fc), "-map", last if capas else "0:v", "-map", "[a]", "-t", "%.3f" % d,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out]
    sh(cmd)
    return out, dur(out), b["tipo"], pal

def montar(fuente, voz_dir, salida, guion, offset):
    hechos = [bloque(i, b, fuente, offset, voz_dir) for i, b in enumerate(guion)]
    lista = os.path.join(TMP, "todo.txt")
    open(lista, "w").write("".join("file '%s'\n" % h[0] for h in hechos))
    crudo = os.path.join(TMP, "crudo.mp4")
    sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", crudo])
    total = dur(crudo)
    # música baja solo debajo de la voz en off (no debajo de Majul), logo arriba a la izquierda
    t, on = 0.0, []
    eventos = []
    for _, d, tipo, pal in hechos:
        eventos.append((t, pal))
        if tipo == "vara":
            on.append("between(t,%.2f,%.2f)" % (t, t + d))
        t += d
    cond = "+".join(on) or "0"
    sub = karaoke.ass(eventos, os.path.join(TMP, "karaoke.ass"))
    sh(["ffmpeg", "-v", "error", "-y", "-i", crudo, "-stream_loop", "-1", "-i", MUSICA, "-i", LOGO, "-filter_complex",
        "[2:v]scale=170:-1,format=rgba,colorchannelmixer=aa=0.92[lg];[0:v][lg]overlay=40:34,subtitles=%s:fontsdir=%s[v];"
        "[1:a]volume=0.10,volume=enable='not(%s)':volume=0,afade=t=out:st=%.2f:d=1.5[m];"
        "[0:a][m]amix=inputs=2:duration=first:normalize=0[a]" % (sub, os.path.dirname(F_ANTON), cond, total - 1.6),
        "-map", "[v]", "-map", "[a]", "-t", "%.3f" % total, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", salida])
    return salida, total

if __name__ == "__main__":
    fuente, voz_dir, salida = sys.argv[1:4]
    offset = float(sys.argv[sys.argv.index("--offset") + 1]) if "--offset" in sys.argv else 870.0
    if "--hd" in sys.argv:
        FUENTES["hd"] = (sys.argv[sys.argv.index("--hd") + 1], float(sys.argv[sys.argv.index("--hd") + 2]))
    gpath = sys.argv[sys.argv.index("--guion") + 1] if "--guion" in sys.argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "guion.json")
    guion = json.load(open(gpath, encoding="utf-8"))
    print(montar(fuente, voz_dir, salida, guion, offset))
