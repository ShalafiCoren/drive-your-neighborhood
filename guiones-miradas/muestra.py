# -*- coding: utf-8 -*-
"""El color de pintura de un punto de una tira: se compara con una pared blanca al sol de la misma tira y se quita la luz.
Uso: muestra.py TIRA.jpg BLANCO_x,y NOMBRE:x,y [NOMBRE:x,y ...]    -> #rrggbb de pintura y el nombre de la paleta que mas se parece"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

from paleta import PALETA

lin = lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
srgb = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.clip(v, 0, 1) ** (1 / 2.4) - .055)
hx = lambda c: "#%02x%02x%02x" % tuple(int(round(255 * float(np.clip(x, 0, 1)))) for x in c)


def lab(c):
    m = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]])
    x = m @ lin(np.asarray(c, float)) / np.array([.9505, 1, 1.089])
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def main():
    im = np.asarray(Image.open(sys.argv[1]).convert("RGB"), float) / 255

    def toma(s, r=7):
        x, y = map(int, s.split(","))
        q = im[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].reshape(-1, 3)
        return np.median(q, 0)

    b = toma(sys.argv[2])
    print("blanco de la foto", hx(b))
    for a in sys.argv[3:]:
        n, p = a.split(":")
        c = toma(p)
        pint = srgb(np.clip(lin(c) / lin(b) * .84, 0, 1))
        d = sorted((float(np.linalg.norm(lab(pint) - lab([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]))), k) for k, h in PALETA.items())
        print("%-16s foto %s  pintura %s  ->  %s" % (n, hx(c), hx(pint), ", ".join("%s (%.0f)" % (k, v) for v, k in d[:3])))


if __name__ == "__main__":
    main()
