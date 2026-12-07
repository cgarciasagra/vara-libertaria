"""
FOTOS QUE FALTAN · el sistema te avisa qué fotos le sumarían más
================================================================
Cruza tres cosas:
  1. Quién aparece en las noticias calientes (radar) de los últimos 14 días.
  2. Qué fotos ya hay en fotos/ (y de qué gestos: contento, enojado, pensativo, sorprendido, hablando).
  3. Lo que la IA pidió al escribir los guiones ("foto_que_falta").
Con eso arma una lista priorizada en un Issue fijo "📸 Fotos que necesito" (te llega mail cuando aparece
alguien urgente) y en el panel.

Uso:  python -m vl.fotos informe      (rápido, sin recortar: corre después de cada radar)
      python -m vl.fotos preparar     (recorta las fotos nuevas y actualiza el informe)
"""
import os, re, sys, json, datetime
from .comun import RAIZ, NOTICIAS, leer_estado, guardar_estado, leer_json, ahora, iso, desde_iso, norm, log

FOTOS = os.path.join(RAIZ, "fotos")
EXT = (".jpg", ".jpeg", ".png", ".webp")
TITULO_ISSUE = "📸 Fotos que necesito"

# persona: (clave en el nombre de archivo, [cómo aparece en los titulares])
PERSONAS = {
    "Javier Milei": ("javier-milei", [r"\bmilei\b(?! karina)", r"\bjavier milei\b"]),
    "Karina Milei": ("karina-milei", [r"\bkarina\b"]),
    "Luis Caputo": ("caputo", [r"\bcaputo\b", r"\btoto\b"]),
    "Patricia Bullrich": ("bullrich", [r"\bbullrich\b"]),
    "Victoria Villarruel": ("villarruel", [r"\bvillarruel\b"]),
    "Manuel Adorni": ("adorni", [r"\badorni\b"]),
    "Federico Sturzenegger": ("sturzenegger", [r"\bsturzenegger\b"]),
    "Guillermo Francos": ("francos", [r"\bfrancos\b"]),
    "Sandra Pettovello": ("pettovello", [r"\bpettovello\b"]),
    "Diego Santilli": ("santilli", [r"\bsantilli\b"]),
    "Pablo Quirno": ("quirno", [r"\bquirno\b"]),
    "Alejandra Monteoliva": ("monteoliva", [r"\bmonteoliva\b"]),
    "Carlos Presti": ("presti", [r"\bpresti\b"]),
    "Mario Lugones": ("lugones", [r"\blugones\b"]),
    "Luis Petri": ("petri", [r"\bpetri\b"]),
    "Martín Menem": ("martin-menem", [r"\bmart[ií]n menem\b"]),
    "Mariano Cúneo Libarona": ("cuneo-libarona", [r"\bc[uú]neo libarona\b"]),
    "José Luis Espert": ("espert", [r"\bespert\b"]),
    "Horacio Marín": ("horacio-marin", [r"\bhoracio mar[ií]n\b"]),
    "Mauricio Macri": ("macri", [r"\bmacri\b"]),
    "Luis Juez": ("juez", [r"\bluis juez\b", r"\bjuez\b(?= (dijo|apunt|critic|respond|cruz))"]),
    "Cristina Kirchner": ("cristina-kirchner", [r"\bcristina\b", r"\bcfk\b", r"\bla ex ?presidenta\b"]),
    "Máximo Kirchner": ("maximo-kirchner", [r"\bm[aá]ximo kirchner\b"]),
    "Axel Kicillof": ("kicillof", [r"\bkicillof\b"]),
    "Sergio Massa": ("massa", [r"\bmassa\b"]),
    "Alberto Fernández": ("alberto-fernandez", [r"\balberto fern[aá]ndez\b"]),
    "Juan Grabois": ("grabois", [r"\bgrabois\b"]),
    "Hugo Moyano": ("hugo-moyano", [r"\bhugo moyano\b", r"(?<!pablo )\bmoyano\b"]),
    "Pablo Moyano": ("pablo-moyano", [r"\bpablo moyano\b"]),
    "Roberto Baradel": ("baradel", [r"\bbaradel\b"]),
    "José Mayans": ("mayans", [r"\bmayans\b"]),
    "Germán Martínez": ("german-martinez", [r"\bgerm[aá]n mart[ií]nez\b"]),
    "Jorge Taiana": ("taiana", [r"\btaiana\b"]),
    "Gildo Insfrán": ("insfran", [r"\binsfr[aá]n\b"]),
    "Ricardo Quintela": ("quintela", [r"\bquintela\b"]),
    "Myriam Bregman": ("bregman", [r"\bbregman\b"]),
    "Donald Trump": ("trump", [r"\btrump\b"]),
    "Alejandro Fantino": ("fantino", [r"\bfantino\b"]),
    "Eduardo Feinmann": ("feinmann", [r"\bfeinmann\b"]),
    "Jonatan Viale": ("viale", [r"\bjonatan viale\b", r"\bviale\b"]),
    "Pablo Rossi": ("pablo-rossi", [r"\bpablo rossi\b"]),
    "Pedro Sánchez": ("pedro-sanchez", [r"\bpedro s[aá]nchez\b"]),
    "Lázaro Báez": ("lazaro-baez", [r"\bl[aá]zaro b[aá]ez\b", r"\bb[aá]ez\b"]),
    "José López": ("jose-lopez", [r"\bjos[eé] l[oó]pez\b"]),
    "Amado Boudou": ("boudou", [r"\bboudou\b"]),
    "Julio De Vido": ("de-vido", [r"\bde vido\b"]),
    "Lula da Silva": ("lula", [r"\blula\b"]),
    "Nayib Bukele": ("bukele", [r"\bbukele\b"]),
    "Papa León XIV": ("papa-leon", [r"\bpapa\b", r"\ble[oó]n xiv\b"]),
    "Kristalina Georgieva (FMI)": ("georgieva", [r"\bgeorgieva\b"]),
}
LUGARES = {
    "Casa Rosada": ("casa-rosada", [r"\bcasa rosada\b"]),
    "Dirigentes de la CGT": ("cgt", [r"\bcgt\b"]),
    "Congreso (fachada o recinto)": ("congreso", [r"\bcongreso\b", r"\bdiputados\b", r"\bsenado\b"]),
    "Marcha / piquete": ("marcha", [r"\bmarcha\b", r"\bpiquete\b", r"\bparo\b", r"\bmovilizaci[oó]n\b"]),
    "Billetes / dólar": ("dolar", [r"\bd[oó]lar\b", r"\bbilletes?\b"]),
    "Supermercado / precios": ("supermercado", [r"\bprecios\b", r"\binflaci[oó]n\b", r"\bsupermercado\b"]),
}
GESTOS = {
    "contento / festejando": r"sonr|feliz|content|festej|brazos|pulgar|bravo|riendo|risa|guin|aplaud|saluda|\bv\b|victoria",
    "enojado / serio": r"enoj|serio|seria|decepcion|callar|frunc|asco|bronca|diciendo-no|furios|comisura",
    "pensativo / preocupado": r"pensativ|preocup|dedos|manos-entrel|duda|llor|triste",
    "sorprendido": r"sorprend|asombr|boca-abierta|shock",
    "hablando / señalando": r"diserta|discurso|senal|explic|habl|oratoria|arenga|microfono|estrado|marcando|levantando",
}


