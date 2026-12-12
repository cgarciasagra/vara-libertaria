# -*- coding: utf-8 -*-
"""
REBATIR · a lo que tira el rival se le contesta con hechos buscados en la web, con fuente y fecha
================================================================================================
12/12 (dueño): "ante chicanas de ellos contestar con datos, por ejemplo lo de Libra: que busque cómo salió la causa
judicial y que la rebata".

1. Toma lo más fuerte que dijo el rival en los últimos días: las chicanas de la biblioteca con bando "opositor" y los
   dichos de la hemeroteca (fx/biblioteca.py), de la radio, la tele y YouTube.
2. Para cada una, la IA de Google BUSCA EN LA WEB (búsqueda de Google integrada en Gemini) en qué quedó de verdad:
   causas judiciales (quién archivó, sobreseyó o imputó y cuándo), datos oficiales (INDEC, BCRA, Economía), lo que la
   misma persona dijo antes. Solo se guardan hechos que vienen con al menos 2 fuentes web.
3. Si los hechos le dan la razón al rival, NO se fuerza nada: se marca "cierto" y no se usa para rebatir.
4. El guionista recibe las respuestas como material (para_el_guion) y el verificador acepta esos hechos (corpus),
   porque vienen con fuente. Se guardan en datos/biblioteca/respuestas/.

Uso:  python -m fx.rebatir          (busca respuestas para lo nuevo del rival; corre con el radar)
      python -m fx.rebatir estado   (cuántas hay)
"""
import os, re, sys, json, glob, datetime
import requests
from vl.comun import DATOS, cfg, log, iso, ahora, desde_iso, leer_json, guardar_json, norm, slug
from . import ia

CARPETA = os.path.join(DATOS, "biblioteca", "respuestas")
POR_CORRIDA = int(os.environ.get("VL_REBATIR", "4"))
DIAS = 14


def _clave(x):
    return slug("%s-%s-%s" % (x.get("autor") or x.get("quien") or "", x.get("fecha") or "", (x.get("texto") or "")[:60]), 90)


def pendientes(tope=None):
    """Lo del rival de los últimos días que todavía no tiene respuesta buscada, de lo más fuerte a lo más débil."""
    from . import biblioteca
    hoy = ahora().date()
    items = []
    for x in biblioteca.chicanas():
        if x.get("bando") == "opositor":
            items.append(dict(x, _origen="chicana"))
    try:
        for x in biblioteca.dichos():
            if x.get("bando", "opositor") != "opositor":
                continue
            items.append(dict(x, autor=x.get("autor") or x.get("quien", ""), _origen="dicho"))
    except Exception:
        pass
    out = []
    for x in items:
        try:
            f = datetime.date.fromisoformat(str(x.get("fecha", ""))[:10])
        except Exception:
            continue
        if (hoy - f).days > DIAS or len((x.get("texto") or "").split()) < 6:
            continue
        if os.path.exists(os.path.join(CARPETA, _clave(x) + ".json")):
            continue
        out.append(x)
    out.sort(key=lambda x: (float(x.get("fuerza") or 5), str(x.get("fecha", ""))), reverse=True)
    return out[:tope] if tope else out


PROMPT = """Sos el chequeador de datos de un canal político argentino afín al gobierno de Javier Milei. Hoy es %(hoy)s.
Un opositor dijo esto al aire:
«%(texto)s»
Quién: %(autor)s · Dónde: %(fuente)s · Cuándo: %(fecha)s · Contexto: %(contexto)s

BUSCÁ EN LA WEB en qué quedó DE VERDAD lo que afirma o insinúa, a la fecha de hoy. Por ejemplo:
- si habla de una causa judicial: en qué juzgado está, si se archivó, se sobreseyó, se imputó o se elevó a juicio, quién lo
  decidió y cuándo;
- si da o sugiere un número: el dato oficial más reciente (INDEC, BCRA, Ministerio de Economía, etc.) y el de antes;
- si es una acusación: qué dijo la Justicia o el organismo de control, y qué dijo esa misma persona o su espacio antes.
Solo hechos que encuentres con fuente concreta, con fecha y números exactos. No inventes nada. Si lo que encontrás le da
la razón al opositor, decilo (veredicto "cierto"): no fuerces una respuesta.

Devolvé SOLO JSON, sin texto alrededor:
{"tema": "<2 a 5 palabras>",
 "veredicto": "<rebatible | discutido | cierto | sin_datos>",
 "hechos": [{"hecho": "<una oración, con fecha y números exactos>", "fuente": "<medio u organismo>", "fecha": "AAAA-MM-DD"}],
 "respuesta": "<cómo darlo vuelta en 1 o 2 frases cortas, con ironía, usando SOLO esos hechos>",
 "cuidado": "<lo que NO se puede afirmar con estos hechos (para no mentir ni exponerse a una denuncia)>"}"""


