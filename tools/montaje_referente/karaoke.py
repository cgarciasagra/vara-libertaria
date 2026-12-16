# -*- coding: utf-8 -*-
"""Karaoke sin Whisper: el tiempo de cada palabra sale de dónde hay voz en el audio (las pausas se respetan)
y, dentro de la voz, en proporción a las letras de cada palabra. Genera un .ass con \\kf (la palabra se pinta de amarillo)."""
import math, re, struct, subprocess

def envolvente(cmd_in, paso=0.01):
    raw = subprocess.run(["ffmpeg", "-v", "error"] + cmd_in + ["-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    a = struct.unpack("<%dh" % (len(raw) // 2), raw)
    s = int(16000 * paso)
    return [20 * math.log10(max(1, (sum(x * x for x in a[i*s:(i+1)*s]) / s) ** .5)) for i in range(len(a) // s)]

def tiempos(texto, env, paso=0.01, min_pausa=0.12):
    """[(palabra, inicio, fin)] en segundos relativos al audio."""
    if not env:
        return []
    alto = sorted(env)[int(len(env) * 0.9)]
    umbral = max(alto - 22, sorted(env)[int(len(env) * 0.2)] + 6)
    voz = [e > umbral for e in env]
    # rellenar huecos cortos (no son pausas)
    n = len(voz); i = 0
    while i < n:
        if not voz[i]:
            j = i
            while j < n and not voz[j]:
                j += 1
            if (j - i) * paso < min_pausa and i > 0 and j < n:
                for k in range(i, j): voz[k] = True
            i = j
        else:
            i += 1
    acum = [0]
    for v in voz:
        acum.append(acum[-1] + (1 if v else 0))
    total = acum[-1] or 1
    import bisect
    # pausas reales: (inicio, fin) en cuadros
    pausas, i = [], 0
    while i < n:
        if not voz[i]:
            j = i
            while j < n and not voz[j]:
                j += 1
            if 0 < i and j < n:
                pausas.append((i, j))
            i = j
        else:
            i += 1
    ws = texto.split()
    peso = [len(re.sub(r"[^\wáéíóúñü]", "", w, flags=re.I)) + 1.5 for w in ws]
    tot = sum(peso)
    cum = [0.0]
    for p in peso:
        cum.append(cum[-1] + p)
    # anclas: fin de palabra con puntuación ↔ pausa real más cercana (en proporción de voz)
    anclas = {0: (None, 0), len(ws): (n, None)}        # índice de palabra → (fin cuadro anterior, inicio cuadro siguiente)
    usadas = set(); ultimo = -1
    cand = [k + 1 for k, w in enumerate(ws[:-1]) if re.search(r"[.,:;…?!]$", w)]
    for k in cand:
        fb = cum[k] / tot
        mejor, md = None, 0.09
        for q, (a, b) in enumerate(pausas):
            if q <= ultimo or q in usadas:
                continue
            fp = acum[a] / total
            if abs(fp - fb) < md:
                mejor, md = q, abs(fp - fb)
        if mejor is not None:
            usadas.add(mejor); ultimo = mejor
            anclas[k] = (pausas[mejor][0], pausas[mejor][1])
    # pausas largas que no tienen puntuación: igual anclan a la palabra más cercana
    for q, (a, b) in enumerate(pausas):
        if q in usadas or (b - a) * paso < 0.28:
            continue
        fp = acum[a] / total
        k = min(range(1, len(ws)), key=lambda k: abs(cum[k] / tot - fp))
        if k not in anclas:
            anclas[k] = (a, b)
    ks = sorted(anclas)
    out = [None] * len(ws)
    for x, y in zip(ks, ks[1:]):
        ini = anclas[x][1] if anclas[x][1] is not None else 0
        fin = anclas[y][0] if anclas[y][0] is not None else n
        if fin <= ini:
            fin = ini + 1
        va, vb = acum[ini], acum[fin]
        span = max(1, vb - va)
        cx, cy = cum[x], cum[y]
        for k in range(x, y):
            fa = va + span * (cum[k] - cx) / max(1e-6, cy - cx)
            fb = va + span * (cum[k + 1] - cx) / max(1e-6, cy - cx)
            a = max(ini, bisect.bisect_right(acum, fa) - 1)
            b = min(fin, bisect.bisect_left(acum, fb))
            out[k] = (ws[k], a * paso, max(a * paso + 0.05, b * paso))
    return out


def lineas(pal, maxp=6):
    """Renglones parejos: se corta por frases (puntuación) y una frase larga se divide en partes iguales (≤ maxp)."""
    frases, cur = [], []
    for w in pal:
        cur.append(w)
        if re.search(r"[.!?…:,;]$", w[0]):
            frases.append(cur); cur = []
    if cur:
        frases.append(cur)
    # frases de 1-2 palabras se pegan a la anterior si entra
    junt = []
    for f in frases:
        if junt and len(f) <= 2 and len(junt[-1]) + len(f) <= maxp + 1:
            junt[-1] = junt[-1] + f
        elif junt and len(junt[-1]) <= 2 and len(junt[-1]) + len(f) <= maxp + 1:
            junt[-1] = junt[-1] + f
        else:
            junt.append(f)
    L = []
    for f in junt:
        k = -(-len(f) // maxp)
        tam = -(-len(f) // k)
        L += [f[j:j + tam] for j in range(0, len(f), tam)]
    return L

def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return "%d:%02d:%05.2f" % (h, m, s)

CABECERA = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: K,Anton,96,&H0000D4FF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,1,0,1,6,3,2,80,80,70,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

def ass(eventos, destino):
    """eventos: lista de (base_s, [(palabra, a, b)]) → archivo .ass con karaoke."""
    out = [CABECERA]
    for base, pal in eventos:
        ls = lineas(pal)
        for q, ln in enumerate(ls):
            ini = base + ln[0][1]; fin = base + ln[-1][2] + 0.18
            if q + 1 < len(ls):
                fin = min(fin, base + ls[q + 1][0][1] - 0.01)
            txt, t = "", ln[0][1]
            for w, a, b in ln:
                if a > t + 0.02:
                    txt += "{\\k%d}" % round((a - t) * 100)
                txt += "{\\kf%d}%s " % (max(1, round((b - a) * 100)), w.upper())
                t = b
            out.append("Dialogue: 0,%s,%s,K,,0,0,0,,%s\n" % (ts(ini), ts(fin), txt.strip()))
    open(destino, "w", encoding="utf-8").write("".join(out))
    return destino
