# -*- coding: utf-8 -*-
"""Pone la foto real encima y lo mismo en el juego debajo, con el mismo ángulo y el horizonte a la misma altura. Es para mirar yo: los pares van a la carpeta temporal y se borran.
    python -I pares.py SALIDA.jpg JUEGO.jpg REAL.jpg [grados=60.4] [horizonte=0.70] [ancho=1500] [gira=0]
grados: lo que abarca de ancho la foto real; horizonte: a qué altura de la foto real cae (0 arriba, 1 abajo); gira: grados que hay que mirar a la derecha en el juego para que coincidan."""
import math
import sys

from PIL import Image, ImageDraw, ImageFont

sale, jue, rea = sys.argv[1:4]
o = dict(grados=60.4, horizonte=.70, ancho=1500, gira=0.)
for a in sys.argv[4:]:
    k, v = a.split("=")
    o[k] = float(v)
TANY, BAJA = .649, 8.8                                      # el asiento: 66 grados de alto, y la cámara mira 8,8 hacia abajo
J, R = Image.open(jue).convert("RGB"), Image.open(rea).convert("RGB")
W, H = J.size
fx = H / 2 / TANY                                           # píxeles por tangente
w = 2 * math.tan(math.radians(o["grados"] / 2)) * fx
h = w * R.height / R.width
cx = W / 2 + math.tan(math.radians(o["gira"])) * fx
hz = H / 2 - math.tan(math.radians(BAJA)) * fx
y0 = hz - o["horizonte"] * h
caja = tuple(round(v) for v in (cx - w / 2, y0, cx + w / 2, y0 + h))
A = int(o["ancho"])
r = R.resize((A, round(A * R.height / R.width)), Image.LANCZOS)
j = J.crop(caja).resize((A, round(A * h / w)), Image.LANCZOS)
im = Image.new("RGB", (A, r.height + j.height + 6), "red")
im.paste(r, (0, 0))
im.paste(j, (0, r.height + 6))
im.save(sale, quality=90)
print(im.size, "recorte", caja)
