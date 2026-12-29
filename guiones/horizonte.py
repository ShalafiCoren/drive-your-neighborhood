# -*- coding: utf-8 -*-
"""Lo que se ve más allá de los 4,5 km: el perfil de las sierras, las islas del mar y los edificios de La Manga -> datos\\lejos\\horizonte.json.

sierras: {"desde": [x, y, z], "paso": grados, "alto": [grados sobre la horizontal, de 0 (norte) en adelante, en el sentido del reloj], "lejos": [metros]}. Con la curvatura de la Tierra y la refracción.
islas:   [{"x0", "y0", "paso", "nx", "ny", "z": [...]}], filas de sur a norte: lomas en mitad del agua
manga:   {"suelo": [[[x, y]…]…], "casas": [{"c", "h", "col"}]}: la lengua de tierra y sus edificios de tres plantas o más
Uso: python -I horizonte.py"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import cv2
import numpy as np
import rasterio
import shapely
from rasterio.features import shapes
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

W = "https://servicios.idee.es/wcs-inspire/mdt?SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCoverage&COVERAGEID=Elevacion25830_%d&SUBSETTINGCRS=http://www.opengis.net/def/crs/EPSG/0/25830&OUTPUTCRS=http://www.opengis.net/def/crs/EPSG/0/25830&SUBSET=x(%d,%d)&SUBSET=y(%d,%d)&FORMAT=image/tiff"


def mdt(celda, e0, n0, e1, n1):
    f = os.path.join(c.BAJADO, "mdt", "mdt%d_%d_%d.tif" % (celda, e0, n0))
    assert c.baja(W % (celda, e0, e1, n0, n1), f, minimo=2000, vale=lambda b: b[:2] in (b"II", b"MM"), tope=240), "no llega el terreno de %d m" % celda
    with rasterio.open(f) as r:
        z = r.read(1).astype(np.float32)
        t = r.transform
    z[(z < -50) | (z > 4000)] = 0
    print("terreno a %d m: %s, de %.0f a %.0f m" % (celda, z.shape, z.min(), z.max()), flush=True)
    return z, t


if __name__ == "__main__":
    # --- el perfil de las sierras, desde el centro del mapa y a 8 m de alto
    z, t = mdt(200, 630000, 4130000, 750000, 4250000)
    X0, Y0, Z0 = 500., -400., 8.
    e, n = X0 + c.E0, Y0 + c.N0
    D = np.concatenate([np.arange(5000, 20000, 100), np.arange(20000, 62000, 200)]).astype(float)
    baja = D * D / (2 * 6371000 * 7 / 6)
    paso = .25
    alto, lejos = [], []
    for g in np.arange(0, 360, paso):
        x, y = e + np.sin(math.radians(g)) * D, n + np.cos(math.radians(g)) * D
        i, j = (t.f - y) / -t.e - .5, (x - t.c) / t.a - .5
        h = cv2.remap(z, j.astype(np.float32).reshape(1, -1), i.astype(np.float32).reshape(1, -1), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)[0]
        a = np.degrees(np.arctan2(h - baja - Z0, D))
        k = int(a.argmax())
        alto.append(round(max(float(a[k]), -.1), 3))
        lejos.append(int(D[k]))
    A = np.array(alto)
    print("sierras: máximo %.2f° hacia %.0f°; por rumbos cada 30°: %s" % (A.max(), A.argmax() * paso, [round(float(A[int(g / paso):int((g + 30) / paso)].max()), 2) for g in range(0, 360, 30)]))
    # --- las islas y La Manga, a 25 m
    z, t = mdt(25, 688000, 4168000, 706000, 4190000)
    tierra = cv2.morphologyEx((z > .5).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    s, o = None, None
    islas, suelo = [], []
    for g, _ in shapes(tierra, tierra > 0, transform=t):
        p = Polygon([(x - c.E0, y - c.N0) for x, y in g["coordinates"][0]])
        if p.area < 4000:
            continue
        x0, y0, x1, y1 = p.bounds
        i0, i1, j0, j1 = int((t.f - y1 - c.N0) / 25), int((t.f - y0 - c.N0) / 25), int((x0 + c.E0 - t.c) / 25), int((x1 + c.E0 - t.c) / 25)
        q = z[max(0, i0):i1, max(0, j0):j1]
        toca = i0 <= 0 or j0 <= 0 or i1 >= z.shape[0] or j1 >= z.shape[1]
        largo = max(x1 - x0, y1 - y0)
        print("   tierra de %.2f km2, %.0f m de largo, cota máxima %.0f, centro (%.0f, %.0f)%s" % (p.area / 1e6, largo, q.max(), p.centroid.x, p.centroid.y, ", sigue fuera" if toca else ""))
        if not toca and largo < 2500 and q.max() > 6:
            r = cv2.resize(cv2.copyMakeBorder(q * tierra[max(0, i0):i1, max(0, j0):j1], 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=0), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
            islas.append({"x0": round(x0 - 50 + 25, 1), "y0": round(y0 - 50 + 25, 1), "paso": 50, "nx": r.shape[1], "ny": r.shape[0], "z": [round(float(v), 1) for v in np.where(r > .3, r, -2)[::-1].ravel()]})
        elif p.centroid.x > 5000:
            suelo.append([[round(x), round(y)] for x, y in p.simplify(20).exterior.coords[:-1]])
    # --- los edificios de La Manga: Catastro de San Javier
    import zipfile
    from lxml import etree
    import lee_catastro_util as U
    casas = U.torres(os.path.join(c.BAJADO, "catastro", "30035_bu.zip"), lambda x, y: x > 5000, 3)
    print("La Manga: %d edificios de tres plantas o más, el mayor de %.0f m" % (len(casas), max([q["h"] for q in casas] or [0])))
    c.guarda_json(os.path.join(c.DATOS, "lejos", "horizonte.json"), {"sierras": {"desde": [X0, Y0, Z0], "paso": paso, "alto": alto, "lejos": lejos}, "islas": islas, "manga": {"suelo": suelo, "casas": casas}}, separators=(",", ":"))
