# -*- coding: utf-8 -*-
"""El terreno (126 x 126 alturas cada 2 m, como en el centro) y la foto de las teselas de una corona.

El terreno es el láser del IGN de 2023-24, sin casas, alisado, y más alisado a lo largo de las calles; en la linde con las 50 del centro vale lo mismo que ellas.
La foto: 1024 px por tesela en la corona 1 y 512 en las demás. Uso: python -I corona_suelo.py k [terreno,orto]"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import coronas as Q
import numpy as np

X0, Y0, N = -4000, -5000, 4501                                    # nudos cada 2 m, fila 0 = sur
BASE = os.path.join(c.BAJADO, "limpio", "terreno_2m_9km.npy")
HECHO = os.path.join(c.BAJADO, "limpio", "terreno_2m_9km_calles.npy")


def base():
    """El terreno entero a 2 m, sin tocar las calles."""
    import rasterio
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    m = c.lee_json(os.path.join(c.DATOS, "mar.json"))
    n = m["nivel"]
    with rasterio.open(os.path.join(c.BAJADO, "lidar", "listo", "terreno_1m_9x9km.tif")) as f:
        z = f.read(1).astype(np.float32)
    A = rasterize([(Q.mar(), 1)], out_shape=z.shape, transform=from_origin(X0, Y0 + 9000, 1, 1), fill=0, dtype="uint8") > 0
    vale = (z > -50) & ~A
    w = gaussian_filter(vale.astype(np.float32), 1.2)
    z = gaussian_filter(np.where(vale, z, 0), 1.2) / np.maximum(w, 1e-3)
    z[w < .02] = n
    q = np.pad(z[::-1], 1, mode="edge")
    z = (q[:-1:2, :-1:2] + q[1::2, :-1:2] + q[:-1:2, 1::2] + q[1::2, 1::2]) / 4         # el nudo está en la esquina de cuatro píxeles
    a = np.pad(A[::-1], 1, mode="edge")
    a = a[:-1:2, :-1:2] & a[1::2, :-1:2] & a[:-1:2, 1::2] & a[1::2, 1::2]
    d, t = distance_transform_edt(a) * 2, distance_transform_edt(~a) * 2
    seca = n + .02 + np.maximum(z - n - .02, 0) * np.clip(t / 6, 0, 1)                      # la playa llega al agua sin escalón
    z = np.where(a, np.maximum(n - .03 * d, n - 2.0), np.where((t < 6) & (z - n < 1.0), seca, z))
    np.save(BASE, z.astype(np.float32))
    return z


def con_calles(z):
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from scipy.ndimage import gaussian_filter
    from shapely.geometry import LineString
    R = c.lee_json(os.path.join(c.DATOS, "red.json"))
    g = [LineString(w["linea"]).buffer(w["ancho"] / 2 + 1.5) for w in R["tramos"] if w["tipo"] != "track" and len(w["linea"]) > 1 and not w.get("puente")]
    M = rasterize([(p, 1) for p in g], out_shape=z.shape, transform=from_origin(X0 - 1, Y0 + 9001, 2, 2), fill=0, dtype="uint8")[::-1].astype(np.float32)
    zc = gaussian_filter(z * M, 2) / np.maximum(gaussian_filter(M, 2), 1e-3)
    a = np.clip(gaussian_filter(M, .75) * 1.6 - .3, 0, 1)
    z = con_el_centro(z * (1 - a) + zc * a)
    np.save(HECHO, z.astype(np.float32))
    return z


def con_el_centro(z):
    """Lo del centro manda: sus alturas, y alrededor se llega a ellas en 30 m."""
    from scipy.ndimage import distance_transform_edt
    D, hay = np.zeros(z.shape, np.float32), np.zeros(z.shape, bool)
    for i, j in Q.CENTRO:
        f = os.path.join(c.DATOS, "terreno", c.nombre(i, j) + ".bin")
        if os.path.exists(f):
            q = np.fromfile(f, "<f4").reshape(126, 126)
            u, v = (j * 250 - Y0) // 2, (i * 250 - X0) // 2
            D[u:u + 126, v:v + 126] = q - z[u:u + 126, v:v + 126]
            hay[u:u + 126, v:v + 126] = True
    t, (fi, co) = distance_transform_edt(~hay, return_indices=True)
    k = np.clip(1 - t * 2 / 30, 0, 1)
    return z + D[fi, co] * k * k * (3 - 2 * k)


class Suelo:
    """z(x, y) en los 9 x 9 km."""
    def __init__(s):
        s.z = np.load(HECHO, mmap_mode="r")

    def __call__(s, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        u, v = np.clip((x - X0) / 2, 0, N - 1.001), np.clip((y - Y0) / 2, 0, N - 1.001)
        i, j = np.floor(v).astype(int), np.floor(u).astype(int)
        a, b = u - j, v - i
        return (s.z[i, j] * (1 - a) + s.z[i, j + 1] * a) * (1 - b) + (s.z[i + 1, j] * (1 - a) + s.z[i + 1, j + 1] * a) * b


if __name__ == "__main__":
    k, que = int(sys.argv[1]), sys.argv[2].split(",") if len(sys.argv) > 2 else ["terreno", "orto"]
    T, t = Q.teselas(k), time.time()
    if "terreno" in que:
        if not os.path.exists(HECHO) or "--rehaz" in sys.argv:
            con_calles(np.load(BASE) if os.path.exists(BASE) and "--rehaz" not in sys.argv else base())
        z = np.load(HECHO, mmap_mode="r")
        for i, j in T:
            u, v = (j * 250 - Y0) // 2, (i * 250 - X0) // 2
            f = os.path.join(Q.RAIZ, "terreno", c.nombre(i, j) + ".bin")
            os.makedirs(os.path.dirname(f), exist_ok=True)
            np.ascontiguousarray(z[u:u + 126, v:v + 126]).astype("<f4").tofile(f + ".parte")
            os.replace(f + ".parte", f)
        print("terreno: %d teselas, %.0f s" % (len(T), time.time() - t), flush=True)
    if "orto" in que:
        import cv2
        from tiras import Foto
        foto, n, sin = Foto("pnoa1000", 1000, 4096, guarda=3), 1024 if k == 1 else 512, []
        for i, j in sorted(T, key=lambda q: (q[0] // 4, q[1] // 4, q)):
            e = (np.arange(1024) + .5) * 250 / 1024
            a = foto.color(*np.meshgrid(i * 250 + e, j * 250 + 250 - e))
            if not a.any():
                sin.append((i, j))
                continue
            f = os.path.join(Q.RAIZ, "orto", c.nombre(i, j) + ".jpg")
            os.makedirs(os.path.dirname(f), exist_ok=True)
            cv2.imencode(".jpg", a if n == 1024 else cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA), [1, 88])[1].tofile(f + ".parte")
            os.replace(f + ".parte", f)
        print("foto: %d teselas a %d px, %.0f s%s" % (len(T) - len(sin), n, time.time() - t, "; sin foto %s" % sin if sin else ""), flush=True)
