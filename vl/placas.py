# -*- coding: utf-8 -*-
"""
PLACAS · imágenes que desatan debate (Instagram y Facebook)
==========================================================
El formato que funciona en X (encuestas y placas polémicas), pero con diseño PROPIO y datos de los diarios:
copiar publicaciones ajenas hace que Meta corte la monetización de la página.
Tipos (el sistema aprende cuál trae más comentarios):
  versus       "¿A o B?" — dos opciones enfrentadas, para que cada uno elija bando
  dato         un número de la noticia, gigante, con una pregunta
  comparacion  antes / ahora (solo con números que estén en la noticia)
  titular      el titular del diario con una pregunta que divide
Pasa por el mismo verificador (números y citas solo de la noticia, sin insultos) y por la misma aprobación que los reels.
Uso:  python -m vl.placas producir   ·   python -m vl.placas publicar   ·   python -m vl.placas prueba
"""
import os, sys, json, random, re, datetime
from .comun import MOTOR, SALIDA, NOTICIAS, cfg, leer_estado, guardar_estado, leer_json, ahora, iso, desde_iso, slug, log
from . import guion, noticias, aprender, github, meta

TIPOS = ["versus", "dato", "comparacion", "titular"]
TAGS = ["¿VOS QUÉ DECÍS?", "ELEGÍ", "DEBATE", "OPINÁ SIN MIEDO", "¿DE QUÉ LADO ESTÁS?"]

SISTEMA_P = guion.SISTEMA.replace("Escribís reels verticales", "Diseñás placas (imágenes) para redes y antes escribías reels verticales") + """
PARA PLACAS: el texto se lee en 3 segundos. Frases cortísimas. La pregunta tiene que obligar a elegir o a opinar, sin decir 'comentá'."""

FORMATO_P = """Devolvé SOLO un JSON:
{
 "elegida": <número de la noticia>,
 "tipo": "%s",
 "titulo": "<3 a 9 palabras; marcá entre *asteriscos* 1 o 2 palabras clave>",
 "opcion_a": "<solo versus: 1 a 5 palabras>", "opcion_b": "<solo versus: 1 a 5 palabras>",
 "valor": "<solo dato: el número tal cual está en la noticia>", "etiqueta": "<solo dato: 2 a 5 palabras>",
 "izq": {"titulo": "...", "valor": "..."}, "der": {"titulo": "...", "valor": "..."},
 "titular": "<solo titular: la noticia en 8 a 14 palabras>",
 "pregunta": "<4 a 12 palabras, la pregunta que divide>",
 "caption": "<2 a 3 líneas con emojis; termina repitiendo la pregunta. Sin hashtags>"
}
Usá el tipo indicado. 'dato' y 'comparacion' SOLO si la noticia trae los números; si no los trae, usá 'versus'."""


def verificar(p, n, c):
    g = {"gancho_pantalla": p.get("titulo", ""), "beats": [
        {"visual": "gancho", "voz": "x " * 50},
        {"visual": "ironia", "voz": " ".join(str(p.get(k, "")) for k in ("pregunta", "opcion_a", "opcion_b", "titular", "caption")),
         "valor": p.get("valor", ""), "etiqueta": p.get("etiqueta", ""), "izq": p.get("izq") if isinstance(p.get("izq"), dict) else None,
         "der": p.get("der") if isinstance(p.get("der"), dict) else None},
        {"visual": "pregunta", "voz": "x " * 30}]}
    prob = [x for x in guion.verificar(g, n, "medio", c) if "palabras" not in x]
    if not p.get("pregunta"):
        prob.append("Falta la pregunta.")
    t = p.get("tipo")
    if t == "versus" and not (p.get("opcion_a") and p.get("opcion_b")):
        prob.append("Un 'versus' necesita opcion_a y opcion_b.")
    if t == "dato" and not p.get("valor"):
        prob.append("Un 'dato' necesita valor.")
    if t == "comparacion" and not (isinstance(p.get("izq"), dict) and isinstance(p.get("der"), dict)):
        prob.append("Una 'comparacion' necesita izq y der.")
    return prob


