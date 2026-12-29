# -*- coding: utf-8 -*-
"""Las casas del barrio: paredes con sus huecos, relieve, tejados y bloques. Entra por edificios(M, F, Q, Z, t), que llama haz_teselas.py.

M = lo de cerca, F = lo mismo en dos trazos para verlo de lejos, Q = lo calado (rejas, celosias). Todo sale de piezas.py.
"""
import json
import math
import os
import types

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

import fachadas
import moldes
import torres
try:
    import sitios
except ImportError:
    sitios = None
from piezas import *  # noqa: F401,F403
from piezas import AQUI, DATOS, SALE  # noqa: F401

# ---------------------------------------------------------------- casas
def pared(M, p, q, z0, z1, huecos, col, mat, sem, zoc=None, ao0=200, ex=0, ao1=255):
    """Un trozo de pared de p a q (vista desde fuera, de izquierda a derecha) con sus huecos (u0, u1, v0, v1): se parte en rectangulos alrededor de ellos."""
    W = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / W, (q[1] - p[1]) / W
    en = lambda u, v: (p[0] + ux * u, p[1] + uy * u, z0 + v)
    H = z1 - z0
    U = sorted({0., W, *[h[0] for h in huecos], *[h[1] for h in huecos]})
    n = (uy, -ux, 0.)
    for a, b in zip(U[:-1], U[1:]):
        if b - a < 1e-3:
            continue
        m = (a + b) / 2
        V = sorted([(h[2], h[3]) for h in huecos if h[0] < m < h[1]])
        v = 0.
        for c, d in [*V, (H, H)]:
            if c - v > 1e-3:
                l_ = ((v, min(c, zoc[0]), zoc[1], zoc[2]), (max(v, zoc[0]), c, col, mat)) if zoc else ((v, c, col, mat),)
                if len(huecos):                                          # la sombra del pie acaba a 1,6 m en todos los trozos: si no, los de al lado de un hueco salen de otro tono
                    l_ = [t_ for e, f, k, mm in l_ for t_ in (((e, 1.6, k, mm), (1.6, f, k, mm)) if e < 1.55 and f > 1.65 else ((e, f, k, mm),))]
                for e, f, k, mm in l_:
                    if f - e > 1e-3:
                        s = lambda w: int(ao0 + (ao1 - ao0) * min(1., w / 1.6))
                        M.quad(en(a, e), en(b, e), en(b, f), en(a, f), [(a, e), (b, e), (b, f), (a, f)], k, mm, sem, ex if mm == mat else 0, (s(e), s(e), s(f), s(f)), n)
            v = d


def hueco(M, Q, p, u, n, z, h, tipo, r, casa, sem, x=None):
    """Lo que hay dentro de un hueco: jambas, marco, cristal y persiana; puerta; o porton. p = esquina de abajo a la izquierda de la pared; u, n = a lo largo y hacia fuera."""
    if tipo == "logia":
        return logia(M, Q, p, u, n, z, h, r, casa, sem)
    if tipo == "tendedero":
        return tendedero(M, Q, p, u, n, z, h, r, casa, sem)
    if tipo == "esquina":
        return peto_de_terraza(M, Q, p, u, n, z, h, casa, sem)
    if tipo in fachadas.HACE:
        return fachadas.HACE[tipo](M, Q, p, u, n, z, h, r, casa, sem, x or {})
    if tipo == "balcon" and not casa.get("bloque"):
        return fachadas.balcon(M, Q, p, u, n, z, h, r, casa, sem, x or {})
    u0, u1, v0, v1 = h
    fondo, os_ = .20 if tipo != "porton" else .14, casa.get("sombra", 1.)      # sombra: dentro de un porche todo va mas oscuro
    en = lambda a, b, d: (p[0] + u[0] * a - n[0] * d, p[1] + u[1] * a - n[1] * d, z + b)
    W, H = u1 - u0, v1 - v0
    c, ja = casa["pared"], (225, 225, 150, 150)
    M.quad(en(u0, v0, 0), en(u0, v0, fondo), en(u0, v1, fondo), en(u0, v1, 0), [(0, v0), (fondo, v0), (fondo, v1), (0, v1)], c, ENLUCIDO, sem, 0, (ja[0], ja[2], ja[2], ja[0]))
    M.quad(en(u1, v0, fondo), en(u1, v0, 0), en(u1, v1, 0), en(u1, v1, fondo), [(0, v0), (fondo, v0), (fondo, v1), (0, v1)], c, ENLUCIDO, sem, 0, (ja[2], ja[0], ja[0], ja[2]))
    M.quad(en(u0, v1, fondo), en(u1, v1, fondo), en(u1, v1, 0), en(u0, v1, 0), [(u0, 0), (u1, 0), (u1, fondo), (u0, fondo)], tono(c, .8), ENLUCIDO, sem, 0, (150, 150, 200, 200))
    M.quad(en(u0, v0, 0), en(u1, v0, 0), en(u1, v0, fondo), en(u0, v0, fondo), [(u0, 0), (u1, 0), (u1, fondo), (u0, fondo)], (176, 172, 163), HORMIGON, sem)
    plano = lambda a, b, d, e, prof, col, mat, ex=0: M.quad(en(a, b, prof), en(d, b, prof), en(d, e, prof), en(a, e, prof), [(a - u0, b - v0), (d - u0, b - v0), (d - u0, e - v0), (a - u0, e - v0)], col, mat, sem, ex, (int(255 * os_),) * 4)
    if casa.get("recerco") and tipo != "porton":                          # la franja pintada alrededor del hueco, muy de aqui
        g, rc = casa["recerco_ancho"], casa["recerco"]
        b0 = v0 - g if tipo == "ventana" else v0
        for a0, a1, z0_, z1_ in ((u0 - g, u0, b0, v1 + g), (u1, u1 + g, b0, v1 + g), (u0, u1, v1, v1 + g)) + (((u0, u1, b0, v0),) if tipo == "ventana" else ()):
            plano(a0, z0_, a1, z1_, -.012, rc, ENLUCIDO)                  # pintado: sin canto, que desde el coche no se ve
    if tipo == "porton":
        plano(u0, v0, u1, v1, fondo, casa["porton"], PERSIANA, 1)
        return
    if tipo == "puerta":
        plano(u0, v0, u1, v1, fondo, casa["marco"], LISO)
        plano(u0 + .06, v0 + .02, u1 - .06, v1 - .06, fondo - .02, casa["puerta"], MADERA)
        return
    m = .055
    plano(u0, v0, u1, v1, fondo, casa["marco"], LISO)
    baja = casa["persianas"](r)
    corte = v1 - m - (H - 2 * m) * baja
    hojas = 2 if W > .8 else 1
    a = (W - m * (hojas + 1)) / hojas
    for k in range(hojas):
        x = u0 + m + k * (a + m)
        if corte > v0 + m + .02:
            plano(x, v0 + m, x + a, corte, fondo + .02, (30, 34, 38), CRISTAL)
    if baja > .02:
        plano(u0 + m * .5, corte, u1 - m * .5, v1 - m * .3, fondo - .03, casa["persiana"], PERSIANA)
    # el alfeizar
    if tipo == "ventana":
        prisma(M, (p[0], p[1], z), u, n, u0 - .06, u1 + .06, -.075, .10, z + v0 - .045, z + v0 + .006, (206, 200, 190), HORMIGON, sem, "ftd", (255, 255))
        if casa["reja"] and v0 < 2.2:                                       # rejas en la planta baja
            if casa.get("volada"):                                          # sale un palmo de la pared, con sus dos costados y sus pletinas: su sombra es lo que se ve
                s_, g_ = .15, .05
                pano(Q, (p[0], p[1], 0), u, n, u0 - g_, u1 + g_, -s_, z + v0 - .03, z + v1 + .03, casa["hierro"], REJA, sem)
                for a_ in (u0 - g_, u1 + g_):
                    k0 = en(a_, v0, 0)
                    pano(Q, (k0[0], k0[1], 0), n, (-n[1], n[0]), 0, s_, 0, z + v0 - .03, z + v1 + .03, casa["hierro"], REJA, sem)
                for y_ in (v0 - .035, v1 + .015):
                    prisma(M, (p[0], p[1], z), u, n, u0 - g_ - .012, u1 + g_ + .012, -s_ - .012, 0, z + y_, z + y_ + .02, casa["hierro"], HIERRO, sem, "ft")
            else:
                pano(Q, (p[0], p[1], 0), u, n, u0, u1, -.03, z + v0, z + v1, casa["hierro"], REJA, sem)      # dibujada, no a barras sueltas: de lejos no tiembla
    if tipo == "balcon":
        bl = casa.get("bloque")
        ho, la = (.55, .75) if bl else (.40, .35)                          # medio fondo y lo que sobra a cada lado
        q = en((u0 + u1) / 2, v0 - .07, -ho)
        M.caja(q, (u[0] * (W / 2 + la), u[1] * (W / 2 + la), 0), (0, 0, .07), (n[0] * ho, n[1] * ho, 0), tono(c, .97), ENLUCIDO, sem)
        w, fo = W / 2 + la - .03, 2 * ho - .03
        if bl and bl["peto"]:
            m_, cp = (u0 + u1) / 2, bl.get("color_peto") or casa["imposta"] or c
            for a0, a1, d0, d1 in ((m_ - w, m_ + w, -fo, -fo + .10), (m_ - w, m_ - w + .10, -fo + .10, 0), (m_ + w - .10, m_ + w, -fo + .10, 0)):
                prisma(M, (p[0], p[1], z), u, n, a0, a1, d0, d1, z + v0, z + v0 + .95, cp, ENLUCIDO, sem, "fbdt", (225, 255))
            return
        for (a0, d0, a1, d1) in ((-w, -fo, w, -fo), (-w, 0, -w, -fo), (w, -fo, w, 0)):
            k0, k1 = en((u0 + u1) / 2 + a0, v0 + .98, d0), en((u0 + u1) / 2 + a1, v0 + .98, d1)
            lar = math.hypot(k1[0] - k0[0], k1[1] - k0[1])
            e = ((k1[0] - k0[0]) / lar, (k1[1] - k0[1]) / lar)
            M.caja(((k0[0] + k1[0]) / 2, (k0[1] + k1[1]) / 2, k0[2]), (e[0] * lar / 2, e[1] * lar / 2, 0), (0, 0, .018), (-e[1] * .018, e[0] * .018, 0), casa["hierro"], HIERRO, sem)
            pano(Q, k0, e, (-e[1], e[0]), 0, lar, 0, k0[2] - .98, k0[2], casa["hierro"], REJA, sem, (0, 2)[sem % 2])


