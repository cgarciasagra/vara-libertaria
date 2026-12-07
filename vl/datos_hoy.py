"""
DATOS OFICIALES DEL DÍA · para rebatir con números reales, no inventados
=======================================================================
Trae de fuentes públicas y gratuitas los números que más se discuten y los compara con diciembre de 2023
(cuando asumió Milei). Así cada respuesta irónica puede decir "el dólar estaba X y hoy está Y" sin riesgo de
inventar: el verificador de guiones acepta estos números porque vienen de acá.

Fuentes: dolarapi.com (cotizaciones) y api.argentinadatos.com (inflación del INDEC y riesgo país).
Si alguna no responde, simplemente no se usa ese dato.
"""
import os, json, datetime
import requests
from .comun import DATOS, log, ahora

CACHE = os.path.join(DATOS, "datos_hoy.json")
H = {"User-Agent": "VaraLibertaria/1.0"}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def _get(url):
    r = requests.get(url, timeout=25, headers=H)
    r.raise_for_status()
    return r.json()


def _mes(fecha):
    d = datetime.date.fromisoformat(fecha[:10])
    return "%s de %d" % (MESES[d.month - 1], d.year)


def _fmt(x, dec=0):
    s = ("{:,.%df}" % dec).format(x)
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _cerca(serie, fecha):
    """Valor de la serie más cercano a una fecha (yyyy-mm-dd), sin pasarse."""
    previos = [p for p in serie if p.get("fecha", "")[:10] <= fecha]
    return previos[-1] if previos else None


def juntar():
    out = []
    try:
        for d in _get("https://dolarapi.com/v1/dolares"):
            if d.get("casa") in ("oficial", "blue", "bolsa") and d.get("venta"):
                nombre = {"oficial": "dólar oficial", "blue": "dólar blue", "bolsa": "dólar MEP"}[d["casa"]]
                out.append("%s hoy: $%s para la venta" % (nombre.capitalize(), _fmt(d["venta"])))
        try:
            b = _get("https://api.argentinadatos.com/v1/cotizaciones/dolares/blue")
            p = _cerca(b, "2023-12-09")
            if p:
                out.append("Dólar blue el 9 de diciembre de 2023, antes de que asumiera Milei: $%s" % _fmt(p["venta"]))
        except Exception:
            pass
    except Exception as e:
        log("Datos: dólar no disponible (%s)" % str(e)[:80])
    try:
        inf = _get("https://api.argentinadatos.com/v1/finanzas/indices/inflacion")
        if inf:
            u = inf[-1]
            out.append("Inflación mensual de %s (INDEC): %s%%" % (_mes(u["fecha"]), _fmt(u["valor"], 1)))
            d23 = [p for p in inf if p["fecha"][:7] == "2023-12"]
            if d23:
                out.append("Inflación mensual de diciembre de 2023 (INDEC), el mes que asumió Milei: %s%%" % _fmt(d23[0]["valor"], 1))
            ult12 = inf[-12:]
            if len(ult12) == 12:
                acum = 1.0
                for p in ult12:
                    acum *= 1 + p["valor"] / 100
                out.append("Inflación acumulada de los últimos 12 meses (de %s a %s, INDEC): %s%%"
                           % (_mes(ult12[0]["fecha"]), _mes(u["fecha"]), _fmt((acum - 1) * 100, 1)))
    except Exception as e:
        log("Datos: inflación no disponible (%s)" % str(e)[:80])
    try:
        rp = _get("https://api.argentinadatos.com/v1/finanzas/indices/riesgo-pais")
        if rp:
            out.append("Riesgo país hoy: %s puntos" % _fmt(rp[-1]["valor"]))
            p = _cerca(rp, "2023-12-09")
            if p:
                out.append("Riesgo país el 9 de diciembre de 2023, antes de que asumiera Milei: %s puntos" % _fmt(p["valor"]))
    except Exception as e:
        log("Datos: riesgo país no disponible (%s)" % str(e)[:80])
    return out


def lineas():
    """Datos del día (se buscan una vez cada 6 horas)."""
    try:
        j = json.load(open(CACHE, encoding="utf-8"))
        if (ahora() - datetime.datetime.fromisoformat(j["fecha"])).total_seconds() < 6 * 3600 and j["lineas"]:
            return j["lineas"]
    except Exception:
        pass
    out = juntar()
    if out:
        os.makedirs(DATOS, exist_ok=True)
        json.dump({"fecha": ahora().isoformat(), "lineas": out}, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


def texto():
    return " ".join(lineas())


if __name__ == "__main__":
    print("\n".join(juntar()))
