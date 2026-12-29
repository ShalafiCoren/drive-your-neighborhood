# -*- coding: utf-8 -*-
"""Los tres restaurantes de la rotonda, con sus tres mástiles. De los carteles, el color y la forma; los nombres, inventados."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from obra import *  # noqa: E402,F403

baja()
A = pedido()
p = Pieza("hamburgueserias", (-499.0, 356.0), suelo=(-484.0, 338.0))
NOMBRES = {"KFC": "KTC", "McDonald's": "MacRonny", "Domino's": "Dominó", "Domino's Pizza": "Dominó Pizza"}
for k in p.f["caras"]:
    for q in k["piezas"]:
        if q["que"] == "rotulo":
            q["texto"] = NOMBRES.get(q["texto"], q["texto"])
            q["estira"] = True
C = p.f["colores"]


def muslo(P, x, z, r, d, M, atras=False):
    """El dibujo del cartel de los pollos: un disco claro con un muslo."""
    s = -1 if atras else 1
    f = Point(x, z).buffer(r, 8)
    P.figura(M, f, d, "#f6efe2", LISO, atras)
    g = unary_union([Point(x + r * .18, z + r * .18).buffer(r * .46, 6), LineString([(x, z), (x - r * .55, z - r * .55)]).buffer(r * .11, 2), Point(x - r * .60, z - r * .48).buffer(r * .13, 3), Point(x - r * .48, z - r * .60).buffer(r * .13, 3)])
    P.figura(M, g, d - .012 * s, "#b9572c", LISO, atras)


class Con(Obra):
    def pieza_cartel(s, K, q, c):
        K.caja(s.M, q["x"], q["d"], q["z"], s.c(q["color"]), LISO, ("fondo",))
        (x0, x1), (z0, z1) = q["x"], q["z"]
        muslo(K, (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) * .40, min(q["d"]) - .012, s.M)
        K.panel(s.L, q["x"], q["z"], min(q["d"]) - .04, s.c(q["color"]), LISO)


o = Con(p)
M, L, Q, G = p.casas, p.lejos, p.calado, p.piso
S = p.f["sueltos"]
hechos = [q["que"] for q in S if "farola" not in q["que"]]
o.todo(sueltos_sin=set(hechos) | {"farola del aparcamiento"}, plantas_sin=("ágave", "seto granate"))


def placa(q, col=None, canto=None, sup=None):
    """Una caja de cartel sobre su mástil. Devuelve los planos de sus dos caras: (delante, detrás)."""
    n = rumbo(q["rumbo"])
    t = np.array([-n[1], n[0]])
    a = np.array(q["sitio"], float)
    w, f = q["ancho"] / 2, q["fondo"] / 2
    for X in (M, L):
        K = Plano(a - t * w + n * f, a + t * w + n * f)
        K.caja(X, [0, 2 * w], [0, 2 * f], q["z"], canto or C["canto"], LISO)
    K = Plano(a - t * w + n * f, a + t * w + n * f)
    R = Plano(a + t * w - n * f, a - t * w - n * f)
    for P_ in (K, R):
        for X in (M, L):
            P_.panel(X, [.06, 2 * w - .06], [q["z"][0] + .06, q["z"][1] - .06], -.012 if X is M else -.03, col or o.c(q["color"]), LISO)
    return K, R


def letrero(P_, t, x, z, col, d=-.024, fu="arialbd.ttf"):
    V, T, an = texto(t, z[1] - z[0], "C:/Windows/Fonts/" + fu, centro=True, resol=1)
    k = (x[1] - x[0]) / an
    q = np.array([P_.p((x[0] + x[1]) / 2 + a * k, z[0] + b, d) for a, b in np.array(V)])
    M.mete(q, [t if np.cross(q[t[1]] - q[t[0]], q[t[2]] - q[t[0]]) @ P_.n3 > 0 else (t[0], t[2], t[1]) for t in T], P_.n3, None, col, LISO)


def suelto(que):
    return next(q for q in S if q["que"] == que)


# ---------------------------------------------------------------- los tres mástiles
q = suelto("mástil de los pollos")
for X in (M, L):
    n = rumbo(50)
    X.caja((*q["sitio"], 7.2), (n[0] * .22, n[1] * .22, 0), (-n[1] * .22, n[0] * .22, 0), (0, 0, 7.7), C["mastil"], LISO)
for P_ in placa(suelto("caja del coronel")):
    muslo(P_, 2.0, 13.75, 1.45, -.026, M)
    P_.figura(L, Point(2.0, 13.75).buffer(1.4, 3), -.07, "#e9d3b8", LISO)
for P_ in placa(suelto("caja KFC")):
    letrero(P_, "KTC", (.55, 2.7), (10.33, 10.97), "#f6efe2")
for P_ in placa(suelto("caja AUTO")):
    letrero(P_, "AUTO", (.35, 2.9), (8.78, 9.44), "#f6efe2")
q = suelto("mástil de la pizzería")
M.cilindro(q["sitio"], .30, -.3, 11.9, q["color"], LISO, 16)
L.cilindro(q["sitio"], .30, -.3, 11.9, q["color"], LISO, 6)
q = suelto("rombo de la pizzería")
n = np.array([*rumbo(q["rumbo"]), 0.])
t, u = np.array([-n[1], n[0], 0.]), np.array([0, 0, 1.])
e1, e2 = uni(u - t), uni(u + t)
c = np.array([*q["sitio"], sum(q["z"]) / 2])
for X in (M, L):
    X.caja(c, e1 * 1.93, np.cross(n, e1) * .98, n * .34, "#f4f5f6", LISO) if np.dot(np.cross(e1, np.cross(n, e1)), n) > 0 else X.caja(c, e1 * 1.93, -np.cross(n, e1) * .98, n * .34, "#f4f5f6", LISO)
for lado in (1, -1):
    for s_, col, puntos in ((1, C["rojo_pizza"], ((0, 0),)), (-1, C["azul_logo"], ((-.42, .42), (.42, -.42)))):
        k = c + e1 * .95 * s_ + n * .352 * lado
        f = lambda r, d, X, co: cara(X, [k + n * d * lado + e1 * a * r + e2 * b * r for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], n * lado, co, LISO)
        f(.83, .0, M, col)
        f(.83, .03, L, col)
        for a, b in puntos:
            h = k + e1 * a + e2 * b + n * .012 * lado
            M.poli([h + e1 * .25 * math.cos(w) + e2 * .25 * math.sin(w) for w in np.linspace(0, 2 * math.pi, 15)[:-1]], "#f4f5f6", LISO, n * lado)
q = suelto("mástil del McDonald's")
M.torno(q["sitio"], [(.30, -.3), (.20, 16.0)], C["mastil"], LISO, 8, duro=20)
L.torno(q["sitio"], [(.30, -.3), (.20, 16.0)], C["mastil"], LISO, 4, duro=20)
for P_ in placa(suelto("caja de la M")):
    letrero(P_, "M", (.45, 2.0), (17.6, 19.2), C["amarillo"], fu="ariblk.ttf")
    P_.panel(L, [.5, 1.95], [17.7, 19.1], -.07, C["amarillo"], LISO)
for P_ in placa(suelto("caja de McAuto")):
    letrero(P_, "MacAuto", (.3, 2.15), (16.35, 16.85), "#f1efe9")

# ---------------------------------------------------------------- lo bajo: tótem, monolitos, vallas, pérgola y césped
q = suelto("tótem del supermercado")
for P_ in placa(q, canto="#8d9294"):
    P_.panel(M, [.10, 1.8], [2.5, 3.7], -.022, "#9a9ea1", LISO)
    for r, col, d in ((.72, "#d6332c", .024), (.64, "#f4c61e", .034)):
        P_.figura(M, Point(.95, 4.95).buffer(r, 8), -d, col, LISO)
    letrero(P_, "LIDO", (.50, 1.40), (4.78, 5.12), "#1f57a8", -.046)
n = rumbo(142)
for s_ in (-.6, .6):
    M.barra((q["sitio"][0] - n[1] * s_, q["sitio"][1] + n[0] * s_, -.3), (q["sitio"][0] - n[1] * s_, q["sitio"][1] + n[0] * s_, 2.5), .07, "#8d9294", HIERRO, 6)
for k, tx in (("monolito de la entrada de coches", "AUTO"), ("monolito KFC", "KTC")):
    q = dict(suelto(k))
    q["z"] = [-.2, q["alto"]]
    for P_ in placa(q, canto=C["rojo_pollos"]):
        letrero(P_, tx, (.12, q["ancho"] - .12), (q["alto"] - .62, q["alto"] - .30), "#f6efe2")
for q in S:
    if q["que"].startswith("valla de la terraza"):
        for a, b in o.tramos(q):
            P_ = Plano(a, b)
            P_.reja(Q, [0, P_.L], [.02, q["alto"]], 0, o.c(q["color"]), 3)
            M.barra((*a, q["alto"]), (*b, q["alto"]), .035, o.c(q["color"]), HIERRO, 6)
            for i in range(max(1, int(P_.L / 1.5)) + 1):
                k = P_.p(P_.L * i / max(1, int(P_.L / 1.5)), 0)
                M.barra((k[0], k[1], -.2), (k[0], k[1], q["alto"]), .04, o.c(q["color"]), HIERRO, 5)
    elif q["que"].startswith("muro bajo"):
        o.s_muro({**q, "ancho": .25})
        o.s_valla({"que": "valla", "linea": q["linea"], "sobre": q["alto"], "alto": 1.0, "color": "malla", "nota": "malla, postes cada 2,5 m"})
    elif q["que"] == "farola del aparcamiento":
        for k in q["sitios"]:
            M.barra((*k, -.2), (*k, q["alto"]), .05, C["malla"], HIERRO, 6)
            M.caja((*k, q["alto"]), (.75, 0, 0), (0, .12, 0), (0, 0, .035), C["malla"], HIERRO)
    elif q["que"] == "farol de terraza":
        for k in q["sitios"]:
            M.barra((*k, -.2), (*k, q["alto"] - .25), .075, C["poste_madera"], MADERA, 6)
            M.torno(k, [(.09, q["alto"] - .25), (.12, q["alto"] - .05), (.26, q["alto"] - .04), (.04, q["alto"] + .08)], "#5a5d5c", HIERRO, 8)
    elif q["que"].startswith("pérgola"):
        n = np.array([*rumbo(q["rumbo"]), 0.])
        t = np.array([-n[1], n[0], 0.])
        k = np.array([*q["sitio"], 0.])
        for i in (-1, 0, 1):
            for j in (-1, 1):
                e = k + n * i * q["largo"] * .47 + t * j * q["ancho"] * .47
                M.barra(e - (0, 0, .2), e + (0, 0, 2.7), .04, C["visera"], HIERRO, 5)
        for i in (-1, 1):
            e = k + n * i * q["largo"] * .235
            for z_, nn in ((2.66, 1), (2.65, -1)):
                cara(M, [e + n * a * q["largo"] * .225 + t * b * q["ancho"] * .46 + (0, 0, z_ - (.0 if a * b > 0 else .22)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], (0, 0, nn), C["crema"], TELA)
for s in p.f["suelo"]:
    if s["que"] in ("césped artificial", "camino de losa", "terraza de los pollos"):
        P = np.array(antihorario(s["poligono"]))
        z = {"c": .05, "t": .035}[s["que"][0]] + (.02 if "losa" in s["que"] else 0)
        G.poli([(*w, z) for w in P], C[s["color"]], ACERA, (0, 0, 1), uv=P, sem=8 if "césped" in s["que"] else 7)
p.meta["sin_tapia"] = ["2483109XG9828C", "2483113XG9828C"]
p.guarda(sombra="rapido" not in A)
if "foto" in A:
    fotos_de_la_ficha(p, (0, 1), tam=(1000, 560))
