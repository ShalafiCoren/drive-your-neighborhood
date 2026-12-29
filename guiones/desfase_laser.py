# -*- coding: utf-8 -*-
"""¿Quién está corrido, el Catastro o la foto? El láser es el árbitro: para cada zona, el desplazamiento de las casas del Catastro que mejor separa los puntos altos (tejado) de los bajos (suelo).
Uso: python -I desfase_laser.py x0 y0 x1 y1 paso     (zonas de `paso` metros)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import numpy as np
import shapely
from shapely.geometry import box
from tejados import nube
from terreno import Terreno

x0, y0, x1, y1, paso = [float(v) for v in sys.argv[1:6]]
s, _ = K.lee()
Z = Terreno()
xyz, cl = nube()
m = (xyz[:, 0] > x0 - 5) & (xyz[:, 0] < x1 + 5) & (xyz[:, 1] > y0 - 5) & (xyz[:, 1] < y1 + 5) & ~np.isin(cl, (3, 4, 5))
xyz = xyz[m]
h = xyz[:, 2] - Z(xyz[:, 0], xyz[:, 1])
G = [(p["g"], p["plantas"]) for ref, v in s["partes"].items() for p in v if p["g"].intersects(box(x0, y0, x1, y1))]
con = shapely.union_all([g for g, n in G if n > 0])
y = y1 - paso
while y >= y0 - .1:
    fila = []
    x = x0
    while x < x1 - .1:
        q = box(x, y, x + paso, y + paso)
        casas = con.intersection(q.buffer(4))
        k = (xyz[:, 0] > x) & (xyz[:, 0] < x + paso) & (xyz[:, 1] > y) & (xyz[:, 1] < y + paso) & ((h > 2.3) | (h < .7)) & (h < 14)
        P, alto = xyz[k, :2], h[k] > 2.3
        if casas.area < .08 * paso * paso or alto.sum() < 60 or (~alto).sum() < 60:
            fila.append("      ·      ")
            x += paso
            continue
        # distancia con signo al borde de las casas (dentro +): basta con los puntos a menos de 3 m del borde
        r = .25
        gx, gy = np.arange(x - 5, x + paso + 5, r), np.arange(y - 5, y + paso + 5, r)
        X, Y = np.meshgrid(gx, gy)
        shapely.prepare(casas)
        den = shapely.contains_xy(casas, X, Y)
        mejor = (-9, 0, 0)
        tab = {}
        for dx in np.arange(-2.5, 2.51, .25):
            for dy in np.arange(-2.5, 2.51, .25):
                # si las casas estuvieran corridas (dx, dy) respecto a la verdad, el punto P cae en el Catastro en P + ... : se mueve la casa a la verdad con (dx, dy)
                i, j = np.round((P[:, 1] - dy - gy[0]) / r).astype(int), np.round((P[:, 0] - dx - gx[0]) / r).astype(int)
                ok = (i >= 0) & (j >= 0) & (i < den.shape[0]) & (j < den.shape[1])
                d = den[i[ok], j[ok]]
                v = d[alto[ok]].mean() - d[~alto[ok]].mean()
                tab[dx, dy] = v
                if v > mejor[0]:
                    mejor = (v, dx, dy)
        # centro de lo que está a menos de 0,012 del mejor
        z = np.array([q_ for q_, v in tab.items() if v > mejor[0] - .012])
        fila.append("%+.2f/%+.2f (%.2f>%.2f)" % (*z.mean(0), mejor[0], tab[0, 0]))
        x += paso
    print("y %5.0f " % y, " | ".join(fila))
    y -= paso