def plantilla(n):
    return {"elegida": 0, "tipo": "titular", "titular": n["titulo"], "titulo": "",
            "pregunta": random.choice(["¿Vamos bien o vamos mal?", "¿Mérito del gobierno o casualidad?", "¿Esto te parece bien o mal?"]),
            "caption": "%s 👀\n\n¿Vos qué decís? 👇" % n["titulo"], "_plantilla": True}


def escribir(est, cands, tipo, c):
    prob, previo = None, None
    for intento in range(3):
        partes = ["NOTICIAS (elegí la que más debate genere):"]
        for i, n in enumerate(cands):
            partes.append("[%d] %s · %s · Bajada: %s · Otros títulos: %s" % (i, n["titulo"], ", ".join(n["fuentes"][:3]), n.get("resumen") or "-", " | ".join(n.get("otros_titulos", [])) or "-"))
        from . import termometro
        tm = termometro.para_el_guion()
        if tm:
            partes += ["", tm]
        partes += ["", FORMATO_P % tipo]
        if prob:
            partes += ["", "TU PLACA ANTERIOR FUE RECHAZADA. Corregí esto:"] + ["- " + x for x in prob] + [json.dumps(previo, ensure_ascii=False)[:2000]]
        try:
            p, modelo = guion._gemini("\n".join(partes), c, SISTEMA_P)
        except RuntimeError as e:
            log("IA no disponible (%s): placa con plantilla" % e)
            break
        i = p.get("elegida", 0)
        n = cands[i] if isinstance(i, int) and 0 <= i < len(cands) else cands[0]
        prob = verificar(p, n, c)
        if not prob:
            return p, n, modelo
        log("Placa rechazada (intento %d): %s" % (intento + 1, "; ".join(prob[:3])))
        previo = p
    return plantilla(cands[0]), cands[0], "plantilla"


def render(pid, spec, destino):
    from playwright.sync_api import sync_playwright
    import pathlib
    os.makedirs(os.path.join(MOTOR, "spec"), exist_ok=True)
    open(os.path.join(MOTOR, "spec", pid + ".js"), "w", encoding="utf-8").write("window.SPEC=" + json.dumps(spec, ensure_ascii=False) + ";")
    pagina = os.path.join(MOTOR, "_%s.html" % pid)
    open(pagina, "w", encoding="utf-8").write(open(os.path.join(MOTOR, "placa.html"), encoding="utf-8").read().replace("__ID__", pid))
    chrome = os.environ.get("CHROME", "/usr/bin/google-chrome")
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=chrome if os.path.exists(chrome) else None, args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        err = []
        pg.on("pageerror", lambda e: err.append(str(e)))
        pg.goto(pathlib.Path(pagina).resolve().as_uri())
        pg.wait_for_function("window.__ready === true", timeout=30000)
        pg.screenshot(path=destino, type="png")
        b.close()
    os.remove(pagina)
    if err:
        raise RuntimeError("Error en la placa: %s" % err[:2])


