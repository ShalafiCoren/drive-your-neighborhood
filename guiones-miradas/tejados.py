# -*- coding: utf-8 -*-
"""De que color es cada tejado, medido en la foto aerea del IGN: mediana de lo que esta al sol dentro de cada casa, por faldones.
Sale miradas/tejados.json {finca: [{"color", "parte", "tira_a_teja"}, ...]} de mayor a menor. Uso: tejados.py"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import shapely
from PIL import Image
from shapely.geometry import Polygon

import red

DATOS = os.path.join(os.path.dirname(red.RAIZ), "datos")
_o = {}


def orto(t):
    if t not in _o:
        f = os.path.join(DATOS, "orto", "%d_%d.jpg" % t)
        _o[t] = np.asarray(Image.open(f).convert("RGB")) if os.path.exists(f) else None
    return _o[t]


def pixeles(g, paso=.12):
    x0, y0, x1, y1 = g.bounds
    X, Y = np.meshgrid(np.arange(x0, x1, paso), np.arange(y0, y1, paso))
    m = shapely.contains_xy(g, X.ravel(), Y.ravel())
    X, Y = X.ravel()[m], Y.ravel()[m]
    s = []
    for t in {(int(a // 250), int(b // 250)) for a, b in zip(X[::40], Y[::40])}:
        a = orto(t)
        if a is None:
            continue
        k = (X // 250 == t[0]) & (Y // 250 == t[1])
        e = a.shape[0] / 250
        j, i = ((X[k] - t[0] * 250) * e).astype(int), a.shape[0] - 1 - ((Y[k] - t[1] * 250) * e).astype(int)
        s.append(a[i.clip(0, a.shape[0] - 1), j.clip(0, a.shape[1] - 1)])
    return np.concatenate(s) if s else np.zeros((0, 3), np.uint8)


def main():
    import cv2
    cv2.setRNGSeed(1)
    sal = {}
    for f in sorted(os.listdir(os.path.join(DATOS, "edificios"))):
        for e in json.load(open(os.path.join(DATOS, "edificios", f), encoding="utf-8")):
            gs = [Polygon(p["poligono"][0]).buffer(0) for p in e["partes"] if p.get("plantas", 1)]
            gs = [g for g in gs if g.area > 12]
            if gs:
                sal.setdefault(e["id"][:14], []).append(shapely.union_all(gs).buffer(-.6))
    r = {}
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    for k in b:
        if k not in sal:
            continue
        q = pixeles(shapely.union_all(sal[k])).astype(float)
        if len(q) < 200:
            continue
        _, l, c = cv2.kmeans(q.astype(np.float32), 5, None, (3, 40, .5), 3, cv2.KMEANS_PP_CENTERS)
        n = np.bincount(l.ravel(), minlength=5) / len(q)
        r[k] = sorted(({"color": "#%02x%02x%02x" % tuple(int(round(v)) for v in c[i]), "parte": round(float(n[i]), 2), "teja": round(float((c[i][0] - c[i][2]) / max(40, c[i][0])), 2)} for i in range(5)), key=lambda z: -z["parte"])
    json.dump(r, open(os.path.join(red.RAIZ, "tejados.json"), "w", encoding="utf-8"), indent=0)
    return r


if __name__ == "__main__":
    r = main()
    for k in sorted(r):
        if k.startswith("31786") and 629 <= int(k[4:7]) <= 656:
            print(k[:7], [(z["color"], z["parte"], z["teja"]) for z in r[k]])
