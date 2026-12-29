# -*- coding: utf-8 -*-
"""La orilla y el mar -> datos\\mar.json {"nivel", "poligonos": [[anillo]], "orilla": [[x, y]…]}.

La orilla de lejos es la de OpenStreetMap. En lo que se conduce (de la playa del sur a la del norte) se lee en la foto, metro a metro: el sitio donde la arena o el muelle, claros,
pasan a agua, oscura o verde. El camino entero se elige de una vez, para que no salte de una sombrilla a otra.
Uso: python -I mar.py [--pinta salida_]"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calles as K
import comun as c
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter, uniform_filter1d
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import linemerge, unary_union
from tiras import Foto

LEJOS = 6000                                                     # hasta dónde llega el agua, mar adentro
FINO = (Point(640, -1490), Point(1980, -455))                     # entre estos dos sitios de la costa se mira la foto

if __name__ == "__main__":
    s, o = K.lee()
    L = [LineString(v["xy"]) for v in o["vias"].values() if v["tags"].get("natural") == "coastline" and len(v["xy"]) > 1]
    m = linemerge(L)
    costa = min(getattr(m, "geoms", [m]), key=lambda g: g.distance(Point(1100, -800)))
    print("costa de una pieza: %.0f m, de %s a %s" % (costa.length, tuple(round(v) for v in costa.coords[0]), tuple(round(v) for v in costa.coords[-1])))
    a, b = sorted(costa.project(p) for p in FINO)
    S = np.arange(a, b, 1.0)
    P = np.array([costa.interpolate(q).coords[0] for q in S])
    # la dirección, alisada a 25 m: las esquinas de la línea de OSM no cuentan
    Pl = np.stack([gaussian_filter1d(P[:, k], 9, mode="nearest") for k in (0, 1)], 1)
    d = np.gradient(Pl, axis=0)
    d /= np.hypot(*d.T)[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], 1)                          # a la izquierda está la tierra
    T = np.arange(-30, 34, .25)
    foto = Foto()
    X, Y = Pl[:, :1] + n[:, :1] * T[None], Pl[:, 1:] + n[:, 1:] * T[None]
    lab = cv2.cvtColor(cv2.GaussianBlur(foto.color(X, Y), (0, 0), 1.2).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    l, v = lab[..., 0], lab[..., 1]
    seco = 1 / (1 + np.exp(-(l - 50) / 3.5)) * 1 / (1 + np.exp(-(v + 2.6) / .6))      # claro y sin verde: arena, muelle, piedra
    seco = uniform_filter1d(seco, 5, axis=0)
    k = int(5 / .25)
    C = np.cumsum(np.pad(seco, ((0, 0), (1, 0))), 1)
    nota = np.full(seco.shape, -1.)
    for j in range(k, len(T) - k):
        nota[:, j] = (C[:, j + k] - C[:, j]) / k - (C[:, j] - C[:, j - k]) / k
    # y del punto hacia el mar, todo agua: una franja de arena mojada o una barca no son la orilla
    mar = np.stack([(C[:, j] / max(j, 1)) for j in range(len(T))], 1)
    nota -= .8 * mar
    nota -= .004 * np.abs(T)[None]
    D, at = nota[0].copy(), np.zeros(nota.shape, int)
    for q in range(1, len(S)):                                    # como mucho 75 cm de lado por cada metro
        z = np.stack([np.concatenate([np.full(max(0, h), -1e9), D[max(0, -h):len(D) - max(0, h)], np.full(max(0, -h), -1e9)]) - .03 * abs(h) for h in range(-3, 4)])
        w = z.argmax(0)
        D = z[w, np.arange(len(D))] + nota[q]
        at[q] = w - 3
    j = int(D.argmax())
    cam = np.zeros(len(S), int)
    for q in range(len(S) - 1, -1, -1):
        cam[q] = j
        j = max(0, min(len(T) - 1, j - int(at[q, j])))
    t = gaussian_filter1d(median_filter(T[cam], 7), 1.2)
    print("la orilla de la foto contra OSM: mediana %+.1f m tierra adentro, de %.1f a %.1f; claridad del borde %.2f" % (np.median(t), t.min(), t.max(), np.median(nota[np.arange(len(S)), cam])))
    F = Pl + n * t[:, None]
    fina = LineString(F).simplify(.12)
    antes = [q for q in costa.coords if costa.project(Point(q)) < a - 5]
    luego = [q for q in costa.coords if costa.project(Point(q)) > b + 5]
    todo = LineString([*antes, *fina.coords, *luego])
    if not todo.is_simple:
        print("la orilla se cruza consigo misma; se arregla al hacer el polígono")
    # el agua queda a la derecha: se cierra por el este
    q = list(todo.coords)
    x1 = 1000 + LEJOS + 3000
    pol = Polygon([*q, (x1, q[-1][1]), (x1, q[0][1])]).buffer(0)
    pol = max(getattr(pol, "geoms", [pol]), key=lambda g: g.area)
    pol = pol.intersection(box(-4000, -1000 - LEJOS, 1000 + LEJOS, 4000))
    pol = max(getattr(pol, "geoms", [pol]), key=lambda g: g.area)
    nivel = 0.0
    try:                                                          # la cota del agua: los puntos de agua del láser
        from tejados import nube
        xyz, cl = nube()
        import shapely
        en = shapely.contains_xy(pol.buffer(-8), xyz[:, 0], xyz[:, 1])
        z = xyz[en & (cl == 9), 2]
        print("agua en el láser: %d puntos, cota p10/p50/p90 %s; todo lo de dentro: %s" % (len(z), np.percentile(z, [10, 50, 90]).round(2) if len(z) else "-", np.percentile(xyz[en, 2], [10, 50, 90]).round(2) if en.any() else "-"))
        if len(z) > 200:
            nivel = round(float(np.median(z)), 2)
    except Exception as e:
        print("sin láser del agua:", e)
    r2 = lambda l: [[round(float(x), 2), round(float(y), 2)] for x, y in l]
    c.guarda_json(os.path.join(c.DATOS, "mar.json"), {"nivel": nivel, "poligonos": [[r2(pol.exterior.coords[:-1])] + [r2(h.coords[:-1]) for h in pol.interiors]], "orilla": [r2(fina.coords)]}, separators=(",", ":"))
    print("mar.json: nivel %.2f, %d puntos de orilla fina, %.1f km2" % (nivel, len(fina.coords), pol.area / 1e6))
    if "--pinta" in sys.argv:
        sal = sys.argv[sys.argv.index("--pinta") + 1]
        for h, (x0, y0, x1, y1) in enumerate(((760, -1300, 1000, -960), (900, -1010, 1180, -740), (1080, -860, 1330, -590), (1290, -640, 1560, -440))):
            W = 1500
            k_ = W / (x1 - x0)
            X, Y = np.meshgrid(np.arange(x0, x1, 1 / k_), np.arange(y1, y0, -1 / k_))
            im = foto.color(X, Y)
            cv2.polylines(im, [np.round((np.array(todo.coords) - (x0, y1)) * (k_, -k_)).astype(int)], False, (0, 0, 255), 1)
            cv2.polylines(im, [np.round((np.array(costa.coords) - (x0, y1)) * (k_, -k_)).astype(int)], False, (0, 255, 255), 1)
            cv2.imencode(".jpg", im, [1, 88])[1].tofile("%s%d.jpg" % (sal, h))
