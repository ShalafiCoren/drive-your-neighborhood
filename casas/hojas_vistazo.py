# -*- coding: utf-8 -*-
"""Las hojas del vistazo: las fotos de fachada de todas las casas, doce por hoja, y su indice.  python -I hojas_vistazo.py   -> casas\\vistazo\\hoja_NNN.jpg, casas\\vistazo\\indice.json (solo para mirar: no entran en el juego)"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFile, ImageFont
ImageFile.LOAD_TRUNCATED_IMAGES = True
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F, S = os.path.join(R, "miradas", "bajado", "catastro_foto"), os.path.join(R, "casas", "vistazo")
L = {}
for f in sorted(os.listdir(os.path.join(R, "datos", "edificios"))):
    for e in json.load(open(os.path.join(R, "datos", "edificios", f), encoding="utf-8")):
        if os.path.isfile(os.path.join(F, e["id"][:14] + ".jpg")) and e["id"][:14] not in L:
            L[e["id"][:14]] = (max([int(q.get("plantas") or 1) for q in e["partes"]] or [1]), f[:-5])
refs = sorted(L)                                                          # por manzanas: las de una misma promocion salen juntas
fu = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 17)
w, h, n = 500, 375, 12
ind = []
for k in range(0, len(refs), n):
    o = Image.new("RGB", (4 * w, 3 * h), (20, 20, 20))
    d = ImageDraw.Draw(o)
    for i, r in enumerate(refs[k:k + n]):
        try:
            im = Image.open(os.path.join(F, r + ".jpg")).convert("RGB")
        except OSError:
            continue
        im.thumbnail((w - 4, h - 4), Image.LANCZOS)
        x, y = (i % 4) * w, (i // 4) * h
        o.paste(im, (x, y))
        s = "%d · %s · %dp" % (i + 1, r[:7], L[r][0])
        d.rectangle((x, y, x + d.textlength(s, font=fu) + 8, y + 21), fill=(0, 0, 0))
        d.text((x + 4, y + 1), s, font=fu, fill=(255, 230, 0))
    o.save(os.path.join(S, "hoja_%03d.jpg" % (k // n)), quality=84)
    ind.append(refs[k:k + n])
json.dump(ind, open(os.path.join(S, "indice.json"), "w", encoding="utf-8"))
print(len(refs), "casas,", len(ind), "hojas")
