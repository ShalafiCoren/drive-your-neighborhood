# -*- coding: utf-8 -*-
"""Lo que se ve de verde en la foto de 1 km (0,244 m por píxel): una tesela, sus copas y cuánto miden. Lo usan los demás arboles_*.py.

    V = Vista(i, j)      la tesela con 14 m de margen a 0,25 m por píxel, con su máscara de copas
    copas(V)             [{x, y, R, L, a, b, grano, larga, d, area}]: una por copa, en metros locales y en el sitio de la FOTO
    alturas(T)           les pone h09 (láser de 2009, 2,5 m) y h16 (láser de 2016, 1 m), None si no hay
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "guiones"))
import comun as c
import numpy as np
import cv2
cv2.setNumThreads(2)
import rasterio
from rasterio.windows import from_bounds
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from skimage.segmentation import watershed
from skimage.feature import peak_local_max
from tiras import Foto

r = .25
MARGEN = 14
FOTO = None
LISTO = os.path.join(c.BAJADO, "lidar", "listo")
HECHO = os.path.join(c.BAJADO, "limpio", "arboles_corona")


class Foto1000(Foto):
    """Como la del centro, pero guardando cuatro cuadros y no nueve: un proceso de más de 1 GB se queda en pausa cuando falta memoria."""
    def cuadro(s, e, n):
        while len(s.im) >= 4 and (e, n) not in s.im:
            s.im.pop(next(iter(s.im)))
        return super().cuadro(e, n)


def foto():
    global FOTO
    if FOTO is None:
        FOTO = Foto1000("pnoa1000", 1000, 4096, encajada=False)
    return FOTO


def hay_foto(x0, y0, x1, y1):
    return all(os.path.exists(os.path.join(c.BAJADO, "pnoa1000", "%d_%d.jpg" % (e, n)))
               for e in range(int((x0 + c.E0) // 1000) * 1000, int(x1 + c.E0 - 1e-6) + 1, 1000) for n in range(int((y0 + c.N0) // 1000) * 1000, int(y1 + c.N0 - 1e-6) + 1, 1000))


def sig(x):
    return 1 / (1 + np.exp(-np.clip(x, -30, 30)))


def trozo(x0, y0, x1, y1, r=r):
    """La foto de un rectángulo a r metros por píxel, norte arriba -> imagen BGR."""
    n, m = int(round((y1 - y0) / r)), int(round((x1 - x0) / r))
    X, Y = np.meshgrid(x0 + (np.arange(m) + .5) * r, y1 - (np.arange(n) + .5) * r)
    return foto().color(X, Y)


class Vista:
    def __init__(s, x0, y0, x1, y1):
        s.x0, s.y1 = x0, y1
        im = trozo(x0, y0, x1, y1).astype(np.float32)
        s.im = im
        lab = cv2.cvtColor(im / 255, cv2.COLOR_BGR2LAB)
        s.L = lab[..., 0]
        g = lambda q, m: cv2.GaussianBlur(q, (0, 0), m / r)
        s.Ls, s.a, s.b = g(s.L, .3), g(lab[..., 1], .55), g(lab[..., 2], .55)
        m1 = g(s.L, .7)
        s.grano = np.sqrt(np.maximum(g(s.L ** 2, .7) - m1 ** 2, 0))
        verde = sig((-s.a - .9) / .45) * sig((s.b + 2.0) / .6) * sig((51 - s.Ls) / 2.5)
        cesped = (s.Ls > 39) & (s.grano < 2.0) & (s.a < -2.5)                 # liso y claro: hierba, natural o de plástico
        s.verde = np.where(cesped, 0, verde).astype(np.float32)
        m = s.verde > .5
        m = nd.binary_opening(nd.binary_closing(m, iterations=1), structure=np.ones((3, 3)))
        lado = (s.Ls < 33) & (s.a < .6)
        m2 = nd.binary_propagation(m, mask=m | lado) & nd.binary_dilation(m, iterations=int(1.6 / r))
        s.copa = nd.binary_opening(nd.binary_closing(m | m2, iterations=2), iterations=1)
        s.negro = im.max(2) < 3                                              # sin foto

    def xy(s, i, j):
        return s.x0 + (np.asarray(j) + .5) * r, s.y1 - (np.asarray(i) + .5) * r

    def pix(s, x, y):
        return (s.y1 - np.asarray(y)) / r - .5, (np.asarray(x) - s.x0) / r - .5


def copas(v, minimo=1.6):
    if not v.copa.any():
        return []
    d = nd.distance_transform_edt(v.copa) * r
    zona, n = nd.label(v.copa)
    area = np.bincount(zona.ravel()) * r * r
    area[0] = 0
    brillo = cv2.GaussianBlur(v.L, (0, 0), 1.1 / r) - cv2.GaussianBlur(v.L, (0, 0), 3.2 / r)
    brillo = nd.shift(brillo, (-.35 / r, -.6 / r), order=1, mode="nearest")
    f = np.minimum(d, 3.0) + np.where(area[zona] > 90, .22, .06) * np.clip(brillo, -4, 4)
    f = cv2.GaussianBlur(f.astype(np.float32), (0, 0), .45 / r)
    f[~v.copa] = 0
    p = peak_local_max(f, min_distance=int(1.25 / r), threshold_abs=.55, labels=zona, exclude_border=False)
    if not len(p):
        return []
    p = p[np.argsort(-f[p[:, 0], p[:, 1]], kind="stable")]
    dp, ap = d[p[:, 0], p[:, 1]], area[zona[p[:, 0], p[:, 1]]]
    sep = np.where(ap > 260, 2.7, np.where(ap > 60, 1.9, 1.4))
    V = cKDTree(p * r).query_ball_point(p * r, 5.0)
    si = np.zeros(len(p), bool)
    for k in range(len(p)):
        q = [a for a in V[k] if a < k and si[a]]
        if not q or (np.hypot(*((p[q] - p[k]) * r).T) > np.maximum(sep[k], .75 * dp[q])).all():
            si[k] = True
    p = p[si]
    m = np.zeros(v.copa.shape, np.int32)
    m[p[:, 0], p[:, 1]] = np.arange(1, len(p) + 1)
    w = watershed(-f, m, mask=v.copa)
    I, J = np.nonzero(w)
    k = w[I, J] - 1
    N = len(p)
    B = lambda q=None: np.bincount(k, None if q is None else q, N)
    n_ = np.maximum(B(), 1)
    ci, cj = B(I) / n_, B(J) / n_
    s2i, s2j, sij = B((I - ci[k]) ** 2) / n_, B((J - cj[k]) ** 2) / n_, B((I - ci[k]) * (J - cj[k])) / n_
    t, e = (s2i + s2j) / 2, np.sqrt(((s2i - s2j) / 2) ** 2 + sij ** 2)
    larga = np.sqrt(np.maximum(t + e, 1e-3) / np.maximum(t - e, 1e-3))
    A = n_ * r * r
    x, y = v.xy(ci, cj)
    q = {"L": v.Ls, "a": v.a, "b": v.b, "grano": v.grano}
    q = {n: B(z[I, J]) / n_ for n, z in q.items()}
    z = area[zona[p[:, 0], p[:, 1]]]
    R = np.sqrt(A / np.pi) * np.where(z > 260, 1.12, 1.04)
    return [dict(x=float(x[h]), y=float(y[h]), R=float(R[h]), area=float(z[h]), larga=float(larga[h]), d=float(d[p[h, 0], p[h, 1]]), **{n: float(u[h]) for n, u in q.items()})
            for h in range(N) if A[h] >= minimo]


_ras = {}


def raster(nombre):
    if nombre not in _ras:
        with rasterio.open(os.path.join(LISTO, nombre + ".tif")) as d:
            _ras[nombre] = (d.read(1), d.bounds.left - c.E0, d.bounds.top - c.N0, d.res[0])
    return _ras[nombre]


def maximo(nombre, x, y, R, vale=None, cuantil=None):
    """El valor más alto del ráster dentro del círculo (o None)."""
    z, x0, y1, k = raster(nombre)
    i0, i1, j0, j1 = int((y1 - y - R) // k), int((y1 - y + R) // k) + 1, int((x - x0 - R) // k), int((x - x0 + R) // k) + 1
    if i0 < 0 or j0 < 0 or i1 > z.shape[0] or j1 > z.shape[1]:
        return None
    q = z[i0:i1, j0:j1]
    I, J = np.mgrid[i0:i1, j0:j1]
    m = (np.hypot(x0 + (J + .5) * k - x, y1 - (I + .5) * k - y) < R + k * .35) & (q > -100)
    if vale is not None:
        m &= np.isin(raster(vale)[0][i0:i1, j0:j1], (3, 4, 5))
    if not m.any():
        return None
    return float(q[m].max() if cuantil is None else np.quantile(q[m], cuantil))


def alturas(T):
    for t in T:
        h = maximo("alto_vegetacion_2m5_2009_9x9km", t["x"], t["y"], max(t["R"], 1.2))
        t["h09"] = round(h, 1) if h is not None and h > .8 else None
        g = None
        for n in ("2x2km", "costa"):
            q = maximo("alto_1m_2016_" + n, t["x"], t["y"], max(t["R"] * .9, .9), "clase_1m_2016_" + n)
            g = q if g is None else g if q is None else max(g, q)
        t["h16"] = round(g, 1) if g is not None and g > .8 else None
    return T


def limites():
    """Los km que ya hay de foto."""
    return sorted(f[:-4] for f in os.listdir(os.path.join(c.BAJADO, "pnoa1000")) if f.endswith(".jpg"))
