# -*- coding: utf-8 -*-
"""
ETAPA 1 · el dueño eligió (respondió el mail "Elegí el tema" con un número). Se dispara con el comentario en el Issue.
Anota la elección en datos/temas/eleccion.json y le confirma. Es el único paso que destraba el resto del circuito
(Etapas 2 a 5): sin elección del dueño, nada se baja ni se arma.
"""
import datetime as dt, json, os, re, sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, RAIZ)
from vl import github  # noqa: E402


def main():
    ev = json.load(open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8"))
    issue, com = ev.get("issue", {}), ev.get("comment", {})
    if "temas" not in [l.get("name") for l in issue.get("labels", [])]:
        return
    if (com.get("user") or {}).get("type") == "Bot":
        return
    m = re.match(r"\s*#?\s*(\d{1,2})\b", com.get("body") or "")
    if not m:
        github.comentar(issue["number"], "No entendí el número. Respondé solo con el número del tema, por ejemplo: `3`.")
        return
    n = int(m.group(1))
    lista = None
    for f in sorted(os.listdir(os.path.join(RAIZ, "datos", "temas")), reverse=True):
        if f.startswith("ultima_lista"):
            d = json.load(open(os.path.join(RAIZ, "datos", "temas", f), encoding="utf-8"))
            if d.get("issue") == issue["number"]:
                lista = d
    if not lista:
        github.comentar(issue["number"], "No encuentro la lista de este mail (es vieja). Esperá la próxima lista.")
        return
    op = next((o for o in lista["opciones"] if int(o.get("n", -1)) == n), None)
    if not op:
        github.comentar(issue["number"], "No hay un tema %d en esta lista. Respondé con uno de los números de la tabla." % n)
        return
    json.dump({"elegido": op, "issue": issue["number"], "cuando": dt.datetime.now().isoformat(timespec="seconds")},
              open(os.path.join(RAIZ, "datos", "temas", "eleccion.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    github.comentar(issue["number"], "✅ Elegiste el **%d: %s** (protagonista: %s, %s).\n\nQueda anotado. Las etapas 2 a 5 (armado según la "
                    "hoja de ruta) están en construcción: todavía no se arma el video automáticamente." %
                    (n, op.get("tema"), op.get("protagonista"), op.get("tipo")))
    github.cerrar(issue["number"], ["temas", "elegido"])


if __name__ == "__main__":
    main()