def peto_de_terraza(M, Q, p, u, n, z, h, casa, sem):
    """Lo de delante de una terraza: la franja blanca del forjado, el peto y el pasamanos (o la barandilla)."""
    u0, u1, v0, v1 = h
    c = casa["pared"]
    b_ = casa["bloque"]
    if b_.get("faldon"):                                                  # la franja blanca bajo cada peto, y otra encima de la ultima terraza
        for y in (v0,) + ((v1 + b_["alto_faldon"] + .06,) if h[3] > casa["bloque"].get("tope", 1e9) else ()):
            prisma(M, (p[0], p[1], z), u, n, u0 - .22 if b_.get("esquina") else u0 - .05, u1 + .05, -.05, .08, z + y - b_["alto_faldon"], z + y, b_["faldon"], ENLUCIDO, sem, "ftd", (225, 255))
    if b_["peto"]:
        al = float(b_.get("alto_peto") or min(1., (v1 - v0) * .42))
        prisma(M, (p[0], p[1], z), u, n, u0, u1, .0, .10, z + v0, z + v0 + al, b_.get("color_peto") or casa["imposta"] or c, ENLUCIDO, sem, "fbt", (225, 255))
        if b_.get("pasamanos"):
            prisma(M, (p[0], p[1], z), u, n, u0, u1, .02, .07, z + v0 + .96, z + v0 + 1.02, b_["pasamanos"], HIERRO, sem, "fbtd")
            for x in np.linspace(u0 + .05, u1 - .05, max(2, int((u1 - u0) / 1.1) + 1)):
                prisma(M, (p[0], p[1], z), u, n, x - .02, x + .02, .03, .06, z + v0 + al, z + v0 + .97, b_["pasamanos"], HIERRO, sem, "flr")
    else:
        pano(Q, (p[0], p[1], 0), u, n, u0, u1, .04, z + v0, z + v0 + 1., casa["hierro"], REJA, sem, (0, 2)[sem % 2])
        prisma(M, (p[0], p[1], z), u, n, u0, u1, .02, .06, z + v0 + .98, z + v0 + 1.02, casa["hierro"], HIERRO, sem, "fbt")


def logia(M, Q, p, u, n, z, h, r, casa, sem):
    """La terraza metida en la fachada de un bloque: suelo, techo y costados a la sombra, la puerta de cristal al fondo y el peto delante."""
    u0, u1, v0, v1 = h
    fo, c = casa["bloque"].get("fondo", 1.2), casa["pared"]
    en = lambda a, b, d: (p[0] + u[0] * a - n[0] * d, p[1] + u[1] * a - n[1] * d, z + b)
    if casa["bloque"].get("esq_ini") and u0 < .3:                         # abierta tambien por la otra cara: solo queda el pilar de la esquina
        M.caja(en(.11, (v0 + v1) / 2, .11), (u[0] * .11, u[1] * .11, 0), (n[0] * .11, n[1] * .11, 0), (0, 0, (v1 - v0) / 2), c, ENLUCIDO, sem, (4, 5))
        peto_de_terraza(M, Q, p, u, n, z, h, casa, sem)
        u0 = .02
    else:
        M.quad(en(u0, v0, 0), en(u0, v0, fo), en(u0, v1, fo), en(u0, v1, 0), [(0, v0), (fo, v0), (fo, v1), (0, v1)], c, ENLUCIDO, sem, 0, (225, 140, 130, 215))
        peto_de_terraza(M, Q, p, u, n, z, h, casa, sem)
    M.quad(en(u1, v0, fo), en(u1, v0, 0), en(u1, v1, 0), en(u1, v1, fo), [(0, v0), (fo, v0), (fo, v1), (0, v1)], c, ENLUCIDO, sem, 0, (140, 225, 215, 130))
    M.quad(en(u0, v1, fo), en(u1, v1, fo), en(u1, v1, 0), en(u0, v1, 0), [(u0, 0), (u1, 0), (u1, fo), (u0, fo)], c, ENLUCIDO, sem, 0, (120, 120, 190, 190))
    M.quad(en(u0, v0, 0), en(u1, v0, 0), en(u1, v0, fo), en(u0, v0, fo), [(u0, 0), (u1, 0), (u1, fo), (u0, fo)], (172, 140, 118), HORMIGON, sem, 0, (225, 225, 160, 160))
    M.quad(en(u0, v0, fo), en(u1, v0, fo), en(u1, v1, fo), en(u0, v1, fo), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], c, ENLUCIDO, sem, 0, (150, 150, 130, 130))
    a, b = u0 + .25, min(u1 - .25, u0 + .25 + 2.0)                         # la puerta corredera
    plano = lambda x0, y0, x1, y1, d, col, mat: M.quad(en(x0, y0, d), en(x1, y0, d), en(x1, y1, d), en(x0, y1, d), [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col, mat, sem)
    plano(a, v0 + .02, b, v0 + 2.12, fo - .02, casa["marco"], LISO)
    baja = casa["persianas"](r)
    y = v0 + 2.06 - 2.0 * baja
    if y > v0 + .15:
        for x0, x1 in ((a + .05, (a + b) / 2 - .03), ((a + b) / 2 + .03, b - .05)):
            plano(x0, v0 + .08, x1, y, fo - .035, (30, 34, 38), CRISTAL)
    if baja > .02:
        plano(a + .03, y, b - .03, v0 + 2.08, fo - .045, casa["persiana"], PERSIANA)


def huecos_de_bloque(W, plantas, h, tipo, r, casa):
    """La cara de un bloque: columnas de terrazas, ventanas y tendederos que se repiten en todos los pisos, y abajo portal y locales (o nada, si la planta baja va abierta)."""
    b, s = casa["bloque"], []
    v, te, ce = b.get("ventanas") or {}, b.get("tendederos"), b.get("celosias")
    va, vh = float(v.get("ancho") or 1.2), float(v.get("alto") or 1.2)
    ta, cada = float(b.get("ancho") or 3.), float(b.get("cada") or 6.2)
    pilar = b.get("hb")
    if W < 3.4 or tipo != "calle" and W < 7:                              # un costado: una fila de ventanas pequenas, o nada
        n = int(W // 3.4)
        return [((k + .5) * W / n - .45, (k + .5) * W / n + .45, f * h + 1.05, f * h + 2.05, "ventana") for k in range(n) for f in range(plantas) if f or tipo != "calle" and not pilar]
    n = max(1, int(round(W / cada)))
    paso = W / n
    piezas = [("logia" if b.get("metidas") else "balcon", ta if b.get("metidas") else 1.6), ("ventana", va)]
    if te:
        piezas += [("tendedero", float(te.get("ancho") or 3.)), ("ventana", va)]
    elif ce:
        piezas += [("celosia", float(ce.get("ancho") or 4.)), ("ventana", va)]
    while len(piezas) > 1 and sum(q[1] for q in piezas) + .45 * (len(piezas) + 1) > paso:
        piezas.pop()
    if sum(q[1] for q in piezas) + .5 > paso:
        piezas = [("ventana", min(va, paso - .8))]
    while sum(q[1] for q in piezas) + va + 1.3 * (len(piezas) + 2) < paso:      # sobra pared: otra ventana
        piezas.append(("ventana", va))
    esq, fo = b.get("esquina") and b.get("metidas"), b.get("fondo", 1.2)
    junto, fin = esq and b.get("esq_ini") and piezas[0][0] == "logia", esq and b.get("esq_fin")      # la terraza, en la misma esquina
    if esq and not junto and piezas[0][0] == "logia" and len(piezas) > 1:
        piezas = piezas[1:]
    W0 = W
    if fin:                                                              # el ultimo trozo es la otra cara de la terraza de al lado
        W -= fo + .35
        paso = W / n
    for k in range(n):
        libre = paso - sum(q[1] for q in piezas) - (.22 if junto else 0)
        g = libre / (len(piezas) + (0 if junto else 1))
        x, l = k * paso + (.22 if junto else g), []
        for que, w in piezas:
            l.append((que, x, x + w))
            x += w + g
        for f in range(plantas):
            y = f * h
            if f == 0 and pilar:
                continue
            if f == 0 and tipo == "calle":
                m = max(l, key=lambda q: q[2] - q[1])
                a_, b_ = min(q[1] for q in l), max(q[2] for q in l)
                if k == n // 2:
                    s.append(((m[1] + m[2]) / 2 - .8, (m[1] + m[2]) / 2 + .8, .02, 2.5, "puerta"))
                else:
                    s.append((a_, min(b_, a_ + 4.5), .25, min(h - .35, 2.75), "ventana"))
                continue
            for que, x0, x1 in l:
                if que == "logia" and f > 0:
                    s.append((x0, x1, y + .04, y + min(2.45, h - .28), "logia"))
                elif que == "balcon" and f > 0:
                    s.append((x0, x1, y + .06, y + 2.16, "balcon"))
                elif que == "tendedero":
                    t_ = float(te.get("alto_panel") or 1.) + float(te.get("alto_celosia") or 1.4)
                    s.append((x0, x1, y + .12, y + min(h - .2, .12 + t_), "tendedero"))
                elif que == "celosia":
                    s.append((x0, x1, y + 1., y + 1. + float(ce.get("alto") or 1.2), "tendedero"))
                else:
                    m = (x0 + x1) / 2
                    w = min(x1 - x0, va) / 2
                    s.append((m - w, m + w, y + 1., y + 1. + vh, "ventana"))
    if fin:
        s += [(W0 - .22 - fo, W0 - .22, f * h + .04, f * h + min(2.45, h - .28), "esquina") for f in range(1, plantas)]
    return [q for q in s if q[3] < plantas * h - .1]


def tendedero(M, Q, p, u, n, z, h, r, casa, sem):
    """El tendedero de cada piso: un hueco a la sombra tapado con su panel liso arriba y su celosia de cuadritos debajo."""
    u0, u1, v0, v1 = h
    t = casa["bloque"].get("tendederos") or {}
    ce = casa["bloque"].get("celosias") or {}
    en = lambda a, b, d: (p[0] + u[0] * a - n[0] * d, p[1] + u[1] * a - n[1] * d, z + b)
    fo, osc = .45, tono(casa["pared"], .62)
    M.quad(en(u0, v0, fo), en(u1, v0, fo), en(u1, v1, fo), en(u0, v1, fo), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], osc, ENLUCIDO, sem, 0, (110, 110, 90, 90))
    for a, k in ((u0, 1), (u1, -1)):
        e = [en(a, v0, 0), en(a, v0, fo), en(a, v1, fo), en(a, v1, 0)]
        M.quad(*(e if k > 0 else [e[1], e[0], e[3], e[2]]), [(0, v0), (fo, v0), (fo, v1), (0, v1)], casa["pared"], ENLUCIDO, sem, 0, (200, 130, 130, 200))
    M.quad(en(u0, v1, fo), en(u1, v1, fo), en(u1, v1, 0), en(u0, v1, 0), [(u0, 0), (u1, 0), (u1, fo), (u0, fo)], casa["pared"], ENLUCIDO, sem, 0, (110, 110, 190, 190))
    M.quad(en(u0, v0, 0), en(u1, v0, 0), en(u1, v0, fo), en(u0, v0, fo), [(u0, 0), (u1, 0), (u1, fo), (u0, fo)], casa["pared"], ENLUCIDO, sem, 0, (225, 225, 150, 150))
    corte = v1 - (float(t.get("alto_panel") or 1.) if t else 0.)
    if t:
        prisma(M, (p[0], p[1], z), u, n, u0, u1, -.03, .05, z + corte, z + v1, rgb(t.get("panel") or "#efece4"), ENLUCIDO, sem, "fbdlr", (225, 255))
    col = rgb((t or ce).get("celosia") or ce.get("color") or "#d9d5cb")
    pano(Q, (p[0], p[1], 0), u, n, u0, u1, .03, z + v0, z + corte, col, CELOSIA, sem)


def bajo_abierto(M, F, g, hb, zs, zt, casa, sem):
    """Los bajos de un bloque sin cerrar: pilares en el borde, el techo visto desde la calle y, metido hacia dentro, el portal."""
    b = casa["bloque"].get("bajo") or {}
    col = rgb(b.get("color") or "#b99b78")
    techo_ = shapely.get_parts(shapely.constrained_delaunay_triangles(g))
    q = shapely.get_coordinates(techo_).reshape(-1, 4, 2)[:, :3]
    a = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])
    q[a > 0] = q[a > 0][:, ::-1]                                          # mira hacia abajo
    v, i = np.unique(q.reshape(-1, 2), axis=0, return_inverse=True)
    M.tris(np.c_[v, np.full(len(v), zs + hb)].tolist(), i.reshape(-1, 3).tolist(), (0., 0., -1.), v.tolist(), (232, 228, 218), ENLUCIDO, sem, 0, 150)
    for d in shapely.get_parts(g.buffer(-2.4, join_style="mitre").buffer(0)):
        if d.geom_type != "Polygon" or d.area < 6:
            continue
        c = np.array(shapely.orient_polygons(d).exterior.coords)
        for k in range(len(c) - 1):
            W = math.hypot(*(c[k + 1] - c[k]))
            if W > .1:
                u = (c[k + 1] - c[k]) / W
                n = (u[1], -u[0])
                hu = [(W / 2 - .9, W / 2 + .9, .02, 2.4)] if W > 5 else []
                pared(M, c[k], c[k + 1], zt - .3, zs + hb, [(x[0], x[1], x[2] + zs - zt + .3, x[3] + zs - zt + .3) for x in hu], col, casa["obra"] if casa["obra"] == LADRILLO else ENLUCIDO, sem, None, 150)
                for x in hu:                                             # el portal: cristal oscuro con su marco
                    e = lambda s_, y_, d_: (c[k][0] + u[0] * s_ - n[0] * d_, c[k][1] + u[1] * s_ - n[1] * d_, zs + y_)
                    M.quad(e(x[0], x[2], .1), e(x[1], x[2], .1), e(x[1], x[3], .1), e(x[0], x[3], .1), [(0, 0), (1.8, 0), (1.8, 2.4), (0, 2.4)], (60, 58, 54), LISO, sem)
                    for a_, b_ in ((x[0] + .07, (x[0] + x[1]) / 2 - .03), ((x[0] + x[1]) / 2 + .03, x[1] - .07)):
                        M.quad(e(a_, .1, .07), e(b_, .1, .07), e(b_, x[3] - .07, .07), e(a_, x[3] - .07, .07), [(0, 0), (.8, 0), (.8, 2.2), (0, 2.2)], (30, 34, 38), CRISTAL, sem)
    dentro = g.buffer(-.30, join_style="mitre")
    for d in shapely.get_parts(dentro):
        if d.geom_type != "Polygon":
            continue
        c = np.array(shapely.orient_polygons(d).exterior.coords)
        for k in range(len(c) - 1):
            W = math.hypot(*(c[k + 1] - c[k]))
            u = (c[k + 1] - c[k]) / max(W, 1e-6)
            m = max(1, int(round(W / 4.6)))
            for x in range(m):
                y = c[k] + u * (W * x / m)
                M.caja((y[0], y[1], (zt - .3 + zs + hb) / 2), (u[0] * .22, u[1] * .22, 0), (u[1] * .22, -u[0] * .22, 0), (0, 0, (zs + hb - zt + .3) / 2), col, casa["obra"] if casa["obra"] == LADRILLO else ENLUCIDO, sem, (4, 5))


