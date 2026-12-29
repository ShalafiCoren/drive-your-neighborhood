# -*- coding: utf-8 -*-
"""El terreno que se escribe y con el que se miden las alturas: láser del IGN de 2023-24 a 1 m, sin casas, alisado, y más alisado en las calles.

Uso: python -I terreno.py tx0 ty0 tx1 ty1        escribe datos\\terreno\\*.bin (126 x 126 cada 2 m, filas de sur a norte)
Desde otro guion: Z = Terreno(); Z(x, y) da la altura.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

LISTO = os.path.join(c.BAJADO, "lidar", "listo")
X0, Y0, X1, Y1 = -1000, -2000, 2000, 1000                        # lo que cubre, en metros locales
HECHO = os.path.join(c.BAJADO, "limpio", "terreno_1m_3km.npy")   # a 1 m, fila 0 = sur
HOJAS = ("terreno_limpio_1m_costa.tif", "terreno_limpio_1m_2x2km.tif")   # la última manda donde se pisan


def haz():
    import rasterio
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from shapely.geometry import shape, Polygon
    from shapely.ops import unary_union
    from rasterio.windows import from_bounds
    with rasterio.open(os.path.join(LISTO, "terreno_1m_9x9km.tif")) as f:
        z = f.read(1, window=from_bounds(c.E0 + X0, c.N0 + Y0, c.E0 + X1, c.N0 + Y1, f.transform)).astype(np.float64)
    assert z.shape == (Y1 - Y0, X1 - X0)
    for n in HOJAS:
        if os.path.exists(os.path.join(LISTO, n)):
            with rasterio.open(os.path.join(LISTO, n)) as f:
                a, e, t = f.read(1).astype(np.float64), int(round(f.transform.c)) - c.E0 - X0, Y1 - (int(round(f.transform.f)) - c.N0)
            i0, j0 = max(0, t), max(0, e)
            q = a[i0 - t:z.shape[0] - t, j0 - e:z.shape[1] - e]
            z[i0:i0 + q.shape[0], j0:j0 + q.shape[1]] = q
    z = gaussian_filter(z, 1.2)
    z = fondo_del_mar(z)
    # en la calle, el perfil manda y el ruido sobra: media con los vecinos que también son calle, a 4 m
    g = []
    d = os.path.join(c.DATOS, "calzadas")
    for n in os.listdir(d):
        if n.endswith(".json"):
            for q in c.lee_json(os.path.join(d, n)):
                g.append(Polygon(q["poligono"][0], q["poligono"][1:]).buffer(0))
    M = rasterize([(p.buffer(1.0), 1) for p in g], out_shape=z.shape, transform=from_origin(X0, Y1, 1, 1), fill=0, dtype="uint8").astype(np.float64)
    k = gaussian_filter(M, 4)
    zc = gaussian_filter(z * M, 4) / np.maximum(k, 1e-3)
    a = np.clip(gaussian_filter(M, 1.5) * 1.6 - .3, 0, 1)
    r = z * (1 - a) + zc * a
    m = M > 0
    e = lambda q: np.percentile(np.abs(np.diff(q, axis=1))[m[:, 1:] & m[:, :-1]], [50, 99, 99.9]).round(3)
    print("escalón por metro en la calle (p50, p99, p99.9): antes", e(z), "después", e(r), "| cambia como mucho %.2f m en la calle" % np.abs(r - z)[m].max())
    np.save(HECHO, r[::-1].astype(np.float32))


def fondo_del_mar(z):
    """Mar adentro el láser no ve el fondo: desde la orilla baja 3 cm por metro hasta 2 m por debajo del agua, y ahí se queda."""
    f = os.path.join(c.DATOS, "mar.json")
    if not os.path.exists(f):
        return z
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from scipy.ndimage import distance_transform_edt
    from shapely.geometry import Polygon
    m = c.lee_json(f)
    A = rasterize([(Polygon(p[0], p[1:]).buffer(0), 1) for p in m["poligonos"]], out_shape=z.shape, transform=from_origin(X0, Y1, 1, 1), fill=0, dtype="uint8") > 0
    d = distance_transform_edt(A)
    n = m["nivel"]
    fondo = np.maximum(n - .03 * d, n - 2.0)
    # en los 6 m de arena mojada, la playa llega al agua sin escalón
    t = distance_transform_edt(~A)
    k = np.clip(t / 6, 0, 1)
    seca = np.where(t > 0, n + .02 + np.maximum(z - n - .02, 0) * k, z)
    return np.where(A, fondo, np.where((t < 6) & (z - n < 1.0), seca, z))


class Terreno:
    def __init__(s):
        if not os.path.exists(HECHO):
            haz()
        s.z = np.load(HECHO).astype(np.float64)

    def __call__(s, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        return map_coordinates(s.z, [y.ravel() - Y0 - .5, x.ravel() - X0 - .5], order=1, mode="nearest").reshape(x.shape)


if __name__ == "__main__":
    tx0, ty0, tx1, ty1 = [int(v) for v in sys.argv[1:5]]
    haz()
    Z = Terreno()
    for i, j in c.teselas(tx0, ty0, tx1, ty1):
        if "--solo-nuevas" not in sys.argv or (i, j) not in c.VIEJAS:
            X, Y = np.meshgrid(i * 250 + np.arange(126) * 2.0, j * 250 + np.arange(126) * 2.0)
            h = Z(X, Y).astype("<f4")
            r = os.path.join(c.DATOS, "terreno", c.nombre(i, j) + ".bin")
            os.makedirs(os.path.dirname(r), exist_ok=True)
            h.tofile(r + ".parte")
            os.replace(r + ".parte", r)
    print("terreno escrito")
