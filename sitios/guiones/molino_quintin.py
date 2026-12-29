# -*- coding: utf-8 -*-
"""El molino de Quintín: torre redonda encalada, tejado en punta de tablas casi negras, ocho palos pelados unidos por cuerdas, y la caseta alta y estrecha.

De lejos, menos de 780 triángulos y aguanta vista a 30 m. De cerca, unos 13.000.
Falta: el suelo de tierra, la acera y el bordillo; la valla de alambre y las rocas de la orilla (foto de 2019); y la caseta alta va sin foto, solo con la ficha.
En un marco propio: `f` mira a las aspas (rumbo 198), `t` a la derecha de quien las mira.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from obra import *  # noqa: E402,F403
from shapely.affinity import translate  # noqa: E402
from shapely.strtree import STRtree  # noqa: E402

baja()
A = pedido()
p = Pieza("molino_quintin", (2749.1, 219.9))
o = Obra(p, salta={"torre", "tejado", "cornisa de la caseta", "tejado de la caseta", "nave larga", "colgadizo de la nave", "casita de teja naranja", "paredes de la colgadizo de la nave", "casita de delante"}, lejos=False)
M, L, Q, G, C = p.casas, p.lejos, p.calado, p.piso, p.f["colores"]
V = {v["nombre"]: v for v in p.f["volumenes"]}
W, Z = np.array([2749.1, 219.9]), np.array([0, 0, 1.])
f = rumbo(198)
t = np.array([-f[1], f[0]])
SUBE = math.radians(14)
EJE = np.array([*(f * math.cos(SUBE)), math.sin(SUBE)])                    # hacia donde apunta el eje
ARR = np.array([*(-f * math.sin(SUBE)), math.cos(SUBE)])                   # arriba, en el plano de la rueda
LAD = np.array([*t, 0.])
B = np.array([2748.45, 217.8, 7.8])                                        # el buje
PUNTAS = [B + (ARR * math.cos(a) + LAD * math.sin(a)) * 6.9 for a in np.radians(np.arange(8) * 45.)]
PICO = B + EJE * 3.7
NEGRO, SOMBRA = "#14110f", "#4d5a63"


def pinta(M, P, hacia, col, mat=ENLUCIDO, **k):
    """Una cara plana que mira, más o menos, hacia `hacia`."""
    P = np.asarray(P, float)
    n = newell(P)
    if n @ np.asarray(hacia, float) < 0:
        P, n = P[::-1], -n
    M.poli(P, col, mat, n, **k)


def palo(M, a, b, g0, g1, col, lados=4, tapa=True, mat=MADERA):
    """Un madero de a hasta b, de grueso g0 a g1."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = uni(b - a)
    u = uni(np.cross(d, EJE if abs(d @ EJE) < .9 else Z))
    v = np.cross(d, u)
    k = math.sqrt(2) if lados == 4 else 1.
    an = [(math.cos(q), math.sin(q)) for q in np.linspace(0, 2 * math.pi, lados, endpoint=False) + (math.pi / 4 if lados == 4 else 0.)]
    M.loft([[c + (u * x + v * y) * g / 2 * k for x, y in an] for c, g in ((a, g0), (b, g1))], col, mat, duro=40 if lados < 6 else None, tapa1=tapa)


# ---------------------------------------------------------------- la torre de lejos: 16 caras, una de ellas mirando a la puerta (rumbo 241)
H, K = 6.5, 16
MEDIO, C0 = math.pi / K, math.radians(90 - 241)


def rv(z):
    return (2.32 - .32 * z / H) * 1.01


def en_cara(k, u, z, d=0.):
    a = C0 + 2 * MEDIO * k
    n, s = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    return np.array([*(W + n * (rv(z) * math.cos(MEDIO) + d) + s * u), z])


def mancha(M, g, z, P, col, d=.010):
    """Un desconchón: polígono P (metros, x a la derecha visto desde fuera) centrado en el rumbo g y la altura z, repartido entre las caras que toca."""
    q = Polygon([(x, max(-.3, z + y)) for x, y in P]).buffer(0)
    for k in range(K):
        a = C0 + 2 * MEDIO * k
        x = ((a - math.radians(90 - g) + math.pi) % (2 * math.pi) - math.pi) * rv(z)
        m = MEDIO * rv(z)
        for e in poligonos(q.intersection(box(x - m, -.4, x + m, H)), .006):
            pinta(M, [en_cara(k, (u - x) / m * rv(v) * math.sin(MEDIO), v, d) for u, v in anillo(e.exterior)], [math.cos(a), math.sin(a), 0], col)


def lasca(r, w, h, n):
    """Contorno redondeado y desigual, sin puntas de estrella."""
    f1, f2 = r.uniform(0, 6.28, 2)
    return [(w / 2 * k * math.cos(a), h / 2 * k * math.sin(a)) for a in (2 * math.pi * (i + r.uniform(-.2, .2)) / n for i in range(n)) for k in [.85 + .17 * math.sin(2 * a + f1) + .13 * math.sin(3 * a + f2)]]


# calcados de la foto de 2019 (sur) y de la de 2018 (oeste)
MANCHAS = [(171, 3.25, [(-.67, .30), (-.45, .46), (-.15, .37), (.18, .46), (.30, .19), (.72, .06), (.67, -.26), (.42, -.37), (.15, -.26), (-.07, -.50), (-.33, -.35), (-.60, -.12)], 0),
           (194, 2.85, [(-.33, .22), (-.10, .36), (.12, .20), (.33, .13), (.24, -.25), (.02, -.37), (-.22, -.20)], 1),
           (199, .85, [(-1.02, .50), (-.55, .74), (-.15, .60), (.35, .76), (.86, .50), (.52, .24), (.44, -.05), (.06, -.24), (-.18, -.62), (-.60, -1.2), (-1.08, -1.2)], 2),
           (275, .45, [(-1.25, -1.), (-1.15, .02), (-.80, .12), (-.58, .36), (-.24, .30), (.06, .50), (.34, .36), (.52, .12), (.98, .02), (1.0, -1.)], 0)]
SUELTAS = [(273, 2.2, .55, .8, 7, 1), (306, 1.5, .5, .6, 6, 0), (221, 3.4, .30, .9, 6, 1), (132, 5.95, .36, .75, 7, 1), (184, 4.0, .26, .34, 5, 0), (205, 3.6, .22, .42, 5, 1), (262, 3.0, .22, .3, 5, 0), (184, 1.9, .20, .5, 5, 0), (290, 4.4, .3, .4, 5, 1), (330, .35, 1.1, .7, 7, 0), (158, .3, .7, .6, 6, 1)]


def hueco(M, g, z, w, col, hojas=1):
    k = int(round((math.radians(90 - g) - C0) / (2 * MEDIO))) % K
    c = lambda x0, x1, z0, z1, d, col: M.quad(en_cara(k, x0, z0, d), en_cara(k, x1, z0, d), en_cara(k, x1, z1, d), en_cara(k, x0, z1, d), col, MADERA)
    c(-w / 2, w / 2, z[0], z[1], .018, SOMBRA)
    a = (w - .09) / hojas
    for i in range(hojas):
        c(-w / 2 + .045 + a * i + (.012 if i else 0), -w / 2 + .045 + a * (i + 1), z[0] + (.0 if hojas > 1 else .03), z[1] - .09, .026, col)


