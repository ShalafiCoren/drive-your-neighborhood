# -*- coding: utf-8 -*-
"""La foto de una casa y, debajo, la tapia que se ha sacado de ella (viste.py, de_foto), para ver si casan.
Uso: mira_foto_y_tapia.py SALIDA REF7 REF7 ...  |  mira_foto_y_tapia.py SALIDA azar N SEMILLA"""
import json
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ficha
import mira_supuestas as M
from hoja import fuente
from PIL import Image, ImageDraw

FOTO = _RAIZ + "/miradas/bajado/catastro_foto"
F = {f["id"]: f for a in os.listdir(M.R) for f in json.load(open(os.path.join(M.R, a), encoding="utf-8")) if f.get("de") == "foto"}
q = sys.argv[2:]
refs = random.Random(int(q[2])).sample(sorted(F), int(q[1])) if q[0] == "azar" else [r for a in q for r in F if r.startswith(a)]
W, C = 480, 4
ims = []
for r in refs:
    f, fr = F[r], F[r]["frentes"][0]
    im = Image.open(os.path.join(FOTO, r + ".jpg")).convert("RGB")
    im = im.resize((W, int(im.height * W / im.width)), Image.LANCZOS)
    d = ficha.dibuja(M.cruda(f, fr), fr["nombre"], fr["largo"], min(60, (W - 10) / fr["largo"]), z0=-.3, z1=4.2, margen=0, limites=False)
    d = d.resize((min(W, d.width), int(d.height * min(W, d.width) / d.width))) if d.width > W else d
    o = Image.new("RGB", (W, 360 + 270), (20, 20, 20))
    o.paste(im.crop((0, max(0, im.height - 360), W, im.height)), (0, 0))
    o.paste(d.crop((0, max(0, d.height - 270), d.width, d.height)), ((W - d.width) // 2, 360))
    ImageDraw.Draw(o).text((4, 3), "%s  %.1f m" % (r[:7], fr["largo"]), font=fuente(18), fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    ims.append(o)
H = Image.new("RGB", (C * (W + 4), ((len(ims) + C - 1) // C) * 634))
for i, o in enumerate(ims):
    H.paste(o, ((i % C) * (W + 4), (i // C) * 634))
H.save(sys.argv[1], quality=86)
print(sys.argv[1], H.size)
