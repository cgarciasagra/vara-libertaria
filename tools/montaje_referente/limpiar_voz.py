import sys, struct, math, subprocess, glob, os
src, dst = sys.argv[1], sys.argv[2]
for f in sorted(glob.glob(src + "/v*.wav")):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    a = struct.unpack("<%dh" % (len(raw) // 2), raw); s = 800; n = len(a) // s
    win = []
    for i in range(n):
        seg = a[i*s:(i+1)*s]; r = (sum(x*x for x in seg) / s) ** .5
        zc = sum(1 for j in range(1, len(seg)) if (seg[j] >= 0) != (seg[j-1] >= 0))
        win.append((20 * math.log10(max(1, r)), zc))
    # Gemini deja una ráfaga que sube (77→85 dB) en los últimos ~0,2 s de cada toma: se corta entera
    k = n
    while k > 0 and (n - k) < 6 and win[k-1][0] > 74:
        k -= 1
    k = min(k, n - 4)
    while k > 0 and win[k-1][0] < 35:
        k -= 1
    fin = k / 20.0
    total = len(a) / 16000.0
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-t", "%.3f" % fin, "-af", "afade=t=out:st=%.3f:d=0.05" % max(0, fin - 0.05),
                    os.path.join(dst, os.path.basename(f))], check=True)
    print(os.path.basename(f), "%.2f -> %.2f (cortado %.2fs)" % (total, fin, total - fin))
