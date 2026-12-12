"""
LECCIONES DEL DUEÑO · lo que el dueño corrige queda registrado para siempre y el guionista lo lee en cada guion
==============================================================================================================
12/12 (dueño): "tomá en cuenta lo que te digo para que quede registrado y el sistema aprenda".

Hasta ahora el sistema aprendía de los DESCARTES (el motivo de "descartar: ..."). Pero cuando un reel sale aceptable con
errores, lo que el dueño corrige se perdía. Ahora:
  · datos/lecciones.json guarda cada lección (fecha, regla, de dónde vino).
  · El guionista (fx/guionista.py) y las placas (vl/placas.py) las reciben en cada pedido como reglas del dueño.
  · Se cargan solas desde el mail: respondiendo al aviso de un reel o una placa con una línea que empiece con
    "aprender:", "regla:" o "corregir:" (ej. "aprender: cuando se habla del Estado presente, poné a Cristina con Néstor").
"""
import os, re
from .comun import DATOS, log, iso, leer_json, guardar_json, norm

ARCH = os.path.join(DATOS, "lecciones.json")
PATRON = re.compile(r"^\s*(aprender|aprend[eé]|regla|corregir|correg[ií])\s*:\s*(.+)", re.I | re.S)


def todas():
    return list((leer_json(ARCH, {}) or {}).get("lecciones") or [])


def agregar(regla, origen):
    regla = re.sub(r"\s+", " ", (regla or "")).strip()
    if len(regla) < 8:
        return False
    d = leer_json(ARCH, {}) or {}
    ls = d.setdefault("lecciones", [])
    if any(norm(x["regla"]) == norm(regla) for x in ls):
        return False
    ls.append({"fecha": iso(), "regla": regla, "origen": origen})
    guardar_json(ARCH, d)
    log("📝 Lección del dueño registrada:", regla[:160])
    return True


def para_pedido(tope=30):
    """El bloque que va en el pedido a la IA (las más nuevas primero si hay muchas)."""
    ls = todas()[-tope:]
    if not ls:
        return ""
    return ("\nLECCIONES DEL DUEÑO (las corrigió él mismo después de ver reels; cumplilas al pie de la letra):\n" +
            "\n".join("- " + x["regla"] for x in ls))


def leer_de_avisos(est):
    """Busca en los avisos de reels y placas de los últimos días las respuestas del dueño que empiezan con
    'aprender:' / 'regla:' / 'corregir:' y las registra. Cada comentario se lee una sola vez."""
    from . import github
    from .comun import ahora, desde_iso
    if not github.activo():
        return 0
    leidos = set(est.setdefault("lecciones_leidas", []))
    n = 0
    items = list(est.get("reels", {}).values()) + list(est.get("placas", {}).values())
    for r in items:
        if not r.get("issue"):
            continue
        try:
            if (ahora() - desde_iso(str(r.get("creado") or r.get("programado")))).days > 4:
                continue
        except Exception:
            continue
        try:
            coms = github.comentarios(r["issue"])
        except Exception:
            continue
        for com in coms:
            cid = str(com.get("id"))
            if cid in leidos or com.get("author_association") not in ("OWNER", "MEMBER", "COLLABORATOR"):
                continue
            leidos.add(cid)
            texto = github.motivo(com.get("body", "")) if hasattr(github, "motivo") else com.get("body", "")
            for linea in (com.get("body", "").splitlines() + [texto]):
                m = PATRON.match(linea)
                if m and agregar(m.group(2), "respuesta al aviso de %s" % r.get("id", "")):
                    n += 1
    est["lecciones_leidas"] = sorted(leidos)[-500:]
    return n
