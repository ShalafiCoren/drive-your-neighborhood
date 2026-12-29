# -*- coding: utf-8 -*-
"""Las texturas de tapias y tejados del barrio, calculadas: piedra, laja, bloque, ladrillo, teja, enlucido, celosia y baldosas. Cada una se repite sin costura.

    python -I haz_materiales.py      ->  materiales\\muros_c.webp (color, sRGB) y muros_n.webp (pendiente u, v en rojo y verde, altura en azul; alfa 1 = lo tine el color del vertice, 0 = color propio, como las juntas), y hoja.jpg para mirarlas

El color va en gris-relativo: 0.5 = el color que manda el vertice; el sombreador lo multiplica (color * textura * 2). Orden y metros de cada capa: CAPAS.
"""
import json
import math
import os
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import suelos_campo  # noqa: E402
import vistos  # noqa: E402
SALE = os.path.join(AQUI, "materiales")
N = 1024
R = np.random.default_rng(7)


def ruido(n, celdas, octavas=4, cae=.5, sem=0):
    """Ruido suave que se repite, media 0 y desviacion 1."""
    r, o, a = np.random.default_rng(sem), np.zeros((n, n), "f4"), 1.
    for k in range(octavas):
        c = celdas * 2 ** k
        if c * 2 > n:
            break
        g = r.standard_normal((c, c)).astype("f4")
        o += a * ndimage.zoom(np.pad(g, 2, mode="wrap"), n / c, order=3, mode="grid-wrap")[int(2 * n / c):int(2 * n / c) + n, int(2 * n / c):int(2 * n / c) + n]
        a *= cae
    return (o - o.mean()) / o.std()


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def normales(h, metros):
    """h en metros. Pendientes en u (columna) y v (hacia ARRIBA: la fila 0 es lo mas alto)."""
    d = metros / h.shape[0]
    gu = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * d)
    gv = -(np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * d)
    return gu, gv


def sombra(h, metros, radio=.02):
    """Lo hundido, mas oscuro: diferencia con la media de alrededor a tres escalas."""
    o = np.ones_like(h)
    for k in (.5, 1., 2.5):
        s = radio * k / metros * h.shape[0]
        o *= 1 - np.clip((ndimage.gaussian_filter(h, s, mode="wrap") - h) / (radio * k) * 1.5, 0, .55)
    return np.clip(o, .25, 1)


def celdas(px, py, sx=1., sy=1.):
    """Distancia al borde y numero de la celda de Voronoi (con copias alrededor, para que se repita). Coordenadas 0..1."""
    P = np.concatenate([np.c_[px + i, py + j] for i in (-1, 0, 1) for j in (-1, 0, 1)])
    q = np.tile(np.arange(len(px)), 9)
    g = (np.arange(N) + .5) / N
    X, Y = np.meshgrid(g, 1 - g)
    return P, q, X, Y


