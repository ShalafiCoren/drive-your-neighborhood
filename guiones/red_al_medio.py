# -*- coding: utf-8 -*-
"""Ningún eje de red.json por fuera de su calzada: donde el eje va pegado al bordillo o se sale, se lleva al medio de la calzada dibujada (centro y coronas).

Se corta la calzada de lado cada 3 m, a 9 m por cada lado. Los nudos se mueven con sus puntas. `ancho` pasa a ser el de la calzada dibujada. Lo que no tiene calzada a 8 m
sale en la lista. Uso: python -I red_al_medio.py [--mira]        (--mira: solo cuenta, no escribe)"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import numpy as np
import shapely
from scipy.ndimage import median_filter, uniform_filter1d
from shapely.geometry import LineString, Polygon
from shapely.strtree import STRtree

LADO = 9.0


def calzadas():
    G = []
    for d in (os.path.join(c.DATOS, "calzadas"), os.path.join(c.DATOS, "corona", "calzadas")):
        for f in os.listdir(d) if os.path.isdir(d) else ():
            if f.endswith(".json"):
                for q in c.lee_json(os.path.join(d, f)):
                    p = Polygon(q["poligono"][0], q["poligono"][1:])
                    G.append(p if p.is_valid else p.buffer(0))
    return np.array(G, dtype=object)


def cortes(P, N, A, G):
    """De cada punto, los trozos de calzada que cruza su perpendicular: listas de (t0, t1) con el eje en 0."""
    s = shapely.linestrings(np.stack([P - N * LADO, P + N * LADO], 1))
    i, j = A.query(s, predicate="intersects")
    x = shapely.intersection(s[i], G[j])
    T, k = shapely.get_parts(x, return_index=True)
    m = shapely.get_type_id(T) == 1
    T, i = T[m], i[k[m]]
    a, b = shapely.get_coordinates(shapely.get_point(T, 0)), shapely.get_coordinates(shapely.get_point(T, -1))
    ta, tb = ((a - P[i]) * N[i]).sum(1), ((b - P[i]) * N[i]).sum(1)
    r = [[] for _ in range(len(P))]
    for q, u, v in zip(i, np.minimum(ta, tb), np.maximum(ta, tb)):
        r[q].append((u, v))
    for q in r:
        q.sort()
        z = 0
        while z + 1 < len(q):
            if q[z + 1][0] - q[z][1] < .08:                       # la raya entre dos teselas
                q[z:z + 2] = [(q[z][0], max(q[z][1], q[z + 1][1]))]
            else:
                z += 1
    return r


if __name__ == "__main__":
    t0 = time.time()
    f = os.path.join(c.DATOS, "red.json")
    R = c.lee_json(f)
    G = calzadas()
    A = STRtree(G)
    PP, NN, de = [], [], []
    for k, w in enumerate(R["tramos"]):
        l = LineString(w["linea"])
        n = max(3, int(l.length / 3) + 1)
        S = np.linspace(0, l.length, n)
        P = shapely.get_coordinates(shapely.line_interpolate_point(l, S))
        a, b = shapely.get_coordinates(shapely.line_interpolate_point(l, np.maximum(S - 2, 0))), shapely.get_coordinates(shapely.line_interpolate_point(l, np.minimum(S + 2, l.length)))
        d = b - a
        d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]
        PP.append(P), NN.append(np.stack([-d[:, 1], d[:, 0]], 1)), de.append(n)
    C = cortes(np.concatenate(PP), np.concatenate(NN), A, G)
    print(len(G), "trozos de calzada,", len(C), "cortes, %.0f s" % (time.time() - t0), flush=True)
    i0, movidos, metros, sin = 0, 0, 0, []
    punta = {}
    for k, (w, P, N, n) in enumerate(zip(R["tramos"], PP, NN, de)):
        Q = C[i0:i0 + n]
        i0 += n
        d, W, hay = np.zeros(n), np.full(n, np.nan), np.zeros(n, bool)
        for z, q in enumerate(Q):
            if not q:
                continue
            u, v = min(q, key=lambda h: 0 if h[0] <= 0 <= h[1] else min(abs(h[0]), abs(h[1])))
            hay[z], W[z] = True, v - u
            libre = min(-u, v)
            if libre < min(1.3, .35 * (v - u)):                    # pegado al borde, o fuera
                d[z] = (u + v) / 2 if v - u < 12 else (u + 2.5 if -u < v else v - 2.5)
        if hay.any() and w["tipo"] != "track":
            m = W[hay & (W < 17.5)] if (hay & (W < 17.5)).any() else None
            if m is not None and m.size >= .5 * n:
                w["ancho"] = round(float(np.median(m)), 2)
        L = float(np.hypot(*np.diff(P, axis=0).T).sum())
        if hay.mean() < .7 and L > 12:
            sin.append((round(L * (1 - hay.mean())), k, w["tipo"], w["nombre"], [round(float(q)) for q in P[n // 2]]))
        if np.abs(d).max() > .15:
            d = uniform_filter1d(median_filter(d, 3, mode="nearest"), 3, mode="nearest") if n > 4 else d
            Z = P + N * d[:, None]
            w["linea"] = [[round(float(x), 2), round(float(y), 2)] for x, y in np.asarray(LineString(Z).simplify(.12).coords)]
            movidos += 1
            metros += L * float((np.abs(d) > .3).mean())
        for nodo, q in ((w["a"], 0), (w["b"], -1)):
            punta.setdefault(nodo, []).append((k, q))
    for nodo, l in punta.items():
        p = np.mean([R["tramos"][k]["linea"][q] for k, q in l], 0)
        p = [round(float(v), 2) for v in p]
        R["nodos"][nodo] = p
        for k, q in l:
            R["tramos"][k]["linea"][q] = p
    print("ejes llevados a su calzada: %d tramos, %.0f m; %.0f s" % (movidos, metros, time.time() - t0))
    dentro = [q for q in sin if -500 < q[4][0] < 1500 and -1250 < q[4][1] < 500]
    print("sin calzada a 8 m:", len(sin), "tramos; en las 50 del centro", len(dentro))
    for q in sorted(dentro, reverse=True)[:20]:
        print("  ", q)
    if "--mira" not in sys.argv:
        c.guarda_json(f, R, separators=(",", ":"))
