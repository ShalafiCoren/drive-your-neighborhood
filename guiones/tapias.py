# -*- coding: utf-8 -*-
"""Altura de las tapias con el láser de 2016-17, lado a lado de cada finca, y su comparación con las fichas hechas mirando las fotos.

Un muro de 20 cm recibe pocos puntos: se juntan los que caen a menos de 45 cm de la línea de la finca y lejos de las casas. Lado con menos de tres
puntos por encima de medio metro: sin dato, y no se inventa.
Uso: python -I tapias.py tx0 ty0 tx1 ty1 [--mira]      escribe datos\\tapias\\<tx>_<ty>.json; con --mira solo compara
"""
import glob
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.strtree import STRtree
from terreno import Terreno
from tejados import nube

FUERA, DENTRO = .45, .45


def mide(l, casas, T, xy, h, lejos=.7):
    """Lo que hay encima de una línea -> (alto, puntos altos, puntos en total, metros libres de casa)"""
    libre = l.difference(casas.buffer(lejos)) if casas is not None else l
    if libre.is_empty or libre.length < 1.5:
        return None, 0, 0, 0.
    i = T.query(libre.buffer(FUERA, cap_style="flat"), predicate="contains")
    q = h[i]
    q = q[q < 4.2]
    a = np.sort(q[(q > .55) & (q < 3.4)])
    if len(a) < 3:
        return None, len(a), len(q), libre.length
    # la coronación: el tercio alto de los puntos, sin el último por si es una rama
    n = max(2, int(math.ceil(len(a) * .45)))
    b = a[-n:-1] if len(a) > 5 else a[-n:]
    return float(np.median(b)), len(a), len(q), libre.length


if __name__ == "__main__":
    tx0, ty0, tx1, ty1 = [int(v) for v in sys.argv[1:5]]
    mira = "--mira" in sys.argv
    s, _ = K.lee()
    Z = Terreno()
    xyz, cl = nube()
    m = (xyz[:, 0] > tx0 * 250 - 20) & (xyz[:, 0] < tx1 * 250 + 270) & (xyz[:, 1] > ty0 * 250 - 20) & (xyz[:, 1] < ty1 * 250 + 270)
    xyz = xyz[m]
    h = xyz[:, 2] - Z(xyz[:, 0], xyz[:, 1])
    T = STRtree(shapely.points(xyz[:, :2]))
    G = [p["g"] for ref, v in s["partes"].items() for p in v if p["plantas"] > 0]
    TC = STRtree(G)

    def casas(l):
        i = TC.query(l.buffer(2), predicate="intersects")
        return shapely.union_all([G[k] for k in i]) if len(i) else None
    # 1. contra las fichas
    pares = []
    for f in glob.glob(os.path.join(c.DATOS, "fichas", "*.json")):
        q = c.lee_json(f)
        for fr in q.get("frentes") or []:
            l = LineString(fr["linea"])
            if l.length < 4:
                continue
            w = a = 0
            for t in fr.get("tramos") or []:
                if t.get("alto") and t.get("que") in ("muro", "seto", "puerta", "cochera", "pilar"):
                    w += t.get("ancho", 0)
                    a += t.get("ancho", 0) * t["alto"]
            if w < 3:
                continue
            x = mide(l, casas(l), T, None, h)
            pares.append((q["id"], fr.get("calle"), a / w, x[0], x[1], x[2], x[3], bool(fr.get("verde"))))
    con = [p for p in pares if p[3] is not None]
    print("frentes con ficha:", len(pares), "| con dato del láser:", len(con))
    for p in con:
        print("  %-15s %-24s ficha %.2f  láser %.2f (%d puntos altos de %d, %.0f m)%s" % (p[0], (p[1] or "")[:24], p[2], p[3], p[4], p[5], p[6], " con verde" if p[7] else ""))
    if con:
        d = np.array([p[3] - p[2] for p in con])
        print("láser menos ficha: mediana %+.2f, dispersión %.2f, p10 %+.2f p90 %+.2f" % (np.median(d), np.median(np.abs(d - np.median(d))) * 1.48, *np.percentile(d, [10, 90])))
    if mira:
        sys.exit()
    # 2. todas las fincas
    n = [0, 0, 0]
    altos = []
    sal = {(i, j): [] for i in range(tx0, tx1 + 1) for j in range(ty0, ty1 + 1)}
    visto = {}
    for i in range(tx0, tx1 + 1):
        for j in range(ty0, ty1 + 1):
            f = os.path.join(c.DATOS, "parcelas", c.nombre(i, j) + ".json")
            for p in c.lee_json(f) if os.path.exists(f) else []:
                if p["tipo"] not in ("casa", "edificio", "solar"):
                    continue
                a = np.array(p["poligono"][0])
                for l in p["lados"]:
                    A, B = a[l["lado"]], a[(l["lado"] + 1) % len(a)]
                    if np.hypot(*(B - A)) < 2.5:
                        continue
                    k = tuple(sorted([tuple(np.round(A, 1)), tuple(np.round(B, 1))]))         # el muro entre dos vecinos es uno
                    if k in visto:
                        continue
                    visto[k] = 1
                    g = LineString([A, B])
                    alto, na, nt, libre = mide(g, casas(g), T, None, h)
                    n[0] += 1
                    if alto is None:
                        # muchos puntos y ninguno alto: ahí no hay tapia (abierto o un bordillo)
                        if nt >= 6 and na == 0:
                            n[2] += 1
                            sal[i, j].append({"finca": p["id"], "lado": l["lado"], "da": l["tipo"], "linea": [[round(float(v), 2) for v in A], [round(float(v), 2) for v in B]], "alto": 0, "puntos": nt, "tipo": "nada"})
                        continue
                    n[1] += 1
                    altos.append(alto)
                    sal[i, j].append({"finca": p["id"], "lado": l["lado"], "da": l["tipo"], "linea": [[round(float(v), 2) for v in A], [round(float(v), 2) for v in B]], "alto": round(alto, 2), "puntos": na, "tipo": "muro_valla", "color": None})
    for (i, j), v in sal.items():
        c.guarda_json(os.path.join(c.DATOS, "tapias", c.nombre(i, j) + ".json"), v, separators=(",", ":"))
    print("lados", n[0], "| con altura", n[1], "| sin tapia", n[2], "| altura p10..p90", np.percentile(altos, [10, 25, 50, 75, 90]).round(2))
