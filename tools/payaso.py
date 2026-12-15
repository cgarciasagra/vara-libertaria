# -*- coding: utf-8 -*-
"""PRUEBA (14/12): versión PAYASO de la foto "en comunicación" (idea del dueño), perfectamente lograda.
Edición fotorrealista con el mismo modelo de las caricaturas (Cloudflare Workers AI, FLUX.2 klein): misma cara, misma pose,
misma luz y mismo encuadre; se le agrega maquillaje de payaso. Varias semillas: el dueño elige / aprueba."""
import os, sys, io, base64
import requests
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fx import caricaturas as C

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARP = os.path.join(RAIZ, "datos/pruebas/payaso")
PROMPT = ("Photo edit of image 0. Keep EVERYTHING identical: the exact same man, same face, same identity, same expression, "
          "same smile, same head position, same suit and shirt, same plain light grey background, same lighting, same framing "
          "and crop. Only add realistic professional clown makeup on him: a shiny round red clown nose placed exactly on his nose, "
          "rosy red round cheeks, a little white greasepaint around his eyes and mouth, and a big curly rainbow-colored clown wig "
          "on top of his head covering his hair. Photorealistic photograph, natural skin texture, sharp, high detail. "
          "No text, no letters, no logos, no watermark, no frame.")


def editar(png, ancho, alto, seed):
    cuenta, token = os.environ["CLOUDFLARE_ACCOUNT_ID"].strip(), os.environ["CLOUDFLARE_API_TOKEN"].strip()
    campos = {"prompt": (None, PROMPT), "width": (None, str(ancho)), "height": (None, str(alto)), "seed": (None, str(seed)),
              "input_image_0": ("ref0.png", png, "image/png")}
    r = requests.post("https://api.cloudflare.com/client/v4/accounts/%s/ai/run/%s" % (cuenta, C.MODELO),
                      headers={"Authorization": "Bearer " + token}, files=campos, timeout=180)
    if r.status_code >= 400:
        raise RuntimeError("Cloudflare %d: %s" % (r.status_code, r.text[:300]))
    if r.headers.get("content-type", "").startswith("image/"):
        return r.content
    j = r.json()
    return base64.b64decode((j.get("result") or {}).get("image") or j.get("image"))


def editar_gemini(png, seed):
    """Plan B (cupo de Cloudflare agotado): edición de imagen con Gemini."""
    claves = [os.environ.get(k, "").strip() for k in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3",
                                                      "GEMINI_API_KEY_ESTUDIO", "GEMINI_API_KEY_ESTUDIO_2", "GEMINI_API_KEY_ESTUDIO_3")]
    ultimo = ""
    for modelo in ("gemini-3.1-flash-image", "gemini-3-pro-image-preview", "gemini-2.5-flash-image", "gemini-2.5-flash-image-preview"):
        for k in [c for c in claves if c]:
            body = {"contents": [{"parts": [{"inline_data": {"mime_type": "image/png", "data": base64.b64encode(png).decode()}},
                                            {"text": PROMPT + " (variation %d)" % seed}]}],
                    "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]}}
            r = requests.post("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % modelo,
                              headers={"x-goog-api-key": k}, json=body, timeout=180)
            if r.status_code != 200:
                ultimo = "%s %d %s" % (modelo, r.status_code, r.text[:200])
                print("  ", ultimo.replace("\n", " ")[:260])
                if r.status_code == 404:
                    break
                continue
            for c in r.json().get("candidates", []):
                for prt in (c.get("content") or {}).get("parts", []):
                    d = prt.get("inline_data") or prt.get("inlineData")
                    if d and d.get("data"):
                        print("modelo", modelo)
                        return base64.b64decode(d["data"])
            ultimo = "%s sin imagen: %s" % (modelo, str(r.json())[:300])
    raise RuntimeError(ultimo)


def main():
    os.makedirs(CARP, exist_ok=True)
    for nom in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3", "GEMINI_API_KEY_ESTUDIO", "GEMINI_API_KEY_ESTUDIO_2", "GEMINI_API_KEY_ESTUDIO_3"):
        v = os.environ.get(nom, "").strip()
        if not v:
            print("CLAVE", nom, "vacía"); continue
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1", headers={"x-goog-api-key": v}, timeout=30)
        print("CLAVE", nom, r.status_code, "largo", len(v))
    try:
        k = os.environ.get("GEMINI_API_KEY", "")
        ms = requests.get("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": k}, timeout=30).json()
        print("MODELOS DE IMAGEN:", [m["name"] for m in ms.get("models", []) if "image" in m["name"]])
    except Exception as e:
        print("lista:", e)
    entradas = {"caja": open(os.path.join(CARP, "entrada-caja.png"), "rb").read()}
    try:
        cara, info = C.referencia("Alejandro Vanoli", C.cfg())
        if cara:
            entradas["commons"] = cara
            open(os.path.join(CARP, "entrada-commons.png"), "wb").write(cara)
    except Exception as e:
        print("commons:", e)
    if os.environ.get("SOLO_CLAVES"):
        return
    for nombre, png in entradas.items():
        from PIL import Image
        w, h = Image.open(io.BytesIO(png)).size
        ancho, alto = (768, int(768 * h / w) // 16 * 16) if w >= h else (int(768 * w / h) // 16 * 16, 768)
        for seed in (7, 21, 42):
            try:
                try:
                    img = editar(png, ancho, alto, seed)
                except Exception as e:
                    print("cloudflare:", str(e)[:120])
                    img = editar_gemini(png, seed)
                open(os.path.join(CARP, "vanoli-%s-s%d.png" % (nombre, seed)), "wb").write(img)
                print("OK", nombre, seed)
            except Exception as e:
                print("FALLA", nombre, seed, str(e)[:300])


if __name__ == "__main__":
    main()
