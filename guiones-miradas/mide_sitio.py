# -*- coding: utf-8 -*-
"""Medir en una vista de mira_sitio.py (1400 x 1100, focal 912, ojo a 2,35 m). El sitio de la camara tiene 0,5-1,5 m de error: comprueba con algo del Catastro.

mide_sitio.py ID NN suelo PX,PY …                  -> x,y del punto del suelo que se ve en ese pixel
mide_sitio.py ID NN alto X,Y PX,PY …               -> altura de lo que se ve en el pixel, si esta en la vertical de X,Y
mide_sitio.py ID NN pared X0,Y0 X1,Y1 PX,PY …      -> en el plano de esa pared: metros desde X0,Y0 y altura (sirve para sacar x y z de ventanas, puertas y rotulos)
mide_sitio.py ID NN pixel X,Y,Z …                  -> en que pixel cae un punto del mapa (para comprobar la camara)
"""
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import sys

R = _RAIZ + "/miradas/vistas/sitios"
F, W, H, OJO = 912.0, 1400, 1100, 2.35


def rayo(q, px, py):
    c, r = math.radians(q["cabeceo"]), math.radians(q["rumbo"])
    xn, yn = (px - W / 2) / F, (py - H / 2) / F
    f, up = math.cos(c) - yn * math.sin(c), -(yn * math.cos(c) + math.sin(c))
    return math.sin(r) * f + math.cos(r) * xn, math.cos(r) * f - math.sin(r) * xn, up


def suelo(q, px, py):
    d = rayo(q, px, py)
    if d[2] >= -1e-3:
        return None
    t = OJO / -d[2]
    return round(q["x"] + d[0] * t, 2), round(q["y"] + d[1] * t, 2)


def alto(q, px, py, x, y):
    d = rayo(q, px, py)
    return round(OJO + math.hypot(x - q["x"], y - q["y"]) * d[2] / math.hypot(d[0], d[1]), 2)


def pared(q, px, py, a, b):
    d = rayo(q, px, py)
    L = math.dist(a, b)
    u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    n = (u[1], -u[0])
    k = d[0] * n[0] + d[1] * n[1]
    if abs(k) < 1e-6:
        return None
    t = ((a[0] - q["x"]) * n[0] + (a[1] - q["y"]) * n[1]) / k
    if t <= 0:
        return None
    x, y = q["x"] + d[0] * t, q["y"] + d[1] * t
    return round((x - a[0]) * u[0] + (y - a[1]) * u[1], 2), round(OJO + d[2] * t, 2)


def pixel(q, x, y, z):
    c, r = math.radians(q["cabeceo"]), math.radians(q["rumbo"])
    dx, dy, dz = x - q["x"], y - q["y"], z - OJO
    fw, de = dx * math.sin(r) + dy * math.cos(r), dx * math.cos(r) - dy * math.sin(r)
    pf, up = fw * math.cos(c) - dz * math.sin(c), fw * math.sin(c) + dz * math.cos(c)
    return (round(W / 2 + F * de / pf), round(H / 2 - F * up / pf)) if pf > .1 else None


if __name__ == "__main__":
    q = json.load(open(os.path.join(R, sys.argv[1], "vistas.json"), encoding="utf-8"))[sys.argv[2]]
    que, a = sys.argv[3], [tuple(float(v) for v in s.split(",")) for s in sys.argv[4:]]
    if que == "suelo":
        for p in a:
            print(p, "->", suelo(q, *p))
    elif que == "alto":
        for p in a[1:]:
            print(p, "->", alto(q, *p, *a[0]))
    elif que == "pared":
        for p in a[2:]:
            print(p, "->", pared(q, *p, a[0], a[1]))
    else:
        for p in a:
            print(p, "->", pixel(q, *p))
