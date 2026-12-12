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
  · Los motivos de "descartar: ..." también quedan como lección (vl/publicar.py).
  · REVISIÓN SEMANAL (vl/revision.py): cada domingo la IA propone reglas nuevas y lecciones viejas para borrar; el dueño
    responde "sí 1, 3" / "todas" / "borrar B1" / "todo" / "ninguna" y se aplica acá (leer_revision). Así las lecciones
    no se acumulan sin control: las repetidas o desmentidas por los números se van.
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

def quitar(regla, motivo=""):
    """Borra una lección (la deja en el historial "borradas", por si hay que recuperarla)."""
    d = leer_json(ARCH, {}) or {}
    ls = d.get("lecciones") or []
    quedan = [x for x in ls if norm(x["regla"]) != norm(regla)]
    if len(quedan) == len(ls):
        return False
    d["lecciones"] = quedan
    d.setdefault("borradas", []).append({"fecha": iso(), "regla": regla, "motivo": motivo})
    guardar_json(ARCH, d)
    log("🗑️ Lección borrada:", regla[:160])
    return True

def para_pedido(tope=30):
    """El bloque que va en el pedido a la IA (las más nuevas primero si hay muchas)."""
    ls = todas()[-tope:]
    if not ls:
        return ""
    return ("\nLECCIONES DEL DUEÑO (las corrigió él mismo después de ver reels; cumplilas al pie de la letra):\n" +
            "\n".join("- " + x["regla"] for x in ls))

def _sin_cita(cuerpo):
    """Solo lo que escribió el dueño: se corta donde empieza el mail citado ("El dom, ... escribió:", "> ...")."""
    out = []
    for linea in (cuerpo or "").splitlines():
        if re.match(r"^\s*>", linea) or re.search(r"(escribi[oó]|wrote)\s*:\s*$", linea.strip(), re.I) or linea.strip() == "---":
            break
        out.append(linea)
    return "\n".join(out[:6])

def _elegidos(texto, n_nuevas, n_borrar):
    """'sí 1, 3' · 'todas' · 'borrar B1, B2' · 'todo' · 'ninguna' → (índices de reglas nuevas, índices de lecciones a borrar)."""
    t = norm(texto)
    borrar = {int(m) - 1 for m in re.findall(r"\bb\s*(\d+)\b", t)}
    nuevas = {int(m) - 1 for m in re.findall(r"\b(\d+)\b", re.sub(r"\bb\s*\d+\b", " ", t))}
    if re.search(r"\btodo\b", t):
        nuevas, borrar = set(range(n_nuevas)), set(range(n_borrar))
    if re.search(r"\btodas\b", t) and not re.search(r"borr\w*\s+todas", t):
        nuevas = set(range(n_nuevas))
    if re.search(r"borr\w*\s+(todas|todo|las)\b", t):
        borrar = set(range(n_borrar))
    if re.search(r"\bninguna\b", t) and not nuevas and not borrar:
        return set(), set()
    return {i for i in nuevas if 0 <= i < n_nuevas}, {i for i in borrar if 0 <= i < n_borrar}

def leer_revision(est):
    """Aplica la respuesta del dueño a la revisión semanal (vl/revision.py). Solo cuenta la primera respuesta suya."""
    from . import github
    rv = est.get("revision") or {}
    if not rv.get("issue") or rv.get("aplicada"):
        return 0
    for com in github.comentarios(rv["issue"]):
        if com.get("author_association") not in ("OWNER", "MEMBER", "COLLABORATOR"):
            continue
        texto = _sin_cita(com.get("body", ""))
        if not re.search(r"\d|\btod[ao]s?\b|\bninguna\b", norm(texto)):
            continue
        nuevas, borrar = _elegidos(texto, len(rv.get("nuevas") or []), len(rv.get("borrar") or []))
        hechas = sum(1 for i in sorted(nuevas) if agregar(rv["nuevas"][i], "revisión semanal %s" % rv.get("semana", "")))
        quitadas = sum(1 for i in sorted(borrar) if quitar(rv["borrar"][i]["regla"], "revisión semanal %s" % rv.get("semana", "")))
        rv["aplicada"], rv["respuesta"] = iso(), texto[:200]
        est["revision"] = rv
        try:
            github.comentar(rv["issue"], "✅ Listo: %d regla(s) nueva(s) guardada(s) y %d lección(es) borrada(s). Desde el próximo "
                                         "reel el guionista trabaja con esto." % (hechas, quitadas))
            github.cerrar(rv["issue"], ["aviso"])
        except Exception as e:
            log("Revisión semanal aplicada, pero no pude cerrar el aviso:", str(e)[:120])
        log("📋 Revisión semanal aplicada: %d nuevas, %d borradas" % (hechas, quitadas))
        return hechas + quitadas
    return 0

def leer_de_avisos(est):
    """Busca en los avisos de reels y placas de los últimos días las respuestas del dueño que empiezan con
    'aprender:' / 'regla:' / 'corregir:' y las registra. Cada comentario se lee una sola vez. También aplica la
    respuesta a la revisión semanal."""
    from . import github
    from .comun import ahora, desde_iso
    if not github.activo():
        return 0
    try:
        leer_revision(est)
    except Exception as e:
        log("Revisión semanal no leída:", str(e)[:150])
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
