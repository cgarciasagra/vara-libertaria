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


def radar(c, p):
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
    pedido = ("GUÍA (extracto): radar §1, descarte rápido, escala de viralidad §2.5, formatos A-E.\n" +
              open(os.path.join(sala.CARP, "guia_maestra_v5_1.md"), encoding="utf-8").read()[:9000] +
              "\n\nCLIPS DE LAS ÚLTIMAS HORAS:\n" + json.dumps(lista, ensure_ascii=False) +
              "\n\nYA USADO (no repetir sin novedad): " + json.dumps([u.get("tema") for u in usados], ensure_ascii=False) +
              "\n\nProponé los 3 MEJORES TEMAS para un informe hoy. Cada uno con UN eje, la frase opositora citable (o el logro), "
              "la prueba (clips con video), el formato, la viralidad y por qué se compartiría. Descartá lo que no tenga frase + "
              "prueba + emoción. La PRUEBA tiene que venir de OTRA fuente (un medio afín, un dato oficial, un video del hecho): "
              "si solo la dice el mismo medio opositor, Prueba vale como mucho 3 (y no hay contraste en color). Ordenalos del mejor "
              "al peor. JSON: "
              '{"temas": [{"nombre": "<slug corto>", "tema": "<el tema y el contraste en 2-3 frases>", "formato": "A|B|C|D|E|X+Y", '
              '"gancho": "<frase exacta + clip>", "clips": ["<id>"], "palabras": ["<palabras clave para buscar más clips>"], '
              '"viralidad": {"G": 1, "P": 1, "C": 1}, "riesgo_legal": "BAJO|MEDIO|ALTO", "por_que_se_comparte": "..."}]}')
    j = sala.gemini(c, sala.SISTEMA, pedido, 0.5)
    json.dump(j, open(os.path.join(sala.CARP, "radar.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("RADAR", json.dumps(j, ensure_ascii=False)[:5000])


def main():
    c = cfg()
    p = json.load(open(os.path.join(sala.CARP, "pedido.json"), encoding="utf-8"))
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
