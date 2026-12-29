# -*- coding: utf-8 -*-
"""El club de la esquina: casas blancas, bajas y largas, con ventanales de aluminio, marquesina de granito, pérgola y muro de piscina con reja."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from obra import *  # noqa: E402,F403

baja()
A = pedido()
p = Pieza("club_militar", (860.0, -992.0), suelo=(845.0, -990.0))
for k in p.f["caras"]:                                                    # los cuatro peldaños de la puerta, en vez de un bloque
    q = next((w for w in k.get("piezas") or [] if "pelda" in str(w.get("nota"))), None)
    if q:
        k["piezas"].remove(q)
        k["piezas"] += [{"que": "cuerpo", "x": [q["x"][0] + .3 * i, q["x"][1] - .3 * i], "d": [q["d"][0] + .3 * i, 0], "z": [0, .19 * (i + 1)], "color": q["color"]} for i in range(4)]
o = Obra(p)
M, L, Q, G, C = p.casas, p.lejos, p.calado, p.piso, p.f["colores"]
S = {q["que"]: q for q in p.f["sueltos"]}
o.todo(sueltos_sin=("portada", "talud de piedra", "pergola", "farola de globo", "farola de brazo", "bandera"), plantas_sin=("datilera",))

# canto blanco que vuela 10 cm en lo alto de cada cuerpo
for v in p.f["volumenes"]:
    if v["que"] == "prisma":
        P = antihorario(v["poligono"])
        z = v["z"][1]
        for i in range(len(P)):
            k = Plano(P[i], P[(i + 1) % len(P)])
            k.caja(M, [-.08, k.L + .08], [-.10, .02], [z - .25, z + .02], C["canto"], ENLUCIDO, ("fondo", "lados"))

# la portada: dos pilares y dintel de piedra rojiza, puerta de hierro
q = S["portada"]
g = min(o.muros, key=lambda m: LineString([m.a, m.b]).distance(Point(q["sitio"])))
c = np.array(q["sitio"]) + g.n * .25
P = Plano(c - g.t * q["ancho"] / 2, c + g.t * q["ancho"] / 2)
for x in ((0, .45), (q["ancho"] - .45, q["ancho"])):
    P.caja(M, x, [-.2, .5], [-.4, q["alto"] - .5], C["ladrillo"], PIEDRA, ("fondo", "suelo"))
P.caja(M, [-.1, q["ancho"] + .1], [-.28, .5], [q["alto"] - .5, q["alto"]], C["ladrillo"], PIEDRA, ("fondo",))
P.panel(M, [.45, q["ancho"] - .45], [0, q["alto"] - .5], .2, "#2a2d2f", HIERRO)
P.reja(Q, [.45, q["ancho"] - .45], [0, q["alto"] - .5], .1, C["reja"], 0)

# ojo de buey del cubo de arriba
v = next(k for k in p.f["volumenes"] if "piso de arriba" in str(k.get("nombre")))
g = max((m for m in o.muros if m.de is v), key=lambda m: m.n @ rumbo(300))
g.figura(M, Point(g.L / 2, 6.1).buffer(.62, 8).difference(Point(g.L / 2, 6.1).buffer(.46, 8)), -.04, C["aluminio"], LISO)
g.figura(M, Point(g.L / 2, 6.1).buffer(.47, 8), -.02, C["cristal"], CRISTAL)

# la pérgola: columnas gordas con capitel y vigas grises
q = S["pergola"]
t = np.array([*rumbo(q["rumbo"]), 0.])
n = np.array([t[1], -t[0], 0.])
for i in range(5):
    for s in (-1, 1):
        k = np.array([*q["sitio"], 0.]) + t * q["largo"] * (i / 4 - .5) + n * s * q["ancho"] * .42
        M.torno(k[:2], [(.26, -.4), (.26, .12), (.20, .16), (.19, q["alto"] - .75), (.27, q["alto"] - .62), (.27, q["alto"] - .52)], C["cal"], ENLUCIDO, 12)
for s in (-1, 1):
    M.caja(np.array([*q["sitio"], q["alto"] - .40]) + n * s * q["ancho"] * .42, t * (q["largo"] / 2 + .4), np.cross((0, 0, 1), t) * .09, np.array([0, 0, .12]), C["viga"], MADERA)
for i in range(15):
    k = np.array([*q["sitio"], q["alto"] - .18]) + t * q["largo"] * (i / 14 - .5)
    M.caja(k, n * (q["ancho"] / 2 + .35), np.cross((0, 0, 1), n) * .05, np.array([0, 0, .10]), C["viga"], MADERA)

# talud de piedra de la acera, mástil y farola de globo
q = S["talud de piedra"]
P = Plano(*q["linea"])
for s in (0,):
    M.poli([P.p(0, .02, 1.2), P.p(P.L, .02, 1.2), P.p(P.L, q["alto"], 2.8), P.p(0, q["alto"], 2.8)], C["pizarra"], MAMPUESTO, P.n3 + np.array([0, 0, 1.]))
q = S["bandera"]
M.barra((*q["sitio"], 4.3), (*q["sitio"], q["alto"] + 1), .04, "#e8eaea", LISO, 7)
o.bandera((*q["sitio"], q["alto"] + .9), ("#c1272d", "#f2c230", "#c1272d"))
for k in S["farola de globo"]["sitios"]:
    M.barra((*k, -.2), (*k, 3.4), .05, C["hierro_blanco"], HIERRO, 8)
    M.cupula(k, .24, 3.62, .24, "#f3f1e8", LISO, 12, 4)
    M.torno(k, [(.07, 3.36), (.20, 3.48), (.24, 3.62)], "#f3f1e8", LISO, 12)
p.meta["sin_tapia"] = ["3971902XG9837B", "3971903XG9837B"]
p.guarda(sombra="rapido" not in A)
if "foto" in A:
    fotos_de_la_ficha(p)
