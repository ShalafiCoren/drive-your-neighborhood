# -*- coding: utf-8 -*-
"""Los puentes y los pasos por debajo de los 9 x 9 km: por dónde va el tablero, a qué cota y dónde está el suelo de debajo.

El terreno del IGN trae unas veces el tablero y otras el suelo. Aquí el tablero se tiende entre las dos orillas (la carretera, a 6-14 m de cada punta) y el suelo
de debajo se lee a los lados. Sale datos\\corona\\puentes.json. Uso: python -I corona_puentes.py"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import coronas as Q
import numpy as np
import rasterio
from shapely.geometry import LineString
from shapely.ops import linemerge

s, o = K.lee()
with rasterio.open(os.path.join(c.BAJADO, "lidar", "listo", "terreno_1m_9x9km.tif")) as f:
    Z = f.read(1)[::-1]


def z(p):
    p = np.atleast_2d(p)
    i, j = np.clip((p[:, 1] + 5000).astype(int), 0, 8999), np.clip((p[:, 0] + 4000).astype(int), 0, 8999)
    v = Z[i, j].astype(float)
    return np.where(v > -50, v, np.nan)


def cadenas(que):
    """Las vías seguidas con la misma marca, unidas."""
    G = {}
    for v in o["vias"].values():
        t = v["tags"]
        if t.get("highway") in K.ANCHO and que(t) and len(v["xy"]) > 1:
            G.setdefault((t["highway"], t.get("name"), t.get("oneway") in ("yes", "1", "true")), []).append(v)
    for (h, nombre, uno), l in G.items():
        g = linemerge([LineString(v["xy"]) for v in l]) if len(l) > 1 else LineString(l[0]["xy"])
        for q in getattr(g, "geoms", [g]):
            m = q.centroid
            if -4000 < m.x < 5000 and -5000 < m.y < 4000 and q.length > 3:
                yield h, nombre, uno, q, [v["id"] for v in l if LineString(v["xy"]).distance(q.interpolate(.5, normalized=True)) < 1 or q.buffer(.1).contains(LineString(v["xy"]))]


def mide(h, nombre, uno, g, ids, hondo):
    n = max(2, int(g.length / 4) + 1)
    S = np.linspace(0, g.length, n)
    P = np.array([g.interpolate(q).coords[0] for q in S])
    a, b = P[0] - P[1], P[-1] - P[-2]
    a, b = a / np.hypot(*a), b / np.hypot(*b)
    E = np.arange(6, 14.1, 2)[:, None]
    za, zb = np.nanmedian(z(P[0] + a * E)), np.nanmedian(z(P[-1] + b * E))
    d = np.gradient(P, axis=0)
    d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]
    N = np.stack([-d[:, 1], d[:, 0]], 1)
    v0 = next(v for v in o["vias"].values() if v["id"] == ids[0])["tags"] if ids else {}
    car = int(v0["lanes"]) if str(v0.get("lanes", "")).isdigit() else None
    w = max(3.5 * car + 1, 4.5) if car else K.ANCHO[h] if not uno else max(4.5, K.ANCHO[h] * .7)
    lado = np.stack([z(P + N * q) for q in (w / 2 + 3, w / 2 + 6, w / 2 + 10, -w / 2 - 3, -w / 2 - 6, -w / 2 - 10)])
    suelo = np.nanmin(np.sort(lado, 0)[:3], 0) if hondo is None else np.nanmedian(lado, 0)
    tab = za + (zb - za) * S / max(g.length, 1e-6)
    m = c.tesela(*P[len(P) // 2])
    return {"osm": ids, "tipo": h, "nombre": nombre, "sentido_unico": uno, "ancho": round(w, 1), "corona": Q.corona_de(*m), "linea": [[round(float(x), 2), round(float(y), 2)] for x, y in P],
            "z": [round(float(q), 2) for q in tab], "suelo": [None if not math.isfinite(q) else round(float(min(q, t) if hondo is None else q), 2) for q, t in zip(suelo, tab)]}


pu = [mide(*q, None) for q in cadenas(lambda t: t.get("bridge") not in (None, "no"))]
tu = [mide(*q, True) for q in cadenas(lambda t: t.get("tunnel") not in (None, "no", "building_passage"))]
c.guarda_json(os.path.join(Q.RAIZ, "puentes.json"), {"puentes": pu, "pasos_por_debajo": tu}, separators=(",", ":"))
print(len(pu), "puentes,", len(tu), "pasos por debajo")
for q in sorted(pu, key=lambda q: -len(q["z"]))[:16]:
    print(q["corona"], q["tipo"], q["nombre"], q["ancho"], "m;", [round(v) for v in q["linea"][len(q["linea"]) // 2]], "tablero", q["z"][0], "->", q["z"][-1], "| suelo más bajo", min(v for v in q["suelo"] if v is not None))
for q in tu[:12]:
    print("debajo:", q["corona"], q["tipo"], q["nombre"], [round(v) for v in q["linea"][len(q["linea"]) // 2]], "z", q["z"][0], "->", q["z"][-1], "| arriba", max(v for v in q["suelo"] if v is not None))
