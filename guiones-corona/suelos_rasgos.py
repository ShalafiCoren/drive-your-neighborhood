# -*- coding: utf-8 -*-
"""Rasgos de color y textura de cada cara, sacados de la foto de 2 m. Va por tiras: menos de 500 MB."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
import pickle
from rasterio.features import rasterize
from rasterio.transform import from_origin


def lee_caras():
    q = pickle.load(open(os.path.join(c.BAJADO, "limpio", "suelos_caras.pkl"), "rb"))
    return shapely.from_wkb(q["g"]), q["d"]


def mapas(F):
    lab = cv2.cvtColor(np.asarray(F).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    l, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    hp = l - cv2.GaussianBlur(l, (0, 0), 5)
    return {"L": l, "a": a, "b": b, "hp2": hp ** 2, "L2": l ** 2, "a2": a ** 2, "b2": b ** 2,
            "plast": (l > 70) & (np.abs(a) < 5) & (np.abs(b) < 9), "verde": a < -2.5, "verde2": a < -6, "osc": l < 28, "arbol": (a < -2) & (l < 45), "claro": l > 62}


def por_zona(ids, n, F, tira=500, m=20):
    """Media de cada mapa en cada zona. `ids` = raster de números de zona, 0 = nada."""
    k, r = np.zeros(n + 1), {}
    H = ids.shape[0]
    for i in range(0, H, tira):
        q = ids[i:i + tira]
        if not q.any():
            continue
        a, b = max(0, i - m), min(H, i + tira + m)
        M = mapas(F[a:b])
        u = q.ravel()
        ok = u > 0
        u = u[ok]
        k += np.bincount(u, minlength=n + 1)
        for z, v in M.items():
            r[z] = r.get(z, 0) + np.bincount(u, weights=v[i - a:i - a + q.shape[0]].ravel()[ok].astype(np.float64), minlength=n + 1)
    r = {z: v / np.maximum(k, 1) for z, v in r.items()}
    r["n"] = k
    r["sL"] = np.sqrt(np.maximum(r["L2"] - r["L"] ** 2, 0))
    r["sa"] = np.sqrt(np.maximum(r["a2"] - r["a"] ** 2, 0))
    r["sb"] = np.sqrt(np.maximum(r["b2"] - r["b"] ** 2, 0))
    r["hp"] = np.sqrt(r["hp2"])
    return r


def raster(geos, paso=2.0, dentro=2.0):
    """Número de zona por píxel (1…), con las zonas metidas `dentro` metros para que no cuente el borde."""
    n = int((X1 - X0) / paso)
    g = shapely.buffer(np.array(geos, object), -dentro)
    pares = [(h, i + 1) for i, h in enumerate(g) if not h.is_empty]
    return rasterize(pares, out_shape=(n, n), transform=from_origin(X0, Y1, paso, paso), fill=0, dtype="int32")


if __name__ == "__main__":
    F, D = lee_caras()
    idx = [i for i, d in enumerate(D) if d.get("clase") == "rustica" and F[i].area > 1500]
    r = por_zona(raster([F[i] for i in idx]), len(idx), foto2())
    tipo = np.array([(D[i].get("usos") or [(0, "nada", None)])[0][1] for i in idx])
    from collections import Counter
    print(Counter(tipo).most_common())
    for u in ("cultivo_arbolado", "labor", "invernadero", "balsa", "solar", "nada", "corral", "vertedero"):
        m = np.nonzero(tipo == u)[0] + 1
        m = m[r["n"][m] > 200]
        if len(m) < 3:
            continue
        print("==", u, len(m))
        for k in ("L", "a", "b", "sL", "sa", "hp", "plast", "verde", "verde2", "arbol", "osc", "claro"):
            print("   %-7s" % k, np.percentile(r[k][m], [10, 25, 50, 75, 90]).round(2))
