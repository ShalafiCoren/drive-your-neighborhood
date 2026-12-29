# -*- coding: utf-8 -*-
"""La hoja de antes y después: las mismas vistas a los dos lados. python -I antes_despues.py SALIDA.png "título" antes.png despues.png ["título" antes despues …]"""
import sys
from PIL import Image, ImageDraw, ImageFont

s, l = sys.argv[1], sys.argv[2:]
W, H, B, C = 900, 512, 56, 44
f1, f2 = (ImageFont.truetype("C:/Windows/Fonts/segoeui%s.ttf" % k, n) for k, n in (("b", 26), ("", 24)))
n = len(l) // 3
r = Image.new("RGB", (2 * W + 12, C + n * (H + B)), (24, 26, 28))
d = ImageDraw.Draw(r)
for i, t in enumerate(("ANTES", "DESPUÉS")):
    d.text((i * (W + 12) + 14, 6), t, (240, 240, 236), f1)
for i in range(n):
    y = C + i * (H + B)
    for j in (0, 1):
        r.paste(Image.open(l[3 * i + 1 + j]).convert("RGB").resize((W, H), Image.LANCZOS), (j * (W + 12), y))
    d.text((14, y + H + 10), l[3 * i], (214, 214, 208), f2)
r.save(s)
print(r.size)
