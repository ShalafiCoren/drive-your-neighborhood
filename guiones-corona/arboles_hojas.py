# -*- coding: utf-8 -*-
"""Hojas de recortes de 14 m, numerados, de lo que dice (o no dice) la red en las coronas, para nombrarlos a ojo y volver a enseñarle.

Uso: python -I arboles_hojas.py palmeras|dudas|olvidos cuantos semilla nombre      escribe comprobar\\arboles_corona\\<nombre>_<hoja>.jpg y <nombre>.json (número -> sitio, radio)"""
import glob
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arboles_ver as V
import comun as c
import coronas as Q
import numpy as np
import cv2
from scipy.spatial import cKDTree

VER = os.path.join(c.MIRAR, "arboles_corona")
LADO, K, COL, FIL = 14., 11, 12, 9


def red(corte=0):
    L = []
    for f in sorted(glob.glob(os.path.join(V.HECHO, "red_[0-9]*_[0-9]*.json"))):
        L += [t for t in c.lee_json(f) if t[3] >= corte]
    return np.array(L)


def hojas(S, nombre, radio=True):
    """S: [(x, y, R, texto)]"""
    n, idx = int(LADO * K), {}
    # por kilómetros, para no leer la foto mil veces
    S = sorted(S, key=lambda t: (t[0] // 1000, t[1] // 1000, t[1], t[0]))
    for h in range(0, len(S), COL * FIL):
        filas = []
        for f in range(h, min(h + COL * FIL, len(S)), COL):
            fila = []
            for i in range(f, f + COL):
                if i >= len(S):
                    fila.append(np.zeros((n + 4, n + 4, 3), np.uint8))
                    continue
                x, y, R, tx = S[i]
                im = cv2.resize(V.trozo(x - LADO / 2, y - LADO / 2, x + LADO / 2, y + LADO / 2, .2), (n, n), interpolation=cv2.INTER_CUBIC)
                im = cv2.convertScaleAbs(im, alpha=1.25, beta=6)
                if radio:
                    cv2.circle(im, (n // 2, n // 2), int(R * K), (0, 255, 255), 1)
                for t, p in ((str(i), (3, 13)), (tx, (n - 8 * len(tx) - 4, 13))):
                    cv2.putText(im, t, p, 0, .43, (0, 0, 0), 3)
                    cv2.putText(im, t, p, 0, .43, (255, 255, 255), 1)
                fila.append(cv2.copyMakeBorder(im, 2, 2, 2, 2, cv2.BORDER_CONSTANT))
                idx[i] = [round(float(x), 2), round(float(y), 2), round(float(R), 2)]
            filas.append(np.hstack(fila))
        cv2.imencode(".jpg", np.vstack(filas), [1, 86])[1].tofile(os.path.join(VER, "%s_%d.jpg" % (nombre, h // (COL * FIL))))
    c.guarda_json(os.path.join(VER, nombre + ".json"), idx)
    print(len(S), "recortes")


if __name__ == "__main__":
    que, cuantos, semilla, nombre = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    g = np.random.default_rng(semilla)
    L = red()
    cam = [q for f in glob.glob(os.path.join(V.HECHO, "campos_[123]_*.json")) for q in c.lee_json(f) if q["vale"]]
    import shapely
    H = shapely.union_all([shapely.Polygon(p[0], p[1:]).buffer(1) for q in cam for p in q["poligonos"]])
    shapely.prepare(H)
    fuera = ~shapely.contains_xy(H, L[:, 0], L[:, 1])
    k = np.array([Q.corona_de(*c.tesela(x, y)) or 0 for x, y in L[:, :2]])
    if que == "palmeras":
        m = fuera & (k > 0) & (L[:, 5] > .25) & (L[:, 3] > .15)
        S = [(t[0], t[1], t[2], "%.0f %.0f" % (100 * t[3], 100 * t[5])) for t in L[m]]
    elif que == "dudas":
        m = fuera & (k > 0) & (L[:, 5] <= .25) & (L[:, 3] > .15) & (L[:, 3] < .42)
        S = [(t[0], t[1], t[2], "%.0f" % (100 * t[3])) for t in L[m]]
    else:
        T = []
        for q in (1, 2, 3):
            for i, j in Q.teselas(q):
                f = os.path.join(V.HECHO, c.nombre(i, j) + ".json")
                T += [t for t in (c.lee_json(f) if os.path.exists(f) else []) if t["R"] > 1.1 and t["a"] < -1.6 and t["grano"] > 3 and t["larga"] < 2.4]
        P = np.array([(t["x"], t["y"]) for t in T])
        d = cKDTree(L[:, :2]).query(P)[0]
        ok = (d > np.maximum(1.5, [t["R"] for t in T])) & ~shapely.contains_xy(H, P[:, 0], P[:, 1])
        S = [(t["x"], t["y"], t["R"], "%s" % (t["h16"] or t["h09"] or "-")) for t, q in zip(T, ok) if q]
    print(len(S), "de donde elegir")
    if len(S) > cuantos:
        S = [S[i] for i in g.choice(len(S), cuantos, replace=False)]
    hojas(S, nombre)
