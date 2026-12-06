# -*- coding: utf-8 -*-
"""
VOZ EN OFF GRATIS · voces neuronales argentinas de Microsoft (edge-tts, sin clave y sin costo)
==============================================================================================
- es-AR-TomasNeural (hombre) y es-AR-ElenaNeural (mujer): el sistema aprende cuál rinde más.
- Genera cada frase por separado y saca el momento exacto de cada palabra: con eso se hacen
  los subtítulos "karaoke" (la palabra que se dice se ilumina), que es lo que más retiene.
"""
import asyncio, os, re
from .comun import duracion, log

# arreglos de pronunciación que no cambian la cantidad de palabras
PRONUNCIA = {"K": "ka", "UxP": "unión-por-la-patria", "LLA": "La-Libertad-Avanza", "FMI": "efe-eme-i"}


def _para_decir(texto):
    return " ".join(PRONUNCIA.get(w, w) for w in texto.split())


async def _sintetizar(texto, voz, velocidad, tono, destino):
    import edge_tts
    try:
        com = edge_tts.Communicate(texto, voz, rate=velocidad, pitch=tono, boundary="WordBoundary")
    except TypeError:          # versiones viejas de edge-tts no tienen 'boundary' (ya mandan palabras)
        com = edge_tts.Communicate(texto, voz, rate=velocidad, pitch=tono)
    palabras = []
    with open(destino, "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                palabras.append((ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7, ch["text"]))
    return palabras


def tiempos_palabras(texto, frontera, dur):
    """Tiempo (inicio, fin) de cada palabra del texto ORIGINAL (para mostrarla tal cual se escribió)."""
    palabras = texto.split()
    if frontera and len(frontera) == len(palabras):
        return [(w, round(a, 3), round(b, 3)) for w, (a, b, _) in zip(palabras, frontera)]
    # si no coinciden, se reparte por largo de cada palabra dentro de la parte hablada
    t0 = frontera[0][0] if frontera else 0.05
    t1 = frontera[-1][1] if frontera else max(0.3, dur - 0.1)
    pesos = [len(re.sub(r"\W", "", w)) + 2 for w in palabras]
    tot, t, out = sum(pesos), t0, []
    for w, p in zip(palabras, pesos):
        d = (t1 - t0) * p / tot
        out.append((w, round(t, 3), round(t + d, 3)))
        t += d
    return out


def frase(texto, voz, destino, c, intentos=4):
    """Graba una frase. Devuelve (duración, [(palabra, inicio, fin), ...])."""
    v = c["voz"]
    ultimo = None
    for i in range(intentos):
        try:
            fr = asyncio.run(_sintetizar(_para_decir(texto), voz, v.get("velocidad", "+10%"), v.get("tono", "+0Hz"), destino))
            if os.path.getsize(destino) < 2000:
                raise RuntimeError("audio vacío")
            d = duracion(destino)
            return d, tiempos_palabras(texto, fr, d)
        except Exception as e:
            ultimo = e
            log("Voz: reintento %d (%s)" % (i + 1, str(e)[:120]))
            import time; time.sleep(4 * (i + 1))
    raise RuntimeError("No pude generar la voz: %s" % ultimo)
