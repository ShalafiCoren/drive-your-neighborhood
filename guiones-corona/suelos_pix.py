# -*- coding: utf-8 -*-
"""Qué es cada cuadro de 2 m del campo, leído en la foto de 0,244 m con una red pequeña enseñada con sitios mirados a ojo (suelos_puntos.py).

    python -I suelos_pix.py enseña            rasgos de los puntos, red, y acierto dejando fuera cada vez una quinta parte de los sitios
    python -I suelos_pix.py mapa [e_n …]      escribe bajado\\limpio\\suelos_pix\\<e>_<n>.npy (500 x 500 x clases, uint8) por kilómetro"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
import time
import suelos_puntos as P
CL = ["arb", "cul", "bar", "mat", "inv", "mal", "bal", "pat", "pin", "arm", "exp"]
IG = {}
DIR = os.path.join(c.BAJADO, "limpio", "suelos_pix")
RED = os.path.join(c.BAJADO, "limpio", "suelos_red.npz")
_veg = None


def vegetacion(e, n):
    """Alto de vegetación de 2009 a 2 m, 500 x 500."""
    global _veg
    import rasterio
    if _veg is None:
        with rasterio.open(os.path.join(LISTO, "alto_vegetacion_2m5_2009_9x9km.tif")) as f:
            v = f.read(1).astype(np.float32)
            _veg = np.where(np.isfinite(v) & (v > 0) & (v < 25), v, 0), f.transform
    v, t = _veg
    X, Y = np.meshgrid(c.E0 + e * 1000 + np.arange(500) * 2 + 1, c.N0 + (n + 1) * 1000 - np.arange(500) * 2 - 1)
    if t.c < 10000:                                                        # por si va en metros locales
        X, Y = X - c.E0, Y - c.N0
    return cv2.remap(v, ((X - t.c) / t.a - .5).astype(np.float32), ((Y - t.f) / t.e - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


_casas = None


def casas(e, n):
    """Distancia al edificio más cercano, en metros, hasta 60."""
    global _casas
    if _casas is None:
        import calles as K
        s, o = K.lee(sin_tapias=True)
        g = [q["g"] for q in s["edificios"].values()]
        g += [Polygon(v["xy"]) for v in o["vias"].values() if v["tags"].get("building") not in (None, "greenhouse", "roof") and len(v["xy"]) > 3 and v["nodos"][0] == v["nodos"][-1]]
        _casas = np.array(g, object)
        shapely.prepare(_casas)
    b = box(e * 1000 - 70, n * 1000 - 70, e * 1000 + 1070, n * 1000 + 1070)
    m = np.ones((570, 570), np.uint8)
    for g in _casas[shapely.intersects(_casas, b)]:
        for p in partes(g):
            cv2.fillPoly(m, [np.round((np.array(p.exterior.coords) - (e * 1000 - 70, n * 1000 + 1070)) * (.5, -.5) - .5).astype(np.int32)], 0)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 3) * 2
    return np.minimum(d, 60)[35:535, 35:535]


def rasgos(e, n):
    """(500, 500, k) float32 para el kilómetro con esquina suroeste en (e, n) km locales."""
    f = os.path.join(c.BAJADO, "pnoa1000", "%d_%d.jpg" % (c.E0 + e * 1000, c.N0 + n * 1000))
    q = cv2.imdecode(np.fromfile(f, np.uint8), 1)
    q = cv2.resize(q, (2000, 2000), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(q.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    del q
    l, a, b = [np.ascontiguousarray(lab[..., i]) for i in range(3)]
    del lab
    m = 2.0                                                                # píxeles por metro
    G = lambda x, s: cv2.GaussianBlur(x, (0, 0), s * m, borderType=cv2.BORDER_REFLECT)
    def corto(x, s):                                                       # un filtro ancho, en la imagen a 2 m: mismo resultado y mucho más barato
        y = cv2.resize(x, (500, 500), interpolation=cv2.INTER_AREA)
        return cv2.GaussianBlur(y, (0, 0), s / 2, borderType=cv2.BORDER_REFLECT) if s else y
    R = []
    for x in (l, a, b):
        R += [corto(x, 1.), corto(x, 6.), corto(x, 15.)]
    g1, g25, g6 = G(l, .8), G(l, 2.), G(l, 5.)
    for d, s in ((l - g1, 5.), (g1 - g25, 5.), (g25 - g6, 7.)):
        R += [np.sqrt(corto(d * d, s)), np.sqrt(corto(d * d, 15.))]
    R += [corto(np.maximum(g6 - g1, 0), 9.)]
    for x in (a, b):
        d = G(x, .8) - G(x, 4.)
        R += [np.sqrt(corto(d * d, 7.))]
    copa = ((a < -2) & (l < 46)).astype(np.float32)
    R += [corto(copa, 4.), corto(copa, 14.)]
    pl = ((l > 70) & (np.abs(a) < 5) & (np.abs(b) < 9)).astype(np.float32)
    R += [corto(pl, 2.), corto(pl, 9.)]
    R += [corto((l < 24).astype(np.float32), 3.), corto((l > 60).astype(np.float32), 9.)]
    for x, s, t in ((g1, 7., 0), (g25, 11., 1)):
        gx, gy = cv2.Sobel(x, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(x, cv2.CV_32F, 0, 1, scale=.125)
        xx, yy, xy = corto(gx * gx, s), corto(gy * gy, s), corto(gx * gy, s)
        R += [np.sqrt((xx - yy) ** 2 + 4 * xy * xy) / (xx + yy + 1e-3), np.log(xx + yy + 1e-2)]
    v = vegetacion(e, n)
    R += [cv2.GaussianBlur(v, (0, 0), 4), casas(e, n)]
    return np.stack(R, -1).astype(np.float32)


def km(x, y):
    return int(np.floor(x / 1000)), int(np.floor(y / 1000))


def muestras(radio=8.0):
    """Rasgos de los cuadros de 2 m alrededor de cada punto: X, clase, número de punto."""
    pts = P.puntos()
    X, y, g = [], [], []
    for k in sorted({km(q[1], q[2]) for q in pts}):
        if not os.path.exists(os.path.join(c.BAJADO, "pnoa1000", "%d_%d.jpg" % (c.E0 + k[0] * 1000, c.N0 + k[1] * 1000))):
            print("sin foto", k)
            continue
        r = rasgos(*k)
        for z, (u, x_, y_) in enumerate(pts):
            if km(x_, y_) != k:
                continue
            j, i = (x_ - k[0] * 1000) / 2, ((k[1] + 1) * 1000 - y_) / 2
            q = radio / 2 * (.7 if u in ("bal", "pat") else 1)
            I, J = np.mgrid[max(0, int(i - q)):min(500, int(i + q) + 2), max(0, int(j - q)):min(500, int(j + q) + 2)]
            s = np.hypot(I + .5 - i, J + .5 - j) <= q
            X.append(r[I[s], J[s]])
            y += [CL.index(IG.get(u, u))] * int(s.sum())
            g += [z] * int(s.sum())
        print(k, len(y), flush=True)
    return np.concatenate(X), np.array(y), np.array(g)


class Red:
    """Dos capas ocultas, softmax, Adam. Suficiente para esto y sin instalar nada."""
    def __init__(self, d, k, h=(48, 32), semilla=0):
        g = np.random.default_rng(semilla)
        n = [d, *h, k]
        self.W = [g.normal(0, np.sqrt(2 / a), (a, b)).astype(np.float32) for a, b in zip(n[:-1], n[1:])]
        self.B = [np.zeros(b, np.float32) for b in n[1:]]

    def pasa(self, X):
        A = [X]
        for i, (w, b) in enumerate(zip(self.W, self.B)):
            X = X @ w + b
            if i < len(self.W) - 1:
                X = np.maximum(X, .02 * X)
            A.append(X)
        return A

    def prob(self, X):
        z = self.pasa(X)[-1]
        z = np.exp(z - z.max(1, keepdims=True))
        return z / z.sum(1, keepdims=True)

    def aprende(self, X, y, peso, vueltas=40, lote=512, paso=2e-3, decae=1e-3, semilla=0, ruido=.12):
        g = np.random.default_rng(semilla)
        M = [np.zeros_like(p) for p in self.W + self.B]
        V = [np.zeros_like(p) for p in self.W + self.B]
        t, n = 0, len(X)
        tot = vueltas * (n // lote + 1)
        for _ in range(vueltas):
            o = g.permutation(n)
            for i in range(0, n, lote):
                q = o[i:i + lote]
                x = X[q] + g.normal(0, ruido, (len(q), X.shape[1])).astype(np.float32)
                A = self.pasa(x)
                z = np.exp(A[-1] - A[-1].max(1, keepdims=True))
                z /= z.sum(1, keepdims=True)
                obj = np.full_like(z, .03 / z.shape[1])                      # etiquetas suavizadas
                obj[np.arange(len(q)), y[q]] += .97
                d = (z - obj) * peso[y[q]][:, None] / len(q)
                gW, gB = [None] * len(self.W), [None] * len(self.W)
                for k in range(len(self.W) - 1, -1, -1):
                    gW[k], gB[k] = A[k].T @ d, d.sum(0)
                    if k:
                        d = (d @ self.W[k].T) * np.where(A[k] > 0, 1, .02)
                t += 1
                r = paso * .5 * (1 + np.cos(np.pi * t / tot))
                for j, (p, h) in enumerate(zip(self.W + self.B, gW + gB)):
                    M[j] = .9 * M[j] + .1 * h
                    V[j] = .999 * V[j] + .001 * h * h
                    p -= (r * (M[j] / (1 - .9 ** t) / (np.sqrt(V[j] / (1 - .999 ** t)) + 1e-8) + (decae * p if p.ndim > 1 else 0))).astype(np.float32)
        return self


def ensena():
    t0 = time.time()
    X, y, g = muestras()
    m, s = X.mean(0), X.std(0) + 1e-6
    Z = ((X - m) / s).astype(np.float32)
    n = np.bincount(y, minlength=len(CL))
    w = (np.sqrt(n.mean() / np.maximum(n, 1))).astype(np.float32)
    print("muestras", len(y), dict(zip(CL, n)), "%.0f s" % (time.time() - t0), flush=True)
    # acierto con sitios que la red no ha visto
    pg = np.unique(g)
    r = np.random.default_rng(5).permutation(pg)
    C = np.zeros((len(CL), len(CL)), int)
    for k in range(5):
        fuera = np.isin(g, r[k::5])
        N = Red(Z.shape[1], len(CL), semilla=k).aprende(Z[~fuera], y[~fuera], w, semilla=k)
        p = N.prob(Z[fuera])
        for u in np.unique(g[fuera]):
            q = g[fuera] == u
            C[y[fuera][q][0], p[q].mean(0).argmax()] += 1
    print("acierto por sitios no vistos: %.1f %%" % (100 * np.trace(C) / C.sum()))
    print("      " + " ".join("%4s" % q for q in CL))
    for i, q in enumerate(CL):
        print("%5s " % q + " ".join("%4d" % v for v in C[i]))
    Ns = [Red(Z.shape[1], len(CL), semilla=k).aprende(Z, y, w, semilla=k) for k in range(3)]
    np.savez(RED, m=m, s=s, **{"W%d_%d" % (k, i): v for k, N in enumerate(Ns) for i, v in enumerate(N.W)}, **{"B%d_%d" % (k, i): v for k, N in enumerate(Ns) for i, v in enumerate(N.B)})
    print("red guardada; %.0f s" % (time.time() - t0))


def carga():
    q = np.load(RED)
    Ns = []
    for k in range(3):
        N = Red(1, 1)
        N.W, N.B = [q["W%d_%d" % (k, i)] for i in range(3)], [q["B%d_%d" % (k, i)] for i in range(3)]
        Ns.append(N)
    return q["m"], q["s"], Ns


def mapa(e, n, red=None):
    m, s, Ns = red or carga()
    r = rasgos(e, n)
    Z = ((r.reshape(-1, r.shape[-1]) - m) / s).astype(np.float32)
    p = np.zeros((len(Z), len(CL)), np.float32)
    for i in range(0, len(Z), 50000):
        for N in Ns:
            p[i:i + 50000] += N.prob(Z[i:i + 50000]) / len(Ns)
    return np.round(p.reshape(500, 500, -1) * 255).astype(np.uint8)


if __name__ == "__main__":
    if sys.argv[1].startswith("ense"):
        ensena()
    else:
        import coronas as Q
        os.makedirs(DIR, exist_ok=True)
        red = carga()
        l = [tuple(int(v) for v in a.split("_")) for a in sys.argv[2:]] or [(e, n) for e in range(-4, 5) for n in range(-5, 4) if Q.mar().intersection(box(e * 1000, n * 1000, e * 1000 + 1000, n * 1000 + 1000)).area < 990000]
        t0 = time.time()
        for e, n in l:
            np.save(os.path.join(DIR, "%d_%d.npy" % (e, n)), mapa(e, n, red))
            print(e, n, "%.0f s" % (time.time() - t0), flush=True)
