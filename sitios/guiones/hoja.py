# -*- coding: utf-8 -*-
"""Varias fotos en una hoja, para mirarlas de una vez. python -I hoja.py SALIDA columnas ancho foto[:x0,y0,x1,y1] …"""
import sys
from PIL import Image
s, c, W = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
l = []
for a in sys.argv[4:]:
    f, _, r = a.partition("@")
    im = Image.open(f).convert("RGB")
    if r:
        im = im.crop(tuple(map(int, r.split(","))))
    l.append(im.resize((W, max(1, int(im.height * W / im.width))), Image.LANCZOS))
filas = [l[i:i + c] for i in range(0, len(l), c)]
S = Image.new("RGB", (W * c, sum(max(i.height for i in f) for f in filas)), (40, 40, 40))
y = 0
for f in filas:
    for k, i in enumerate(f):
        S.paste(i, (k * W, y))
    y += max(i.height for i in f)
S.save(s, quality=90)
print(S.size)
