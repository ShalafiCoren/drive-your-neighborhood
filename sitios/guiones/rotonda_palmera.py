# -*- coding: utf-8 -*-
"""La rotonda de la palmera: anillo de adoquín rojo, bordillo azul y blanco, césped, y la jardinera azul con cicas de la que sale el mástil de seis focos."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from obra import *  # noqa: E402,F403

baja()
A = pedido()
c = [500.8, -527.1]
p = Pieza("rotonda_palmera", c, suelo=(509.6, -527.1))                      # z = 0: el asfalto junto al bordillo
M, L, Q, G, C = p.casas, p.lejos, p.calado, p.piso, p.f["colores"]

bordillo_redondo(G, M, c, 8.15, 8.42, -.12, .195, C["azul"], 1.0, 78)
corona(G, c, 6.15, 8.15, .305, .195, C["adoquin"], ACERA, 72, sem=6)
corona(G, c, 6.02, 6.15, .335, .335, C["crema"], ACERA, 64, sem=5)
muro_curvo(M, c, 6.15, .10, .335, C["crema"], ENLUCIDO, True, 64)
muro_curvo(M, c, 6.02, .10, .335, C["crema"], ENLUCIDO, False, 64)
_, z_en = loma(G, c, 6.02, .285, .635, C["cesped"], 8, 48, seco="#a5935c")
z = lambda x, y: z_en(math.hypot(x - c[0], y - c[1]))

# la jardinera azul: murete de piedra plana pintada, desconchado por abajo, y la grava blanca
g = np.random.default_rng(4)
n = 40
an = [[(c[0] + (2.3 + g.uniform(-.03, .03)) * math.cos(2 * math.pi * i / n), c[1] + (2.3 + g.uniform(-.03, .03)) * math.sin(2 * math.pi * i / n), q) for i in range(n)] for q in (.30, .52, .74, .95, 1.10)]
M.loft(an, C["azul_jardinera"], MAMPUESTO, duro=None, color=lambda i, j: C["piedra"] if i == 0 and g.uniform() < .55 else tono(C["azul_jardinera"], g.uniform(.86, 1.16)))
b = [(q[0], q[1], 1.10) for q in an[-1]]
M.loft([b, [(c[0] + (q[0] - c[0]) * .87, c[1] + (q[1] - c[1]) * .87, 1.13) for q in b], [(c[0] + (q[0] - c[0]) * .86, c[1] + (q[1] - c[1]) * .86, 1.02) for q in b]], C["azul_jardinera"], LISO, duro=30)
M.torno(c, [(1.99, 1.02), (1.2, 1.09), (.16, 1.13)], C["grava"], HORMIGON, 24)
L.cilindro(c, 2.3, .3, 1.1, C["azul_jardinera"], LISO, 12)

# el mástil y su corona de focos
M.torno(c, [(.34, 1.0), (.34, 1.16), (.17, 1.2), (.15, 1.6), (.08, 13.7), (.08, 14.1)], C["mastil"], LISO, 12, duro=30, tapa1=C["mastil"])
L.barra((*c, 1.), (*c, 14.1), .13, C["mastil"], LISO, 4, .08)
P = [(c[0] + .6 * math.cos(a), c[1] + .6 * math.sin(a), 13.75) for a in np.linspace(0, 2 * math.pi, 19)]
for u, v in zip(P[:-1], P[1:]):
    M.barra(u, v, .035, C["mastil"], LISO, 5, tapas=False)
for k in range(6):
    a = math.radians(k * 60 + 15)
    d, e = np.array([math.cos(a), math.sin(a), 0.]), np.array([-math.sin(a), math.cos(a), 0.])
    o_ = np.array([*c, 13.75])
    M.barra(o_ + d * .05, o_ + d * .85, .025, C["mastil"], LISO, 5, tapas=False)
    w = uni(d * math.cos(math.radians(28)) - np.array([0, 0, 1.]) * math.sin(math.radians(28)))
    u = np.cross(w, e)
    q = o_ + d * 1.02 + np.array([0, 0, .10])
    M.caja(q, w * .30, e * .175, np.cross(w, e) * .06, "#8b9296", LISO)
    M.poli([q - np.cross(w, e) * .064 * (1 if np.cross(w, e)[2] > 0 else -1) + w * i * .26 + e * j * .15 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "#eef1f0", LISO, -np.cross(w, e) * (1 if np.cross(w, e)[2] > 0 else -1))
    L.caja(q, w * .30, e * .175, np.cross(w, e) * .08, "#8b9296", LISO)

# la raya blanca del asfalto
corona(G, c, 8.98, 9.13, .012, .012, C["raya"], PINTURA, 72)

# la estrelitzia que parece una palmera: tronco pelado y abanico de hojas anchas; las otras matas, sin tronco
def hoja(b, g_, largo, ancho, sube, cae, col):
    """Una hoja de pala: tallo que sube y se arquea, y la pala rajada en los bordes."""
    d = np.array([*rumbo(g_), 0.])
    s = np.array([d[1], -d[0], 0.])
    b = np.asarray(b, float)
    e = [b + d * (largo * u * (.35 + .5 * u)) + np.array([0, 0, sube * u - cae * u ** 2.4]) for u in np.linspace(0, 1, 9)]
    M.barra(e[0], e[3], .022, tono(col, .9), LISO, 4, .016, tapas=False)
    w = [.05, .72, 1., .95, .62, .06]
    m = e[3:]
    for lado in (1, -1):
        for cara_ in (1, -1):
            an_ = [[q + np.array([0, 0, .004 * cara_]), q + s * lado * ancho * k + np.array([0, 0, (.10 - .02 * i) + .004 * cara_])] for i, (q, k) in enumerate(zip(m, w))]
            M.loft([a_[::lado * cara_] for a_ in an_], col, HOJA if False else TELA, cierra=False, duro=None)

for q in p.f["plantas"]:
    x, y = q["sitio"]
    b = z(x, y) if q["que"] != "cica" else 1.0
    r = np.random.default_rng(int(x * 100) % 9973)
    if q["que"] == "estrelitzia gigante":
        M.loft([[(x + .10 * k + .05 * math.sin(h * 1.3) + .11 * f * math.cos(t), y + .03 * h * .3 + .11 * f * math.sin(t), b + h) for t in np.linspace(0, 2 * math.pi, 9)[:-1]] for h, k, f in ((-.1, 0, 1.2), (.6, .3, 1.), (1.6, .2, .95), (2.6, .5, .9), (3.1, .6, .85))], q["tronco"], MADERA)
        for i in range(12):
            hoja((x + .08, y + .02, b + 2.95), i * 30 + r.uniform(-9, 9), r.uniform(1.5, 2.0), r.uniform(.24, .32), r.uniform(1.5, 2.1) if i % 2 else r.uniform(.8, 1.2), r.uniform(.3, .8), C["hoja_seca"] if i in (4, 9) else tono(C["hoja_ancha"], r.uniform(.85, 1.15)))
        L.barra((x, y, b), (x, y, b + 3.1), .11, q["tronco"], LISO, 4)
        for i in range(5):
            d = np.array([*rumbo(i * 72), 0])
            e = np.array([x, y, b + 3.])
            for k in (1, -1):
                L.quad(*[e, e + d * .9 + (d[1] * .3, -d[0] * .3, .9), e + d * 1.3 + (0, 0, 1.3), e + d * .9 + (-d[1] * .3, d[0] * .3, .9)][::k], C["hoja_ancha"], LISO)
    elif q["que"] == "mata de estrelitzia":
        for i in range(16):
            a = r.uniform(0, 360)
            o_ = rumbo(a) * r.uniform(.05, .35) * q["copa"] / 2
            h = q["alto"] * r.uniform(.62, 1.02)
            hoja((x + o_[0], y + o_[1], b), a + r.uniform(-25, 25), h * r.uniform(.45, .75), h * r.uniform(.10, .14), h, h * r.uniform(.05, .3), C["hoja_seca"] if i % 5 == 4 else tono(C["hoja_ancha"], r.uniform(.8, 1.15)))
    elif q["que"] == "cica":
        p.plantas.append([x, y, 1.9, 2.0, "cica", 1.0])
    elif q["que"] == "arbusto":
        p.plantas.append([x, y, 1.0, .9, "bola", b - .02])
    elif q["que"] == "arbolito":
        M.barra((x, y, b), (x, y, b + 1.4), .015, "#8d8472", MADERA, 4)

# la rotonda está en cuesta (36 cm de lado a lado): todo sigue el terreno del mapa, que mide altura_de.py
import json  # noqa: E402
with open(os.path.join(SITIOS, "mirar", "z_rotonda_palmera.json")) as f_:
    T_ = json.load(f_)
W_ = np.array(T_["terreno"])


def terreno(x, y):
    dx, dy = np.asarray(x, float) - c[0], np.asarray(y, float) - c[1]
    r = np.clip(np.hypot(dx, dy) / .25, 0, len(W_) - 1.001)
    a = (np.degrees(np.arctan2(dx, dy)) % 360) / 5.
    i, j = r.astype(int), a.astype(int) % 72
    u, v = r - i, a - np.floor(a)
    k = (j + 1) % 72
    return (W_[i, j] * (1 - v) + W_[i, k] * v) * (1 - u) + (W_[i + 1, j] * (1 - v) + W_[i + 1, k] * v) * u


T0 = float(terreno(np.array([509.6]), np.array([-527.1]))[0])
for m in (M, L, Q, G):
    for q in m.l:
        q[0][:, 2] += terreno(q[0][:, 0], q[0][:, 1]) - T0
for q in p.plantas:
    q[5] += float(terreno(np.array([q[0]]), np.array([q[1]]))[0]) - T0
p.quita.append(circulo(c, 8.3, 28))
p.choca.append((circulo(c, 2.3, 14), 1.1))
p.guarda(sombra="rapido" not in A, loma=dict(centro=c, radio=6.02, base=.25, alto=.60))
if "foto" in A:
    p.escena()
    S = os.path.join(SITIOS, "mirar")
    p.foto(os.path.join(S, "palmera_0.jpg"), (483.5, -533.), 71, 4, 62, 1.5)
    p.foto(os.path.join(S, "palmera_1.jpg"), (510., -540.), 325, 8, 70, 1.5)
