# -*- coding: utf-8 -*-
"""El plano de los 9 x 9 km para orientarse: foto a 2 m, rejilla de teselas, anillos, calles por tipo y qué cubre el Catastro.
    python -I lejos\\guiones\\plano.py SALIDA.jpg [x0 y0 x1 y1] [px por metro] [capas: foto,rejilla,calles,fincas,casas,nombres]"""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import sys
CASA = _RAIZ
sys.path.insert(0, os.path.join(CASA, "guiones"))
import comun as c
import json
import pickle
import cv2
import numpy as np

sal = sys.argv[1]
v = [float(q) for q in sys.argv[2:6]] if len(sys.argv) > 5 else [-4000, -5000, 5000, 4000]
esc = float(sys.argv[6]) if len(sys.argv) > 6 else .2
capas = (sys.argv[7] if len(sys.argv) > 7 else "foto,rejilla,calles").split(",")
W, H = int((v[2] - v[0]) * esc), int((v[3] - v[1]) * esc)
im = np.full((H, W, 3), 60, np.uint8)


def p(xy):
    q = np.asarray(xy, float)
    return np.round(np.c_[(q[:, 0] - v[0]) * esc, (v[3] - q[:, 1]) * esc] * 8).astype(np.int32)


if "foto" in capas:
    d = os.path.join(c.DATOS, "lejos", "orto")
    for n in os.listdir(d):
        if not n.endswith(".jpg"):
            continue
        i, j = map(int, n[:-4].split("_"))
        x0, y1 = (i * 1000 - v[0]) * esc, (v[3] - (j + 1) * 1000) * esc
        l = int(round(1000 * esc))
        if x0 >= W or y1 >= H or x0 + l <= 0 or y1 + l <= 0:
            continue
        q = cv2.resize(cv2.imdecode(np.fromfile(os.path.join(d, n), np.uint8), 1), (l, l), interpolation=cv2.INTER_AREA if esc < .5 else cv2.INTER_CUBIC)
        x0, y1 = int(round(x0)), int(round(y1))
        a0, b0, a1, b1 = max(0, -y1), max(0, -x0), min(l, H - y1), min(l, W - x0)
        im[y1 + a0:y1 + a1, x0 + b0:x0 + b1] = q[a0:a1, b0:b1]
if "oscura" in capas:
    im = (im * .5).astype(np.uint8)
cat = pickle.load(open(os.path.join(c.BAJADO, "limpio", "catastro.pkl"), "rb")) if {"fincas", "casas"} & set(capas) else None
if "fincas" in capas:
    for q in cat["parcelas"].values():
        for g in getattr(q["g"], "geoms", [q["g"]]):
            cv2.polylines(im, [p(g.exterior.coords)], True, (0, 220, 255), 1, cv2.LINE_AA, 3)
if "casas" in capas:
    for q in cat["edificios"].values():
        for g in getattr(q["g"], "geoms", [q["g"]]):
            cv2.polylines(im, [p(g.exterior.coords)], True, (80, 80, 255), 1, cv2.LINE_AA, 3)
if "calles" in capas:
    COL = {"motorway": (60, 60, 255), "motorway_link": (90, 90, 255), "trunk": (60, 60, 255), "primary": (0, 140, 255), "secondary": (0, 200, 255), "tertiary": (0, 255, 255), "residential": (255, 255, 255), "unclassified": (230, 255, 200), "living_street": (255, 220, 220), "service": (200, 200, 200), "track": (90, 160, 200)}
    for t in c.lee_json(os.path.join(c.DATOS, "red.json"))["tramos"]:
        k = t["tipo"]
        if k in COL:
            cv2.polylines(im, [p(t["linea"])], False, COL[k], 1 if k in ("service", "track", "residential", "unclassified", "living_street") or esc > 1 else 2, cv2.LINE_AA, 3)
if "rejilla" in capas:
    for k in range(-20, 24):
        x, y = (k * 250 - v[0]) * esc, (v[3] - k * 250) * esc
        g = 90 if k % 4 else 160
        if 0 <= x < W:
            cv2.line(im, (int(x), 0), (int(x), H), (g, g, g), 1)
            if k % 4 == 0 or esc > .5:
                cv2.putText(im, str(k), (int(x) + 3, 12), 0, .4, (0, 255, 0), 1, cv2.LINE_AA)
        if 0 <= y < H:
            cv2.line(im, (0, int(y)), (W, int(y)), (g, g, g), 1)
            if k % 4 == 0 or esc > .5:
                cv2.putText(im, str(k), (2, int(y) - 3), 0, .4, (0, 255, 0), 1, cv2.LINE_AA)
    for r in (1200, 2000, 4000):
        cv2.circle(im, (int(-v[0] * esc), int(v[3] * esc)), int(r * esc), (255, 0, 255), 1, cv2.LINE_AA)
if "nombres" in capas:
    o = pickle.load(open(os.path.join(c.BAJADO, "limpio", "osm.pkl"), "rb"))
    visto = set()
    for q in list(o["vias"].values()) + list(o["nodos"].values()):
        t = q["tags"]
        n = t.get("name")
        if not n or "highway" in t or n in visto or not ({"amenity", "leisure", "tourism", "landuse", "natural", "place", "aeroway", "man_made", "shop", "historic", "building", "harbour", "military"} & set(t)):
            continue
        x, y = (np.mean(q["xy"], 0) if "xy" in q else (q["x"], q["y"]))
        a, b = (x - v[0]) * esc, (v[3] - y) * esc
        if 0 <= a < W and 0 <= b < H:
            visto.add(n)
            cv2.circle(im, (int(a), int(b)), 2, (0, 0, 255), -1)
            cv2.putText(im, n[:34].encode("ascii", "replace").decode(), (int(a) + 4, int(b) + 3), 0, .33, (0, 0, 0), 2, cv2.LINE_AA)
            cv2.putText(im, n[:34].encode("ascii", "replace").decode(), (int(a) + 4, int(b) + 3), 0, .33, (255, 255, 255), 1, cv2.LINE_AA)
cv2.imencode(".jpg", im, [1, 88])[1].tofile(sal)
print(sal, W, H)
