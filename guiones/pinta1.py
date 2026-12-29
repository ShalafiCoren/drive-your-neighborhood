# -*- coding: utf-8 -*-
"""Primer vistazo: parcelas, edificios y calles de OSM encima de la foto. Uso: python -I pinta1.py x0 y0 x1 y1 pixeles salida.jpg"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pickle
import comun as c
from recorte import orto
from PIL import ImageDraw, ImageFont
from shapely.geometry import box
x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]; W = int(sys.argv[5])
im = orto(x0, y0, x1, y1, W); d = ImageDraw.Draw(im); k = W / (x1 - x0); caja = box(x0, y0, x1, y1)
p = lambda x, y: ((x - x0) * k, (y1 - y) * k)
s = pickle.load(open(os.path.join(c.BAJADO, "limpio", "catastro.pkl"), "rb")); o = pickle.load(open(os.path.join(c.BAJADO, "limpio", "osm.pkl"), "rb"))
F = ImageFont.truetype("arial.ttf", 13)
def geo(g): return g.geoms if hasattr(g, "geoms") else [g]
for v in s["parcelas"].values():
    if v["g"].intersects(caja):
        for g in geo(v["g"]): d.line([p(*q) for q in g.exterior.coords], fill=(255, 230, 0), width=2)
for v in s["partes"].values():
    for q in v:
        if q["g"].intersects(caja):
            for g in geo(q["g"]):
                d.line([p(*a) for a in g.exterior.coords], fill=(255, 60, 60), width=1)
                a = g.representative_point(); d.text(p(a.x, a.y), str(q["plantas"]), fill=(255, 255, 255), font=F, anchor="mm")
vistos = set()
for v in o["vias"].values():
    t = v["tags"]
    if "highway" in t:
        from shapely.geometry import LineString
        g = LineString(v["xy"])
        if g.intersects(caja):
            d.line([p(*a) for a in v["xy"]], fill=(0, 230, 255) if t["highway"] not in ("footway", "path", "cycleway") else (0, 255, 90), width=3)
            for a in v["xy"]: q = p(*a); d.ellipse([q[0] - 3, q[1] - 3, q[0] + 3, q[1] + 3], fill=(0, 100, 255))
            m = g.intersection(caja).interpolate(.5, normalized=True); d.text(p(m.x, m.y), "%s|%s|%s" % (t.get("name", "?"), t["highway"][:4], t.get("oneway", "")), fill=(255, 255, 255), font=F, stroke_width=2, stroke_fill=(0, 0, 0))
im.save(sys.argv[6], quality=90)
