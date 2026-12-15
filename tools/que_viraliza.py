# -*- coding: utf-8 -*-
"""QUÉ MOMENTO SE VIRALIZA (15/12, dueño: "tal periodista liquidó a tal político, ese tipo de gancho debe haber a patadas
en los referentes: medí qué es lo que mejor funciona"). Toma los videos POLÍTICOS de los referentes ya analizados
(datos/biblioteca/fichas: 'x' = cuántas veces superó la mediana de su canal), la IA clasifica qué TIPO DE MOMENTO es cada uno,
y se mide cuál rinde más. Resultado: datos/biblioteca/que_viraliza.json, que leen los que eligen fragmentos de radio y
streams (vl/criterio.py) para buscar primero lo que de verdad se viraliza."""
import os, sys, json, glob, statistics as st
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from vl.comun import cfg, DATOS, log
from fx import ia

TIPOS = {
    "liquidada": "alguien (periodista, político, invitado o ciudadano) deja sin respuesta, humilla o 'liquida' en vivo a un rival",
    "domada": "el entrevistado le da vuelta la pregunta al periodista o movilero que buscaba otra cosa",
    "cruce_pelea": "dos personas se pelean o discuten fuerte al aire",
    "contradiccion": "se muestra que alguien dijo una cosa y antes dijo o hizo lo contrario",
    "dato_shock": "un número o dato que desarma un relato",
    "ostentacion_curro": "se expone un lujo, un curro o un privilegio pagado con plata pública",
    "furcio_papelon": "un error, furcio o papelón en vivo",
    "cita_disparatada": "alguien dice algo disparatado, violento o insólito y queda expuesto",
    "llanto_rival": "el adversario llora, se queja o se victimiza y se lo ridiculiza",
    "anuncio_drastico": "un anuncio fuerte de gestión (se terminó X, motosierra, eliminación de algo)",
    "desmentida": "se desarma una mentira o un video viral ajeno",
    "logro_gestion": "se muestra un logro o buena noticia del gobierno",
    "otro": "ninguno de los anteriores",
}


def main():
    fichas = [json.load(open(f, encoding="utf-8")) for f in glob.glob(os.path.join(DATOS, "biblioteca", "fichas", "*.json"))]
    pol = [f for f in fichas if f.get("es_politico") and isinstance(f.get("x"), (int, float))]
    log("Qué se viraliza: %d videos políticos de referentes" % len(pol))
    c = cfg()
    tipo = {}
    for i in range(0, len(pol), 35):
        lote = [{"id": f["id"], "titulo": f.get("titulo", ""), "gancho": (f.get("gancho") or {}).get("texto", "") if isinstance(f.get("gancho"), dict) else str(f.get("gancho"))[:200],
                 "formula": str(f.get("formula", ""))[:200], "por_que": str(f.get("por_que_funciono", ""))[:200]} for f in pol[i:i + 35]]
        pedido = ("Clasificá cada video de humor/política argentina según el TIPO DE MOMENTO central que lo hace funcionar. Tipos:\n" +
                  "\n".join("- %s: %s" % kv for kv in TIPOS.items()) +
                  "\n\nVideos:\n" + json.dumps(lote, ensure_ascii=False) +
                  '\n\nDevolvé SOLO JSON: {"<id>": "<tipo>", ...} para todos.')
        try:
            j = ia.json_(c, pedido)
            j = j[0] if isinstance(j, tuple) else j
            tipo.update({k: v for k, v in (j or {}).items() if v in TIPOS})
        except Exception as e:
            log("lote %d: %s" % (i, str(e)[:150]))
    por = {}
    for f in pol:
        t = tipo.get(f["id"])
        if t:
            por.setdefault(t, []).append(f)
    salida = []
    for t, fs in por.items():
        xs = [f["x"] for f in fs]
        fs.sort(key=lambda f: -f["x"])
        salida.append({"tipo": t, "que_es": TIPOS[t], "videos": len(fs), "x_mediana": round(st.median(xs), 1),
                       "vistas_total": sum(int(f.get("vistas") or 0) for f in fs),
                       "ejemplos": [{"titulo": f.get("titulo"), "canal": f.get("canal"), "x": f["x"], "vistas": f.get("vistas"),
                                     "gancho": (f.get("gancho") or {}).get("texto", "") if isinstance(f.get("gancho"), dict) else ""} for f in fs[:3]]})
    # rinde = mediana de veces sobre su canal, con algo de peso por cantidad (un tipo con 2 videos no manda)
    for s in salida:
        s["rinde"] = round(s["x_mediana"] * min(1.0, 0.4 + s["videos"] / 20), 1)
    salida.sort(key=lambda s: -s["rinde"])
    out = {"fecha": __import__("datetime").datetime.now().isoformat(timespec="seconds"), "videos": len(pol),
           "clasificados": len(tipo), "ranking": salida}
    json.dump(out, open(os.path.join(DATOS, "biblioteca", "que_viraliza.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for s in salida:
        print("%-18s %3d videos · %5.1fx mediana · rinde %.1f · ej: %s" % (s["tipo"], s["videos"], s["x_mediana"], s["rinde"],
                                                                     (s["ejemplos"][0]["titulo"] or "")[:70]))


if __name__ == "__main__":
    main()
