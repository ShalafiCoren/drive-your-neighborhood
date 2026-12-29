# -*- coding: utf-8 -*-
"""Por dónde circulan los coches de la avenida: suelo\\trafico.json, un circuito cerrado con un punto por metro.

    python -I haz_trafico.py [--datos ..\\datos] [--dibuja FICHERO.json]

Va por el carril de la derecha de la calle principal, de una rotonda a la otra y vuelta. El carril sale de la raya pintada del centro donde la hay, y si no, del eje del mapa; luego se
comprueba con los bordillos del juego que el coche cabe entero. Con cada punto van la altura del suelo y los m/s a los que se toma; aparte, las líneas donde se para si el semáforo no está verde.
Lo lee src\\barrio\\trafico.ts. Tiene que ir detrás de haz_suelo.py. Tarda dos segundos."""
import argparse
import heapq
import json
import math
import os
import re
import sys

import numpy as np
from scipy.spatial import cKDTree

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from haz_cosas import pon, read_pack  # noqa: E402
from haz_suelo import Mapa, Pisa  # noqa: E402

# seis coches: modelo y color (0 blanco, 1 gris, 2 negro, 3 azul, 4 rojo, 5 plata)
QUIENES = [("golf", 3), ("furgo", 0), ("urban", 5), ("ace", 4), ("dosmil8", 1), ("tres", 0)]
CALLE = "Avenida del Mirador"                                      # la que tiene que llevar el tráfico
VA = {"trunk", "primary", "secondary", "tertiary", "primary_link", "secondary_link"}          # el anillo de la rotonda del oeste es de la carretera
RAPIDO, DE_LADO = 40 / 3.6, 2.2                                    # m/s en recta, y m/s² de lado en las curvas
CARRIL = 1.75                                                      # del centro pintado al centro del carril, m
MEDIO = .95                                                        # medio coche, m
JUNTOS = 3.1                                                       # lo que se separan los centros de dos coches que se cruzan, m


