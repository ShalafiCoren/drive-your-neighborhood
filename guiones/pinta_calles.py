# -*- coding: utf-8 -*-
"""Prueba de calles sin escribir teselas: calcula y pinta sobre la foto. Uso: python -I pinta_calles.py x0 y0 x1 y1 px salida.jpg [margen]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c, calles as K, numpy as np
from recorte import orto
from PIL import Image, ImageDraw
from shapely.geometry import box
x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]; W = int(sys.argv[5])
f = os.path.join(c.CASA, "guiones", "manual.json"); man = c.lee_json(f) if os.path.exists(f) else {}
s, o = K.lee()
r, pub, vias, med, isl, ac, fr = K.calzadas(s, o, box(x0 - 25, y0 - 25, x1 + 25, y1 + 25), man)
im = orto(x0, y0, x1, y1, W).convert("RGBA"); k = W / (x1 - x0); p = lambda q: ((q[0] - x0) * k, (y1 - q[1]) * k)
capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
def pon(g, col, borde):
    for q in K.partes(g):
        m = Image.new("L", im.size, 0); d = ImageDraw.Draw(m); d.polygon([p(a) for a in q.exterior.coords], fill=255)
        for h in q.interiors: d.polygon([p(a) for a in h.coords], fill=0)
        capa.paste(col, (0, 0), m)
        d = ImageDraw.Draw(capa)
        for a in [q.exterior, *q.interiors]: d.line([p(z) for z in a.coords], fill=borde, width=2)
for f_, g in r.items(): pon(g, {"asfalto": (40, 80, 255, 60), "tierra": (255, 140, 0, 60)}.get(f_, (200, 0, 255, 60)), (0, 60, 255, 255))
for g, t in ac: pon(g, (255, 60, 60, 70) if t == "baldosa_roja" else (0, 255, 120, 60), (255, 0, 0, 255) if t == "baldosa_roja" else (0, 190, 70, 255))
pon(med, (255, 255, 0, 110), (255, 255, 0, 255)); pon(isl, (0, 255, 255, 110), (0, 255, 255, 255))
Image.alpha_composite(im, capa).convert("RGB").save(sys.argv[6], quality=91)
