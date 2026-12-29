# -*- coding: utf-8 -*-
"""Recorte de la foto con rejilla en metros locales, para leer coordenadas a ojo. Uso: python -I lupa.py x0 y0 x1 y1 pixeles salida.jpg [paso_rejilla]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recorte import orto
from PIL import ImageDraw, ImageFont, ImageEnhance
import math
x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]; W = int(sys.argv[5]); g = float(sys.argv[7]) if len(sys.argv) > 7 else 10
im = ImageEnhance.Contrast(orto(x0, y0, x1, y1, W)).enhance(1.25); d = ImageDraw.Draw(im, "RGBA"); k = W / (x1 - x0); F = ImageFont.truetype("arial.ttf", 15)
v = math.ceil(x0 / g) * g
while v <= x1:
    X = (v - x0) * k; d.line([(X, 0), (X, im.height)], fill=(255, 255, 0, 90)); d.text((X + 2, 2), "%g" % v, fill=(255, 255, 0), font=F, stroke_width=2, stroke_fill=(0, 0, 0)); v += g
v = math.ceil(y0 / g) * g
while v <= y1:
    Y = (y1 - v) * k; d.line([(0, Y), (im.width, Y)], fill=(0, 255, 255, 90)); d.text((2, Y + 1), "%g" % v, fill=(0, 255, 255), font=F, stroke_width=2, stroke_fill=(0, 0, 0)); v += g
im.save(sys.argv[6], quality=92)
