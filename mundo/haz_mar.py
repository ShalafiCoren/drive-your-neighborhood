# -*- coding: utf-8 -*-
"""El mar: la malla del agua, fina en la orilla y basta mar adentro.
    python -I haz_mar.py
Lee datos\\mar.json: {"nivel": z, "poligonos": [[anillo, huecos...]], "orilla": [[x, y]...]}. Sale mar.pack: puntos (x, y, metros hasta la orilla) e indices; lo pinta src/barrio/mar.ts."""
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_JUEGO + "/pipeline/lib"]
import pack  # noqa: E402

DATOS = os.environ.get("BARRIO_DATOS") or os.path.join(os.path.dirname(AQUI), "datos")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = os.path.join(DATOS, "mar.json")
    if not os.path.isfile(p):
        print("sin mar.json")
        return
    with open(p, encoding="utf-8") as f:
        j = json.load(f)
    agua = shapely.make_valid(unary_union([Polygon(q[0], [h for h in q[1:] if len(h) > 2]).buffer(0) for q in j["poligonos"]]))
    orilla = unary_union([LineString(q) for q in j["orilla"] if len(q) > 1])
    x0, y0, x1, y1 = agua.bounds
    P, T, n = [], [], 0
    # cuadros que se parten en cuatro mientras tienen la orilla cerca: de 512 m a 8
    pila = [(x0 + i * 512, y0 + k * 512, 512.) for i in range(int((x1 - x0) // 512) + 1) for k in range(int((y1 - y0) // 512) + 1)]
    while pila:
        x, y, l = pila.pop()
        c = box(x, y, x + l, y + l)
        if not agua.intersects(c):
            continue
        d = orilla.distance(c)
        if l > 8 and d < l * 1.2:
            pila += [(x + a * l / 2, y + b * l / 2, l / 2) for a in (0, 1) for b in (0, 1)]
            continue
        g = agua.intersection(c)
        if g.is_empty or g.area < .01:
            continue
        g = shapely.segmentize(g, max(l / 2, 8.)) if l > 8 else g          # que casen con el vecino mas fino
        q = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.make_valid(g).buffer(0)))).reshape(-1, 4, 2)[:, :3]
        a = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])
        q[a < 0] = q[a < 0][:, ::-1]
        v, i = np.unique(np.round(q.reshape(-1, 2), 2), axis=0, return_inverse=True)
        P.append(np.c_[v, shapely.distance(orilla, shapely.points(v))])
        T.append(i.reshape(-1, 3) + n)
        n += len(v)
    P, T = np.concatenate(P).astype("<f4"), np.concatenate(T).astype("<u4")
    s = os.path.join(AQUI, "mar.pack")
    b = pack.write_pack(s + ".nuevo", dict(nivel=float(j.get("nivel") or 0), caja=[float(P[:, 0].min()), float(P[:, 1].min()), float(P[:, 0].max()), float(P[:, 1].max())], tris=len(T)), dict(vb=P, ib=T.ravel()))
    os.replace(s + ".nuevo", s)
    print("mar: %d puntos, %d triangulos, %.2f MB, %.0f x %.0f m, orilla %.0f m" % (len(P), len(T), b / 1e6, P[:, 0].max() - P[:, 0].min(), P[:, 1].max() - P[:, 1].min(), orilla.length))


if __name__ == "__main__":
    main()
