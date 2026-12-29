# -*- coding: utf-8 -*-
"""Parejas para que las mire quien no las ha hecho: a la izquierda la foto aérea, a la derecha el mismo sitio dibujado solo con los datos. Sin coordenadas ni nombres.
Uso: python -I parejas.py carpeta lado_m px_por_m x,y x,y …      (centros de cada cuadro)  -> carpeta\\pareja_01.jpg …"""
import glob
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import cv2
import numpy as np
import shapely
from tiras import Foto

GRIS = {"asfalto": (140, 142, 143), "hormigon": (178, 184, 188), "tierra": (150, 182, 205), "adoquin": (120, 130, 165)}
ACERA = {"baldosa_roja": (165, 170, 205), "baldosa_gris": (190, 196, 200), "mediana": (205, 210, 212), "isleta": (205, 210, 212)}

# usos del suelo de las coronas
USO = {"urbano": (185, 200, 212), "industrial": (190, 195, 205), "cultivo_arbolado": (105, 150, 130), "cultivo": (105, 170, 145), "barbecho": (140, 170, 190), "matorral": (120, 160, 160), "pinar": (75, 115, 75), "invernadero": (238, 240, 240),
       "salina": (205, 185, 215), "base_aerea": (165, 185, 180), "pista": (120, 122, 125), "parque": (120, 160, 125), "deportivo": (110, 150, 200), "golf": (100, 190, 120), "balsa": (140, 100, 55), "playa": (175, 215, 235)}
MAR = (165, 125, 70)


def bgr(h, d=(170, 185, 200)):
    return tuple(int(h[k:k + 2], 16) for k in (5, 3, 1)) if isinstance(h, str) and h.startswith("#") and len(h) == 7 else d


