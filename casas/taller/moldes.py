# -*- coding: utf-8 -*-
"""Casas hechas con un molde: datos\\tipos_casa.json (piezas medidas con el laser y en las fotos, barrio-miradas) y, en cada ficha, `viviendas`: donde va cada una y sus colores.
Medidas del molde: x a lo largo de la fachada, desde el lado izquierdo visto desde la calle; d hacia dentro desde la linea del frente de la finca; z sobre su acera.
Se llama desde haz_teselas.py, que presta sus piezas de obra (H = sus nombres)."""
import json
import math
import os
import re

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon


def tipos(datos):
    if not hasattr(tipos, "t"):
        p = os.path.join(datos, "tipos_casa.json")
        tipos.t = json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else {}
    return tipos.t


def linea_de(ficha, letra=None):
    l = ficha.get("frentes") or [{}]
    f = next((q for q in l if letra and q.get("nombre") == letra), l[0]).get("linea")
    return (np.array(f[0], float), np.array(f[-1], float)) if f else None


def ejes(ficha, v):
    """(principio, a lo largo, hacia la calle) del frente en el que va una vivienda."""
    l = linea_de(ficha, v.get("frente"))
    if not l:
        return None
    p, q = l
    u = (q - p) / np.hypot(*(q - p))
    return p, u, np.array([u[1], -u[0]])


def tapado(ficha, datos):
    """El suelo que ocupan las viviendas que sustituyen a lo del Catastro, y los cuerpos grandes de las que solo lo completan."""
    T, s = tipos(datos), []
    for v in ficha.get("viviendas") or []:
        t, k = T.get(v.get("tipo")) or {}, ejes(ficha, v)
        if not k:
            continue
        p, u, n = k
        if t.get("sustituye"):
            a, b = float(v.get("ala_izq", v["de"])), float(v.get("ala_der", v["a"]))
            s.append(Polygon([p + u * a - n * 2.2, p + u * b - n * 2.2, p + u * b - n * 17.2, p + u * a - n * 17.2]))
        else:
            for q in t.get("piezas") or []:
                if q["que"] == "cuerpo" and all(isinstance(m, (int, float)) for m in (*q["x"], *q["d"], *q["z"])) and q["z"][0] <= .05 and q["z"][1] >= 6 and q["d"][1] - q["d"][0] >= 5:
                    a, b = float(v["de"]) + q["x"][0], float(v["de"]) + q["x"][1]
                    s.append(Polygon([p + u * a - n * q["d"][0], p + u * b - n * q["d"][0], p + u * b - n * q["d"][1], p + u * a - n * q["d"][1]]))
    return shapely.unary_union(s) if s else None


def callada(ficha, datos, a, b):
    """Una pared a-b del Catastro que da a un frente cuyos huecos ya trae el molde: ahi no se inventan ventanas."""
    T = tipos(datos)
    for v in ficha.get("viviendas") or []:
        k = ejes(ficha, v)
        if not k or (T.get(v.get("tipo")) or {}).get("sustituye"):
            continue
        p, u, n = k
        w = (b - a) / max(1e-6, np.hypot(*(b - a)))
        m = (a + b) / 2 - p
        if w @ u > .9 and float(v["de"]) - 1 < m @ u < float(v["a"]) + 1 and -1 < -(m @ n) < 12:
            return True
    return False


def alturas(ficha, datos):
    """{alto del Catastro: alto de verdad} que traen los moldes."""
    T = tipos(datos)
    return {round(float(a), 2): float(b) for v in ficha.get("viviendas") or [] for a, b in ((T.get(v.get("tipo")) or {}).get("alturas") or {}).items()}


def letras(texto, ancho):
    """Un rotulo como dibujo de verdad, no como pegatina: el contorno de las letras, de `ancho` metros. -> (poligono con el pie en 0, alto)"""
    from PIL import Image, ImageDraw, ImageFont
    fu = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 90)
    x0, y0, x1, y1 = fu.getbbox(texto)
    im = Image.new("L", (x1 - x0 + 4, y1 - y0 + 4), 0)
    ImageDraw.Draw(im).text((2 - x0, 2 - y0), texto, font=fu, fill=255)
    m = np.asarray(im) > 127
    q = []
    for f in range(m.shape[0]):
        d = np.flatnonzero(np.diff(np.r_[0, m[f].astype(int), 0]))
        q += [shapely.box(a, m.shape[0] - f - 1.02, b, m.shape[0] - f + .02) for a, b in zip(d[::2], d[1::2])]
    k = ancho / m.shape[1]
    g = shapely.unary_union(q).buffer(.6).buffer(-.6).simplify(.55)
    return shapely.affinity.scale(g, k, k, origin=(0, 0)), m.shape[0] * k


