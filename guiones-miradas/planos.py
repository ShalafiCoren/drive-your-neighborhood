# -*- coding: utf-8 -*-
"""Por donde va de verdad cada tapia: la misma piedra vista desde dos paradas dice a que distancia esta. El Catastro (y el sitio de la
camara) fallan unos decimetros, y en una toma ladeada eso corre una puerta un metro.

Pone la tapia de frente con dos paradas distintas, casa los detalles y saca cuanto hay que mover el plano hacia la calle (+) o hacia la
casa (-). Sale miradas/planos/<calle>.json; lo usa alzado.py. Uso: planos.py TROZO_DE_CALLE [--lejos 20]      (--lejos: para avenidas; hasta esa distancia, y busca hasta 2,6 m)"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from PIL import Image

import alzado as A
import red
from tira import orden
from vistas_de import llano

PPM, Z0, Z1 = 70, -.4, 2.6
CERCA, TOPE = 14, 1.4
LEJOS = False
SIFT = cv2.SIFT_create(4000, contrastThreshold=.015)


def rectifica(c, p, u, a, b):
    foto = np.array(Image.open(os.path.join(A.PASEO, c["n"] + ".jpg")).convert("L"))
    W, H = int((b - a) * PPM), int((Z1 - Z0) * PPM)
    S, Z = np.meshgrid(a + (np.arange(W) + .5) / PPM, Z1 - (np.arange(H) + .5) / PPM)
    x, y, z = A.proyecta(c["v"], p[0] + u[0] * S, p[1] + u[1] * S, Z, 1400, 1100)
    ok = (z > .4) & (x > 4) & (x < 1396) & (y > 90) & (y < 1055)
    im = cv2.remap(foto, np.where(ok, x, -1).astype(np.float32), np.where(ok, y, -1).astype(np.float32), cv2.INTER_AREA)
    return cv2.createCLAHE(2.5, (8, 8)).apply(im), ok.astype(np.uint8) * 255


def mide(p, q):
    """Todos los casamientos entre paradas distintas: cuanto hay que sumar a la distancia (e) segun cada uno."""
    cand, L, u, n = A.candidatas(p, q, cerca=CERCA, movido=False)
    p = np.array(p, float)
    cand = [c for c in cand if not c["n"].startswith("karta")]             # las de coche miran de frente a la calle: aqui no ayudan
    for c in cand:
        c["xc"] = float((c["v"]["x"] - p[0]) * u[0] + (c["v"]["y"] - p[1]) * u[1])
        c["parada"] = c["n"].rsplit("_", 1)[0]
        c["r"] = rectifica(c, p, u, -1., L + 1.)
        c["k"] = SIFT.detectAndCompute(*c["r"])
    es = []
    for i, a in enumerate(cand):
        for b in cand[i + 1:]:
            if a["parada"] == b["parada"] or abs(a["xc"] - b["xc"]) < 4 or a["k"][1] is None or b["k"][1] is None or min(len(a["k"][0]), len(b["k"][0])) < 10:
                continue
            for m, *o in cv2.BFMatcher().knnMatch(a["k"][1], b["k"][1], 2):
                if not o or m.distance > .86 * o[0].distance:
                    continue
                (x1, y1), (x2, y2) = a["k"][0][m.queryIdx].pt, b["k"][0][m.trainIdx].pt
                x1, x2, z1, z2 = x1 / PPM - 1, x2 / PPM - 1, Z1 - y1 / PPM, Z1 - y2 / PPM
                d = (x1 - a["xc"]) / a["fuera"] - (x2 - b["xc"]) / b["fuera"]
                if abs(x1 - x2) > 1.8 * TOPE or abs(d) < .5:
                    continue
                e = (x2 - x1) / d
                if abs(e) > TOPE:
                    continue
                ha, hb = a["v"].get("hc", A.ALTO_CAMARA), b["v"].get("hc", A.ALTO_CAMARA)
                w1, w2 = ha + (z1 - ha) * (a["fuera"] + e) / a["fuera"], hb + (z2 - hb) * (b["fuera"] + e) / b["fuera"]
                if abs(w1 - w2) < .10 and .05 < w1 < 2.4:              # las dos tienen que dar la misma altura
                    es.append((e, w1))
    return np.array(es).reshape(-1, 2), L


def moda(e, r=.09):
    if len(e) < 5:
        return None, 0
    n = [(np.abs(e - v) < r).sum() for v in e]
    k = int(np.argmax(n))
    return float(np.median(e[np.abs(e - e[k]) < r])), int(n[k])


def main():
    global CERCA, TOPE, LEJOS
    if "--lejos" in sys.argv:
        LEJOS = True
        CERCA, TOPE = float(sys.argv[sys.argv.index("--lejos") + 1]), 2.6
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    pl = {}
    for acera in orden(b, sys.argv[1]):
        dat = []
        for q in acera:
            es, L = mide(q["p"], q["q"])
            dat.append(es[:, 0] if len(es) else np.array([]))
        for i, q in enumerate(acera):
            e, n = moda(dat[i])
            j = [k for k in range(max(0, i - 2), min(len(acera), i + 3))]          # la acera entera va casi a una: si aqui casan pocos, manda el entorno
            ev, nv = moda(np.concatenate([dat[k] for k in j])) if j else (None, 0)
            usa = e if e is not None and n >= 7 and (ev is None or abs(e - ev) < .45) else ev if nv >= 12 else None      # con pocos casamientos es ruido: mejor no mover nada
            if LEJOS:                          # en la avenida cada finca va por su lado: solo lo suyo, y si casa de sobra
                usa = e if n >= 12 else None
            if usa is None:
                print(q["ref"][4:7], q["f"], "sin medida", len(dat[i]))
                continue
            pl[A.clave(q["p"], q["q"])] = round(-usa, 2)
            print(q["ref"][4:7], q["f"], "suyos: %s (%d de %d) · entorno %.2f (%d) -> mover el plano %+.2f m hacia la calle" % ("%.2f" % e if e is not None else "-", n, len(dat[i]), ev if ev is not None else 9, nv, -usa))
    A.guarda_calle("planos", llano(sys.argv[1]).replace(" ", ""), pl)


if __name__ == "__main__":
    main()
