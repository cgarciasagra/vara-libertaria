# -*- coding: utf-8 -*-
"""Chequeo de las claves de Gemini (sin mostrarlas): cuáles están cargadas, cuáles funcionan y si responden con un modelo."""
import os, requests
NOMBRES = ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3",
           "GEMINI_API_KEY_ESTUDIO", "GEMINI_API_KEY_ESTUDIO_2", "GEMINI_API_KEY_ESTUDIO_3")
vistas = {}
for n in NOMBRES:
    v = (os.environ.get(n) or "").strip()
    if not v:
        print("CLAVE %-26s vacía" % n); continue
    rep = " (MISMA CLAVE QUE %s)" % vistas[v] if v in vistas else ""
    vistas.setdefault(v, n)
    r = requests.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent",
                      headers={"x-goog-api-key": v}, json={"contents": [{"parts": [{"text": "Decí solo: ok"}]}]}, timeout=60)
    print("CLAVE %-26s %s%s" % (n, "FUNCIONA" if r.status_code == 200 else "ERROR %d %s" % (r.status_code, r.text[:120].replace("\n", " ")), rep))
# chequeo 20:50
# chequeo 20:55