def torre_lejos(M):
    M.torno(W, [(rv(-.5), -.5), (rv(H), H)], C["cal"], ENLUCIDO, K, duro=None, a0=math.degrees(C0 - MEDIO), a1=math.degrees(C0 - MEDIO) + 360)
    col = (C["desconchon"], "#a4917a", "#ccb088")
    r = np.random.default_rng(7)
    for g, z, P, c in MANCHAS:
        mancha(M, g, z, P, col[c])
    for g, z, w, h, n, c in SUELTAS:
        mancha(M, g, z, lasca(r, w, h, n), col[c])
    for q in p.f["sueltos"]:
        if q["que"] in ("puerta", "ventana"):
            hueco(M, q["rumbo"], q["z"], min(q["ancho"], .9), C["madera_azul"], 2 if q["que"] == "puerta" else 1)


# ---------------------------------------------------------------- el tejado: tablas de la punta al borde, visera plana sobre el eje y el hueco negro
CIMA = np.array([*W, 9.86])


def rc(z):
    return 2.2 - (z - 6.4) * 2.1 / 3.3


def en_cono(a, z, mas=0.):
    return np.array([*(W + (f * math.cos(a) + t * math.sin(a)) * (rc(z) + mas)), z])


def loc(d, s, z):
    return np.array([*(W + f * d + t * s), z])


