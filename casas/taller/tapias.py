# -*- coding: utf-8 -*-
"""Lo de delante de cada finca: tapias, pilares, rejas, puertas y cocheras, tramo a tramo (los decide haz_frentes.py), y las tapias entre vecinos. Entra por tapias(M, Q, F, V, Z, t)."""
import math
import os

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

import verdes
try:
    import sitios
except ImportError:
    sitios = None
from piezas import *  # noqa: F401,F403
from piezas import AQUI, DATOS, SALE  # noqa: F401

GRUESO = .18


def levanta(M, Q, F, V, Z, f):
    """Un frente entero, tramo a tramo (haz_frentes.py)."""
    p, q = np.array(f["linea"][0], float), np.array(f["linea"][-1], float)
    W = math.hypot(*(q - p))
    u = (q - p) / W
    n = np.array([u[1], -u[0]])
    r = Azar(f["finca"] + "tapia")
    sem = int(r(0, 255))
    est = 1 if f.get("visto") else int(r.uno([1, 1, 1, 1, 1, 1, 4, 4, 5, 0]))      # aqui casi todas acaban en punta de lanza
    con_adorno = not f.get("visto") and r() < .4                           # las volutas del centro: mas de la mitad de las de la calle medida
    zs = lambda s: float(Z(np.array([p[0] + u[0] * s]), np.array([p[1] + u[1] * s]))[0] + Z.acera(np.array([p[0] + u[0] * s + n[0] * .4]), np.array([p[1] + u[1] * s + n[1] * .4]))[0])
    verdes.frente(V, f, zs, r)
    s = 0.
    for t in f["tramos"]:
        w, que = float(t["ancho"]), t["que"]
        a, b = s, s + w
        s = b
        z = zs((a + b) / 2)
        o = (p[0], p[1], z)
        ba = t.get("base") or {}
        if que == "hueco" or w < .03:
            continue
        if que == "pilar":
            col, mat, h = rgb(ba.get("color") or t.get("color") or "#f0ece2"), de_obra(ba)[0], float(t.get("alto") or 2.)
            g = min(.5, max(w, GRUESO + .06))
            re, m, ex = t.get("remate"), (a + b) / 2, de_obra(ba)[1]
            if re == "redondo" and mat in (ENLUCIDO, VISTO):
                pilar_blando(M, o, u, n, a, b, -.03, g - .03, z, h, col, mat, sem, ex)
                F.quad((*(p + u * a), z - .3), (*(p + u * b), z - .3), (*(p + u * b), z + h), (*(p + u * a), z + h), [(a, 0), (b, 0), (b, h), (a, h)], col, ENLUCIDO, sem)
                continue
            prisma(M, o, u, n, a, b, -.03, g - .03, z - .3, z + h, col, mat, sem, "fbd", ex=ex)
            claro = tono(col, 1.04)
            if re == "redondo":
                lomo(M, o, u, n, a, b, g - .03, z + h, col, sem, -.03, True)
            elif re == "teja":
                tejadillo(M, o, u, n, a - .08, b + .08, -.12, g + .06, z + h, sem, r)
            else:
                prisma(M, o, u, n, a - .03, b + .03, -.06, g, z + h, z + h + .05, claro, HORMIGON, sem, "fbdt", (255, 255))
                c = (p[0] + u[0] * m - n[0] * (g / 2 - .03), p[1] + u[1] * m - n[1] * (g / 2 - .03), z + h + .05)
                if re == "piramide":
                    e = w / 2 + .01
                    k = [(c[0] + u[0] * i * e - n[0] * j * g / 2, c[1] + u[1] * i * e - n[1] * j * g / 2, c[2]) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                    for i in range(4):
                        A, B, C = k[i], k[(i + 1) % 4], (c[0], c[1], c[2] + .13)
                        nn = np.cross(np.subtract(B, A), np.subtract(C, A))
                        nn = nn / np.linalg.norm(nn)
                        M.tris([A, B, C], [(0, 1, 2)], tuple(nn), [(0, 0), (w, 0), (w / 2, .2)], claro, HORMIGON, sem)
                elif re == "bola":
                    torneado(M, c, [(.05, 0), (.045, .03)] + [(.10 * math.sin(k * math.pi / 8), .13 - .10 * math.cos(k * math.pi / 8)) for k in range(1, 9)], claro, HORMIGON, sem, 10)
                elif re == "pina":
                    torneado(M, c, [(.09, 0), (.09, .03), (.05, .05), (.06, .08), (.095, .13), (.10, .19), (.075, .27), (.035, .35), (.002, .40)], claro, HORMIGON, sem, 10)
            F.quad((*(p + u * a), z - .3), (*(p + u * b), z - .3), (*(p + u * b), z + h), (*(p + u * a), z + h), [(a, 0), (b, 0), (b, h), (a, h)], col, ENLUCIDO, sem)
            continue
        if que in ("muro", "seto"):
            h = float(ba.get("alto") or (t.get("alto") if not t.get("encima") else .8) or .8)
            col, mat = rgb(ba.get("color") or t.get("color") or "#f0ece2"), de_obra(ba)[0]
            prisma(M, o, u, n, a, b, 0, GRUESO, z - .3, z + h, col, mat, sem, "fbd", ex=de_obra(ba)[1])
            zo, pa = t.get("zocalo"), t.get("panel")
            if zo:                                                        # la franja de abajo, de otro color
                prisma(M, o, u, n, a, b, -.018, GRUESO, z - .3, z + float(zo.get("alto") or .25), rgb(zo.get("color") or "#9b9b98"), OBRA.get(zo.get("acabado", "liso"), ENLUCIDO), sem, "ftd")
            if pa and b - a > .3:                                         # un recuadro pintado
                prisma(M, o, u, n, a + .09, b - .09, -.008, .02, z + float(pa.get("z0") or .5), z + min(h - .04, float(pa.get("z1") or h)), rgb(pa.get("color") or "#ebc596"), OBRA.get(pa.get("acabado", "liso"), ENLUCIDO), sem, "f")
            if t.get("remate") == "redondo":                              # encalada, con el canto redondo
                lomo(M, o, u, n, a, b, GRUESO, z + h, col, sem, mat=mat if mat in (ENLUCIDO, VISTO) else ENLUCIDO, ex=de_obra(ba)[1])
                z1 = y = z + h + .06
            else:
                prisma(M, o, u, n, a, b, -.025, GRUESO + .025, z + h, z + h + .045, rgb(t["albardilla"]) if t.get("albardilla") else tono(col, 1.05) if mat == ENLUCIDO else (222, 214, 200), HORMIGON, sem, "fbdt", (255, 255))
                z1, y = z + h + .045, z + h + .045
            F.quad((*(p + u * a), z - .3), (*(p + u * b), z - .3), (*(p + u * b), z + h), (*(p + u * a), z + h), [(a, 0), (b, 0), (b, h), (a, h)], col, ENLUCIDO, sem)
            e = t.get("encima")
            while e:
                y = z1
                z1 = y + max(.1, float(e.get("alto") or .8))
                c, k = rgb(e.get("color") or "#1f2224"), "lona" if e.get("visto") == "lona" else e["que"]
                if k in ("reja", "malla"):
                    pano(Q, o, u, n, a, b, GRUESO / 2, y, z1, c, REJA if k == "reja" else MALLA, sem, DIBUJOS.get(e.get("dibujo"), est) if k == "reja" else 0)
                    if k == "reja" and b - a > .55 and z1 - y > .45 and (e.get("adorno") or con_adorno):
                        for i in range(max(1, int((b - a) / 2.2))):
                            adorno(Q, o, u, n, a + (b - a) * (i + .5) / max(1, int((b - a) / 2.2)), (y + z1) / 2 - .02, GRUESO / 2 - .012, c, sem)
                    if k == "reja" and b - a > 1.7:                        # montantes gordos cada metro y medio
                        N_ = int(round((b - a) / 1.45))
                        for i in range(1, N_):
                            prisma(M, o, u, n, a + (b - a) * i / N_ - .02, a + (b - a) * i / N_ + .02, GRUESO / 2 - .02, GRUESO / 2 + .02, y, z1 - .07, c, HIERRO, sem, "fbd")
                    if e.get("forro_delante"):                            # seto artificial cosido por fuera
                        prisma(M, o, u, n, a, b, GRUESO / 2 - .05, GRUESO / 2 - .012, y, z1 - .02, rgb(e.get("color_detras") or e.get("forro") or "#4a6b35"), HOJA, sem, "ftd", (225, 255))
                    elif e.get("detras") == "malla":
                        pano(Q, o, u, n, a, b, GRUESO / 2 + .03, y, z1 - .08, rgb(e.get("color_detras") or "#2f6f52"), MALLA, sem, 1)
                    if k == "malla":
                        for m in np.arange(a, b + .01, max(1., (b - a) / max(1, round((b - a) / 2.4)))):
                            prisma(M, o, u, n, m - .02, m + .02, GRUESO / 2 - .02, GRUESO / 2 + .02, y, z1 + .04, (120, 126, 124), HIERRO, sem, "fbd")
                elif k == "celosia":
                    pano(Q, o, u, n, a, b, .045, y, z1, c, CELOSIA, sem, int(e.get("dibujo") == "aspas"))
                    pano(Q, o, u, n, a, b, .135, y, z1, tono(c, .86), CELOSIA, sem, int(e.get("dibujo") == "aspas"))
                    prisma(M, o, u, n, a, b, .022, .158, z1, z1 + .065, tono(c, 1.03), HORMIGON, sem, "fbdt", (255, 255))      # el liston, que vuela dos centimetros
                    z1 += .065
                elif k == "balaustrada":
                    pano(Q, o, u, n, a, b, .09, y, z1, c, BALAUSTRE, sem)
                    prisma(M, o, u, n, a, b, .0, .18, z1, z1 + .07, tono(c, 1.03), HORMIGON, sem, "fbdt", (255, 255))
                    z1 += .07
                elif k == "lona":                                         # tela opaca y tensa, cosida a los postes
                    tela(M, Q, o, u, n, a, b, y, z1, tono(c, .75), sem, r)
                elif k in ("canizo", "lamas") and t.get("arco") and b - a > .8:      # el canto sube hacia el centro
                    f_, m_ = float(t.get("flecha") or .18), 12
                    for i in range(m_):
                        x0_, x1_ = i / m_, (i + 1) / m_
                        pano(Q, o, u, n, a + (b - a) * x0_, a + (b - a) * x1_, GRUESO / 2, y, z1 - f_ * (2 * (x0_ + x1_) / 2 - 1) ** 2, c, CANIZO if k == "canizo" else LAMAS, sem)
                elif k in ("canizo", "lamas"):
                    pano(Q, o, u, n, a, b, GRUESO / 2, y, z1, tono(c, 1.35) if k == "canizo" else c, CANIZO if k == "canizo" else LAMAS, sem)      # el brezo, a la sombra, salia casi negro
                    if k == "lamas" and (e.get("vertical") or t.get("vertical")):      # tablas de pie
                        Q.U[-4:] = [(v_, u_) for u_, v_ in Q.U[-4:]]
                elif k == "cristal":                                      # vidrio mate entre perfiles
                    prisma(M, o, u, n, a + .02, b - .02, GRUESO / 2 - .006, GRUESO / 2 + .006, y + .03, z1, tono(c, 1.12), LISO, sem, "fbd")
                    N_ = max(1, int(round((b - a) / 1.6)))                # un poste de acero cada metro y medio
                    for i in range(N_ + 1):
                        m0 = a + (b - a - .035) * i / N_
                        prisma(M, o, u, n, m0, m0 + .035, GRUESO / 2 - .02, GRUESO / 2 + .02, y, z1 + .02, (150, 152, 154), HIERRO, sem, "fbdt")
                e = e.get("luego")
            continue
        cancela(M, Q, F, o, u, n, a, b, z, t, sem, est, r, con_adorno)
        if t.get("portada"):
            portada(M, o, u, n, a, b, z, t["portada"], sem, r)
        F.quad((*(p + u * a), z), (*(p + u * b), z), (*(p + u * b), z + float(t.get("alto") or 2.)), (*(p + u * a), z + float(t.get("alto") or 2.)), [(a, 0), (b, 0), (b, 2), (a, 2)], rgb(t.get("color") or "#1f2224"), HIERRO, sem)
    for k in f.get("cosas") or []:                                        # contadores y buzones empotrados
        x, w, h0, h1 = float(k.get("x") or 0), float(k.get("ancho") or .35), float(k.get("z") or 0) + .03, float(k.get("z") or 0) + .03 + float(k.get("alto") or .3)
        z = zs(x + w / 2)
        if k.get("que") == "escalon":                                    # el peldano de una puerta, hacia la acera
            prisma(M, (p[0], p[1], z), u, n, x, x + w, -min(.10, float(k.get("fondo") or .10)), .04, z - .1, z + min(.12, float(k.get("alto") or .12)), rgb(k.get("color") or "#b9b2a6"), HORMIGON, sem, "ftd")      # una grada: asoma un palmo escaso
            continue
        prisma(M, (p[0], p[1], z), u, n, x, x + w, -.022, .05, z + h0, z + h1, rgb(k.get("color") or "#9b9b98"), HIERRO, sem, "ftd")
        s_ = nombres_de_chapas().get("rotulo|%s|%s" % (k.get("texto"), k.get("color"))) if k.get("que") == "rotulo" else None
        if s_:                                                            # el nombre, en azulejo
            pg, co, fi = s_
            U0, U1, V0, V1 = co / 4 + .004, (co + 1) / 4 - .004, (fi * 256 + 10) / 2048, (fi * 256 + 246) / 2048
            e = lambda a, y: (p[0] + u[0] * a + n[0] * .025, p[1] + u[1] * a + n[1] * .025, y)
            M.quad(e(x, z + h0), e(x + w, z + h0), e(x + w, z + h1), e(x, z + h1), [(U0, V1), (U1, V1), (U1, V0), (U0, V0)], (255, 255, 255), LETRERO, 0, pg)


def tela(M, Q, o, u, n, a, b, z0, z1, c, sem, r):
    """Malla de sombreo atada a sus postes, cada tres metros, algo vencida entre uno y otro."""
    k = max(1, int(round((b - a) / 3.)))
    for i in range(k):
        x0, x1, cae = a + (b - a) * i / k, a + (b - a) * (i + 1) / k, r(.02, .07)
        for j in range(4):
            s0, s1 = j / 4, (j + 1) / 4
            y = [z1 - cae * 4 * s * (1 - s) for s in (s0, s1)]
            e = lambda s, y_: (o[0] + u[0] * (x0 + (x1 - x0) * s) - n[0] * GRUESO / 2, o[1] + u[1] * (x0 + (x1 - x0) * s) - n[1] * GRUESO / 2, y_)
            Q.quad(e(s0, z0), e(s1, z0), e(s1, y[1]), e(s0, y[0]), [(x0 + (x1 - x0) * s0, 0), (x0 + (x1 - x0) * s1, 0), (x0 + (x1 - x0) * s1, y[1] - z0), (x0 + (x1 - x0) * s0, y[0] - z0)], c, MALLA, sem, 1, (235,) * 4)
            Q.E[-4:] = [(MALLA, sem, 1, min(255, int((z1 - z0) * 50)))] * 4
    for i in range(k + 1):
        m = a + (b - a) * i / k
        m = min(max(m, a + .02), b - .02)
        prisma(M, o, u, n, m - .02, m + .02, GRUESO / 2 + .006, GRUESO / 2 + .045, z0, z1 + .05, (128, 134, 132), HIERRO, sem, "fbdt")


def portada(M, o, u, n, a, b, z, po, sem, r):
    """El marco de obra de una puerta de la calle: dos jambas y un dintel recto o en arco, y a veces su tejadillo."""
    H, W, col, g0, g1 = float(po.get("alto") or 2.2), b - a, rgb(po.get("color") or "#f1efe9"), -.035, GRUESO + .035
    j, d = min(.24, float(po.get("jamba") or .20)), .26
    if po.get("forma") == "arco":
        f = min(W * .5, .55)                                              # la flecha del arco
        curva = lambda x0, x1, y, k: [((x0 + x1) / 2 - (x1 - x0) / 2 * math.cos(math.pi * i / 16), y + k * math.sin(math.pi * i / 16)) for i in range(17)]
        hueco_ = Polygon([(a, 0), *curva(a, b, H - f, f), (b, 0)])
        fuera = Polygon([(a - j, 0), *curva(a - j, b + j, H - f, f + d), (b + j, 0)])
    else:
        hueco_, fuera = box(a, 0, b, H), box(a - j, 0, b + j, H + d)
    g = fuera.difference(hueco_)
    en = lambda s, d_, y: (o[0] + u[0] * s - n[0] * d_, o[1] + u[1] * s - n[1] * d_, z + y)
    T = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(g))).reshape(-1, 4, 2)[:, :3]
    ar = (T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 1, 1] - T[:, 0, 1]) * (T[:, 2, 0] - T[:, 0, 0])
    T[ar < 0] = T[ar < 0][:, ::-1]
    for d_, k, nn in ((g0, 1, (n[0], n[1], 0.)), (g1, -1, (-n[0], -n[1], 0.))):
        v = T[:, ::k].reshape(-1, 2)
        M.tris([en(q[0], d_, q[1]) for q in v], np.arange(len(v)).reshape(-1, 3).tolist(), nn, v.tolist(), col, ENLUCIDO, sem)
    c_ = np.array(shapely.orient_polygons(g).exterior.coords)             # el canto, por dentro y por fuera
    for (x0, y0), (x1, y1) in zip(c_[:-1], c_[1:]):
        if y0 < .001 and y1 < .001:
            continue
        L_ = math.hypot(x1 - x0, y1 - y0)
        M.quad(en(x0, g1, y0), en(x1, g1, y1), en(x1, g0, y1), en(x0, g0, y0), [(0, y0), (L_, y1), (L_, y1 + g1 - g0), (0, y0 + g1 - g0)], col, ENLUCIDO, sem)
    if po.get("tejadillo"):
        tejadillo(M, o, u, n, a - j - .08, b + j + .08, -.16, GRUESO + .16, z + H + d, sem, r, rgb(po["tejadillo"]) if isinstance(po["tejadillo"], str) else (176, 112, 80))


