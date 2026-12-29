# -*- coding: utf-8 -*-
"""Pinta las copas encontradas sobre la foto. Uso: python -I pinta_arboles.py x0 y0 x1 y1 píxeles salida.jpg [vistos|datos]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
from recorte import orto
from PIL import ImageDraw, ImageFont
x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]; W = int(sys.argv[5]); k = W / (x1 - x0)
im = orto(x0, y0, x1, y1, W); d = ImageDraw.Draw(im); F = ImageFont.truetype("arial.ttf", 11)
if len(sys.argv) > 7 and sys.argv[7] == "datos":
    import glob
    COL = {"pino": (0, 255, 0), "pino_pinar": (0, 255, 0), "ficus": (0, 255, 255), "washingtonia": (255, 0, 255), "datilera": (255, 120, 255), "canaria": (255, 120, 255), "cipres": (255, 255, 0), "seto_hoja": (170, 170, 170), "cica": (255, 200, 255), "matojo": (200, 200, 200)}
    T = [(a[0], a[1], a[3] / 2, a[2], COL.get(a[4], (255, 160, 0))) for f in glob.glob(os.path.join(c.DATOS, "arboles", "*.json")) for a in c.lee_json(f)]
else:
    T = [(t["x"], t["y"], t["R"], t["laser"] or t["sombra"], (0, 255, 0) if t["laser"] else (0, 200, 255) if t["sombra"] else (255, 200, 0)) for t in c.lee_json(os.path.join(c.BAJADO, "limpio", "arboles_vistos.json"))]
for x, y, r, h, col in T:
    if x0 < x < x1 and y0 < y < y1:
        u, v = (x - x0) * k, (y1 - y) * k
        d.ellipse([u - r * k, v - r * k, u + r * k, v + r * k], outline=col, width=1)
        if h: d.text((u, v), "%.0f" % h, fill=(255, 255, 255), font=F, anchor="mm", stroke_width=1, stroke_fill=(0, 0, 0))
im.save(sys.argv[6], quality=90)
