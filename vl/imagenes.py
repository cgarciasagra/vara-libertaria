# -*- coding: utf-8 -*-
"""
IMÁGENES · fotos propias que el sistema recorta y anima
======================================================
Subí fotos a la carpeta fotos/ del repositorio (con o sin fondo, da igual). Nombre = de qué es la foto:
  milei-sonriendo.jpg · milei-motosierra.png · kicillof-enojado.jpg · cristina-balcon.jpg · casa-rosada.jpg · billetes.jpg
- Personas y objetos: el sistema les SACA EL FONDO solo (rembg, gratis) y los usa como "stickers" animados
  que entran rebotando, se mueven con la voz y tiemblan en el remate.
- Paisajes y lugares (si al recortar no queda una figura clara): se usan de fondo completo con zoom lento.
- Los recortes se guardan en fotos/_recortes/ para no repetir el trabajo.
- La IA elige qué foto va en cada bloque según de qué habla. Una persona solo aparece cuando se habla de ella,
  y nunca junto a una frase entre comillas (no se le ponen palabras en la boca a nadie).
- El aprendizaje mide si los reels rinden más con imágenes o sin imágenes.
Usá fotos tuyas o que tengas derecho a usar: las de los diarios tienen derechos de autor y Meta castiga el contenido ajeno.
"""
import os, json, re, subprocess, sys, shutil
from .comun import RAIZ, MOTOR, log, norm

FOTOS = os.path.join(RAIZ, "fotos")
RECORTES = os.path.join(FOTOS, "_recortes")
INDICE = os.path.join(RECORTES, "indice.json")
EXT = (".jpg", ".jpeg", ".png", ".webp")


def _nombre(archivo):
    return re.sub(r"[^a-z0-9]+", "-", norm(os.path.splitext(os.path.basename(archivo))[0])).strip("-")


def _cobertura(img):
    """Qué parte de la imagen quedó con figura (0 a 1) después de recortar."""
    a = img.getchannel("A")
    h = a.histogram()
    return 1 - sum(h[:16]) / float(img.width * img.height)


def _rembg():
    try:
        from rembg import remove  # noqa
        return remove
    except ImportError:
        log("Instalando el recortador de fondos (una sola vez por tanda)…")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "rembg", "onnxruntime"], check=False)
        try:
            from rembg import remove
            return remove
        except ImportError:
            return None


def preparar():
    """Procesa las fotos nuevas. Devuelve el catálogo {nombre: {"archivo", "tipo"}}."""
    if not os.path.isdir(FOTOS):
        return {}
    from PIL import Image
    os.makedirs(RECORTES, exist_ok=True)
    indice = json.load(open(INDICE, encoding="utf-8")) if os.path.exists(INDICE) else {}
    archivos = [f for f in os.listdir(FOTOS) if f.lower().endswith(EXT)]
    vigentes = set()
    remove = None
    for f in archivos:
        nom = _nombre(f)
        vigentes.add(nom)
        ruta = os.path.join(FOTOS, f)
        firma = "%s:%d" % (f, os.path.getsize(ruta))
        if nom in indice and indice[nom].get("firma") == firma:
            continue
        img = Image.open(ruta)
        img.thumbnail((1400, 1400))
        tipo, salida = "fondo", ruta
        recorte = None
        if img.mode in ("RGBA", "LA") and _cobertura(img.convert("RGBA")) < 0.9:
            recorte = img.convert("RGBA")
        else:
            remove = remove or _rembg()
            if remove:
                try:
                    recorte = remove(img.convert("RGB"))
                except Exception as e:
                    log("No pude recortar %s: %s" % (f, e))
        if recorte is not None:
            cob = _cobertura(recorte)
            if 0.04 < cob < 0.85:
                bbox = recorte.getchannel("A").point(lambda x: 255 if x > 20 else 0).getbbox()
                if bbox:
                    recorte = recorte.crop(bbox)
                salida = os.path.join(RECORTES, nom + ".png")
                recorte.save(salida, optimize=True)
                tipo = "recorte"
        if tipo == "fondo":
            salida = os.path.join(RECORTES, nom + ".jpg")
            img.convert("RGB").save(salida, quality=88)
        indice[nom] = {"firma": firma, "tipo": tipo, "archivo": os.path.relpath(salida, RAIZ)}
        log("Imagen lista: %s (%s)" % (nom, tipo))
    for nom in list(indice):
        if nom not in vigentes:
            indice.pop(nom)
    json.dump(indice, open(INDICE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return indice


def catalogo():
    return json.load(open(INDICE, encoding="utf-8")) if os.path.exists(INDICE) else {}


def para_el_guion(cat):
    if not cat:
        return ""
    lin = ["IMÁGENES DISPONIBLES (opcional: agregá \"imagen\": \"<nombre>\" a los bloques donde sume; no hace falta en todos):"]
    lin += ["- %s (%s)" % (k, "figura recortada" if v["tipo"] == "recorte" else "fondo de pantalla completa") for k, v in sorted(cat.items())]
    lin.append("Una persona SOLO en bloques que hablan de esa persona. Nunca uses comillas en un bloque con la foto de una persona.")
    return "\n".join(lin)


def validar(g, cat):
    """Saca imágenes inexistentes o mal usadas."""
    for b in g.get("beats", []):
        im = b.get("imagen")
        if not im:
            continue
        im = _nombre(str(im))
        if im not in cat:
            b.pop("imagen", None); continue
        b["imagen"] = im
        texto = " ".join(str(b.get(k, "")) for k in ("voz", "pantalla", "titular"))
        if cat[im]["tipo"] == "recorte" and re.search(r"[\"“«]", texto):
            b.pop("imagen", None)


def copiar_al_motor(rid, g, cat):
    """Pone las imágenes elegidas al alcance del motor de video. Devuelve {nombre: ruta_relativa}."""
    out = {}
    d = os.path.join(MOTOR, "spec")
    os.makedirs(d, exist_ok=True)
    for b in g.get("beats", []):
        im = b.get("imagen")
        if im and im in cat and im not in out:
            src = os.path.join(RAIZ, cat[im]["archivo"])
            if os.path.exists(src):
                dst = "%s-%s%s" % (rid, im, os.path.splitext(src)[1])
                shutil.copy(src, os.path.join(d, dst))
                out[im] = "spec/" + dst
    return out


if __name__ == "__main__":
    print(json.dumps(preparar(), ensure_ascii=False, indent=1))