def cancela(M, Q, F, o, u, n, a, b, z, t, sem, est, r, con_adorno=False):
    """Puerta o cochera de hierro: una, dos o tres hojas de montantes gordos; chapa por abajo (metros), barrotes por arriba con la punta por encima del larguero, tela por detras y, muchas, con el larguero de arriba en arco."""
    que, h, col = t["que"], float(t.get("alto") or 2.), rgb(t.get("color") or "#1f2224")
    es, W = t.get("estilo") or "chapa_barrotes", b - a
    hojas = int(t.get("hojas") or (1 if que == "puerta" else 2))
    di = DIBUJOS.get(t.get("dibujo"), est)
    sale = .11 if es in ("barrotes", "chapa_barrotes") and di != 0 else 0.                     # lo que asoman las puntas
    flecha = (.25 if que == "cochera" else .13) * min(1., W / 2.4 if que == "cochera" else 1.) if t.get("arco") else 0.
    alto = lambda x: h - sale - flecha * ((x - (a + b) / 2) / (W / 2)) ** 2
    e = lambda x, d, y: (o[0] + u[0] * x - n[0] * d, o[1] + u[1] * x - n[1] * d, z + y)
    vidrio = t.get("hoja") == "cristal"                                   # vidrio mate con perfil de acero
    if vidrio:
        es, col = "chapa", (150, 152, 154)
    chapa = h if es in ("chapa", "lamas") else float(t.get("chapa") or 0) if es == "chapa_barrotes" else 0.
    if es == "chapa_barrotes" and not chapa:
        chapa = .5
    d, forro, hasta = .083, t.get("forro"), float(t.get("forro_hasta") or 9.)
    for k in range(hojas):
        x0, x1 = a + W * k / hojas, a + W * (k + 1) / hojas
        for m0, m1 in ((x0, x0 + .05), (x1 - .05, x1)):                  # los montantes
            prisma(M, o, u, n, m0, m1, .06, .11, z + .03, z + alto((m0 + m1) / 2), col, HIERRO, sem, "fbd")
        y1 = .10
        prisma(M, o, u, n, x0 + .05, x1 - .05, .06, .105, z + .05, z + .10, col, HIERRO, sem, "fbt")
        if chapa:
            y1 = min(chapa, h - sale - flecha - .06) if es == "chapa_barrotes" else h - sale - flecha - .05
            if vidrio:
                prisma(M, o, u, n, x0 + .05, x1 - .05, d - .006, d + .006, z + .10, z + y1, tono(rgb(t.get("color") or "#c3d2d2"), 1.08), LISO, sem, "fb")
            else:
                pano(Q, o, u, n, x0 + .05, x1 - .05, d, z + .10, z + y1, rgb(t.get("color_chapa") or t.get("color") or "#1f2224"), LAMAS if es == "lamas" else CHAPA, sem, 0 if es == "lamas" else 2 * int(est % 2 and not t.get("hoja")))
                if es == "lamas" and t.get("vertical"):                  # tablas de pie
                    Q.U[-4:] = [(v_, u_) for u_, v_ in Q.U[-4:]]
            if es == "chapa_barrotes":
                prisma(M, o, u, n, x0 + .05, x1 - .05, .06, .105, z + y1, z + y1 + .035, col, HIERRO, sem, "fbt")
                y1 += .035
        N = max(3, int(round((x1 - x0 - .10) / .20))) if flecha else 1    # con arco, por tramos que suben con el
        for i in range(N):
            c0, c1 = x0 + .05 + (x1 - x0 - .10) * i / N, x0 + .05 + (x1 - x0 - .10) * (i + 1) / N
            t0, t1 = alto(c0) - .04, alto(c1) - .04
            if es == "lamas" and not flecha or min(t0, t1) < y1 + .05:
                continue
            for d_, co, ma, dj in ((d, col, REJA if es in ("barrotes", "chapa_barrotes") else CHAPA, di if es != "chapa" else 0), (d + .03, rgb(forro) if forro and es != "chapa" else None, MALLA, 1)):
                if co is None or es == "chapa" and not flecha:
                    continue
                a0, a1 = (min(t0, hasta), min(t1, hasta)) if ma == MALLA else (t0, t1)
                if min(a0, a1) < y1 + .05:
                    continue
                Q.quad(e(c0, d_, y1), e(c1, d_, y1), e(c1, d_, a1), e(c0, d_, a0), [(c0 - x0, 0), (c1 - x0, 0), (c1 - x0, a1 - y1), (c0 - x0, a0 - y1)], co, ma, sem, dj, (235,) * 4)
                Q.E[-4:] = [(ma, sem, dj, 255)] * 4                       # sin larguero propio: lo pone el de abajo
        N = max(2, int(round((x1 - x0) / .16))) if flecha else 1          # el larguero de arriba, recto o curvo, y las puntas que asoman
        for i in range(N):
            c0, c1 = x0 + (x1 - x0) * i / N, x0 + (x1 - x0) * (i + 1) / N
            t0, t1 = alto(c0), alto(c1)
            for d0, si in ((.06, 1), (.105, 0)):
                q = [e(c0, d0, t0 - .045), e(c1, d0, t1 - .045), e(c1, d0, t1), e(c0, d0, t0)]
                M.quad(*(q if si else [q[1], q[0], q[3], q[2]]), [(c0, 0), (c1, 0), (c1, .05), (c0, .05)], col, HIERRO, sem)
            M.quad(e(c0, .06, t0), e(c1, .06, t1), e(c1, .105, t1), e(c0, .105, t0), [(c0, 0), (c1, 0), (c1, .05), (c0, .05)], col, HIERRO, sem)
            if sale:
                Q.quad(e(c0, d, t0), e(c1, d, t1), e(c1, d, t1 + sale), e(c0, d, t0 + sale), [(c0 - x0 - .05, 0), (c1 - x0 - .05, 0), (c1 - x0 - .05, sale), (c0 - x0 - .05, sale)], col, REJA, sem, 7, (235,) * 4)
                Q.E[-4:] = [(REJA, sem, 7, int(round(sale * 50)))] * 4
        if es in ("barrotes", "chapa_barrotes"):
            m, cima = (x0 + x1) / 2, alto((x0 + x1) / 2)
            y = y1 + (cima - y1) * .47
            if t.get("dibujo") == "doble" or que == "cochera" and flecha:
                for dy in (-.07, .07) if t.get("dibujo") == "doble" else (0.,):
                    prisma(M, o, u, n, x0 + .05, x1 - .05, .068, .098, z + y + dy - .014, z + y + dy + .014, col, HIERRO, sem, "fbt")
            if (t.get("adorno") or con_adorno) and x1 - x0 > .55 and cima - y1 > .6:
                adorno(Q, o, u, n, m, z + y + .02, .055, col, sem)
    prisma(M, o, u, n, a, b, -.02, GRUESO, z - .3, z + .025, (186, 180, 170), HORMIGON, sem, "ft")
    if t.get("tejadillo"):                                               # un tejadillo encima, sobre los dos pilares
        prisma(M, o, u, n, a - .3, b + .3, -.02, .26, z + h + .02, z + h + .16, (236, 230, 218), ENLUCIDO, sem, "fbd")
        tejadillo(M, o, u, n, a - .38, b + .38, -.24, .48, z + h + .17, sem, r, rgb(t["tejadillo"]))


