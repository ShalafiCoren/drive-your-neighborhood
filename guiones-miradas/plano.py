# -*- coding: utf-8 -*-
"""Recorte de la foto aerea (datos/orto) con lo que se le pida encima: parcelas, frentes, referencias, paradas.

Como modulo:  im, px = recorte(x0, y0, x1, y1, mpp)   ->  imagen y funcion (x, y) -> pixel
Uso: plano.py SALIDA.jpg x0 y0 x1 y1 METROS_POR_PIXEL [parcelas] [frentes] [refs] [paradas]
"""
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red
from PIL import Image, ImageDraw
from hoja import fuente

DATOS = _RAIZ + "/datos"
LADO = 250


def recorte(x0, y0, x1, y1, mpp):
    W, H = int(round((x1 - x0) / mpp)), int(round((y1 - y0) / mpp))
    im = Image.new("RGB", (W, H), (60, 60, 60))
    for tx in range(math.floor(x0 / LADO), math.floor((x1 - 1e-6) / LADO) + 1):
        for ty in range(math.floor(y0 / LADO), math.floor((y1 - 1e-6) / LADO) + 1):
            f = os.path.join(DATOS, "orto", "%d_%d.jpg" % (tx, ty))
            if not os.path.exists(f):
                continue
            t = Image.open(f).convert("RGB")
            e = t.width / LADO                       # pixeles por metro de la tesela
            # trozo de la tesela que cae dentro
            a0, a1 = max(x0, tx * LADO), min(x1, (tx + 1) * LADO)
            b0, b1 = max(y0, ty * LADO), min(y1, (ty + 1) * LADO)
            if a1 <= a0 or b1 <= b0:
                continue
            caja = ((a0 - tx * LADO) * e, t.height - (b1 - ty * LADO) * e, (a1 - tx * LADO) * e, t.height - (b0 - ty * LADO) * e)
            dx0, dy0 = (a0 - x0) / mpp, H - (b1 - y0) / mpp
            dw, dh = max(1, round((a1 - a0) / mpp)), max(1, round((b1 - b0) / mpp))
            im.paste(t.resize((dw, dh), Image.LANCZOS if e * mpp > 1 else Image.BICUBIC, box=caja), (round(dx0), round(dy0)))
    return im, (lambda x, y: ((x - x0) / mpp, H - (y - y0) / mpp))


def main():
    sal = sys.argv[1]
    x0, y0, x1, y1, mpp = map(float, sys.argv[2:7])
    que = set(sys.argv[7:])
    im, px = recorte(x0, y0, x1, y1, mpp)
    d = ImageDraw.Draw(im)
    fu = fuente(max(11, int(2.6 / mpp)))
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    for k, v in b.items():
        for f in v["frentes"]:
            p, q = f["linea"]
            if not (x0 - 30 < p[0] < x1 + 30 and y0 - 30 < p[1] < y1 + 30):
                continue
            if "frentes" in que:
                d.line([px(*p), px(*q)], fill=(255, 60, 60) if f["da"] and v["ocupa"] else (90, 160, 255), width=3)
        if "refs" in que and v["frentes"]:
            p, q = v["frentes"][0]["linea"]
            L = math.dist(p, q)
            nx, ny = -(q[1] - p[1]) / L, (q[0] - p[0]) / L          # hacia dentro
            c = ((p[0] + q[0]) / 2 + nx * 5, (p[1] + q[1]) / 2 + ny * 5)
            d.text(px(*c), k[4:7] if k[:2] != "30" else k[-4:], font=fu, fill=(255, 255, 0), anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0))
    if "paradas" in que:
        for s in json.load(open(os.path.join(red.RAIZ, "vistas", "paradas.json"), encoding="utf-8")):
            x, y = px(s["x"], s["y"])
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(0, 255, 120), outline=(0, 0, 0))
            if s["n"].endswith("1"):
                d.text((x + 6, y - 6), s["n"], font=fu, fill=(120, 255, 180), stroke_width=2, stroke_fill=(0, 0, 0))
    os.makedirs(os.path.dirname(os.path.abspath(sal)), exist_ok=True)
    im.save(sal, quality=88)
    print(im.size)


if __name__ == "__main__":
    main()
