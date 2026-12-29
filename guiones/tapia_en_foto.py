# -*- coding: utf-8 -*-
"""¿A cuánto sale en la foto la tapia de cada fila de casas, respecto a la línea del Catastro? Es una medida a ras de suelo: dentro de las fincas la claridad cambia mucho
a lo largo de la calle (jardines, toldos); en la acera es lisa. Donde pasa de una cosa a la otra está la tapia.
Uso: python -I tapia_en_foto.py [campo.json]      compara sin encajar y encajada"""
import collections
import glob
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import numpy as np
from scipy.ndimage import gaussian_filter1d
from encaje import CAMPO, Campo
from tiras import Foto
import cv2

F = Campo(sys.argv[1] if len(sys.argv) > 1 else CAMPO)
L = []
for f in glob.glob(os.path.join(c.DATOS, "parcelas", "*.json")):
    for p in c.lee_json(f):
        if p["tipo"] == "casa":
            a = np.array(p["poligono"][0])
            for l in p["lados"]:
                if l["tipo"] == "calle":
                    A, B = a[l["lado"]], a[(l["lado"] + 1) % len(a)]
                    d = np.hypot(*(B - A))
                    if d > 4:
                        L.append((A, B, d))                     # anillo antihorario: la calle queda a la derecha de A -> B
usados, filas = set(), []
for k, (A, B, d) in enumerate(L):
    if k in usados:
        continue
    u = (B - A) / d
    n = np.array([u[1], -u[0]])                                  # hacia la calle
    g = [q for q, (C, D, e) in enumerate(L) if (D - C) @ u / e > .998 and abs((C - A) @ n) < .35 and abs((D - A) @ n) < .35 and abs((C - A) @ u) < 110]
    tot = sum(L[q][2] for q in g)
    if tot > 45:
        usados |= set(g)
        filas.append((tot, A, u, n, g))
suelta, encajada = Foto(encajada=False), Foto(encajada=False)
encajada.campo = F
k = 14
T = np.arange(-4, 5, 1 / k)
r = []
for tot, A, u, n, g in filas:
    S = np.concatenate([np.arange(min(a, b) + .5, max(a, b) - .5, .25) for a, b in [((L[q][0] - A) @ u, (L[q][1] - A) @ u) for q in g]])
    X, Y = A[0] + u[0] * S[None] + n[0] * T[:, None], A[1] + u[1] * S[None] + n[1] * T[:, None]
    f = [*A, tot]
    for ft in (suelta, encajada):
        l = cv2.cvtColor(ft.color(X, Y).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)[..., 0]
        v = gaussian_filter1d(np.median(np.abs(l - np.median(l, 1, keepdims=True)), 1), .3 * k)
        b = -np.gradient(v) * k
        i = int(np.argmax(np.where(np.abs(T) < 3.0, b, -9)))
        f += [T[i], b[i], *n]
    r.append(f)
r = np.array(r)
ok = (r[:, 4] > 2.5) & (r[:, 8] > 2.5)
print(len(r), "filas;", ok.sum(), "con la tapia clara")
for n, j in (("sin encajar", 3), ("encajada", 7)):
    q = r[ok, j]
    print("  %-12s la tapia de la foto sale a %+.2f m de la línea (mediana); separación típica %.2f; a menos de 60 cm, %d de %d" % (n, np.median(q), np.median(np.abs(q)), (np.abs(q) < .6).sum(), ok.sum()))