def _archivos():
    if not os.path.isdir(FOTOS):
        return []
    return [re.sub(r"[^a-z0-9]+", "-", norm(os.path.splitext(f)[0])).strip("-")
            for f in os.listdir(FOTOS) if f.lower().endswith(EXT)]


def _de(clave, archivos):
    partes = clave.split("-")
    return [a for a in archivos if all(p in a.split("-") for p in partes)
            and not (clave == "javier-milei" and "karina" in a)]


def registrar_menciones(est, items):
    """Guarda quién aparece en las noticias del radar (cada noticia cuenta una vez)."""
    dem = est.setdefault("fotos_demanda", {})
    hoy = ahora().strftime("%Y-%m-%d")
    for it in items[:40]:
        txt = norm(" ".join([it.get("titulo", "")] + it.get("otros_titulos", [])[:5]))
        nid = str(it.get("id") or it.get("titulo", ""))[:60]
        for nombre, (clave, pats) in list(PERSONAS.items()) + list(LUGARES.items()):
            if any(re.search(norm(p), txt) for p in pats):
                d = dem.setdefault(nombre, {})
                if nid not in d:
                    d[nid] = hoy
    corte = (ahora() - datetime.timedelta(days=14)).strftime("%Y-%m-%d")
    for nombre in list(dem):
        dem[nombre] = {k: v for k, v in dem[nombre].items() if v >= corte}
        if not dem[nombre]:
            dem.pop(nombre)


def registrar_pedido(est, texto):
    """La IA, al escribir un guion, dice qué foto le hubiera servido y no estaba."""
    texto = (texto or "").strip()
    if not texto or len(texto) > 80:
        return
    p = est.setdefault("fotos_pedidas", {})
    k = norm(texto)
    p[k] = {"texto": texto, "n": p.get(k, {}).get("n", 0) + 1, "ultima": iso()}
    if len(p) > 60:
        for k2 in sorted(p, key=lambda x: p[x]["ultima"])[:len(p) - 60]:
            p.pop(k2)


def informe(est):
    archivos = _archivos()
    dem = est.get("fotos_demanda", {})
    filas = []
    for nombre, (clave, _) in list(PERSONAS.items()) + list(LUGARES.items()):
        n_men = len(dem.get(nombre, {}))
        es_persona = nombre in PERSONAS
        fotos = _de(clave, archivos) if es_persona else [a for a in archivos if a.startswith(clave)]
        gestos_ok = {g for g, pat in GESTOS.items() if any(re.search(pat, f) for f in fotos)} if es_persona else set()
        faltan = [g for g in GESTOS if g not in gestos_ok] if es_persona else []
        if not fotos and n_men >= 2:
            nivel = "urgente"
        elif es_persona and fotos and n_men >= 3 and len(faltan) >= 2:
            nivel = "sumaria"
        elif not fotos and n_men == 1:
            nivel = "pronto"
        else:
            continue
        filas.append({"nombre": nombre, "clave": clave, "menciones": n_men, "fotos": len(fotos),
                      "faltan": faltan[:3], "nivel": nivel, "persona": es_persona})
    orden = {"urgente": 0, "sumaria": 1, "pronto": 2}
    filas.sort(key=lambda f: (orden[f["nivel"]], -f["menciones"]))
    pedidos = sorted(est.get("fotos_pedidas", {}).values(), key=lambda x: -x["n"])[:8]
    est["fotos_informe"] = {"actualizado": iso(), "total_fotos": len(archivos), "filas": filas[:25],
                            "pedidos": pedidos}
    return est["fotos_informe"]


