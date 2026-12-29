# -*- coding: utf-8 -*-
"""Ajuste conjunto de varias fotos a la vez, con puntos conocidos y puntos por saber.
junta(cams, puntos, obs, libres)  cams: {n: dict(ruta,w,h,x,y,ojo,rumbo,cabeceo,alabeo,f, sig={...})}
puntos: {p: [X,Y,Z]} con None donde no se sabe, o ('plano', (a,b), s, z) con s,z None donde no se sepa
obs: [(foto, punto, px|None, py|None[, peso])]"""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.optimize import least_squares
import foto as T
SIG = {"x": 8, "y": 8, "ojo": .12, "rumbo": 25, "cabeceo": 10, "alabeo": 1.5, "f": 120}
def junta(ide, cams, puntos, obs, var=None, verbo=True):
    var = var or {}                                  # {nombre: (valor, sigma)}  alturas u otros numeros compartidos
    q = T.carga(ide)
    P0, ix = [], {}
    pri = []
    def mete(k, v, s):
        ix[k] = len(P0); P0.append(v); pri.append((v, s))
    for n, c in cams.items():
        im = T.ImageOps.exif_transpose(T.Image.open(c["ruta"])) if "w" not in c else None
        if im: c["w"], c["h"] = im.size
        for k in T.K:
            c.setdefault(k, {"ojo": 1.6, "alabeo": 0, "f": .75 * max(c["w"], c["h"])}.get(k, 0))
            mete((n, k), c[k], (c.get("sig") or {}).get(k, SIG[k]))
    for k, (v, s) in var.items(): mete(("v", k), v, s)
    for p, v in puntos.items():
        if v[0] == "plano":
            _, ab, s, z = v[:4]
            if not isinstance(s, str) and (s is None or isinstance(s, tuple)): mete((p, "s"), (s or (5, 50))[0], (s or (5, 50))[1])
            if not isinstance(z, str) and (z is None or isinstance(z, tuple)): mete((p, "z"), (z or (3, 30))[0], (z or (3, 30))[1])
        else:
            for i, e in enumerate("xyz"):
                if isinstance(v[i], tuple): mete((p, e), *v[i])
    P0 = np.array(P0, float)
    def val(t, v, k):
        if isinstance(v, str): return t[ix[("v", v)]]
        return t[ix[k]] if k in ix else v
    def punto(t, p):
        v = puntos[p]
        if v[0] == "plano":
            a, b = v[1]; L = math.dist(a, b); s, z = val(t, v[2], (p, "s")), val(t, v[3], (p, "z"))
            sale = v[4] if len(v) > 4 else 0
            sale = val(t, sale, None) if isinstance(sale, str) else sale
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            return [a[0] + ux * s + uy * sale, a[1] + uy * s - ux * sale, z]
        return [val(t, v[i], (p, e)) for i, e in enumerate("xyz")]
    def cam(t, n):
        c = dict(cams[n]);
        for k in T.K: c[k] = t[ix[(n, k)]]
        return c
    def res(t, crudo=False):
        cc = {n: cam(t, n) for n in cams}; r = []
        for o in obs:
            n, p, u, v = o[:4]; w = o[4] if len(o) > 4 else 1
            a, b, pr = T.pixel(cc[n], punto(t, p)); k = 3000.0 / cc[n]["w"] if crudo else 1
            pen = 0 if pr > .1 else 300
            if u is not None: r.append((float(a) - u) * (1 if crudo else w / 4) + pen)
            if v is not None: r.append((float(b) - v) * (1 if crudo else w / 4) + pen)
        if crudo: return r
        return np.array(r + [(t[i] - v) / s for i, (v, s) in enumerate(pri)])
    m = least_squares(res, P0, loss="soft_l1", f_scale=3, x_scale=[max(1e-3, s) for _, s in pri], max_nfev=600)
    t = m.x
    if verbo:
        for n in cams: print(n, {k: round(float(t[ix[(n, k)]]), 2) for k in T.K})
        for k in var: print(k, round(float(t[ix[("v", k)]]), 2))
        for p in puntos:
            v = puntos[p]; X = punto(t, p)
            print(" ", p, [round(float(e), 2) for e in X], ("s %.2f" % (t[ix[(p, "s")]] if (p, "s") in ix else val(t, v[2], None))) if v[0] == "plano" else "")
        r = res(t, True); i = 0
        for o in obs:
            l = []
            for e in o[2:4]:
                if e is not None: l.append(round(r[i], 1)); i += 1
            print("   error", o[0], o[1], l)
    for n in cams:
        c = {k: v for k, v in cams[n].items() if k != "sig"}
        for k in T.K: c[k] = float(t[ix[(n, k)]])
        c["rumbo"] %= 360; q[n] = c
    T.guarda(ide, q)
    return t, ix
