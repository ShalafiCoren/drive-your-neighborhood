# -*- coding: utf-8 -*-
"""Hoja de contacto con el nombre de cada imagen encima.
python -I hoja.py SALIDA.jpg COLUMNAS ANCHO_CELDA imagen1 imagen2 ...   (imagen=ruta o ruta::rotulo o ruta::rotulo::x0,y0,x1,y1 para un recorte)"""
import sys

from PIL import Image, ImageDraw, ImageFont

sale, col, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
F = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", max(13, w // 34))
C = []
for a in sys.argv[4:]:
    q = a.split("::")
    im = Image.open(q[0]).convert("RGB")
    if len(q) > 2:
        im = im.crop(tuple(int(v) for v in q[2].split(",")))
    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    r = q[1] if len(q) > 1 else q[0].replace("\\", "/").split("/")[-1].rsplit(".", 1)[0]
    if r:
        d = ImageDraw.Draw(im)
        d.text((6, 4), r, font=F, fill="yellow", stroke_width=3, stroke_fill="black")
    C.append(im)
filas = [C[i:i + col] for i in range(0, len(C), col)]
H = [max(i.height for i in f) for f in filas]
h = Image.new("RGB", (w * col, sum(H)), "#222")
y = 0
for f, a in zip(filas, H):
    for k, i in enumerate(f):
        h.paste(i, (k * w, y))
    y += a
h.save(sale, quality=88)
print(h.size)