def mamposteria():
    """Piedra irregular de 12 a 35 cm con junta clara. 2.4 m."""
    m, n = 2.4, 92
    p = R.random((n, 2))
    for _ in range(14):                                                  # que se repartan
        P = np.concatenate([p + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
        s = R.random((40000, 2))
        k = cKDTree(P).query(s)[1]
        c = np.zeros((len(P), 2))
        w = np.bincount(k, minlength=len(P))
        for a in (0, 1):
            c[:, a] = np.bincount(k, s[:, a], len(P)) / np.maximum(w, 1)
        f = c[4 * n:5 * n]
        p = np.where(w[4 * n:5 * n, None] > 30, p + (f - p) * .7, p) % 1
    P, q, X, Y = celdas(p[:, 0], p[:, 1])
    wx, wy = ruido(N, 6, 3, .5, 1) * .012, ruido(N, 6, 3, .5, 2) * .012
    A = np.c_[(X + wx).ravel(), (Y + wy).ravel()]
    d, k = cKDTree(P).query(A, k=3)
    a, b = P[k[:, 0]], P[k[:, 1]]
    e = np.abs(((A - (a + b) / 2) * (b - a)).sum(1)) / np.linalg.norm(b - a, axis=1)
    c = P[k[:, 2]]
    e2 = np.abs(((A - (a + c) / 2) * (c - a)).sum(1)) / np.linalg.norm(c - a, axis=1)
    e = -np.log(np.exp(-e * 420) + np.exp(-e2 * 420)) / 420 + .0011          # esquinas apenas romas
    e = (e * m).reshape(N, N)
    id_ = q[k[:, 0]].reshape(N, N)
    hay = suave(.004, .013, e + ruido(N, 48, 3, .6, 3) * .0018)
    v = R.random((n, 4))
    alto = hay * (.012 + .016 * v[id_, 0] + .010 * suave(.0, .07, e)) + ruido(N, 24, 5, .62, 4) * .0016 * hay + (1 - hay) * (.003 + ruido(N, 90, 3, .7, 5) * .0009)
    tono = .5 * (.80 + .36 * v[id_, 1]) * (1 + .09 * ruido(N, 14, 4, .6, 6))
    clases = np.array([[1.12, 1.08, 1.0], [.80, .83, .88], [1.10, .93, .72], [.98, .92, .84], [.68, .70, .74], [1.16, 1.12, 1.06]])[(v[:, 3] * 6).astype(int) % 6]
    col = tono[..., None] * clases[id_] * np.stack([1 + .06 * (v[id_, 2] - .5), np.ones_like(tono), 1 - .10 * (v[id_, 2] - .5)], -1)
    junta = np.stack([np.full((N, N), .47), np.full((N, N), .40), np.full((N, N), .30)], -1) * (1 + .07 * ruido(N, 60, 3, .7, 8))[..., None]
    return m, col * hay[..., None] + junta * (1 - hay[..., None]), alto, hay


def laja():
    """Piezas estrechas y largas pegadas a hueso, de 3 a 6 cm de alto. 1.6 m."""
    m = 1.6
    h, col = np.zeros((N, N), "f4"), np.zeros((N, N, 3), "f4")
    filas, y = [], 0
    while y < N:
        a = int(R.integers(int(.03 / m * N), int(.06 / m * N)))
        if N - y - a < .028 / m * N:
            a = N - y
        filas.append((y, a))
        y += a
    f1, f2 = ruido(N, 40, 4, .6, 11), ruido(N, 10, 4, .6, 12)
    for y, a in filas:
        x = int(R.integers(0, N))
        x0 = x
        while x < x0 + N:
            w = int(R.integers(int(.10 / m * N), int(.34 / m * N)))
            if x0 + N - x - w < .08 / m * N:
                w = x0 + N - x
            q = np.arange(x, x + w) % N
            z, t, c = .004 + .018 * R.random(), .70 + .55 * R.random(), R.random()
            bx, by = np.minimum(np.arange(w) + 1, w - np.arange(w)) / N * m, np.minimum(np.arange(a) + 1, a - np.arange(a)) / N * m
            k = suave(0, .0032, np.minimum(bx[None, :], by[:, None]))
            i = np.ix_(np.arange(y, y + a), q)
            incl = (R.random() - .5) * .10 * (np.arange(a)[:, None] / N * m) + (R.random() - .5) * .03 * (np.arange(w)[None, :] / N * m)
            h[i] = k * (z + incl + f1[i] * .0017)
            tt = .5 * t * (1 + .10 * f2[i]) * (.35 + .65 * k)
            col[i] = np.stack([tt * (1 + .12 * (c - .4)), tt, tt * (1 - .18 * (c - .4))], -1)
            x += w
    return m, col, h, None


def bloque():
    """Bloque de hormigon partido, 40 x 20 cm, junta de 1 cm. 1.6 m."""
    m = 1.6
    g = (np.arange(N) + .5) / N * m
    X, Y = np.meshgrid(g, g)
    f = np.floor(Y / .2).astype(int)
    x = (X + .2 * (f % 2)) % .4
    y = Y % .2
    c = np.floor((X + .2 * (f % 2)) / .4).astype(int) % 4
    e = np.minimum(np.minimum(x, .4 - x), np.minimum(y, .2 - y)) - .005
    k = suave(0, .006, e + ruido(N, 60, 3, .6, 21) * .0008)
    v = R.random((8, 4, 3))[f % 8, c]
    rug = ruido(N, 26, 5, .66, 22)
    h = k * (.012 + .006 * v[..., 0] + rug * .0030 * suave(0, .03, e)) + (1 - k) * .002
    t = .5 * (.90 + .20 * v[..., 1]) * (1 + .05 * rug + .04 * ruido(N, 120, 2, .7, 23)) * (.80 + .20 * k)
    return m, np.stack([t * 1.01, t, t * .985], -1), h, None


def ladrillo():
    """Ladrillo visto, 24 x 5 cm con junta clara de 1 cm. 1.5 m x 1.5 m (6 piezas por 25 hiladas)."""
    m = 1.5
    g = (np.arange(N) + .5) / N * m
    X, Y = np.meshgrid(g, g)
    f = np.floor(Y / .06).astype(int)
    x, y = (X + .125 * (f % 2)) % .25, Y % .06
    c = np.floor((X + .125 * (f % 2)) / .25).astype(int) % 6
    e = np.minimum(np.minimum(x, .25 - x), np.minimum(y, .06 - y)) - .005
    k = suave(0, .0035, e + ruido(N, 90, 3, .6, 31) * .0007)
    v = R.random((25, 6, 3))[f % 25, c]
    h = k * (.009 + .002 * v[..., 0] + ruido(N, 70, 4, .6, 32) * .0006)
    t = .5 * (.72 + .5 * v[..., 1]) * (1 + .07 * ruido(N, 40, 4, .6, 33))
    b = np.stack([t * 1.04, t * (.96 + .06 * v[..., 2]), t * .92], -1)
    j = np.stack([np.full((N, N), .44), np.full((N, N), .41), np.full((N, N), .36)], -1) * (1 + .06 * ruido(N, 80, 3, .7, 34))[..., None]
    return m, b * k[..., None] + j * (1 - k[..., None]), h, k


def teja():
    """Teja mixta: onda de 22.5 cm con su plano, hiladas de 36 cm. u a lo largo del alero, v cuesta arriba. 1.8 m x 1.8 m (8 x 5)."""
    m = 1.8
    g = (np.arange(N) + .5) / N * m
    X, Y = np.meshgrid(g, m - g)                                         # Y hacia arriba
    a, b = m / 8, m / 5
    c, f = np.floor(X / a).astype(int), np.floor(Y / b).astype(int)
    x, y = (X % a) / a, (Y % b) / b
    onda = np.where(x < .62, np.sqrt(np.clip(1 - ((x - .31) / .31) ** 2, 0, 1)), 0) * .042
    plano = np.where(x >= .62, .004 + .008 * suave(.90, 1., x), 0)
    v = R.random((5, 8, 4))[f % 5, c % 8]
    solape = (1 - y) * .020                                              # cada teja monta sobre la de abajo: su borde de abajo queda mas alto
    h = onda + plano + solape + (v[..., 0] - .5) * .005 + ruido(N, 60, 4, .6, 41) * .0006
    t = .5 * (.70 + .52 * v[..., 1] ** 1.3) * (1 + .10 * ruido(N, 18, 4, .6, 42))
    musgo = suave(.6, 1.7, ruido(N, 9, 4, .6, 43)) * .30 * (1 - onda / .06)
    col = np.stack([t * (1 + .06 * v[..., 2]), t * (.98 + .05 * v[..., 3]), t * (.96)], -1)
    col = col * (1 - musgo[..., None]) + np.array([.11, .12, .085]) * musgo[..., None]
    borde = suave(.0, .05, y)                                            # la sombra bajo cada hilada
    col *= (.45 + .55 * borde)[..., None]
    col *= (.55 + .45 * suave(0, .05, np.abs(x - .63)))[..., None]
    return m, col, h, 1 - musgo


def enlucido():
    """Gotele fino y pintado, con chorretones. 3.2 m."""
    m = 3.2
    r = ruido(N, 128, 3, .7, 51)
    h = suave(-.2, 1.6, r) * .0022 + ruido(N, 12, 4, .5, 52) * .0010
    t = .5 * (1 + .018 * ruido(N, 6, 5, .6, 53) + .012 * r)
    return m, np.stack([t, t, t * .995], -1), h, None


def baldosa():
    """Acera gris de tacos: baldosa de 40 cm con 6 x 6 pastillas. 1.6 m. Las juntas a lo largo de la calle (en Y) van seguidas; las de traves, al tresbolillo."""
    m = 1.6
    g = (np.arange(N) + .5) / N * m
    X, Y = np.meshgrid(g, g)
    cx = np.floor(X / .4).astype(int)
    Y = (Y + .2 * (cx % 2)) % m
    cy = np.floor(Y / .4).astype(int)
    x, y = X % .4, Y % .4
    e = np.minimum(np.minimum(x, .4 - x), np.minimum(y, .4 - y) * 1.8)
    p = .4 / 6
    dx, dy = np.abs((x % p) - p / 2), np.abs((y % p) - p / 2)
    taco = 1 - suave(p * .33, p * .43, np.maximum(dx, dy) + .25 * np.minimum(dx, dy))
    k = suave(.0008, .0030, e)
    v = R.random((4, 4, 2))[cy, cx]
    h = k * (.004 + taco * .0036 + (v[..., 0] - .5) * .003) + ruido(N, 90, 3, .6, 61) * .0003
    t = .5 * (.965 + .07 * v[..., 1]) * (1 + .025 * ruido(N, 10, 5, .6, 62) + .04 * ruido(N, 140, 2, .7, 63)) * (.50 + .50 * k) * (.78 + .22 * taco) * 1.13
    return m, np.stack([t, t, t], -1), h, None


def lisa40():
    """Baldosa lisa de 40 cm algo gastada (la roja de la avenida). 1.6 m."""
    m = 1.6
    g = (np.arange(N) + .5) / N * m
    X, Y = np.meshgrid(g, g)
    cx, cy = np.floor(X / .4).astype(int), np.floor(Y / .4).astype(int)
    x, y = X % .4, Y % .4
    e = np.minimum(np.minimum(x, .4 - x), np.minimum(y, .4 - y))
    k = suave(.0010, .0032, e)
    v = R.random((4, 4, 3))[cy, cx]
    ray = np.abs(((x if True else y) % .08) - .04)
    h = k * (.004 + (v[..., 0] - .5) * .003 - .0012 * (1 - suave(.0, .004, ray))) + ruido(N, 90, 3, .6, 71) * .0004
    t = .5 * (.80 + .36 * v[..., 1]) * (1 + .08 * ruido(N, 9, 5, .6, 72) + .05 * ruido(N, 130, 2, .7, 73)) * (.55 + .45 * k)
    return m, np.stack([t * (1 + .05 * (v[..., 2] - .5)), t, t], -1), h, None


CAPAS = [("enlucido", enlucido), ("mamposteria", mamposteria), ("laja", laja), ("bloque", bloque), ("ladrillo", ladrillo), ("teja", teja), ("baldosa", baldosa), ("lisa40", lisa40), ("pinocha", lambda: suelos_campo.pinocha(ruido, suave)), ("solar", lambda: suelos_campo.solar(ruido, suave))]


def mueve(n):
    """Cada capa empieza su azar de cero: sale igual aunque cambien las demas."""
    global R
    import zlib
    R = np.random.default_rng(zlib.crc32(n.encode()))


def una(n):
    """Una capa: sus dos ficheros (color, y pendientes con altura y tinte) y su muestra para la hoja."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    mueve(n)
    m, c, h, tine = dict(CAPAS + vistos.VISTOS)[n]()
    propio = n in dict(vistos.VISTOS)
    tine = np.ones((N, N), "f4") if tine is None else np.clip(tine, 0, 1).astype("f4")
    c, h = np.clip(c, 0, 1).astype("f4"), h.astype("f4")
    gu, gv = normales(h, m)
    s = sombra(h, m)
    k = .15 if n in ("enlucido", "losa_lisa") else .30 if n == "tirolesa_gruesa" else .65
    c = c * (1 - k + k * s)[..., None]
    if n in ("teja", "tirolesa_gruesa", "losa_lisa"):                    # que de media sea el color que se le pide: si no, un tejado pardo sale oscuro
        c = c * (.5 / float((c.mean(-1) * tine).sum() / tine.sum()))
    elif propio and float(tine.max()) == 0:                              # y las de color propio, el de las piezas medidas
        l = vistos.VISTO[n].get("mezcla")
        if l:
            quiere = sum(vistos.lin(q[0]) * q[1] for q in l) / sum(q[1] for q in l)
            j = vistos.VISTO[n].get("junta")
            if j and n.startswith("irregular"):
                quiere = quiere * .74 + vistos.lin(j[1]) * .26
            c = c * float(quiere.mean() / c.mean())
    z = (h - h.min()) / max(1e-6, h.max() - h.min())
    q = np.clip(c, 0, 1)
    C = (np.where(q <= .0031308, q * 12.92, 1.055 * np.maximum(q, 1e-6) ** (1 / 2.4) - .055) * 255 + .5).astype("u1")
    H = (np.clip(np.stack([gu / 3 + .5, gv / 3 + .5, z, tine], -1), 0, 1) * 255 + .5).astype("u1")
    for a, l, ca in ((C, "c", 92), (H, "n", 94)):
        f = os.path.join(SALE, "%s_%s.webp" % (n, l))
        Image.fromarray(a).save(f + ".nuevo", "WEBP", quality=ca, method=4, exact=True)
        os.replace(f + ".nuevo", f)
    nn = np.stack([-gu, -gv, np.ones_like(gu)], -1)
    nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    luz = np.clip(nn @ (np.array([-.45, .6, .66])), 0, 1) * 1.1 + .25
    base = {"mamposteria": (201, 187, 159), "laja": (185, 167, 143), "bloque": (216, 196, 164), "ladrillo": (165, 86, 62), "teja": (155, 127, 105), "lisa40": (178, 96, 80), "baldosa": (168, 164, 156)}.get(n, (240, 234, 220))
    li = (np.array(base) / 255.) ** 2.2
    im = ((li * 2 * tine[..., None] + 1 - tine[..., None]) * c * luz[..., None]).clip(0, 1) ** (1 / 2.2)
    return {"capa": n, "metros": m, "alto_mm": round(float(h.max() - h.min()) * 1000, 1)}, (im * 255).astype("u1")


def main():
    from concurrent.futures import ProcessPoolExecutor
    os.makedirs(SALE, exist_ok=True)
    nombres = [n for n, _ in CAPAS + vistos.VISTOS]
    if len(sys.argv) > 1:                                                # solo esas capas (la lista y la hoja se quedan como estaban)
        for n in sys.argv[1:]:
            i, im = una(n)
            Image.fromarray(im).save(os.path.join(SALE, "hoja_%s.jpg" % n), quality=90)
            print(i)
        return
    with ProcessPoolExecutor(4) as x:
        hechas = list(x.map(una, nombres))
    for i, _ in hechas:
        print(i["capa"], i)
    with open(os.path.join(SALE, "muros.json"), "w", encoding="utf-8") as f:
        json.dump([i for i, _ in hechas], f, indent=1)
    hoja = [im for _, im in hechas]
    while len(hoja) % 5:
        hoja.append(np.zeros((N, N, 3), "u1"))
    g = np.concatenate([np.concatenate(hoja[k:k + 5], 1) for k in range(0, len(hoja), 5)])
    Image.fromarray(g).resize((2560, 512 * (len(hoja) // 5)), Image.LANCZOS).save(os.path.join(SALE, "hoja.jpg"), quality=88)


if __name__ == "__main__":
    main()
