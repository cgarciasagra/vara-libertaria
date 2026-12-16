# -*- coding: utf-8 -*-
"""
BAJADOR DE REFERENTES · corre en la notebook cada 15 minutos (tarea "VaraReferentes").
YouTube no deja bajar videos desde GitHub ("no soy un robot"), así que la nota la baja la notebook:

  1. Mira el pedido en GitHub (datos/referentes/pedido.json, en la rama de RAMA_REFERENTES.txt; por defecto
     "formato-referentes").
  2. Si el pedido es nuevo y todavía no tiene la nota bajada: la baja con yt-dlp (+ Deno) en la mejor calidad (hasta 1080p),
     la comprime para que entre en GitHub (< 90 MB) y la sube a la rama "fuentes" (un solo archivo; se pisa cada vez,
     así el repositorio no engorda).
  3. Marca el pedido como "bajado": eso dispara en GitHub el armado del video (workflow "Referentes").

Si YouTube frena también a la notebook, no se esquiva: se anota en registro_referentes.txt y se reintenta en 1 hora.
"""
import datetime, json, os, shutil, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(os.path.expanduser("~"), "VaraAyudante")
REPO = "https://github.com/cgarciasagra/vara-libertaria.git"
REGISTRO = os.path.join(AQUI, "registro_referentes.txt")
ESTADO = os.path.join(AQUI, "estado_referentes.json")
MAX_MB = 90


def rama():
    try:
        return open(os.path.join(AQUI, "RAMA_REFERENTES.txt"), encoding="utf-8").read().strip() or "formato-referentes"
    except Exception:
        return "formato-referentes"


def log(*a):
    s = "[%s] %s" % (datetime.datetime.now().strftime("%d/%m %H:%M"), " ".join(str(x) for x in a))
    print(s, flush=True)
    with open(REGISTRO, "a", encoding="utf-8") as f:
        f.write(s + "\n")


def sh(cmd, cwd=None, ok=True, timeout=1800):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
    if ok and r.returncode:
        raise RuntimeError("%s\n%s" % (" ".join(cmd)[:200], (r.stderr or r.stdout)[-1200:]))
    return r


def estado():
    try:
        return json.load(open(ESTADO, encoding="utf-8"))
    except Exception:
        return {}


def guardar(e):
    json.dump(e, open(ESTADO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def copia_pedidos():
    carpeta = os.path.join(BASE, "referentes-pedidos")
    r = rama()
    if not os.path.isdir(os.path.join(carpeta, ".git")):
        os.makedirs(BASE, exist_ok=True)
        sh(["git", "clone", "--depth", "1", "--branch", r, "--single-branch", "--no-checkout", REPO, carpeta], timeout=900)
        sh(["git", "config", "user.name", "ayudante-notebook"], cwd=carpeta)
        sh(["git", "config", "user.email", "ayudante-notebook@users.noreply.github.com"], cwd=carpeta)
        sh(["git", "sparse-checkout", "set", "--no-cone", "/datos/referentes/"], cwd=carpeta)
    sh(["git", "fetch", "--depth", "1", "origin", "+refs/heads/%s:refs/remotes/origin/%s" % (r, r)], cwd=carpeta, timeout=600)
    sh(["git", "checkout", "-q", "-B", r, "origin/" + r], cwd=carpeta)
    sh(["git", "reset", "-q", "--hard", "origin/" + r], cwd=carpeta)
    return carpeta


def duracion(f):
    r = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f])
    return float(r.stdout.strip())