def producir(prueba=False):
    c, est = cfg(), leer_estado()
    P = c.get("placas", {})
    if (c.get("pausado") or not P.get("activo", True)) and not prueba:
        log("Placas desactivadas."); return None
    est.setdefault("placas", {})
    if prueba:
        from .producir import noticia_prueba
        cands = noticia_prueba()
        hora, dt = ahora().strftime("%H:%M"), ahora()
    else:
        hora, dt = None, None
        ocupados = {x["programado"][:16] for x in est["placas"].values()}
        for h in P.get("horarios", []):
            hh, mm = map(int, h.split(":"))
            d = ahora().replace(hour=hh, minute=mm, second=0, microsecond=0)
            if ahora() + datetime.timedelta(minutes=20) <= d <= ahora() + datetime.timedelta(hours=3) and iso(d)[:16] not in ocupados:
                hora, dt = h, d; break
        if not hora:
            log("No hay horario de placa en las próximas 3 horas."); return None
        datos = leer_json(NOTICIAS, {"items": []})
        if not datos.get("actualizado") or (ahora() - desde_iso(datos["actualizado"])).total_seconds() > 3 * 3600:
            noticias.main()
        cands = noticias.candidatas(est)
    if not cands:
        log("No hay noticias para la placa."); return None
    tipo = aprender.elegir(est, "placa_tipo", TIPOS)
    p, n, motor = (plantilla(cands[0]), cands[0], "plantilla") if prueba and not os.environ.get("GEMINI_API_KEY") else escribir(est, cands, tipo, c)
    if prueba and os.environ.get("VL_PLACA_JSON"):
        p, motor = json.load(open(os.environ["VL_PLACA_JSON"], encoding="utf-8")), "ejemplo"
        log("Verificador:", verificar(p, n, c) or "OK")
    tema = os.environ.get("VL_TEMA") or aprender.elegir(est, "tema_visual", c["video"]["temas_visuales"])
    otros = len(n.get("fuentes", [])) - 1
    spec = dict(p, tema=tema, marca=c["marca"], usuario=c.get("usuario_instagram", ""), tag=random.choice(TAGS), medio=n["fuente"],
                fuente=n["fuente"] + (" y %d más" % otros if otros > 0 else ""))
    pid = "placa-" + ahora().strftime("%Y%m%d-%H%M%S") + "-" + slug(n["titulo"], 24)
    os.makedirs(SALIDA, exist_ok=True)
    img = os.path.join(SALIDA, pid + ".png")
    render(pid, spec, img)
    tags = " ".join(c["hashtags"][:6])
    cap = "%s\n\n📰 Fuente: %s\n\n%s" % (p.get("caption", "").strip(), ", ".join(n.get("fuentes", [n["fuente"]])[:3]), tags)
    modo = c["aprobacion"]["modo"]
    est["placas"][pid] = {"id": pid, "estado": "aprobado" if modo == "automatico" else "pendiente", "creado": iso(), "programado": iso(dt),
                          "hora": hora, "tipo": p.get("tipo", tipo), "motor": motor, "placa": p, "caption": cap, "prueba": prueba,
                          "noticia": {k: n.get(k) for k in ("id", "titulo", "fuente", "fuentes", "link", "tema")},
                          "brazos": [["placa_tipo", p.get("tipo", tipo)], ["tema", n["tema"]], ["tema_visual", tema]]}
    if n.get("id"):
        est["usadas"] = (est.get("usadas", []) + [n["id"]])[-300:]
    aprender.marcar_uso(est, "placa_tipo", p.get("tipo", tipo))
    guardar_estado(est)
    log("Placa %s lista (%s, %s) para las %s" % (pid, p.get("tipo"), motor, hora))
    return pid


def subir():
    est = leer_estado()
    if not github.activo():
        return
    for x in est.get("placas", {}).values():
        if x.get("issue") or x["estado"] not in ("pendiente", "aprobado"):
            continue
        png = os.path.join(SALIDA, x["id"] + ".png")
        if not os.path.exists(png):
            continue
        a = github.subir_asset(png)
        c = cfg()
        nota = "Si no respondés en %d minutos, se publica sola." % c["aprobacion"]["minutos_silencio"] if c["aprobacion"]["modo"] == "silencio" else ""
        cuerpo = "\n".join(["![placa](%s)" % a["browser_download_url"], "",
                            "**Sale:** %s · **Tipo:** %s · **Noticia:** [%s](%s)" % (desde_iso(x["programado"]).strftime("%d/%m %H:%M"), x["tipo"],
                                                                              x["noticia"]["titulo"], x["noticia"].get("link") or "#"),
                            "", "**Texto:**", "```", x["caption"], "```", "Respondé: `publicar` · `ahora` · `descartar: motivo`", "", "_%s_" % nota])
        iss = github.crear_issue("🖼️ Placa %s · %s" % (desde_iso(x["programado"]).strftime("%d/%m %H:%M"), x["noticia"]["titulo"][:60]), cuerpo, ["pendiente"])
        x["issue"] = iss["number"]
        guardar_estado(est)