def dibuja(x0, y0, L, k):
    n = int(L * k)
    im = np.full((n, n, 3), (165, 190, 205), np.uint8)              # suelo sin nada: tierra clara
    pt = lambda p: np.round(np.c_[(np.asarray(p, float)[:, 0] - x0) * k, (y0 + L - np.asarray(p, float)[:, 1]) * k]).astype(np.int32)
    T = [(i, j) for i in range(int(x0 // 250), int((x0 + L) // 250) + 1) for j in range(int(y0 // 250), int((y0 + L) // 250) + 1)]

    def capa(q):
        for i, j in T:
            f = os.path.join(c.DATOS, q, c.nombre(i, j) + ".json")
            f = f if os.path.exists(f) else os.path.join(c.DATOS, "corona", q, c.nombre(i, j) + ".json")
            if os.path.exists(f):
                yield from c.lee_json(f)

    def rellena(p, col):
        m = np.zeros((n, n), np.uint8)
        for a, q in enumerate(p):
            cv2.fillPoly(m, [pt(q)], 0 if a else 255)
        im[m > 0] = col

    if k < .4:                                                      # el mapa entero: con esto basta, y las fincas sobran
        pass
    else:
        for p in capa("parcelas"):
            rellena(p["poligono"], {"casa": (185, 200, 212), "edificio": (185, 200, 212), "parque": (120, 160, 125), "cultivo": (140, 175, 185)}.get(p["tipo"], (160, 185, 200)))
    con_suelo = [t for t in T if os.path.exists(os.path.join(c.DATOS, "corona", "suelos", c.nombre(*t) + ".json"))]
    if con_suelo:
        for q in capa("suelos"):
            rellena(q["poligono"], USO.get(q["uso"], (160, 185, 202)))
        with open(os.path.join(c.DATOS, "corona", "agua.json"), encoding="utf-8") as f:
            a = json.load(f)
        for que, col in (("mar", MAR), ("balsas", USO["balsa"])):
            for p in a.get(que) or ():
                p = p["poligono"] if isinstance(p, dict) else p
                v = np.asarray(p[0], float)
                if v[:, 0].max() > x0 and v[:, 0].min() < x0 + L and v[:, 1].max() > y0 and v[:, 1].min() < y0 + L:
                    rellena(p, col)
    for q in capa("calzadas"):
        rellena(q["poligono"], GRIS.get(q["firme"], GRIS["asfalto"]))
    for q in capa("aceras"):
        rellena(q["poligono"], ACERA.get(q["tipo"], ACERA["baldosa_gris"]))
    for q in capa("marcas"):
        if q.get("poligono"):
            if q["tipo"] == "paso_cebra":
                a = pt(q["poligono"][0]).astype(np.float32)
                (cx, cy), (w, h), g = cv2.minAreaRect(a)
                if w < h:
                    w, h, g = h, w, g + 90
                e1, e2 = np.array([math.cos(math.radians(g)), math.sin(math.radians(g))]), np.array([-math.sin(math.radians(g)), math.cos(math.radians(g))])
                m = np.zeros((n, n), np.uint8)
                cv2.fillPoly(m, [pt(q["poligono"][0])], 255)
                z = np.zeros((n, n), np.uint8)
                largo, corto = (w, h)
                for s in np.arange(-largo / 2, largo / 2, k):            # barras a lo largo de la marcha: se reparten por el lado largo
                    p = [np.array([cx, cy]) + e1 * s - e2 * corto / 2, np.array([cx, cy]) + e1 * (s + .5 * k) - e2 * corto / 2, np.array([cx, cy]) + e1 * (s + .5 * k) + e2 * corto / 2, np.array([cx, cy]) + e1 * s + e2 * corto / 2]
                    cv2.fillPoly(z, [np.round(p).astype(np.int32)], 255)
                im[(m > 0) & (z > 0)] = (235, 238, 240)
            else:
                rellena(q["poligono"], (232, 235, 238))
        elif q.get("linea"):
            cv2.polylines(im, [pt(q["linea"])], False, (232, 235, 238), max(1, int(round(q.get("ancho", .12) * k))), cv2.LINE_AA)
    for p in capa("parcelas"):
        if p["tipo"] in ("casa", "edificio"):
            cv2.polylines(im, [pt(p["poligono"][0])], True, (235, 238, 240), max(1, int(.2 * k)), cv2.LINE_AA)
    for e in capa("edificios"):
        for q in e["partes"]:
            if q["plantas"] > 0:
                rellena(q["poligono"], bgr(e.get("color_techo") or q.get("color_techo"), (195, 200, 205) if q.get("tejado") == "plano" else (125, 150, 180)))
                cv2.polylines(im, [pt(q["poligono"][0])], True, (70, 85, 105), 1, cv2.LINE_AA)
    A = []
    for q in capa("plantaciones"):                                  # huertos: las filas, desde un árbol de la foto
        g = shapely.Polygon(q["poligono"][0])
        r = math.radians(q["rumbo"])
        u, v = np.array([math.sin(r), math.cos(r)]) * q["entre_arboles"], np.array([math.cos(r), -math.sin(r)]) * q["entre_filas"]
        m = int(math.hypot(g.bounds[2] - g.bounds[0], g.bounds[3] - g.bounds[1]) / min(q["entre_arboles"], q["entre_filas"])) + 2
        I, J = np.meshgrid(np.arange(-m, m + 1), np.arange(-m, m + 1))
        P = np.asarray(q["origen"], float) + I.reshape(-1, 1) * u + J.reshape(-1, 1) * v
        A += [(a, b, q["copa"], "") for a, b in P[shapely.contains_xy(g, P)]]
    for q in capa("arboles"):
        A.append((q[0], q[1], q[3] or 3, q[4]))
    for f in glob.glob(os.path.join(c.DATOS, "calles", "*.json")):
        for q in c.lee_json(f).get("arboles") or ():
            A = [w for w in A if math.dist(w[:2], (q["x"], q["y"])) > 4 or len(w) == 5] + [(q["x"], q["y"], q.get("copa") or 3, q.get("especie", ""), 1)]
    capa_ = im.copy()
    for q in A:
        p = pt([q[:2]])[0]
        cv2.circle(capa_, tuple(int(v) for v in p), int(q[2] / 2 * k), (60, 95, 62), -1, cv2.LINE_AA)
    return cv2.addWeighted(capa_, .85, im, .15, 0)


if __name__ == "__main__":
    D, L, k = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
    os.makedirs(D, exist_ok=True)
    foto = Foto("pnoa1000", 1000, 4096) if "--lejos" in sys.argv else Foto()        # la de lejos cubre los 9 x 9 km a 25 cm
    sys.argv = [q for q in sys.argv if q != "--lejos"]
    for z, q in enumerate(sys.argv[4:]):
        x, y = [float(v) for v in q.split(",")]
        x0, y0 = x - L / 2, y - L / 2
        e = (np.arange(int(L * k)) + .5) / k
        X, Y = np.meshgrid(x0 + e, y0 + L - e)
        a = cv2.convertScaleAbs(foto.color(X, Y), alpha=1.15)
        b = dibuja(x0, y0, L, k)
        s = np.full((a.shape[0], 10, 3), 255, np.uint8)
        cv2.imencode(".jpg", np.hstack([a, s, b]), [1, 90])[1].tofile(os.path.join(D, "pareja_%02d.jpg" % (z + 1)))
    print(len(sys.argv) - 4, "parejas")
