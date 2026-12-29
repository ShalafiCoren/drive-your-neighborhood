# -*- coding: utf-8 -*-
"""Los bloques que cualquiera reconoce, hechos con las medidas de su ficha (`bloque`): hoy, la torre de los balcones redondos. Los llama casas.edificios(); quien quiera otro, que le ponga su `forma` en `terrazas`.

En la ficha: terrazas.sitios = una columna de balcones por punta (linea por la pared, de izquierda a derecha vista desde fuera; fondo = lo que vuela en el centro), celosia_vertical, ventanas.sitios, caseton."""
import math

import numpy as np
import shapely
from shapely.geometry import Polygon

from piezas import *  # noqa: F401,F403


def es_mia(ficha):
    return bool(ficha and ((ficha.get("bloque") or {}).get("terrazas") or {}).get("forma") == "redonda")


def _anillo(p, q, fondo, N, k=1., mete=0.):
    """Media luna de p a q: puntos y normales. k = tamano; mete = metros hacia dentro."""
    p, q = np.array(p, float), np.array(q, float)
    a = math.dist(p, q) / 2
    u = (q - p) / (2 * a)
    n = np.array([u[1], -u[0]])
    m, A, B = (p + q) / 2, a * k + .12 - mete, fondo * k - mete
    s = []
    for i in range(N + 1):
        t = math.pi * (1 - i / N)
        c, s_ = math.cos(t), math.sin(t)
        v = u * c / A + n * s_ / B
        s.append((m + u * A * c + n * B * s_, v / np.hypot(*v)))
    return s


def _tira(M, A, za, B, zb, col, mat, sem, ex=0, ao=255, alto=None):
    """Una banda entre dos medias lunas, con los vertices compartidos y la normal suave."""
    L_, P, N_, U = 0., [], [], []
    for i, ((a, na), (b, nb)) in enumerate(zip(A, B)):
        L_ += math.dist(a, A[i - 1][0]) if i else 0.
        baja = math.atan2(float((a - b) @ na), max(1e-6, zb - za))       # lo tumbada que esta: la panza mira hacia abajo
        ca, sa = math.cos(baja), math.sin(baja)
        P += [(*a, za), (*b, zb)]
        N_ += [(na[0] * ca, na[1] * ca, sa), (nb[0] * ca, nb[1] * ca, sa)]
        U += [(L_, 0.), (L_, zb - za)]
    T = [t for i in range(len(A) - 1) for t in ((2 * i, 2 * i + 2, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 1))]
    M.tris(P, T, N_, U, col, mat, sem, ex, ao)
    if alto:
        M.E[-len(P):] = [(mat, sem, ex, min(255, int(round(alto * 50))))] * len(P)


def _tapa(M, A, z, col, mat, sem, arriba, ao=255):
    P = [(*((A[0][0] + A[-1][0]) / 2), z)] + [(*a, z) for a, _ in A]
    M.tris(P, [(0, i + 1, i + 2) for i in range(len(A) - 1)], (0., 0., 1. if arriba else -1.), [(q[0], q[1]) for q in P], col, mat, sem, 0, ao)


