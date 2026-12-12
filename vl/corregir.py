"""
CORREGIR UNA PUBLICACIÓN QUE YA SALIÓ · portada y título, sin volver a publicar el reel
=========================================================================================
12/12 (dueño): el reel del PAMI salió con Eduardo Feinmann en la portada y "FEINMANN EXPUSO..." en el título de YouTube,
y no era él quien hablaba ("parece que es Feinmann quien está en el curro, ojo con eso").

La corrección se describe en datos/correcciones/<id del reel>.json:
  {"texto": "CAYÓ EL CURRO PAMI", "acento": "CURRO",
   "arriba": "<escena en inglés para la IA hiperrealista>"   (o "arriba_archivo": una imagen del repositorio),
   "abajo_archivo": "datos/correcciones/<id>-abajo.jpg",     (la parte de abajo ya compuesta)
   "titulo_youtube": "<título nuevo>"}                         (opcional)

y se aplica con la tarea "corregir" (objetivo = id del reel):
  · arma la portada nueva con el mismo diseño de siempre (pantalla dividida y la frase en el medio);
  · la pone en Facebook y en YouTube, y corrige el título de YouTube si se pidió;
  · reemplaza la portada guardada del reel y deja el aviso con la imagen.
Instagram NO deja cambiar la portada de un reel ya publicado por la API: el aviso explica cómo hacerlo desde la app.
"""
import os, sys, json, shutil
from .comun import RAIZ, DATOS, cfg, log, iso, leer_estado, guardar_estado

CARPETA = os.path.join(DATOS, "correcciones")


def _medio(ruta):
    ab = ruta if os.path.isabs(ruta) else os.path.join(RAIZ, ruta)
    if not os.path.exists(ab):
        raise RuntimeError("No existe %s" % ruta)
    return {"src": ab, "tipo": "foto", "foco": [0.5, 0.45], "credito": ""}


def armar_portada(rid, pedido, c):
    from fx import visual, render, canal
    p = canal.persona(c)
    el = visual.Elector(c)
    arriba = None
    if pedido.get("arriba"):
        arriba = next(iter(el.escena(pedido["arriba"], n=1)), None)
        if not arriba:
            log("Corregir: la IA no armó la escena de arriba (%s)" % pedido["arriba"][:80])
    if not arriba and pedido.get("arriba_archivo"):
        arriba = _medio(pedido["arriba_archivo"])
    if not arriba:
        raise RuntimeError("No hay imagen para la parte de arriba de la portada")
    abajo = _medio(pedido["abajo_archivo"])
    salida = os.path.join(RAIZ, "salida")
    os.makedirs(salida, exist_ok=True)
    jpg = os.path.join(salida, rid + ".jpg")
    spec = {"id": "corregir", "dur": 1.0, "words": [{"w": " ", "a": 0.0, "b": 0.5}],
            "canal": {"marca": p["marca"], "mayus": True, "tema": p["tema"], "idioma": p["idioma"]},
            "beats": [{"tipo": "frase", "t0": 0, "t1": 1.0, "pantalla": "", "media": [abajo]}],
            "portada": {"texto": pedido["texto"], "acento": pedido.get("acento", ""), "imagen": arriba, "imagen2": abajo}}
    render.render("corregir", spec, None, os.path.join(salida, "corregir.mp4"), fps=10, portada=jpg)
    if not os.path.exists(jpg):
        raise RuntimeError("No se generó la portada")
    return jpg


def aplicar(rid):
    c = cfg()
    arch = os.path.join(CARPETA, rid + ".json")
    if not os.path.exists(arch):
        raise RuntimeError("No hay corrección pedida para %s (falta %s)" % (rid, os.path.relpath(arch, RAIZ)))
    pedido = json.load(open(arch, encoding="utf-8"))
    est = leer_estado()
    r = (est.get("reels") or {}).get(rid)
    if not r:
        raise RuntimeError("No encontré el reel %s" % rid)
    jpg = armar_portada(rid, pedido, c)
    hecho, fallas = [], []
    from . import meta, youtube, github
    if r.get("facebook_id"):
        try:
            meta.portada_facebook(r["facebook_id"], jpg, meta.token_pagina())
            hecho.append("portada de Facebook")
        except Exception as e:
            fallas.append("Facebook: %s" % str(e)[:200])
    if r.get("youtube_id") and youtube.activo():
        try:
            youtube.miniatura(r["youtube_id"], jpg)
            hecho.append("miniatura de YouTube")
        except Exception as e:
            fallas.append("miniatura de YouTube: %s" % str(e)[:200])
        if pedido.get("titulo_youtube"):
            try:
                youtube.cambiar_titulo(r["youtube_id"], pedido["titulo_youtube"])
                r["titulo_youtube"] = pedido["titulo_youtube"]
                hecho.append("título de YouTube")
            except Exception as e:
                fallas.append("título de YouTube: %s" % str(e)[:200])
    url = ""
    if github.activo():
        try:
            github.borrar_asset(rid + ".jpg")
            github.subir_asset(jpg)
            url = github.url_asset(rid + ".jpg") or ""
            hecho.append("portada guardada del reel")
        except Exception as e:
            fallas.append("portada guardada: %s" % str(e)[:200])
    r.setdefault("correcciones", []).append({"t": iso(), "hecho": hecho, "fallas": fallas})
    guardar_estado(est)
    texto = ("**Corrección aplicada al reel %s**\n\n✅ %s\n%s\n\n![portada nueva](%s)\n\n"
             "**Instagram** no deja cambiar la portada de un reel ya publicado desde la API. Desde la app: abrí el reel → "
             "los tres puntos → *Editar* → *Editar portada* → *Agregar desde la galería* y elegí esta imagen (descargala "
             "desde el enlace).\n\n%s" % (rid, " · ".join(hecho) or "nada", ("❌ " + " · ".join(fallas)) if fallas else "", url, url))
    log(texto.replace("\n\n", " · ")[:600])
    if github.activo():
        if r.get("issue"):
            github.comentar(r["issue"], texto)
        else:
            github.avisar("🖼️ Portada corregida: %s" % rid, texto)
    return not fallas


if __name__ == "__main__":
    rid = (sys.argv[1] if len(sys.argv) > 1 else "") or os.environ.get("VL_OBJETIVO", "")
    if not rid:
        print("Uso: python -m vl.corregir <id del reel>")
        sys.exit(1)
    sys.exit(0 if aplicar(rid.strip()) else 1)
