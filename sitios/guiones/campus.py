# -*- coding: utf-8 -*-
"""El campus: tambor de cristal con su cúpula de chapa, brazos claros con ventanas y cuadros de color, y la nave de chapa con el rótulo rojo."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from obra import *  # noqa: E402,F403

baja()
A = pedido()
p = Pieza("campus", (45.0, -954.0), suelo=(45.24, -1012.0))
C, W = p.f["colores"], [45.24, -979.01]
o = Obra(p, salta={"tambor de cristal", "tejado del tambor", "nave de chapa", "marquesina de los coches"})
M, L, Q = p.casas, p.lejos, p.calado

# ---------------------------------------------------------------- el tambor: 16 caras de muro cortina
R, H = 7.44, 16.6
FAJAS = [(0., .45), (4.0, 4.4), (8.2, 8.6), (12.3, 12.7), (16.15, 16.6)]
an = [2 * math.pi * (i + .5) / 16 for i in range(16)]
E = [np.array([W[0] + R * math.cos(a), W[1] + R * math.sin(a)]) for a in an]
for i in range(16):
    P = Plano(E[i], E[(i + 1) % 16])
    P.panel(M, [0, P.L], [-.5, H], 0., C["perfil"], LISO)
    for (_, z0), (z1, _) in zip(FAJAS[:-1], FAJAS[1:]):                   # cristales de un metro escaso, cada uno en su marco
        nz, nx = max(1, int(round((z1 - z0) / .95))), 3
        for a in range(nx):
            for b in range(nz):
                x0, x1 = .05 + (P.L - .1) * a / nx + .025, .05 + (P.L - .1) * (a + 1) / nx - .025
                y0, y1 = z0 + (z1 - z0) * b / nz + .025, z0 + (z1 - z0) * (b + 1) / nz - .025
                P.panel(M, [x0, x1], [y0, y1], -.012, C["vidrio"], CRISTAL)
    for a, b in FAJAS[1:]:
        P.caja(M, [0, P.L], [-.05, .02], [a, b], C["blanco"], LISO, ("fondo", "lados"))
L.torno(W, [(R, -.5), (R, H)], C["vidrio"], CRISTAL, 16, duro=15)
for a, b in FAJAS[1:]:
    L.torno(W, [(R + .05, a), (R + .05, b)], C["blanco"], LISO, 16, duro=15)
# la cúpula rebajada: gajos planos de chapa, con sus nervios
perfil = [(7.95, 16.52), (7.95, 16.72), (7.4, 17.12), (5.6, 18.1), (3.4, 18.85), (1.2, 19.2)]
M.torno(W, perfil, C["cupula"], LISO, 16, duro=15)
M.torno(W, [(R, 16.55), (7.95, 16.52)], "#9a9e9c", LISO, 16, duro=15)
L.torno(W, [perfil[0], perfil[3], perfil[5]], C["cupula"], LISO, 16, duro=15)
for a in an:
    q = [np.array([W[0] + r * math.cos(a), W[1] + r * math.sin(a), z + .04]) for r, z in perfil[1:]]
    for u, v in zip(q[:-1], q[1:]):
        M.barra(u, v, .045, C["perfil"], LISO, 4, tapas=False)
M.torno(W, [(1.25, 19.1), (1.25, 19.65), (1.45, 19.7), (.9, 20.1), (.05, 20.3)], C["perfil"], LISO, 16, duro=25)
L.torno(W, [(1.25, 19.1), (1.45, 19.7), (.05, 20.3)], C["perfil"], LISO, 8, duro=25)

# ---------------------------------------------------------------- la nave: chapa grecada de pie, con canto blanco
v = next(q for q in p.f["volumenes"] if q.get("nombre") == "nave de chapa")
P_ = antihorario(v["poligono"])
paso, h1 = .30, 10.1
for i in range(len(P_)):
    P = Plano(P_[i], P_[(i + 1) % len(P_)])
    calle = P.n @ rumbo(200) > .2 or P.n @ rumbo(265) > .5
    if calle and P.L > 1.5:
        n = int(P.L / paso)
        r = []
        for k in range(n):                                                 # onda: valle, subida, cresta, bajada
            x = P.L * k / n
            w = P.L / n
            r += [(x, 0.), (x + w * .38, 0.), (x + w * .5, -.055), (x + w * .88, -.055)]
        r.append((P.L, 0.))
        M.loft([[P.p(x, z, d) for x, d in r] for z in (-.5, h1)], v["color"] if v["color"].startswith("#") else C["chapa"], LISO, cierra=False, duro=20, ex=0)
    else:
        P.panel(M, [0, P.L], [-.5, h1], 0., C["chapa"], LISO)
    P.caja(M, [-.05, P.L + .05], [-.12, .1], [h1 - .02, h1 + .16], C["perfil"], LISO, ("lados",))
    P.panel(L, [0, P.L], [-.5, h1], 0., C["chapa"], ENLUCIDO)
M.poli([(*q, h1) for q in P_], "#b9bdb8", AZOTEA, (0, 0, 1))
L.poli([(*q, h1) for q in P_], "#b9bdb8", AZOTEA, (0, 0, 1))

# ---------------------------------------------------------------- los rótulos de la nave
cal = next(q for q in p.f["caras"] if q["nombre"].startswith("nave de chapa"))
F = Plano(*cal["linea"])


def rotulo(t, x, z, d, col, fu, estira=True, M=M):
    V, T, an_ = texto(t, z[1] - z[0], "C:/Windows/Fonts/" + fu, centro=True, resol=2)
    k = (x[1] - x[0]) / an_ if estira else min(1., (x[1] - x[0]) / an_)
    q = np.array([F.p((x[0] + x[1]) / 2 + a * k, z[0] + b, d) for a, b in np.array(V)])
    T = [t if np.cross(q[t[1]] - q[t[0]], q[t[2]] - q[t[0]]) @ F.n3 > 0 else (t[0], t[2], t[1]) for t in T]
    M.mete(q, T, F.n3, None, col, LISO)


for x in ((5.78, 18.58), (18.9, 22.8)):
    F.caja(M, x, [-.16, -.05], [8.75, 10.0], C["rojo"], LISO, ("fondo",))
    F.panel(L, x, [8.75, 10.0], -.16, C["rojo"], LISO)
F.caja(M, [5.78, 8.5], [-.13, -.05], [4.9, 7.95], "#b9dfe0", LISO, ("fondo",))
F.panel(L, [5.78, 8.5], [4.9, 7.95], -.13, "#b9dfe0", LISO)
for i, (c_, w) in enumerate((("#3b6f8f", 1.9), ("#3b6f8f", 1.3), ("#d9a64a", 2.1), ("#ffffff", 2.2), ("#ffffff", 1.7), ("#ffffff", 2.0))):   # las líneas del cartel, sin letra
    F.panel(M, [6.05, 6.05 + w], [7.45 - i * .4, 7.62 - i * .4], -.136, c_, LISO)
rotulo("FACULTAD DE CIENCIAS DEL DEPORTE", (6.4, 18.2), (9.05, 9.75), -.168, C["blanco"], "arialbd.ttf")
rotulo("UNIVERSIDAD DE", (19.2, 21.4), (9.45, 9.75), -.168, C["blanco"], "arial.ttf")
rotulo("MURCIA", (19.2, 20.6), (9.0, 9.30), -.168, C["blanco"], "arial.ttf")
rotulo("CAMPUS UNIVERSITARIO DE SAN JAVIER", (8.9, 19.8), (7.2, 7.85), -.075, C["letra_gris"], "arialbd.ttf")
c = F.p(22.15, 9.38, -.168)
for r, col in ((.42, C["blanco"]), (.34, C["rojo"]), (.24, C["blanco"]), (.15, C["rojo"])):
    M.poli([c + F.t3 * r * math.cos(k * math.pi / 10) + np.array([0, 0, r * math.sin(k * math.pi / 10)]) + F.n3 * (.5 - r) * .03 for k in range(20)], col, LISO, F.n3)

# ---------------------------------------------------------------- la marquesina de los coches: chapa parda sobre brazos curvos casi negros
v = next(q for q in p.f["volumenes"] if q.get("nombre") == "marquesina de los coches")
a0, a1, b1, b0 = (np.array(q) for q in v["poligono"])                      # a = lado de la calle… b = lado del aparcamiento
col = C["marquesina"]
for z, n in ((2.75, 1), (2.45, -1)):
    M.poli([(*q, z) for q in (a0, a1, b1, b0)], col if n > 0 else "#8d8478", LISO, (0, 0, n))
for q, r in ((a0, a1), (a1, b1), (b1, b0), (b0, a0)):
    k = Plano(q, r)
    k = k if Polygon(v["poligono"]).contains(Point(*(k.a + k.t * k.L / 2 - k.n * .2))) else Plano(r, q)
    k.panel(M, [0, k.L], [2.45, 2.75], 0., "#5b5046", LISO)
L.poli([(*q, 2.75) for q in (a0, a1, b1, b0)], col, LISO, (0, 0, 1))
largo = np.hypot(*(b1 - a1))
n = int(largo / 5)
for i in range(n + 1):
    e = a1 + (b1 - a1) * (.02 + .96 * i / n)                               # el pie, en el lado de la calle
    d = uni(np.array([*(a0 - a1), 0.])) if np.hypot(*(a0 - a1)) < 9 else np.array([1., 0, 0])
    ce = [np.array([*e, 0.]) + d * x + np.array([0, 0, z]) for x, z in ((.35, -.2), (.35, 1.1), (.55, 1.8), (1.1, 2.25), (2.2, 2.42), (4.2, 2.45))]
    s_ = np.array([-d[1], d[0], 0.])
    M.loft([[c_ + s_ * u * .09 + (np.array([0, 0, 1.]) if k > 2 else d) * w * g for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, (c_, g) in enumerate(zip(ce, (.17, .16, .16, .13, .08, .05)))], "#33302d", HIERRO, duro=30, tapa1=True)

# ---------------------------------------------------------------- la losa de la entrada
F2 = Plano((44.6, -988.6), (49.6, -987.0))
F2.caja(M, [0, 5.0], [-2.2, .6], [3.4, 3.65], C["letra_gris"], LISO)
o.todo(sueltos_sin=("marquesina de la entrada",))
p.quita.append([(q[0], q[1]) for q in Polygon(next(v for v in p.f["volumenes"] if v["nombre"] == "brazo del sureste")["poligono"]).buffer(1.).exterior.coords[:-1]])
p.meta["sin_tapia"] = ["3172303XG9837C"]
p.guarda(sombra="rapido" not in A)
if "foto" in A:
    fotos_de_la_ficha(p)
