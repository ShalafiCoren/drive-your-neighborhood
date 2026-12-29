# -*- coding: utf-8 -*-
"""Los acabados que se repiten en las tapias del barrio, tal como se midieron en las fotos (datos\\materiales_vistos.json): tamano de pieza, junta y mezcla de tonos.
Cada funcion devuelve (metros, color lineal o relativo, altura en metros, cuanto lo tine el color de la pared). Los hace haz_materiales.py; NOMBRES da el numero que usa haz_teselas.py."""
import json
import math
import os

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

AQUI = os.path.dirname(os.path.abspath(__file__))
M, N = 2.4, 1024                                                         # todas se repiten cada 2.4 m
G = (np.arange(N) + .5) / N * M
X, Y = np.meshgrid(G, M - G)                                             # Y hacia arriba
with open(os.path.join(os.path.dirname(AQUI), "datos", "materiales_vistos.json"), encoding="utf-8") as f:
    VISTO = json.load(f)


def lin(h):
    c = np.array([int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]) / 255.
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def ruido(celdas, octavas=4, cae=.5, sem=0, n=N):
    r, o, a = np.random.default_rng(sem), np.zeros((n, n), "f4"), 1.
    for k in range(octavas):
        c = celdas * 2 ** k
        if c * 2 > n:
            break
        g = r.standard_normal((c, c)).astype("f4")
        o += a * ndimage.zoom(np.pad(g, 2, mode="wrap"), n / c, order=3, mode="grid-wrap")[int(2 * n / c):int(2 * n / c) + n, int(2 * n / c):int(2 * n / c) + n]
        a *= cae
    return (o - o.mean()) / o.std()


def vetas(cx, cy, sem):
    """Ruido estirado: fino a lo ancho, largo a lo alto."""
    g = np.random.default_rng(sem).standard_normal((cy, cx)).astype("f4")
    o = ndimage.zoom(np.pad(g, 2, mode="wrap"), (N / cy, N / cx), order=1, mode="grid-wrap")
    y, x = int(2 * N / cy), int(2 * N / cx)
    o = o[y:y + N, x:x + N]
    return (o - o.mean()) / o.std()


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def tonos(k, n, r, vario=.07):
    """El color de cada una de n piezas, con las proporciones medidas."""
    l = VISTO[k]["mezcla"]
    p = np.array([q[1] for q in l], float)
    c = np.array([lin(q[0]) for q in l])[r.choice(len(l), n, p=p / p.sum())]
    return c * (1 + vario * r.standard_normal((n, 1))) * (1 + vario * .35 * r.standard_normal((n, 3)))


def placas(w, h, desfase=0.):
    """Rejilla de piezas iguales que casa al repetirse. -> distancia al borde, numero de pieza, cuantas."""
    nx, ny = max(1, round(M / w)), max(1, round(M / h))
    if desfase:
        ny += ny % 2
    w, h = M / nx, M / ny
    f = np.floor(Y / h).astype(int) % ny
    x = X + desfase * w * (f % 2)
    c = np.floor(x / w).astype(int) % nx
    x, y = x % w, Y % h
    return np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)), f * nx + c, nx * ny


def compon(e, junta, color_junta, piezas, id_, r, hondo=.003, bisel=.003, dentro=None, tine=None, sem=0):
    """Piezas de color con su junta."""
    k = suave(0, bisel, e - junta / 2)
    c = piezas[id_] * (1 + .045 * ruido(20, 4, .6, sem + 1) + .03 * ruido(160, 2, .7, sem + 2))[..., None]
    if dentro is not None:
        c = c * dentro[..., None]
    c = c * k[..., None] + lin(color_junta) * (1 + .06 * ruido(120, 2, .7, sem + 3))[..., None] * (1 - k[..., None])
    n = len(piezas)
    h = k * (hondo + .0012 * r.random(n)[id_]) + ruido(130, 3, .6, sem + 4) * .00025
    return M, c, h, np.zeros((N, N)) if tine is None else tine


