# -*- coding: utf-8 -*-
"""Lee del Catastro los edificios altos de una zona, sin pasar por el .pkl (que solo guarda el rectángulo de 9 x 9 km)."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zipfile
import comun as c
import numpy as np
from lxml import etree
from shapely.geometry import Polygon


def torres(ruta, vale, plantas_min):
    corto = lambda t: t.rsplit("}", 1)[-1] if isinstance(t, str) else ""
    z = zipfile.ZipFile(ruta)
    f = next(n for n in z.namelist() if n.lower().endswith("buildingpart.gml"))
    sale = []
    with z.open(f) as h:
        for _, el in etree.iterparse(h, events=("end",), huge_tree=True):
            if corto(el.tag) != "BuildingPart":
                continue
            n, a = 0, None
            for p in el.iter():
                k = corto(p.tag)
                if k == "numberOfFloorsAboveGround" and p.text:
                    n = int(p.text)
                elif k == "posList" and a is None:
                    v = np.array([float(q) for q in (p.text or "").split()]).reshape(-1, 2)
                    a = v - (c.E0, c.N0)
            el.clear()
            while el.getprevious() is not None:
                del el.getparent()[0]
            if a is None or n < plantas_min or len(a) < 4 or not vale(*a.mean(0)):
                continue
            g = Polygon(a).buffer(0)
            g = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
            if g.area < 60:
                continue
            g = g.simplify(1.5)
            sale.append({"c": [[round(x), round(y)] for x, y in g.exterior.coords[:-1]], "h": round(n * 3.0 + .8, 1), "col": [214, 206, 192]})
    return sale