def reparte_huecos(W, plantas, h, tipo, r, casa):
    """Donde van ventanas, puertas y balcones en una pared de W metros. (u0, u1, v0, v1, que)."""
    s = []
    if tipo == "medianera" or W < 1.6:
        return s
    if casa.get("bloque") and plantas > 2:
        return huecos_de_bloque(W, plantas, h, tipo, r, casa)
    calle = tipo == "calle"
    nb = max(1, int(round(W / (3.1 if calle else 4.6))))
    paso = W / nb
    puerta = r.r.integers(nb) if calle else -1
    porton = -1
    if calle and nb >= 2 and paso > 2.7 and r() < casa["garaje"]:
        porton = (puerta + 1) % nb
    for f in range(plantas):
        b = f * h
        for k in range(nb):
            c = (k + .5) * paso
            if f == 0 and k == puerta:
                s.append((c - .48, c + .48, .02, 2.16, "puerta"))
            elif f == 0 and k == porton:
                a = min(1.35, paso / 2 - .2)
                s.append((c - a, c + a, .02, 2.35, "porton"))
            elif f > 0 and calle and casa["balcones"] and (k % 2 == casa["par"] or nb == 1):
                s.append((c - .62, c + .62, b + .06, b + 2.16, "balcon"))
            else:
                a, alto = (min(.65, paso / 2 - .3), 1.2) if calle else (min(.45, paso / 2 - .3), .95)
                if a > .22 and (calle or r() < .75):
                    s.append((c - a, c + a, b + 1.0, b + 1.0 + alto, "ventana"))
    return [q for q in s if q[3] < plantas * h - .12]


def teja_de(m, r):
    """La teja de zona.json que mas se parece a lo que se ve en la foto aerea, y un poco de la foto."""
    l = [rgb(q["color"]) for q in zona().get("tejas") or [] if q.get("color")]
    x = np.array(m, float)
    v = x.mean() + (x - x.mean()) * 1.7
    if not l:
        return tuple(int(max(0, min(255, q * .86))) for q in v)
    c = np.array(l, float)
    f = lambda q: np.stack([(q[..., 0] - q[..., 1]) / q.sum(-1), (q[..., 1] - q[..., 2]) / q.sum(-1), q.sum(-1) / 9000], -1)
    k = c[int(np.argmin(((f(c) - f(v)) ** 2).sum(-1)))]
    o = k * .8 + v * (k.mean() / max(1., v.mean())) * .2
    return tuple(int(max(0, min(255, q * r(.94, 1.06)))) for q in o)


RECERCOS = [("#d8a64c", 3.), ("#cf9a62", 1.6), ("#b5654a", 1.3), ("#e6cf9f", 1.6), ("#8fa9bd", .5), ("#f1efe9", 1.2)]


def relieve(M, p, u, n, W, z, z1, pretil, hu, casa, clave, tipo, plantas, h, teja, sem):
    """Lo que le quita a una pared la cara de caja: el remate que vuela, la banda entre pisos, el zocalo con su grueso, la bajante y el cable de la luz. Todo da sombra."""
    r, o, c = Azar("relieve " + clave), (p[0], p[1], z), casa["pared"]
    if not teja and pretil > 0:                                           # el remate del pretil sale seis centimetros
        prisma(M, o, u, n, -.055, W + .055, -.06, .20, z1 + pretil, z1 + pretil + .06, casa["petos"], HORMIGON, sem, "fbdt", (225, 255))
    g = casa["recerco_ancho"] if casa.get("recerco") else 0.
    if plantas > 1 and casa["imposta"] is not None:
        for f in range(1, plantas):
            y = f * h - .09
            for a, b in libres(0., W, [x for x in hu if x[2] - .12 < y + .17 and x[3] + g > y - .02], .02 + g):
                prisma(M, o, u, n, a, b, -.04, 0, z + y, z + y + .17, casa["imposta"], ENLUCIDO, sem, "ftd", (235, 255))
    if casa["zocalo"]:
        zh, col, mat = casa["zocalo"]
        for a, b in libres(0., W, [x for x in hu if x[2] < zh + .04], g):
            prisma(M, o, u, n, a, b, -.028, 0, z - .35, z + zh, col, mat, sem, "ftd", (205, 245))
    if W > 3.2 and tipo in ("calle", "patio") and r() < (.62 if teja or plantas > 2 else .38):
        x = .20 if r() < .5 else W - .20
        if not any(q[0] - .16 - g < x < q[1] + .16 + g for q in hu):
            prisma(M, o, u, n, x - .042, x + .042, -.105, -.022, z + .12, z1 - .04, rgb(casa["bajante"]), LISO, sem, "fd")
    if tipo == "calle" and W > 2.5 and casa["cable"]:
        y = (h if plantas > 1 else z1 - z) - .30
        for a, b in libres(-.02, W + .02, [q for q in hu if q[2] - .02 < y + .03 and q[3] + g > y - .02], .03):
            prisma(M, o, u, n, a, b, -.045, -.018, z + y, z + y + .028, (34, 34, 36), LISO, sem, "ft")