def rectangulos(r, w0, h0, w1, h1, rotos=.35):
    """Hiladas de rectangulos de muchos tamanos; las altas, a trozos partidas en dos. -> [x, y, w, h] en metros."""
    s, y = [], 0.
    while y < M - 1e-6:
        h = r.uniform(h0, h1)
        if M - y - h < h0:
            h = M - y
        if h > h1 * 1.3:
            h = h / 2
        x = x0 = r.uniform(0, M)
        while x < x0 + M - 1e-6:
            w = r.uniform(w0, w1)
            if x0 + M - x - w < w0:
                w = x0 + M - x
            if h > h0 * 1.7 and r.random() < rotos:
                k = r.uniform(.35, .65) * h
                s += [(x % M, y, w, k), (x % M, y + k, w, h - k)]
            else:
                s.append((x % M, y, w, h))
            x += w
        y += h
    return s


def pinta_rect(R_, tiembla=.0012, sem=0):
    """-> distancia al borde (m), numero de pieza, coordenada dentro de la pieza (0..1, 0..1)."""
    e, q = np.full((N, N), -1., "f4"), np.zeros((N, N), int)
    U, V = np.zeros((N, N), "f4"), np.zeros((N, N), "f4")
    t = ruido(40, 4, .6, sem + 9) * tiembla
    for i, (x, y, w, h) in enumerate(R_):
        dx, dy = (X - x) % M, (Y - y) % M
        d = (dx < w) & (dy < h)
        e[d] = np.minimum(np.minimum(dx[d], w - dx[d]), np.minimum(dy[d], h - dy[d]))
        q[d], U[d], V[d] = i, dx[d] / w, dy[d] / h
    return e + t, q, U, V


def partida(k, rotos, hondo, bisel, sem, tiembla=.0014):
    """Piedra partida a hiladas: pizarra y cuarcita."""
    v, r = VISTO[k], np.random.default_rng(sem)
    (w0, h0), (w1, h1) = v["piezas"]
    e, q, U, V = pinta_rect(rectangulos(r, w0, h0, w1, h1, rotos), tiembla, sem)
    n = int(q.max()) + 1
    j = v.get("junta") or [.002, "#3d3a36"]
    s = suave(0, bisel, e - j[0] / 2)
    z, gx, gy = r.random(n), r.normal(0, 1, n), r.normal(0, 1, n)
    rug = ruido(22, 5, .62, sem + 5)
    h = s * (hondo * (.45 + .55 * z[q]) + ((U - .5) * gx[q] + (V - .5) * gy[q]) * hondo * .30 + rug * .0014 + .0010 * ruido(90, 3, .65, sem + 6))
    c = tonos(k, n, r, .08)[q] * (1 + .09 * rug + .05 * ruido(110, 2, .7, sem + 7))[..., None]
    oxido = suave(1.0, 2.2, ruido(9, 4, .6, sem + 8))[..., None] * .35
    if k == "pizarra_ocre":
        c = c * (1 - oxido) + lin("#b08a5a") * oxido
    c = c * s[..., None] + lin(j[1]) * (1 + .06 * ruido(100, 2, .7, sem))[..., None] * (1 - s[..., None])
    return M, c, h, np.zeros((N, N))


