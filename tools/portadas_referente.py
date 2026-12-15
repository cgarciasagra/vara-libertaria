# -*- coding: utf-8 -*-
"""PORTADAS DE AGARRÁ LA PALA (guía v5.2 §4: referencia obligatoria de diseño y textos).
Mira las miniaturas de sus videos que MEJOR rindieron (x = cuántas veces superan el promedio del canal), Gemini las lee
(texto exacto, tipo de conflicto, fórmula del titular, armado visual) y deja datos/biblioteca/portadas_referente.json.
La sala lo usa para escribir el gancho de NUESTRA portada según el tipo de conflicto del guion (inspirarse, nunca copiar).
Las miniaturas solo se miran para estudiarlas: no se usan en ningún video ni portada."""
import os, sys, json, base64, statistics, requests
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from vl.comun import cfg, DATOS
from vl import estudio, termometro
from fx import ia

CANAL = "UCnejI42HK6cKapzJRWZXCbQ"      # Agarrá la Pala


def main(n=10):
    c = cfg()
    vids = [v for v in estudio._feed(CANAL) if v.get("formato") == "largo" and v.get("vistas")]
    if not vids:
        print("sin videos"); return
    med = statistics.median(v["vistas"] for v in vids) or 1
    for v in vids:
        v["x"] = round(v["vistas"] / med, 1)
    vids.sort(key=lambda v: -v["x"])
    fichas = []
    for v in vids[:n]:
        try:
            img = requests.get("https://i.ytimg.com/vi/%s/hqdefault.jpg" % v["id"], timeout=30).content
            j, _ = ia.llamar(c, [{"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(img).decode()}},
                                 {"text": ("Miniatura de YouTube del canal político Agarrá la Pala. Título del video: %s. Analizala para aprender "
                                           "su método (no para copiarla). JSON: {\"texto_exacto\": \"<el texto que se lee en la miniatura>\", "
                                           "\"tipo_conflicto\": \"humillacion_desmentida|contradiccion_archivo|prontuario_dato|logro|otro\", "
                                           "\"formula\": \"<la fórmula del titular, ej. VERBO DE CHOQUE + SUJETO>\", \"armado\": \"<cómo está armada: "
                                           "caras, expresiones, colores, dónde va el texto>\", \"por_que_funciona\": \"<1 línea>\"}") % v["titulo"]}],
                              tipo="texto", temperatura=0.2, timeout=90)
            if isinstance(j, list):
                j = j[0]
            fichas.append(dict(j, titulo=v["titulo"], x=v["x"], vistas=v["vistas"], url="https://youtu.be/" + v["id"]))
            print(v["x"], v["titulo"][:80], "→", j.get("texto_exacto"))
        except Exception as e:
            print("✗", v["titulo"][:60], str(e)[:120])
    os.makedirs(os.path.join(DATOS, "biblioteca"), exist_ok=True)
    json.dump({"canal": "Agarrá la Pala", "mediana_vistas": med, "portadas": fichas},
              open(os.path.join(DATOS, "biblioteca", "portadas_referente.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