def _buscar(c, x):
    """Gemini con la búsqueda de Google integrada. Devuelve (json, fuentes_web, modelo)."""
    prompt = PROMPT % {"hoy": ahora().strftime("%d/%m/%Y"), "texto": (x.get("texto") or "")[:500],
                       "autor": x.get("autor") or "no identificado", "fuente": x.get("fuente") or "-",
                       "fecha": x.get("fecha") or "-", "contexto": (x.get("contexto") or x.get("tema") or x.get("dato") or "-")[:200]}
    ks = list(dict.fromkeys(ia.claves_estudio() + ia.claves()))     # la del estudio suele estar gastada: se prueban todas
    if not ks:
        raise RuntimeError("falta GEMINI_API_KEY")
    errores = []
    for m in ia.modelos(c, "texto"):
        for k in ks:
            if (k, m) in ia._agotadas:
                continue
            body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                    "tools": [{"google_search": {}}], "generationConfig": {"temperature": 0.2}}
            try:
                r = requests.post(ia.URL % m, json=body, headers={"x-goog-api-key": k}, timeout=180)
            except Exception as e:
                errores.append("%s: %s" % (m, str(e)[:80])); continue
            if r.status_code == 429:
                ia._agotadas.add((k, m)); errores.append("%s: sin cupo" % m); continue
            if r.status_code != 200:
                errores.append("%s: %d %s" % (m, r.status_code, r.text[:100])); continue
            cand = (r.json().get("candidates") or [{}])[0]
            txt = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", []) if not p.get("thought"))
            try:
                j = ia._a_json(txt)
            except Exception:
                errores.append("%s: JSON roto" % m); continue
            fuentes = []
            for ch in (cand.get("groundingMetadata") or {}).get("groundingChunks") or []:
                w = ch.get("web") or {}
                if w.get("uri") and w.get("title") not in [f["titulo"] for f in fuentes]:
                    fuentes.append({"titulo": w.get("title", ""), "url": w["uri"]})
            return j, fuentes, m
    raise RuntimeError(" | ".join(e[:90] for e in errores[-10:]) or "Gemini no respondió")


def buscar_tanda(c=None, n=None):
    c = c or cfg()
    os.makedirs(CARPETA, exist_ok=True)
    hechas = 0
    for x in pendientes(n or POR_CORRIDA):
        try:
            j, fuentes, modelo = _buscar(c, x)
        except RuntimeError as e:
            log("Rebatir: sin respuesta de la IA (%s)" % str(e)[:900]); break
        hechos = [h for h in (j.get("hechos") or []) if isinstance(h, dict) and len(str(h.get("hecho", ""))) > 15]
        ver = str(j.get("veredicto") or "sin_datos").lower()
        if len(fuentes) < 2 or not hechos:
            ver = "sin_datos"      # sin al menos 2 fuentes web, no se usa
        guardar_json(os.path.join(CARPETA, _clave(x) + ".json"), {
            "rival": {"texto": x.get("texto", ""), "autor": x.get("autor", ""), "fuente": x.get("fuente", ""),
                      "fecha": x.get("fecha", ""), "origen": x.get("_origen", "")},
            "tema": j.get("tema", ""), "veredicto": ver, "hechos": hechos[:5], "respuesta": j.get("respuesta", ""),
            "cuidado": j.get("cuidado", ""), "fuentes_web": fuentes[:8], "modelo": modelo, "buscada": iso()})
        hechas += 1
        log("🔎 Rebatir [%s] %s — %s" % (ver, (x.get("autor") or "?")[:30], (x.get("texto") or "")[:90]))
    return hechas


def todas(dias=21):
    out = []
    for f in glob.glob(os.path.join(CARPETA, "*.json")):
        try:
            d = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        try:
            if (ahora() - desde_iso(d["buscada"])).days > dias:
                continue
        except Exception:
            continue
        out.append(d)
    return out


def para_el_guion(tema="", tope=5):
    """(bloque para el pedido a la IA, lista de hechos para el verificador)."""
    rs = [d for d in todas() if d.get("veredicto") in ("rebatible", "discutido") and d.get("hechos")]
    if not rs:
        return "", []
    tt = set(re.findall(r"[a-z]{5,}", norm(tema)))
    rs.sort(key=lambda d: (len(tt & set(re.findall(r"[a-z]{5,}", norm(d["rival"]["texto"] + " " + d.get("tema", ""))))),
                           d.get("buscada", "")), reverse=True)
    rs = rs[:tope]
    L = ["RESPUESTAS VERIFICADAS A LO QUE DICE EL RIVAL (hechos buscados en la web, con fuente y fecha; podés usarlos tal cual. "
         "Si el reel toca alguno de estos temas, la chicana del rival se contesta con ESTOS hechos y con ironía. Nunca afirmes "
         "más de lo que dicen: respetá 'cuidado'):"]
    corpus = []
    for d in rs:
        r = d["rival"]
        L.append('- Rival: "%s" — %s (%s, %s)' % (r["texto"][:220], r.get("autor", ""), r.get("fuente", ""), r.get("fecha", "")))
        for h in d["hechos"]:
            L.append("    · %s (%s, %s)" % (h.get("hecho", ""), h.get("fuente", ""), h.get("fecha", "")))
            corpus.append(str(h.get("hecho", "")))
        if d.get("respuesta"):
            L.append("    cómo darlo vuelta: " + d["respuesta"])
        if d.get("cuidado"):
            L.append("    cuidado: " + d["cuidado"])
    return "\n".join(L), corpus


def estado():
    t = todas(dias=3650)
    from collections import Counter
    return {"respuestas": len(t), "por_veredicto": dict(Counter(d.get("veredicto") for d in t)), "pendientes": len(pendientes())}


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "estado":
        print(json.dumps(estado(), ensure_ascii=False, indent=1))
    else:
        log("Rebatir: %d respuestas nuevas buscadas" % buscar_tanda())
