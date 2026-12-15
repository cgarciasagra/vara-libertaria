# -*- coding: utf-8 -*-  (montaje)
"""
EDITOR DESDE LA ESCALETA (15/12): arma el informe a partir de la escaleta final de la sala de guionistas (fx/sala.py),
sin un programa hecho a mano para cada tema. Horizontal 1280x720 (YouTube / Facebook).

Piezas que sabe armar (las mismas que la sala puede pedir):
  gancho   → planteo en GRIS (la frase de él) + golpe en COLOR con un sello chico en la esquina
  clip     → fragmento con zócalo (los primeros segundos), subtítulo karaoke y, si se pide, una aparición:
             modo_pauta (se prende sobre el que habla), subtitulo_ironico, zoom_brusco, sello
  rebobinar→ efecto de rebobinado y se repite SU frase
  voz      → voz en off (Fenrir) sobre el video de un clip, con karaoke
  cartel   → ultimo_momento / antes_despues sobre un fondo
  remate   → fragmento final + cartel chico, y el logo animado
Música abajo de todo (se baja sola cuando hay voz). El video nunca se frena.
Uso: python -m fx.montaje datos/sala/<nombre>.json [salida.mp4]
"""
import os, sys, json, math, hashlib, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "tools"))
sys.path.insert(0, RAIZ)
import prueba_informe as P
from fx import apariciones as A

W, H, FPS, SR, F = P.W, P.H, P.FPS, P.SR, P.F
AMA = (255, 212, 0, 255); ROJO = (215, 25, 35, 255); NEG = (0, 0, 0, 255); BLA = (255, 255, 255, 255); VERDE = (40, 200, 90, 255)
CROP = "crop=iw:ih*0.84:0:0"          # sin la franja de abajo del canal de origen (sus letras chocan con nuestros subtítulos)
ZOC_SEG = 3.2


def limpio(t):
    """La fuente del canal no tiene emojis ni símbolos raros (salían cuadraditos): se sacan."""
    import re
    t = re.sub(r"[^\w\s¿?¡!.,:;'\"«»%$\-+/()|&#]", "", t or "", flags=re.UNICODE)
    return re.sub(r"\s+", " ", t).strip()


def fA(z):
    return ImageFont.truetype(F, z)


def ease(x):
    x = max(0, min(1, x)); return 1 - (1 - x) ** 3


def back(x):
    x = max(0, min(1, x)); return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2


def tt(s):
    return np.arange(int(SR * s)) / SR


