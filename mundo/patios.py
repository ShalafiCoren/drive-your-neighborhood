# -*- coding: utf-8 -*-
"""El suelo de los patios. Detras de las tapias de aqui hay baldosa, hormigon o grava, casi nunca tierra. La foto aerea dice si un patio es de obra o de jardin, y de que color es.

    de(t, resto, lee)  ->  [(poligono, color, semilla, ex)]   para pon_suelo(..., ACERA, color, semilla, None, ex):  7/0 baldosa de 40 · 7/1 hormigon en losas de 3 m · 8 grava
"""
import hashlib

import numpy as np
import shapely
from shapely.geometry import Polygon

from piezas import Foto, L

_y = np.linspace(1e-4, 1, 2000)
_sale = _y * (.256 * _y ** -.449 + 1.553 * np.maximum(_y - .259, 0) ** 2)      # lo mismo que `de_foto_al_sol` (barrio.wgsl), para darle la vuelta


def color_para(a):
    """El color sRGB que, pasado por `de_foto_al_sol`, da ese albedo."""
    l = float(a @ (.2126, .7152, .0722))
    c = np.clip(a * float(np.interp(l, _sale, _y)) / max(l, 1e-4), 0, 1)
    c = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
    return tuple(int(round(v)) for v in np.clip(c * 255, 0, 255))


def _pol(p):
    return Polygon(p[0], p[1:]).buffer(0)


def de(t, resto, lee):
    f = Foto(t)
    if f.a is None or resto.is_empty:
        return []
    casas = [_pol(p["poligono"]) for e in lee("edificios", t) or [] for p in e["partes"]]
    arbol = shapely.STRtree(casas) if casas else None
    s = []
    for q in lee("parcelas", t) or []:
        if q.get("tipo") not in ("casa", "edificio"):
            continue
        g = _pol(q["poligono"])
        if g.area > (2500 if q["tipo"] == "casa" else 5000):
            continue
        suyas = [casas[k] for k in arbol.query(g, predicate="intersects")] if arbol else []
        techo = shapely.unary_union([c for c in suyas if c.intersection(g).area > 4]) if suyas else Polygon()
        if techo.is_empty or techo.intersection(g).area < 25:                # sin casa no hay patio
            continue
        g = shapely.set_precision(g.buffer(-.02, join_style="mitre").intersection(resto), .002).buffer(0)
        ve = g.difference(techo.buffer(.4))
        if ve.area < 5:
            continue
        x0, y0, x1, y1 = ve.bounds
        X, Y = np.meshgrid(np.arange(x0, x1, .5), np.arange(y0, y1, .5))
        X, Y = X.ravel(), Y.ravel()
        w = shapely.contains_xy(ve, X, Y)
        i, j = ((X[w] - t[0] * L) * 4).astype(int), 999 - ((Y[w] - t[1] * L) * 4).astype(int)
        k = (i >= 0) & (i < 1000) & (j >= 0) & (j < 1000)
        if k.sum() < 12:
            continue
        c = f.a[j[k], i[k]]
        luz = c.mean(1)
        claro = luz > max(62, np.percentile(luz, 35))                         # lo que aquel dia estaba a la sombra no cuenta
        c = c[claro]
        if len(c) < 8:
            continue
        verde = c[:, 1] > np.maximum(c[:, 0], c[:, 2] * 1.03) + 3
        if verde.mean() > .42:                                                # jardin
            continue
        m = np.median(c[~verde], axis=0)
        l = np.where(m / 255 <= .04045, m / 255 / 12.92, ((m / 255 + .055) / 1.055) ** 2.4) * (.82, .78, .72)
        gris = l.mean()
        l = gris + (l - gris) * 1.25                                          # la foto aerea apaga los colores
        l = np.clip(l * np.clip(float(l.mean()), .13, .34) / max(float(l.mean()), 1e-4), .03, .5)
        u = int(hashlib.md5(str(q.get("id")).encode()).hexdigest()[:8], 16) / 2 ** 32
        rojo = m[0] - m[2]
        que = (7, 0) if rojo > 30 or u < .45 else (7, 1) if u < .84 else (8, 0)
        s.append((g, color_para(l), *que))
    return s
