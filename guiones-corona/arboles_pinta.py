# -*- coding: utf-8 -*-
"""Pinta sobre la foto lo que hay escrito en datos\\corona (árboles y plantaciones), para mirarlo.

Uso: python -I arboles_pinta.py x0 y0 x1 y1 m_por_px salida.jpg [sin]      `sin` = la foto sola"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arboles_ver as V
import comun as c
import numpy as np
import cv2
from shapely.geometry import Polygon, LineString, box
from encaje import Campo

COLOR = {"pino": (60, 160, 0), "ficus": (0, 255, 0), "pimentero": (120, 255, 180), "olivo": (255, 200, 120), "limonero": (0, 255, 255), "naranjo": (0, 140, 255), "washingtonia": (255, 0, 255),
         "datilera": (200, 0, 200), "canaria": (160, 0, 255), "cipres": (255, 255, 0), "seto_hoja": (128, 128, 255), "adelfa": (200, 150, 255)}


def filas(p, rumbo, sep, arb, origen=None):
    """Los puntos de una plantación, como los puede poner el juego."""
    g = Polygon(p[0], p[1:]).buffer(0)
    u = np.array([math.sin(math.radians(rumbo)), math.cos(math.radians(rumbo))])
    n = np.array([u[1], -u[0]])
    o = np.array(origen if origen else [g.centroid.x, g.centroid.y])
    q = np.array(g.exterior.coords) - o if g.geom_type == "Polygon" else np.array(g.envelope.exterior.coords) - o
    a, b = q @ n, q @ u
    for i in range(math.floor(a.min() / sep), math.ceil(a.max() / sep) + 1):
        for j in range(math.floor(b.min() / arb), math.ceil(b.max() / arb) + 1):
            yield o + n * i * sep + u * j * arb


if __name__ == "__main__":
    x0, y0, x1, y1, r = [float(q) for q in sys.argv[1:6]]
    C = Campo()
    im = V.trozo(x0, y0, x1, y1, max(r, .24)) if r <= .5 else cv2.resize(V.trozo(x0, y0, x1, y1, .5), (int((x1 - x0) / r), int((y1 - y0) / r)), interpolation=cv2.INTER_AREA)
    k = im.shape[1] / (x1 - x0)
    pt = lambda x, y: (int(round((x - x0) * k)), int(round((y1 - y) * k)))
    na = np_ = 0
    if "sin" not in sys.argv:
        for i in range(math.floor(x0 / 250), math.ceil(x1 / 250)):
            for j in range(math.floor(y0 / 250), math.ceil(y1 / 250)):
                for raiz in (os.path.join(c.DATOS, "corona"),):
                    f = os.path.join(raiz, "plantaciones", c.nombre(i, j) + ".json")
                    for q in (c.lee_json(f) if os.path.exists(f) else []):
                        np_ += 1
                        a = np.array([pt(*z) for z in q["poligono"][0]], np.int32)
                        cv2.polylines(im, [a], True, (0, 0, 255), 2)
                        g = Polygon(q["poligono"][0], q["poligono"][1:]).buffer(0)
                        for z in filas(q["poligono"], q["rumbo"], q["entre_filas"], q["entre_arboles"], q.get("origen")):
                            if x0 < z[0] < x1 and y0 < z[1] < y1 and g.contains(__import__("shapely").Point(*z)):
                                dx, dy = C(*z)
                                cv2.circle(im, pt(z[0] + dx, z[1] + dy), 2 if k > 1.5 else 1, COLOR.get(q["especie"], (255, 255, 255)), -1)
                        ce = g.representative_point()
                        cv2.putText(im, "%s %.1fx%.1f h%.1f %.0f%%" % (q["especie"][:3], q["entre_filas"], q["entre_arboles"], q["alto"], 100 * q["llena"]), pt(ce.x - 20, ce.y), 0, .42, (0, 0, 0), 3)
                        cv2.putText(im, "%s %.1fx%.1f h%.1f %.0f%%" % (q["especie"][:3], q["entre_filas"], q["entre_arboles"], q["alto"], 100 * q["llena"]), pt(ce.x - 20, ce.y), 0, .42, (255, 255, 255), 1)
                    f = os.path.join(raiz, "arboles", c.nombre(i, j) + ".json")
                    for x, y, h, d, e in (c.lee_json(f) if os.path.exists(f) else []):
                        na += 1
                        dx, dy = C(x, y)
                        cv2.circle(im, pt(x + float(dx), y + float(dy)), max(1, int(d / 2 * k)), COLOR.get(e, (255, 255, 255)), 1)
    cv2.imencode(".jpg", im, [1, 85])[1].tofile(sys.argv[6])
    print(im.shape, na, "árboles", np_, "trozos de plantación")
