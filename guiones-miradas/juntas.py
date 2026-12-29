# -*- coding: utf-8 -*-
"""Las juntas entre casa y casa: el ultimo metro y medio de una tapia y el primero de la siguiente, desde las dos mejores paradas.
La raya roja es la linde. A la izquierda, la regla de la casa de la izquierda; a la derecha, la de la casa de la derecha (0 en la linde).

Uso: juntas.py TROZO_DE_CALLE [desde-hasta]      hojas miradas/laminas/juntas_<calle>_NN.jpg, seis juntas por hoja"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from PIL import Image, ImageDraw

import alzado as A
import red
from hoja import fuente
from tira import orden
from vistas_de import llano

PPM, Z0, Z1, LADO = 150, -.15, 2.45, 1.5


def vista(q, s0, s1, cual):
    """De s0 a s1 de la tapia de q, puesta de frente, desde la parada numero `cual` de las que mejor la ven."""
    p, f = q["p"], q["q"]
    cand, L, u, n = A.candidatas(p, f)
    e = A.mueve(p, f)
    m = (s0 + s1) / 2
    en = lambda c: int(np.abs(c["s"] - m).argmin())
    v = sorted((c for c in cand if c["ve"][en(c)]), key=lambda c: -c["cal"][en(c)])
    vistas, par = [], set()
    for c in v:
        k = c["n"].rsplit("_", 1)[0]
        if k not in par:
            par.add(k)
            vistas.append(c)
    W, H = int((s1 - s0) * PPM), int((Z1 - Z0) * PPM)
    if cual >= len(vistas):
        return Image.new("RGB", (W, H), (60, 60, 66))
    c = vistas[cual]
    S, Z = np.meshgrid(s0 + (np.arange(W) + .5) / PPM, Z1 - (np.arange(H) + .5) / PPM)
    a, b, _ = A.proyecta(c["v"], p[0] + u[0] * S + n[0] * e, p[1] + u[1] * S + n[1] * e, Z, *A.tam(c["v"]))
    r = cv2.remap(cv2.imread(A.ruta(c["n"])), a.astype(np.float32), b.astype(np.float32), cv2.INTER_CUBIC)
    return Image.fromarray(r[:, :, ::-1])


def regla(im, L, s0, izq, der):
    d, fu = ImageDraw.Draw(im, "RGBA"), fuente(17)
    X = lambda s: (s - s0) * PPM
    for k in range(int(np.ceil(s0 * 5)), int((s0 + im.width / PPM) * 5) + 1):
        s = k / 5
        if s < L - .02:
            d.line([X(s), 0, X(s), im.height], fill=(255, 255, 0, 120 if k % 5 == 0 else 45))
            if k % 5 == 0 or k % 5 in (2, 3):
                d.text((X(s) + 2, 2), "%.1f" % s, font=fu, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    for k in range(0, 9):
        s = L + k / 5
        if X(s) < im.width:
            d.line([X(s), 0, X(s), im.height], fill=(0, 255, 255, 120 if k % 5 == 0 else 45))
            if k and (k % 5 == 0 or k % 5 in (2, 3)):
                d.text((X(s) + 2, 2), "%.1f" % (k / 5), font=fu, fill=(0, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    for z in (0, .5, 1, 1.5, 2):
        y = (Z1 - z) * PPM
        d.line([0, y, im.width, y], fill=(255, 255, 255, 80))
        d.text((2, y - 19), "%.1f" % z, font=fu, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    d.line([X(L), 0, X(L), im.height], fill=(255, 40, 40), width=3)
    d.text((6, im.height - 24), izq, font=fuente(21), fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    d.text((im.width - 62, im.height - 24), der, font=fuente(21), fill=(0, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    return im


def main():
    trozo = sys.argv[1]
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    j = []
    for acera in orden(b, trozo):
        for i, q in enumerate(acera):
            r = acera[i + 1] if i + 1 < len(acera) else None
            hueco = sum((x - y) * u for x, y, u in zip(r["p"], q["q"], q["u"])) if r else 9
            j.append((q, q["L"], q["ref"][4:7], r["ref"][4:7] if r and hueco < .5 else ""))
            if hueco >= .5 and r:
                j.append((r, 0.0, "", r["ref"][4:7]))
    a, z = map(int, sys.argv[2].split("-")) if len(sys.argv) > 2 else (1, len(j))
    j = j[a - 1:z]
    for h in range(0, len(j), 6):
        t = j[h:h + 6]
        W, H = int(2 * LADO * PPM), int((Z1 - Z0) * PPM)
        im = Image.new("RGB", (len(t) * (W + 6), 2 * (H + 6)), (20, 20, 22))
        for i, (q, L, izq, der) in enumerate(t):
            for f in (0, 1):
                im.paste(regla(vista(q, L - LADO, L + LADO, f), L, L - LADO, izq, der), (i * (W + 6), f * (H + 6)))
        if im.width > 2400:
            im = im.resize((2400, int(im.height * 2400 / im.width)), Image.LANCZOS)
        s = os.path.join(red.RAIZ, "laminas", "juntas_%s_%02d.jpg" % (llano(trozo).replace(" ", ""), (a - 1 + h) // 6 + 1))
        im.save(s, quality=90)
        print(os.path.basename(s), im.size, " ".join("%s|%s" % (x[2], x[3]) for x in t))


if __name__ == "__main__":
    main()