def tapias(M, Q, F, V, Z, t):
    j = lee_de(os.path.join(os.path.dirname(SALE), "frentes"), t) or {}
    for f in j.get("frentes") or []:
        if sitios and getattr(sitios, "sin_tapia", None) and sitios.sin_tapia(str(f.get("finca") or "")):      # una plaza o una iglesia que levanta barrio-sitios: va abierta
            continue
        levanta(M, Q, F, V, Z, f)
    for w in j.get("vecinos") or []:
        if sitios and getattr(sitios, "sin_vecino", None) and sitios.sin_vecino(w["linea"]):                           # la linde de un sitio hecho a mano (la iglesia, el club): va abierta
            continue
        c, col = np.array(w["linea"], float), rgb(w.get("color") or "#efe8da")
        sem = int(abs(c[0, 0] * 7 + c[0, 1] * 3)) % 255
        s = 0.
        for a, b in zip(c[:-1], c[1:]):
            W = math.hypot(*(b - a))
            if W < .05:
                continue
            u = (b - a) / W
            n = np.array([u[1], -u[0]])
            for k in range(max(1, int(W / 6))):                              # a escalones, como se hacen en cuesta
                m = max(1, int(W / 6))
                x0, x1 = W * k / m, W * (k + 1) / m
                g = a + u * (x0 + x1) / 2
                z = float(Z(g[:1], g[1:])[0]) + BORDILLO
                prisma(M, (a[0], a[1], z), u, n, x0, x1, -.07, .07, z - .4, z + w["alto"], col, ENLUCIDO, sem, "fbdt")
                F.quad((*(a + u * x0), z - .4), (*(a + u * x1), z - .4), (*(a + u * x1), z + w["alto"]), (*(a + u * x0), z + w["alto"]), [(x0, 0), (x1, 0), (x1, 2), (x0, 2)], col, ENLUCIDO, sem)


def tapias_de(t):
    """Las tapias de la calle, tramo a tramo: (principios, finales), de izquierda a derecha vistas desde la calle."""
    a, b = [], []
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for q in (lee_de(os.path.join(os.path.dirname(SALE), "frentes"), (t[0] + i, t[1] + j)) or {}).get("frentes", []):
                c = np.array(q["linea"], float)[:, :2]
                a += c[:-1].tolist()
                b += c[1:].tolist()
    return np.array(a).reshape(-1, 2), np.array(b).reshape(-1, 2)


def linderos(t):
    """Las tapias entre vecinos, con lo que necesita un tronco: los pinos inclinados las atravesaban."""
    l = []
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for q in (lee_de(os.path.join(os.path.dirname(SALE), "frentes"), (t[0] + i, t[1] + j)) or {}).get("vecinos", []):
                c = q.get("linea") if isinstance(q, dict) else q
                if c and len(c) > 1:
                    l.append(LineString([p[:2] for p in c]))
    return unary_union(l or [Polygon()]).buffer(.45)
