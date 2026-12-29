# -*- coding: utf-8 -*-
"""El suelo de un trozo de barrio, medido y vestido, dibujado en planta para compararlo.  Uso: mira_calles_supuestas.py SALIDA X Y RADIO"""
import glob
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw

from viste_calles import D, L, capa, lee

sal, x, y, r = sys.argv[1], *[float(v) for v in sys.argv[2:5]]
W = 1500
s = W / (2 * r)
im = Image.new("RGB", (W, W), (214, 205, 190))
d = ImageDraw.Draw(im)
P = lambda q: ((q[0] - x + r) * s, (y + r - q[1]) * s)
tes = [(i, j) for i in range(int((x - r) // L), int((x + r) // L) + 1) for j in range(int((y - r) // L), int((y + r) // L) + 1)]
for n, c in (("aceras", (168, 160, 150)), ("calzadas", (120, 118, 116))):
    for g in capa(n, tes)[0]:
        d.polygon([P(q) for q in g.exterior.coords], fill=c)
        for h in g.interiors:
            d.polygon([P(q) for q in h.coords], fill=(214, 205, 190))


def pinta(q, medido):
    k, c = q["que"], q.get("color", "#d9d7d0")
    c = tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) if isinstance(c, str) and c.startswith("#") else (200, 200, 200)
    if q.get("poligono"):
        a = q["poligono"][0] if isinstance(q["poligono"][0][0], list) else q["poligono"]
        d.polygon([P(p) for p in a], fill=c, outline=(255, 0, 0) if medido else None)
    elif len(q.get("linea") or []) > 1 and k != "cable":
        a = [P(p) for p in q["linea"]]
        if q.get("trazo"):
            for p0, p1 in zip(q["linea"], q["linea"][1:]):
                w = math.dist(p0, p1)
                t = 0
                while t < w:
                    e = min(w, t + q["trazo"])
                    f = lambda v: P((p0[0] + (p1[0] - p0[0]) * v / w, p0[1] + (p1[1] - p0[1]) * v / w))
                    d.line([f(t), f(e)], fill=(240, 240, 235), width=max(1, int(.14 * s)))
                    t = e + q["hueco"]
        else:
            d.line(a, fill=(245, 200, 60) if "amarill" in k else (240, 240, 235), width=max(1, int((.5 if "flecha" in k else .16) * s)))
    elif "x" in q:
        a, w = P((q["x"], q["y"])), {"arqueta": .22, "contenedor": .8}.get(k, .3) * s
        d.rectangle([a[0] - w, a[1] - w, a[0] + w, a[1] + w], fill=c if k != "farola" else (40, 80, 255), outline=(255, 0, 0) if medido else (0, 0, 0))


for f in glob.glob(os.path.join(D, "calles", "*.json")):
    q = lee(f)
    for k in (q.get("suelo") or []) + (q.get("cosas") or []) if isinstance(q, dict) else []:
        pinta(k, True)
for t in tes:
    f = os.path.join(D, "calles_supuestas", "%d_%d.json" % t)
    for q in lee(f) if os.path.isfile(f) else []:
        for k in q["suelo"] + q["cosas"]:
            pinta(k, False)
im.save(sal, quality=90)
print(sal)
