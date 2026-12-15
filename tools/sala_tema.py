# -*- coding: utf-8 -*-
"""Corre la SALA DE GUIONISTAS sobre un TEMA (datos/sala/pedido.json) con TODOS los clips de las últimas horas que lo tocan.
pedido.json: {"nombre": "...", "tema": "...", "palabras": ["g20", "trump", ...], "horas": 48, "hechos": [{"hecho","fuente"}],
              "incluir": ["clip-..."]}
Primero se juntan los candidatos por palabras clave; después el filtro de la sala (una IA) deja solo los del tema."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fx import sala
from vl import clips
from vl.comun import cfg, norm
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sala_g20 import con_tiempos


def tendencia_referentes(c, horas=48, n=15):
    """Guía v5.2 §1 (dueño: 'el radar de referentes es para no trabajar a ciegas: inspirarse y hacerlo al estilo Vara').
    Los videos políticos de los referentes de las últimas 'horas' que más superan el promedio de su canal."""
    import datetime as dt
    from vl import estudio
    todos = []
    try:
        estudio.youtube(c, {}, todos)
    except Exception as e:
        print("referentes: %s" % str(e)[:150])
        return []
    lim = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=horas)).isoformat()
    rec = [v for v in todos if (v.get("fecha") or "") >= lim[:19]]
    rec.sort(key=lambda v: -(v.get("x_promedio") or 0))
    return [{"canal": v.get("canal"), "bando": v.get("bando"), "titulo": v.get("titulo"), "vistas": v.get("vistas"),
             "x_promedio": v.get("x_promedio"), "formato": v.get("formato"), "url": v.get("url")} for v in rec[:n]]


def radar(c, p, referentes=None):
    """Guía v5.1 §1: radar editorial. Mira TODOS los clips de las últimas horas y propone los 3 mejores temas, cada uno con
    su camino, viralidad (G/P/C) y los clips que usa. Aplica el descarte rápido (frase citable + prueba + emoción)."""
    import datetime as dt
    ind = clips.catalogo()
    lim = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=p.get("horas", 30))).isoformat()[:13]
    lista = []
    for cid, v in ind.items():
        if (v.get("fecha") or "") < lim or not v.get("palabras"):
            continue
        vid = v.get("video") and os.path.exists(os.path.join(sala.RAIZ, v["video"]))
        lista.append({"id": cid, "medio": (v.get("canal") or "").split(",")[-1].strip(), "quien": v.get("quien"), "bando": v.get("bando"),
                      "video": bool(vid), "tema": v.get("tema"), "dice": (v.get("texto") or "")[:350]})
    usados = sala.usados()
    ref_txt = ""
    if referentes:
        ref_txt = ("\n\nLO QUE TRACCIONA HOY EN LOS REFERENTES (x = cuántas veces supera el promedio de su canal). Es para "
                   "INSPIRARSE y no trabajar a ciegas: priorizá los temas de nuestros clips que coinciden con lo que hoy "
                   "levanta, y hacelo al estilo Vara (formato propio, prueba, chicana). Nunca copiar:\n" +
                   json.dumps(referentes, ensure_ascii=False))
    pedido = ("GUÍA (extracto): radar §1, descarte rápido, escala de viralidad §2.5, formatos A-E.\n" +
              open(os.path.join(sala.CARP, "guia_maestra.md"), encoding="utf-8").read()[:9000] +
              "\n\nCLIPS DE LAS ÚLTIMAS HORAS:\n" + json.dumps(lista, ensure_ascii=False) +
              ref_txt +
              "\n\nYA USADO (no repetir sin novedad): " + json.dumps([u.get("tema") for u in usados], ensure_ascii=False) +
              "\n\nProponé los 3 MEJORES TEMAS para un informe hoy. Cada uno con UN eje, la frase opositora citable (o el logro), "
              "la prueba (clips con video), el formato, la viralidad y por qué se compartiría. Descartá lo que no tenga frase + "
              "prueba + emoción. La PRUEBA tiene que venir de OTRA fuente (un medio afín, un dato oficial, un video del hecho): "
              "si solo la dice el mismo medio opositor, Prueba vale como mucho 3 (y no hay contraste en color). Ordenalos del mejor "
              "al peor. JSON: "
              '{"temas": [{"nombre": "<slug corto>", "tema": "<el tema y el contraste en 2-3 frases>", "formato": "A|B|C|D|E|X+Y", '
              '"gancho": "<frase exacta + clip>", "clips": ["<id>"], "palabras": ["<palabras clave para buscar más clips>"], '
              '"viralidad": {"G": 1, "P": 1, "C": 1}, "riesgo_legal": "BAJO|MEDIO|ALTO", "por_que_se_comparte": "...", '
              '"inspirado_en": "<el TÍTULO EXACTO de UNO de los videos de referentes de arriba con el que coincide el tema, o null si ninguno>"}]}')
    j = sala.gemini(c, sala.SISTEMA, pedido, 0.5)
    json.dump(j, open(os.path.join(sala.CARP, "radar.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("RADAR", json.dumps(j, ensure_ascii=False)[:5000])
    return j


def auto(c):
    """Dueño 15/12: 2 informes largos por día, solos. Lee las respuestas pendientes, mira los referentes y los clips,
    elige el mejor tema con prueba (P > 2) que no se haya usado y arma el pedido. El dueño aprueba el video terminado por mail."""
    import datetime as dt, re as _re
    from fx import aprobacion
    try:
        print("RESPUESTAS PROCESADAS", aprobacion.leer())
    except Exception as e:
        print("aprobación leer: %s" % e)
    refs = tendencia_referentes(c)
    try:   # guía v5.2 §4: las portadas de Agarrá la Pala que hoy rinden, leídas para la miniatura
        import portadas_referente
        portadas_referente.main()
    except Exception as e:
        print("portadas_referente: %s" % str(e)[:150])
    print("REFERENTES HOY", json.dumps(refs, ensure_ascii=False)[:1500])
    j = radar(c, {"horas": 30}, refs) or {}
    usados = " ".join(norm(u.get("tema") or "") for u in sala.usados())
    ind = clips.catalogo()
    buenos = []
    for t in j.get("temas") or []:
        v = t.get("viralidad") or {}
        con_video = [x for x in t.get("clips") or [] if (ind.get(x) or {}).get("video")]
        if (v.get("P") or 0) <= 2 or not con_video:
            continue
        if t.get("nombre") and norm(t["nombre"].replace("-", " ")) in usados:
            continue
        buenos.append(t)
    if not buenos:
        print("HOY NO HAY TEMA CON PRUEBA (P > 2) Y VIDEO: no se produce (guía §2.5)")
        return None
    # dueño 15/12: el radar de referentes es para no trabajar a ciegas: primero los temas que coinciden con un video que
    # HOY rinde en los referentes (título verificado contra la lista), después el resto
    def ref_de(t):
        ins = norm(t.get("inspirado_en") or "")[:60]
        return next((r for r in refs if ins and ins[:40] in norm(r.get("titulo") or "")), None) if ins else None
    for x in buenos:
        x["_ref"] = ref_de(x)
    buenos.sort(key=lambda x: 0 if x["_ref"] else 1)
    t = buenos[0]
    slug = _re.sub(r"[^a-z0-9]+", "-", norm(t.get("nombre") or "informe"))[:40].strip("-")
    p = {"nombre": "%s-%s" % (slug, dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).strftime("%d-%m-%Hh")),
         "tema": t.get("tema"), "palabras": t.get("palabras") or [], "incluir": t.get("clips") or [],
         "formato": t.get("formato"), "horas": 48, "alternativas": [x for x in (j.get("temas") or []) if x is not t][:2],
         "inspiracion": ("%s — %s (x%s sobre su promedio) %s" % (t["_ref"]["canal"], t["_ref"]["titulo"], t["_ref"]["x_promedio"],
                                                                 t["_ref"].get("url") or "")) if t.get("_ref") else
                        "NINGUNO: ningún tema con prueba coincidía con lo que hoy rinde en los referentes"}
    for x in p["alternativas"]:
        x.pop("_ref", None)
    json.dump(p, open(os.path.join(sala.CARP, "pedido.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("PEDIDO AUTOMÁTICO", json.dumps(p, ensure_ascii=False)[:1500])
    return p


def main():
    c = cfg()
    p = json.load(open(os.path.join(sala.CARP, "pedido.json"), encoding="utf-8"))
    if p.get("etapa") == "portadas_referente":
        import portadas_referente
        return portadas_referente.main()
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" or "--auto" in sys.argv or p.get("etapa") == "auto":
        p = auto(c)
        if not p:
            return
    if p.get("etapa") == "radar":
        return radar(c, p)
    ind = clips.catalogo()
    import datetime as dt
    lim = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=p.get("horas", 48))).isoformat()[:13]
    pals = [norm(x) for x in p.get("palabras", [])]
    cand = []
    for cid, v in ind.items():
        if (v.get("fecha") or "") < lim and cid not in p.get("incluir", []):
            continue
        t = norm(" ".join(str(v.get(k) or "") for k in ("tema", "texto", "quien", "titulo")))
        if cid in p.get("incluir", []) or sum(1 for w in pals if w in t) >= 1:
            pal = [(x[0], x[1], x[2]) for x in v.get("palabras") or []]
            vid = v.get("video") and os.path.exists(os.path.join(sala.RAIZ, v["video"]))
            if not pal:
                continue
            cand.append({"id": cid, "medio": (v.get("canal") or "").split(",")[-1].strip(), "quien": v.get("quien") or "",
                         "bando": v.get("bando") or "", "video": bool(vid), "dur": pal[-1][2],
                         "texto_con_tiempos": con_tiempos(pal), "fecha": (v.get("fecha") or "")[:16],
                         "muestra_hecho": cid in p.get("muestran_el_hecho", [])})
    print("CANDIDATOS", len(cand), [x["id"] for x in cand])
    ctx = {"tema": p["tema"], "hechos": p.get("hechos", []), "clips": cand, "prontuarios": [],
           "reglas_extra": {k: v for k, v in (c.get("formato_informe") or {}).items() if not k.startswith("_") and isinstance(v, str)}}
    if p.get("formato"):
        ctx["formato"] = p["formato"]
    if p.get("etapa") == "menu":
        # hoja de ruta v2, etapa 1: menú de 2-3 caminos; el dueño elige y recién ahí corre la sala
        ctx = sala.filtrar_pertinentes(c, ctx, {"errores": []})
        m = sala.menu_caminos(c, ctx)
        json.dump(m, open(os.path.join(sala.CARP, p["nombre"] + "-menu.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("MENU", json.dumps(m, ensure_ascii=False)[:4000])
        return
    final, log = sala.sesion(c, ctx, p["nombre"])
    print("FUERA DE TEMA", list((log.get("fuera_de_tema") or {}).keys()))
    print("EQUIPO", log["equipo"]); print("ERRORES", log["errores"][:6])
    print("CONTROL", log.get("control_final"), "VOTOS", log.get("votos"), "GANA", log.get("ganador"))


if __name__ == "__main__":
    main()