def publicar():
    from .publicar import APROBAR, DESCARTAR
    c, est = cfg(), leer_estado()
    if c.get("pausado"):
        return
    for x in est.get("placas", {}).values():
        if x["estado"] != "pendiente":
            continue
        dec = None
        if x.get("issue") and github.activo():
            for com in github.comentarios(x["issue"]):
                if com.get("author_association") in ("OWNER", "MEMBER", "COLLABORATOR"):
                    t = com.get("body", "")
                    dec = "descartar" if DESCARTAR.search(t) else ("ahora" if re.match(r"^\s*ahora", t, re.I) else "publicar") if APROBAR.search(t) else dec
                    if dec == "descartar":
                        x["motivo_descarte"] = t[:200]
        if dec == "descartar":
            x["estado"] = "descartado"; github.cerrar(x["issue"], ["descartado"])
        elif dec:
            x["estado"] = "aprobado"
            if dec == "ahora":
                x["programado"] = iso()
        elif c["aprobacion"]["modo"] == "silencio" and (ahora() - desde_iso(x["creado"])).total_seconds() / 60 >= c["aprobacion"]["minutos_silencio"]:
            x["estado"] = "aprobado"
    for x in est.get("placas", {}).values():
        if x["estado"] in ("pendiente", "aprobado") and (ahora() - desde_iso(x["programado"])).total_seconds() > 3 * 3600:
            x["estado"] = "vencido"
    listas = [x for x in est.get("placas", {}).values() if x["estado"] == "aprobado" and desde_iso(x["programado"]) <= ahora() + datetime.timedelta(minutes=15)]
    if not listas:
        guardar_estado(est); return
    tok = meta.token_pagina()
    x = sorted(listas, key=lambda y: y["programado"])[0]
    png = os.path.join(SALIDA, x["id"] + ".png")
    if not os.path.exists(png):
        os.makedirs(SALIDA, exist_ok=True)
        if not (github.activo() and github.bajar_asset(x["id"] + ".png", png)):
            x["estado"] = "error"; guardar_estado(est); return
    try:
        r = meta.publicar_foto_instagram(png, x["caption"], tok, ia=False)
        x.update({"estado": "publicado", "publicado": iso(), "media_id": r["id"], "permalink": r.get("permalink")})
        log("Placa publicada en Instagram:", r.get("permalink"))
        if c["meta"]["publicar_en_facebook"]:
            try:
                x["facebook_id"] = meta.publicar_foto_facebook(png, x["caption"], tok)["id"]
            except meta.ErrorMeta as e:
                log("Facebook falló (Instagram sí salió):", e)
        if x.get("issue"):
            github.comentar(x["issue"], "🚀 Publicada: %s" % (r.get("permalink") or r["id"])); github.cerrar(x["issue"], ["publicado"])
    except Exception as e:
        x["intentos"] = x.get("intentos", 0) + 1
        log("Error publicando placa:", e)
        if x["intentos"] >= 3:
            x["estado"] = "error"; github.avisar("⚠️ No se pudo publicar una placa", "`%s`: %s" % (x["id"], e))
    guardar_estado(est)


def medir():
    """A las 24 h compara los comentarios de cada placa con las anteriores y aprende qué tipo rinde más."""
    est = leer_estado()
    pub = [x for x in est.get("placas", {}).values() if x["estado"] == "publicado" and x.get("media_id")]
    if not pub:
        return
    tok = meta.token_pagina()
    for x in pub:
        if "metricas_24h" in x or (ahora() - desde_iso(x["publicado"])).total_seconds() < 24 * 3600:
            continue
        x["metricas_24h"] = meta.interacciones_basicas(x["media_id"], tok)
        hist = [y["metricas_24h"]["comments"] for y in pub if y is not x and y.get("metricas_24h")]
        if len(hist) >= 3:
            v = x["metricas_24h"]["comments"]
            p = (sum(1 for h in hist if h < v) + 0.5 * sum(1 for h in hist if h == v)) / len(hist)
            for g, k in x["brazos"]:
                b = est["brazos"].setdefault(g, {}).setdefault(k, {"ok": 0, "mal": 0, "usos": 0})
                w = 1.0 if g == "placa_tipo" else 0.3
                b["ok"] += round(w * p, 4); b["mal"] += round(w * (1 - p), 4)
        log("Placa %s: %s" % (x["id"], x["metricas_24h"]))
    guardar_estado(est)


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "producir"
    if a == "producir":
        producir() and subir()
    elif a == "prueba":
        producir(prueba=True)
    elif a == "publicar":
        publicar()
    elif a == "medir":
        medir()
