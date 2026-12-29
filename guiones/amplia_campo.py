# -*- coding: utf-8 -*-
"""Alarga el campo de encaje (encaje.py) hacia el mar sin tocar lo que ya había: fuera del cuadro viejo se mide con las casas nuevas, y en la costura se pasa del uno al otro en 200 m.
Uso: python -I amplia_campo.py x0 y0 x1 y1        el rectángulo nuevo entero (metros locales, múltiplos de 50)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import encaje as E
import numpy as np
from scipy.ndimage import gaussian_filter
from shapely.geometry import box
from tiras import Foto

if __name__ == "__main__":
    x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]
    viejo = c.lee_json(E.CAMPO)
    V = E.Campo()
    vx0, vy0 = viejo["x0"], viejo["y0"]
    vx1, vy1 = vx0 + 50 * (len(viejo["dx"][0]) - 1), vy0 + 50 * (len(viejo["dx"]) - 1)
    s, _ = K.lee()
    # casas de lo nuevo y de una franja de 300 m de lo viejo
    Q, T = E.cuentas(Foto(encajada=False), s, box(max(x0, vx0 + 900), y0, x1, y1))
    m = ~((Q[:, 0] < vx1 - 300) & (Q[:, 1] > vy0 + 300))
    Q, T = Q[m], T[m]
    print(len(Q), "casas")
    gx, gy = np.arange(x0, x1 + 1, 50), np.arange(y0, y1 + 1, 50)
    X, Y = np.meshgrid(gx, gy)
    dx, dy = np.zeros(X.shape), np.zeros(X.shape)
    pesa = np.zeros(X.shape)
    for i in range(X.shape[0]):
        for j in range(X.shape[1]):
            p = np.exp(-((Q - (X[i, j], Y[i, j])) ** 2).sum(1) / (2 * E.VECINOS ** 2))
            dx[i, j], dy[i, j], _ = E.pico(gaussian_filter(np.tensordot(p, T, 1) + 1.0 * T.mean(0), 1))
            pesa[i, j] = p.sum()
    ox, oy = V(np.clip(X, vx0, vx1), np.clip(Y, vy0, vy1))
    # distancia al cuadro viejo: dentro manda lo viejo; a 200 m, lo nuevo
    d = np.hypot(np.maximum(np.maximum(vx0 - X, X - vx1), 0), np.maximum(np.maximum(vy0 - Y, Y - vy1), 0))
    a = np.clip(d / 200, 0, 1)
    a = a * a * (3 - 2 * a) * (pesa > .4)                          # sin casas cerca (el mar), lo de la costura
    nx, ny = ox * (1 - a) + dx * a, oy * (1 - a) + dy * a
    sx, sy = gaussian_filter(nx, 1), gaussian_filter(ny, 1)
    nx, ny = np.where(d > 0, sx, ox), np.where(d > 0, sy, oy)
    b = (d == 0)
    print("en la franja común, lo nuevo menos lo viejo: este %.2f, norte %.2f (medianas), dispersión %.2f/%.2f" % (*(np.median((q - o)[b & (pesa > 2)]) for q, o in ((dx, ox), (dy, oy))), *(np.std((q - o)[b & (pesa > 2)]) for q, o in ((dx, ox), (dy, oy)))))
    print("lo nuevo: este de %.2f a %.2f, norte de %.2f a %.2f" % (nx[~b].min(), nx[~b].max(), ny[~b].min(), ny[~b].max()))
    if "--escribe" in sys.argv:
        c.guarda_json(os.path.join(c.BAJADO, "limpio", "encaje_campo_antes_de_la_costa.json"), viejo)
        c.guarda_json(E.CAMPO, {"x0": x0, "y0": y0, "paso": 50, "dx": nx.round(3).tolist(), "dy": ny.round(3).tolist()})
        W = E.Campo()
        g = np.meshgrid(np.linspace(vx0, vx1, 60), np.linspace(vy0, vy1, 60))
        print("cambio máximo dentro del cuadro viejo: %.4f m" % max(np.abs(p - q).max() for p, q in zip(V(*g), W(*g))))
