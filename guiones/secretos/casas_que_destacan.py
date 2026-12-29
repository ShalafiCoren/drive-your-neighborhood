# -*- coding: utf-8 -*-
"""Las casas que destacan sobre sus vecinas en la web ya montada: con más detalle, con un color o un material que no tiene nadie más, o hechas con un molde propio. Sirve para saber si algo señala una casa entre las demás.

Mira las mallas como las vería un curioso (teselas\\<t>_c.pack) y las reparte por fincas con datos\\parcelas. No sabe, ni pregunta, cuál es la de nadie."""
import json
import os

import numpy as np

LADO, PX = 250, .25
V = np.dtype([("p", "<i4", 3), ("n", "<i2", 2), ("uv", "<i4", 2), ("c", "u1", 4), ("m", "u1", 4)])


def lee(f):
    with open(f, encoding="utf-8") as z:
        return json.load(z)


class Casas:
    def __init__(s, datos, teselas=None):
        from PIL import Image, ImageDraw
        from shapely.geometry import LineString, Polygon
        s.datos, s.P = datos, []
        for f in sorted(os.listdir(os.path.join(datos, "parcelas"))):
            for p in lee(os.path.join(datos, "parcelas", f)):
                q = p["poligono"][0]
                g = Polygon(q).buffer(0)
                if g.is_empty:
                    continue
                n = len(q) - (q[0] == q[-1])
                calle = [(q[l["lado"]], q[(l["lado"] + 1) % n]) for l in p["lados"] if l["tipo"] == "calle" and l["lado"] < n]
                s.P.append({"id": p["id"], "tipo": p["tipo"], "g": g, "c": (g.centroid.x, g.centroid.y), "calle": calle, "frente": max(sum(np.hypot(a[0] - b[0], a[1] - b[1]) for a, b in calle), g.length / 5, 8)})
        X = np.array([p["g"].bounds for p in s.P])
        s.x0, s.y0 = np.floor(X[:, :2].min(0)) - 2
        s.w, s.h = [int(q) for q in np.ceil((np.ceil(X[:, 2:].max(0)) + 2 - (s.x0, s.y0)) / PX)]
        im = Image.new("I;16", (s.w, s.h))
        d = ImageDraw.Draw(im)
        for gordo in (.7, 0):                                                          # primero con un poco de borde: la tapia va en la raya de la finca
            for i, p in enumerate(s.P):
                g = p["g"].buffer(gordo, join_style="mitre") if gordo else p["g"]
                for q in getattr(g, "geoms", [g]):
                    d.polygon([((x - s.x0) / PX, (y - s.y0) / PX) for x, y in q.exterior.coords], fill=i + 1)
        s.R = np.asarray(im).astype(np.uint16)
        n = len(s.P)
        s.tris, s.area, s.mat, s.col, s.vb, s.sin = np.zeros(n + 1), np.zeros(n + 1), {}, {}, {}, 0

    def come(s, que, k, b, e):
        """Una tabla de un paquete. Le interesan las mallas de las casas."""
        if "teselas/" not in que or k not in ("casas_vb", "casas_ib", "calado_vb", "calado_ib"):
            return
        c = k[:-3]
        if k.endswith("_vb"):
            v = np.frombuffer(b, V)
            p = v["p"] * .001 if e.get("fijo") else np.frombuffer(b, np.dtype([("p", "<f4", 3), ("z", "u1", 20)]))["p"].astype(float)
            s.vb[c] = (p, v["c"], v["m"])
            return
        P, C, M = s.vb.pop(c)
        t = np.frombuffer(b, "<u4").reshape(-1, 3)
        A, B, D = P[t[:, 0]], P[t[:, 1]], P[t[:, 2]]
        g, ar = (A + B + D) / 3, np.linalg.norm(np.cross(B - A, D - A), axis=1) / 2
        i, j = ((g[:, 0] - s.x0) / PX).astype(int), ((g[:, 1] - s.y0) / PX).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < s.w) & (j < s.h)
        f = np.zeros(len(t), int)
        f[ok] = s.R[j[ok], i[ok]]
        s.sin += int((f == 0).sum())
        s.tris += np.bincount(f, minlength=len(s.tris))
        s.area += np.bincount(f, ar, minlength=len(s.area))
        m, q = M[t[:, 0]].astype(int), C[t[:, 0]].astype(int)
        for D_, clave in ((s.mat, f * 256 + m[:, 0]), (s.col, f * 32768 + (q[:, 0] >> 3) * 1024 + (q[:, 1] >> 3) * 32 + (q[:, 2] >> 3))):
            u, w = np.unique(clave, return_inverse=True)
            for a, z in zip(u.tolist(), np.bincount(w, ar).tolist()):
                D_[a] = D_.get(a, 0) + z

    # ------------------------------------------------------------
    def cuenta(s, centro=None):
        """(lista de las que destacan, el detalle por sitios)"""
        n = len(s.P)
        T, F = s.tris[1:], np.array([p["frente"] for p in s.P])
        XY = np.array([p["c"] for p in s.P])
        es = np.array([p["tipo"] in ("casa", "edificio") for p in s.P]) & (T > 60)
        det = T / F                                                     # triángulos por metro de calle
        E = np.flatnonzero(es)
        razon = np.ones(n)
        for i in E:
            o = E[np.argsort(np.hypot(*(XY[E] - XY[i]).T))[1:11]]                     # las diez de al lado
            razon[i] = det[i] / max(np.median(det[o]), 1)
        alto = np.quantile(det[E], .98)
        # colores: los que ocupan 4 m² o más; lo lejos que está cada uno del más parecido de otra finca
        K = [(k >> 15, (k >> 10 & 31, k >> 5 & 31, k & 31), a) for k, a in s.col.items() if a >= 4 and k >> 15]
        fk, ck, ak = np.array([q[0] for q in K]) - 1, np.array([q[1] for q in K], float) * 8 + 4, np.array([q[2] for q in K])
        solo_col = np.zeros(n)
        for a in range(0, len(K), 400):
            d = np.abs(ck[a:a + 400, None] - ck[None]).max(2)
            d[fk[a:a + 400, None] == fk[None]] = 999
            for i, q, m2 in zip(fk[a:a + 400], d.min(1), ak[a:a + 400]):
                if q >= 24 and m2 >= 4:
                    solo_col[i] = max(solo_col[i], q)
        # materiales: los que solo tiene una finca
        quien = {}
        for k, a in s.mat.items():
            if a >= 1 and k >> 8:
                quien.setdefault(k & 255, []).append((k >> 8) - 1)
        solo_mat = np.zeros(n, int)
        for m, q in quien.items():
            if len(q) == 1:
                solo_mat[q[0]] += 1
        # moldes: los que solo usa una finca (de las fichas de aquí: en la web no van)
        usa = {}
        D = os.path.join(s.datos, "fichas")
        for f in os.listdir(D) if os.path.isdir(D) else ():
            for v in lee(os.path.join(D, f)).get("viviendas") or ():
                usa.setdefault(v.get("tipo"), []).append(f[:-5])
        ind = {p["id"]: i for i, p in enumerate(s.P)}
        solo_molde = np.zeros(n, int)
        for t, q in usa.items():
            if len(set(q)) == 1 and q[0] in ind:
                solo_molde[ind[q[0]]] = len(q)
        L = []
        for i in E:
            por = []
            if razon[i] >= 2.5 and det[i] >= alto:
                por.append("%.1f veces el detalle de las diez de al lado" % razon[i])
            if solo_molde[i]:
                por.append("la única finca con su molde (%d vivienda%s)" % (solo_molde[i], "s" if solo_molde[i] > 1 else ""))
            if solo_mat[i]:
                por.append("un material que no tiene nadie más")
            if solo_col[i]:
                por.append("un color que no tiene nadie más")
            if por:
                nota = max(razon[i] / 2.5, 1.5 if solo_molde[i] == 1 else 1.1 if solo_molde[i] else 0, 1.2 if solo_mat[i] else 0, solo_col[i] / 32)
                L.append({"i": int(i), "nota": round(float(nota + .3 * (len(por) - 1)), 2), "x": round(XY[i][0]), "y": round(XY[i][1]), "tris": int(T[i]), "por_metro": round(float(det[i])), "por": por})
        L.sort(key=lambda q: -q["nota"])
        # el conjunto: detalle medio en círculos de 200 m
        gx, gy = np.meshgrid(np.arange(XY[:, 0].min(), XY[:, 0].max(), 50), np.arange(XY[:, 1].min(), XY[:, 1].max(), 50))
        sitios, S = np.c_[gx.ravel(), gy.ravel()], []
        for q in sitios:
            o = E[np.hypot(*(XY[E] - q).T) <= 200]
            S.append(np.median(det[o]) if len(o) >= 25 else np.nan)
        S = np.array(S)
        z = {"det": det, "E": E, "XY": XY, "S": S, "sitios": sitios, "razon": razon}
        if centro is not None:
            o = E[np.hypot(*(XY[E] - centro).T) <= 200]
            v = np.median(det[o])
            z["centro"] = {"casas": len(o), "detalle": round(float(v)), "mapa": round(float(np.nanmedian(S))), "puesto": round(float((S[~np.isnan(S)] > v).mean() * 100), 1), "mejor": round(float(np.nanmax(S))), "donde": [round(float(q)) for q in sitios[np.nanargmax(S)]]}
        return L, z