def casa_de(e, ficha):
    r = Azar(e["id"])
    f = ficha or {}
    p = rgb(f.get("color_pared") or e.get("color_pared")) if f.get("color_pared") or e.get("color_pared") else segun(r, "paredes", PAREDES)
    baja = r(.1, .9)
    cu = f.get("cubierta") or {}
    q = Azar(e["id"] + "recerco")
    rec = None
    if f.get("recerco") or not f and q() < .34:
        t_ = q() * sum(w for _, w in RECERCOS)
        for h_, w in RECERCOS:
            t_ -= w
            if t_ <= 0:
                break
        rec = rgb(f.get("recerco") or h_)
        if max(abs(a - b) for a, b in zip(rec, p)) < 26:                  # del mismo color que la pared no se ve
            rec = None
    tapa = rec if rec and q() < .75 else None                             # y a menudo del mismo color van los cantos del tejado
    if f.get("pared_verde"):
        p = rgb(f["pared_verde"].get("color") or "#6f5f50")
    q2 = Azar(e["id"] + "relieve")                                        # aparte, para no cambiar lo que ya habia tocado en suerte
    pisos = max([int(k.get("plantas") or 1) for k in e["partes"]] or [1])
    imposta = None
    if not f and (pisos > 2 or q2() < .5):                                # la banda entre pisos, del color del recerco o algo mas clara que la pared
        imposta = rec if rec and q2() < .7 else tono(p, 1.07 if sum(p) < 660 else .93)
    b = f.get("bloque") or {}
    bloque = dict(toldo=q2.uno([("#2f6f52", None), ("#c9973f", "#f1efe9"), ("#2f6f52", "#f1efe9"), ("#3b66a6", "#f1efe9"), ("#d8cdb8", None)]), peto=q2() < .5, metidas=q2() < .5, parte=.42) if not f and pisos > 2 else None
    if b:                                                                 # un bloque visto (barrio-miradas)
        te, to = b.get("terrazas") or {}, b.get("toldos") or {}
        p = rgb(b.get("pared") or f.get("color_pared") or "#efe8da")
        imposta = rgb(b["bandas"]) if b.get("bandas") else None
        bloque = dict(toldo=(to.get("color") or "#2f6f52", to.get("color2")), parte=float(to.get("parte") or 0), peto=te.get("peto") != "barandilla", color_peto=rgb(te["peto"]) if str(te.get("peto", "")).startswith("#") else None, metidas=bool(te.get("metidas")), cada=te.get("cada"), ancho=te.get("ancho"), fondo=float(te.get("fondo") or 1.2), ventanas=b.get("ventanas"), bajo=b.get("bajo"), remate=b.get("remate"), tendederos=b.get("tendederos"), celosias=b.get("celosias"), esquina=te.get("esquina"), alto_peto=te.get("alto_peto"),
                      faldon=rgb(te["faldon"]) if te.get("faldon") else None, alto_faldon=float(te.get("alto_faldon") or .5), pasamanos=rgb(te["barandilla"]) if str(te.get("barandilla", "")).startswith("#") else None, hb=float(b["bajo"].get("alto") or 3.) if (b.get("bajo") or {}).get("pilotis") else None)
    k0 = pol(e["partes"][0]["poligono"]).centroid if e["partes"] else None
    tr = fachadas.traje(e, pisos, (k0.x, k0.y)) if k0 is not None else {}
    if f.get("toldos"):                                                   # los de la ficha, en el borde del porche o del balcon
        tr = {**tr, "toldo": None, "toldo_alto": None}
        for q_ in f["toldos"]:
            tr["toldo" if float(q_.get("z") or 2.5) < 3.7 else "toldo_alto"] = [q_.get("color") or "#3b66a6", q_.get("rayas")]
    de_piso = bool(b) or bloque is not None and (fachadas.vistas().get(str(e["id"])[:14]) or {}).get("que") != "casa"
    if not de_piso:
        bloque = None
        if not f.get("color_pared") and tr.get("pared"):
            p = rgb(tr["pared"])
        if tr.get("recerco") and not f.get("recerco"):
            rec = rgb(tr["recerco"])
        elif not f.get("recerco") and tr:
            rec = None
        imposta = rgb(tr["pared2"]) if tr.get("pared2") and tr.get("donde2") in ("bandas", "planta_alta") else imposta
    s_ = dict(tr=tr, de_piso=de_piso, canalon=rgb(q2.uno(["#e8e6e0", "#e8e6e0", "#cfcac0", "#8a5a3c", "#b9b4aa"])) if q2() < .7 else None, pinon=rgb(f["pinon"]["color"]) if f.get("pinon") else None, obra=HOJA if f.get("pared_verde") else de_obra(f)[0] if f.get("acabado") == "losa" else ENLUCIDO, dibujo=de_obra(f)[1] if f.get("acabado") == "losa" else 0, recerco=rec, recerco_ancho=q(.10, .17), toldo=not f and q() < .30, aire=not f and q() < .55, con_chimeneas=bool(f.get("chimeneas")), con_antenas=bool(f.get("antenas")), altos=[], imposta=imposta, bajante=q.uno(["#e8e6e0", "#d8d3c8", "#b9b4aa", "#8a5a3c", "#e8e6e0"]), cable=q() < .42 and False, volada=q() < .60, bloque=bloque, petos=rgb(f["petos"]) if f.get("petos") else tapa or (241, 239, 233), cumbrera=rgb(cu["remate"]) if cu.get("remate") else (tapa or (238, 234, 226)) if r() < .72 else None, pared=p, marco=rgb(f.get("carpinteria") or r.uno(CARPINTERIA)), puerta=rgb(r.uno(PUERTAS)), porton=rgb(r.uno(["#e9e7e1", "#8a8d8f", "#6b4a32", "#d9d2c2"])), persiana=segun(r, "persianas", ["#f0efea", "#e8e2d4", "#d8cdb8", "#7a5639", "#f0efea"]), hierro=rgb(r.uno(["#2b2d2f", "#e8e8e6", "#2b2d2f", "#4d3a2c"])),
                   reja=r() < .7, balcones=r() < .45 or bloque is not None, par=int(r.r.integers(2)), garaje=.45, persianas=lambda q: 0. if q() < .40 else min(1., max(0., baja + q(-.45, .35))), zocalo=(r(.45, 1.05), rgb(r.uno(ZOCALOS)), PIEDRA) if r() < .62 else None)
    if not de_piso:                                                       # lo que se vio en su foto, o en las de alrededor
        s_.update(suelo_porche=(168, 118, 94) if q2() < .7 else (176, 170, 160), color_peto=rgb(tr["color_peto"]) if tr.get("color_peto") else (241, 239, 233) if tr.get("peto") != "obra" else p, aires=int(tr["aires"]) if tr.get("aires") else int(q2() < .45) + int(q2() < .12), toldo=False, aire=False, alta2=rgb(tr["pared2"]) if tr.get("pared2") and tr.get("donde2") == "planta_alta" else None)
        if tr.get("reja"):
            s_["hierro"], s_["reja"] = rgb(tr["reja"]), True
        if tr.get("persiana"):
            s_["persiana"] = rgb(tr["persiana"])
        if tr.get("color_peto") and tr.get("peto") == "barrotes":
            s_["hierro"] = rgb(tr["color_peto"])
        zo = tr.get("zocalo")
        if tr:
            s_["zocalo"] = (q2(.55, 1.), rgb(zo.get("color") or "#b5b0a6"), {"azulejo": APLACADO, "piedra": MAMPUESTO, "ladrillo": LADRILLO}.get(zo.get("acabado"), ENLUCIDO)) if zo else (q2(.5, .95), rgb(q2.uno(ZOCALOS)), PIEDRA) if not tr.get("propio") and q2() < .35 else None
        if tr.get("acabado") in ("ladrillo", "piedra", "azulejo") and not f.get("acabado"):
            s_["obra"], s_["dibujo"] = {"ladrillo": LADRILLO, "piedra": MAMPUESTO, "azulejo": APLACADO}[tr["acabado"]], int(tr["acabado"] == "azulejo")
    if b:
        if b.get("material") == "ladrillo":
            s_["obra"] = LADRILLO
        if str((b.get("terrazas") or {}).get("color_barandilla", "")).startswith("#"):
            s_["hierro"] = rgb(b["terrazas"]["color_barandilla"])
        if b.get("bajo") and not b["bajo"].get("pilotis"):
            s_["zocalo"] = (float(b["bajo"].get("alto") or 3.), rgb(b["bajo"].get("color") or "#d8cdb8"), ENLUCIDO)
        if b.get("remate"):
            s_["petos"] = rgb(b["remate"])
        for a_, k in (("marco", "marco"), ("persiana", "persiana")):
            if (b.get("ventanas") or {}).get(k):
                s_[a_] = rgb(b["ventanas"][k])
    return r, s_


HUECOS = {"ventana": "ventana", "puerta": "puerta", "puerta_balcon": "balcon", "balcon": "balcon", "porton": "porton", "cochera": "porton", "garaje": "porton", "ventanal": "ventana", "puerta_cristal": "ventana", "buhardilla": "ventana"}


def huecos_vistos(ficha, p, q, techo):
    """Los huecos medidos en la foto que caen en la pared p-q. None = de esta pared no se sabe nada (se inventan); [] = se vio y no tiene."""
    fc = (ficha or {}).get("fachada_calle") or {}
    l = fc.get("huecos") or []
    if not l:
        return None
    W = math.hypot(*(q - p))
    u = (q - p) / W
    n = np.array([u[1], -u[0]])
    s = []
    for h in l:
        if not h.get("sitio"):
            continue
        d = np.array(h["sitio"], float) - p
        x, w = float(d @ u), float(h.get("ancho") or 1.) / 2
        if abs(float(d @ n)) > 1.3 or x < w * .4 or x > W - w * .4:
            continue
        a, b = max(.08, x - w), min(W - .08, x + w)
        z0 = max(.02, float(h.get("z") or (0 if h.get("que") in ("puerta", "porton", "cochera") else 1.)))
        if h.get("que") in ("puerta", "porton", "cochera") and z0 < 1.2:
            z0 = .02
        z1 = min(techo - .1, z0 + float(h.get("alto") or 1.2))
        if b - a > .25 and z1 - z0 > .3 and not any(a < k[1] + .06 and b > k[0] - .06 and z0 < k[3] + .06 and z1 > k[2] - .06 for k in s):
            s.append((a, b, z0, z1, HUECOS.get(h.get("tipo") or h.get("que"), "ventana"), h))
    if s:
        return s
    ln = fc.get("linea")
    if ln and len(l) > 1:                                                 # la misma fachada, y en este trozo no hay nada
        g = LineString(ln)
        if g.distance(shapely.Point(*((p + q) / 2))) < .6 and abs(float(u @ ((np.array(ln[-1]) - ln[0]) / g.length))) > .95:
            return []
    return None


