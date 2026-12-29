# -*- coding: utf-8 -*-
"""EL MARCO DEL MAPA ES EL DEL CATASTRO. Todo lo que se lee en la foto (a mano o con código) se lleva a él con este campo.

Quién está corrido: el Catastro, hasta 1,5 m según la manzana (el láser y las tapias de la foto lo dicen los dos). Se mueve la foto porque casas, fincas y
fichas ya están en el marco del Catastro y mover una sola cosa es más limpio. Las piscinas del Catastro no sirven para medirlo: se dibujaron encima de una foto aérea.
El campo sale de los contornos de las casas (aquí) y se afina con 301 filas de tapias (tapia_en_foto.py --ajusta).

La foto aérea y el Catastro no casan del todo: aquí se mide cuánto, por zonas, y se guarda como un campo suave (bajado\\limpio\\encaje_campo.json).

Un punto que en el Catastro está en p, en la foto sale en p + d(p). Lo mide así: el contorno de cada casa y de cada finca con casa se desplaza hasta
2,5 m y se mira dónde cae mejor sobre los bordes de la foto; se suman las cuentas de los vecinos (90 m) y manda el máximo.
Uso: python -I encaje.py x0 y0 x1 y1
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import numpy as np
import cv2
cv2.setNumThreads(4)
from scipy.ndimage import gaussian_filter
from tiras import Foto
from shapely.geometry import box

CAMPO = os.path.join(c.BAJADO, "limpio", "encaje_campo.json")
r, MAX, PASO, VECINOS = .125, 2.5, 50, 90.
A = int(MAX / r)


def cuentas(foto, s, caja):
    """Por cada casa: su sitio y la tabla de encaje (41 x 41) para cada desplazamiento."""
    fincas = {}
    for p in s["parcelas"].values():
        fincas.setdefault(p["ref"], p["g"])
    q, T = [], []
    for ref, e in s["edificios"].items():
        g = e["g"]
        if not g.within(caja) or g.area < 30:
            continue
        b = g.bounds
        if ref in fincas and fincas[ref].area < 1500:
            b = fincas[ref].union(g).bounds
        X, Y = np.meshgrid(np.arange(b[0] - 4, b[2] + 4, r), np.arange(b[3] + 4, b[1] - 4, -r))
        if X.size > 4e6:
            continue
        im = cv2.GaussianBlur(cv2.cvtColor(foto.color(X, Y), cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.6)
        z = cv2.magnitude(cv2.Sobel(im, cv2.CV_32F, 1, 0), cv2.Sobel(im, cv2.CV_32F, 0, 1))
        z = np.minimum(z, np.percentile(z, 95))
        z = (z - z.mean()) / (z.std() + 1e-6)
        m = np.zeros_like(z)
        geos = [g] + ([fincas[ref]] if ref in fincas and fincas[ref].area < 1500 else [])
        for h in geos:
            for t in K.partes(h):
                pts = np.array([((xx - X[0, 0]) / r, (Y[0, 0] - yy) / r) for xx, yy in np.asarray(t.exterior.coords)[:, :2]], np.float32)
                cv2.polylines(m, [np.round(pts).astype(np.int32)], True, 1.0, 1)
        B = m[A:-A, A:-A]
        if B.sum() < 80:
            continue
        q.append((g.centroid.x, g.centroid.y))
        T.append(cv2.matchTemplate(z, B, cv2.TM_CCORR) / B.sum())
    return np.array(q), np.array(T)


def pico(t):
    i, j = np.unravel_index(t.argmax(), t.shape)
    di = dj = 0.
    if 0 < i < 2 * A and 0 < j < 2 * A:                      # a menos de un píxel, con una parábola
        a, b, d = t[i - 1, j], t[i, j], t[i + 1, j]
        di = .5 * (a - d) / (a - 2 * b + d - 1e-9)
        a, d = t[i, j - 1], t[i, j + 1]
        dj = .5 * (a - d) / (a - 2 * b + d - 1e-9)
    return (j + dj - A) * r, -(i + di - A) * r, float(t.max())


class Campo:
    def __init__(s, f=CAMPO):
        d = c.lee_json(f) if os.path.exists(f) else None
        s.hay = d is not None
        if d:
            s.x0, s.y0, s.p = d["x0"], d["y0"], d["paso"]
            s.dx, s.dy = np.array(d["dx"], np.float32), np.array(d["dy"], np.float32)

    def __call__(s, X, Y):
        X, Y = np.asarray(X, float), np.asarray(Y, float)
        if not s.hay:
            return np.zeros(X.shape), np.zeros(X.shape)
        n, m = s.dx.shape
        u, v = np.clip((X - s.x0) / s.p, 0, m - 1.001), np.clip((Y - s.y0) / s.p, 0, n - 1.001)
        i, j = np.floor(v).astype(int), np.floor(u).astype(int)
        a, b = u - j, v - i
        q = lambda D: (D[i, j] * (1 - a) + D[i, j + 1] * a) * (1 - b) + (D[i + 1, j] * (1 - a) + D[i + 1, j + 1] * a) * b
        return q(s.dx), q(s.dy)

    def inv(s, X, Y):
        """Un punto leído en la foto -> su sitio en el mapa."""
        X, Y = np.asarray(X, float), np.asarray(Y, float)
        px, py = X, Y
        for _ in range(5):
            dx, dy = s(px, py)
            px, py = X - dx, Y - dy
        return px, py


if __name__ == "__main__":
    x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]
    s, _ = K.lee()
    foto = Foto(encajada=False)
    Q, T = cuentas(foto, s, box(x0, y0, x1, y1))
    gx, gy = np.arange(x0, x1 + 1, PASO), np.arange(y0, y1 + 1, PASO)
    todo = pico(T.sum(0))
    print(len(Q), "casas; todas juntas: %.2f este, %.2f norte (encaje %.2f, sin mover %.2f)" % (*todo, T.mean(0)[A, A]))
    dx, dy, w = [np.zeros((len(gy), len(gx))) for _ in range(3)]
    for i, y in enumerate(gy):
        for j, x in enumerate(gx):
            p = np.exp(-((Q - (x, y)) ** 2).sum(1) / (2 * VECINOS ** 2))
            t = np.tensordot(p, T, 1) + 1.5 * T.mean(0)                    # el tirón de la media de todo, por si hay pocas casas
            dx[i, j], dy[i, j], _ = pico(gaussian_filter(t, 1))
            w[i, j] = p.sum()
    k = w + .5
    dx, dy = gaussian_filter(dx * k, 1) / gaussian_filter(k, 1), gaussian_filter(dy * k, 1) / gaussian_filter(k, 1)
    c.guarda_json(CAMPO, {"x0": float(gx[0]), "y0": float(gy[0]), "paso": PASO, "dx": np.round(dx, 3).tolist(), "dy": np.round(dy, 3).tolist()})
    print("este: de %.2f a %.2f | norte: de %.2f a %.2f" % (dx.min(), dx.max(), dy.min(), dy.max()))
    # prueba con casas que no se han usado: se hace el campo con la mitad y se mira en la otra mitad
    rng = np.random.default_rng(5)
    mitad = rng.random(len(Q)) < .5
    antes, despues, global_ = [], [], []
    for n in np.nonzero(~mitad)[0]:
        p = np.exp(-((Q[mitad] - Q[n]) ** 2).sum(1) / (2 * VECINOS ** 2))
        a, b, _ = pico(gaussian_filter(np.tensordot(p, T[mitad], 1) + 1.5 * T[mitad].mean(0), 1))
        v = lambda a, b: T[n][int(np.clip(round(A - b / r), 0, 2 * A)), int(np.clip(round(A + a / r), 0, 2 * A))]
        antes.append(v(0, 0)), despues.append(v(a, b)), global_.append(v(todo[0], todo[1]))
    print("encaje en casas no usadas: sin mover %.3f | moviendo todo igual %.3f | con el campo %.3f" % (np.mean(antes), np.mean(global_), np.mean(despues)))
