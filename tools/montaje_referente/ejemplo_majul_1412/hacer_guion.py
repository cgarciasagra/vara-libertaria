import json, sys
import os
AQUI = os.path.dirname(os.path.abspath(__file__))
R = ""          # rutas relativas a la raíz del repo (montar.py las resuelve)
T = R + "tomas_hd/"
voz = {}
src = open(os.path.join(AQUI, "voz_majul_1412.py"), encoding="utf-8").read()
ns = {}; exec(src.split("MODELOS =")[0].split("BLOQUES =", 1)[0] and ("BLOQUES =" + src.split("BLOQUES =", 1)[1].split("MODELOS =")[0]), ns)
voz = {n: t for n, _, t in ns["BLOQUES"]}
C = "tools/montaje_referente/ejemplo_majul_1412/cuadros/"
def P(desde, z0, z1, x0=0.5, x1=None, y0=0.45, y1=None, peso=1, gris=True):
    return dict(tipo="mov", src="hd" if desde >= 1001 else None, desde=desde, z0=z0, z1=z1, x0=x0, x1=x0 if x1 is None else x1, y0=y0, y1=y0 if y1 is None else y1, peso=peso, gris=gris)
def K(archivo, z0=1.0, z1=1.18, x0=0.5, x1=None, y0=0.4, y1=None, peso=1, gris=True, foto=False):
    return dict(tipo="foto" if foto else "toma", archivo=archivo, z0=z0, z1=z1, x0=x0, x1=x0 if x1 is None else x1, y0=y0, y1=y0 if y1 is None else y1, peso=peso, gris=gris)
