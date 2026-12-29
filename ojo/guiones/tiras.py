# -*- coding: utf-8 -*-
"""Una parada en tiras: arriba la foto real y debajo lo mismo en cada versión, solo lo que se ve por el parabrisas, con el mismo ángulo y el horizonte a la misma altura. Es para mirar yo: va a la carpeta temporal.
    python -I tiras.py SALIDA.jpg REAL.jpg|- JUEGO1.jpg JUEGO2.jpg … [grados=60.4] [horizonte=0.70] [ancho=1500] [gira=0] [alto=0]
grados: lo que abarca de ancho la foto real; horizonte: a qué altura de la foto cae (0 arriba); gira: grados a la derecha que hay que mirar en el juego; alto: 1 enseña también lo que tapa el techo del coche."""
import math
import sys

from PIL import Image, ImageDraw, ImageFont

A = [a for a in sys.argv[1:] if "=" not in a]
o = dict(grados=60.4, horizonte=.70, ancho=1500, gira=0., alto=0)
for a in sys.argv[1:]:
    if "=" in a:
        k, v = a.split("=")
        o[k] = float(v)
F = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 22)
TANY, BAJA, W, H = .649, 8.8, 1920, 1080                      # el asiento: 66 grados de alto, y la cámara mira 8,8 hacia abajo
fx = H / 2 / TANY
w = 2 * math.tan(math.radians(o["grados"] / 2)) * fx
cx, hz, an = W / 2 + math.tan(math.radians(o["gira"])) * fx, H / 2 - math.tan(math.radians(BAJA)) * fx, int(o["ancho"])
arriba, abajo = (hz - (170 if not o["alto"] else 420)), 625   # el parabrisas va de 200 a 625
t = []
if A[1] != "-":
    R = Image.open(A[1]).convert("RGB")
    e = R.width / w                                          # píxeles de la foto por píxel del juego
    y = o["horizonte"] * R.height
    t.append(("de verdad", R.crop((0, round(y - (hz - arriba) * e), R.width, round(y + (abajo - hz) * e)))))
for f in A[2:]:
    t.append(("/".join(f.replace("\\", "/").split("/")[-2:]), Image.open(f).convert("RGB").crop((round(cx - w / 2), round(arriba), round(cx + w / 2), abajo))))
al = round((abajo - arriba) * an / w)
s = Image.new("RGB", (an, (al + 5) * len(t)), "red")
for k, (r, i) in enumerate(t):
    i = i.resize((an, al), Image.LANCZOS)
    ImageDraw.Draw(i).text((8, 5), r, font=F, fill="yellow", stroke_width=3, stroke_fill="black")
    s.paste(i, (0, k * (al + 5)))
s.save(A[0], quality=90)
print(s.size)