def irregular(k, sem):
    """Piedras de cantos vivos y muchos tamanos con junta ancha."""
    v, r = VISTO[k], np.random.default_rng(sem)
    (w0, h0), (w1, h1) = v["piezas"]
    n = int(round(M * M / ((w0 + w1) / 2 * (h0 + h1) / 2)))
    p = r.random((n, 2))
    for _ in range(7):                                                   # que se repartan, sin llegar a ser iguales
        P = np.concatenate([p + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
        s = r.random((60000, 2)) * 1.2 - .1
        q = cKDTree(P).query(s)[1]
        w = np.bincount(q, minlength=len(P))
        c = np.stack([np.bincount(q, s[:, a], len(P)) / np.maximum(w, 1) for a in (0, 1)], 1)[4 * n:5 * n]
        p = np.where(w[4 * n:5 * n, None] > 20, p + (c - p) * .6, p) % 1
    P, num = np.concatenate([p + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]), np.tile(np.arange(n), 9)
    A = np.c_[(X / M + ruido(10, 3, .5, sem + 1) * .0045).ravel(), (Y / M + ruido(10, 3, .5, sem + 2) * .0045).ravel()]
    _, q = cKDTree(P).query(A, k=4)
    a, d = P[q[:, 0]], []
    for j in (1, 2, 3):
        b = P[q[:, j]]
        d.append(np.abs(((A - (a + b) / 2) * (b - a)).sum(1)) / np.linalg.norm(b - a, axis=1))
    e = (np.min(d, 0) * M).reshape(N, N) + ruido(50, 3, .6, sem + 3) * .0016
    id_ = num[q[:, 0]].reshape(N, N)
    j = v["junta"]
    s = suave(0, .010, e - j[0] / 2 * (.8 + .25 * ruido(8, 2, .5, sem + 4).clip(-1, 1)))
    rug = ruido(20, 5, .62, sem + 5)
    z = r.random(n)
    h = s * (.010 + .010 * z[id_] + .008 * suave(0, .06, e) + rug * .0016) + (1 - s) * (.004 + ruido(80, 3, .7, sem + 6) * .0008)
    c = tonos(k, n, r, .09)[id_] * (1 + .10 * rug + .05 * ruido(100, 2, .7, sem + 7))[..., None]
    c = c * s[..., None] + lin(j[1]) * (1 + .05 * ruido(70, 3, .7, sem + 8))[..., None] * (1 - s[..., None])
    return M, c, h, np.zeros((N, N))


def tiras(k, sem, hondo=.013, alto=None, junta=1.):
    """Lajas en tiras: cada una sale mas o menos que la de al lado, con su sombra. alto = de cuanto a cuanto mide cada hilada; junta = cuanto del contraste medido entre piezas se deja (la foto mezcla piedra y sombra)."""
    v, r = VISTO[k], np.random.default_rng(sem)
    w, h = v["pieza"]
    if alto:
        h = sum(alto) / 2
    ny = int(round(M / h))
    H_ = r.uniform(*(alto or (h, h)), ny)
    H_ = H_ * M / H_.sum()
    Y_ = np.r_[0, np.cumsum(H_)]
    R_ = []
    for f in range(ny):
        x = x0 = r.uniform(0, M)
        while x < x0 + M - 1e-6:
            q = w * r.uniform(.55, 1.45)
            if x0 + M - x - q < w * .45:
                q = x0 + M - x
            R_.append((x % M, Y_[f], q, H_[f]))
            x += q
    e, q, U, V = pinta_rect(R_, .0008, sem)
    n = len(R_)
    s = suave(0, .0034, e)
    z, g = r.random(n), r.normal(0, 1, n)
    rug = ruido(30, 5, .62, sem + 5)
    hh = s * (.003 + hondo * z[q] + (V - .5) * g[q] * .0022 + rug * .0012)
    t_ = tonos(k, n, r, .05)
    t_ = t_.mean(0) * (1 - junta) + t_ * junta
    c = t_[q] * (1 + .08 * rug)[..., None] * (.38 + .62 * s)[..., None]
    return M, c, hh, np.zeros((N, N))


# ---------------------------------------------------------------- uno a uno
def tirolesa_gruesa():
    r = ruido(int(M / .025), 2, .55, 11)
    h = suave(-.9, 1.5, r) * .0065 + ruido(10, 3, .5, 12) * .0012
    t = .5 * (1 + .020 * ruido(5, 5, .6, 13) + .03 * r)
    return M, np.stack([t, t, t * .995], -1), h, np.ones((N, N))


def azulejo_rombos():
    k, r, s = "azulejo_rombos", np.random.default_rng(21), M / 5 / math.sqrt(2)
    a, b = (X + Y) / math.sqrt(2), (X - Y) / math.sqrt(2)
    i, j = np.floor(a / s).astype(int), np.floor(b / s).astype(int)
    u, v = a % s, b % s
    e = np.minimum(np.minimum(u, s - u), np.minimum(v, s - v))
    q = ((i + j) % 10) * 10 + (i - j) % 10
    # mas rojizo hacia las esquinas de cada pieza
    esq = np.maximum(np.abs(u / s - .5), np.abs(v / s - .5)) + np.minimum(np.abs(u / s - .5), np.abs(v / s - .5))
    m = np.clip(suave(.45, .95, esq + .12 * ruido(16, 4, .6, 22)), 0, 1)[..., None]
    base = lin("#dba88f") * (1 + .05 * r.standard_normal(100))[q][..., None]
    c = base * (1 - m) + lin("#c98f78") * (1 + .06 * r.standard_normal(100))[q][..., None] * m
    c = c * (1 + .03 * ruido(24, 4, .6, 23))[..., None]
    g = suave(0, .0022, e - .002)
    return M, c * g[..., None] + lin("#b39a8e") * (1 - g[..., None]), g * (.003 + .0010 * r.random(100)[q]), np.zeros((N, N))


def losa_jaspeada():
    k, r = "losa_jaspeada", np.random.default_rng(31)
    e, q, n = placas(*VISTO[k]["pieza"])
    m = ruido(9, 5, .62, 32) + .5 * r.standard_normal(n)[q]
    c = lin("#c9cac8") * np.ones((N, N, 1))
    a = suave(.35, 1.2, m)[..., None]
    c = c * (1 - a) + lin("#a9aaa9") * a
    ve = (1 - suave(0, .16, np.abs(ruido(7, 5, .58, 33))))[..., None] * .75
    c = c * (1 - ve) + lin("#e6e6e3") * ve
    g = suave(0, .0024, e - .003)
    return M, c * g[..., None] + lin("#eeeeec") * (1 - g[..., None]), g * (.003 + .0008 * r.random(n)[q]), np.zeros((N, N))


def losa_lisa():
    r = np.random.default_rng(41)
    e, q, n = placas(*VISTO["losa_lisa"]["pieza"])
    g = suave(0, .0026, e - .0008)
    t = .5 * (1 + .030 * r.standard_normal(n)[q] + .018 * ruido(12, 5, .6, 42)) * (.88 + .12 * g)
    return M, np.stack([t, t, t], -1), g * (.003 + .0010 * r.random(n)[q]), np.ones((N, N))


def losa_veta():
    k, r = "losa_veta", np.random.default_rng(51)
    e, q, n = placas(*VISTO[k]["pieza"])
    v = vetas(200, 5, 52) * .7 + vetas(64, 3, 53) * .6
    dentro = 1 + .055 * v
    return compon(e, .003, VISTO[k]["junta"][1], tonos(k, n, r, .04), q, r, .003, .0026, dentro, sem=54)


def caliza():
    k, r = "caliza", np.random.default_rng(61)
    e, q, n = placas(*VISTO[k]["pieza"], .5)
    return compon(e, .004, VISTO[k]["junta"][1], tonos(k, n, r, .05), q, r, .004, .0030, sem=62)


VISTOS = [("tirolesa_gruesa", tirolesa_gruesa), ("azulejo_rombos", azulejo_rombos), ("losa_jaspeada", losa_jaspeada), ("losa_lisa", losa_lisa), ("losa_veta", losa_veta), ("caliza", caliza),
          ("cuarcita", lambda: partida("cuarcita", .55, .016, .0045, 71, .0020)), ("pizarra_ocre", lambda: partida("pizarra_ocre", .15, .009, .0040, 81)), ("pizarra_gris", lambda: partida("pizarra_gris", .12, .008, .0036, 91)),
          ("irregular_dorada", lambda: irregular("irregular_dorada", 101)), ("irregular_parda", lambda: irregular("irregular_parda", 111)), ("irregular_blanca", lambda: irregular("irregular_blanca", 121)),
          ("laja_fina", lambda: tiras("laja_fina", 131, .012, (.020, .042), .60)), ("laja_fina_clara", lambda: tiras("laja_fina_clara", 141, .010, (.018, .038), .34)), ("plaqueta", lambda: tiras("plaqueta", 151, .008))]