# el desplazamiento medio que piden las tapias, por zonas: t = d·n
por = collections.defaultdict(list)
for q in r[ok]:
    por[int(q[0] // 250), int(q[1] // 250)].append((q[5], q[6], q[3], q[7]))
for z, v in sorted(por.items()):
    v = np.array(v)
    if len(v) >= 5:
        d = np.linalg.lstsq(v[:, :2], v[:, 2], rcond=None)[0]
        e = np.linalg.lstsq(v[:, :2], v[:, 3], rcond=None)[0]
        print("  tesela", z, len(v), "filas: sin encajar piden %+.2f/%+.2f, encajada %+.2f/%+.2f" % (*d, *e))

# ---- con --ajusta: el campo de las casas, corregido con lo que piden las tapias (solo dicen la parte perpendicular a la calle)
if "--ajusta" in sys.argv:
    from scipy.sparse import lil_matrix, vstack
    from scipy.sparse.linalg import lsqr
    q = r[ok]
    x, y, tot, t0, N = q[:, 0], q[:, 1], q[:, 2], q[:, 3], q[:, 5:7]
    # el punto medio de la fila, no su principio
    base = np.median(t0 - (N * np.stack(F(x, y), 1)).sum(1))         # setos y grueso del muro: lo que sobra de media no es desplazamiento
    P0, GX, GY = 100., np.arange(-700, 1301, 100.), np.arange(-1200, 701, 100.)
    nx, ny = len(GX), len(GY)

    def pesos(x, y):
        u, v = np.clip((x - GX[0]) / P0, 0, nx - 1.001), np.clip((y - GY[0]) / P0, 0, ny - 1.001)
        j, i = int(u), int(v)
        a, b = u - j, v - i
        return [(i * nx + j, (1 - a) * (1 - b)), (i * nx + j + 1, a * (1 - b)), ((i + 1) * nx + j, (1 - a) * b), ((i + 1) * nx + j + 1, a * b)]

    def ajusta(sel, liso):
        rob = np.ones(sel.sum())
        A = lil_matrix((sel.sum(), 2 * nx * ny))
        z = (t0 - base - (N * np.stack(F(x, y), 1)).sum(1))[sel]
        for k, i in enumerate(np.nonzero(sel)[0]):
            for w, p in pesos(x[i], y[i]):
                A[k, w] = p * N[i, 0]
                A[k, nx * ny + w] = p * N[i, 1]
        A = A.tocsr()
        S = lil_matrix((2 * ((nx - 1) * ny + nx * (ny - 1)) + 2 * nx * ny, 2 * nx * ny))
        f = 0
        for o in (0, nx * ny):
            for i in range(ny):
                for j in range(nx):
                    if j < nx - 1:
                        S[f, o + i * nx + j], S[f, o + i * nx + j + 1] = liso, -liso
                        f += 1
                    if i < ny - 1:
                        S[f, o + i * nx + j], S[f, o + (i + 1) * nx + j] = liso, -liso
                        f += 1
                    S[f, o + i * nx + j] = .25                        # sin datos, se queda lo de las casas
                    f += 1
        S = S.tocsr()
        for _ in range(12):
            W = np.sqrt(rob * np.minimum(tot[sel], 120) / 60)
            m = lsqr(vstack([A.multiply(W[:, None]).tocsr(), S]), np.concatenate([z * W, np.zeros(S.shape[0])]))[0]
            e = np.abs(A @ m - z)
            rob = 1 / (1 + (e / .35) ** 2)
        return m

    def resto(m, sel):
        v = []
        for i in np.nonzero(sel)[0]:
            p = pesos(x[i], y[i])
            v.append(t0[i] - base - (N[i] @ np.array(F(x[i], y[i])).ravel()) - sum(b * (m[w] * N[i, 0] + m[nx * ny + w] * N[i, 1]) for w, b in p))
        return np.array(v)
    rng = np.random.default_rng(3)
    grupo = rng.integers(0, 5, len(x))
    for liso in (.6, 1.0, 1.6, 2.5):
        e = np.concatenate([resto(ajusta(grupo != g, liso), grupo == g) for g in range(5)])
        print("  liso %.1f: en filas no usadas, separación típica %.2f, a menos de 60 cm %d %%" % (liso, np.median(np.abs(e)), 100 * (np.abs(e) < .6).mean()))
    e0 = resto(np.zeros(2 * nx * ny), np.ones(len(x), bool))
    print("  sin corregir: %.2f, %d %%" % (np.median(np.abs(e0)), 100 * (np.abs(e0) < .6).mean()), "| base", round(float(base), 2))
    m = ajusta(np.ones(len(x), bool), 1.0)
    gx, gy = np.meshgrid(F.x0 + np.arange(F.dx.shape[1]) * F.p, F.y0 + np.arange(F.dx.shape[0]) * F.p)
    dx, dy = F(gx, gy)
    ex, ey = np.zeros_like(dx), np.zeros_like(dy)
    for i in range(gx.shape[0]):
        for j in range(gx.shape[1]):
            p = pesos(gx[i, j], gy[i, j])
            ex[i, j], ey[i, j] = sum(b * m[w] for w, b in p), sum(b * m[nx * ny + w] for w, b in p)
    c.guarda_json(CAMPO, {"x0": F.x0, "y0": F.y0, "paso": F.p, "dx": (dx + ex).round(3).tolist(), "dy": (dy + ey).round(3).tolist()})
    print("  corrección: mediana %.2f m, máxima %.2f" % (np.median(np.hypot(ex, ey)), np.hypot(ex, ey).max()), "->", CAMPO)
