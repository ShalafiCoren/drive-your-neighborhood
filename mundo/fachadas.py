# -*- coding: utf-8 -*-
"""La cara de las casas: porches hondos, arcos, terrazas metidas, balcones, galerias, contraventanas y toldos. Lo de cada una sale de lo visto en su foto (casas\\vistazo.json, casas\\VISTAZO.md);
sin foto, se compone con lo de las casas miradas de alrededor. Los bloques de pisos no pasan por aqui (casas.py, huecos_de_bloque).

p = esquina de la pared a la izquierda vista desde la calle; u = a lo largo; n = hacia fuera; z = suelo; h = (u0, u1, v0, v1) del hueco. d positivo = hacia dentro."""
import json
import math
import os

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

from piezas import *  # noqa: F401,F403
from piezas import DATOS

VISTAZO = os.path.join(os.path.dirname(DATOS), "casas", "vistazo.json")
FORMA = ("bajo", "alta", "peto", "tejadillo", "cubierta", "frontones", "chimenea", "chimeneas")      # de una casa vecina se toma la forma de una,
PINTA = ("pared", "acabado", "pared2", "donde2", "recerco", "zocalo", "contraventana", "teja")        # los colores de otra
QUITA = ("toldo", "toldo_alto", "persiana", "reja", "pergola", "aires", "color_peto")                 # y lo que cada uno pone y quita, de una tercera
ANCHO = {"v": 1.2, "b": 1.5, "t": 2.6, "a": 2.4, "g": 2.7}
SUELO_ROJO, CREMA = (168, 118, 94), (238, 234, 226)


def vistas():
    if not hasattr(vistas, "d"):
        vistas.d = json.load(open(VISTAZO, encoding="utf-8")) if os.path.isfile(VISTAZO) else {}
        vistas.k = {}
        for q in vistas.d.values():
            if q.get("ve") == 2 and q.get("casa") and q.get("que") == "casa" and q.get("sitio"):
                vistas.k.setdefault(min(3, max(1, int(q.get("plantas") or 1))), []).append((*q["sitio"], q["casa"]))
        vistas.xy = {k: np.array([v[:2] for v in l]) for k, l in vistas.k.items()}
    return vistas.d


def traje(e, plantas, sitio):
    """Como va vestida una casa. `propio`: lo dice su foto; si no, es de prestado."""
    d = vistas()
    q = d.get(str(e["id"])[:14]) or {}
    c = dict(q["casa"]) if q.get("ve") == 2 and q.get("casa") else {}
    pl = min(3, max(1, plantas))
    pl = pl if pl in vistas.k else min(vistas.k or [0], key=lambda k: abs(k - pl))
    if pl not in vistas.k:
        return c
    o = np.hypot(*(vistas.xy[pl] - sitio).T)
    cerca = [vistas.k[pl][i][2] for i in np.argsort(o)[:14] if o[i] > .5]
    r = Azar(str(e["id"]) + "traje")
    if c:
        c["propio"] = True
    elif cerca:
        f, p, s = cerca[int(r() * min(3, len(cerca)))], cerca[int(r() * min(7, len(cerca)))], cerca[int(r() * len(cerca))]
        c = {**{k: f.get(k) for k in FORMA}, **{k: p.get(k) for k in PINTA}, **{k: s.get(k) for k in QUITA}, "propio": False}
    for k in ("bajo", "alta", "pared", "acabado", "teja"):                # lo que tapaba la tapia o un arbol: como la mas cercana que se vio
        if c.get(k) is None or k == "alta" and pl > 1 and not c.get(k):
            c[k] = next((v[k] for v in cerca if v.get(k)), None)
    return c


# ---------------------------------------------------------------- donde va cada hueco
def huecos(W, plantas, h, lado, r, casa):
    """Los huecos de una pared de W metros: [(u0, u1, v0, v1, tipo, detalles)]. lado: tipo, cara (`frente`, `lado`), desde = primer piso que no tapa el vecino, pegada, prof."""
    tr, s = casa["tr"], []
    if W < 1.5:
        return s
    desde = lado["desde"]
    if lado["cara"] != "frente":                                          # un costado o el patio: pocas ventanas, y mas pequenas
        nb = max(1, int(round(W / 4.2)))
        paso = W / nb
        for f in range(desde, plantas):
            una = int(r() * nb)                                           # una pared larga sin una sola ventana parece un decorado: al menos una por piso
            for k in range(nb):
                a, c = min(.55 if lado["tipo"] == "calle" else .45, paso / 2 - .35), (k + .5) * paso + r(-.3, .3)
                if a > .22 and (r() < (.72 if lado["tipo"] == "calle" else .5) or k == una and W > 3.6):
                    s.append((c - a, c + a, f * h + 1.02, f * h + 1.02 + (1.15 if a > .4 else .75), "ventana", {}))
        return [q for q in s if q[3] < plantas * h - .12]
    m = 1 if W < 14 or plantas < 2 else int(round(W / 7.))
    w = W / m
    for i in range(m):
        if desde == 0:
            s += bajo(i * w, w, plantas, h, lado, r, casa)
        for f in range(max(1, desde), plantas):
            s += alta(i * w, w, f, h, r, tr, desde > 0 and f == desde)
    return [q for q in s if q[3] < plantas * h - .08]


