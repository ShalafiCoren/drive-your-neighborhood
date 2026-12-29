# -*- coding: utf-8 -*-
"""El color de una pared de verdad, quitando la luz y el revelado de la foto: se compara con algo blanco que tenga la misma luz en la misma foto.
Uso:  python -I tono.py MIRADA blanco:x0,y0,x1,y1 nombre:x0,y0,x1,y1 …        (pixeles de la foto; `blanco` = pared, puerta o rejilla blanca con la misma luz)
      python -I tono.py RUTA.jpg …                                             (vale cualquier foto)
Da el color de la foto y el de la pared con la cal blanca de las fichas (#f1efe9). El revelado de Apple aplana las luces: por eso no vale leer el color a pelo."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image

CAL = (0xF1, 0xEF, 0xE9)
PINTURA = (0xD9, 0xD7, 0xD0)                             # la raya blanca del suelo: para el suelo se compara con una cebra (`pintura:` en vez de `blanco:`)


def lineal(v):
    v = np.asarray(v, float) / 255
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055) * 255


def hexa(v):
    return "#%02x%02x%02x" % tuple(int(round(float(t))) for t in v)


def tono(im, caja, blanco=None, cal=CAL):
    """Color (0..255) de la caja en la foto y, si hay blanco, el de la pared."""
    a = np.asarray(im)
    f = np.median(a[caja[1]:caja[3], caja[0]:caja[2]].reshape(-1, 3), 0)
    if blanco is None:
        return f, None
    b = np.median(a[blanco[1]:blanco[3], blanco[0]:blanco[2]].reshape(-1, 3), 0)
    return f, srgb(np.minimum(1, lineal(f) / np.maximum(1e-4, lineal(b))) * lineal(cal))


if __name__ == "__main__":
    q = sys.argv[1]
    if not os.path.isfile(q):
        q = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "miradas", "vistas", "paseo", q + ".jpg")
    im = Image.open(q).convert("RGB")
    c = [(t.split(":")[0], [int(v) for v in t.split(":")[1].split(",")]) for t in sys.argv[2:]]
    b, cal = next(((v, CAL if n == "blanco" else PINTURA) for n, v in c if n in ("blanco", "pintura")), (None, CAL))
    for n, v in c:
        f, p = tono(im, v, b, cal)
        print("%-18s foto %s%s" % (n, hexa(f), "" if p is None else "   pared %s" % hexa(p)))
