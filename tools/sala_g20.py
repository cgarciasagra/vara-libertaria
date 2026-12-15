# -*- coding: utf-8 -*-
# corrida 15-12 (paralelo)
"""Corre la SALA DE GUIONISTAS sobre el material del G20 del 14/12 (prueba). Deja datos/sala/g20-14-12.json."""
import os, sys, json, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fx import sala
from vl import clips
from vl.comun import cfg

IDS = {"clip-radio10-20261214-1006-2": "opositor", "clip-radio10-20261214-1025-1": "opositor",
       "clip-am750-20261214-1659-1": "opositor", "clip-radio10-20261214-0826-0": "opositor",
       "clip-observador-20261214-1557-0": "afin", "clip-rivadavia-20261214-1621-2": "afin", "clip-rivadavia-20261214-1620-0": "afin"}


def con_tiempos(pal):
    out, frase, t0 = [], [], None
    for w, a, b in pal:
        if t0 is None:
            t0 = a
        frase.append(w)
        if w.endswith((".", "?", "!", ",")) and len(frase) >= 6:
            out.append("[%.1f] %s" % (t0, " ".join(frase))); frase, t0 = [], None
    if frase:
        out.append("[%.1f] %s" % (t0, " ".join(frase)))
    return " ".join(out)


def main():
    c = cfg()
    cat = {k: v for k, v, _ in clips.ranking(horas=96, reel=False)}
    cl = []
    for cid, bando in IDS.items():
        v = cat.get(cid)
        if not v:
            continue
        pal = [(p[0], p[1], p[2]) for p in v.get("palabras") or []]
        vid = v.get("video") and os.path.exists(os.path.join(sala.RAIZ, v["video"]))
        cl.append({"id": cid, "medio": v.get("fuente") or cid.split("-")[1], "quien": v.get("quien") or "", "bando": bando,
                   "video": bool(vid), "video_pendiente": (not vid) and cid in json.load(open(os.path.join(sala.RAIZ, "datos/prioridad.json"))).get("clips", []), "dur": pal[-1][2] if pal else 0, "texto_con_tiempos": con_tiempos(pal)})
    ctx = {
        "tema": "Milei en el G20 de Miami (14/12). A la mañana, en Radio 10, se burlaron: 'ni una bilateral', 'desesperado por "
                "buscar una foto con Trump'. A la tarde, en la foto oficial, Milei quedó justo atrás de Trump y Trump se dio vuelta a hablarle.",
        "hechos": [
            {"hecho": "La cumbre del G20 es el 14 y 15 de diciembre en Miami, en el club de golf de Trump en Doral", "fuente": "Telemundo"},
            {"hecho": "En el G20 de Río 2024, Milei fue el único ausente en la foto oficial de cierre", "fuente": "Perfil, 19/11/2024"},
            {"hecho": "Radio 10 cobró $669 millones de pauta bonaerense (Kicillof) en 2025", "fuente": "Chequeado"},
        ],
        "clips": cl,
        "prontuarios": [json.load(open(os.path.join(sala.RAIZ, "datos/prontuarios/gustavo-sylvestre.json"), encoding="utf-8"))],
        "reglas_extra": {k: v for k, v in (c.get("formato_informe") or {}).items() if not k.startswith("_") and isinstance(v, str)},
    }
    final, log = sala.sesion(c, ctx, "g20-14-12")
    print("EQUIPO", log["equipo"]); print("DIAG", log.get("diag"))
    print("ERRORES", log["errores"])
    print("JUICIO", json.dumps(log.get("juicio"), ensure_ascii=False)[:3000]); print("CONTROL", log.get("control_final"), "VOTOS", log.get("votos"), "GANA", log.get("ganador"))
    print(json.dumps(final, ensure_ascii=False, indent=1)[:6000])


if __name__ == "__main__":
    main()