def cara_principal(e, info, ficha):
    """Hacia donde mira la fachada: lo que diga la ficha o la pared mas larga de las que dan a la calle."""
    ln = ((ficha or {}).get("fachada_calle") or {}).get("linea")
    m = (math.dist(ln[0], ln[-1]), ln[0], ln[-1]) if ln and math.dist(ln[0], ln[-1]) > 1 else None
    if m is None:
        for (i, k), q in info.items():
            if q.get("tipo") == "calle" and k is not None and i < len(e["partes"]):
                c = e["partes"][i]["poligono"][0]
                a, b = c[k % len(c)], c[(k + 1) % len(c)]
                if m is None or math.dist(a, b) > m[0]:
                    m = (math.dist(a, b), a, b)
    return ((m[2][1] - m[1][1]) / m[0], -(m[2][0] - m[1][0]) / m[0]) if m and m[0] > .1 else None


def hondo(g, p, q, n):
    """Cuanta casa hay detras de una pared."""
    m = (p + q) / 2
    l = LineString([m - np.array(n) * .05, m - np.array(n) * 25]).intersection(g)
    l = [k for k in shapely.get_parts(l) if k.geom_type == "LineString" and k.distance(shapely.Point(m)) < .3]
    return l[0].length if l else 0.


def edificios(M, F, Q, Z, t):
    nc, foto = 0, Foto(t)
    for e in lee("edificios", t) or []:
        if sitios and sitios.sobra(e["id"]):                               # ese lo levanta barrio-sitios
            continue
        ruta = os.path.join(DATOS, "fichas", str(e["id"]) + ".json")
        ficha = json.load(open(ruta, encoding="utf-8")) if os.path.isfile(ruta) else None
        r, casa = casa_de(e, ficha)
        sem = int(r(0, 255))
        info = {(q.get("parte", 0), q.get("lado")): q for q in e.get("fachadas") or []}
        lados = {k: q.get("tipo", "patio") for k, q in info.items()}
        n0 = cara_principal(e, info, ficha)
        pisos = max([int(k.get("plantas") or 1) for k in e["partes"]] or [1])
        if casa["tr"].get("propio") and casa["tr"].get("teja"):
            e = {**e, "teja_vista": casa["tr"]["teja"]}
        tapa = None
        if ficha and ficha.get("viviendas"):                              # casas hechas con su molde: lo del Catastro que caiga ahi sobra
            tapa = moldes.tapado(ficha, DATOS)
            moldes.levanta(types.SimpleNamespace(**globals()), M, F, Q, ficha, DATOS, lambda x, y: float(Z(np.array([x]), np.array([y]))[0] + Z.acera(np.array([x]), np.array([y]))[0]), e["id"], [pol(pa["poligono"]).difference(tapa.buffer(.05)) if tapa is not None else pol(pa["poligono"]) for pa in e["partes"]])
            de_verdad = moldes.alturas(ficha, DATOS)
            if de_verdad:
                e = {**e, "partes": [{**pa, "alto": de_verdad.get(round(float(pa.get("alto") or 0), 2), pa.get("alto"))} for pa in e["partes"]]}
        hecha = None
        if torres.es_mia(ficha):                                          # una torre con sus medidas: lo suyo lo levanta torres.py
            hecha = max(range(len(e["partes"])), key=lambda k: int(e["partes"][k].get("plantas") or 0))
            k = pol(e["partes"][hecha]["poligono"]).centroid
            torres.levanta(M, F, Q, e["partes"][hecha], ficha, float(Z(np.array([k.x]), np.array([k.y]))[0]) + BORDILLO, str(e["id"]))
        for i, pa in enumerate(e["partes"]):
            if i == hecha:
                continue
            g = pol(pa["poligono"])
            if tapa is not None:
                g = g.difference(tapa.buffer(.05))
            if g.is_empty or g.area < (1.5 if tapa is None else 6):
                continue
            alto, plantas = float(pa.get("alto") or 0), int(pa.get("plantas") or 0)
            if plantas <= 0 and alto <= 0:
                continue
            plantas = max(1, plantas)
            alto = alto or 3.1 * plantas
            if alto / plantas > 4.4 and not casa["de_piso"]:              # el Catastro dice una planta y el laser mide dos: mandan los metros, o queda media pared ciega
                plantas = int(round(alto / 3.))
            h = alto / plantas
            for g1 in shapely.get_parts(g):
                anillos = [np.array(shapely.get_coordinates(shapely.orient_polygons(g1).exterior))] + [np.array(q.coords) for q in shapely.orient_polygons(g1).interiors]
                suelo_z = float(Z(np.array([g1.centroid.x]), np.array([g1.centroid.y]))[0]) + BORDILLO
                z0, z1 = suelo_z - .35, suelo_z + alto
                tj = que_tejado(e, pa, i, g1, plantas, foto, ficha, r, lados, (na_ := shapely.orient_polygons(g1)))
                if tj and tj.get("planos"):                                # la pared recta llega al punto mas bajo del alero
                    z1 = max(suelo_z + 1.9, min(min(a_ * x_ + b_ * y_ + c_ for a_, b_, c_ in tj["planos"]) for x_, y_ in anillos[0]) - .01)
                    h = max(2.2, (z1 - suelo_z) / plantas)
                pretil = 0. if tj else (casa["pretil"] if "pretil" in casa else r(.35, .95))
                baranda = not tj and not casa["de_piso"] and plantas < pisos and g1.area > 7 and casa["tr"].get("peto") in ("balaustres", "barrotes", "cristal")      # la azotea baja, delante de la planta alta: es una terraza
                if baranda:
                    pretil = .12
                hb = casa["bloque"].get("hb") if casa["bloque"] and plantas > 2 and g1.area > 60 else None
                if hb:
                    zt = float(min(Z(np.array([x_ for x_, _ in anillos[0]]), np.array([y_ for _, y_ in anillos[0]]))))
                    bajo_abierto(M, F, g1, hb, suelo_z, zt, casa, sem)
                esquinas = {}
                if casa["bloque"] and casa["bloque"].get("esquina") and plantas > 2:      # en que esquinas hay terraza: una si y otra no, y solo donde la esquina sale hacia fuera
                    c = anillos[0]
                    d_ = np.diff(c, axis=0)
                    w_ = np.hypot(*d_.T)
                    for k in range(len(d_)):
                        a_, b_ = d_[k - 1], d_[k]
                        esquinas[0, k] = bool(k % 2 == 0 and w_[k] >= 5 and w_[k - 1] >= casa["bloque"]["fondo"] + 1.2 and a_[0] * b_[1] - a_[1] * b_[0] > .5 * w_[k] * w_[k - 1])
                nl = 0
                for na, c in enumerate(anillos):
                    for k in range(len(c) - 1):
                        p, q = c[k], c[k + 1]
                        W = math.hypot(*(q - p))
                        if W < .05:
                            continue
                        tipo = lados.get((i, nl), "patio") if na == 0 else "patio"
                        q_, nv = info.get((i, nl)) or {} if na == 0 else {}, len(c) - 1
                        juntas = [lados.get((i, (k + d_) % nv)) == "medianera" for d_ in (-1, 1)] if na == 0 else [False, False]
                        nl += 1
                        u = (q - p) / W
                        n = (u[1], -u[0])
                        if casa["bloque"]:
                            casa["bloque"]["tope"] = (plantas - 1) * h
                            casa["bloque"]["esq_ini"], casa["bloque"]["esq_fin"] = esquinas.get((na, k), False), esquinas.get((na, (k + 1) % (len(c) - 1)), False)
                        hu = huecos_vistos(ficha, p, q, z1 - suelo_z)
                        lado = None
                        if ficha and ficha.get("viviendas") and moldes.callada(ficha, DATOS, p, q):
                            hu = hu or []
                        elif casa["de_piso"]:
                            hu = reparte_huecos(W, plantas, h, tipo, r, casa) if hu is None else hu
                        else:
                            tap = float(q_.get("tapado") or 99) if tipo == "medianera" else 0.      # hasta donde la tapa el vecino: por encima se ve, y ahi tambien hay ventanas
                            lado = dict(tipo=tipo, cara="frente" if n0 and n[0] * n0[0] + n[1] * n0[1] > .7 else "lado", desde=0 if tipo != "medianera" else int(math.ceil((tap - .5) / h)), pegada=any(juntas), retiro=float(q_.get("retiro") or 9), prof=0.)
                            if tipo == "patio" and lado["cara"] == "frente" and i < len(e["partes"]) and not any(v_ == "calle" for k_, v_ in lados.items()):
                                lado["cara"] = "lado"
                            if lado["cara"] == "frente" and not lado["desde"] and W > 2.6:
                                lado["prof"] = hondo(g1, p, q, n)
                            mios = fachadas.huecos(W, plantas, h, lado, r, casa) if lado["desde"] < plantas else []
                            if hu:                                        # lo medido manda en su piso; los demas se componen
                                if any(x[4] == "porche" for x in mios) and sum(x[2] < h * .8 for x in hu) < 3:      # medido a traves de la tapia: un porche se veia como una ventana grande
                                    hu = [x for x in hu if x[2] >= h * .8]
                                en_ = {int(max(0., x[2]) // h) for x in hu}
                                hu = hu + [x for x in mios if int(x[2] // h) not in en_]
                            elif hu is None:
                                hu = mios
                        zoc_, clave = casa["zocalo"] if tipo != "medianera" and not hb else None, "%s %d %d" % (e["id"], i, nl)
                        if casa.get("alta2") and plantas > 1:             # la planta alta, de otro color
                            pared(M, p, q, suelo_z, suelo_z + h, [x[:4] for x in hu if x[2] < h], casa["pared"], casa["obra"], sem, zoc_, ex=casa["dibujo"])
                            pared(M, p, q, suelo_z + h, z1 + pretil, [(x[0], x[1], x[2] - h, x[3] - h) for x in hu if x[2] >= h], casa["alta2"], ENLUCIDO, sem, None, 255)
                        else:
                            pared(M, p, q, suelo_z, z1 + pretil, [x[:4] for x in hu] + ([(0., W, 0., hb)] if hb else []), casa["pared"], casa["obra"], sem, zoc_, ex=casa["dibujo"])
                        if tipo != "medianera" or not tj:
                            relieve(M, p, u, n, W, suelo_z, z1, pretil, hu, casa, clave, tipo, plantas, h, bool(tj), sem)
                        if lado and (tipo == "calle" or lado["cara"] == "frente" and lado["desde"]) and W > 1.5:
                            fachadas.cuelga(M, Q, p, u, n, W, suelo_z, z1, plantas, h, hu, casa, clave, lado, sem)
                        if baranda and (tipo != "medianera" or float(q_.get("tapado") or 99) < z1 - suelo_z + .4):
                            fachadas.balaustrada(M, Q, p, u, n, W, z1 + pretil, casa["tr"]["peto"], casa["color_peto"], casa["hierro"], sem)
                        z_ = Z(np.array([p[0], (p[0] + q[0]) / 2, q[0]]) + n[0] * .4, np.array([p[1], (p[1] + q[1]) / 2, q[1]]) + n[1] * .4)
                        zb = min(z0, float(z_.min()) - .15)
                        if not hb: M.quad((p[0], p[1], zb), (q[0], q[1], zb), (q[0], q[1], suelo_z), (p[0], p[1], suelo_z), [(0, 0), (W, 0), (W, suelo_z - zb), (0, suelo_z - zb)], casa["zocalo"][1] if casa["zocalo"] else casa["pared"], ENLUCIDO, sem, 0, (170, 170, 200, 200))
                        for x in hu:
                            v = x[5] if len(x) > 5 else {}
                            if x[4] == "puerta" and x[2] < .4 and tipo != "medianera":
                                um = (x[0] + x[1]) / 2
                                zt = float(Z(np.array([p[0] + u[0] * um + n[0] * .7]), np.array([p[1] + u[1] * um + n[1] * .7]))[0])
                                alza = suelo_z + x[2] - zt
                                if .14 < alza < 2.4:                      # escalones de obra hasta el umbral
                                    m_ = max(1, int(math.ceil(alza / .18)))
                                    for j_ in range(m_):
                                        prisma(M, (p[0], p[1], zt), u, n, x[0] - .18, x[1] + .18, -.30 * (m_ - j_), .02, zt - .2, zt + alza * (j_ + 1) / m_, (188, 182, 172), HORMIGON, sem, "fdt")
                            hueco(M, Q, p, u, n, suelo_z, x[:4], x[4], r, {**casa, **{a: rgb(v[b]) for a, b in (("marco", "color_marco"), ("persiana", "color_persiana"), ("puerta", "color"), ("porton", "color"), ("recerco", "recerco")) if v.get(b)}, **({"reja": bool(v["reja"])} if "reja" in v else {}), **({"persianas": (lambda q, b_=float(v["persiana_bajada"]): b_)} if v.get("persiana_bajada") is not None else {})}, sem, v)
                        cj = (casa["bloque"] or {}).get("ventanas") or {}
                        cj = cj.get("cajon") if plantas > 2 else None
                        if cj and hu:                                     # los cajones de ladrillo bajo las ventanas, que suben como costillas y asoman por arriba
                            vu, ac = float(cj.get("vuelo") or .35), float(cj.get("alto") or .95)
                            for x in hu:
                                if x[4] == "ventana" and x[2] > 2:
                                    prisma(M, (p[0], p[1], suelo_z), u, n, x[0] - .14, x[1] + .14, -vu, 0, suelo_z + x[2] - .05 - ac, suelo_z + x[2] - .05, casa["pared"], casa["obra"], sem, "ftd", (225, 255))
                                    prisma(M, (p[0], p[1], suelo_z), u, n, x[0] - .14, x[1] + .14, -vu, 0, suelo_z + x[2] - .06 - ac, suelo_z + x[2] - .05 - ac, tono(casa["pared"], .55), casa["obra"], sem, "f", (150, 150))
                                    if x[2] > (plantas - 1) * h:
                                        prisma(M, (p[0], p[1], suelo_z), u, n, x[0] - .14, x[1] + .14, -vu, .10, z1 + pretil - .45, z1 + pretil + .60, casa["pared"], casa["obra"], sem, "fbtd", (235, 255))
                        if casa["bloque"] and hu:                         # un bloque: toldos todos iguales, unos echados y otros no, y aparatos de aire bajo las ventanas
                            k_ = Azar("%s bloque %d %d" % (e["id"], i, nl))
                            t0, t1 = casa["bloque"]["toldo"]
                            for x in hu:
                                if x[4] in ("balcon", "logia") and x[2] > 2 and k_() < casa["bloque"]["parte"]:
                                    g_ = 0. if x[4] == "logia" else .55
                                    fachadas.toldo(M, p, u, n, x[0] - g_, x[1] - x[0] + 2 * g_, suelo_z + min(x[3] + (.02 if g_ == 0 else .30), alto - .1), rgb(t0), rgb(t1) if t1 else None, sem, k_() < .7, k_(.7, 1.15) * (.7 if g_ == 0 else 1))
                                elif x[4] == "ventana" and x[2] > 2 and k_() < .16:
                                    aire(M, p, u, n, (x[0] + x[1]) / 2, suelo_z + x[2] - .62, sem)
                        F.quad((p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1 + pretil), (p[0], p[1], z1 + pretil), [(0, 0), (W, 0), (W, alto), (0, alto)], casa["pared"], ENLUCIDO, sem, 0 if tipo == "medianera" else plantas)
                if tj:
                    tejado(M, F, g1, z1, tj, casa, r, sem, [lados.get((i, k), "patio") for k in range(len(anillos[0]) - 1)], anillos[0], [suelo_z + float((info.get((i, k)) or {}).get("tapado") or 0) for k in range(len(anillos[0]) - 1)])
                else:
                    techo(M, F, g1, z1, pretil, pa, e, casa, r, sem)
        if ficha and e["partes"]:
            k = pol(e["partes"][0]["poligono"]).centroid
            arriba(M, casa, ficha, float(Z(np.array([k.x]), np.array([k.y]))[0]) + BORDILLO, r, sem)
        nc += 1
    return nc


def que_tejado(e, pa, i, g, plantas, foto, ficha, r, lados, _):
    """None = azotea. Si no, dict(tipo, eje de la cumbrera, pendiente, color). Manda lo medido; luego la ficha; si no, la foto aerea: lo que tira a rojo es teja."""
    f = ficha or {}
    if f.get("tejado") == "plano" and f.get("de") == "calle":             # visto desde la calle: cubos sin tejado
        return None
    m, rojo = foto.color(g)
    tipo = pa.get("tejado") or "plano"
    medido = pa.get("cumbrera") is not None or tipo != "plano"
    if pa.get("laser") and pa.get("tejado") == "plano":                   # medido desde el avion: azotea
        return None
    if not medido:
        if f.get("tejado") == "plano" or plantas > 3 or g.area < 7 or g.area > 900 or (f.get("tejado") not in ("teja", "mixto") and rojo < .17):
            return None
        tipo = "dos_aguas" if g.area > 26 else "un_agua"
    elif tipo == "plano":
        return None
    c = np.array(shapely.orient_polygons(g).exterior.coords)
    d = np.diff(c, axis=0)
    w = np.hypot(*d.T)
    k = [j for j in range(len(d)) if lados.get((i, j)) == "calle"] or list(range(len(d)))
    j = max(k, key=lambda q: w[q])                                       # la cumbrera va paralela a la calle
    eje = d[j] / max(1e-6, w[j])
    sube = np.array([-eje[1], eje[0]])                                   # de la calle hacia dentro
    if pa.get("caida") is not None:
        a = math.radians(float(pa["caida"]))
        v = np.array([math.sin(a), math.cos(a)])
        eje, sube = (np.array([-v[1], v[0]]), -v) if tipo == "un_agua" else (v, np.array([-v[1], v[0]]))
    b = c @ sube
    ancho = b.max() - b.min()
    pend = .30
    if pa.get("cumbrera") is not None and ancho > .5:
        pend = min(.9, max(.05, (float(pa["cumbrera"]) - float(pa.get("alto") or 3 * plantas)) / (ancho if tipo == "un_agua" else ancho / 2)))
    elif tipo == "un_agua":
        pend = .20
    cu = f.get("cubierta") or {}
    if m is None or f.get("color_tejado") or cu.get("color"):
        col = tuple(int(q * r(.95, 1.05)) for q in rgb(cu.get("color") or f.get("color_tejado") or "#8a6a52"))
    elif e.get("teja_vista"):                                             # la de su foto de fachada
        col = tuple(int(min(255, q * r(.94, 1.06))) for q in rgb(e["teja_vista"]))
    else:                                                                # la foto aerea va lavada: algo mas de color
        col = teja_de(m, r)
    if cu.get("aguas") == "cuatro" and not medido and g.area > 26:
        tipo = "cuatro_aguas"
    if pa.get("planos"):                                                  # los faldones de verdad, en metros del mapa: altura = a x + b y + c, y manda el mas bajo
        return dict(tipo=tipo, eje=eje, sube=sube, pend=pend, col=col, franja=rgb(cu["franja"]) if cu.get("franja") else None, planos=[tuple(map(float, q)) for q in pa["planos"]])
    return dict(tipo=tipo, eje=eje, sube=sube, pend=pend, col=col, franja=rgb(cu["franja"]) if cu.get("franja") else None)


def tejado(M, F, g, muro, tj, casa, r, sem, lados, borde, tapas=None):
    """muro = hasta donde sube la pared recta. Faldones de teja con su alero, las paredes que suben hasta ellos, cumbrera, remates blancos en las medianeras, chimenea y antena."""
    eje, sube, tipo, col = tj["eje"], tj["sube"], tj["tipo"], tj["col"]
    A, B = borde @ eje, borde @ sube
    a0, a1, b0, b1 = A.min(), A.max(), B.min(), B.max()
    if tj.get("planos"):                                                  # cada faldon: (direccion cuesta arriba, resta, pendiente); altura = pend * (p . dir + resta), absoluta
        planos = []
        for a_, b_, c_ in tj["planos"]:
            w_ = max(.004, math.hypot(a_, b_))
            planos.append((np.array([a_, b_]) / w_ if math.hypot(a_, b_) > .004 else sube, c_ / w_, w_))
        base = 0.
    else:
        P_ = {"un_agua": [(sube, -b0)], "dos_aguas": [(sube, -b0), (-sube, b1)]}.get(tipo, [(sube, -b0), (-sube, b1), (eje, -a0), (-eje, a1)])
        planos, base = [(d, k, tj["pend"]) for d, k in P_], muro
    alt = lambda p: base + min(w * (float(p[0] * d[0] + p[1] * d[1]) + k) for d, k, w in planos)
    alero = .30
    # el alero sale solo por los lados libres
    tiras = []
    for k in range(len(borde) - 1):
        p, q = borde[k], borde[k + 1]
        W = math.hypot(*(q - p))
        if W < .3 or lados[k] == "medianera":
            continue
        u = (q - p) / W
        n = np.array([u[1], -u[0]])
        o = alero if abs(n @ sube) > .7 or len(planos) == 4 else .12
        tiras.append(Polygon([p - u * .02, p + n * o - u * .02, q + n * o + u * .02, q + u * .02]))
    G = unary_union([g, *[q.buffer(0) for q in tiras]]).buffer(.03, join_style="mitre").buffer(-.03, join_style="mitre")
    R_ = 200.
    x, y = g.centroid.x, g.centroid.y
    grande = box(x - R_, y - R_, x + R_, y + R_)
    for i, (d, k, pend) in enumerate(planos):
        zona, z = grande, base
        for j, (d2, k2, w2) in enumerate(planos):
            if j == i:
                continue
            # donde este plano es el mas bajo: p.(d2 w2 - d w) + k2 w2 - k w >= 0
            v, w = d2 * w2 - d * pend, k2 * w2 - k * pend
            l = np.hypot(*v)
            if l < 1e-6:
                continue
            v, w = v / l, w / l
            c0 = np.array([x, y]) - v * (float(np.array([x, y]) @ v) + w)      # junto a la casa: puesto en el origen del mapa, a mas de 500 m no llegaba y la casa se quedaba sin tejado
            t_ = np.array([-v[1], v[0]])
            zona = zona.intersection(Polygon([c0 - t_ * 500, c0 + t_ * 500, c0 + t_ * 500 + v * 900, c0 - t_ * 500 + v * 900]))
        f = G.intersection(zona)
        lar = np.array([d[1], -d[0]])
        cs = math.sqrt(1 + pend * pend)
        nn = (-pend * d[0] / cs, -pend * d[1] / cs, 1 / cs)
        for q in shapely.get_parts(f):
            if q.geom_type != "Polygon" or q.area < .02:
                continue
            tr = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(q))).reshape(-1, 4, 2)[:, :3]
            if not len(tr):
                continue
            ar = (tr[:, 1, 0] - tr[:, 0, 0]) * (tr[:, 2, 1] - tr[:, 0, 1]) - (tr[:, 1, 1] - tr[:, 0, 1]) * (tr[:, 2, 0] - tr[:, 0, 0])
            tr[ar < 0] = tr[ar < 0][:, ::-1]
            v, ix = np.unique(np.round(tr.reshape(-1, 2), 3), axis=0, return_inverse=True)
            h = v @ d + k
            P = np.c_[v, z + pend * h + .05]
            T = ix.reshape(-1, 3)
            uv = np.c_[v @ lar, h * cs]
            if tj.get("franja") and i == 0:                              # las hiladas de abajo, de teja nueva de otro color
                for zona_, co in ((h.min() + .85, tj["franja"]), (None, col)):
                    w_ = q.intersection(Polygon([-d * (k - (-9)) + lar * float(np.array([x, y]) @ lar) + s_ * lar * 500 + d * t_ for s_, t_ in ((-1, 0), (1, 0), (1, 9 + zona_), (-1, 9 + zona_))])) if zona_ is not None else q.difference(Polygon([-d * (k - (-9)) + s_ * lar * 500 + d * t_ for s_, t_ in ((-1, 0), (1, 0), (1, 9 + h.min() + .85), (-1, 9 + h.min() + .85))]))
                    for x_ in shapely.get_parts(w_):
                        if x_.geom_type != "Polygon" or x_.area < .02:
                            continue
                        t2 = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(x_))).reshape(-1, 4, 2)[:, :3]
                        a2 = (t2[:, 1, 0] - t2[:, 0, 0]) * (t2[:, 2, 1] - t2[:, 0, 1]) - (t2[:, 1, 1] - t2[:, 0, 1]) * (t2[:, 2, 0] - t2[:, 0, 0])
                        t2[a2 < 0] = t2[a2 < 0][:, ::-1]
                        v2 = t2.reshape(-1, 2)
                        h2 = v2 @ d + k
                        M.tris(np.c_[v2, z + pend * h2 + .05].tolist(), np.arange(len(v2)).reshape(-1, 3).tolist(), nn, np.c_[v2 @ lar, h2 * cs].tolist(), co, TEJA, sem)
            else:
                M.tris(P.tolist(), T.tolist(), nn, uv.tolist(), col, TEJA, sem)
            F.tris(P.tolist(), T.tolist(), nn, uv.tolist(), tono(col, .9), TEJA, sem)
            # el canto de teja y el alero por debajo
            a = np.array(shapely.orient_polygons(q).exterior.coords)
            for m in range(len(a) - 1):
                p0, p1 = a[m], a[m + 1]
                W = math.hypot(*(p1 - p0))
                if W < .05 or G.exterior.distance(shapely.Point((p0 + p1) / 2)) > .02 if G.geom_type == "Polygon" else W < .05:
                    continue
                y0, y1 = z + pend * (p0 @ d + k) + .05, z + pend * (p1 @ d + k) + .05
                # el borde de la teja, fino y sin dibujo (el dibujo de las hiladas, puesto de canto, salia a rayas negras), y debajo el alero encalado
                M.quad((*p0, y0 - .055), (*p1, y1 - .055), (*p1, y1), (*p0, y0), [(0, 0), (W, 0), (W, .05), (0, .05)], tono(col, .78), LISO, sem)
                if abs(y0 - y1) < .03 and W > 1.2 and casa["canalon"]:      # alero recto: con su canalon
                    m_ = np.array([(p1 - p0)[1], -(p1 - p0)[0]]) / W * .07
                    c0_, c1_ = p0 + m_, p1 + m_                          # panzudo por abajo y pegado a la teja por arriba: con un hueco, el sol pasaba y pintaba una raya en la pared
                    M.quad((*c0_, y0 - .15), (*c1_, y1 - .15), (*p1, y1 - .05), (*p0, y0 - .05), [(0, 0), (W, 0), (W, .1), (0, .1)], casa["canalon"], LISO, sem)
                    M.quad((*p0, y0 - .15), (*p1, y1 - .15), (*c1_, y1 - .15), (*c0_, y0 - .15), [(0, 0), (W, 0), (W, .1), (0, .1)], casa["canalon"], LISO, sem, 0, (190,) * 4)
                else:
                    M.quad((*p0, y0 - .15), (*p1, y1 - .15), (*p1, y1 - .055), (*p0, y0 - .055), [(0, 0), (W, 0), (W, .1), (0, .1)], casa["petos"], ENLUCIDO, sem)
            bajo = q.difference(g)
            for w in shapely.get_parts(bajo):
                if w.geom_type != "Polygon" or w.area < .02:
                    continue
                tr = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(w))).reshape(-1, 4, 2)[:, :3]
                if not len(tr):
                    continue
                ar = (tr[:, 1, 0] - tr[:, 0, 0]) * (tr[:, 2, 1] - tr[:, 0, 1]) - (tr[:, 1, 1] - tr[:, 0, 1]) * (tr[:, 2, 0] - tr[:, 0, 0])
                tr[ar > 0] = tr[ar > 0][:, ::-1]
                v = tr.reshape(-1, 2)
                M.tris(np.c_[v, z + pend * (v @ d + k) - .08].tolist(), np.arange(len(v)).reshape(-1, 3).tolist(), (-nn[0], -nn[1], -nn[2]), v.tolist(), (236, 230, 220), ENLUCIDO, sem, 0, 170)
    # las paredes suben hasta el faldon
    for k in range(len(borde) - 1):
        p, q = borde[k], borde[k + 1]
        W = math.hypot(*(q - p))
        if W < .05:
            continue
        cor = {0., 1.}
        for i in range(len(planos)):
            for j in range(i):
                (d, e, w), (d2, e2, w2) = planos[i], planos[j]
                f0, f1 = p @ (d * w - d2 * w2) + e * w - e2 * w2, q @ (d * w - d2 * w2) + e * w - e2 * w2
                if f0 * f1 < 0:
                    cor.add(float(f0 / (f0 - f1)))
        cor = sorted(cor)
        for s0, s1 in zip(cor[:-1], cor[1:]):
            a, b = p + (q - p) * s0, p + (q - p) * s1
            za, zb = alt(a), alt(b)
            if max(za, zb) > muro + .02:
                za, zb = max(za, muro), max(zb, muro)
                h = muro - 3
                pi_ = casa.get("pinon") if abs((q - p)[1] / W * sube[0] - (q - p)[0] / W * sube[1]) < .5 else None      # un pinon pintado de otro color
                for m in (M, F):
                    m.quad((*a, muro), (*b, muro), (*b, zb), (*a, za), [(W * s0, muro - h), (W * s1, muro - h), (W * s1, zb - h), (W * s0, za - h)], pi_ or casa["pared"], casa["obra"], sem, n=((q - p)[1] / W, -(q - p)[0] / W, 0.))
        if lados[k] == "medianera" and W > 2 and casa.get("remate", True):      # el remate blanco entre casas pegadas
            for s0, s1 in zip(cor[:-1], cor[1:]):
                a, b = p + (q - p) * s0, p + (q - p) * s1
                u = (q - p) / W
                n = np.array([u[1], -u[0]])
                za, zb = alt(a) + .02, alt(b) + .02
                if tapas and tapas[k] > max(za, zb) + .1:                  # el vecino es mas alto: ahi no hay remate, que cruzaba su pared en diagonal
                    continue
                e = [(a + n * .0, za), (b + n * .0, zb), (b - n * .13, zb), (a - n * .13, za)]
                up = [(float(v[0]), float(v[1]), h + .17) for v, h in e]
                dn = [(float(v[0]), float(v[1]), h - .1) for v, h in e]
                M.quad(up[0], up[1], up[2], up[3], [(0, 0), (1, 0), (1, .2), (0, .2)], casa["petos"], ENLUCIDO, sem)
                M.quad(dn[0], dn[1], up[1], up[0], [(0, 0), (1, 0), (1, .2), (0, .2)], casa["petos"], ENLUCIDO, sem)
                M.quad(dn[2], dn[3], up[3], up[2], [(0, 0), (1, 0), (1, .2), (0, .2)], casa["petos"], ENLUCIDO, sem)
    for i in range(len(planos)):                                          # cumbrera y limatesas: donde se juntan dos faldones y ningun otro es mas bajo
        for j in range(i):
            (d, k, w), (d2, k2, w2) = planos[i], planos[j]
            v, r_ = d * w - d2 * w2, k * w - k2 * w2
            l = float(np.hypot(*v))
            if l < .02:
                continue
            v, r_ = v / l, r_ / l
            t_ = np.array([-v[1], v[0]])
            c0 = np.array([x, y]) - v * (float(np.array([x, y]) @ v) + r_)
            ln = LineString([c0 - t_ * 200, c0 + t_ * 200]).intersection(g)
            for q in shapely.get_parts(ln):
                if q.geom_type != "LineString" or q.length < 1:
                    continue
                p, e = np.array(q.coords[0]), np.array(q.coords[-1])
                N_ = 14                                                    # solo el trozo en que manda este par
                bien = [m for m in np.linspace(0, 1, N_ + 1) if abs(alt(p + (e - p) * m) - (base + w * (float((p + (e - p) * m) @ d) + k))) < .03]
                if len(bien) < 3:
                    continue
                p, e = p + (e - p) * bien[0], p + (e - p) * bien[-1]
                L_ = math.hypot(*(e - p))
                if L_ < .8:
                    continue
                u_ = (e - p) / L_
                za, zb = alt(p), alt(e)
                m = (p + e) / 2
                M.caja((m[0], m[1], (za + zb) / 2 + .08), (u_[0] * L_ / 2, u_[1] * L_ / 2, (zb - za) / 2), (-u_[1] * .11, u_[0] * .11, 0), (0, 0, .055), casa.get("cumbrera") or tono(col, .85), LISO if casa.get("cumbrera") is None else ENLUCIDO, sem)
    if g.area > 30:
        en = lambda i, j: eje * (a0 + (a1 - a0) * i) + sube * (b0 + (b1 - b0) * j)
        casa["altos"].append((g, alt, eje, sube))
        tr, q3 = casa["tr"], Azar("arriba %d %d" % (int(x * 10), int(y * 10)))
        if not casa["con_chimeneas"]:
            nch = min(3, int(tr["chimeneas"])) if tr.get("chimeneas") is not None and tr.get("propio") else int(q3() < .5)
            for _ in range(nch):
                p = en(q3(.12, .88), q3(.30, .70))
                if g.contains(shapely.Point(p)):
                    chimenea(M, p, alt(p), eje, sube, tr.get("chimenea") or "corta", casa["pared"] if q3() < .3 else (240, 236, 228), q3, sem)
        if not casa["con_antenas"]:                                       # en las fotos de aqui hay una por casa: un mastil fino de dos a cuatro metros en la cumbrera
            for k in range(1 if g.area < 190 else int(g.area / 95)):
                p = en(q3(.08, .92), q3(.42, .58))
                if q3() < .88 and g.contains(shapely.Point(p)):
                    antena(M, p, alt(p), q3, sem, q3(1.7, 3.6))
            if q3() < .22:                                                # y muchas, su plato
                p = en(q3(.1, .9), q3(.3, .7))
                if g.contains(shapely.Point(p)):
                    plato(M, p[0], p[1], alt(p), q3(.5, 1.1), sem)


