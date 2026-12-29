# -*- coding: utf-8 -*-
"""La red de calles de OSM por tipo, sobre fondo liso o foto. Uso: python -I pinta_red.py x0 y0 x1 y1 pixeles salida"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pickle
import comun as c
from recorte import orto
from PIL import ImageDraw, ImageFont
from shapely.geometry import box, LineString
x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]; W = int(sys.argv[5])
im = orto(x0, y0, x1, y1, W); d = ImageDraw.Draw(im); k = W / (x1 - x0); caja = box(x0, y0, x1, y1)
p = lambda x, y: ((x - x0) * k, (y1 - y) * k)
o = pickle.load(open(os.path.join(c.BAJADO, "limpio", "osm.pkl"), "rb"))
F = ImageFont.truetype("arial.ttf", 14)
COL = {"primary": (255, 60, 60), "secondary": (255, 140, 0), "tertiary": (255, 235, 0), "residential": (0, 230, 255), "service": (190, 120, 255), "track": (160, 110, 60), "trunk": (255, 0, 160), "motorway_link": (255, 0, 160), "unclassified": (255, 255, 255), "footway": (0, 255, 90), "pedestrian": (0, 255, 90)}
for v in o["vias"].values():
    t = v["tags"]
    if "highway" in t:
        g = LineString(v["xy"])
        if g.intersects(caja):
            d.line([p(*a) for a in v["xy"]], fill=COL.get(t["highway"], (128, 128, 128)), width=4)
            if t["highway"] in ("primary", "secondary", "tertiary", "unclassified"):
                q = g.intersection(caja).interpolate(.5, normalized=True); d.text(p(q.x, q.y), t.get("name", t["highway"]), fill=(255, 255, 255), font=F, stroke_width=2, stroke_fill=(0, 0, 0))
im.save(sys.argv[6], quality=88)