def bajar(pedido, tmp):
    os.makedirs(tmp, exist_ok=True)
    for x in os.listdir(tmp):
        os.remove(os.path.join(tmp, x))
    args = [sys.executable, "-m", "yt_dlp", "--no-warnings", "-f", "bv*[height<=1080]+ba/b", "--merge-output-format", "mp4",
            "-o", os.path.join(tmp, "crudo.%(ext)s"), pedido["url"]]
    if pedido.get("desde") is not None and pedido.get("hasta") is not None:
        args[5:5] = ["--download-sections", "*%s-%s" % (pedido["desde"], pedido["hasta"]), "--force-keyframes-at-cuts"]
    r = sh(args, ok=False, timeout=2400)
    crudo = os.path.join(tmp, "crudo.mp4")
    if r.returncode or not os.path.exists(crudo):
        err = (r.stderr or r.stdout)[-600:]
        if "not a bot" in err or "Sign in" in err:
            raise PermissionError(err)
        raise RuntimeError(err)
    d = duracion(crudo)
    final = os.path.join(tmp, "fuente.mp4")
    if os.path.getsize(crudo) <= MAX_MB * 1024 * 1024:
        shutil.move(crudo, final)
        return final, d
    kbps = int(MAX_MB * 8 * 1024 * 0.95 / d) - 128          # que entre en GitHub (< 100 MB por archivo)
    sh(["ffmpeg", "-v", "error", "-y", "-i", crudo, "-vf", "scale=-2:'min(1080,ih)'", "-c:v", "libx264", "-preset", "medium",
        "-b:v", "%dk" % kbps, "-maxrate", "%dk" % int(kbps * 1.3), "-bufsize", "%dk" % (kbps * 2), "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", final], timeout=3600)
    os.remove(crudo)
    return final, d


def subir_fuente(archivo, nombre):
    """Rama 'fuentes' con UN solo commit y UN solo archivo (se pisa cada vez: el repositorio no crece)."""
    carpeta = os.path.join(BASE, "referentes-fuentes")
    if os.path.isdir(carpeta):
        shutil.rmtree(carpeta, ignore_errors=True)
    os.makedirs(os.path.join(carpeta, "fuentes"))
    sh(["git", "init", "-q"], cwd=carpeta)
    sh(["git", "checkout", "-q", "--orphan", "fuentes"], cwd=carpeta)
    sh(["git", "config", "user.name", "ayudante-notebook"], cwd=carpeta)
    sh(["git", "config", "user.email", "ayudante-notebook@users.noreply.github.com"], cwd=carpeta)
    shutil.copy(archivo, os.path.join(carpeta, "fuentes", nombre))
    sh(["git", "add", "-A"], cwd=carpeta)
    sh(["git", "commit", "-q", "-m", "Nota de referente: %s" % nombre], cwd=carpeta)
    sh(["git", "push", "-q", "-f", REPO, "fuentes:fuentes"], cwd=carpeta, timeout=3600)


def main():
    e = estado()
    if time.time() < e.get("frenado_hasta", 0):
        return
    carpeta = copia_pedidos()
    ruta = os.path.join(carpeta, "datos", "referentes", "pedido.json")
    if not os.path.exists(ruta):
        return
    pedido = json.load(open(ruta, encoding="utf-8"))
    pid = pedido.get("id") or pedido.get("url")
    if pedido.get("fuente") or pedido.get("estado") in ("armando", "listo"):
        return
    log("Pedido nuevo: %s (%s)" % (pid, pedido.get("url")))
    try:
        archivo, d = bajar(pedido, os.path.join(BASE, "referentes-tmp"))
    except PermissionError as x:
        log("YouTube frenó la descarga en la notebook (no se esquiva): reintento en 1 hora. %s" % str(x)[:200])
        e["frenado_hasta"] = time.time() + 3600; guardar(e); return
    nombre = "%s.mp4" % pid
    log("Bajada: %.0f s, %.1f MB. Subiendo a GitHub (rama fuentes)…" % (d, os.path.getsize(archivo) / 1048576))
    subir_fuente(archivo, nombre)
    pedido.update(fuente="fuentes/" + nombre, bajado=datetime.datetime.now().isoformat(timespec="seconds"))
    json.dump(pedido, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sh(["git", "add", "datos/referentes/pedido.json"], cwd=carpeta)
    sh(["git", "commit", "-q", "-m", "Referentes: nota bajada por la notebook (%s)" % pid], cwd=carpeta)
    r = sh(["git", "push", "-q", "origin", "HEAD:" + rama()], cwd=carpeta, ok=False, timeout=600)
    if r.returncode:
        log("No pude marcar el pedido (se reintenta en la próxima pasada): %s" % (r.stderr or "")[-300:]); return
    log("Listo: GitHub arma el video y te llega el mail.")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        log("ERROR:", traceback.format_exc()[-1500:])
