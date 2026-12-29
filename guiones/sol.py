# -*- coding: utf-8 -*-
"""¿Dónde estaba el sol cuando se hizo la foto? Se busca con edificios de altura conocida (láser): la sombra que tendría cada uno, para cada sol posible,
tiene que caer sobre lo oscuro del suelo. Guarda bajado\\limpio\\sol.json {ux, uy: hacia dónde cae la sombra; cot: metros de sombra por metro de alto}.
Uso: python -I sol.py x0 y0 x1 y1"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import numpy as np
import cv2
cv2.setNumThreads(4)
import shapely
from shapely.geometry import box
from shapely.affinity import translate
from tiras import Foto

x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]
s, _ = K.lee()
H = c.lee_json(os.path.join(c.BAJADO, "limpio", "alturas.json"))
foto, r = Foto(), .25
caja = box(x0, y0, x1, y1)
todo = [g for ref, v in s["partes"].items() for p in v if p["plantas"] > 0 for g in K.partes(p["g"]) if g.intersects(caja.buffer(30))]
T = shapely.STRtree(todo)
casos = []
for ref, v in s["partes"].items():
    for p in v:
        h = H.get(p["id"], {})
        if not (p["g"].within(caja) and h.get("alero") and h["alero"] > 4.5 and p["g"].area > 40):
            continue
        # la sombra la hace el borde del tejado: alero, o algo más en los hastiales
        casos.append((max(K.partes(p["g"]), key=lambda g: g.area), h["alero"] + .15 * ((h.get("cumbrera") or h["alero"]) - h["alero"])))
print(len(casos), "cuerpos altos")
casos = sorted(casos, key=lambda q: -q[1] * math.sqrt(q[0].area))[:160]
datos = []
for g, h in casos:
    b = g.buffer(h * 1.3).bounds
    X, Y = np.meshgrid(np.arange(b[0], b[2], r), np.arange(b[3], b[1], -r))
    lab = cv2.cvtColor(foto.color(X, Y).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    casas = shapely.union_all([todo[k] for k in T.query(box(*b), predicate="intersects")]).buffer(.6)
    shapely.prepare(casas)
    suelo = ~shapely.contains_xy(casas, X, Y)                       # solo el suelo: sobre otros tejados la cuenta es otra
    L = cv2.GaussianBlur(lab[..., 0], (0, 0), 1.0)
    osc = (L < 42).astype(np.float32)
    datos.append((g, h, X, Y, suelo, osc))


def nota(az, cot, sub=1):
    u = np.array([math.sin(math.radians(az)), math.cos(math.radians(az))])
    a = b = n = m = 0
    for g, h, X, Y, suelo, osc in datos[::sub]:
        d = u * h * cot
        som = shapely.union_all([g, translate(g, *d), *[translate(g, *(d * f)) for f in (.25, .5, .75)]]).convex_hull if g.area > .9 * g.convex_hull.area else shapely.union_all([translate(g, *(d * f)) for f in np.linspace(0, 1, 9)])
        shapely.prepare(som)
        den = shapely.contains_xy(som, X, Y) & suelo
        cer = suelo & ~den
        bor = shapely.contains_xy(som.buffer(1.6), X, Y) & cer
        a += osc[den].sum()
        n += den.sum()
        b += osc[bor].sum()
        m += bor.sum()
    return a / max(n, 1) - b / max(m, 1)


mejor = max(((nota(az, k, 2), az, k) for az in range(270, 346, 7) for k in np.arange(.35, .95, .08)))
for paso_a, paso_k in ((3, .04), (1, .02)):
    _, A, C = mejor
    mejor = max(((nota(az, k), az, k) for az in np.arange(A - 2 * paso_a, A + 2.1 * paso_a, paso_a) for k in np.arange(C - 2 * paso_k, C + 2.1 * paso_k, paso_k)))
n, az, cot = mejor
print("la sombra cae hacia %.0f grados y mide %.2f m por metro de alto (sol a %.0f grados sobre el horizonte); contraste %.2f" % (az, cot, math.degrees(math.atan(1 / cot)), n))
for d in (-10, -5, 0, 5, 10):
    print("  rumbo %+d: %.3f" % (d, nota(az + d, cot)), end="")
print()
for d in (-.12, -.06, 0, .06, .12):
    print("  cot %+.2f: %.3f" % (d, nota(az, cot + d)), end="")
print()
c.guarda_json(os.path.join(c.BAJADO, "limpio", "sol.json"), {"rumbo": float(az), "ux": math.sin(math.radians(az)), "uy": math.cos(math.radians(az)), "cot": float(cot)})
