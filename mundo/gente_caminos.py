# -*- coding: utf-8 -*-
"""Por donde se pasea la gente del barrio. Lo usa haz_gente_sitios.py; deja gente_caminos.pack.
Cada manzana es un hueco de la calzada, y su borde, el bordillo. A cada medio metro se elige a que distancia del bordillo se pasa: sin tocar farolas, arboles, tapias, contenedores ni coches, y sin salirse de la acera.
Si la acera da la vuelta entera, el camino es una vuelta cerrada y todos van en el mismo sentido: nadie se cruza de frente ni alcanza a nadie. Si se corta, se va y se vuelve por el mismo sitio, y ahi va un solo grupo.
"""
import glob
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import numpy as np  # noqa: E402
import shapely  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
from shapely.geometry import Point, Polygon  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
D = os.path.dirname(AQUI) + "/datos/"
J = _JUEGO + "/pipeline/"
sys.path[:0] = [J + "lib", J + "ciudad"]
import pack  # noqa: E402
from gente_calle import ablanda, mejor  # noqa: E402

PASO, CUERPO = .5, .27                                                        # metros entre puntos, y lo que ocupa una persona a cada lado
US = np.arange(.42, 4.2, .15)                                                 # distancias al bordillo que se prueban
CORTA = 26                                                                    # un trozo de acera mas corto que esto no lo pasea nadie


def poligono(z):
    return Polygon(z[0], z[1:]).buffer(0) if isinstance(z[0][0], (list, tuple)) else Polygon(z).buffer(0)


def todas(capa, vale=lambda q: True):
    o = []
    for f in glob.glob(D + capa + "/*.json"):
        with open(f, encoding="utf-8") as a:
            o += [poligono(q["poligono"]).buffer(.02) for q in json.load(a) if vale(q)]
    return unary_union(o)


def reparte(ring, hacia):
    """Puntos cada medio metro de un anillo, alisados, y la normal hacia la acera. hacia: +1 el anillo es un hueco de la calzada (la acera queda dentro), -1 es su borde de fuera."""
    c = np.asarray(ring.coords)[:, :2]
    if not shapely.is_ccw(shapely.LinearRing(c)):
        c = c[::-1]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    n = int(round(s[-1] / PASO))
    q = np.arange(n) * s[-1] / n
    p = np.stack([np.interp(q, s, c[:, 0]), np.interp(q, s, c[:, 1])], 1)
    k = np.arange(-9, 10)
    w = np.exp(-.5 * (k / 2.6) ** 2)
    w /= w.sum()
    b = np.stack([np.convolve(np.r_[p[-9:, e], p[:, e], p[:9, e]], w, "valid") for e in (0, 1)], 1)
    t = np.roll(b, -1, 0) - np.roll(b, 1, 0)
    t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]
    return b, np.stack([-t[:, 1], t[:, 0]], 1) * hacia                        # a la izquierda de un anillo antihorario queda lo de dentro


def tramos(ok):
    """Trozos seguidos de una tira cerrada: [(principio, cuantos)]. Entera: [(0, n)] y True."""
    n = len(ok)
    if ok.all():
        return [(0, n)], True
    if not ok.any():
        return [], False
    a0 = int(np.nonzero(~ok)[0][0])
    q = np.roll(ok, -a0)
    o, i = [], 0
    while i < n:
        if q[i]:
            j = i
            while j < n and q[j]:
                j += 1
            o.append(((i + a0) % n, j - i))
            i = j
        i += 1
    return o, False


def doble(q):
    """Una acera con sitio se anda en circuito: se va por la derecha, se da media vuelta al final y se vuelve por el otro lado. Asi caben muchos sin que nadie se cruce de frente."""
    p, z = q["p"], q["libre"]
    if len(p) < 24 or np.percentile(z, 7) < .50:
        return
    r = np.clip((z + .03) / 2, .16, .75)
    r = np.minimum(np.minimum(r, np.r_[r[1:], r[-1]]), np.r_[r[0], r[:-1]])
    w = np.array([1, 2, 3, 2, 1.]) / 9
    r = np.convolve(np.r_[r[0], r[0], r, r[-1], r[-1]], w, "valid")
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]
    n = np.stack([d[:, 1], -d[:, 0]], 1)                                      # a la derecha de la marcha
    a, b = p + n * r[:, None], p - n * r[:, None]

    def media(c, d, n, r):
        t = np.linspace(0, math.pi, 7)[1:-1]
        return np.array([c + n * r * math.cos(x) + d * r * math.sin(x) for x in t])
    fin, ini = media(p[-1], d[-1], n[-1], r[-1]), media(p[0], -d[0], -n[0], r[0])
    e = np.vstack([a, fin, b[::-1], ini])
    # si caben dos en su mitad (0 a 1). En la vuelta, con signo menos: quien iba por dentro sigue yendo por dentro
    k = np.clip(np.minimum(z - r - .22, r - .25) / .30, 0, 1)
    k = np.r_[k, np.linspace(k[-1], -k[-1], 7)[1:-1], -k[::-1], np.linspace(-k[0], k[0], 7)[1:-1]]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([e, e[:1]]), axis=0).T))]
    N = int(round(s[-1]))
    f = np.arange(N) * s[-1] / N
    e, k = np.vstack([e, e[:1]]), np.r_[k, k[:1]]
    q.update(p=np.stack([np.interp(f, s, e[:, 0]), np.interp(f, s, e[:, 1])], 1), libre=np.interp(f, s, k), largo=float(s[-1]), cerrado=True, doble=True, eje=(p, z))


