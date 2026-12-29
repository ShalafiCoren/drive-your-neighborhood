# -*- coding: utf-8 -*-
"""El suelo que hay delante de una tapia, visto desde arriba, con regla en metros de esa tapia. Sirve para poner cada farola, arbol, senal o
raya en su sitio: a lo largo (s, la misma x que en su ficha) y hacia la calle (d, desde la tapia).

Uso: pie.py SALIDA REF:FRENTE|x0,y0;x1,y1 [s0:s1] [d_max] [ppm]        -> una imagen; las cosas de pie salen como rayas que se alejan: el sitio es donde EMPIEZA la raya
     pie.py donde REF:FRENTE s d                         -> x, y en el mapa del juego (la tapia va en la linea del Catastro)"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from PIL import Image, ImageDraw

import alzado as A
import nivel
import red
from hoja import fuente

_b = None


def frente(rf):
    global _b
    if _b is None:
        _b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    if ";" in rf:                                        # una linea cualquiera del mapa: x0,y0;x1,y1 (de izquierda a derecha segun se mira desde la calle)
        p, q = [tuple(float(v) for v in t.split(",")) for t in rf.split(";")]
    else:
        r, n = rf.split(":")
        r = next(k for k in _b if k.startswith(r))
        p, q = next(f for f in _b[r]["frentes"] if f["nombre"] == n)["linea"]
    L = math.dist(p, q)
    u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    return p, q, L, u, (u[1], -u[0])


def donde(rf, s, d):
    p, q, L, u, n = frente(rf)
    return round(p[0] + u[0] * s + n[0] * d, 2), round(p[1] + u[1] * s + n[1] * d, 2)


def suelo(rf, s0, s1, d0, d1, ppm, z=0.0):
    p, q, L, u, n = frente(rf)
    e = A.mueve(p, q)
    P = np.array(p, float) + np.array(n) * e
    W, H = int((s1 - s0) * ppm), int((d1 - d0) * ppm)
    S, D = np.meshgrid(s0 + (np.arange(W) + .5) / ppm, d0 + (np.arange(H) + .5) / ppm)
    X, Y = P[0] + u[0] * S + n[0] * D, P[1] + u[1] * S + n[1] * D
    sal, mejor, usadas = np.full((H, W, 3), 30, np.uint8), np.zeros((H, W)), set()
    for k, v in A.miradas().items():
        if "f" in v or not os.path.exists(A.ruta(k)):    # las de KartaView llevan el coche delante; las de una calle cerrada ya no tienen foto
            continue
        r = np.hypot(X - v["x"], Y - v["y"])
        if r.min() > 17:
            continue
        hc = nivel.camara(v, P, np.array(u), np.array(n), L, v.get("hc", A.ALTO_CAMARA) + .13) or v.get("hc", A.ALTO_CAMARA)
        a, b, prof = A.proyecta(v, X, Y, np.full_like(X, z), 1400, 1100, hc)
        ok = (prof > .5) & (a > 4) & (a < 1396) & (b > 5) & (b < 1062) & (r < 20)
        cal = np.where(ok, 1 / r, 0)
        gana = cal > mejor
        if gana.sum() < 200:
            continue
        foto = cv2.imread(A.ruta(k))
        im = cv2.remap(foto, np.where(ok, a, -1).astype(np.float32), np.where(ok, b, -1).astype(np.float32), cv2.INTER_AREA)
        sal[gana] = im[gana][:, ::-1]
        mejor = np.maximum(mejor, cal)
        usadas.add(k)
    return Image.fromarray(sal), sorted(usadas)


def main():
    if sys.argv[1] == "donde":
        print(donde(sys.argv[2], float(sys.argv[3]), float(sys.argv[4])))
        return
    sal, rf = sys.argv[1:3]
    p, q, L, u, n = frente(rf)
    s0, s1 = map(float, sys.argv[3].split(":")) if len(sys.argv) > 3 and ":" in sys.argv[3] else (-1.0, L + 1)
    d1 = float(sys.argv[4]) if len(sys.argv) > 4 else 7.0
    ppm = int(sys.argv[5]) if len(sys.argv) > 5 else 50
    im, us = suelo(rf, s0, s1, -.6, d1, ppm)
    g = ImageDraw.Draw(im, "RGBA")
    fu = fuente(18)
    for m in range(math.ceil(s0), int(s1) + 1):
        x = (m - s0) * ppm
        g.line([x, 0, x, im.height], fill=(255, 255, 0, 95 if m % 5 == 0 else 34))
        g.text((x + 2, 2), str(m), font=fu, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    for m in range(0, int(d1) + 1):
        y = (m + .6) * ppm
        g.line([0, y, im.width, y], fill=(0, 255, 255, 120 if m == 0 else 45))
        g.text((3, y + 1), str(m), font=fu, fill=(0, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    g.text((im.width - 190, im.height - 26), rf, font=fu, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    im.save(sal, quality=88)
    print(sal, im.size, us)


if __name__ == "__main__":
    main()