class Obra:
    """Una vivienda en su sitio."""

    def __init__(self, H, M, F, Q, p, u, n, z, x0, w, color, eje, sem, r, obra=None, hasta=None):
        """obra = (material, dibujo) de la pared; hasta(a, b) = donde esta de verdad la pared del Catastro que hay entre esos dos puntos."""
        self.__dict__.update(H=H, M=M, F=F, Q=Q, p=p, u=u, n=n, z=z, x0=x0, w=w, eje=eje, sem=sem, r=r, color=color, obra=obra or (H.ENLUCIDO, 0), hasta=hasta)

    def num(self, v):
        if isinstance(v, (int, float)):
            return float(v)
        t = str(v).replace("eje", repr(self.eje)).replace("w", repr(self.w))
        if not re.fullmatch(r"[-+*/(). 0-9e]+", t):
            raise ValueError("medida rara: %r" % v)
        return float(eval(t, {"__builtins__": {}}))                      # solo numeros y cuentas

    def par(self, v):
        return [self.num(k) for k in v]

    def col(self, c, si="pared"):
        c = c or si
        if c == "blanco":
            c = "#f1efe9"
        c = c if str(c).startswith("#") else self.color.get(c) or self.color["pared"]
        return self.H.rgb("#f1efe9" if c == "blanco" else c)

    def en(self, x, d, z):
        return (self.p[0] + self.u[0] * (self.x0 + x) - self.n[0] * d, self.p[1] + self.u[1] * (self.x0 + x) - self.n[1] * d, self.z + z)

    def bloque(self, x0, x1, d0, d1, z0, z1, col, mat=None, caras="fbdt", ao=(215, 255), hondo=.3, ex=0):
        H = self.H
        H.prisma(self.M, (self.p[0], self.p[1], self.z), self.u, self.n, self.x0 + x0, self.x0 + x1, d0, d1, self.z + z0 - (hondo if z0 <= .001 else 0), self.z + z1, col, H.ENLUCIDO if mat is None else mat, self.sem, caras, ao, ex)

    def lejos(self, a, b, c, d, col, mat, ex=0, uv=None):
        self.F.quad(a, b, c, d, uv or [(0, 0), (1, 0), (1, 1), (0, 1)], col, mat, self.sem, ex)

    # ------------------------------------------------------------ piezas
    def cuerpo(self, k, huecos):
        H = self.H
        (x0, x1), (d0, d1), (z0, z1) = self.par(k["x"]), self.par(k["d"]), self.par(k["z"])
        c = self.col(k.get("color"))
        mat, ex = self.obra if (k.get("color") or "pared") in ("pared", "zocalo") else (H.ENLUCIDO, 0)
        mios = [h for h in huecos if abs(self.num(h["d"]) - d0) < .02 and self.par(h["x"])[0] > x0 - .01 and self.par(h["x"])[1] < x1 + .01 and self.par(h["z"])[0] >= z0 - .01 and self.par(h["z"])[1] <= z1 + .01]
        vanos, metidos = [], [h for h in mios if h.get("tipo") == "rehundido"]
        for h in metidos:                                                # una franja metida en la pared, con sus ventanas al fondo
            (a, b), (y0, y1), fo = self.par(h["x"]), self.par(h["z"]), float(h.get("fondo") or .5)
            vanos.append((a - x0, b - x0, y0 - z0, y1 - z0))
            co, e = self.col(h.get("costado"), "pared"), self.en
            self.M.quad(e(a, d0, y0), e(a, d0 + fo, y0), e(a, d0 + fo, y1), e(a, d0, y1), [(0, y0), (fo, y0), (fo, y1), (0, y1)], co, H.ENLUCIDO, self.sem, 0, (225, 170, 200, 250))
            self.M.quad(e(b, d0 + fo, y0), e(b, d0, y0), e(b, d0, y1), e(b, d0 + fo, y1), [(0, y0), (fo, y0), (fo, y1), (0, y1)], co, H.ENLUCIDO, self.sem, 0, (170, 225, 250, 200))
            self.M.quad(e(a, d0, y0), e(b, d0, y0), e(b, d0 + fo, y0), e(a, d0 + fo, y0), [(a, 0), (b, 0), (b, fo), (a, fo)], co, H.HORMIGON, self.sem)
            dentro = [q for q in huecos if abs(self.num(q["d"]) - d0 - fo) < .03 and self.par(q["x"])[0] >= a - .02 and self.par(q["x"])[1] <= b + .02 and self.par(q["z"])[0] >= y0 - .02 and self.par(q["z"])[1] <= y1 + .02]
            self.frente_con_huecos(a, b, d0 + fo, y0, y1, c, dentro)
            self.puestos += [id(q) for q in dentro]
        mios = [h for h in mios if h not in metidos]
        self.puestos += [id(q) for q in mios + metidos]
        for b in self.buhardillas:                                       # detras de la buhardilla no hay pared: es por donde se entra
            (b0, b1), bd = self.par(b["x"]), self.num(b["d"])
            if 0 < d0 - bd < .6 and b0 > x0 - .01 and b1 < x1 + .01:
                y = min([self.par(h["z"])[0] for h in huecos if abs(self.num(h["d"]) - bd) < .02] or [z1 - 1])
                if y < z1:
                    vanos.append((b0 - x0 + .04, b1 - x0 - .04, y - z0, z1 - z0))
        if mios or vanos:
            self.frente_con_huecos(x0, x1, d0, z0, z1, c, mios, vanos=vanos, obra=(mat, ex))
            self.bloque(x0, x1, d0, d1, z0, z1, c, mat, "bdt", ex=ex)
        else:
            self.bloque(x0, x1, d0, d1, z0, z1, c, mat, ex=ex)
        e = self.en
        for a, b in (((x0, d0), (x1, d0)), ((x1, d0), (x1, d1)), ((x1, d1), (x0, d1)), ((x0, d1), (x0, d0))):
            W = math.hypot(b[0] - a[0], b[1] - a[1])
            self.lejos(e(*a, z0), e(*b, z0), e(*b, z1), e(*a, z1), c, H.ENLUCIDO, 0, [(0, 0), (W, 0), (W, z1 - z0), (0, z1 - z0)])
        if k.get("cubierta") == "azotea":
            self.M.quad(e(x0, d0, z1 + .02), e(x1, d0, z1 + .02), e(x1, d1, z1 + .02), e(x0, d1, z1 + .02), [(x0, d0), (x1, d0), (x1, d1), (x0, d1)], (176, 112, 92), H.AZOTEA, self.sem)
            self.lejos(e(x0, d0, z1), e(x1, d0, z1), e(x1, d1, z1), e(x0, d1, z1), (176, 112, 92), H.AZOTEA)
        return mios

    def frente_con_huecos(self, x0, x1, d, z0, z1, c, mios, contorno=None, vanos=(), obra=None):
        H = self.H
        mat, ex = obra or (H.ENLUCIDO, 0)
        p0, p1 = self.en(x0, d, 0), self.en(x1, d, 0)
        base = self.z + z0
        l = []
        for h in mios:
            (a, b), (y0, y1) = self.par(h["x"]), self.par(h["z"])
            l.append((a - x0, b - x0, max(.02, y0 - z0), y1 - z0))
        if contorno is None:
            H.pared(self.M, p0, p1, base, self.z + z1, [*l, *vanos], c, mat, self.sem, ex=ex)
            if z0 <= .001:
                self.M.quad((p0[0], p0[1], base - .3), (p1[0], p1[1], base - .3), (p1[0], p1[1], base), (p0[0], p0[1], base), [(0, 0), (x1 - x0, 0), (x1 - x0, .3), (0, .3)], c, H.ENLUCIDO, self.sem, 0, (190, 190, 215, 215))
        else:                                                            # una pared en punta: se trocea alrededor de los huecos
            g = Polygon([(a - x0, b - z0) for a, b in contorno])
            for a, b, y0, y1 in l:
                g = g.difference(shapely.box(a, y0, b, y1))
            self.plancha(g, x0, z0, d, c, H.ENLUCIDO)
        for h, q in zip(mios, l):
            t = {"balconera": "balcon", "portal": "puerta"}.get(h.get("tipo"), h.get("tipo") or "ventana")
            m = self.col(h["marco"]) if h.get("marco") else None
            casa = dict(pared=c, recerco=m, recerco_ancho=float(h.get("marco_ancho") or .12), marco=H.rgb(h.get("color_marco") or "#e9e7e1"), puerta=self.col(h.get("color"), "#3a3530"), porton=self.col(h.get("color"), "#e9e7e1"), persiana=H.rgb(h.get("persiana") or "#e6e2d6"), persianas=(lambda r: 0.) if h.get("cristal") else (lambda r: 0. if r() < .45 else r(.15, .8)), reja=bool(h.get("reja")) and t == "ventana", hierro=H.rgb(h.get("reja") or "#2c2c2e"))
            o = (p0[0], p0[1])
            H.hueco(self.M, self.Q, o, self.u, self.n, base, q, "ventana" if t == "balcon" else t, self.r, {**casa, "reja": casa["reja"]}, self.sem)
            if h.get("arriba") == "arco_rebajado":                       # dos cunas de pared en las esquinas de arriba
                W, f = q[1] - q[0], min(.16, (q[1] - q[0]) * .16)
                K = 6
                for lado in (0, 1):
                    P = [(q[0], q[3]) if lado == 0 else (q[1], q[3])]
                    for i in range(K + 1):
                        x = i / K * .5 if lado == 0 else 1 - i / K * .5
                        P.append((q[0] + W * x, q[3] - f * (2 * x - 1) ** 2))
                    g = Polygon(P).buffer(0)
                    if g.area > 1e-4:
                        self.plancha(g, x0, z0, d - .004, m or c, H.ENLUCIDO)
            if t == "balcon" and h.get("reja") is not None and self.num(h["z"][0]) > 3:
                pass                                                     # la baranda es el peto de obra de delante

    def plancha(self, g, x0, z0, d, col, mat, espalda=False, ex=0):
        """Un poligono en el plano de la fachada (x, z), mirando a la calle."""
        for g1 in shapely.get_parts(g):
            if g1.is_empty or g1.geom_type != "Polygon" or g1.area < 1e-5:
                continue
            T = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(g1))).reshape(-1, 4, 2)[:, :3]
            ar = (T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 1, 1] - T[:, 0, 1]) * (T[:, 2, 0] - T[:, 0, 0])
            T[ar < 0] = T[ar < 0][:, ::-1]
            v = (T[:, ::-1] if espalda else T).reshape(-1, 2)
            s = -1 if espalda else 1
            self.M.tris([self.en(x0 + a, d, z0 + b) for a, b in v], np.arange(len(v)).reshape(-1, 3).tolist(), (self.n[0] * s, self.n[1] * s, 0.), v.tolist(), col, mat, self.sem, ex)

    def faldon(self, k, _=None):
        H, e = self.H, self.en
        (x0, x1), (d0, d1), (z0, z1) = self.par(k["x"]), self.par(k["d"]), self.par(k["z"])
        L_, col, g = math.hypot(d1 - d0, z1 - z0), self.color["teja"], .07
        a, b, c, d = e(x0, d0, z0 + g), e(x1, d0, z0 + g), e(x1, d1, z1 + g), e(x0, d1, z1 + g)
        uv = [(x0, 0), (x1, 0), (x1, L_), (x0, L_)]
        if d0 > d1:                                                      # el que cae hacia atras
            a, b, c, d = b, a, d, c
        self.M.quad(a, b, c, d, uv, col, H.TEJA, self.sem, 1)
        self.lejos(a, b, c, d, col, H.TEJA, 1, uv)
        self.planos = getattr(self, "planos", []) + [(x0, x1, d0, d1, z0 + g, z1 + g)]
        if k.get("sin_borde"):
            return
        s = -1 if d0 < d1 else 1                                         # hacia donde asoma el borde bajo
        q0, q1 = e(x0, d0 + s * .06, z0 + g), e(x1, d0 + s * .06, z0 + g)
        w0, w1 = e(x0, d0 + s * .06, z0 - .02), e(x1, d0 + s * .06, z0 - .02)
        me = min(.65, abs(d1 - d0) * .8)                                 # hasta dentro de la pared: con 25 cm quedaba una raya de cielo
        i0, i1 = e(x0, d0 - s * me, z0 - .02), e(x1, d0 - s * me, z0 - .02)
        t0, t1 = e(x0, d0, z0 + g), e(x1, d0, z0 + g)
        os_ = H.tono(col, .82)
        if d0 > d1:
            q0, q1, w0, w1, i0, i1, t0, t1 = q1, q0, w1, w0, i1, i0, t1, t0
        self.M.quad(w0, w1, q1, q0, [(x0, 0), (x1, 0), (x1, .09), (x0, .09)], os_, H.TEJA, self.sem, 1)
        self.M.quad(q0, q1, t1, t0, [(x0, 0), (x1, 0), (x1, .06), (x0, .06)], col, H.TEJA, self.sem, 1)
        self.M.quad(i0, i1, w1, w0, [(x0, 0), (x1, 0), (x1, .3), (x0, .3)], self.col(k.get("alero")), H.ENLUCIDO, self.sem, 0, (150, 150, 190, 190))
        for x, sg in ((x0, -1), (x1, 1)):                                # el canto de los lados
            A, B, C, D = e(x, d0, z0 - .02), e(x, d1, z1 - .02), e(x, d1, z1 + g), e(x, d0, z0 + g)
            if (sg > 0) == (d0 < d1):
                self.M.quad(A, B, C, D, [(0, 0), (L_, 0), (L_, .1), (0, .1)], os_, H.TEJA, self.sem, 1)
            else:
                self.M.quad(B, A, D, C, [(L_, 0), (0, 0), (0, .1), (L_, .1)], os_, H.TEJA, self.sem, 1)

    def altura(self, x, d):
        """A que altura queda el tejado en ese sitio, si hay."""
        s = [z0 + (z1 - z0) * (d - d0) / (d1 - d0) for x0, x1, d0, d1, z0, z1 in getattr(self, "planos", []) if x0 - .01 <= x <= x1 + .01 and min(d0, d1) <= d <= max(d0, d1)]
        return max(s) if s else None

    def moldura(self, k, _=None):
        (x0, x1), d, (z0, z1), m = self.par(k["x"]), self.num(k["d"]), self.par(k["z"]), int(k.get("escalones") or 2)
        for i in range(m):
            y0, y1 = z0 + (z1 - z0) * i / m, z0 + (z1 - z0) * (i + 1) / m
            self.bloque(x0, x1, d - float(k.get("sale") or .1) * (i + 1) / m, d + .10, y0, y1, self.col(k.get("color"), "canto"), caras="fdtb" if i == m - 1 else "fd")
        a, b = self.en(x0, d - .1, z0), self.en(x1, d - .1, z0)
        self.lejos(a, b, self.en(x1, d - .1, z1), self.en(x0, d - .1, z1), self.col(k.get("color"), "canto"), self.H.LISO)

    def peto(self, k, _=None):
        (x0, x1), (d0, d1), (z0, z1), g, c = self.par(k["x"]), self.par(k["d"]), self.par(k["z"]), float(k.get("grueso") or .15), self.col(k.get("color"), "peto")
        x0, x1 = max(x0, -.02), min(x1, self.w + .02)                    # en la ultima casa el balcon acaba con la pared
        re_ = self.col(k["remate"]) if k.get("remate") else self.H.tono(c, 1.04)
        for a0, a1, b0, b1 in ((x0, x1, d0, d0 + g), (x0, x0 + g, d0 + g, d1), (x1 - g, x1, d0 + g, d1)):
            self.bloque(a0, a1, b0, b1, z0, z1, c, caras="fbdt")
            self.bloque(a0 - .025, a1 + .025, b0 - .025, b1 + (.025 if a1 - a0 > g * 2 else 0), z1, z1 + .045, re_, self.H.HORMIGON, "fbdt")
        self.lejos(self.en(x0, d0, z0), self.en(x1, d0, z0), self.en(x1, d0, z1), self.en(x0, d0, z1), c, self.H.LISO)

    def buhardilla(self, k, huecos):
        H, e = self.H, self.en
        (x0, x1), d, za, zp = self.par(k["x"]), self.num(k["d"]), self.num(k["z_alero"]), self.num(k["z_pico"])
        xm, bo, vu, c, cb = (x0 + x1) / 2, float(k.get("borde") or .25), float(k.get("vuela") or .15), self.col(k.get("color")), self.col(k.get("color_borde"), "canto")
        plano = next((q for q in getattr(self, "planos", []) if q[2] < q[3] and q[2] - .6 <= d <= q[3]), None)
        f = (plano[5] - plano[4]) / (plano[3] - plano[2]) if plano else .3
        en_d = lambda z: plano[2] + (z - plano[4]) / f if plano else d + 2   # donde el tejadillo se mete en el faldon
        zb = min([self.par(h["z"])[0] for h in huecos if abs(self.num(h["d"]) - d) < .02] or [za - 1.2])
        mios = [h for h in huecos if abs(self.num(h["d"]) - d) < .02 and self.par(h["x"])[0] >= x0 - .01 and self.par(h["x"])[1] <= x1 + .01]
        self.frente_con_huecos(x0, x1, d, zb, zp, c, mios, [(x0, zb), (x1, zb), (x1, za), (xm, zp), (x0, za)])
        for x, s in ((x0, -1), (x1, 1)):                                 # los costados, hasta que se meten en la teja
            A, B, C, D = e(x, d, zb), e(x, max(d + .1, en_d(za)), zb), e(x, max(d + .1, en_d(za)), za), e(x, d, za)
            W = en_d(za) - d
            if s < 0:
                A, B, C, D = B, A, D, C
            self.M.quad(A, B, C, D, [(0, 0), (W, 0), (W, za - zb), (0, za - zb)], c, H.ENLUCIDO, self.sem)
        t = math.atan2(zp - za, xm - x0)
        ov = .10                                                         # lo que vuela a los lados
        dx, dz = ov, ov * math.tan(t)
        g = .06
        for s in (-1, 1):
            xa = x0 - dx if s < 0 else x1 + dx
            a, b, c_, d_ = e(xa, d - vu, za - dz + g), e(xm, d - vu, zp + g), e(xm, en_d(zp + g), zp + g), e(xa, en_d(za - dz + g), za - dz + g)
            L_ = math.hypot(xm - x0 + dx, zp - za + dz)
            P = [d_, a, b, c_] if s < 0 else [a, d_, c_, b]
            uv = [(en_d(za), 0), (d - vu, 0), (d - vu, L_), (en_d(zp), L_)] if s < 0 else [(d - vu, 0), (en_d(za), 0), (en_d(zp), L_), (d - vu, L_)]
            self.M.quad(*P, uv, self.color["teja"], H.TEJA, self.sem, 1)
            self.lejos(*P, self.color["teja"], H.TEJA, 1, uv)
            # la banda ancha de color que dibuja la punta
            n_ = (math.sin(t) * -s, math.cos(t))                         # hacia arriba y hacia fuera
            q0, q1 = (xa, za - dz + g), (xm, zp + g)
            r0, r1 = (xa, za - dz + g - bo / math.cos(t) * .9), (xm, zp + g - bo / math.cos(t))
            banda = Polygon([q0, r0, r1, q1]) if s < 0 else Polygon([q1, r1, r0, q0])
            self.plancha(banda.buffer(0), 0, 0, d - vu + .01, cb, H.LISO)
            self.M.quad(*([e(r0[0], d, r0[1]), e(r1[0], d, r1[1]), e(r1[0], d - vu + .01, r1[1]), e(r0[0], d - vu + .01, r0[1])] if s < 0 else [e(r1[0], d, r1[1]), e(r0[0], d, r0[1]), e(r0[0], d - vu + .01, r0[1]), e(r1[0], d - vu + .01, r1[1])]), [(0, 0), (L_, 0), (L_, vu), (0, vu)], cb, H.LISO, self.sem)
            self.lejos(*([e(q0[0], d - vu, q0[1]), e(r0[0], d - vu, r0[1]), e(r1[0], d - vu, r1[1]), e(q1[0], d - vu, q1[1])] if s < 0 else [e(q1[0], d - vu, q1[1]), e(r1[0], d - vu, r1[1]), e(r0[0], d - vu, r0[1]), e(q0[0], d - vu, q0[1])]), cb, H.LISO)
        self.lejos(e(x0, d, zb), e(x1, d, zb), e(x1, d, za), e(x0, d, za), c, H.ENLUCIDO, 1, [(0, 0), (x1 - x0, 0), (x1 - x0, za - zb), (0, za - zb)])

    def hastial(self, k, _=None):
        """El triangulo de pared del costado, con su borde de color. x = 0: mira a la izquierda; x = w: a la derecha."""
        H, e = self.H, self.en
        x, D_, Z_ = self.num(k["x"]), self.par(k["d"]), self.par(k["z"])
        izq = x < self.w / 2
        x += -.01 if izq else .01
        b0, bo, c, cb = Z_[0], float(k.get("borde") or .2), self.col(k.get("color")), self.col(k.get("color_borde"), "canto")
        g = Polygon([(D_[0], b0), *zip(D_, Z_), (D_[-1], b0)]).buffer(0)
        s = -1 if izq else 1

        def cara(g_, col, mat, mete=0.):
            for g1 in shapely.get_parts(g_):
                if g1.is_empty or g1.geom_type != "Polygon" or g1.area < 1e-5:
                    continue
                T = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(g1))).reshape(-1, 4, 2)[:, :3]
                ar = (T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 1, 1] - T[:, 0, 1]) * (T[:, 2, 0] - T[:, 0, 0])
                T[(ar < 0) == (not izq)] = T[(ar < 0) == (not izq)][:, ::-1]
                v = T.reshape(-1, 2)
                P = [e(x + s * mete, a, b) for a, b in v]
                nn = np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0]))
                if nn @ np.array([self.u[0] * s, self.u[1] * s, 0]) < 0:
                    T = T[:, ::-1]
                    v = T.reshape(-1, 2)
                    P = [e(x + s * mete, a, b) for a, b in v]
                for m in (self.M, self.F):
                    m.tris(P, np.arange(len(v)).reshape(-1, 3).tolist(), (self.u[0] * s, self.u[1] * s, 0.), v.tolist(), col, mat, self.sem)
        cara(g, c, H.ENLUCIDO)
        arriba = shapely.LineString(list(zip(D_, Z_))).buffer(bo, cap_style="flat").intersection(Polygon([(D_[0] - .3, b0 - .2), *[(a, b + .08) for a, b in zip(D_, Z_)], (D_[-1] + .3, b0 - .2)]).buffer(.001))
        cara(arriba, cb, H.LISO, .03)
        v = k.get("ventana")
        if v:
            a, b, w, h = float(v["d"]), float(v["z"]), float(v["ancho"]) / 2, float(v["alto"]) / 2
            cara(shapely.box(a - w - .08, b - h - .08, a + w + .08, b + h + .08), cb, H.LISO, .02)
            cara(shapely.box(a - w, b - h, a + w, b + h), (34, 38, 42), H.CRISTAL, .035)

    def respiradero(self, k, _=None):
        (x0, x1), d, (z0, z1) = self.par(k["x"]), self.num(k["d"]), self.par(k["z"])
        self.bloque(x0, x1, d - .22, d + .22, z0 - .15, z1, self.col(k.get("color"), "#39443e"), self.H.LISO)
        self.bloque(x0 - .05, x1 + .05, d - .27, d + .27, z1, z1 + .04, self.H.tono(self.col(k.get("color"), "#39443e"), 1.25), self.H.LISO)

    def balaustrada(self, k, _=None):
        """Balaustres torneados con su pasamanos, por delante y por los dos costados de la terraza."""
        H, (x0, x1), d, (z0, z1), c = self.H, self.par(k["x"]), self.num(k["d"]), self.par(k["z"]), self.col(k.get("color"), "blanco")
        o = (self.p[0], self.p[1])
        hondo = self.num(k.get("hasta") or d + 2.35)
        H.pano(self.Q, o, self.u, self.n, self.x0 + x0, self.x0 + x1, d, self.z + z0, self.z + z1 - .08, c, H.BALAUSTRE, self.sem)
        self.bloque(x0, x1, d - .09, d + .09, z1 - .08, z1, c, H.HORMIGON, "fbdtl")
        for x in (x0 + .08, x1 - .08):                                   # los costados: un muro bajo, que es lo que separa las terrazas
            self.bloque(x - .07, x + .07, d + .09, hondo, z0, z1, c, caras="fbdt")
        self.lejos(self.en(x0, d, z0), self.en(x1, d, z0), self.en(x1, d, z1), self.en(x0, d, z1), H.tono(c, .78), H.LISO)

    def barandilla(self, k, _=None):
        """Barrotes de hierro con su pasamanos."""
        H, (x0, x1), d, (z0, z1), c = self.H, self.par(k["x"]), self.num(k["d"]), self.par(k["z"]), self.col(k.get("color"), "#26282a")
        H.pano(self.Q, (self.p[0], self.p[1]), self.u, self.n, self.x0 + x0, self.x0 + x1, d, self.z + z0, self.z + z1, c, H.REJA, self.sem)
        self.bloque(x0, x1, d - .02, d + .02, z1 - .035, z1, c, H.HIERRO, "fbdt")

    def pared_recortada(self, k, _=None):
        """Un remate de pared con su perfil (x, z): la onda que sube hasta la torre."""
        H, (d0, d1), c, P = self.H, self.par(k["d"]), self.col(k.get("color")), [tuple(map(float, q)) for q in k["puntos"]]
        g = Polygon(P).buffer(0)
        self.plancha(g, 0, 0, d0, c, self.obra[0], ex=self.obra[1])
        self.plancha(g, 0, 0, d1, c, H.ENLUCIDO, espalda=True)
        zb = min(q[1] for q in P)
        for (a, y0), (b, y1) in zip(P[:-1], P[1:]):                      # el canto de arriba
            if b - a > .02 and max(y0, y1) > zb + .005:
                e, L_ = self.en, math.hypot(b - a, y1 - y0)
                self.M.quad(e(a, d0 - .03, y0 + .01), e(b, d0 - .03, y1 + .01), e(b, d1, y1 + .01), e(a, d1, y0 + .01), [(0, 0), (L_, 0), (L_, d1 - d0), (0, d1 - d0)], self.col("canto"), H.HORMIGON, self.sem)
                self.lejos(e(a, d0, zb), e(b, d0, zb), e(b, d0, y1), e(a, d0, y0), c, H.ENLUCIDO, 0, [(a, 0), (b, 0), (b, y1 - zb), (a, y0 - zb)])

    def rotulo(self, k, _=None):
        """Letras de bulto en la fachada y, si trae color2, una ola debajo."""
        (x0, x1), d, (z0, z1), H = self.par(k["x"]), self.num(k["d"]), self.par(k["z"]), self.H
        g, h = letras(k["texto"], x1 - x0)
        y = z1 - h
        if k.get("color2"):
            y = z0 + (z1 - z0) * .52
            t = np.linspace(0, 1, 40)
            on = z0 + (z1 - z0) * (.20 + .12 * np.sin(t * 9.0))
            gr = (z1 - z0) * .13 * np.sin(np.pi * np.clip(t * 1.04 - .02, 0, 1)) ** .5 + .01
            X = x0 + (x1 - x0) * t
            self.plancha(Polygon(np.r_[np.c_[X, on - gr / 2], np.c_[X, on + gr / 2][::-1]]).buffer(0), 0, 0, d - .035, self.col(k["color2"]), H.LISO)
        self.plancha(g, x0, y, d - .05, self.col(k.get("color"), "#23314f"), H.LISO)

    def suelto(self, h):
        """Una ventana medida en una pared que es del Catastro: se busca donde esta de verdad esa pared y se pone encima."""
        H, (a, b), (y0, y1), d, m = self.H, self.par(h["x"]), self.par(h["z"]), self.num(h["d"]), float(h.get("marco_ancho") or .08)
        if self.hasta:
            t = self.hasta(self.en((a + b) / 2, d - 2.6, 0)[:2], self.en((a + b) / 2, d + 2.6, 0)[:2])
            if t is None:
                return
            d = d - 2.6 + t
        mc = self.col(h.get("marco"), "#f0efec")
        if h.get("tipo") in ("portal", "puerta"):
            self.bloque(a - m, b + m, d - .03, d + .02, y0, y1 + m, mc, H.LISO, "fdt")
            self.plancha(shapely.box(a, y0, b, y1), 0, 0, d - .036, self.H.rgb("#22282c"), H.CRISTAL)
            return
        self.bloque(a - m, b + m, d - .035, d + .02, y0 - m, y1 + m, mc, H.LISO, "fbdt")
        baja = .0 if self.r() < .35 else self.r(.2, .8)
        xm, corte = (a + b) / 2, y1 - (y1 - y0) * baja
        for x0, x1 in ((a + .02, xm - .025), (xm + .025, b - .02)):
            if corte > y0 + .05:
                self.plancha(shapely.box(x0, y0 + .02, x1, corte), 0, 0, d - .041, (30, 34, 38), H.CRISTAL)
        if baja > .02:
            self.plancha(shapely.box(a, corte, b, y1), 0, 0, d - .048, self.col(h.get("cortina"), "#cfd3d4"), H.PERSIANA)
        self.bloque(a - m - .03, b + m + .03, d - .11, d, y0 - m - .05, y0 - m, H.rgb("#cfc8bb"), H.HORMIGON, "fbdt")

    def contraventana(self, k, _=None):
        """La hoja de madera de una buhardilla, con la punta arriba si la lleva."""
        (x0, x1), d, (z0, z1), c = self.par(k["x"]), self.num(k["d"]), self.par(k["z"]), self.col("contraventana") if self.color.get("contraventana") else self.H.rgb("#6f5343")
        xm, y = (x0 + x1) / 2, z1 - (.32 if k.get("arriba") == "punta" else 0)
        g = Polygon([(x0, z0), (x1, z0), (x1, y), (xm, z1), (x0, y)]) if k.get("arriba") == "punta" else shapely.box(x0, z0, x1, z1)
        self.plancha(g.buffer(.07, join_style="mitre").difference(g), 0, 0, d - .035, self.H.tono(c, 1.18), self.H.LISO)
        self.plancha(g, 0, 0, d - .025, c, self.H.MADERA)

    def corta(self, piezas):
        """La buhardilla corta el alero: ni la moldura ni la parte baja del faldon pasan por delante de ella."""
        B = [k for k in piezas if k["que"] == "buhardilla"]
        s = []
        for k in piezas:
            if k["que"] in ("moldura", "faldon") and B:
                b = B[0]
                (b0, b1), bd = self.par(b["x"]), self.num(b["d"])
                x0, x1 = self.par(k["x"])
                if k["que"] == "moldura" and abs(self.num(k["d"]) - bd) < .5:
                    s += [{**k, "x": [a, c_]} for a, c_ in ((x0, b0), (b1, x1)) if c_ - a > .05]
                    continue
                if k["que"] == "faldon":
                    (d0, d1), (z0, z1) = self.par(k["d"]), self.par(k["z"])
                    if d0 < d1 and d0 - .6 < bd < d1 and abs(z0 - self.num(b["z_alero"])) < 1.6:      # el de su planta, no el del porche
                        f = (z1 - z0) / (d1 - d0)
                        dm = min(d1 - .1, d0 + (self.num(b["z_alero"]) - z0) / f + .12)
                        s += [{**k, "x": [a, c_], "lados": l} for a, c_, l in ((x0, b0, (1, 0)), (b1, x1, (0, 1))) if c_ - a > .05]
                        s.append({**k, "x": [b0, b1], "d": [dm, d1], "z": [z0 + (dm - d0) * f, z1], "sin_borde": True, "lados": (0, 0)})
                        continue
            s.append(k)
        return s

    def costados(self, k):
        """Lo que queda entre el faldon y la horizontal de su alero, cerrado por los lados: la punta de la medianera."""
        (x0, x1), (d0, d1), (z0, z1), c = self.par(k["x"]), self.par(k["d"]), self.par(k["z"]), self.color["pared"]
        c = self.H.rgb(c)
        for x, s, si in ((x0, -1, 0), (x1, 1, 1)):
            if not k.get("lados", (1, 1))[si]:
                continue
            P = [self.en(x + s * .004, d0, z0), self.en(x + s * .004, d1, z0), self.en(x + s * .004, d1, z1)]
            nn = np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0]))
            uv = [(d0, z0), (d1, z0), (d1, z1)]
            if nn @ np.array([self.u[0] * s, self.u[1] * s, 0]) < 0:
                P, uv = P[::-1], uv[::-1]
            for m in (self.M, self.F):
                m.tris(P, [(0, 1, 2)], (self.u[0] * s, self.u[1] * s, 0.), uv, c, self.H.ENLUCIDO, self.sem)
            a, b = (x, x - s * .55) if s > 0 else (x - s * .55, x)        # por debajo, cerrado hasta la pared
            a, b = min(a, b), max(a, b)
            lo, hi = min(d0, d1), max(d0, d1)
            for m in (self.M, self.F):
                m.quad(self.en(a, hi, z0), self.en(b, hi, z0), self.en(b, lo, z0), self.en(a, lo, z0), [(a, hi), (b, hi), (b, lo), (a, lo)], c, self.H.ENLUCIDO, self.sem, 0, (170,) * 4, n=(0., 0., -1.))

    def monta(self, piezas):
        hay = any(k["que"] == "hastial" for k in piezas)
        self.buhardillas = [k for k in piezas if k["que"] == "buhardilla"]
        piezas = self.corta(piezas)
        if not hay:
            for k in piezas:
                if k["que"] == "faldon":
                    self.costados(k)
        huecos = [k for k in piezas if k["que"] == "hueco"]
        self.puestos = []
        for que in ("faldon", "cuerpo", "pared_recortada", "moldura", "peto", "buhardilla", "hastial", "respiradero", "balaustrada", "contraventana", "barandilla", "rotulo"):
            for k in piezas:
                if k["que"] == que:
                    getattr(self, que)(k, huecos)
        if self.hasta:                                                    # las que caen en una pared del Catastro
            for h in huecos:
                if id(h) not in self.puestos and h.get("tipo") != "rehundido":
                    self.suelto(h)

    # ------------------------------------------------------------ lo que cada una lleva encima
    def extras(self, v, tipo):
        H, M, r = self.H, self.M, self.r
        if v.get("toldo"):
            a, b = [float(q) - self.x0 for q in v["toldo_x"]] if v.get("toldo_x") else (.35, self.w - .35)
            alto, d = {"duplex_fronton": (2.92, 3.42), "duplex_balaustrada": (2.72, 2.58)}.get(tipo, (2.80, 4.62))
            q = self.en(0, d, 0)
            H.toldo(M, (q[0], q[1]), self.u, self.n, a, b - a, self.z + alto, H.rgb(v["toldo"]), H.rgb(v["toldo_rayas"]) if v.get("toldo_rayas") else None, self.sem, 1.7)
        lados = {"izq": (-1,), "der": (1,), "ambas": (-1, 1)}.get(v.get("placas") or "", ())
        for s in lados:                                                  # placas de agua caliente, tumbadas en el faldon
            x, d0, d1 = (self.eje + s * 1.62 if tipo == "duplex_fronton" else self.w * (.5 + .27 * s)), 6.9, 8.6
            x = min(self.w - .55, max(.55, x))
            z0, z1 = self.altura(x, d0), self.altura(x, d1)
            if z0 is None or z1 is None:
                continue
            w_, g = .52, .13
            A = [self.en(x - w_, d0, z0 + g), self.en(x + w_, d0, z0 + g), self.en(x + w_, d1, z1 + g), self.en(x - w_, d1, z1 + g)]
            M.quad(*A, [(0, 0), (1, 0), (1, 1.8), (0, 1.8)], (24, 30, 44), H.CRISTAL, self.sem)
            for i in range(4):
                a_, b_ = A[i], A[(i + 1) % 4]
                M.quad((a_[0], a_[1], a_[2] - .09), (b_[0], b_[1], b_[2] - .09), b_, a_, [(0, 0), (1, 0), (1, .1), (0, .1)], (150, 154, 156), H.HIERRO, self.sem)
        cumb = max((q for q in getattr(self, "planos", [])), key=lambda q: q[5], default=None)
        if cumb and v.get("antena"):
            q = self.en(self.w * r(.15, .85), cumb[3], cumb[5] - .05)
            H.antena(M, q[:2], q[2], r, self.sem, r(1.4, 2.3))
        if cumb and v.get("termo"):                                      # el deposito blanco tumbado en la cumbrera
            q0, q1 = self.en(self.w * .30, cumb[3] - .3, cumb[5] + .30), self.en(self.w * .30 + 1.1, cumb[3] - .3, cumb[5] + .30)
            a = [2 * math.pi * i / 12 for i in range(13)]
            k = np.array([-self.n[0], -self.n[1], 0.])
            for i in range(12):
                f0, f1 = k * math.cos(a[i]) * .27 + np.array([0, 0, math.sin(a[i]) * .27]), k * math.cos(a[i + 1]) * .27 + np.array([0, 0, math.sin(a[i + 1]) * .27])
                nn = (f0 + f1) / np.linalg.norm(f0 + f1)
                P = [tuple(np.array(q0) + f0), tuple(np.array(q1) + f0), tuple(np.array(q1) + f1), tuple(np.array(q0) + f1)]
                w_ = np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0]))
                M.quad(*(P if w_ @ nn > 0 else P[::-1]), [(0, 0), (1, 0), (1, .1), (0, .1)], (226, 226, 222), H.LISO, self.sem, n=tuple(nn))
        if cumb and v.get("parabolica"):                                  # el plato, mirando al sureste
            x, d_ = self.w * r(.2, .8), cumb[2] + (cumb[3] - cumb[2]) * .55
            b = np.array(self.en(x, d_, (self.altura(x, d_) or cumb[5]) + .0))
            H.torneado(M, tuple(b), [(.022, 0), (.022, .75)], (150, 154, 156), H.HIERRO, self.sem, 6)
            e_, a_ = math.radians(41), math.radians(148)                 # hacia el satelite
            f_ = np.array([math.sin(a_) * math.cos(e_), math.cos(a_) * math.cos(e_), math.sin(e_)])
            l_ = np.cross(f_, [0, 0, 1.])
            l_ /= np.linalg.norm(l_)
            t_, o_ = np.cross(l_, f_), b + [0, 0, .80]
            borde = [o_ + (l_ * math.cos(i * math.pi / 6) + t_ * math.sin(i * math.pi / 6)) * .40 + f_ * .09 for i in range(12)]
            for i in range(12):
                q0, q1 = borde[i], borde[(i + 1) % 12]
                nn = np.cross(q0 - o_, q1 - o_)
                nn /= np.linalg.norm(nn)
                for s_ in (1, -1):
                    M.tris([tuple(o_), tuple(q0), tuple(q1)][::s_], [(0, 1, 2)], tuple(nn * s_), [(0, 0), (.1, 0), (0, .1)], (222, 222, 218), H.LISO, self.sem)
            H.prisma(M, tuple(o_ + f_ * .38), (l_[0], l_[1]), (f_[0], f_[1]), -.04, .04, -.05, .05, float((o_ + f_ * .38)[2]) - .04, float((o_ + f_ * .38)[2]) + .04, (190, 192, 190), H.LISO, self.sem, "fbdtl")
        if v.get("aire"):
            q = self.en(0, 5.3, 0)
            H.aire(M, (q[0], q[1]), self.u, self.n, max(.6, self.eje - 1.5), self.z + 3.05, self.sem)