def chimenea(M, p, z, eje, sube, que, col, r, sem):
    """torre = alta, de obra, con su boca oscura; corta = un cajon con dos canones; tubo = de chapa."""
    if que == "tubo":
        h = r(.8, 1.4)
        torneado(M, (p[0], p[1], z - .1), [(.08, 0), (.08, h), (.15, h + .02), (.15, h + .10), (.002, h + .17)], (150, 152, 152) if r() < .6 else (70, 66, 62), HIERRO, sem, 7)
        return
    a, b, h = (.36, .30, r(1.35, 2.0)) if que == "torre" else (.40, .24, r(.45, .75))
    e, s_ = np.array([eje[0], eje[1], 0.]), np.array([sube[0], sube[1], 0.])
    M.caja((p[0], p[1], z + h / 2 - .2), e * a, s_ * b, (0, 0, h / 2 + .2), col, ENLUCIDO, sem, (5,))
    if que == "torre":
        M.caja((p[0], p[1], z + h + .15), e * a * .8, s_ * b * .8, (0, 0, .15), (62, 56, 52), HORMIGON, sem, (4, 5))
        M.caja((p[0], p[1], z + h + .335), e * (a + .05), s_ * (b + .05), (0, 0, .04), col, HORMIGON, sem)
    else:
        for k in (-.19, .19):
            c = np.array([p[0], p[1], z + h + .11]) + e * k
            M.caja(tuple(c), e * .10, s_ * .10, (0, 0, .12), (196, 178, 160), HORMIGON, sem, (5,))