def suave(v, sigma, cerrado=True):
    k = np.arange(-int(4 * sigma), int(4 * sigma) + 1)
    w = np.exp(-.5 * (k / sigma) ** 2)
    w /= w.sum()
    return sum(p * np.roll(v, q) for p, q in zip(w, k)) if cerrado else np.convolve(np.pad(v, len(k) // 2, "edge"), w, "valid")


def circuito(red):
    """Los tramos del circuito, cada uno con su sentido: [(tramo, 1 = de a hacia b)…]."""
    T = red["tramos"]
    vale = [i for i, t in enumerate(T) if t["tipo"] in VA]
    sale = {}
    for i in vale:
        t = T[i]
        sale.setdefault(t["a"], []).append((i, 1))
        if not t.get("sentido"):
            sale.setdefault(t["b"], []).append((i, -1))
    largo = {i: sum(math.dist(p[:2], q[:2]) for p, q in zip(T[i]["linea"], T[i]["linea"][1:])) for i in vale}
    fin = lambda e: T[e[0]]["b" if e[1] > 0 else "a"]

    def ve(de, a, tope=6000):
        """Camino más corto de un tramo a otro (los dos con su sentido), sin darse la vuelta en ninguno."""
        D, de_, Q = {de: 0.0}, {}, [(0.0, de)]
        while Q:
            d, e = heapq.heappop(Q)
            if d > D[e] or d > tope:
                continue
            if e in a and e != de:
                s = [e]
                while s[-1] != de:
                    s.append(de_[s[-1]])
                return s[::-1]
            for f in sale.get(fin(e), ()):
                if f[0] == e[0]:
                    continue
                n = d + largo[f[0]]
                if n < D.get(f, 1e9):
                    D[f], de_[f] = n, e
                    heapq.heappush(Q, (n, f))
        return None
    # los dos cabos de la calle: el circuito va de uno al otro siguiendo la calle principal hasta una rotonda (un nudo con tramos de un sentido)
    mia = [i for i in vale if T[i].get("nombre") == CALLE and not T[i].get("sentido") and T[i]["tipo"] == "primary"]
    e = max(((i, s) for i in mia for s in (1, -1)), key=lambda q: T[q[0]]["linea"][0 if q[1] > 0 else -1][0])     # el que más al este empieza, yendo hacia el oeste
    ida = [e]
    while True:
        s = [f for f in sale.get(fin(ida[-1]), ()) if f[0] != ida[-1][0] and T[f[0]]["tipo"] == T[e[0]]["tipo"]]
        if len(s) != 1 or T[s[0][0]].get("sentido"):
            break
        ida.append(s[0])
    vuelta = [(i, -s) for i, s in ida[::-1]]
    a, b = ve(ida[-1], {vuelta[0]}), ve(vuelta[-1], {ida[0]})
    if not a or not b:
        raise SystemExit("no hay manera de dar la vuelta en %s" % ("el oeste" if not a else "el este"))
    return ida + a[1:-1] + vuelta + b[1:-1]


def main():
    q = argparse.ArgumentParser()
    q.add_argument("--datos", default=os.path.join(AQUI, "..", "datos"))
    q.add_argument("--sale", default=AQUI)
    q.add_argument("--dibuja")
    o = q.parse_args()
    with open(os.path.join(o.datos, "red.json"), encoding="utf-8") as h:
        red = json.load(h)
    m, P = Mapa(o.datos), Pisa(o.sale)
    C = circuito(red)
    X, Y, D = [], [], []                                          # el eje, punto a punto, y cuánto a la derecha va el carril
    for i, s in C:
        t = red["tramos"][i]
        L = np.array([p[:2] for p in t["linea"]], float)[::s]
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]
        k = np.arange(0, max(d[-1], 1) - .25, .5)
        X.append(np.interp(k, d, L[:, 0])), Y.append(np.interp(k, d, L[:, 1])), D.append(np.full(len(k), 0.0 if t.get("sentido") else 1.0))
    X, Y, D = map(np.concatenate, (X, Y, D))
    x, y = suave(X, 5), suave(Y, 5)                                # medio metro por punto: esquinas de unos 5 m
    # ---- el centro pintado: cuánto a la derecha del eje del mapa cae
    ejes, paradas = [], []
    for t in m.teselas:
        for w in m.capa("marcas", t):
            if w.get("linea") and w.get("tipo") in ("eje", "separador", "stop"):
                L = np.array(w["linea"], float)[:, :2]
                (paradas if w["tipo"] == "stop" else ejes).append(L)
    puntos = [np.column_stack([np.interp(np.arange(0, d[-1], .5), d, L[:, j]) for j in (0, 1)]) for L in ejes for d in [np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]] if d[-1] > 4]
    E = np.concatenate(puntos) if puntos else np.zeros((0, 2))
    tx, ty = np.gradient(x), np.gradient(y)
    l = np.hypot(tx, ty)
    tx, ty = tx / l, ty / l
    nx, ny = ty, -tx                                               # la derecha de quien va
    pinta = np.full(len(x), np.nan)
    for i in range(len(x)):
        a, b = E[:, 0] - x[i], E[:, 1] - y[i]
        k = np.flatnonzero((np.abs(a * tx[i] + b * ty[i]) < .6) & (np.abs(a * nx[i] + b * ny[i]) < 3.2))
        if len(k) and D[i]:
            u = a[k] * nx[i] + b[k] * ny[i]
            pinta[i] = u[np.abs(u).argmin()]
    sabe = np.isfinite(pinta)
    n = np.arange(len(x))
    eje = np.where(D > 0, np.interp(n, n[sabe], pinta[sabe], period=len(x)) if sabe.any() else 0.0, 0.0)
    lejos = np.abs((n[:, None] - n[sabe][None, :][:, ::8] + len(x) // 2) % len(x) - len(x) // 2).min(1) if sabe.any() else n * 0 + 999
    eje *= np.clip(1 - (lejos - 20) / 40, 0, 1)                    # a más de 10 m de una raya pintada, poco a poco, el eje del mapa
    d = suave(eje + CARRIL * D, 9)
    # ---- que quepa: entre los bordillos del juego, y sin rozar al que viene por el otro carril (donde la calle se abre para entrar en una rotonda, los dos ejes del mapa se juntan)
    for _ in range(60):
        px, py = x + nx * d, y + ny * d
        aparta = np.zeros(len(d))
        for i, V in enumerate(cKDTree(np.column_stack([px, py])).query_ball_point(np.column_stack([px, py]), JUNTOS)):
            V = np.array(V)
            V = V[(np.abs((V - i + len(d) // 2) % len(d) - len(d) // 2) > 30) & (tx[V] * tx[i] + ty[V] * ty[i] < -.3)]
            if len(V):
                aparta[i] = min(.15, (JUNTOS - np.hypot(px[V] - px[i], py[V] - py[i]).min()) / 2 + .01)
        der, izq = P.borde(px + nx * MEDIO, py + ny * MEDIO), P.borde(px - nx * MEDIO, py - ny * MEDIO)
        mueve = np.where((der > -.25) & (izq < -.45), -.12, np.where((izq > -.25) & (der < -.45), .12, 0))
        mueve = np.where((aparta > .02) & (der < -.3), aparta, mueve)
        if not mueve.any():
            break
        d = suave(d + mueve, 4)
    px, py = x + nx * d, y + ny * d
    # ---- un punto por metro, cerrado
    s = np.r_[0, np.cumsum(np.hypot(np.diff(np.r_[px, px[0]]), np.diff(np.r_[py, py[0]])))]
    N = int(round(s[-1]))
    k = np.arange(N) * s[-1] / N
    px, py = np.interp(k, s, np.r_[px, px[0]]), np.interp(k, s, np.r_[py, py[0]])
    px, py = suave(px, 1.5), suave(py, 1.5)
    h = np.unwrap(np.arctan2(np.roll(px, -1) - np.roll(px, 1), np.roll(py, -1) - np.roll(py, 1)))
    curva = suave(np.abs((np.roll(h, -3) - np.roll(h, 3) + math.pi) % (2 * math.pi) - math.pi) / 6, 2)
    v = np.minimum(RAPIDO, np.sqrt(DE_LADO / np.maximum(curva, 1e-4)))
    for _ in range(2):                                            # llega frenando con calma: 1,6 m/s²
        for i in range(N - 1, -1, -1):
            v[i] = min(v[i], math.sqrt(v[(i + 1) % N] ** 2 + 2 * 1.6))
    z = suave(P.terreno(px, py), 1.5)
    # ---- dónde se para: las líneas de detención que cruza, si hay un semáforo que mira a quien llega
    luces = [(q["x"], q["y"], math.radians(q.get("rumbo", 0)), int(q.get("grupo", 0))) for f in os.listdir(os.path.join(o.datos, "calles")) if f.endswith(".json") for q in json.load(open(os.path.join(o.datos, "calles", f), encoding="utf-8")).get("cosas", ()) if re.match("sem[aá]foro_brazo", str(q.get("que"))) and "x" in q]
    para = []
    for L in paradas:
        mx, my = L.mean(0)
        r = np.hypot(px - mx, py - my)
        i = int(r.argmin())
        u = (L[-1] - L[0]) / max(np.hypot(*(L[-1] - L[0])), 1e-6)
        if r[i] > 2.6 or abs(u[0] * math.sin(h[i]) + u[1] * math.cos(h[i])) > .5:
            continue
        g = [w for w in luces if math.hypot(w[0] - mx, w[1] - my) < 22 and math.cos(w[2] - h[i]) < -.7]
        if g:
            para.append([i, min(g, key=lambda w: math.hypot(w[0] - mx, w[1] - my))[3]])
    para = sorted({(i, g) for i, g in para})
    lx, ly = np.cos(h), -np.sin(h)
    der, izq = P.borde(px + lx * MEDIO, py + ly * MEDIO), P.borde(px - lx * MEDIO, py - ly * MEDIO)
    mal = np.flatnonzero(np.maximum(der, izq) > -.02)
    A = cKDTree(np.column_stack([px, py]))
    cruce = min((math.dist((px[i], py[i]), (px[j], py[j])) for i, V in enumerate(A.query_ball_point(A.data, 6)) for j in V if abs((j - i + N // 2) % N - N // 2) > 15), default=9)
    print("al cruzarse, los centros de dos coches pasan a %.2f m" % cruce)
    print("circuito de %d m por %d tramos; a %.0f km/h de media y %.0f en lo más cerrado; %d metros con la raya del centro vista; %d semáforos; %d metros con una rueda fuera de la calzada%s" % (N, len(C), 3.6 / np.mean(1 / v), 3.6 * v.min(), int(sabe.sum() / 2), len(para), len(mal), ", por (%.0f, %.0f)" % (px[mal[0]], py[mal[0]]) if len(mal) else ""))
    M = {q["nombre"]: (k, q) for k, q in enumerate(read_pack(os.path.join(o.sale, "coches.pack"))[0]["modelos"])}
    coches = [[k, color, round(q["centro"] + q["largo"] / 2, 3), round(q["largo"] / 2 - q["centro"], 3), round(q["ancho"] / 2, 3), round(q["alto"], 2), q["batalla"], round(q["radio"], 3)] for n, color in QUIENES for k, q in [M[n]]]
    f = os.path.join(o.sale, "suelo", "trafico.json")
    with open(f + ".nuevo", "w", encoding="utf-8") as g:
        json.dump(dict(metro=round(float(s[-1] / N), 5), x=[round(float(q), 2) for q in px], y=[round(float(q), 2) for q in py], z=[round(float(q), 3) for q in z], v=[round(float(q), 2) for q in v], paradas=[list(q) for q in para], coches=coches), g, separators=(",", ":"))
    pon(f + ".nuevo", f)
    if o.dibuja:
        json.dump([[float(a), float(b), float(c)] for a, b, c in zip(px, py, v)], open(o.dibuja, "w"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