def levanta(H, M, F, Q, ficha, datos, alto_en, clave, partes=()):
    """Todas las viviendas de una ficha. alto_en(x, y) = altura de la acera en ese sitio; partes = las del Catastro que siguen en pie."""
    T, k = tipos(datos), 0
    if not linea_de(ficha):
        return 0
    resto = shapely.unary_union([g for g in partes if not g.is_empty]) if len(partes) else None

    def hasta(a, b):
        g = shapely.LineString([a, b]).intersection(resto.boundary) if resto is not None else None
        return None if g is None or g.is_empty else float(shapely.Point(a).distance(g))
    for i, v in enumerate(ficha.get("viviendas") or []):
        t = T.get(v.get("tipo"))
        if not t:
            continue
        p, u, n = ejes(ficha, v)
        r = H.Azar("%s vivienda %d" % (clave, i))
        de, a = float(v["de"]), float(v["a"])
        m = p + u * (de + a) / 2 + n * .5
        p_ = p - n * float(v.get("mete") or 0)                           # corrida hacia dentro
        z = alto_en(*m)
        col = {c: v.get(c) or t.get(c) for c in ("pared", "canto", "canto_bajo", "peto", "contraventana", "zocalo")}
        col["pared"] = col["pared"] or ficha.get("color_pared") or "#e9e4d9"
        col["peto"] = col["peto"] or col["pared"]
        col["teja"] = tuple(int(c * r(.96, 1.04)) for c in H.rgb(v.get("teja") or t.get("teja") or "#9b7f69"))
        sem = int(r(0, 255))
        o = Obra(H, M, F, Q, p_, u, n, z, de, a - de, col, float(v.get("eje", (de + a) / 2)) - de, sem, r, H.de_obra({"acabado": "losa"}) if t.get("pared_mezcla") else None, None if t.get("sustituye") else hasta)
        o.monta(t["piezas"])
        o.extras(v, v["tipo"])
        for x0, x1 in ((float(v.get("ala_izq", de)), de), (a, float(v.get("ala_der", a)))):
            if x1 - x0 > .6 and t.get("ala"):
                Obra(H, M, F, Q, p, u, n, z, x0, x1 - x0, col, (x1 - x0) / 2, sem, r).monta(t["ala"]["piezas"])
        k += 1
    return k