def dentro_de(M, clase, valla=1):
    """Funcion que dice, para muchos puntos, cuales estan dentro de una casa, de una tapia o de un coche: la primera pared hacia el este se ve por detras. Es la misma cuenta que Suelo.dentro."""
    M = M[(np.asarray(clase) != valla) & (M[:, 1] != M[:, 3])]
    y0, y1 = np.minimum(M[:, 1], M[:, 3]), np.maximum(M[:, 1], M[:, 3])
    f0, f1 = np.floor(y0).astype(int), np.floor(y1).astype(int)
    k = f1 - f0 + 1
    i = np.repeat(np.arange(len(M)), k)
    fila = np.repeat(f0, k) + np.arange(k.sum()) - np.repeat(np.cumsum(k) - k, k)
    o = np.argsort(fila, kind="stable")
    i, fila = i[o], fila[o]

    def mira(p):
        q = np.asarray(p, float).reshape(-1, 2)
        sale, f = np.zeros(len(q), bool), np.floor(q[:, 1]).astype(int)
        orden = np.argsort(f, kind="stable")
        for g in np.split(orden, np.nonzero(np.diff(f[orden]))[0] + 1):
            a, b = np.searchsorted(fila, [f[g[0]], f[g[0]] + 1])
            if a == b:
                continue
            W = M[i[a:b]]
            for c in np.array_split(g, len(g) // 4000 + 1):
                x, y = q[c, 0][:, None], q[c, 1][:, None]
                corta = (W[:, 1] <= y) != (W[:, 3] <= y)
                en = W[:, 0] + (W[:, 2] - W[:, 0]) * (y - W[:, 1]) / (W[:, 3] - W[:, 1])
                en = np.where(corta & (en > x), en, np.inf)
                j = en.argmin(1)
                sale[c] = (en[np.arange(len(c)), j] < x[:, 0] + 300) & (W[j, 3] > W[j, 1])
        return sale.reshape(np.shape(p)[:-1])
    return mira


def caminos(quietos, habla=print):
    """quietos = sitios (x, y, radio) de quien esta parado en la acera: no se les atropella."""
    K, A = todas("calzadas").buffer(-.02), todas("aceras", lambda q: q["tipo"] in ("baldosa_roja", "baldosa_gris")).buffer(.25)
    m, b = pack.read_pack(AQUI + "/suelo/suelo.pack")
    t = pack.read_pack(AQUI + "/suelo/troncos.pack")[1]["objetos"].reshape(-1, 5)
    # sitios malos que ha encontrado el repaso (drive-your-tesla/registros/vecinos/repasa_sitios.ts escribe): en la calzada de verdad, o dentro de una casa
    malo = AQUI + "/gente_estorba.json"
    malos = np.array(json.load(open(malo, encoding="utf-8")) if os.path.exists(malo) else []).reshape(-1, 3)
    O = np.concatenate([b["objetos"].reshape(-1, 5)[:, :3], t[:, :3], np.array(quietos).reshape(-1, 3), malos])
    hay, L = {tuple(q) for q in m["teselas"]}, m["lado"]
    M = b["muros"].astype(float)
    n = np.maximum(np.ceil(np.hypot(M[:, 2] - M[:, 0], M[:, 3] - M[:, 1]) / .25).astype(int), 1) + 1
    i = np.repeat(np.arange(len(M)), n)
    u = np.concatenate([np.linspace(0, 1, k) for k in n])[:, None]
    muros, arbol = cKDTree(M[i, :2] * (1 - u) + M[i, 2:4] * u), cKDTree(O[:, :2])
    gordo = float(O[:, 2].max())
    dentro = dentro_de(M, b["clase"])
    ancha = A.buffer(.45)
    shapely.prepare(A)
    shapely.prepare(ancha)

    def holgura(p):
        q = p.reshape(-1, 2)
        d = np.minimum(muros.query(q, distance_upper_bound=1.5)[0], 1.5)
        r, j = arbol.query(q, k=6, distance_upper_bound=1.5 + gordo)
        e = np.where(np.isfinite(r), r - np.r_[O[:, 2], 0][np.minimum(j, len(O))], 9)
        borde = np.zeros(len(q), bool)                                         # fuera de las teselas del barrio no pasea nadie: ahi el suelo es el sencillo, de lejos
        for dx, dy in ((-3, -3), (-3, 3), (3, -3), (3, 3)):
            f = np.floor((q + (dx, dy)) / L).astype(int)
            u, donde = np.unique(f, axis=0, return_inverse=True)
            borde |= ~np.array([tuple(z) in hay for z in u.tolist()])[donde.ravel()]
        return np.where(dentro(q) | borde, 0, np.minimum(d, e.min(1))).reshape(p.shape[:-1])
    G = list(K.geoms) if hasattr(K, "geoms") else [K]
    anillos = [(r, 1) for g in G for r in g.interiors if Polygon(r).area > 160 and r.length > 55] + [(g.exterior, -1) for g in G if g.exterior.length > 80]
    sale, metros = [], [0., 0.]
    for ring, hacia in anillos:
        base, nor = reparte(ring, hacia)
        P = base[:, None] + nor[:, None] * US[None, :, None]
        vale = shapely.contains_xy(A, P[..., 0], P[..., 1])
        if vale.any(1).mean() < .05:
            continue
        h = holgura(P)
        h = np.where(vale, h, 0)
        ancho = np.where(vale, US, 0).max(1)
        pref = np.clip(ablanda(ancho * .55 + .1, 6.), .6, 2.2)[:, None]
        c = np.where(h < CUERPO, 4e3 * (1 + CUERPO - h), 0) + 9 * np.maximum(0, .60 - h) ** 2 + .25 * (US - pref) ** 2 + 2.5 * np.maximum(0, .62 - US) ** 2
        v = US[mejor(c)]
        ok0 = h[np.arange(len(v)), np.searchsorted(US, v - 1e-6)] >= CUERPO
        # lo que se corta menos de metro y medio, y no hay nada en medio, se pasa
        for sigma in (4., 2.5, 1.5, .8, .35):
            w = ablanda(v, sigma)
            q = base + nor * w[:, None]
            hh = holgura(q)
            ok = (hh > CUERPO - .05) & shapely.contains_xy(A, q[:, 0], q[:, 1])
            if (ok | ~ok0).all():
                break
        hueco, _ = tramos(~ok)
        for a, k in hueco:
            j = (a + np.arange(k)) % len(ok)
            if k * PASO <= 2.6 and (hh[j] > .19).all() and shapely.contains_xy(ancha, q[j, 0], q[j, 1]).all():
                ok[j] = True                                                  # la esquina de una tapia o una farola: se pasa de lado
        T, entero = tramos(ok)
        for a, k in T:
            if k * PASO < CORTA:
                continue
            j = (a + np.arange(k)) % len(ok)
            p = q[j]
            if entero:
                p = p[::-1] if (len(sale) % 2) else p
                s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([p, p[:1]]), axis=0).T))]
            else:
                s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
            N = int(round(s[-1] / 1.))                                        # de aqui en adelante, un punto por metro
            f = np.arange(N + (not entero)) * s[-1] / N
            e = np.vstack([p, p[:1]]) if entero else p
            x = np.stack([np.interp(f, s, e[:, 0]), np.interp(f, s, e[:, 1])], 1)
            z = np.minimum(hh[j], w[j] - .12)                                 # sitio libre a cada lado
            z = z[::-1] if entero and len(sale) % 2 else z
            z = np.minimum(np.minimum(z, np.roll(z, 1)), np.roll(z, -1))
            z = np.interp(f, s, np.r_[z, z[:1]] if entero else z)
            # de que lado queda la calzada, para que un niño vaya siempre por el de dentro: +1 a la derecha de la marcha
            d = np.roll(x, -1, 0) - x
            n0 = nor[j[len(j) // 3]]
            i0 = int(np.hypot(*(x - q[j[len(j) // 3]]).T).argmin())
            i0 = min(i0, len(x) - 2)
            der = np.array([d[i0, 1], -d[i0, 0]])
            sale.append(dict(p=x, libre=z, dentro=-der * (1 if der @ n0 < 0 else -1), largo=float(s[-1]), cerrado=entero, calle=1 if der @ n0 < 0 else -1, ancho=float(np.percentile(ancho[j], 20))))
            metros[0 if entero else 1] += s[-1]
            if not entero:
                doble(sale[-1])
    habla("caminos: %d circuitos (%d dan la vuelta a su manzana) y %d de ida y vuelta por donde solo cabe uno; %.0f m de acera" % (sum(q["cerrado"] for q in sale), sum(q["cerrado"] and "doble" not in q for q in sale), sum(not q["cerrado"] for q in sale), sum(metros)))
    return sale


if __name__ == "__main__":
    import time
    t = time.time()
    C = caminos([])
    print("%.0f s" % (time.time() - t), sorted([round(q["largo"]) for q in C if q["cerrado"]])[-20:], np.percentile([q["ancho"] for q in C], [5, 25, 50, 75, 95]).round(2))