def tejado_lejos(M, n=48, frente=5):
    r = np.random.default_rng(4)
    paso, zf = 2 * math.pi / n, 6.98
    for i in range(n):
        j = (i + n // 2) % n - n // 2                                       # j = -frente … frente-1: las de la falda del frente
        a, b = j * paso, (j + 1) * paso
        m = (a + b) / 2
        fuera = np.array([*(f * math.cos(m) + t * math.sin(m)), .5])
        z0 = 6.40 - r.uniform(-.02, .085)
        col = tono(mezcla(C["tablas"], "#7d6c59", .42) if i % 2 else tono(C["tablas"], .82), r.uniform(.86, 1.14))
        if -frente <= j < frente:
            pinta(M, [en_cono(a, z0), en_cono(b, z0), en_cono(b, zf), en_cono(a, zf)], fuera, col, MADERA)
        else:
            pinta(M, [en_cono(a, z0), en_cono(b, z0), CIMA], fuera, col, MADERA)
    ab = frente * paso
    clara = mezcla(C["tablas"], "#a8957b", .8)
    P = {s: loc(.16, s * .12, 9.62) for s in (-1, 1)}
    T = {s: loc(1.70, s * .58, 8.16) for s in (-1, 1)}
    S = {s: en_cono(s * ab, zf) for s in (-1, 1)}
    for s in (-1, 1):                                                       # los costados de la visera
        lado_ = np.array([*(t * s + f * .3), .3])
        q = [S[s] + (T[s] - S[s]) * k / 3 for k in range(4)]
        for k in range(3):
            pinta(M, [q[k], q[k + 1], P[s]], lado_, tono(C["tablas"], (1.4, .85, 1.3)[k]), MADERA)
        pinta(M, [S[s], P[s], CIMA], lado_, tono(C["tablas"], .9), MADERA)
    for k in range(5):                                                      # la visera: tablas a lo ancho, más claras
        q = [[T[s] + (P[s] - T[s]) * w / 5 for s in (-1, 1)] for w in (k, k + 1)]
        pinta(M, [q[0][0], q[0][1], q[1][1], q[1][0]], [*f, 1.], tono(clara, (1.05, .82, 1.0, .88, .95)[k]), MADERA)
    pinta(M, [P[-1], P[1], CIMA], [*f, 1.], C["tablas"], MADERA)
    pinta(M, [S[-1], S[1], T[1], T[-1]], [*f, 0.], NEGRO, LISO)
    M.torno(W, [(.20, 9.58), (.07, 9.80), (.13, 9.90), (.05, 9.99), (.09, 10.06), (0., 10.2)], tono(C["tablas"], .8), MADERA, 4, duro=None)


def aspas_lejos(M):
    c = C["palo"]
    palo(M, B - EJE * 1.05, B, .22, .22, c, 4, False)
    palo(M, B - EJE * .42, B - EJE * .28, .92, .92, tono(c, 1.25), 8)         # la rueda de madera de detrás del buje
    palo(M, B - EJE * .20, B + EJE * .22, .42, .36, c, 6)
    for q in PUNTAS:
        palo(M, B, q, .2, .1, c, 4)
    palo(M, B, PICO, .15, .1, c, 4)
    hilo = "#4a443e"
    for i in range(8):
        a, b = PUNTAS[i], PUNTAS[(i + 1) % 8]
        if i not in (3, 4):
            M.barra(a, b, .02, hilo, HIERRO, 3, tapas=False)
        else:                                                               # abajo, una soga gorda a rayas que cuelga
            q = [a + (b - a) * k / 4 - Z * .75 * 4 * k / 4 * (1 - k / 4) * (.6 if a[2] + b[2] < 4 else 1) for k in range(5)]
            for k in range(4):
                M.barra(q[k], q[k + 1], .035, "#c9a75a" if k % 2 else "#3a352e", TELA if M is not L else LISO, 3, tapas=False)
        M.barra(a, PICO, .02, hilo, HIERRO, 3, tapas=False)


def cola(M, lados=4):
    a, b = np.array([2749.8, 222.0, 6.5]), np.array([2753.5, 226.1, .1])
    d = uni(b - a)
    s = uni(np.cross(d, Z))
    palo(M, a - d * .5, b + d * .3, .24, .19, C["palo"], lados, False)
    q = b - d * 2.3
    palo(M, b - d * .7 + s * 1.05 - Z * (.55 + .35), q - s * .55 + Z * .35, .14, .11, C["palo"], 3 if lados == 4 else lados)


# ---------------------------------------------------------------- la caseta alta, las naves y el agua
def paredes_(M, P, z0, z1, col, sin=()):
    """sin: medios de los lados que no se hacen porque quedan dentro de otra casa."""
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        if any(np.hypot(*((a + b) / 2 - q)) < .1 for q in sin):
            continue
        M.quad((*a, z0), (*b, z0), (*b, z1), (*a, z1), col, ENLUCIDO, [(0, z0), (np.hypot(*(b - a)), z0), (np.hypot(*(b - a)), z1), (0, z1)])


def cabeza_caseta(M, aristas=3):
    """La cornisa en curva y el tejadillo a cuatro aguas, con los cantos sucios."""
    P0, P1, P2 = (antihorario(V[k]["poligono"]) for k in ("caseta alta", "cornisa de la caseta", "tejado de la caseta"))
    R = [(P0, 7.85), (P0 + (P1 - P0) * .32, 8.2), (P1, 8.46)]
    for (a, za), (b, zb) in zip(R[:-1], R[1:]):
        for i in range(4):
            j = (i + 1) % 4
            pinta(M, [(*a[i], za), (*a[j], za), (*b[j], zb), (*b[i], zb)], [*((a[i] + a[j]) / 2 - P0.mean(0)), 0], C["cal"])
    E, c = agranda(P2, .1), np.array([*P2.mean(0), 10.3])
    sucio = "#4a3a30"
    for i in range(4):
        j = (i + 1) % 4
        M.agua([(*E[i], 8.48), (*E[j], 8.48), c], C["teja"], TEJA)
        pinta(M, [(*E[i], 8.35), (*E[j], 8.35), (*E[j], 8.48), (*E[i], 8.48)], [*((E[i] + E[j]) / 2 - P2.mean(0)), 0], sucio)
        M.barra((*E[i], 8.47), c, .075, sucio, ENLUCIDO, aristas, tapas=False)


def edificios_lejos(M):
    paredes_(M, antihorario(V["caseta alta"]["poligono"]), -.5, 7.85, C["cal"])
    cabeza_caseta(M)
    v = antihorario(V["bajo de la caseta"]["poligono"])
    dentro = [np.array(q) for q in ((2728.81, 206.24), (2743.14, 235.31), (2743.35, 232.085))]
    paredes_(M, v, -.5, 3.2, C["cal"], dentro)
    M.poli([(*q, 3.2) for q in v], "#cfc8ba", ENLUCIDO, Z)
    P = Plano((2730.69, 205.71), (2726.93, 206.77))
    P.panel(M, [.75, 1.6], [3.2, 5.4], -.012, C["puerta_gris"], LISO)
    P.panel(M, [1.5, 3.0], [.1, 2.45], -.655, C["puerta_gris"], LISO)
    for k, v in V.items():
        if k.startswith("paredes de la"):
            paredes_(M, antihorario(v["poligono"]), -.5, v["z"][1], C["cal"], dentro)
        elif v["que"] == "dos_aguas" and k != "casita de teja naranja":
            tejado(M, v["poligono"], *v["z"], v["cumbrera"], v["alero"], C[v["teja"]], C["cal"], mat=LISO if v["teja"] == "uralita" else TEJA, fino=False)
    Plano((2736.69, 232.15), (2741.38, 230.42)).panel(M, [3.1, 4.0], [.1, 2.1], -.012, C["madera_azul"], MADERA)
    huecos_casita(M)
    tejado_naranja(M)


NARANJA = [("puerta", [.40, 1.10], [.05, 2.0]), ("ventana", [3.0, 3.8], [1.70, 2.50]), ("puerta", [6.45, 7.35], [.05, 2.05])]      # x desde la esquina norte (foto de 2019)
ROTO = [(.95, -.2), (.95, .14), (1.3, .34), (1.7, .22), (2.1, .38), (2.5, .42), (2.7, .30), (3.0, .50), (3.4, .60), (3.9, .72), (4.2, .60), (4.40, .32), (4.42, -.2)]


def huecos_casita(M):
    """La casita de teja naranja, por el oeste, y el roto gris al pie de su hastial del sur."""
    P = Plano((2750.9, 239.2), (2752.9, 231.1))
    for _, x, z in NARANJA:
        P.panel(M, x, z, -.012, C["madera_azul"], MADERA)
    S = Plano((2752.9, 231.1), (2757.3, 231.9))
    pinta(M, [S.p(x, z, -.012) for x, z in ROTO[::2]], S.n3, "#a9a69e")


def tejado_naranja(M, cerca=False):
    """Dos aguas con la mitad norte de teja vieja y la del sur nueva."""
    v = V["casita de teja naranja"]
    (nw, sw, se, ne), (rn, rs) = np.array(v["poligono"]), np.array(v["cumbrera"])
    z0, z1 = v["z"]
    P = Polygon(v["poligono"])
    for a, b, fuera in ((nw, sw, -1), (ne, se, 1)):
        for s0, s1, col in ((-.012, .46, mezcla(C["teja"], C["teja_vieja"], .75)), (.46, 1.012, C["teja"])):
            e = []
            for q in (s0, s1):
                al, cu = a + (b - a) * q, rn + (rs - rn) * q
                run = np.hypot(*(al - cu))
                e.append((np.array([*(al + (al - cu) / run * .12), z0 - (z1 - z0) / run * .12]), np.array([*cu, z1])))
            M.agua([e[0][0], e[1][0], e[1][1], e[0][1]], col, TEJA)
            if cerca:
                cara(M, [e[0][0] - Z * .09, e[1][0] - Z * .09, e[1][0], e[0][0]], [*(e[0][0] - e[0][1])[:2], 0], tono(col, .7), HORMIGON)
                bocas(M, e[0][0], e[1][0], e[0][1] - e[0][0], col)
    for a, b, c in ((sw, se, rs), (ne, nw, rn)):
        M.poli([(*a, z0), (*b, z0), (*c, z1)], C["cal"], ENLUCIDO, [*(c - P.centroid.coords[0]), 0])


def pileta(M, pol, ancho, z, col):
    """Borde de obra y el agua, a ras de suelo porque el terreno no se excava."""
    P = antihorario(pol)
    E = agranda(P, ancho)
    M.poli([(*q, .025) for q in P], C["agua"], CRISTAL, Z)
    for i in range(len(P)):
        j = (i + 1) % len(P)
        n = np.array([(P[j] - P[i])[1], -(P[j] - P[i])[0], 0.])
        pinta(M, [(*P[i], z), (*P[j], z), (*E[j], z), (*E[i], z)], Z, tono(col, 1.08))
        pinta(M, [(*P[i], 0), (*P[j], 0), (*P[j], z), (*P[i], z)], -n, col)
        pinta(M, [(*E[i], -.3), (*E[j], -.3), (*E[j], z), (*E[i], z)], n, col)


def agua(M):
    for q in p.f["suelo"]:
        if q.get("color") == "agua":
            pileta(M, q["poligono"], .3 if q["que"] == "canal" else .28, .3 if q["que"] == "canal" else .4, tono(C[q["muro"]], 1.2 if q["que"] == "canal" else 1.))


torre_lejos(L)
tejado_lejos(L)
aspas_lejos(L)
cola(L)
edificios_lejos(L)
agua(L)
print("LEJOS", L.tris)

# ---------------------------------------------------------------- lo de cerca: la torre con sus huecos de verdad
GIRO, RR = 2 * math.pi, 2.2                                                # RR: metros por radián al desenrollar la pared


def S_(a, z, d=0.):
    """La pared: a = ángulo desde el este, antihorario. Algo irregular, como la cal dada a mano."""
    r = 2.32 - .32 * z / H + .013 * math.sin(3 * a + 1.3 * z) + .009 * math.sin(5 * a - 2.1 * z + 1.) + .005 * math.sin(11 * a + 3.7 * z) + d
    return np.array([W[0] + r * math.cos(a), W[1] + r * math.sin(a), z])


def N_(a, z, e=.02):
    return uni(np.cross(S_(a + e, z) - S_(a - e, z), S_(a, z + e) - S_(a, z - e)))


def cal_(a, z):
    k = math.sin(2 * a + 1.7 * z) + math.sin(5 * a - 2.9 * z + 2.) + .6 * math.sin(9 * a + 4.3 * z)
    return mezcla(C["cal"], C["desconchon"], .022 * max(0., k) + .28 * max(0., 1 - max(z, 0.) / .45) + .12 * max(0., (z - 6.05) / .45))


HUECOS = []                                                                # (ángulo del centro, medio ángulo, z0, z1, metido, tablas)
for q in p.f["sueltos"]:
    if q["que"] in ("puerta", "ventana"):
        z0, z1 = q["z"]
        HUECOS.append((math.radians(90 - q["rumbo"]) % GIRO, math.asin(q["ancho"] / 2 / (2.32 - .32 * (z0 + z1) / 2 / H)), z0, z1, .15 if q["que"] == "puerta" else .12, 7 if q["que"] == "puerta" else 5))
lejos_de = lambda a, c: abs((a - c + math.pi) % GIRO - math.pi)
AN = sorted({round((c + s_ * m) % GIRO, 5) for c, m, *_ in HUECOS for s_ in (-1, 1)})
AN = [a + (b - a) * k / n for a, b in zip(AN, AN[1:] + [AN[0] + GIRO]) for n in [max(1, int(math.ceil((b - a) / math.radians(9.))))] for k in range(n)]
ANX = AN + [AN[0] + GIRO]
ZS = [-.5, -.2, .1, .4, .7, 1.0, 1.3, 1.62, 1.95, 2.3, 2.65, 3.0, 3.35, 3.67, 3.98, 4.3, 4.6, 4.9, 5.2, 5.45, 5.7, 5.95, 6.2, 6.52]
PARED = []                                                                 # cada triángulo de la pared: su sitio desenrollado, sus puntos y sus normales
for i in range(len(ZS) - 1):
    for j in range(len(AN)):
        a, z = (ANX[j] + ANX[j + 1]) / 2, (ZS[i] + ZS[i + 1]) / 2
        if not any(lejos_de(a, c) < m and z0 < z < z1 for c, m, z0, z1, *_ in HUECOS):
            e = [(ANX[j], ZS[i]), (ANX[j + 1], ZS[i]), (ANX[j + 1], ZS[i + 1]), (ANX[j], ZS[i + 1])]
            PARED += [[np.array([(e[k][0] * RR, e[k][1]) for k in q]), np.array([S_(*e[k]) for k in q]), np.array([N_(*e[k]) for k in q])] for q in ((0, 1, 2), (0, 2, 3))]
TROZOS = [Polygon(q[0]) for q in PARED]
ARBOL = STRtree(TROZOS)
TAPADO = unary_union([box((c + k * GIRO - m) * RR - .035, z0 - .035, (c + k * GIRO + m) * RR + .035, z1 + .035) for c, m, z0, z1, *_ in HUECOS for k in (-1, 0, 1)])
CAPA = {}


def pon(M, q, col, d):
    """Un dibujo (x = ángulo · RR, z) pegado a la pared, a d metros. Se corta por cada triángulo de la pared: ni la atraviesa ni pisa a otro de su misma capa."""
    q = q.difference(TAPADO)
    if CAPA.get(d):
        q = q.difference(unary_union(CAPA[d]))
    q = q.intersection(box(-99, -.45, 99, 6.45))
    if q.is_empty:
        return
    CAPA.setdefault(d, []).extend(translate(q.buffer(.012), k * GIRO * RR) for k in (-1, 0, 1))
    for k in (-1, 0, 1):
        g = translate(q, k * GIRO * RR)
        for i in ARBOL.query(g, predicate="intersects"):
            u, v, n = PARED[i]
            B_ = np.linalg.inv(np.c_[u[1] - u[0], u[2] - u[0]])
            for e in poligonos(g.intersection(TROZOS[i]), 3e-5):
                V_, T = plano([(anillo(e.exterior), [anillo(r) for r in e.interiors])])
                V_ = np.array(V_)
                w = (V_ - u[0]) @ B_.T
                w = np.c_[1 - w.sum(1), w]
                T = [(a, b, c) if s > 0 else (a, c, b) for a, b, c in T for s in [(V_[b][0] - V_[a][0]) * (V_[c][1] - V_[a][1]) - (V_[b][1] - V_[a][1]) * (V_[c][0] - V_[a][0])] if abs(s) > 5e-5]
                N = w @ n
                N /= np.linalg.norm(N, axis=1)[:, None]
                M.mete(w @ v + N * d, T, N, V_, col, ENLUCIDO)


def en_rumbo(P):
    """De (rumbo, z) a la pared desenrollada."""
    return [(math.radians(90 - g) * RR, z) for g, z in P]


def roto(P, r, pasos=((.26, .045), (.085, .020))):
    """El borde de un desconchón, roto en dos pasadas."""
    for paso, fuerza in pasos:
        q = []
        for a, b in zip(P, P[1:] + P[:1]):
            a, b = np.array(a, float), np.array(b, float)
            n = max(1, int(np.hypot(*(b - a)) / paso))
            q += [tuple(a + (b - a) * k / n + (r.normal(0, fuerza, 2) if k else 0.)) for k in range(n)]
        P = q
    return Polygon(P).buffer(0).simplify(.007)


def desconchon(M, q, col, r, motas=3, islas=2):
    if q.area > .3:                                                         # el cerco más claro, solo en los grandes y desigual
        g = unary_union([Point(c).buffer(r.uniform(.03, .13), 3) for e in poligonos(q) for c in anillo(e.exterior)[::2]])
        pon(M, g.difference(q.buffer(-.03)).simplify(.02), mezcla(C["cal"], col, .30), .005)
    pon(M, q, col, .010)
    d = q.buffer(-.035)
    x0, y0, x1, y1 = q.bounds
    for k in range((motas + islas) * 3):
        c = r.uniform(x0, x1), r.uniform(max(0., y0), y1)
        if not d.contains(Point(c)):
            continue
        isla = k >= motas * 3
        w = r.uniform(.05, .15) if isla else r.uniform(.2, .6)
        g = roto([(c[0] + x, c[1] + y) for x, y in lasca(r, w, w * r.uniform(.5, 1.5), 7)], r, ((.12, .03), (.05, .012)))
        pon(M, g.intersection(d), mezcla(C["cal"], col, .12) if isla else tono(col, r.choice([.90, .94, 1.05])), .015)


def torre_cerca(M):
    ide = {}
    P, N, U, K_, T = [], [], [], [], []
    def punto(i, j):
        if (i, j) not in ide:
            ide[i, j] = len(P)
            P.append(S_(ANX[j], ZS[i])), N.append(N_(ANX[j], ZS[i])), U.append((ANX[j] * RR, ZS[i])), K_.append(cal_(ANX[j], ZS[i]))
        return ide[i, j]
    for i in range(len(ZS) - 1):
        for j in range(len(AN)):
            a, z = (ANX[j] + ANX[j + 1]) / 2, (ZS[i] + ZS[i + 1]) / 2
            if not any(lejos_de(a, c) < m and z0 < z < z1 for c, m, z0, z1, *_ in HUECOS):
                q = punto(i, j), punto(i, j + 1), punto(i + 1, j + 1), punto(i + 1, j)
                T += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    M.mete(P, T, N, U, np.array(K_), ENLUCIDO)
    for c, m, z0, z1, hondo, tablas in HUECOS:
        n = np.array([math.cos(c), math.sin(c), 0.])
        u = np.array([-n[1], n[0], 0.])
        O_ = np.array([*W, 0.])
        dp = (2.32 - .32 * (z0 + z1) / 2 / H) * math.cos(m) - hondo
        dentro = lambda P: P - n * ((P - O_) @ n - dp)
        cs = sorted((a for a in AN if lejos_de(a, c) < m + 1e-4), key=lambda a: (a - c + math.pi) % GIRO)
        rs = [z for z in ZS if z0 - 1e-6 <= z <= z1 + 1e-6]
        centro = O_ + n * dp + Z * (z0 + z1) / 2
        for l in ([S_(a, z0) for a in cs], [S_(a, z1) for a in cs], [S_(cs[0], z) for z in rs], [S_(cs[-1], z) for z in rs]):
            for a, b in zip(l[:-1], l[1:]):
                q = centro - (a + b) / 2
                pinta(M, [a, b, dentro(b), dentro(a)], q - n * (q @ n), tono(C["cal"], .97))
        w0, w1 = [(dentro(S_(a, (z0 + z1) / 2)) - O_) @ u for a in (cs[0], cs[-1])]
        en = lambda x, z, d: O_ + n * (dp + d) + u * x + Z * z
        plancha = lambda x0, x1, y0, y1, d, col, mat=MADERA: pinta(M, [en(x0, y0, d), en(x1, y0, d), en(x1, y1, d), en(x0, y1, d)], n, col, mat)
        plancha(w0 - .02, w1 + .02, z0, z1, 0, SOMBRA)
        r = np.random.default_rng(int(z0 * 100))
        for k in range(tablas):                                             # las tablas de la hoja, cada una un poco distinta
            x0, x1 = (w0 + .02 + (w1 - w0 - .04) * (k + e) / tablas + s_ for e, s_ in ((0, .004), (1, -.004)))
            plancha(x0, x1, z0 + .015, z1 - .03, .016, tono(C["madera_azul"], r.uniform(.86, 1.08)))
        for zz in (z0 + .28, z1 - .33) if tablas > 5 else ():                 # herrajes de la puerta
            plancha(w0 + .05, w1 - .05, zz, zz + .045, .024, "#4c4a47", HIERRO)


def desconchones_cerca(M):
    """Los del sur, calcados de la foto de 2019; los del oeste, de la de 2018."""
    r = np.random.default_rng(7)
    ocre, gris, miel = C["desconchon"], "#a4917a", "#d2b483"
    en = lambda g, z, P: [(math.radians(90 - g) * RR + x, z + y) for x, y in P]
    pon(M, roto(en_rumbo([(228, -.6), (228, 1.80), (222, 1.95), (217, 1.65), (204, 1.55), (192, 1.72), (182, 1.78), (180, 1.5), (185, 1.28), (175, 1.2), (164, 1.08), (157, 1.2), (151, 1.0), (141, .9), (137, .5), (126, .35), (118, .4), (108, .65), (98, .55), (90, .3), (84, -.6)]), r), mezcla(C["cal"], miel, .42), .005)
    desconchon(M, roto(en_rumbo([(227, -.6), (227, 1.5), (220, 1.6), (216, 1.35), (205, 1.35), (196, 1.5), (188, 1.45), (184, 1.25), (190, 1.0), (196, .85), (192, .55), (200, .3), (206, -.6)]), r), miel, r, 3, 4)
    desconchon(M, roto(en(171, 3.27, [(-.57, .13), (-.45, .32), (-.25, .25), (-.16, .45), (.06, .48), (.32, .35), (.35, .13), (.45, -.06), (.70, .13), (1.02, .06), (1.02, -.10), (.83, -.19), (.76, -.38), (.57, -.45), (.45, -.32), (.19, -.45), (-.06, -.61), (-.25, -.45), (-.32, -.19), (-.48, 0.)]), r), ocre, r, 3, 2)
    desconchon(M, roto(en(193, 2.85, [(-.35, .03), (-.22, .22), (0., .25), (.29, .13), (.35, -.03), (.19, -.19), (.03, -.35), (-.13, -.29), (-.19, -.10)]), r), tono(ocre, .95), r, 1, 1)
    desconchon(M, roto(en(275, .45, MANCHAS[3][2]), r), ocre, r, 3, 2)
    for g, z, w, h, c in ((222, 3.65, .35, .55, ocre), (208, 3.6, .5, .32, ocre), (222, 2.9, .36, .55, ocre), (198, 3.65, .3, .28, gris), (211, 3.15, .3, .22, ocre), (132, 6.0, .34, .72, gris), (128, 2.15, .11, .6, miel), (162, 2.4, .3, .12, miel),
                          (273, 2.2, .55, .8, gris), (306, 1.5, .5, .6, ocre), (262, 3.0, .22, .3, gris), (290, 4.4, .3, .4, gris), (330, .35, 1.1, .7, ocre), (20, .3, 1.3, .6, ocre), (62, 1.6, .5, .7, gris)):
        desconchon(M, roto(en(g, z, lasca(r, w, h, 9)), r, ((.13, .035), (.05, .014))), c, r, 1, 0)
    for _ in range(60):                                                     # las lascas sueltas de alrededor
        g, z = r.choice([172, 196, 208, 222, 268, 282, 300, 135]) + r.normal(0, 11), abs(r.normal(1.6, 1.4)) + .15
        w = r.uniform(.04, .15)
        if z < 5.2:
            pon(M, Polygon(en(g, z, lasca(r, w, w * r.uniform(.7, 2.2), 5))), (ocre, gris, miel)[int(r.integers(0, 3))], .010)
    for k in range(16):                                                     # chorretones bajo el alero y bajo las ventanas
        g, z1, w, h = r.uniform(0, 360), 6.4, r.uniform(.05, .13), r.uniform(.3, 1.0)
        pon(M, Polygon(en(g, z1, [(-w, 0), (-w * .8, -h * .4), (-w * .3, -h), (w * .2, -h * .85), (w * .7, -h * .5), (w, 0)])), mezcla(C["cal"], "#a8977d", r.uniform(.10, .22)), .005)


def tejado_cerca(M, n=48, frente=5):
    """Tablas con canto, una a una, en dos vueltas, y un listón en cada junta."""
    r = np.random.default_rng(4)
    paso, zf = GIRO / n, 6.98
    M.torno(W, [(2.13, 6.46), (.03, 9.70)], "#1d1a18", LISO, 24, duro=None, a0=90 - 198 + 37.5, a1=90 - 198 + 322.5)
    M.torno(W, [(2.14, 6.42), (1.95, 6.48)], "#2a2624", MADERA, 32, duro=None)
    def tabla(a, b, z0, z1, alto, canto, col):
        m = (a + b) / 2
        h = np.array([*(f * math.cos(m) + t * math.sin(m)), .636]) / math.hypot(1, .636)
        P = [en_cono(a, z0) + h * alto, en_cono(b, z0) + h * alto, en_cono(b, z1) + h * alto, en_cono(a, z1) + h * alto]
        pinta(M, P, h, col, MADERA)
        D = [q - h * canto for q in P]
        l = np.array([*(-f * math.sin(m) + t * math.cos(m)), 0.])
        pinta(M, [P[0], P[1], D[1], D[0]], [0, 0, -1.], tono(col, .7), MADERA)
        pinta(M, [P[1], P[2], D[2], D[1]], l, tono(col, .8), MADERA)
        pinta(M, [P[0], P[3], D[3], D[0]], -l, tono(col, .8), MADERA)
    vieja = lambda: tono(mezcla(C["tablas"], "#7d6c59", r.uniform(.12, .55)), r.uniform(.82, 1.16))
    for i in range(n):
        j = (i + n // 2) % n - n // 2
        a, b = j * paso, (j + 1) * paso
        del_frente = -frente <= j < frente
        z0 = 6.40 - r.uniform(-.03, .10)
        tabla(a + .004, b - .004, z0, zf if del_frente else 8.16, r.uniform(0, .010), .03, vieja())
        if j != -frente:
            tabla(a - .017, a + .017, z0 + .03, zf - .01 if del_frente else 8.13, .034, .03, tono(C["tablas"], r.uniform(.7, .95)))
        if not del_frente:                                                  # la vuelta de arriba monta sobre la de abajo
            tabla(a + .004, b - .004, 8.04 - r.uniform(0, .05), 9.70, r.uniform(.036, .044), .03, vieja())
            if j != frente:
                tabla(a - .026, a + .026, 8.07, 9.15, .070, .03, tono(C["tablas"], r.uniform(.7, .95)))
    P = {s: loc(.16, s * .12, 9.66) for s in (-1, 1)}
    T = {s: loc(1.78, s * .60, 8.14) for s in (-1, 1)}
    S = {s: en_cono(s * frente * paso, zf, .02) for s in (-1, 1)}
    at = -np.array([*f, 0.]) * .5
    for s in (-1, 1):
        lado_ = np.array([*(t * s + f * .3), .3])
        q = [S[s] + (T[s] - S[s]) * k / 8 for k in range(9)]
        for k in range(8):
            pinta(M, [q[k], q[k + 1], P[s]], lado_, tono(mezcla(C["tablas"], "#7d6c59", .45 if k % 2 else .1), r.uniform(.85, 1.12)), MADERA)
        pinta(M, [S[s], P[s], CIMA], lado_, tono(C["tablas"], .9), MADERA)
        pinta(M, [S[s], T[s], T[s] + at, S[s] + at], np.array([*(-t * s), 0.]), "#2c2622", MADERA)
    clara = mezcla(C["tablas"], "#a8957b", .8)
    for k in range(13):                                                     # la visera: cada tabla monta 12 mm sobre la de abajo
        q = [[T[s] + (P[s] - T[s]) * w / 13 + Z * (.0 if w == k else .012) for s in (-1, 1)] for w in (k, k + 1)]
        pinta(M, [q[0][0], q[0][1], q[1][1], q[1][0]], [*f, 1.], tono(clara, r.uniform(.72, 1.12)), MADERA)
    pinta(M, [T[-1], T[1], T[1] - Z * .07, T[-1] - Z * .07], [*f, 0], tono(clara, .7), MADERA)
    pinta(M, [P[-1], P[1], CIMA], [*f, 1.], C["tablas"], MADERA)
    pinta(M, [S[-1] + at, S[1] + at, T[1] + at, T[-1] + at], [*f, 0.], "#0d0b0a", LISO)
    pinta(M, [S[-1], S[1], S[1] + at, S[-1] + at], Z, "#1d1917", MADERA)
    M.torno(W, [(.23, 9.56), (.17, 9.70), (.07, 9.78), (.06, 9.81), (.12, 9.85), (.14, 9.90), (.10, 9.96), (.045, 9.99), (.08, 10.02), (.095, 10.06), (.06, 10.10), (.025, 10.13), (0., 10.24)], tono(C["tablas"], .85), MADERA, 10, duro=None)


def soga(M, a, b, cae, r, col, n=6, lados=4, mat=HIERRO):
    q = [a + (b - a) * k / n - Z * cae * 4 * k / n * (1 - k / n) for k in range(n + 1)]
    for k in range(n):
        M.barra(q[k], q[k + 1], r, col[k % len(col)], mat, lados, tapas=False)


def aspas_cerca(M):
    c = C["palo"]
    palo(M, B - EJE * 1.6, B, .24, .24, c, 8, False)
    M.barra(B - EJE * .46, B - EJE * .30, .46, "#5f564d", MADERA, 20, duro=40)
    M.barra(B - EJE * .30, B - EJE * .285, .30, "#4a4440", HIERRO, 16, duro=40)
    palo(M, B - EJE * .22, B + EJE * .20, .46, .42, c, 12)
    palo(M, B + EJE * .20, B + EJE * .26, .40, .38, "#4a4440", 12, True, HIERRO)
    r = np.random.default_rng(9)
    for i, q in enumerate(PUNTAS):
        d, k = uni(q - B), EJE * ((i % 4) - 1.5) * .016                     # cada palo cruza el buje a una hondura distinta
        palo(M, B + k, q, .20, .105, tono(c, r.uniform(.9, 1.2)))
        palo(M, B + k + d * .25, B + k * .8 + d * 1.5, .24, .205, tono(c, 1.35))      # el refuerzo junto al buje
        for x, g in ((.60, .26), (1.30, .24), (6.62, .14)):
            e = B + k * (1 - x / 6.9)
            palo(M, e + d * (x - .03), e + d * (x + .03), g, g, "#57504a", 4, True, HIERRO)
        b = PUNTAS[(i + 1) % 8]
        if i in (3, 4):
            soga(M, q, b, .45, .034, ("#c9a75a", "#3a352e"), 18, 5, TELA)
        else:
            soga(M, q, b, .07, .013, ("#4a443e",), 3, 3)
        soga(M, q, PICO, .10, .013, ("#4a443e",), 3, 3)
    palo(M, B + EJE * .2, PICO, .15, .10, c)
    palo(M, PICO - EJE * .16, PICO - EJE * .08, .14, .14, "#57504a", 4, True, HIERRO)


# ---------------------------------------------------------------- lo de cerca: maderos viejos, tejas, uralita y las casas
def bloque(M, c, u, v, w, col, mat=MADERA, quita=()):
    """Caja de medios lados u, v, w en cualquier orden de mano."""
    u, v, w = (np.asarray(q, float) for q in (u, v, w))
    M.caja(c, u, v if np.cross(u, v) @ w > 0 else -v, w, col, mat, quita)


def trastos(M):
    """El montón de maderos viejos y los palés al pie de la torre, al sureste (foto de 2019)."""
    r = np.random.default_rng(3)
    c = W + rumbo(134) * 3.0
    for k in range(11):
        a = c + r.normal(0, .35, 2)
        d = np.array([*(rumbo(r.uniform(0, 360)) * r.uniform(.2, .7)), r.uniform(.3, 1.0)])
        palo(M, (*a, -.05), np.array([*a, -.05]) + d, r.uniform(.08, .20), r.uniform(.05, .12), tono(C["palo"], r.uniform(.9, 1.7)))
    for g, w, giro in ((158, 3.0, 8), (134, 3.25, -5), (112, 3.1, 4)):       # tres palés
        q = np.array([*(W + rumbo(g) * w), 0.])
        u, v_ = np.array([*rumbo(g + 90 + giro), 0.]), np.array([*rumbo(g + giro), 0.])
        for k in range(6):
            bloque(M, q + Z * .125 + v_ * (k - 2.5) * .17, u * .6, v_ * .055, Z * .011, tono("#8a7a66", r.uniform(.75, 1.1)))
        for k in (-1, 0, 1):
            bloque(M, q + Z * .055 + u * k * .52, u * .045, v_ * .48, Z * .055, "#6f6252", MADERA, (5,))


def bocas(M, a, b, sube, col, paso=.21, r=.075):
    """La fila de tejas curvas del alero: medios tubos que asoman, con la boca de mortero."""
    a, b, sube = (np.asarray(q, float) for q in (a, b, sube))
    L_ = float(np.linalg.norm(b - a))
    u = (b - a) / L_
    s = uni(sube - u * (sube @ u))
    n = np.cross(u, s)
    n = n if n[2] > 0 else -n
    an = [(math.cos(q), math.sin(q)) for q in np.linspace(0, math.pi, 5)][::1 if np.cross(u, n) @ s > 0 else -1]
    k, g = max(2, int(L_ / paso)), np.random.default_rng(int(L_ * 100))
    for i in range(k):
        c = a + u * L_ * (i + .5) / k - s * .05
        A_ = [[c + s * d + u * x * r * w + n * (y * r * w + .006) for x, y in an] for d, w in ((0., 1.), (.40, .84))]
        M.loft(A_, tono(col, g.uniform(.78, 1.16)), TEJA, cierra=False, duro=None)
        pinta(M, A_[0], -s, "#d3c8b6")


def faldon(al0, al1, cu0, cu1, z0, z1, alero, vuelo=.0):
    """Las cuatro esquinas de un faldón, con su alero y su vuelo: alero 0-1, cumbrera 1-0."""
    al0, al1, cu0, cu1 = (np.asarray(q, float) for q in (al0, al1, cu0, cu1))
    r = []
    for s in (-vuelo, 1 + vuelo):
        al, cu = al0 + (al1 - al0) * s, cu0 + (cu1 - cu0) * s
        run = float(np.hypot(*(al - cu)))
        r.append((np.array([*(al + (al - cu) / run * alero), z0 - (z1 - z0) / run * alero]), np.array([*cu, z1])))
    return r[0][0], r[1][0], r[1][1], r[0][1]


def una_agua(M, e, col, mat, canto=.09, filo=None):
    """Losa de un tejado de una sola agua: cara, cantos y lo que se ve por debajo. e: lo que da faldon()."""
    b, fuera = -Z * canto, e[0] - e[3]
    filo = filo or tono(col, .7)
    M.agua(e, col, mat)
    pinta(M, [q + b for q in e], -Z, "#d9d1c3")
    for i, n_ in ((0, fuera), (1, e[1] - e[0]), (2, -fuera), (3, e[0] - e[1])):
        j = (i + 1) % 4
        pinta(M, [e[i] + b, e[j] + b, e[j], e[i]], [n_[0], n_[1], 0], filo, HORMIGON)


def uralita(M, a, b, c, d, col, onda=.30, alto=.032):
    """Chapa ondulada de fibrocemento sobre el faldón a-b (alero), c-d (cumbrera)."""
    if np.cross(b - a, d - a)[2] < 0:
        a, b, c, d = b, a, d, c
    n_ = uni(np.cross(b - a, d - a))
    k = int(np.linalg.norm(b - a) / onda)
    q = [((i + e) / k, h) for i in range(k) for e, h in ((0, 0), (.5, 1))] + [(1., 0)]
    M.loft([[p0 + (p1 - p0) * s + n_ * (.018 + h * alto) for s, h in q] for p0, p1 in ((a, b), (d, c))], col, LISO, cierra=False, duro=None)


def casas_cerca(M):
    cal = C["cal"]
    v = V["nave larga"]
    (sw, se, ne, nw), (rs, rn) = np.array(v["poligono"]), np.array(v["cumbrera"])
    tejado(M, v["poligono"], *v["z"], v["cumbrera"], v["alero"], tono(C["uralita"], .8), cal, mat=LISO)
    for al0, al1 in ((sw, nw), (se, ne)):
        uralita(M, *faldon(al0, al1, rs, rn, *v["z"], v["alero"] + .03, .012), C["uralita"])
    M.barra((*rs, v["z"][1] + .03), (*rn, v["z"][1] + .03), .085, tono(C["uralita"], .92), LISO, 6)
    v = V["colgadizo de la nave"]
    sw, se, ne, nw = np.array(v["poligono"])
    una_agua(M, faldon(sw, nw, se, ne, *v["z"], v["alero"], .010), tono(C["uralita"], .8), LISO)
    uralita(M, *faldon(sw, nw, se, ne, *v["z"], v["alero"] + .03, .012), C["uralita"])
    z0, z1 = v["z"]
    L1, L2 = math.dist(sw, se), math.dist(ne, nw)
    o.muros.append(Muro(sw, se, -.5, z1, cal, ENLUCIDO, perfil=[(0, -.5), (L1, -.5), (L1, z1), (0, z0)], de={}))      # los hastiales enteros, para poder abrir la puerta
    o.muros.append(Muro(ne, nw, -.5, z1, cal, ENLUCIDO, perfil=[(0, -.5), (L2, -.5), (L2, z0), (0, z1)], de={}))
    o.muros.append(Muro(nw, sw, -.5, z0, cal, ENLUCIDO, de={}))
    P = Plano(sw, se)
    for k in range(6):                                                      # las puntas de los rollizos, encaladas, bajo la uralita
        x = L1 * (.10 + .155 * k)
        P.caja(M, [x - .055, x + .055], [-.13, .02], [z0 + (z1 - z0) * x / L1 - .21, z0 + (z1 - z0) * x / L1 - .10], tono(cal, .95), ENLUCIDO, ("fondo",))
    # la casita de delante: cornisa, bocas de teja y un roto
    v = V["casita de delante"]
    a, b = np.array(v["poligono"][1]), np.array(v["poligono"][2])
    c = np.array(v["cumbrera"])
    e = faldon(a, b, c[0], c[1], *v["z"], .07, .012)
    una_agua(M, e, C["teja_vieja"], TEJA)
    (z0, z1), q = v["z"], np.array(v["poligono"])
    for l in ([(*q[0], z0), (*q[1], z0), (*q[0], z1)], [(*q[2], z0), (*q[3], z0), (*q[3], z1)], [(*q[3], z0), (*q[0], z0), (*q[0], z1 - .10), (*q[3], z1 - .10)]):
        m = np.mean(l, 0)
        pinta(M, l, [*(m[:2] - q.mean(0)), 0] if len(l) == 4 else [*((np.array(l[0]) + l[1])[:2] / 2 - q.mean(0)), 0], cal)
    bocas(M, e[0] + Z * .01, e[1] + Z * .01, e[3] - e[0], C["teja_vieja"])
    P = Plano(a, b)
    P.caja(M, [-.05, P.L + .05], [-.04, .02], [3.12, 3.22], cal, ENLUCIDO, ("fondo",))
    r = np.random.default_rng(21)
    for x, z, w, h in ((.7, .75, .7, .28), (1.5, .55, .5, .2), (3.6, .25, .9, .4)):
        P.figura(M, roto([(x + i, z + j) for i, j in lasca(r, w, h, 8)], r, ((.10, .02),)).intersection(box(0, -.3, P.L, 3)), -.008, "#a9a69e", ENLUCIDO)
    # la casita naranja
    tejado_naranja(M, True)
    S = Plano((2752.9, 231.1), (2757.3, 231.9))
    S.figura(M, roto(ROTO, r, ((.20, .035), (.07, .015))).intersection(box(.05, -.3, S.L - .03, 2)), -.008, "#a09d95", ENLUCIDO)
    S.figura(M, roto([(x * .97 + .1, z + .13 if z > 0 else z) for x, z in ROTO], r, ((.3, .06),)).intersection(box(.05, -.3, S.L - .03, 2)).difference(Polygon(ROTO).buffer(.05)), -.008, mezcla(cal, "#cbb893", .35), ENLUCIDO)
    M.poli([S.p(3.17 + .065 * math.cos(q), 3.58 + .065 * math.sin(q), -.03) for q in np.linspace(0, GIRO, 9)[:-1]], "#b9a98c", LISO, S.n3)
    z0, z1 = V["casita de teja naranja"]["z"]
    for q0, q1 in ((0., 2.335), (S.L, 2.335)):                               # el borde blanco del hastial, un poco por encima de la teja
        a, b = S.p(q0, z0, .05) + Z * .03, S.p(q1, z1, .05) + Z * .03
        d = uni(b - a)
        a = a - d * .16
        bloque(M, (a + b) / 2, (b - a) / 2, S.n3 * .085, np.cross(d, S.n3) * .05, cal, ENLUCIDO)
    M.barra((2753.094, 239.725, z1 + .02), (2755.2, 231.6, z1 + .02), .085, "#cdb892", TEJA, 6)
    p.f["caras"].append({"nombre": "casita naranja por el oeste", "linea": [(2750.9, 239.2), (2752.9, 231.1)], "piezas": [{"que": "hueco", "tipo": k, "x": x, "z": z, "d": .12, "color": "madera_azul", "nota": "tablas"} for k, x, z in NARANJA]})
    # la caseta alta: tejas del alero y rotos grises abajo
    cabeza_caseta(M, 5)
    E = agranda(antihorario(V["tejado de la caseta"]["poligono"]), .1)
    m = E.mean(0)
    for i in range(4):
        a, b = np.array([*E[i], 8.49]), np.array([*E[(i + 1) % 4], 8.49])
        d = uni(b - a)
        bocas(M, a + d * .12, b - d * .12, np.array([*(m - (a + b)[:2] / 2), 1.82]), C["teja"])
    q = antihorario(V["caseta alta"]["poligono"])
    for i, x, z, w, h in ((0, 1.0, .5, 1.1, .9), (0, 2.9, .3, .8, .7), (3, .9, .4, 1.3, .8), (3, 2.6, 1.3, .5, .6), (1, 3.0, .5, .9, .9)):
        P = Plano(q[i], q[(i + 1) % 4])
        P.figura(M, roto([(x + i_, z + j_) for i_, j_ in lasca(r, w, h, 9)], r, ((.16, .035), (.07, .015))).intersection(box(.03, -.4, P.L - .03, 3)), -.008, "#aaa79f", ENLUCIDO)


def compuerta(M, a, b):
    """Muro bajo que cruza el canal, con su chapa de hierro, el husillo y una barandilla verde."""
    P = Plano(a, b)
    m, w, col = P.L / 2, .55, tono(C["muro_canal"], 1.25)
    P.caja(M, [0, m - w], [-.18, .18], [-.2, .62], col, HORMIGON, ("suelo",))
    P.caja(M, [m + w, P.L], [-.18, .18], [-.2, .62], col, HORMIGON, ("suelo",))
    P.caja(M, [m - w + .03, m + w - .03], [-.02, .02], [0., .80], C["hierro"], HIERRO, ("suelo",))
    for x in (m - w + .04, m + w - .04):
        P.caja(M, [x - .04, x + .04], [-.06, .06], [0., 1.55], C["hierro"], HIERRO, ("suelo",))
    P.caja(M, [m - w - .02, m + w + .02], [-.07, .07], [1.55, 1.65], C["hierro"], HIERRO)
    M.barra(P.p(m, .8), P.p(m, 1.95), .022, "#8a8f8c", HIERRO, 5)
    M.torno(P.p(m, 1.80), [(.17, 0.), (.19, .02), (.17, .04)], C["valla"], HIERRO, 10, duro=None)
    o.baranda(P.p(.1, 0, .16)[:2], P.p(P.L - .1, 0, .16)[:2], [.62, 1.55], C["valla"], None, "tubo tres")
    o.choque([P.p(0, 0, -.2), P.p(P.L, 0, -.2), P.p(P.L, 0, .2), P.p(0, 0, .2)], .7)


torre_cerca(M)
desconchones_cerca(M)
print("TORRE", M.tris)
tejado_cerca(M)
aspas_cerca(M)
cola(M, 8)
trastos(M)
print("MOLINO", M.tris)
casas_cerca(M)
agua(M)
compuerta(M, (2719.0, 204.0), (2726.05, 204.0))
compuerta(M, (2727.25, 224.0), (2733.45, 224.0))
print("CERCA, a mano", M.tris)
o.todo(sueltos_sin=("aspas de molino", "palo de cola", "remate", "puerta", "ventana"))
for q in p.f["suelo"]:
    if q["que"] == "balsa pequena":
        o.choque(agranda(antihorario(q["poligono"]), .28), .4)
print("CERCA", M.tris, "LEJOS", L.tris)
p.guarda(sombra="rapido" not in A)
FOTOS = {"c0": ((2738.0, 213.0), (2748.6, 219.3, 5.2), 62, (900, 900)), "c1": ((2752.5, 206.5), (2748.9, 219.4, 7.4), 40, (900, 900)), "c2": ((2741.5, 216.5), (2747.3, 219.0, 1.6), 50, (900, 900)), "c3": ((2744.0, 219.5), (2746.0, 233.0, 2.0), 62, (1200, 700)),
         "c4": ((2738.0, 226.0), (2729.5, 206.5, 5.0), 62, (900, 900)), "c5": ((2757.5, 190.5), (2750.2, 219.9, 4.6), 43, (800, 1000)), "c6": ((2768.0, 238.0), (2749.0, 224.0, 5.0), 55, (1000, 800)), "3": ((2731.5, 192.0), (2747.5, 219.0, 6.6), 52, (1000, 900)),
         "4": ((2738.0, 217.0), (2748.7, 219.2, 6.4), 60, (900, 900)), "5": ((2757.5, 190.5), (2750.2, 219.9, 4.6), 43, (800, 1000))}
for modo, cual in (("cerca", ("casas", "calado", "suelo")), ("lejos", ("lejos",))):
    if "foto" in A and modo in A:
        p.escena(cual=cual)
        for k, (desde, mira, campo, tam) in FOTOS.items():
            if k.startswith("c") == (modo == "cerca") and (k in A or not any(q in FOTOS for q in A)):
                p.foto(os.path.join(SITIOS, "mirar", "molino_quintin_%s.jpg" % k), desde, mira=mira, campo=campo, ojo=1.8, tam=tam)
        if "ficha" in A:
            fotos_de_la_ficha(p, cual=cual)
