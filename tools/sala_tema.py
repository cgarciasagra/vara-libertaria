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


def main():
    c = cfg()
    p = json.load(open(os.path.join(sala.CARP, "pedido.json"), encoding="utf-8"))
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