def puerta_y_ventanas(x0, w, h, r, casa):
    """La planta baja a ras de pared: la puerta y, a los lados, ventanas."""
    n = 1 if w < 2.4 else 2 if w < 4.4 else 3 if w < 8.5 else int(w // 2.8)
    k = {1: 0, 2: int(r() < .5), 3: 1}.get(n, int(n // 2))
    s, paso = [], w / n
    for i in range(n):
        c = x0 + (i + .5) * paso
        if i == k:
            s.append((c - .47, c + .47, .02, min(2.12, h - .18), "puerta", {}))
        else:
            a = min(.68, paso / 2 - .25)
            if a > .25:
                s.append((c - a, c + a, .92, min(2.10, h - .2), "ventana", {}))
    return s


def bajo(x0, w, plantas, h, lado, r, casa):
    tr = casa["tr"]
    que = tr.get("bajo") or "porche"
    a, hz, prof = .17 if lado["pegada"] else .32, min(h - .27, 2.45 if plantas > 1 else 2.8), lado["prof"]
    fo = min({"porche": 1.75, "arcos": 1.65, "pilares": 2.0, "garaje": 4.2}.get(que, 0.) * r(.85, 1.2), prof * .42)
    if que in ("porche", "arcos", "pilares", "garaje") and (w < 2.7 or fo < .75):
        que = "cerrado"
    if que == "local":
        n = max(1, int(w // 4))
        return [(x0 + w * i / n + .25, x0 + w * (i + 1) / n - .25, .06, min(h - .5, 2.7), "escaparate", {}) for i in range(n)]
    if que == "garaje":
        g = min(w - 2 * a, 3.1)
        if w - g < 1.9:
            return [(x0 + a, x0 + w - a, .02, hz, "porche", dict(forma="garaje", fondo=fo))]
        izq = r() < .5
        q = (x0 + a, x0 + a + g) if izq else (x0 + w - a - g, x0 + w - a)
        return [(*q, .02, hz, "porche", dict(forma="garaje", fondo=fo))] + puerta_y_ventanas(q[1] if izq else x0, w - g - a, h, r, casa)
    if que == "cerrado":
        return puerta_y_ventanas(x0, w, h, r, casa)
    ancho = w - 2 * a
    if w > 7.6:                                                           # en una fachada larga el porche no la coge entera: al lado, ventanas
        ancho = min(ancho, r(4.4, 6.4))
        izq = r() < .5
        q0 = x0 + a if izq else x0 + w - a - ancho
        lib = (q0 + ancho, x0 + w) if izq else (x0, q0)
        n = max(1, int((lib[1] - lib[0]) // 2.6))
        v = [((lib[0] + (lib[1] - lib[0]) * (i + .5) / n)) for i in range(n)]
        return [(q0, q0 + ancho, .02, hz, "porche", dict(forma=que, fondo=fo))] + [(c - .6, c + .6, .92, min(2.10, h - .2), "ventana", {}) for c in v if (lib[1] - lib[0]) / n > 1.7]
    return [(x0 + a, x0 + w - a, .02, hz, "porche", dict(forma=que, fondo=fo))]


def alta(x0, w, f, h, r, tr, terraza):
    """Un piso de arriba: las letras de `alta`, repartidas de izquierda a derecha. terraza: da a la azotea de delante, asi que la puerta sale a ras."""
    l = list(str(tr.get("alta") or r.uno(["vv", "vt", "tv", "b", "vb"])))
    if w < 3.2:
        l = l[:1]
    A = [min(ANCHO.get(c, 1.2), w - .8) for c in l]
    while len(l) > 1 and sum(A) + .32 * (len(l) + 1) > w:                 # no caben: se estrechan y, si no, sobra una
        if max(A) > 1.75:
            A[A.index(max(A))] = 1.7
        elif max(A) > 1.0:
            A = [min(q, 1.0) for q in A]
        else:
            l.pop()
            A.pop()
    if len(l) == 1 and l[0] in "tag" and w > 4.2:                         # una sola terraza coge casi toda la cara
        A = [min(w - .7, 4.6)]
    g = (w - sum(A)) / (len(l) + 1)
    s, x, b = [], x0 + g, f * h
    for c, q in zip(l, A):
        if c == "v":
            s.append((x, x + q, b + .92, b + min(2.12, h - .2), "ventana", {}))
        elif c == "b" and not terraza:
            s.append((x, x + q, b + .05, b + min(2.15, h - .2), "balcon", {}))
        elif c == "g":
            s.append((x, x + q, b + .05, b + min(2.38, h - .16), "galeria", {}))
        elif terraza:
            s.append((x, x + min(q, 1.7), b + .05, b + min(2.15, h - .2), "corredera", {}))
        else:
            s.append((x, x + q, b + .03, b + min(2.42, h - .16), "terraza", dict(forma="arcos" if c == "a" else "recta", fondo=1.35)))
        x += q + g
    return s


# ---------------------------------------------------------------- como se levanta cada uno
def _en(p, u, n, z):
    return lambda a, b, d: (p[0] + u[0] * a - n[0] * d, p[1] + u[1] * a - n[1] * d, z + b)


def _plano(M, en, a, b, c, d, prof, col, mat, sem, ex=0, ao=(255,) * 4):
    M.quad(en(a, b, prof), en(c, b, prof), en(c, d, prof), en(a, d, prof), [(a, b), (c, b), (c, d), (a, d)], col, mat, sem, ex, ao)


def nicho(M, en, u0, u1, v0, v1, fo, c, suelo, sem):
    """Costados, techo y suelo de un hueco hondo, mas oscuros hacia dentro."""
    M.quad(en(u0, v0, 0), en(u0, v0, fo), en(u0, v1, fo), en(u0, v1, 0), [(0, v0), (fo, v0), (fo, v1), (0, v1)], c, ENLUCIDO, sem, 0, (215, 130, 115, 205))
    M.quad(en(u1, v0, fo), en(u1, v0, 0), en(u1, v1, 0), en(u1, v1, fo), [(0, v0), (fo, v0), (fo, v1), (0, v1)], c, ENLUCIDO, sem, 0, (130, 215, 205, 115))
    M.quad(en(u0, v1, fo), en(u1, v1, fo), en(u1, v1, 0), en(u0, v1, 0), [(u0, 9), (u1, 9), (u1, 9 + fo), (u0, 9 + fo)], c, ENLUCIDO, sem, 0, (105, 105, 180, 180))
    M.quad(en(u0, v0, 0), en(u1, v0, 0), en(u1, v0, fo), en(u0, v0, fo), [(u0, 0), (u1, 0), (u1, fo), (u0, fo)], suelo, APLACADO, sem, 1, (230, 230, 150, 150))


def arcos(M, p, u, n, z, u0, u1, v0, v1, k, c, sem, forma=.5, g=.22, gr=.26):
    """La cara de k arcos entre u0 y u1: lo que queda encima de cada uno, su canto y los pilares de en medio. forma = alto del arco respecto a su ancho (.5 = medio punto)."""
    en, N = _en(p, u, n, z), 10
    wa = (u1 - u0 - (k - 1) * gr) / k
    f = min(wa * forma, (v1 - v0) * .42)
    ys = v1 - f - .05
    for i in range(k):
        x = u0 + i * (wa + gr)
        P = [(x + wa / 2 - wa / 2 * math.cos(math.pi * j / N), ys + f * math.sin(math.pi * j / N)) for j in range(N + 1)]
        for (xa, ya), (xb, yb) in zip(P[:-1], P[1:]):
            M.quad(en(xa, ya, 0), en(xb, yb, 0), en(xb, v1, 0), en(xa, v1, 0), [(xa, ya), (xb, yb), (xb, v1), (xa, v1)], c, ENLUCIDO, sem)
            M.quad(en(xa, ya, g), en(xb, yb, g), en(xb, yb, 0), en(xa, ya, 0), [(xa, 9), (xb, 9), (xb, 9 + g), (xa, 9 + g)], c, ENLUCIDO, sem, 0, (170, 170, 215, 215))
        if i < k - 1:
            prisma(M, (p[0], p[1], z), u, n, x + wa, x + wa + gr, 0, g, z + v0 - .02, z + v1, c, ENLUCIDO, sem, "fdb", (225, 255))


def peto(M, Q, p, u, n, z, s0, s1, d, que, col, hierro, sem, alto=.95):
    """Lo de delante de un balcon o una terraza. z = suelo del balcon."""
    o = (p[0], p[1], z)
    if que == "obra":
        prisma(M, o, u, n, s0, s1, d, d + .10, z, z + alto, col, ENLUCIDO, sem, "fbt", (230, 255))
    elif que == "balaustres":
        prisma(M, o, u, n, s0, s1, d, d + .12, z, z + .08, col, ENLUCIDO, sem, "ft")
        pano(Q, (p[0], p[1], z), u, n, s0, s1, d + .06, z + .08, z + alto - .1, col, BALAUSTRE, sem)
        prisma(M, o, u, n, s0, s1, d - .02, d + .14, z + alto - .1, z + alto, tono(col, 1.03), HORMIGON, sem, "fbt")
    elif que == "cristal":
        prisma(M, o, u, n, s0, s1, d + .02, d + .035, z + .05, z + alto, (176, 198, 200), LISO, sem, "fb")
        prisma(M, o, u, n, s0, s1, d, d + .05, z + alto, z + alto + .04, (170, 173, 176), HIERRO, sem, "fbt")
    else:
        pano(Q, (p[0], p[1], z), u, n, s0, s1, d + .02, z + .04, z + alto - .02, hierro, REJA, sem, (0, 3, 0, 2)[sem % 4])
        prisma(M, o, u, n, s0, s1, d, d + .045, z + alto - .03, z + alto + .01, hierro, HIERRO, sem, "fbt")


def corredera(M, en, a, b, v0, v1, d, casa, r, sem, ao=(255,) * 4):
    """Una puerta de cristal de dos hojas, con su persiana a medio bajar."""
    _plano(M, en, a, v0, b, v1, d, casa["marco"], LISO, sem, 0, ao)
    baja = casa["persianas"](r)
    y = v1 - .06 - (v1 - v0 - .10) * baja
    if y > v0 + .15:
        m = (a + b) / 2
        for x0, x1 in ((a + .055, m - .03), (m + .03, b - .055)):
            _plano(M, en, x0, v0 + .07, x1, y, d - .015, (30, 34, 38), CRISTAL, sem, 0, ao)
    if baja > .02:
        _plano(M, en, a + .03, y, b - .03, v1 - .03, d - .03, casa["persiana"], PERSIANA, sem, 0, ao)


def porche(M, Q, p, u, n, z, h, r, casa, sem, x):
    """El porche metido bajo el tejado o bajo la planta alta: al fondo, a la sombra, la puerta y sus ventanas; delante, hueco recto, pilares o arcos."""
    import casas
    u0, u1, v0, v1 = h
    fo, c, forma, W = x["fondo"], casa["pared"], x["forma"], u1 - u0
    en = _en(p, u, n, z)
    nicho(M, en, u0, u1, v0, v1, fo, c, casa["suelo_porche"], sem)
    P, R = [(p[0] + u[0] * a - n[0] * fo, p[1] + u[1] * a - n[1] * fo) for a in (u0, u1)]
    hu = [(W / 2 - .47, W / 2 + .47, .0, 2.06, "puerta", {})] if forma == "garaje" else puerta_y_ventanas(0., W, v1 - v0 + .1, r, casa)
    hu = [(a, b, max(0., e - .02), min(f, v1 - v0 - .06), t, y) for a, b, e, f, t, y in hu]
    casas.pared(M, P, R, z + v0, z + v1, [q[:4] for q in hu], casa.get("pared_porche") or c, casa["obra"], sem, casa["zocalo"], 140, casa["dibujo"], 175)
    for q in hu:
        casas.hueco(M, Q, P, u, n, z + v0, q[:4], q[4], r, {**casa, "recerco": None, "sombra": .72}, sem, q[5])
    if forma == "arcos":
        k = max(1, int(round(W / 2.3)))
        arcos(M, p, u, n, z, u0, u1, v0, v1, k, c, sem, .5 if k > 1 or W < 2.6 else .30)
    elif forma == "pilares" or W > 5.4 and forma != "garaje":
        for i in range(1, max(2, int(round(W / 2.8)))):
            m = u0 + W * i / max(2, int(round(W / 2.8)))
            prisma(M, (p[0], p[1], z), u, n, m - .14, m + .14, 0, .28, z + v0 - .02, z + v1, c, ENLUCIDO, sem, "fbd", (225, 255))
    if W > 2.4:                                                          # el farol, junto a la puerta
        a = W / 2 + (.75 if W < 3 else .68)
        prisma(M, (P[0], P[1], z), u, n, a - .06, a + .06, -.14, -.02, z + v0 + 1.78, z + v0 + 2.0, (52, 50, 48), HIERRO, sem, "fd")


def terraza(M, Q, p, u, n, z, h, r, casa, sem, x):
    """La terraza metida en la fachada, recta o con su arco."""
    u0, u1, v0, v1 = h
    fo, c, W = x.get("fondo", 1.35), casa["pared"], u1 - u0
    en, tr = _en(p, u, n, z), casa["tr"]
    nicho(M, en, u0, u1, v0, v1, fo, c, casa["suelo_porche"], sem)
    _plano(M, en, u0, v0, u1, v1, fo, c, ENLUCIDO, sem, 0, (165, 165, 140, 140))
    a = min(W - .4, 1.9)
    q0 = u0 + (W - a) * (.5 if W < 3 else .2)
    corredera(M, en, q0, q0 + a, v0 + .02, v0 + 2.1, fo - .02, casa, r, sem, (170,) * 4)
    if W - a > 1.7:
        m = u1 - .25 - .55
        _plano(M, en, m - .5, v0 + .95, m + .5, v0 + 2.1, fo - .02, casa["persiana"], PERSIANA, sem, 0, (170,) * 4)
    if x.get("forma") == "arcos":
        k = max(1, int(round(W / 2.4)))
        arcos(M, p, u, n, z, u0, u1, v0, v1, k, c, sem, .42 if k > 1 or W < 2.7 else .28)
    peto(M, Q, p, u, n, z + v0, u0, u1, 0, tr.get("peto") or "barrotes", casa["color_peto"], casa["hierro"], sem)


def balcon(M, Q, p, u, n, z, h, r, casa, sem, x):
    """El balcon que vuela: la losa, su puerta y el peto por los tres lados."""
    u0, u1, v0, v1 = h
    en, c, sale = _en(p, u, n, z), casa["pared"], .82
    for a, k in ((u0, 1), (u1, -1)):
        e = [en(a, v0, 0), en(a, v0, .16), en(a, v1, .16), en(a, v1, 0)]
        M.quad(*(e if k > 0 else [e[1], e[0], e[3], e[2]]), [(0, v0), (.16, v0), (.16, v1), (0, v1)], c, ENLUCIDO, sem, 0, (225, 160, 160, 225))
    M.quad(en(u0, v1, .16), en(u1, v1, .16), en(u1, v1, 0), en(u0, v1, 0), [(u0, 9), (u1, 9), (u1, 9.2), (u0, 9.2)], tono(c, .8), ENLUCIDO, sem, 0, (150, 150, 200, 200))
    corredera(M, en, u0, u1, v0, v1, .16, casa, r, sem)
    a, b, o, t = u0 - .42, u1 + .42, (p[0], p[1], z), casa["tr"].get("peto") or "barrotes"
    prisma(M, o, u, n, a, b, -sale, 0, z + v0 - .16, z + v0, casa["imposta"] or tono(c, .97), ENLUCIDO, sem, "ftd", (235, 255))
    M.quad(en(a, v0 - .16, 0), en(b, v0 - .16, 0), en(b, v0 - .16, -sale), en(a, v0 - .16, -sale), [(a, 9), (b, 9), (b, 9 + sale), (a, 9 + sale)], tono(c, .97), ENLUCIDO, sem, 0, (150, 150, 200, 200))
    peto(M, Q, p, u, n, z + v0, a, b, -sale, t, casa["color_peto"], casa["hierro"], sem)
    for s in (a, b - (.10 if t == "obra" else .12 if t == "balaustres" else .045)):      # los costados
        k = en(s, 0, 0)
        peto(M, Q, (k[0], k[1]), n, (-n[1], n[0]), z + v0, 0, sale - .02, -.10 if t == "obra" else -.12 if t == "balaustres" else -.045, t, casa["color_peto"], casa["hierro"], sem)


def galeria(M, Q, p, u, n, z, h, r, casa, sem, x):
    """Una terraza cerrada con cristales: peto de obra y, encima, hojas de aluminio."""
    u0, u1, v0, v1 = h
    en, c, W = _en(p, u, n, z), casa["pared"], u1 - u0
    y = v0 + .88
    _plano(M, en, u0, v0, u1, y, .03, casa["imposta"] or c, ENLUCIDO, sem)
    _plano(M, en, u0, y, u1, v1, .07, (232, 233, 231), LISO, sem)
    k = max(2, int(round(W / .72)))
    for i in range(k):
        a, b = u0 + W * i / k + .035, u0 + W * (i + 1) / k - .035
        _plano(M, en, a, y + .06, b, v1 - .06, .055, (30, 34, 38), CRISTAL, sem)
    prisma(M, (p[0], p[1], z), u, n, u0 - .04, u1 + .04, -.05, .07, z + y - .05, z + y, (226, 224, 218), HORMIGON, sem, "ft")
    for a, s in ((u0, 1), (u1, -1)):
        e = [en(a, v0, 0), en(a, v0, .07), en(a, v1, .07), en(a, v1, 0)]
        M.quad(*(e if s > 0 else [e[1], e[0], e[3], e[2]]), [(0, v0), (.07, v0), (.07, v1), (0, v1)], c, ENLUCIDO, sem)
    M.quad(en(u0, v1, .07), en(u1, v1, .07), en(u1, v1, 0), en(u0, v1, 0), [(u0, 9), (u1, 9), (u1, 9.1), (u0, 9.1)], tono(c, .8), ENLUCIDO, sem)


def salida(M, Q, p, u, n, z, h, r, casa, sem, x):
    """La puerta de cristal que sale a una azotea."""
    u0, u1, v0, v1 = h
    en, c = _en(p, u, n, z), casa["pared"]
    for a, k in ((u0, 1), (u1, -1)):
        e = [en(a, v0, 0), en(a, v0, .16), en(a, v1, .16), en(a, v1, 0)]
        M.quad(*(e if k > 0 else [e[1], e[0], e[3], e[2]]), [(0, v0), (.16, v0), (.16, v1), (0, v1)], c, ENLUCIDO, sem, 0, (225, 160, 160, 225))
    M.quad(en(u0, v1, .16), en(u1, v1, .16), en(u1, v1, 0), en(u0, v1, 0), [(u0, 9), (u1, 9), (u1, 9.2), (u0, 9.2)], tono(c, .8), ENLUCIDO, sem, 0, (150, 150, 200, 200))
    corredera(M, en, u0, u1, v0, v1, .16, casa, r, sem)


def escaparate(M, Q, p, u, n, z, h, r, casa, sem, x):
    """Un local: cristal con su marco, o la persiana echada."""
    u0, u1, v0, v1 = h
    en, c, W = _en(p, u, n, z), casa["pared"], u1 - u0
    for a, k in ((u0, 1), (u1, -1)):
        e = [en(a, v0, 0), en(a, v0, .22), en(a, v1, .22), en(a, v1, 0)]
        M.quad(*(e if k > 0 else [e[1], e[0], e[3], e[2]]), [(0, v0), (.22, v0), (.22, v1), (0, v1)], c, ENLUCIDO, sem, 0, (225, 160, 160, 225))
    M.quad(en(u0, v1, .22), en(u1, v1, .22), en(u1, v1, 0), en(u0, v1, 0), [(u0, 9), (u1, 9), (u1, 9.2), (u0, 9.2)], tono(c, .8), ENLUCIDO, sem, 0, (150, 150, 200, 200))
    if r() < .4:
        _plano(M, en, u0, v0, u1, v1, .20, (176, 178, 180), PERSIANA, sem, 1)
        return
    _plano(M, en, u0, v0, u1, v1, .22, casa["marco"], LISO, sem)
    k = max(2, int(round(W / 1.2)))
    for i in range(k):
        _plano(M, en, u0 + W * i / k + .04, v0 + .10, u0 + W * (i + 1) / k - .04, v1 - .35, .20, (30, 34, 38), CRISTAL, sem)


HACE = {"porche": porche, "terraza": terraza, "galeria": galeria, "corredera": salida, "escaparate": escaparate}


# ---------------------------------------------------------------- lo que cuelga de la fachada
def toldo(M, p, u, n, x, w, z1, c0, c1, sem, echado, sale=1.4):
    """Un toldo corrido: echado, o recogido en su cofre con el faldon colgando. Las rayas las pinta el sombreador (TELA, marca = ancho de la raya en centimetros)."""
    ex, o = (12 + sem % 3 * 3) if c1 else 0, (p[0], p[1], z1)
    e = lambda s_, d_, y_: (p[0] + u[0] * s_ + n[0] * d_, p[1] + u[1] * s_ + n[1] * d_, z1 + y_)
    prisma(M, o, u, n, x, x + w, -.17, -.01, z1 - .14, z1, tono(c0, .92) if not echado else (228, 226, 220), LISO, sem, "ftd")
    d, y = (sale, -.12 - sale * .30) if echado else (.17, -.10)
    if echado:
        P = [e(x, d, y), e(x + w, d, y), e(x + w, .16, -.08), e(x, .16, -.08)]
        t = [(x, 0), (x + w, 0), (x + w, 1.4), (x, 1.4)]
        M.quad(*P, t, c0, TELA, sem, ex)
        M.quad(P[1], P[0], P[3], P[2], [t[1], t[0], t[3], t[2]], tono(c0, .72), TELA, sem, ex, (190,) * 4)
    f = [e(x, d, y - .21), e(x + w, d, y - .21), e(x + w, d, y), e(x, d, y)]
    t = [(x, 0), (x + w, 0), (x + w, .2), (x, .2)]
    M.quad(*f, t, c0, TELA, sem, ex)
    if echado:
        M.quad(f[1], f[0], f[3], f[2], [t[1], t[0], t[3], t[2]], c0, TELA, sem, ex)


def tejadillo_corrido(M, p, u, n, s0, s1, z, col, canto, sem, sale=.55, cae=.24):
    """El faldon corto de tejas entre la planta baja y la alta, con su canto y por debajo encalado."""
    e = lambda s_, d_, y_: (p[0] + u[0] * s_ + n[0] * d_, p[1] + u[1] * s_ + n[1] * d_, z + y_)
    L_ = math.hypot(sale, cae)
    M.quad(e(s0, sale, 0), e(s1, sale, 0), e(s1, 0, cae), e(s0, 0, cae), [(s0, 0), (s1, 0), (s1, L_), (s0, L_)], col, TEJA, sem)
    M.quad(e(s0, sale, -.05), e(s1, sale, -.05), e(s1, sale, 0), e(s0, sale, 0), [(s0, 0), (s1, 0), (s1, .05), (s0, .05)], tono(col, .78), LISO, sem)
    M.quad(e(s0, sale - .04, -.13), e(s1, sale - .04, -.13), e(s1, sale - .04, -.05), e(s0, sale - .04, -.05), [(s0, 9), (s1, 9), (s1, 9.1), (s0, 9.1)], canto, ENLUCIDO, sem)
    M.quad(e(s0, 0, -.13), e(s1, 0, -.13), e(s1, sale - .04, -.13), e(s0, sale - .04, -.13), [(s0, 9), (s1, 9), (s1, 9.5), (s0, 9.5)], canto, ENLUCIDO, sem, 0, (150, 150, 200, 200))
    for s, k in ((s0, -1), (s1, 1)):
        T = [e(s, 0, -.13), e(s, sale, -.13), e(s, sale, 0), e(s, 0, cae)]
        M.quad(*(T if k > 0 else T[::-1]), [(0, 9), (.5, 9), (.5, 9.1), (0, 9.4)], canto, ENLUCIDO, sem, n=(u[0] * k, u[1] * k, 0.))


def pergola(M, p, u, n, z, x, w, alto, sale, col, tela, sem):
    """La estructura blanca de delante del porche: dos pies, sus vigas y, a veces, la lona estirada."""
    o = (p[0], p[1], z)
    for a in (x, x + w - .07):
        prisma(M, o, u, n, a, a + .07, -sale, -sale + .07, z, z + alto, col, HIERRO, sem, "fbd")
        prisma(M, o, u, n, a + .01, a + .06, -sale, 0, z + alto - .09, z + alto, col, HIERRO, sem, "dt")
    prisma(M, o, u, n, x, x + w, -sale, -sale + .07, z + alto - .11, z + alto, col, HIERRO, sem, "fbt")
    k = max(1, int(round(w / 1.3)))
    for i in range(1, k):
        a = x + w * i / k
        prisma(M, o, u, n, a - .02, a + .02, -sale, 0, z + alto - .07, z + alto - .01, col, HIERRO, sem, "dt")
    if tela:
        c0, c1 = tela
        e = lambda s_, d_: (p[0] + u[0] * s_ + n[0] * d_, p[1] + u[1] * s_ + n[1] * d_, z + alto + .015)
        q, t = [e(x, sale), e(x + w, sale), e(x + w, .02), e(x, .02)], [(x, 0), (x + w, 0), (x + w, 2), (x, 2)]
        ex = 15 if c1 else 0
        M.quad(*q, t, c0, TELA, sem, ex)
        q = [(a[0], a[1], a[2] - .01) for a in q]
        M.quad(q[1], q[0], q[3], q[2], [t[1], t[0], t[3], t[2]], tono(c0, .72), TELA, sem, ex, (190,) * 4)


def cuelga(M, Q, p, u, n, W, z, z1, plantas, h, hu, casa, clave, lado, sem):
    """Toldos, tejadillo entre pisos, pergola, contraventanas y aparatos de aire de una cara que da a la calle."""
    tr, r = casa["tr"], Azar("cuelga " + clave)
    frente = lado["cara"] == "frente"
    for q in hu:
        if q[4] == "ventana" and tr.get("contraventana") and (frente or q[1] - q[0] > .9):
            w, c = (q[1] - q[0]) / 2, rgb(tr["contraventana"])
            for a in (q[0] - w - .03, q[1] + .03):
                if a > .04 and a + w < W - .04 and not any(k is not q and k[0] < a + w and k[1] > a and k[2] < q[3] and k[3] > q[2] for k in hu):
                    prisma(M, (p[0], p[1], z), u, n, a, a + w, -.05, -.005, z + q[2] - .02, z + q[3] + .02, c, PERSIANA, sem, "fd")
    if not frente:
        k = [q for q in hu if q[2] > 1.9]
        if casa["aires"] and W > 3 and r() < .5:
            casa["aires"] -= 1
            aire(M, p, u, n, r(.8, W - .8), z + (2.45 if plantas < 2 or not k else h + 2.35), sem)
        return
    bajos, altos = [q for q in hu if q[2] < 1.6 and q[4] != "puerta"], [q for q in hu if q[2] > h * .8 and q[4] in ("terraza", "balcon", "corredera", "galeria")]
    pi = [q for q in bajos if q[4] == "porche"]
    if tr.get("tejadillo") and plantas > 1 and lado["desde"] == 0:
        y = h - .10
        tapan = [(q[0], q[1]) for q in hu if q[2] < y + .3 and q[3] > y - .15]
        tapan += [(q[0] - .45, q[1] + .45) for q in hu if q[4] == "balcon"]
        for a, b in libres(0., W, tapan, .03):
            if b - a > .8:
                tejadillo_corrido(M, p, u, n, a, b, z + y, rgb(tr["tejadillo"]), casa["petos"], sem)
    con = None
    if tr.get("pergola") and pi and lado.get("retiro", 9) > 3.4:
        q = pi[0]
        con = tuple(rgb(c) if c else None for c in (list(tr["toldo"]) + [None])[:2]) if tr.get("toldo") and tr["toldo"][0] else None
        pergola(M, p, u, n, z, q[0] - .05, q[1] - q[0] + .1, min(2.55, h - .12), min(2.6, lado["retiro"] - 1.), rgb(tr["pergola"]), con, sem)
    if tr.get("toldo") and tr["toldo"][0] and not con:
        c0, c1 = rgb(tr["toldo"][0]), (tr["toldo"] + [None])[1]
        for q in pi or sorted(bajos, key=lambda q: q[0] - q[1])[:1]:
            y = q[3] + (.05 if q[4] == "porche" else .3)
            y = min(y, (z1 - z) - .06)
            toldo(M, p, u, n, q[0] - (.0 if q[4] == "porche" else .25), q[1] - q[0] + (.0 if q[4] == "porche" else .5), z + y, c0, c1, sem, r() < .5, min(1.7, max(.9, lado.get("retiro", 4) - 1.6)))
    if tr.get("toldo_alto") and tr["toldo_alto"][0]:
        c0, c1 = rgb(tr["toldo_alto"][0]), (tr["toldo_alto"] + [None])[1]
        for q in altos or sorted([q for q in hu if q[2] > h * .8], key=lambda q: q[0] - q[1])[:1]:
            toldo(M, p, u, n, q[0], q[1] - q[0], z + min(q[3] + .06, z1 - z - .04), c0, c1, sem, r() < .55, 1.2)
    while casa["aires"] > 0:
        casa["aires"] -= 1
        y = 2.5 if plantas < 2 else r.uno([h + 2.3, h + .5, 2.5])
        libre = [a for a in np.arange(.55, W - .5, .2) if all(a + .5 < q[0] or a - .5 > q[1] or q[3] < y - .35 or q[2] > y + .35 for q in hu)]
        if libre and y + .3 < z1 - z:
            aire(M, p, u, n, float(r.uno(libre)), z + y, sem)


def balaustrada(M, Q, p, u, n, W, z, que, col, hierro, sem):
    """La baranda que remata una azotea baja."""
    peto(M, Q, p, u, n, z, 0., W, .02, que, col, hierro, sem, .82)
