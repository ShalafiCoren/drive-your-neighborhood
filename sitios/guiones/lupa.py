# -*- coding: utf-8 -*-
"""Recorte ampliado con rejilla en píxeles de la foto original. python -I lupa.py FOTO SALIDA x0 y0 x1 y1 escala paso"""
import sys
from PIL import Image, ImageDraw
f, s = sys.argv[1:3]; x0, y0, x1, y1 = map(int, sys.argv[3:7]); k = float(sys.argv[7]); p = int(sys.argv[8])
im = Image.open(f).convert("RGB").crop((x0, y0, x1, y1)); im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS); d = ImageDraw.Draw(im)
if p:
    for x in range((x0 // p + 1) * p, x1, p):
        d.line([((x - x0) * k, 0), ((x - x0) * k, im.height)], fill=(255, 0, 255) if x % (2 * p) == 0 else (120, 0, 120)); d.text(((x - x0) * k + 2, 2), str(x), fill=(0, 0, 0)); d.text(((x - x0) * k + 1, 1), str(x), fill=(255, 255, 0))
    for y in range((y0 // p + 1) * p, y1, p):
        d.line([(0, (y - y0) * k), (im.width, (y - y0) * k)], fill=(0, 160, 160)); d.text((3, (y - y0) * k + 1), str(y), fill=(0, 0, 0)); d.text((2, (y - y0) * k), str(y), fill=(255, 255, 0))
im.save(s, quality=92); print(im.size)
