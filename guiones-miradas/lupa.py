# -*- coding: utf-8 -*-
"""Lupa: trozos de una tapia puestos de frente y a escala, para ver de que es (celosia, piedra, losa, reja).
Uso: lupa.py SALIDA.jpg COLUMNAS REF:FRENTE:x0-x1:z0-z1 [...]        (metros de la regla de la tapia)"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from PIL import Image

import alzado as A
import red
from hoja import hoja


def trozo(b, ref, fr, x0, x1, z0, z1, ppm=260):
    k = next(k for k in b if k.startswith(ref))
    f = next(f for f in b[k]["frentes"] if f["nombre"] == fr)
    p, q = f["linea"]
    cand, L, u, n = A.candidatas(p, q)
    e = A.mueve(p, q)
    m = (x0 + x1) / 2
    en = lambda c: int(np.abs(c["s"] - m).argmin())
    v = [c for c in cand if c["ve"][en(c)]]
    if not v:
        return Image.new("RGB", (300, 200)), ref + " sin vista"
    c = max(v, key=lambda c: c["cal"][en(c)])
    W, H = int((x1 - x0) * ppm), int((z1 - z0) * ppm)
    S, Z = np.meshgrid(x0 + (np.arange(W) + .5) / ppm, z1 - (np.arange(H) + .5) / ppm)
    a, bb, _ = A.proyecta(c["v"], p[0] + u[0] * S + n[0] * e, p[1] + u[1] * S + n[1] * e, Z, *A.tam(c["v"]))
    r = cv2.remap(cv2.imread(A.ruta(c["n"])), a.astype(np.float32), bb.astype(np.float32), cv2.INTER_CUBIC)
    return Image.fromarray(r[:, :, ::-1]), "%s %s  %.1f-%.1f m  z %.1f-%.1f" % (ref[-3:], fr, x0, x1, z0, z1)


def tramo(s):
    """«-.3-1.6» -> -.3, 1.6"""
    i = s.index("-", 1)
    return float(s[:i]), float(s[i + 1:])


def main():
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    ims = []
    for a in sys.argv[3:]:
        ref, fr, x, z = a.split(":")
        ims.append(trozo(b, ref, fr, *tramo(x), *tramo(z)))
    print(hoja(sys.argv[1], int(sys.argv[2]), 1920 // int(sys.argv[2]), ims))


if __name__ == "__main__":
    main()