def plato(M, x, y, z0, h, sem):
    """Una parabolica en su mastil: todas miran al satelite, sureste y arriba."""
    M.caja((x, y, z0 + h / 2), (.02, 0, 0), (0, .02, 0), (0, 0, h / 2), (150, 154, 156), HIERRO, sem, (4, 5))
    v = np.array([math.sin(math.radians(155)) * .82, math.cos(math.radians(155)) * .82, .57])
    a_ = np.array([math.cos(math.radians(155)), -math.sin(math.radians(155)), 0.])
    b_ = np.cross(v, a_)
    ce, R_, N = np.array([x, y, z0 + h]) + v * .06, .36, 12
    P = [ce] + [ce + R_ * (a_ * math.cos(t) + b_ * math.sin(t)) + v * .07 for t in np.linspace(0, 2 * math.pi, N, endpoint=False)]
    P = [tuple(map(float, q)) for q in P]
    T = [(0, i + 1, (i + 1) % N + 1) for i in range(N)]
    M.tris(P, T, tuple(v), [(0, 0)] * (N + 1), (232, 232, 228), LISO, sem)
    M.tris(P, [(a, c, b) for a, b, c in T], tuple(-v), [(0, 0)] * (N + 1), (206, 206, 202), LISO, sem)


def arriba(M, casa, ficha, suelo_z, r, sem):
    """Lo que la ficha dice que hay en el tejado, en su sitio: chimeneas, antenas y parabolicas; y los toldos de la fachada."""
    def tejado_en(x, y):
        g = shapely.Point(x, y)
        l = sorted(((q[0].distance(g), k) for k, q in enumerate(casa["altos"])))
        if not l or l[0][0] > 1.2:
            return None
        return casa["altos"][l[0][1]]
    for q in ficha.get("chimeneas") or []:
        x, y = q.get("sitio") or (None, None)
        k = tejado_en(x, y) if x is not None else None
        if not k:
            continue
        _, alt, eje, sube = k
        w, col, z0 = max(.12, float(q.get("ancho") or .5)) / 2, rgb(q.get("color") or "#f1efe9"), alt((x, y))
        z1 = max(z0 + .5, min(z0 + 2.2, suelo_z + float(q.get("z") or 5)))
        if q.get("forma") == "tubo" or w < .1:
            torneado(M, (x, y, z0 - .1), [(w, 0), (w, z1 - z0), (w * 1.7, z1 - z0 + .02), (w * 1.7, z1 - z0 + .10), (.002, z1 - z0 + .16)], col, HIERRO, sem, 8)
            continue
        M.caja((x, y, (z0 + z1) / 2 - .1), (eje[0] * w, eje[1] * w, 0), (sube[0] * w, sube[1] * w, 0), (0, 0, (z1 - z0) / 2 + .1), col, ENLUCIDO, sem, (5,))
        M.caja((x, y, z1 + .11), (eje[0] * w * .65, eje[1] * w * .65, 0), (sube[0] * w * .65, sube[1] * w * .65, 0), (0, 0, .11), (70, 62, 56), HORMIGON, sem, (5,))
        M.caja((x, y, z1 + .25), (eje[0] * w * 1.25, eje[1] * w * 1.25, 0), (sube[0] * w * 1.25, sube[1] * w * 1.25, 0), (0, 0, .03), col, HORMIGON, sem)
    for q in ficha.get("antenas") or []:
        x, y = q.get("sitio") or (None, None)
        k = tejado_en(x, y) if x is not None else None
        if k:
            z0 = k[1]((x, y))
            antena(M, (x, y), z0, r, sem, max(1.1, min(4.2, suelo_z + float(q.get("z") or 6) - z0)))
    for q in ficha.get("parabolicas") or []:
        x, y = q.get("sitio") or (None, None)
        k = tejado_en(x, y) if x is not None else None
        if k:
            z0 = k[1]((x, y))
            h = max(.4, min(2.5, suelo_z + float(q.get("z") or 5) - z0))
            plato(M, x, y, z0, h, sem)
    ln = (ficha.get("fachada_calle") or {}).get("linea")
    if ln and casa["de_piso"]:
        p, q_ = np.array(ln[0], float), np.array(ln[1], float)
        W = math.hypot(*(q_ - p)) or 1.
        u = (q_ - p) / W
        n = np.array([u[1], -u[0]])
        for q in ficha.get("toldos") or []:
            x = float(q.get("desde") if q.get("desde") is not None else float(q.get("x") or 0) * W)
            w, c0, c1 = float(q.get("ancho") or 2.), rgb(q.get("color") or "#3b66a6"), rgb(q["rayas"]) if q.get("rayas") else None
            z1, sale = suelo_z + float(q.get("z") or 2.5) + .12, 1.35
            fachadas.toldo(M, p, u, n, x, w, z1, c0, c1, sem, True, sale)