def _cuerpo(inf):
    sug = lambda f: ("%s-%s.jpg" % (f["clave"], f["faltan"][0].split(" /")[0].replace(" ", "-"))) if f["faltan"] \
        else "%s.jpg" % f["clave"]
    L = ["Lista armada sola con las noticias de los últimos 14 días. Se actualiza después de cada radar.",
         "**Cómo pasarlas:** subilas a la carpeta [fotos](../tree/main/fotos) (Add file → Upload files) o mandáselas a Claude.",
         "Fotos nítidas, de la cintura para arriba, con buena luz. Nombre = quién + gesto (ej. `karina-milei-riendo.jpg`).", ""]
    tit = {"urgente": "🔴 Urgente: salen seguido en las noticias y no hay ninguna foto",
           "sumaria": "🟡 Sumaría variedad de gestos (salen mucho y hay pocos gestos)",
           "pronto": "⚪ Por si acaso: aparecieron una vez"}
    for nivel in ("urgente", "sumaria", "pronto"):
        fs = [f for f in inf["filas"] if f["nivel"] == nivel]
        if not fs:
            continue
        L.append("### " + tit[nivel])
        for f in fs:
            extra = (" · faltan gestos: " + ", ".join(f["faltan"])) if f["faltan"] and f["fotos"] else \
                    (" · ideal 3 gestos: contento, enojado y hablando" if f["persona"] else "")
            L.append("- **%s** — %d %s · %d %s%s · nombre sugerido: `%s`" % (f["nombre"], f["menciones"], "noticia" if f["menciones"] == 1 else "noticias",
                     f["fotos"], "foto" if f["fotos"] == 1 else "fotos", extra, sug(f)))
        L.append("")
    if inf["pedidos"]:
        L.append("### 🤖 Fotos que la IA hubiera usado y no encontró")
        L += ["- %s (%d %s)" % (p["texto"], p["n"], "vez" if p["n"] == 1 else "veces") for p in inf["pedidos"]]
        L.append("")
    L.append("_Hoy hay %d fotos en el sistema._" % inf["total_fotos"])
    return "\n".join(L)


def publicar_informe(est):
    from . import github
    inf = informe(est)
    if not github.activo():
        log(_cuerpo(inf)); return
    cuerpo = _cuerpo(inf)
    abiertos = github._req("GET", "/repos/%s/issues?state=open&labels=fotos&per_page=20" % github.repo())
    num = next((i["number"] for i in abiertos if i["title"] == TITULO_ISSUE), None)
    if num is None:
        try:
            github._req("POST", "/repos/%s/labels" % github.repo(), json={"name": "fotos", "color": "1d76db"})
        except Exception:
            pass
        duenio = github.repo().split("/")[0]
        r = github._req("POST", "/repos/%s/issues" % github.repo(),
                        json={"title": TITULO_ISSUE, "body": cuerpo + "\n\n---\n📩 @" + duenio, "labels": ["fotos"], "assignees": [duenio]})
        num = r["number"]
    else:
        github.editar(num, body=cuerpo + "\n\n---\n📩 @" + github.repo().split("/")[0])
    # mail solo cuando aparece alguien urgente nuevo (no todos los días)
    urg = sorted(f["nombre"] for f in inf["filas"] if f["nivel"] == "urgente")
    ya = set(est.get("fotos_avisados", []))
    nuevos = [u for u in urg if u not in ya]
    if nuevos:
        github.comentar(num, "📸 Nuevas fotos urgentes: **%s**. Con 2 o 3 fotos de cada uno los reels de esas noticias quedan mucho mejor." % ", ".join(nuevos))
    est["fotos_avisados"] = urg
    log("Informe de fotos: %d urgentes, %d para sumar variedad" % (len(urg), sum(1 for f in inf["filas"] if f["nivel"] == "sumaria")))


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else "informe"
    est = leer_estado()
    if arg == "preparar":
        from . import imagenes
        cat = imagenes.preparar()
        log("Catálogo de imágenes: %d (%d recortes)" % (len(cat), sum(1 for v in cat.values() if v["tipo"] == "recorte")))
    registrar_menciones(est, leer_json(NOTICIAS, {"items": []}).get("items", []))
    try:
        publicar_informe(est)
    except Exception as e:
        log("No pude actualizar el informe de fotos:", e)
    guardar_estado(est)


if __name__ == "__main__":
    main()