class Montaje:
    def __init__(self, esc, nombre):
        from vl import clips
        self.esc, self.nombre = esc, nombre
        self.tmp = os.path.join(RAIZ, "_montaje", nombre)
        os.makedirs(self.tmp, exist_ok=True)
        P.TMP = self.tmp
        P.segs.clear()
        self.cat = clips.catalogo()
        self.norm = {}
        rng = np.random.default_rng(5)
        w = lambda n, y: (A._wav(os.path.join(self.tmp, n + ".wav"), y), os.path.join(self.tmp, n + ".wav"))[1]
        self.snd = {
            "golpe": w("golpe", 0.8 * np.sin(2 * np.pi * (70 - 30 * tt(0.35)) * tt(0.35)) * np.exp(-10 * tt(0.35))),
            "whoosh": w("whoosh", 0.35 * np.convolve(rng.standard_normal(len(tt(0.5))), np.ones(20) / 20, "same") * np.sin(np.pi * tt(0.5) / 0.5) ** 2),
            "rebobina": w("rebobina", 0.25 * np.sin(2 * np.pi * (300 + 1800 * tt(0.6)) * tt(0.6)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 30 * tt(0.6))))),
            "jingle": w("jingle", np.concatenate([0.3 * np.sin(2 * np.pi * fr * tt(0.16)) * np.exp(-6 * tt(0.16)) for fr in (784, 988, 1175, 1568)])),
            "pip": A.pip_wav(os.path.join(self.tmp, "pip.wav")),
            "ding": w("ding", 0.3 * (np.sin(2 * np.pi * 1320 * tt(0.8)) + 0.5 * np.sin(2 * np.pi * 2640 * tt(0.8))) * np.exp(-4 * tt(0.8))),
        }

    # ------------------------------------------------------------------ material
    def video(self, cid):
        """El clip normalizado (1280x720, 25 fps, sin la franja de abajo del canal)."""
        if cid in self.norm:
            return self.norm[cid]
        cl = self.cat[cid]
        dst = os.path.join(self.tmp, "n_" + cid + ".mp4")
        if not os.path.exists(dst):
            P.sh(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(RAIZ, cl["video"]), "-vf",
                  "%s,scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,fps=%d" % (CROP, W, H, W, H, FPS),
                  "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "aac", "-ar", str(SR), "-ac", "2", "-b:a", "192k", dst])
        self.norm[cid] = dst
        return dst

    ARREGLOS = {"miley": "Milei", "milley": "Milei", "mileí": "Milei", "mile": "Milei", "kichiloff": "Kicillof",
                "kiciloff": "Kicillof", "kicilof": "Kicillof", "caputto": "Caputo", "bulrrich": "Bullrich"}

    def palabras(self, cid):
        """Los tiempos de cada palabra; con los nombres que la transcripción escribe mal, corregidos."""
        import re
        out = []
        for p in self.cat[cid].get("palabras") or []:
            w = p[0]
            m = re.match(r"^([¿¡\"'(]*)(.*?)([.,;:!?\"')]*)$", w)
            if m and m.group(2).lower() in self.ARREGLOS:
                w = m.group(1) + self.ARREGLOS[m.group(2).lower()] + m.group(3)
            out.append((w, p[1], p[2]))
        return out

    def rango(self, cid, d, h):
        dur = float(self.cat[cid].get("dur") or P.dur(self.video(cid)))
        d = max(0.0, float(d or 0)); h = min(dur, float(h if h is not None else dur))
        if h - d < 0.8:
            h = min(dur, d + 3)
        # que no corte una palabra por la mitad
        for w_, a, b in self.palabras(cid):
            if a < h < b and b - h < 1.0:
                h = min(dur, b + 0.12)
                break
        return d, h

    def quien(self, cid):
        cl = self.cat[cid]
        q = (cl.get("quien") or "").strip()
        canal = (cl.get("canal") or "").split(",")[-1].strip() or cl.get("fuente") or ""
        generico = (not q) or q.lower().startswith(("el ", "la ", "un ", "una ", "—"))
        fecha = (cl.get("fecha") or "")[8:10] + "/" + (cl.get("fecha") or "")[5:7]
        return ((canal if generico else q).upper(), ("%s · %s" % (canal, fecha)).upper() if not generico else fecha)

    def cara(self, cid, seg):
        """Centro de la cara más grande en ese segundo (para el modo pauta y el zoom)."""
        try:
            import cv2
            jpg = os.path.join(self.tmp, "cara_%s_%d.jpg" % (cid, int(seg * 10)))
            P.sh(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % seg, "-i", self.video(cid), "-frames:v", "1", jpg])
            im = cv2.imread(jpg, cv2.IMREAD_GRAYSCALE)
            cc = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
            caras = cc.detectMultiScale(im, 1.1, 5, minSize=(60, 60))
            if len(caras):
                x, y, w, h = max(caras, key=lambda r: r[2] * r[3])
                return int(x + w / 2), int(y + h / 2), int(w)
        except Exception:
            pass
        return W // 2, int(H * 0.38), 180

    # ------------------------------------------------------------------ capas animadas
    def capas(self, nombre, dur, dibujar):
        carp = os.path.join(self.tmp, "c_%02d_%s" % (len(P.segs), nombre)); os.makedirs(carp, exist_ok=True)
        for i in range(int(dur * FPS) + 1):
            im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dibujar(im, ImageDraw.Draw(im), i / FPS)
            im.save(os.path.join(carp, "%03d.png" % i), compress_level=1)
        return os.path.join(carp, "%03d.png")

    def pieza(self, nombre, ins, vfiltro, capa=None, sonidos=(), audio="0:a", dur=None):
        """ins: entradas; vfiltro: cadena sobre [0:v] que termina en [b]; capa: PNGs encima; sonidos [(clave, seg)]."""
        out = os.path.join(self.tmp, "s%02d-%s.mp4" % (len(P.segs), nombre))
        args = list(ins)
        if capa:
            args += ["-framerate", str(FPS), "-i", capa]
        nk = args.count("-i")
        for k, _ in sonidos:
            args += ["-i", self.snd[k]]
        fc = vfiltro
        fc += (";[b][%d:v]overlay=0:0:eof_action=pass[v]" % (nk - 1)) if capa else ";[b]null[v]"
        if sonidos:
            fc += A.mezcla_sonidos(audio, [(nk + j, s) for j, (_, s) in enumerate(sonidos)], nk)
        else:
            fc += ";[%s]aresample=%d[a]" % (audio, SR)
        # 15/12 (dueño: "al final hay desfasaje"): si el audio de una pieza es más corto que su video, en el concat todo lo
        # que viene después se corre; se rellena con silencio y se corta al largo del video
        P.sh(["ffmpeg", "-v", "error", "-y"] + args + ["-filter_complex", fc, "-map", "[v]", "-map", "[a]"] +
             (["-t", "%.2f" % dur] if dur else []) + P.ENC + [out])
        self.igualar(out)
        P.segs.append(out)
        return out

    @staticmethod
    def largo(f, tipo):
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", tipo, "-show_entries", "stream=duration", "-of", "csv=p=0", f],
                           capture_output=True, text=True).stdout.strip()
        try:
            return float(r.split()[0])
        except Exception:
            return 0.0

    def igualar(self, f):
        """Audio exactamente del largo del video (si no, en el concat todo lo de después se corre)."""
        v, a = self.largo(f, "v"), self.largo(f, "a")
        if v and abs(v - a) > 0.04:
            tmp = f.replace(".mp4", "-ig.mp4")
            P.sh(["ffmpeg", "-v", "error", "-y", "-i", f, "-af", "apad", "-t", "%.3f" % v, "-c:v", "copy", "-c:a", "aac",
                  "-ar", str(SR), "-ac", "2", "-b:a", "160k", tmp])
            os.replace(tmp, f)

    def zocalo(self, cid):
        n, c = self.quien(cid)
        en = ":enable='lt(t,%.1f)'" % ZOC_SEG
        return ("drawbox=x=0:y=36:w=%d:h=78:color=0xFFD400@1:t=fill%s,drawbox=x=0:y=114:w=%d:h=40:color=black@0.85:t=fill%s,"
                "drawtext=fontfile=%s:textfile=%s:fontsize=50:fontcolor=black:x=24:y=46%s,"
                "drawtext=fontfile=%s:textfile=%s:fontsize=24:fontcolor=white:x=24:y=122%s" % (
                    min(W, 60 + 30 * len(n)), en, min(W, 60 + 13 * len(c)), en, F, P.tf(n), en, P.FM, P.tf(c), en))

    # ------------------------------------------------------------------ piezas
    def sello_png(self, texto, color=VERDE):
        """Sello CHICO en una esquina (15/12, dueño: nunca tapa la prueba)."""
        def dib(im, d, t):
            if t < 0.15:
                return
            s = back((t - 0.15) / 0.22)
            sz = int(46 * (1.6 - 0.6 * min(1, s)))
            w_ = d.textlength(texto, font=fA(sz))
            capa = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dc = ImageDraw.Draw(capa)
            x0, y0 = W - w_ - 70, 40
            dc.rounded_rectangle((x0 - 18, y0 - 10, x0 + w_ + 18, y0 + sz + 20), 12, outline=color, width=7, fill=(0, 0, 0, 150))
            dc.text((x0, y0), texto, font=fA(sz), fill=color)
            im.alpha_composite(capa.rotate(-5, resample=Image.BICUBIC, center=(x0 + w_ / 2, y0 + sz / 2)))
        return dib

    def gancho(self, g):
        pl, go = g.get("planteo") or {}, g.get("golpe") or {}
        if pl.get("clip") in self.cat:
            d, h = self.rango(pl["clip"], pl.get("desde"), pl.get("hasta"))
            # el planteo del gancho es corto (2-4 s, regla del dueño): si viene largo, se queda con el final de la frase
            if h - d > 4.5:
                d = self.rango(pl["clip"], h - 4.0, h)[0]
                for w_, a, b_ in self.palabras(pl["clip"]):   # que arranque en el comienzo de una palabra
                    if a <= d < b_:
                        d = a
                        break
            self.pieza("gancho-planteo", ["-ss", "%.2f" % d, "-t", "%.2f" % (h - d), "-i", self.video(pl["clip"])],
                       "[0:v]hue=s=0,eq=contrast=1.08,%s,%s[b]" % (P.MARCA, P.karaoke(self.palabras(pl["clip"]), d, h, size=56)))
        if go.get("clip") in self.cat:
            d, h = self.rango(go["clip"], go.get("desde"), go.get("hasta"))
            texto = limpio(go.get("texto_en_color")).upper()[:28]
            capa = self.capas("golpe", h - d, self.sello_png(texto)) if texto else None
            self.pieza("gancho-golpe", ["-ss", "%.2f" % d, "-t", "%.2f" % (h - d), "-i", self.video(go["clip"])],
                       "[0:v]%s,%s[b]" % (P.MARCA, P.karaoke(self.palabras(go["clip"]), d, h, size=56)), capa,
                       [("golpe", 0.12)] if texto else [])

    def en_camara(self, cid, seg):
        """15/12 (dueño: 'muestra a Feinmann como tildado'): si el que habla NO está en cámara (por teléfono, en un
        recuadro chico), no se muestra el estudio de otro: va su audio sobre imágenes del tema. Lo mira Gemini en un cuadro."""
        cl = self.cat[cid]
        q = (cl.get("quien") or "").strip()
        if not q or q.lower().startswith(("el ", "la ", "un ", "una ")):
            return True
        clave = (cid, int(seg))
        if not hasattr(self, "_camara"):
            self._camara = {}
        if clave in self._camara:
            return self._camara[clave]
        ok = True
        try:
            import base64
            from fx import ia
            from vl.comun import cfg
            jpg = os.path.join(self.tmp, "cam_%s_%d.jpg" % (cid, int(seg)))
            P.sh(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % seg, "-i", self.video(cid), "-frames:v", "1", "-vf", "scale=640:-2", jpg])
            pedido = ('En esta imagen de un programa de radio/TV, ¿se ve a %s en cámara, grande, hablando? Si solo está en un '
                      'recuadro chico, en una foto, o directamente no aparece (habla por teléfono) la respuesta es no. '
                      'JSON: {"en_camara": true|false}' % q)
            j, _ = ia.llamar(cfg(), [{"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(open(jpg, "rb").read()).decode()}},
                                     {"text": pedido}], tipo="texto", temperatura=0.1, timeout=60)
            ok = bool((j or {}).get("en_camara", True))
        except Exception as e:
            print("en_camara: %s" % str(e)[:120])
        self._camara[clave] = ok
        return ok

    def politico(self, cid):
        """¿El que habla es un político (no periodista)? Por la lista de personas del archivo (tipo 'politica')."""
        try:
            from vl.comun import cfg, norm
            q = norm(self.cat[cid].get("quien") or "")
            for pid, p in ((cfg().get("archivo") or {}).get("personas") or {}).items():
                if isinstance(p, dict) and p.get("tipo") == "politica" and pid.split("-")[-1] in q:
                    return True
        except Exception:
            pass
        return False

    def opositor(self, cid):
        return (self.cat[cid].get("bando") or "").startswith("opos")

    def clip(self, b, primera_vez):
        cid = b["clip"]; d, h = self.rango(cid, b.get("desde"), b.get("hasta"))
        ap = b.get("aparicion") if b.get("aparicion") not in (None, "null", "") else None
        gris = self.opositor(cid)
        if gris and ap not in ("zoom_brusco",) and not self.politico(cid):
            ap = "modo_pauta"      # hoja de ruta v2: periodistas y medios opositores en gris + MODO PAUTA; políticos, solo gris y cargo
        en = max(d, min(h - 1.0, float(b.get("en_seg") if b.get("en_seg") is not None else d + 0.8)))
        t_ap = en - d
        texto = limpio(b.get("texto_aparicion"))
        filtro = "[0:v]%s%s%s,%s" % ("hue=s=0,eq=contrast=1.08," if gris else "", self.zocalo(cid) + "," if primera_vez else "",
                                      P.MARCA, P.karaoke(self.palabras(cid), d, h))
        capa, sonidos = None, []
        if ap == "zoom_brusco":
            cx, cy, _ = self.cara(cid, en)
            z = 1.55
            wz, hz = int(W / z) // 2 * 2, int(H / z) // 2 * 2
            x, y = max(0, min(W - wz, cx - wz // 2)), max(0, min(H - hz, cy - hz // 2))
            filtro = ("[0:v]split[n][z];[z]crop=%d:%d:%d:%d,scale=%d:%d,setsar=1[zz];[n][zz]overlay=0:0:enable='gte(t,%.2f)'"
                      % (wz, hz, x, y, W, H, t_ap)) + "," + filtro[len("[0:v]"):]
            sonidos = [("whoosh", max(0, t_ap - 0.15))]
        elif ap == "modo_pauta":
            cx, cy, cw = self.cara(cid, en)
            px, py = min(W - 170, max(170, cx)), min(H - 120, cy + int(cw * 1.3))     # en el pecho
            capa = self.capas("pauta", h - d, lambda im, dd, t: self.caja_pauta(dd, t - t_ap, px, py))
            sonidos = [("pip", t_ap)]
        elif ap == "subtitulo_ironico" and texto:
            lect = A.tiempo_lectura(texto)
            def dib(im, dd, t):
                if t_ap <= t <= t_ap + lect:
                    k = back((t - t_ap) / 0.2)
                    sz = int(60 * min(1, k)) or 1
                    while dd.textlength(texto.upper(), font=fA(sz)) > W - 60 and sz > 24:
                        sz -= 2
                    tw = dd.textlength(texto.upper(), font=fA(sz))
                    dd.text(((W - tw) / 2, 200), texto.upper(), font=fA(sz), fill=AMA, stroke_width=6, stroke_fill=NEG)
            capa = self.capas("ironico", h - d, dib)
            sonidos = [("pip", t_ap)]
        elif ap == "sello" and texto:
            dib0 = self.sello_png(texto.upper()[:24], AMA)
            capa = self.capas("sello", h - d, lambda im, dd, t: dib0(im, dd, t - t_ap) if t >= t_ap else None)
            sonidos = [("golpe", t_ap + 0.1)]
        if not gris and not self.en_camara(cid, (d + h) / 2):
            # el que habla no está en cámara: su voz sobre imágenes de lo que dice; el cartel aclara que es por teléfono
            n, c_ = self.quien(cid)
            imgs = self.esc_imagenes or ["Milei en el G20"]
            fondo_v = self.broll(imgs, h - d, "tel%02d" % len(P.segs))
            nom = n + " (POR TELÉFONO)"
            en_z = ":enable='lt(t,%.1f)'" % ZOC_SEG
            zoc = ("drawbox=x=0:y=36:w=%d:h=78:color=0xFFD400@1:t=fill%s,drawtext=fontfile=%s:textfile=%s:fontsize=46:fontcolor=black:x=24:y=48%s"
                   % (min(W, 60 + 26 * len(nom)), en_z, F, P.tf(nom), en_z))
            self.pieza("clip-tel", ["-i", fondo_v, "-ss", "%.2f" % d, "-t", "%.2f" % (h - d), "-i", self.video(cid)],
                       "[0:v]%s,%s,%s[b]" % (zoc, P.MARCA, P.karaoke(self.palabras(cid), d, h)), capa, sonidos, audio="1:a", dur=h - d)
            return
        self.pieza("clip", ["-ss", "%.2f" % d, "-t", "%.2f" % (h - d), "-i", self.video(cid)], filtro + "[b]", capa, sonidos)

    def caja_pauta(self, d, t, x0, y0):
        """MODO PAUTA: chico, entra con rebote, el interruptor se prende. Sin cifra, sin globo (reglas del dueño)."""
        if t < 0:
            return
        s = back(t / 0.25)
        bw, bh = int(290 * s), int(112 * s)
        if bw < 20:
            return
        d.rounded_rectangle((x0 - bw // 2, y0 - bh // 2, x0 + bw // 2, y0 + bh // 2), 16, fill=(15, 15, 15, 225), outline=AMA, width=4)
        if s < 0.95:
            return
        xa, ya = x0 - 135, y0 - 50
        d.text((xa + 12, ya + 4), "MODO PAUTA", font=fA(38), fill=BLA)
        on = t > 0.7
        k = ease((t - 0.7) / 0.2) if on else 0
        sx, sy = xa + 12, ya + 54
        d.rounded_rectangle((sx, sy, sx + 92, sy + 40), 20, fill=VERDE if on else (120, 120, 120, 255))
        cx = sx + 20 + 52 * k
        d.ellipse((cx - 16, sy + 4, cx + 16, sy + 36), fill=BLA)
        d.text((sx + 106, sy - 2), "ACTIVADO" if on else "OFF", font=fA(36), fill=VERDE if on else (150, 150, 150, 255))

    def rebobinar(self, b):
        cid = b["clip"]; d, h = self.rango(cid, b.get("desde"), b.get("hasta"))
        # 0,7 s de rebobinado (el tramo al revés, rápido, con rayas) y después SU frase otra vez
        rd = min(2.8, h - d)
        self.pieza("rebobina", ["-ss", "%.2f" % d, "-t", "%.2f" % rd, "-i", self.video(cid), "-f", "lavfi", "-t", "0.7", "-i",
                                "anullsrc=r=%d:cl=stereo" % SR],
                   "[0:v]reverse,setpts=PTS/4,fps=%d,eq=saturation=0.4:contrast=1.3,noise=alls=25:allf=t,"
                   "drawtext=fontfile=%s:text='◀◀':fontsize=90:fontcolor=white:borderw=6:bordercolor=black:x=60:y=60[b]" % (FPS, F),
                   None, [("rebobina", 0.0)], audio="1:a", dur=0.7)
        self.pieza("repite", ["-ss", "%.2f" % d, "-t", "%.2f" % (h - d), "-i", self.video(cid)],
                   "[0:v]%s%s,%s[b]" % ("hue=s=0,eq=contrast=1.08," if self.opositor(cid) else "", P.MARCA,
                                        P.karaoke(self.palabras(cid), d, h, size=60)))

    def voz(self, b, k):
        texto = (b.get("texto") or "").strip()
        if not texto:
            return
        clave = "v%02d" % k
        P.LOCUCION = {clave: texto}
        vo, ti = P.voces()
        dv = P.dur(vo[clave])
        imgs = [x for x in (b.get("imagenes") or []) if isinstance(x, str) and x.strip()]
        if imgs:
            # 15/12 (dueño): la refutación va sobre imágenes de lo que dice el guion, cambiando cada ~3 s
            fondo_v = self.broll(imgs, dv, clave)
            self.pieza("voz", ["-i", fondo_v, "-i", vo[clave]],
                       "[0:v]%s,%s[b]" % (P.MARCA, P.karaoke(ti[clave], 0, dv + 1, size=54)), None, [], audio="1:a", dur=dv)
            return
        fondo = b.get("fondo_clip") if b.get("fondo_clip") in self.cat else self.ultimo
        if fondo:
            seg = max(0.0, float(self.cat[fondo].get("dur") or 6) / 2 - dv / 2)
            ins = ["-ss", "%.2f" % seg, "-i", self.video(fondo), "-i", vo[clave]]
            vf = "[0:v]trim=duration=%.2f,setpts=PTS-STARTPTS,eq=brightness=-0.06:saturation=0.8,%s,%s[b]" % (dv, P.MARCA, P.karaoke(ti[clave], 0, dv + 1, size=54))
            # si el fondo es más corto que la voz, se congela el último cuadro (tpad), el video no queda negro
            vf = vf.replace("setpts=PTS-STARTPTS,", "setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=%.2f," % dv)
        else:
            ins = ["-f", "lavfi", "-i", "color=c=0x101018:s=%dx%d:r=%d" % (W, H, FPS), "-i", vo[clave]]
            vf = "[0:v]%s,%s[b]" % (P.MARCA, P.karaoke(ti[clave], 0, dv + 1, size=54))
        self.pieza("voz", ins, vf, None, [], audio="1:a", dur=dv)

    # ------------------------------------------------------------------ imágenes para la voz en off
    PERSONAS_TOMAS = {"milei": "javier-milei", "trump": "donald-trump", "caputo": "luis-caputo", "bullrich": "patricia-bullrich",
                      "kicillof": "axel-kicillof", "cristina": "cristina-kirchner", "massa": "sergio-massa"}

    def _toma(self, desc):
        """Video HD de la persona que se nombra (tomas_hd/, solo las aprobadas)."""
        import glob, random
        from vl.comun import norm
        idx = {}
        try:
            idx = json.load(open(os.path.join(RAIZ, "tomas_hd", "indice.json"), encoding="utf-8"))
        except Exception:
            pass
        n = norm(desc)
        for clave, pid in self.PERSONAS_TOMAS.items():
            if clave in n:
                ops = [f for f in glob.glob(os.path.join(RAIZ, "tomas_hd", pid + "__*.mp4"))
                       if not (idx.get(os.path.basename(f)[:-4]) or {}).get("bloqueada")]
                if ops:
                    return random.Random(desc).choice(ops)
        return None

    def _escena(self, desc):
        """Foto aprobada de la biblioteca de escenas (escenas/aprobadas/<tema>/)."""
        import glob, random
        from vl.comun import norm
        n = norm(desc)
        for carp in sorted(glob.glob(os.path.join(RAIZ, "escenas", "aprobadas", "*"))):
            tema = os.path.basename(carp).replace("_", " ")
            if os.path.isdir(carp) and tema in n:
                fs = glob.glob(os.path.join(carp, "*.jpg"))
                if fs:
                    return random.Random(desc).choice(fs)
        return None

    def _generar(self, desc):
        """Foto creada con IA (Cloudflare FLUX), estilo foto periodística; queda guardada para no repetir el gasto."""
        import base64, requests
        carp = os.path.join(RAIZ, "_montaje", "_broll"); os.makedirs(carp, exist_ok=True)
        dst = os.path.join(carp, hashlib.sha1(desc.encode()).hexdigest()[:16] + ".jpg")
        if os.path.exists(dst):
            return dst
        cuenta, token = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip(), os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
        if not cuenta or not token:
            return None
        from fx.caricaturas import MODELO
        prompt = (desc + ". Professional news photograph, photorealistic, natural light, sharp focus, 16:9, "
                  "no text, no watermark, no logos")
        try:
            r = requests.post("https://api.cloudflare.com/client/v4/accounts/%s/ai/run/%s" % (cuenta, MODELO),
                              headers={"Authorization": "Bearer " + token}, timeout=120,
                              files={"prompt": (None, prompt), "width": (None, "1024"), "height": (None, "576")})
            if r.status_code >= 400:
                print("broll: Cloudflare %d %s" % (r.status_code, r.text[:120])); return None
            if r.headers.get("content-type", "").startswith("image/"):
                datos = r.content
            else:
                j = r.json(); datos = base64.b64decode((j.get("result") or {}).get("image") or j.get("image"))
            open(dst, "wb").write(datos)
            return dst
        except Exception as e:
            print("broll: %s" % str(e)[:150]); return None

    def broll(self, descs, dur, clave, paso=3.0):
        """Fondo de la voz en off: una imagen o toma por cada ~3 s (video de la persona si la hay; si no, escena aprobada;
        si no, foto creada con IA; si no, una foto de Milei). Zoom lento en las fotos; cortes secos."""
        import glob
        n = max(1, int(math.ceil(dur / paso)))
        partes = []
        for i in range(n):
            desc = descs[i % len(descs)]
            seg = min(paso, dur - i * paso) + 0.04
            out = os.path.join(self.tmp, "br_%s_%02d.mp4" % (clave, i))
            toma = self._toma(desc)
            img = None if toma else (self._escena(desc) or self._generar(desc))
            if not toma and not img:
                fs = sorted(glob.glob(os.path.join(RAIZ, "fotos", "_auto", "auto-javier-milei*.jpg")))
                img = fs[i % len(fs)] if fs else None
            if toma:
                dtoma = self.largo(toma, "v") or 6.0
                ini = (0.5 + 3.1 * i) % max(0.5, dtoma - seg - 0.2) if dtoma > seg + 0.7 else 0.0
                P.sh(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % ini, "-i", toma, "-t", "%.2f" % seg, "-an", "-vf",
                      "crop=iw:ih*0.80:0:0,scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,fps=%d" % (W, H, W, H, FPS),
                      "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", out])
                if self.largo(out, "v") < seg - 0.3:      # toma corta: se repite
                    P.sh(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", toma, "-t", "%.2f" % seg, "-an", "-vf",
                          "crop=iw:ih*0.80:0:0,scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,fps=%d" % (W, H, W, H, FPS),
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", out])
            elif img:
                fr = int(seg * FPS) + 1
                z0, z1 = (1.0, 1.12) if i % 2 == 0 else (1.12, 1.0)
                P.sh(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", img, "-t", "%.2f" % seg, "-vf",
                      "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,"
                      "zoompan=z='%.3f+(%.3f)*on/%d':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=%dx%d:fps=%d,setsar=1"
                      % (W * 2, H * 2, W * 2, H * 2, z0, z1 - z0, fr, W, H, FPS),
                      "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", out])
            else:
                P.sh(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x101018:s=%dx%d:r=%d" % (W, H, FPS),
                      "-t", "%.2f" % seg, "-c:v", "libx264", out])
            partes.append(out)
        lista = os.path.join(self.tmp, "br_%s.txt" % clave)
        open(lista, "w").write("".join("file '%s'\n" % x for x in partes))
        dst = os.path.join(self.tmp, "br_%s.mp4" % clave)
        P.sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-t", "%.2f" % dur,
              "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", dst])
        return dst

    def cartel(self, b):
        ap = b.get("aparicion"); texto = limpio(b.get("texto_aparicion"))
        if not texto:
            return
        fondo = b.get("fondo_clip") if b.get("fondo_clip") in self.cat else self.ultimo
        lect = A.tiempo_lectura(texto) + 0.8
        if ap == "antes_despues":
            izq, _, der = texto.partition("|")
            def dib(im, d, t):
                k = ease(t / 0.4)
                d.rectangle((0, 0, int(W / 2 * k), H), fill=(25, 25, 25, 235))
                d.rectangle((W - int(W / 2 * k), 0, W, H), fill=(20, 20, 20, 200))
                if k >= 1:
                    d.rectangle((W // 2 - 4, 0, W // 2 + 4, H), fill=AMA)
                    d.text((50, 120), "ANTES", font=fA(60), fill=(170, 170, 170, 255))
                    d.text((W // 2 + 50, 120), "AHORA", font=fA(60), fill=AMA)
                    for col, x, txt_, c_ in ((0, 50, izq, ROJO), (1, W // 2 + 50, der, VERDE)):
                        y = 240
                        for linea in self._partir(txt_.strip().upper(), 15):
                            d.text((x, y), linea, font=fA(58), fill=c_, stroke_width=4, stroke_fill=NEG); y += 72
            sonidos = [("whoosh", 0.0), ("golpe", 0.45)]
        else:   # ultimo_momento
            def dib(im, d, t):
                k = ease(t / 0.4)
                x = int(-W + W * k)
                d.rectangle((x, 470, x + W, 610), fill=(200, 20, 30, 240))
                d.rectangle((x, 470, x + 330, 525), fill=BLA)
                d.text((x + 16, 473), "ÚLTIMO MOMENTO", font=fA(44), fill=(200, 20, 30, 255))
                linea = texto.upper()
                sz = 52
                while d.textlength(linea, font=fA(sz)) > W - 60 and sz > 28:
                    sz -= 2
                d.text((x + 22, 534), linea, font=fA(sz), fill=BLA)
            sonidos = [("jingle", 0.3)]
        capa = self.capas("cartel", lect, dib)
        if fondo:
            ins = ["-ss", "%.2f" % max(0.0, float(self.cat[fondo].get("dur") or 4) - lect - 0.5), "-i", self.video(fondo)]
            vf = "[0:v]tpad=stop_mode=clone:stop_duration=%.2f,%s[b]" % (lect, P.MARCA)
            audio = "0:a"
        else:
            ins = ["-f", "lavfi", "-i", "color=c=0x101018:s=%dx%d:r=%d" % (W, H, FPS)]
            vf = "[0:v]%s[b]" % P.MARCA
            ins += ["-f", "lavfi", "-t", "%.2f" % lect, "-i", "anullsrc=r=%d:cl=stereo" % SR]
            audio = "1:a"
        self.pieza("cartel", ins, vf, capa, sonidos, audio=audio if fondo is None else "0:a", dur=lect)

    @staticmethod
    def _partir(texto, n):
        out, l = [], ""
        for w in texto.split():
            if len(l) + len(w) + 1 > n and l:
                out.append(l); l = w
            else:
                l = (l + " " + w).strip()
        return out + ([l] if l else [])

    def remate(self, r):
        cid = r.get("clip")
        if cid not in self.cat:
            return
        d, h = self.rango(cid, r.get("desde"), r.get("hasta"))
        texto = limpio(r.get("texto_cartel")).upper()[:40]
        extra = 1.6 if texto else 0.4
        capa = None
        if texto:
            t0 = h - d + 0.1
            def dib(im, dd, t):
                if t < t0:
                    return
                k = back((t - t0) / 0.25)
                sz = max(1, int(54 * min(1, k)))
                tw = dd.textlength(texto, font=fA(sz))
                dd.rounded_rectangle(((W - tw) / 2 - 24, 190 - 14, (W + tw) / 2 + 24, 190 + sz + 22), 14, fill=(0, 0, 0, 190))
                dd.text(((W - tw) / 2, 190), texto, font=fA(sz), fill=AMA)
            capa = self.capas("remate", h - d + extra, dib)
        self.pieza("remate", ["-ss", "%.2f" % d, "-t", "%.2f" % (h - d), "-i", self.video(cid)],
                   "[0:v]%stpad=stop_mode=clone:stop_duration=%.2f,%s,%s[b]" % ("hue=s=0," if self.opositor(cid) else "", extra, P.MARCA,
                                                                    P.karaoke(self.palabras(cid), d, h, size=60)),
                   capa, [("ding", h - d + 0.1)] if texto else [], audio="0:a", dur=h - d + extra)
        # el audio del clip es más corto que el video (tpad): se rellena para el concat
        pass

    # ------------------------------------------------------------------ todo
    def armar(self, salida):
        P.recursos()
        e = self.esc
        self.ultimo = None
        vistos = set()
        self.esc_imagenes = [x for b in (e.get("bloques") or []) for x in (b.get("imagenes") or []) if isinstance(x, str)]
        self.gancho(e.get("gancho") or {})
        g = (e.get("gancho") or {})
        self.ultimo = ((g.get("golpe") or {}).get("clip")) or ((g.get("planteo") or {}).get("clip"))
        for k, b in enumerate(e.get("bloques") or []):
            try:
                t = b.get("tipo")
                if t == "clip" and b.get("clip") in self.cat:
                    self.clip(b, b["clip"] not in vistos); vistos.add(b["clip"]); self.ultimo = b["clip"]
                elif t == "rebobinar" and b.get("clip") in self.cat:
                    self.rebobinar(b)
                elif t == "voz":
                    self.voz(b, k)
                elif t == "cartel":
                    self.cartel(b)
            except Exception as ex:
                print("bloque %d (%s) no se pudo armar: %s" % (k + 1, b.get("tipo"), str(ex)[:300]))
        self.remate(e.get("remate") or {})
        # cierre: solo el logo animado
        P.sh(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.5", "-i", P.segs[-1], "-frames:v", "1", os.path.join(self.tmp, "fondo_fin.jpg")])
        P.cierre_logo(os.path.join(self.tmp, "fin"), 2.4, os.path.join(self.tmp, "fondo_fin.jpg"))
        P.run("cierre", ["-framerate", str(FPS), "-i", os.path.join(self.tmp, "fin_f/%03d.jpg"), "-f", "lavfi", "-t", "2.4", "-i",
                         "anullsrc=r=%d:cl=stereo" % SR, "-map", "0:v", "-map", "1:a", "-t", "2.4"])
        segs = list(P.segs)
        inp = []
        for x in segs:
            inp += ["-i", x]
        n = len(segs)
        fc = ("".join("[%d:v][%d:a]" % (i, i) for i in range(n)) + "concat=n=%d:v=1:a=1[v][a0];" % n +
              "[a0]asplit=2[voz][llave];[%d:a]aresample=%d,volume=0.30[mus];"
              "[mus][llave]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[musd];"
              "[voz][musd]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]" % (n, SR))
        os.makedirs(os.path.dirname(salida), exist_ok=True)
        P.sh(["ffmpeg", "-v", "error", "-y"] + inp + ["-stream_loop", "-1", "-i", P.MUSICA, "-filter_complex", fc,
                                                       "-map", "[v]", "-map", "[a]"] + P.ENC + ["-movflags", "+faststart", salida])
        return salida


def ultima_sala():
    """La escaleta del último pedido a la sala (datos/sala/pedido.json); en un checkout de GitHub las fechas de los
    archivos son todas iguales, así que no sirve buscar 'el más nuevo'."""
    import glob
    ped = os.path.join(RAIZ, "datos", "sala", "pedido.json")
    if os.path.exists(ped):
        f = os.path.join(RAIZ, "datos", "sala", json.load(open(ped, encoding="utf-8"))["nombre"] + ".json")
        if os.path.exists(f):
            return f
    fs = [f for f in glob.glob(os.path.join(RAIZ, "datos", "sala", "*.json"))
          if os.path.basename(f) not in ("lecciones.json", "aportes.json", "usados.json", "pedido.json")]
    return max(fs, key=os.path.getmtime) if fs else None


def main():
    ruta = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "ultima" else ultima_sala()
    d = json.load(open(ruta, encoding="utf-8"))
    esc = d.get("final") or d
    nombre = os.path.splitext(os.path.basename(ruta))[0]
    salida = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RAIZ, "datos", "pruebas", "informe-%s.mp4" % nombre)
    out = Montaje(esc, nombre).armar(salida)
    print("LISTO", out, "%.1f s" % P.dur(out))


if __name__ == "__main__":
    main()
