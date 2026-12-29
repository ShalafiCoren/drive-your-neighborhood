# -*- coding: utf-8 -*-
"""La iglesia del barrio: fachada blanca con espadaña de curvas, reloj, rosetón ocre y cruz de hierro, al fondo de una plaza rosa con naranjos."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from obra import *  # noqa: E402,F403

baja()
A = pedido()
p = Pieza("iglesia_loreto", (837.0, -650.0), suelo=(816.0, -668.0))
f = next(c for c in p.f["caras"] if c["nombre"].startswith("fachada"))
f["piezas"] = [q for q in f["piezas"] if not str(q.get("tipo")).startswith("disco")]
o = Obra(p)
M, L, Q, G, C = p.casas, p.lejos, p.calado, p.piso, p.f["colores"]
o.todo(sueltos_sin=("altavoz", "verja"))

# ---------------------------------------------------------------- el rosetón: borde en relieve y el disco oscuro del centro
F = Plano(*f["linea"])
flor = Polygon(next(q["puntos"] for q in f["piezas"] if q["que"] == "pared_recortada" and q["color"] == "ocre" and len(q["puntos"]) > 12))
F.figura(M, flor.difference(flor.buffer(-.09)), -.05, tono(C["ocre"], 1.08), ENLUCIDO)
F.canto(M, flor, -.05, 0., tono(C["ocre"], .8), ENLUCIDO, False)
F.canto(M, flor.buffer(-.09), -.05, -.01, tono(C["ocre"], .7), ENLUCIDO, True)
for r, d, c in ((.53, -.03, tono(C["ocre"], .75)), (.47, -.036, C["oscuro"]), (.30, -.042, "#57504a")):
    F.figura(M, Point(6.25, 7.26).buffer(r, 8), d, c, ENLUCIDO)
F.figura(L, flor, -.05, C["ocre"], ENLUCIDO)
F.figura(L, Point(6.25, 7.26).buffer(.49, 3), -.09, C["oscuro"], ENLUCIDO)
F.figura(L, Point(6.25, 9.68).buffer(.49, 3), -.05, C["esfera"], ENLUCIDO)
F.figura(L, box(5.5, 11.2, 7.0, 13.1), -.05, C["ocre"], ENLUCIDO)
F.figura(L, box(5.74, 11.33, 6.76, 12.74), -.09, C["cielo"], ENLUCIDO)
F.panel(L, [4.1, 8.4], [0, 4.5], -.62, C["piedra"], ENLUCIDO)
F.panel(L, [4.7, 7.8], [0, 3.92], -.66, C["puerta"], ENLUCIDO)
for a, b in (((829.09 - .7 * F.t[0], -656.98 - .7 * F.t[1], 15.44), (829.09 + .7 * F.t[0], -656.98 + .7 * F.t[1], 15.44)), ((829.09, -656.98, 14.5), (829.09, -656.98, 16.22))):
    L.barra(a, b, .035, C["hierro"], HIERRO, 3, tapas=False)
# un cuarterón y un herraje en cruz en cada hoja de la puerta
for x in (5.75, 6.75):
    F.panel(M, [x - .05, x + .05], [1.75, 2.65], -.13, C["hierro"], HIERRO)
    F.panel(M, [x - .3, x + .3], [2.2, 2.3], -.134, C["hierro"], HIERRO)

# ---------------------------------------------------------------- la verja de la entrada: barrotes con punta, dos postes gordos, chapa abajo
v = next(q for q in p.f["sueltos"] if q["que"] == "verja")
for i, (a, b) in enumerate(zip(v["postes"][:-1], v["postes"][1:])):
    P = Plano(a, b)
    P.reja(Q, [0, P.L], [.45, 2.5], 0., C["hierro"], 1)
    for d, s_ in ((-.012, 1), (.012, -1)):
        cara(M, [P.p(0, .06, d), P.p(P.L, .06, d), P.p(P.L, .46, d), P.p(0, .46, d)], P.n3 * s_, C["hierro"], HIERRO)
for i, q in enumerate(v["postes"]):
    r = .10 if i in (1, 3) else .04
    M.caja((*q, 1.25), F.t3 * r, -F.n3 * r, (0, 0, 1.45 if r > .05 else 1.3), C["hierro"], HIERRO, (5,))
    if r > .05:
        M.torno(q, [(.10, 2.70), (.13, 2.74), (.10, 2.85), (.02, 2.92)], C["hierro"], HIERRO, 8, tapa1=C["hierro"])

# ---------------------------------------------------------------- el suelo: la plaza rosa, sus jardineras y el atrio a paños
def llano(P, z, col, mat=ACERA, sem=7, ex=0):
    P = np.array(antihorario(P))
    G.poli([(*q, z) for q in P], col, mat, (0, 0, 1), uv=P, sem=sem, ex=ex)
for s in p.f["suelo"]:
    if s["que"] == "plaza":
        llano(s["poligono"], -.60, C["rosa"])
    elif s["que"] == "jardinera":
        llano(s["poligono"], -.54, C["tierra"], TIERRA, 0)
        k = Polygon(s["poligono"])
        for q in poligonos(k.buffer(.12, join_style=2).difference(k)):
            for d, z, u in (((0, 0, 1), -.50, 0),):
                M.poli([(*w, z) for w in anillo(q.exterior)], C["bordillo"], HORMIGON, d, huecos=[[(*w, z) for w in anillo(r)] for r in q.interiors])
        e = anillo(k.buffer(.12, join_style=2).exterior)
        for a, b in zip(e, e[1:] + e[:1]):
            P = Plano(a, b)
            P = P if (P.a + P.t * P.L / 2 - P.n * .3) @ [1, 0] is None or Polygon(e).contains(Point(*(P.a + P.t * P.L / 2 - P.n * .05))) else Plano(b, a)
            P.panel(M, [0, P.L], [-.70, -.50], 0., C["bordillo"], HORMIGON)
    elif s["que"] == "atrio":
        g = Polygon(s["poligono"]).buffer(0)
        d = F.n                                                             # paños de 3,5 m, claros y rosados, a escuadra con la fachada
        c0 = np.array(f["linea"][0])
        for i in range(-3, 14):
            for j in range(-6, 14):
                q = [c0 + F.t * (3.5 * (i + a)) + d * (3.5 * (j + b)) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
                for k in poligonos(Polygon(q).intersection(g), .05):
                    llano(anillo(k.exterior), .045, C["atrio_claro"] if (i + j) % 2 else C["atrio_rosa"])
p.meta["sin_tapia"] = ["3974902XG9837F"]
p.guarda(sombra="rapido" not in A)
if "foto" in A:
    fotos_de_la_ficha(p, (1,))
    p.foto(os.path.join(SITIOS, "mirar", "iglesia_loreto_f.jpg"), (799.5, -682.9), 48.5, 8, 48, 1.7, tam=(1067, 800))