def levanta(M, F, Q, pa, ficha, z0, clave):
    import casas
    b, r = ficha["bloque"], Azar(clave + "torre")
    te, piso, plantas, sem = b["terrazas"], float(b.get("piso") or 2.75), int(pa["plantas"]), 7
    pared, H = rgb(b.get("pared") or "#ead6b7"), float(pa["alto"])
    c = np.array(shapely.orient_polygons(pol(pa["poligono"])).exterior.coords)
    lados = [(c[k], c[k + 1]) for k in range(len(c) - 1) if math.dist(c[k], c[k + 1]) > .05]

    def de(sitio):                                                       # (lado, a que distancia) de un punto de la ficha
        s = np.array(sitio, float)
        k = min(range(len(lados)), key=lambda k: shapely.LineString(lados[k]).distance(shapely.Point(s)))
        p, q = lados[k]
        return k, float((s - p) @ (q - p) / math.dist(p, q))
    ve = b.get("ventanas") or {}
    w, h = float(ve.get("ancho") or 1.) / 2, float(ve.get("alto") or 1.1)
    hu = {}
    for s in ve.get("sitios") or []:
        k, x = de(s)
        W = math.dist(*lados[k])
        x = min(max(x, w + .15), W - w - .15)
        hu[k] = [(x - w, x + w, f * piso + .98, f * piso + .98 + h) for f in range(0, plantas)]
    casa = dict(pared=pared, obra=ENLUCIDO, marco=rgb(ve.get("marco") or "#f1efe9"), persiana=rgb(ve.get("persiana") or "#f4f3f0"), hierro=(241, 239, 233), reja=False, zocalo=None, tr={},
                puerta=(92, 74, 60), porton=(200, 200, 196), persianas=lambda q: 1. if q() < .75 else q(.3, .8))
    for k, (p, q) in enumerate(lados):
        W = math.dist(p, q)
        u = (q - p) / W
        n = np.array([u[1], -u[0]])
        casas.pared(M, p, q, z0, z0 + H + .5, hu.get(k, []), pared, ENLUCIDO, sem, None, 215)
        M.quad((*p, z0 - .8), (*q, z0 - .8), (*q, z0), (*p, z0), [(0, 0), (W, 0), (W, .8), (0, .8)], pared, ENLUCIDO, sem)
        for x in hu.get(k, []):
            if x[2] < 4 * piso:
                casas.hueco(M, Q, p, u, n, z0, x, "ventana", r, casa, sem)
            else:                                                        # de ahi para arriba, desde la calle, basta con lo que se ve: el marco, la persiana y su sombra
                e = lambda a, y, d: (p[0] + u[0] * a - n[0] * d, p[1] + u[1] * a - n[1] * d, z0 + y)
                M.quad(e(x[0], x[2], .12), e(x[1], x[2], .12), e(x[1], x[3], .12), e(x[0], x[3], .12), [(0, 0), (1, 0), (1, 1.1), (0, 1.1)], casa["persiana"], PERSIANA, sem)
                M.quad(e(x[0], x[3], .12), e(x[1], x[3], .12), e(x[1], x[3], 0), e(x[0], x[3], 0), [(0, 0), (1, 0), (1, .1), (0, .1)], tono(pared, .75), ENLUCIDO, sem)
                for a, s in ((x[0], 1), (x[1], -1)):
                    g = [e(a, x[2], 0), e(a, x[2], .12), e(a, x[3], .12), e(a, x[3], 0)]
                    M.quad(*(g if s > 0 else [g[1], g[0], g[3], g[2]]), [(0, 0), (.1, 0), (.1, 1), (0, 1)], pared, ENLUCIDO, sem, 0, (190,) * 4)
                M.quad(e(x[0], x[2], 0), e(x[1], x[2], 0), e(x[1], x[2], .12), e(x[0], x[2], .12), [(0, 0), (1, 0), (1, .1), (0, .1)], (206, 200, 190), HORMIGON, sem)
        prisma(M, (*p, z0), u, n, -.05, W + .05, -.05, .2, z0 + H + .5, z0 + H + .57, rgb(b.get("remate") or "#ead6b7"), HORMIGON, sem, "fbdt", (255, 255))
        F.quad((*p, z0 - .5), (*q, z0 - .5), (*q, z0 + H + .5), (*p, z0 + H + .5), [(0, 0), (W, 0), (W, H), (0, H)], pared, ENLUCIDO, sem)
    # la azotea y el caseton
    g = pol(pa["poligono"])
    T = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(g))).reshape(-1, 4, 2)[:, :3]
    ar = (T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 1, 1] - T[:, 0, 1]) * (T[:, 2, 0] - T[:, 0, 0])
    T[ar < 0] = T[ar < 0][:, ::-1]
    v = T.reshape(-1, 2)
    for m in (M, F):
        m.tris(np.c_[v, np.full(len(v), z0 + H)].tolist(), np.arange(len(v)).reshape(-1, 3).tolist(), (0., 0., 1.), v.tolist(), rgb(b.get("azotea") or "#bd9984"), HORMIGON, sem)
    k = b.get("caseton")
    if k:
        d = np.array(shapely.orient_polygons(Polygon(k["poligono"])).exterior.coords)
        zc = z0 + H + float(k.get("alto") or 3.)
        for p, q in zip(d[:-1], d[1:]):
            W = math.dist(p, q)
            for m in (M, F):
                m.quad((*p, z0 + H), (*q, z0 + H), (*q, zc), (*p, zc), [(0, 0), (W, 0), (W, 3), (0, 3)], rgb(k.get("color") or "#ead6b7"), ENLUCIDO, sem)
        for m in (M, F):
            m.tris([(*q, zc) for q in d[:-1]], [(0, i, i + 1) for i in range(1, len(d) - 2)], (0., 0., 1.), [tuple(q) for q in d[:-1]], rgb(k.get("techo") or "#847d7a"), HORMIGON, sem)
    # la celosia de la escalera, de arriba abajo, con lo oscuro detras
    ce = b.get("celosia_vertical")
    if ce:
        l, a, y0, y1 = np.array(ce["linea"], float), 0., z0 + float(ce.get("de") or 2.75), z0 + float(ce.get("a") or H)
        for p, q in zip(l[:-1], l[1:]):
            W = math.dist(p, q)
            u = (q - p) / W
            n = np.array([u[1], -u[0]])
            if shapely.Point((p + q) / 2 + n * .4).within(g):            # la linea va al reves: que mire hacia fuera
                p, q, u, n = q, p, -u, -n
            e = lambda s, d, z: (p[0] + u[0] * s + n[0] * d, p[1] + u[1] * s + n[1] * d, z)
            M.quad(e(0, .02, y0), e(W, .02, y0), e(W, .02, y1), e(0, .02, y1), [(0, 0), (W, 0), (W, y1 - y0), (0, y1 - y0)], tono(rgb(ce.get("color") or "#cdbd9f"), .50), ENLUCIDO, sem)
            pano(Q, (*p, y0), u, n, 0, W, -.16, y0, y1, rgb(ce.get("color") or "#cdbd9f"), CELOSIA, sem)
            F.quad(e(0, .10, y0), e(W, .10, y0), e(W, .10, y1), e(0, .10, y1), [(0, 0), (W, 0), (W, 40), (0, 40)], tono(rgb(ce.get("color") or "#cdbd9f"), .72), ENLUCIDO, sem)
    # las columnas de balcones
    co, hie, panza, cie, cri = rgb(te.get("peto") or "#f0dfc4"), rgb(te.get("barandilla") or "#f1efe9"), rgb(te.get("panza") or "#d9b98c"), rgb(te.get("color_cierre") or "#f1efe9"), (34, 40, 46)
    ap, ab, N = float(te.get("alto_peto") or .45), float(te.get("alto_barandilla") or .55), 12
    for i, s in enumerate(te["sitios"]):
        p, q = np.array(s["linea"][0], float), np.array(s["linea"][-1], float)
        fo = float(s.get("fondo") or 3.)
        if shapely.Point((p + q) / 2 + np.array([(q - p)[1], -(q - p)[0]]) / math.dist(p, q) * .6).within(g):      # apuntada de derecha a izquierda: los balcones, hacia fuera
            p, q = q, p
        A, B, C = _anillo(p, q, fo, N), _anillo(p, q, fo, N, .84), _anillo(p, q, fo, N, 1., .10)
        W = math.dist(p, q)
        u = (q - p) / W
        n = np.array([u[1], -u[0]])
        lejos_, hondo = _anillo(p, q, fo, 6), _anillo(p, q, fo, 6, .80)
        for f in range(1, plantas + 1):
            z, ultimo = z0 + f * piso, f == plantas
            _tapa(M, B, z - .34, panza, ENLUCIDO, sem, False, 205)                          # la panza: redonda por debajo
            _tira(M, B, z - .34, A, z - .14, panza, ENLUCIDO, sem, 0, 225)
            _tira(M, A, z - .14, A, z + (ap if not ultimo else .16), co, ENLUCIDO, sem)
            _tapa(M, A, z + (.0 if not ultimo else .16), (188, 160, 134), HORMIGON, sem, True, 235)
            _tira(F, lejos_, z - .34, lejos_, z + (ap if not ultimo else .16), co, ENLUCIDO, sem)
            _tapa(F, lejos_, z - .34, panza, ENLUCIDO, sem, False)
            if ultimo:
                _tapa(F, lejos_, z + .16, co, ENLUCIDO, sem, True)
                continue
            _tira(M, C[::-1], z, C[::-1], z + ap, co, ENLUCIDO, sem, 0, 200)               # el peto por dentro
            _tira(F, hondo, z + ap, hondo, z + piso - .34, (92, 88, 84), ENLUCIDO, sem)
            e = lambda a, y, d: (p[0] + u[0] * a + n[0] * d, p[1] + u[1] * a + n[1] * d, z + y)
            if r() < float(te.get("cerradas") or .5):                                      # cerrado con cristales de marco blanco: hasta el techo
                y1, blanco = piso - .34, r() < .16
                _tira(M, C, z + ap, C, z + y1, cie, LISO, sem)
                D = _anillo(p, q, fo, N, 1., .085)
                for j in range(N):
                    (a, na), (d, nd) = D[j], D[j + 1]
                    m0, m1 = a + (d - a) * .07, a + (d - a) * .93
                    baja = r() < (.9 if blanco else .22)
                    nn = na + nd
                    nn = nn / np.hypot(*nn)
                    for v0, v1 in ((ap + .06, ap + (y1 - ap) * .62), (ap + (y1 - ap) * .62 + .05, y1 - .05)):
                        M.quad((*m0, z + v0), (*m1, z + v0), (*m1, z + v1), (*m0, z + v1), [(0, v0), (.6, v0), (.6, v1), (0, v1)], cie if baja else cri, PERSIANA if baja else CRISTAL, sem, n=(nn[0], nn[1], 0.))
            else:                                                                          # abierto: barandilla, y al fondo la puerta de la terraza
                _tira(Q, A, z + ap, A, z + ap + ab, hie if r() < .85 else (120, 70, 52), REJA, sem, 0, 235, ab)
                _tira(M, C, z + ap + ab - .03, A, z + ap + ab, hie, HIERRO, sem)
                a = W / 2 - 1.5
                M.quad(e(a, .02, .03), e(a + 3., .02, .03), e(a + 3., 2.1, .03), e(a, 2.1, .03), [(0, 0), (3, 0), (3, 2.1), (0, 2.1)], cie, LISO, sem, 0, (170,) * 4)
                y = 2.05 - 1.9 * (r() if r() < .5 else 0.)
                for a0, a1 in ((a + .07, a + 1.46), (a + 1.54, a + 2.93)):
                    M.quad(e(a0, .09, .045), e(a1, .09, .045), e(a1, y, .045), e(a0, y, .045), [(0, 0), (1.4, 0), (1.4, 2), (0, 2)], (30, 34, 38), CRISTAL, sem, 0, (170,) * 4)
                if y < 2.:
                    M.quad(e(a + .05, y, .06), e(a + 2.95, y, .06), e(a + 2.95, 2.07, .06), e(a + .05, 2.07, .06), [(0, y), (2.9, y), (2.9, 2.07), (0, 2.07)], casa["persiana"], PERSIANA, sem, 0, (180,) * 4)