def techo(M, F, g, z, pretil, pa, e, casa, r, sem):
    col = rgb(e.get("color_techo") or r.uno(["#c9b8a2", "#b88a6a", "#d2cdc3", "#a9a49b", "#c4a284"]))
    t = shapely.get_parts(shapely.constrained_delaunay_triangles(g))
    q = shapely.get_coordinates(t).reshape(-1, 4, 2)[:, :3]
    a = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])
    q[a < 0] = q[a < 0][:, ::-1]
    v, i = np.unique(q.reshape(-1, 2), axis=0, return_inverse=True)
    for m in (M, F):
        m.tris(np.c_[v, np.full(len(v), z)].tolist(), i.reshape(-1, 3).tolist(), (0., 0., 1.), v.tolist(), col, AZOTEA, sem)
    if pretil <= 0:
        return
    # el pretil por dentro y su remate
    dentro = g.buffer(-.16, join_style="mitre")
    if dentro.is_empty:
        return
    for p in shapely.get_parts(dentro):
        p = shapely.orient_polygons(p)
        for c in [np.array(p.exterior.coords), *[np.array(k.coords) for k in p.interiors]]:
            for k in range(len(c) - 1):
                a, b = c[k], c[k + 1]
                W = math.hypot(*(b - a))
                if W > .03:
                    M.quad((b[0], b[1], z), (a[0], a[1], z), (a[0], a[1], z + pretil), (b[0], b[1], z + pretil), [(W, 0), (0, 0), (0, pretil), (W, pretil)], casa["pared"], ENLUCIDO, sem, 0, (180, 180, 255, 255))
    aro = g.difference(dentro)
    t = shapely.get_parts(shapely.constrained_delaunay_triangles(aro))
    if len(t):
        q = shapely.get_coordinates(t).reshape(-1, 4, 2)[:, :3]
        a = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])
        q[a < 0] = q[a < 0][:, ::-1]
        v, i = np.unique(q.reshape(-1, 2), axis=0, return_inverse=True)
        M.tris(np.c_[v, np.full(len(v), z + pretil)].tolist(), i.reshape(-1, 3).tolist(), (0., 0., 1.), v.tolist(), tono(casa["pared"], .96), ENLUCIDO, sem)