G = [
 dict(tipo="majul", desde=883.05, hasta=891.9, rect=[0.338, 0.02, 0.322], ventana=True, fondo=905.0,
      texto="Quiero presentarte esto. Ya empezó la campaña de Axel presidente, ya empezaron los carteles con su candidatura, porque ni siquiera son frontales."),
 dict(tipo="vara", voz="v0", resaltar="CALLE", visual=[K(T + "kicillof__hablando-o561081.mp4", 1.25, 1.35, 0.36, 0.34, 0.42, peso=3), P(903.0, 2.2, 1.0, 0.5, 0.5, 0.5, peso=1.4)],
      placas=[dict(titulo="Axel Kicillof", cuerpo="Gobernador de la provincia de Buenos Aires desde el 10 de diciembre de 2019.", fuente="registro oficial de mandatos (Wikipedia)", desde=0.0, hasta=0.62, lado="izq")]),
 dict(tipo="vara", voz="v1", resaltar="SOLOS", visual=[P(907.0, 1.35, 1.35, 0.25, 0.75, 0.45, peso=2), P(915.0, 2.4, 2.0, 0.35, 0.4, 0.55, peso=2), K(T + "kicillof__serio-o400ab0.mp4", 1.15, 1.0, peso=2), P(930.0, 1.0, 1.9, 0.5, 0.5, 0.4, peso=1.2)],
      placas=[dict(titulo="Firma: Renacer Peronista", cuerpo="Los afiches \"Axel Presidente\" aparecieron en La Plata, el conurbano y la Ciudad. La Gobernación dice que no organizó ni financió la pegatina.", fuente="ANDigital, 14/12/2026", desde=0.22, hasta=0.54, lado="izq")],
      sellos=[dict(texto="SE PEGARON SOLOS", desde=0.84, hasta=1.0)]),
 dict(tipo="vara", voz="v2", resaltar="JEFA", visual=[P(918.0, 1.6, 1.6, 0.5, 0.5, 0.3, 0.7, peso=1), K(C + "cristina.png", 1.0, 1.06, 0.5, y0=0.5, peso=2, foto=True), K(C + "alberto.png", 1.0, 1.06, 0.5, y0=0.5, peso=1, foto=True), K(T + "kicillof__pensativo-ob97e5e.mp4", 1.0, 1.2, peso=1.2), K(C + "cristina_balcon.png", 1.06, 1.0, 0.5, y0=0.5, peso=1.2, foto=True)],
      sellos=[dict(texto="DÉJÀ VU", desde=0.3, hasta=0.5)]),
 dict(tipo="majul", desde=1030.7, hasta=1038.4, rect=[0.0, 0.02, 0.55], src="hd",
      texto="¿Estás viendo otro canal si me decís eso, no? Bueno, pero si tienen, se propone una alternativa. A ver qué dijo Carli Bianco."),
 dict(tipo="vara", voz="v3", resaltar="IGNORANTE", visual=[P(1040.0, 2.0, 2.1, 0.66, 0.66, 0.46, 0.46, peso=2), P(1048.0, 2.1, 2.1, 0.70, 0.62, 0.48, peso=2), K(T + "javier-milei__sonriendo-o8408f2.mp4", 1.0, 1.15, gris=False, peso=1.2), P(1060.0, 2.2, 1.9, 0.66, 0.66, 0.48, 0.48, peso=2)],
      placas=[dict(titulo="Carlos \"Carli\" Bianco", cuerpo="Ministro de Gobierno de la provincia de Buenos Aires. Uno de los funcionarios más cercanos a Kicillof.", fuente="LN+ e Infobae, 14/12/2026", desde=0.0, hasta=0.27, lado="izq")],
      sellos=[dict(texto="¿EN SERIO?", desde=0.55, hasta=0.72)]),
 dict(tipo="majul", desde=1071.2, hasta=1078.65, rect=[0.14, 0.0, 0.72], src="hd",
      texto="Perdón. La provincia de Buenos Aires está detonada y es un baño de sangre. No importa quién lo diga, de izquierda o derecha, todos los días pasan cosas."),
 dict(tipo="vara", voz="v4", visual=[dict(tipo="negro")],
      placas=[dict(titulo="Esta semana en el conurbano", cuerpo="Monte Chingolo: asesinan a una jubilada de 81 años en su casa. José C. Paz: balean a un chico para robarle la bicicleta. González Catán: asesinan a un vecino.", fuente="Gustavo Carabajal en LN+, 14/12/2026", desde=0.0, hasta=1.0)]),
 dict(tipo="vara", voz="v5", resaltar="DECRETO", visual=[P(1156.0, 1.5, 1.7, 0.36, 0.38, 0.42, 0.40, peso=2), P(1172.0, 1.8, 1.8, 0.38, 0.6, 0.40, peso=1.3), P(1188.0, 2.4, 2.8, 0.5, 0.5, 0.36, peso=1)],
      placas=[dict(titulo="La propuesta de Bianco", cuerpo="Llevar el salario mínimo a $500.000 por decreto.", fuente="Carlos Bianco en Gelatina; Milei le respondió el 8/12", desde=0.12, hasta=0.42, lado="izq")],
      sellos=[dict(texto="¿POR DECRETO?", desde=0.62, hasta=0.8)]),
 dict(tipo="majul", desde=1203.9, hasta=1215.22, planos=[[1206.44, [0.14, 0.0, 0.72]], [1215.22, [0.0, 0.02, 0.55]]], src="hd",
      texto="O sea, ahora dijo: primero, salario por decreto. Dijo: no, no, mínimamente. Y yo supongo que la gente le va a decir: dale. No lo quiero, Axel presidente; te quiero a vos, Carli Bianco."),
 dict(tipo="vara", voz="v6", resaltar="FINLANDIA", visual=[K(T + "javier-milei__sonriendo-ob6fe8e.mp4", 1.0, 1.2, gris=False, peso=2), K(T + "javier-milei__hablando-oa57948.mp4", 1.3, 1.3, 0.66, 0.64, 0.4, gris=False, peso=2)],
      placas=[dict(titulo="Papá Noel no existe", cuerpo="El salario sube cuando hay más producción y más productividad, no por decreto.", fuente="Damián Di Pace en LN+, 14/12/2026", desde=0.53, hasta=0.9, lado="der")]),
 dict(tipo="vara", voz="v7", resaltar="CANDIDATO", visual=[K(T + "kicillof__hablando-o6fbc6a.mp4", 1.0, 1.2, 0.55, peso=1), P(925.0, 1.0, 1.6, 0.5, 0.5, 0.5, peso=1), K(T + "javier-milei__riendo-o93d87e.mp4", 1.3, 1.0, gris=False, peso=1)],
      sellos=[dict(texto="NO ES CANDIDATO (?)", desde=0.05, hasta=0.35)]),
]
for b in G:
    if b["tipo"] == "vara":
        b["texto"] = voz[b["voz"]]
json.dump(G, open(os.path.join(AQUI, "guion.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(G), "bloques")
