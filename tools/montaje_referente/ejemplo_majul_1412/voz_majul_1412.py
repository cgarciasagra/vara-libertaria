# -*- coding: utf-8 -*-
"""Graba la voz en off (Fenrir) del video "Axel no es candidato" (nota de Majul, LN+ 14/12).
Un archivo por bloque en majul_1412\\voz\\. Usa la clave de Gemini que ya tiene el ayudante (VARA_GEMINI_KEY)."""
import base64, json, os, sys, time, wave
import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(AQUI, "majul_1412", "voz")
os.makedirs(DEST, exist_ok=True)

DIRECCION = ("Sos el narrador de Vara Libertaria. Locutor varón argentino de Buenos Aires, 30 a 40 años, acento porteño "
             "marcado (ll/y como 'sh', voseo, entonación de Buenos Aires con subidas al final de la frase). Estilo streamer "
             "político: canchero, sobrador, irónico, con sonrisa en la voz. Ritmo rápido de reel (unas 185 palabras por "
             "minuto), con micro pausas antes de cada remate. Nunca suena a noticiero ni a locutor neutro. Pronunciá: Miléi, "
             "Kicilóf, Biánco, Di Páce. Leé SOLO el texto, sin agregar nada. Indicación de este bloque (NO se lee): ")

BLOQUES = [
    ("v0", "arranque fuerte, incrédulo",
     "Axel Kicillof, gobernador bonaerense desde 2019, jura que no está en campaña. Pero mirá lo que apareció en la calle."),
    ("v1", "sobrador, pausa larga antes de 'se pegaron solos'",
     "Contexto: los carteles aparecieron por toda la Capital. Firma: Renacer Peronista, con el escudito del PJ. "
     "Y la gobernación aclara que no los organizó ni los pagó. O sea… se pegaron solos."),
    ("v2", "irónico, baja la voz en el remate",
     "Y la interna está que arde. Para la panelista es un déjà vu: Cristina eligiendo candidato a dedo, como con Alberto. "
     "Axel quiere pasar por debajo del radar… pero sin la bendición de la jefa, no hay afiche que alcance."),
    ("v3", "canchero, incrédulo en 'burro e ignorante'",
     "Y entra el funcionario estrella, Carli Bianco. Le pide a Milei que mande a su ministra, que ellos le dicen dónde hace falta. "
     "De paso le dice burro e ignorante. Y jura que bajaron los índices: que de baño de sangre, nada."),
    ("v4", "SERIO, sin ironía, tono respetuoso y firme",
     "Los casos de esta semana: una jubilada de 81 años asesinada dentro de su casa en Monte Chingolo. "
     "Un chico baleado en la cabeza en José C. Paz para robarle la bicicleta. Otro vecino asesinado en González Catán. "
     "Todo en los barrios más humildes."),
    ("v5", "vuelve la ironía, pausa antes de 'por decreto' y antes de 'lo divirtió'",
     "Pero Bianco tiene la solución: subir el salario mínimo a quinientos mil pesos… por decreto. "
     "Dice que le llovieron críticas por izquierda y por derecha. Y que eso… lo divirtió."),
    ("v6", "rápido, explicando fácil, remate firme",
     "Damián Di Pace se lo explica fácil: si se arregla por decreto, ¿por qué quinientos mil? Pongan doce millones y mañana somos Finlandia. "
     "Papá Noel no existe: el salario sube cuando hay más producción. Y el senador Agustín Coto lo resume: "
     "esto es el adelanto de la campaña, con Bianco de vocero."),
    ("v7", "desafiante, media sonrisa, remate lento",
     "Resumen: Axel no es candidato. Pero ya tiene carteles, ya tiene vocero… y ya tiene la primera medida: "
     "aumentar sueldos por decreto. Esto es Vara Libertaria. Suscribite y pasáselo al cuñado."),
]

MODELOS = ["gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"]


def claves():
    k = [os.environ.get(n, "").strip() for n in ("VARA_GEMINI_KEY", "GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3")]
    return [x for x in dict.fromkeys(k) if x]


def guardar_wav(pcm, mime, destino):
    rate = 24000
    for p in (mime or "").split(";"):
        if p.strip().startswith("rate="):
            rate = int(p.split("=")[1])
    with wave.open(destino, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)


def grabar(nombre, actuacion, texto, ks):
    destino = os.path.join(DEST, nombre + ".wav")
    if os.path.exists(destino) and os.path.getsize(destino) > 10000:
        print("  ya estaba:", nombre); return True
    ultimo = ""
    for k in ks:
        for m in MODELOS:
            url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % m
            body = {"systemInstruction": {"parts": [{"text": DIRECCION + actuacion}]},
                    "contents": [{"parts": [{"text": texto}]}],
                    "generationConfig": {"responseModalities": ["AUDIO"],
                                         "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Fenrir"}}}}}
            try:
                r = requests.post(url, json=body, headers={"x-goog-api-key": k}, timeout=180)
                if r.status_code == 400 and "nstruction" in r.text:
                    body.pop("systemInstruction")
                    r = requests.post(url, json=body, headers={"x-goog-api-key": k}, timeout=180)
                if r.status_code >= 500:
                    time.sleep(10); r = requests.post(url, json=body, headers={"x-goog-api-key": k}, timeout=180)
                if r.status_code != 200:
                    ultimo = "%s %s %s" % (m, r.status_code, r.text[:120]); continue
                parte = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                guardar_wav(base64.b64decode(parte["data"]), parte.get("mimeType", ""), destino)
                print("  OK %s con %s" % (nombre, m)); return True
            except Exception as e:
                ultimo = "%s %s" % (m, str(e)[:120])
    print("  FALLÓ %s: %s" % (nombre, ultimo)); return False


if __name__ == "__main__":
    ks = claves()
    if not ks:
        print("No encuentro la clave de Gemini (VARA_GEMINI_KEY). Avisale a Claude."); sys.exit(1)
    print("Grabando la voz (%d bloques)..." % len(BLOQUES))
    ok = all([grabar(n, a, t, ks) for n, a, t in BLOQUES])
    json.dump([{"id": n, "texto": t} for n, _, t in BLOQUES], open(os.path.join(DEST, "guion.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    sys.exit(0 if ok else 2)
