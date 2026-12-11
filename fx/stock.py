# -*- coding: utf-8 -*-
"""
STOCK DE CARAS · muchas fotos libres de cada político, aprobadas a mano por el dueño, para no repetir
====================================================================================================
11/12 (dueño): "usás siempre las mismas imágenes de Milei". Había 9 fotos propias de Milei y 2 videos. Ahora:
  1. BAJAR (gratis, sin IA): fotos con licencia libre de Wikimedia Commons (muchas son de Casa Rosada, CC BY 2.5 AR)
     de cada persona de la LISTA, a stock/revisar/<clave>/. Créditos en stock/creditos.json.
  2. El dueño las revisa en su PC y BORRA las que no le gustan o no son esa persona.
  3. APLICAR: las que quedaron (stock/aprobadas.json) pasan a fotos/ con su gesto en el nombre
     (la IA mira cada una y elige el gesto: así la portada sigue eligiendo "sonriendo" para los nuestros y "enojado"
     para el rival), y su crédito queda en fotos/creditos.json. Las borradas nunca vuelven.
Regla 1 del dueño: las personas, siempre con foto real (Commons o cuadro de su propio video). Nunca imagen generada.

Uso:  python -m fx.stock bajar      (solo las personas que todavía no tienen tanda para revisar ni revisada)
      python -m fx.stock aplicar    (lee stock/aprobadas.json)
"""
import os, re, sys, json, time, base64
from io import BytesIO
from vl.comun import RAIZ, norm, log, cfg

BASE = os.path.join(RAIZ, "stock")
REVISAR = os.path.join(BASE, "revisar")
CREDITOS = os.path.join(BASE, "creditos.json")
LISTA_OK = os.path.join(BASE, "aprobadas.json")
DESCARTADAS = os.path.join(BASE, "descartadas.json")
REVISADOS = os.path.join(BASE, "revisados.json")
FOTOS = os.path.join(RAIZ, "fotos")
CRED_FOTOS = os.path.join(FOTOS, "creditos.json")

# clave (la misma de vl/fotos.py → PERSONAS) : (búsqueda en Commons, cuántas candidatas)
LISTA = {
    "javier-milei": ("Javier Milei", 45),
    "kicillof": ("Axel Kicillof", 18),
    "cristina-kirchner": ("Cristina Fernández de Kirchner", 18),
    "caputo": ("Luis Caputo", 12),
    "bullrich": ("Patricia Bullrich", 12),
    "adorni": ("Manuel Adorni", 12),
    "villarruel": ("Victoria Villarruel", 12),
    "karina-milei": ("Karina Milei", 10),
    "massa": ("Sergio Massa", 10),
    "macri": ("Mauricio Macri", 10),
    "alberto-fernandez": ("Alberto Fernández", 10),
    "grabois": ("Juan Grabois", 8),
    "maximo-kirchner": ("Máximo Kirchner", 8),
    "sturzenegger": ("Federico Sturzenegger", 8),
    "pettovello": ("Sandra Pettovello", 10),
}
GESTOS = ["sonriendo", "festejando", "saludando", "hablando", "serio", "enojado", "pensativo", "sorprendido", "senalando", "arenga"]


def _leer(ruta, defecto):
    try:
        return json.load(open(ruta, encoding="utf-8"))
    except Exception:
        return defecto


def _guardar(ruta, d):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    json.dump(d, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _fotos(carpeta):
    try:
        return sorted(f for f in os.listdir(carpeta) if f.lower().endswith((".jpg", ".jpeg", ".png")))
    except FileNotFoundError:
        return []


def _commons(nombre, n, vistas):
    """Hasta n fotos libres de Commons de ESA persona (el apellido tiene que estar en el título del archivo)."""
    import requests
    from vl import bancos
    ap = norm(nombre).split()[-1]
    out, cont = [], None
    for _ in range(6):
        params = {"action": "query", "generator": "search", "gsrsearch": '"%s" filetype:bitmap' % nombre, "gsrnamespace": 6,
                  "gsrlimit": 50, "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1400, "format": "json"}
        if cont:
            params.update(cont)
        j = requests.get("https://commons.wikimedia.org/w/api.php", params=params, headers=bancos.UA, timeout=40).json()
        for p in sorted((j.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 999)):
            ii = (p.get("imageinfo") or [{}])[0]
            meta = ii.get("extmetadata") or {}
            lic = bancos._limpiar((meta.get("LicenseShortName") or {}).get("value", ""), 40)
            titulo = p.get("title", "")
            desc = bancos._limpiar((meta.get("ImageDescription") or {}).get("value", ""), 400)
            url = ii.get("thumburl") or ii.get("url")
            if not url or url in vistas or not bancos.LICENCIAS_OK.match(lic):
                continue
            if bancos.EVITAR.search(titulo) or bancos.SENSIBLE.search(titulo + " " + desc) or ap not in norm(titulo):
                continue
            if min(ii.get("width", 0), ii.get("height", 0)) < 800:
                continue
            autor = bancos._limpiar((meta.get("Artist") or {}).get("value", ""), 40) or "autor desconocido"
            out.append({"url": url, "pagina": ii.get("descriptionurl"), "credito": "Foto: %s · Wikimedia Commons (%s)" % (autor, lic)})
            if len(out) >= n:
                return out
        cont = j.get("continue")
        if not cont:
            break
    return out


def bajar():
    import requests
    from PIL import Image
    from vl import bancos
    cred = _leer(CREDITOS, {})
    vistas = {v.get("url") for v in cred.values()} | set(_leer(DESCARTADAS, []))
    revisados = set(_leer(REVISADOS, []))
    total = 0
    for clave, (nombre, n) in LISTA.items():
        if clave in revisados or _fotos(os.path.join(REVISAR, clave)):
            continue
        try:
            cands = _commons(nombre, n, vistas)
        except Exception as e:
            log("Stock: Commons no respondió para %s (%s)" % (nombre, str(e)[:80])); continue
        k = 0
        for c in cands:
            try:
                r = requests.get(c["url"], headers=bancos.UA, timeout=60)
                r.raise_for_status()
                im = Image.open(BytesIO(r.content)).convert("RGB")
            except Exception:
                continue
            im.thumbnail((1400, 1400))
            k += 1
            f = "%s-%02d.jpg" % (clave, k)
            os.makedirs(os.path.join(REVISAR, clave), exist_ok=True)
            im.save(os.path.join(REVISAR, clave, f), quality=88)
            cred[f] = {"clave": clave, "credito": c["credito"], "pagina": c["pagina"], "url": c["url"]}
            vistas.add(c["url"])
        total += k
        log("Stock: %s → %d foto(s) para revisar" % (nombre, k))
    _guardar(CREDITOS, cred)
    log("Stock: %d fotos nuevas en stock/revisar/ (el dueño borra las que no sirven)" % total)


def _gesto(ruta, c, reintento=True):
    """Una palabra con el gesto de la cara (para que el sistema elija bien: 'sonriendo' para los nuestros, 'enojado' para el rival).
    11/12: el proyecto del estudio tiene tope de pedidos POR MINUTO. Antes, al primer "sin cupo" la clave quedaba marcada como
    agotada para toda la corrida y 42 fotos quedaron sin gesto. Ahora se espera un minuto y se reintenta una vez."""
    try:
        from fx import ia
        from PIL import Image
        im = Image.open(ruta).convert("RGB"); im.thumbnail((640, 640))
        buf = BytesIO(); im.save(buf, "JPEG", quality=80)
        # con la clave del estudio (proyecto aparte): clasificar fotos no le saca cupo a los guiones
        txt, _ = ia.llamar(c, [{"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}},
                               {"text": "Elegí UNA palabra para el gesto principal de la persona de esta foto, de esta lista: %s. "
                                        "Respondé solo la palabra." % ", ".join(GESTOS)}],
                           tipo="rapido", temperatura=0.1, json_out=False, solo=ia.claves_estudio() or None)
        g = norm(txt or "").strip().split()[0] if (txt or "").strip() else ""
        return g if g in GESTOS else "hablando"
    except Exception as e:
        if reintento:
            from fx import ia
            time.sleep(60)
            ia._agotadas.clear()          # el tope es por minuto: pasado el minuto la clave vuelve a andar
            return _gesto(ruta, c, reintento=False)
        log("Stock: sin gesto para %s (%s)" % (os.path.basename(ruta), str(e)[:60]))
        return "foto"


def regestos(tope=60):
    """11/12: la primera carga dejó 42 fotos con 'foto' en vez del gesto (la IA no contestó: demasiados pedidos seguidos).
    Se vuelven a clasificar de a una, con pausa, y se renombran (el crédito se mueve con el nombre)."""
    c = cfg()
    cred = _leer(CRED_FOTOS, {})
    hechas = 0
    for f in sorted(os.listdir(FOTOS)) if os.path.isdir(FOTOS) else []:
        m = re.match(r"^(.+)-foto-c(\d\d)\.jpg$", f)
        if not m or hechas >= tope:
            continue
        g = _gesto(os.path.join(FOTOS, f), c)
        time.sleep(3)
        if g == "foto":
            continue
        clave, i = m.group(1), 1
        while any(os.path.exists(os.path.join(FOTOS, "%s-%s-c%02d%s" % (clave, g, i, e))) for e in (".jpg", ".png", ".jpeg")):
            i += 1
        nuevo = "%s-%s-c%02d" % (clave, g, i)
        os.replace(os.path.join(FOTOS, f), os.path.join(FOTOS, nuevo + ".jpg"))
        viejo = f[:-4]
        if viejo in cred:
            cred[nuevo] = cred.pop(viejo)
        hechas += 1
    _guardar(CRED_FOTOS, cred)
    if hechas:
        log("Stock: %d fotos sin gesto ya tienen su gesto en el nombre" % hechas)
    return hechas


def aplicar():
    regestos()
    ok = set(_leer(LISTA_OK, []))
    if not ok:
        log("Stock: no hay stock/aprobadas.json todavía"); return
    c = cfg()
    cred = _leer(CREDITOS, {})
    cred_fotos = _leer(CRED_FOTOS, {})
    descartadas = _leer(DESCARTADAS, [])
    revisados = set(_leer(REVISADOS, []))
    movidas = borradas = 0
    for clave in sorted(os.listdir(REVISAR)) if os.path.isdir(REVISAR) else []:
        for f in _fotos(os.path.join(REVISAR, clave)):
            src = os.path.join(REVISAR, clave, f)
            info = cred.pop(f, None) or {}
            if f in ok:
                g = _gesto(src, c)
                time.sleep(4)                      # sin ráfagas: el estudio tiene tope de pedidos por minuto
                i = 1
                while True:
                    nombre = "%s-%s-c%02d" % (clave, g, i)
                    if not any(os.path.exists(os.path.join(FOTOS, nombre + e)) for e in (".jpg", ".png", ".jpeg")):
                        break
                    i += 1
                os.replace(src, os.path.join(FOTOS, nombre + ".jpg"))
                cred_fotos[nombre] = info.get("credito", "")
                movidas += 1
            else:
                os.remove(src)
                if info.get("url"):
                    descartadas.append(info["url"])
                borradas += 1
        revisados.add(clave)
        try:
            os.rmdir(os.path.join(REVISAR, clave))
        except OSError:
            pass
    _guardar(CREDITOS, cred)
    _guardar(CRED_FOTOS, cred_fotos)
    _guardar(DESCARTADAS, sorted(set(descartadas)))
    _guardar(REVISADOS, sorted(revisados))
    os.remove(LISTA_OK)
    log("Stock: %d fotos aprobadas pasaron a fotos/, %d descartadas" % (movidas, borradas))


if __name__ == "__main__":
    {"bajar": bajar, "aplicar": aplicar}.get(sys.argv[1] if len(sys.argv) > 1 else "bajar", bajar)()
