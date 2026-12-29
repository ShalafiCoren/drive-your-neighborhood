# -*- coding: utf-8 -*-
"""Busca en la foto las marcas pintadas de cada calle: pasos de cebra, líneas a lo largo (eje, borde, carril) y líneas de parar.

Uso: python -I marcas.py tx0 ty0 tx1 ty1      escribe datos\\marcas\\<tx>_<ty>.json
Lo que se lee a ojo (manual.json, "marcas") se añade tal cual; lo que cae en "sin_marcas_auto" se quita.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
from tiras import Foto
import numpy as np
import cv2
cv2.setNumThreads(4)
from scipy.ndimage import median_filter, uniform_filter1d, uniform_filter, maximum_filter1d
from shapely.geometry import LineString, Polygon, box, Point
from shapely.ops import unary_union

DS, DT = .25, .1


def reja(foto, f):
    """La calle estirada: L (claridad) en una rejilla s (cada 25 cm) x t (cada 10 cm)."""
    S = np.arange(0, f["S"][-1], DS)
    x = np.interp(S, f["S"], np.arange(len(f["S"])))
    k = np.arange(len(f["S"]))
    P = np.stack([np.interp(x, k, f["P"][:, q]) for q in (0, 1)], 1)
    N = np.stack([np.interp(x, k, f["N"][:, q]) for q in (0, 1)], 1)
    N /= np.maximum(np.hypot(*N.T), 1e-6)[:, None]
    i, d = np.interp(x, k, f["i"]), np.interp(x, k, f["d"])
    t = np.arange(np.floor(d.min()) - 1, np.ceil(i.max()) + 1, DT)
    X, Y = P[:, :1] + N[:, :1] * t[None], P[:, 1:] + N[:, 1:] * t[None]
    lab = cv2.cvtColor(foto.color(X, Y).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    return S, P, N, i, d, t, lab


def mapa(P, N, s, t):
    a = min(len(P) - 1, max(0, int(round(s / DS))))
    return [round(float(P[a, 0] + N[a, 0] * t), 2), round(float(P[a, 1] + N[a, 1] * t), 2)]


def tramos_de(v, menor, hueco=0):
    """Rachas de True de al menos `menor` casillas, saltando huecos de hasta `hueco`."""
    r, a = [], None
    ult = None
    for k, q in enumerate(v):
        if q:
            if a is None:
                a = k
            ult = k
        elif a is not None and k - ult > hueco:
            r.append((a, ult + 1))
            a = None
    if a is not None:
        r.append((a, ult + 1))
    return [(a, b) for a, b in r if b - a >= menor]


def cebras(S, P, N, i, d, t, L):
    w = L - uniform_filter1d(L, 15, axis=1)                                  # quita lo que cambia despacio a lo ancho
    dentro = (t[None] > d[:, None] + .2) & (t[None] < i[:, None] - .2)
    w = np.where(dentro, np.clip(w, -14, 14), 0)
    w = uniform_filter1d(w, 5, axis=0)                                       # las rayas van a lo largo: 1,25 m seguidos iguales
    amp = np.zeros((len(S), len(t)), np.float32)
    for per in (.8, .9, 1.0, 1.1, 1.2):
        e = np.exp(-2j * np.pi * t / per)
        z = np.abs(uniform_filter1d((w * e).real, 31, axis=1) + 1j * uniform_filter1d((w * e).imag, 31, axis=1)) * 2
        amp = np.maximum(amp, z)
    ener = np.sqrt(uniform_filter1d(w ** 2, 31, axis=1) * 2) + 1e-3
    bueno = (amp > 2.6) & (amp / ener > .62) & dentro
    ancho = bueno.sum(1) * DT
    cabe = np.maximum(i - d, 1)
    r = []
    for a, b in tramos_de(ancho > np.maximum(2.4, .45 * cabe), int(2.0 / DS), int(.75 / DS)):
        if (b - a) * DS > 8.5:
            continue
        # las rayas de verdad: cuatro o más, repartidas por igual y parecidas entre sí (un coche o una línea suelta no lo cumplen)
        medio_ = L[a:b].mean(0)
        medio_ = uniform_filter1d(medio_ - uniform_filter1d(medio_, 13), 3)
        k = [z for z in range(2, len(t) - 2) if medio_[z] == medio_[z - 2:z + 3].max() and medio_[z] > 1.6 and d[a] - .3 < t[z] < i[a] + .3]
        mejor = []
        for z in range(len(k)):                                             # la racha más larga con paso regular
            r_ = [k[z]]
            for y in k[z + 1:]:
                if .55 < (y - r_[-1]) * DT < 1.55:
                    r_.append(y)
                elif (y - r_[-1]) * DT >= 1.55:
                    break
            if len(r_) > len(mejor):
                mejor = r_
        if len(mejor) < 4:
            continue
        paso = np.diff(mejor) * DT
        alt = medio_[mejor]
        if paso.std() > .24 or np.percentile(alt, 25) < .3 * np.percentile(alt, 90):
            continue
        q = [(mejor[0] - 3, mejor[-1] + 4)]
        lo, hi = t[max(0, q[0][0])], t[min(len(t) - 1, q[0][1])]
        rayas = [round(float(t[z]), 2) for z in mejor]
        s0, s1 = S[a], S[b - 1]
        if s1 - s0 < 2.2 or hi - lo < max(3.2, .5 * cabe[(a + b) // 2]):
            continue
        # llega de bordillo a bordillo si le falta poco
        m = (t >= lo) & (t <= hi)
        hi = i[(a + b) // 2] - .15 if i[(a + b) // 2] - hi < 1.8 else hi
        lo = d[(a + b) // 2] + .15 if lo - d[(a + b) // 2] < 1.8 else lo
        r.append({"tipo": "paso_cebra", "poligono": [[mapa(P, N, s0, lo), mapa(P, N, s1, lo), mapa(P, N, s1, hi), mapa(P, N, s0, hi)]], "ancho": .5, "trazo": [.5, .5], "color": "blanco",
                  "_s": (s0, s1), "_f": round(float(amp[a:b][:, m].mean()), 1), "_n": len(mejor)})
    return r


def lineas(S, P, N, i, d, t, L, quitar):
    """Líneas pintadas a lo largo: el camino más blanco que va seguido por la calle."""
    n = int(1.4 / DT) // 2 * 2 + 1
    w = np.clip(L - median_filter(L, size=(1, n)), 0, 12)
    w = np.minimum(w, 7)
    w[quitar] = 0
    dentro = (t[None] > d[:, None] + .15) & (t[None] < i[:, None] - .15)
    w = np.where(dentro, w, 0)
    M = uniform_filter1d(w, int(7 / DS), axis=0)
    M = np.maximum(M, 0)
    fuera = []
    for _ in range(5):
        # el mejor camino, moviéndose una casilla de lado cada metro como mucho
        D, at = M[0].copy(), np.zeros(M.shape, np.int8)
        for s in range(1, len(S)):
            c0 = D
            c1 = np.concatenate([[-1e9], D[:-1]]) - .35
            c2 = np.concatenate([D[1:], [-1e9]]) - .35
            z = np.stack([c0, c1, c2])
            q = z.argmax(0)
            D = z[q, np.arange(len(D))] + M[s]
            at[s] = q
        k = int(D.argmax())
        cam = np.zeros(len(S), int)
        for s in range(len(S) - 1, -1, -1):
            cam[s] = k
            k = k - 1 if at[s, k] == 1 else k + 1 if at[s, k] == 2 else k
        v = M[np.arange(len(S)), cam]
        buenos = tramos_de(v > 1.5, int(14 / DS), int(6 / DS))
        if not buenos:
            break
        for a, b in buenos:
            q = np.arange(a, b)
            sube = maximum_filter1d(w, 3, axis=1)[q, cam[q]]
            lleno = float((uniform_filter1d(sube, 3) > 1.8).mean())
            cont = float(v[a:b].mean())
            if cont < 1.8:
                continue
            trazo = None
            if lleno < .68:
                x = sube - sube.mean()
                ac = np.correlate(x, x, "full")[len(x) - 1:]
                lo, hi = int(2 / DS), min(len(ac) - 1, int(14 / DS))
                if hi <= lo or ac[lo:hi].max() < .25 * ac[0]:
                    continue                                          # ni seguida ni a trazos: suciedad
                per = (lo + int(ac[lo:hi].argmax())) * DS
                trazo = [round(per * lleno, 1), round(per * (1 - lleno), 1)]
            tt = uniform_filter1d(t[cam[q]].astype(float), min(len(q), int(5 / DS)))
            cen, me = (i[q] + d[q]) / 2, np.minimum(i[q] - tt, tt - d[q]).mean()
            tipo = "borde" if me < 2.35 else "eje" if np.abs(tt - cen).mean() < 1.1 else "carril"
            pts = [mapa(P, N, S[a + z], tt[z]) for z in range(0, len(q), 8)] + [mapa(P, N, S[b - 1], tt[-1])]
            g = LineString(pts).simplify(.06)
            fuera.append({"tipo": tipo, "linea": [[round(x, 2), round(y, 2)] for x, y in g.coords], "ancho": .12, "trazo": trazo, "color": "blanco", "_f": round(cont, 1), "_l": round(lleno, 2)})
        for s in range(len(S)):
            M[s, max(0, cam[s] - 7):cam[s] + 8] = 0
    return fuera


def paradas(S, P, N, i, d, t, L, quitar):
    """Líneas de parar: atraviesan un carril, 40 cm de anchas."""
    w = np.clip(L - median_filter(L, size=(int(2.4 / DS) // 2 * 2 + 1, 1)), 0, 10)
    w[quitar] = 0
    r = []
    ancho = int(2.3 / DT)
    m = uniform_filter1d(w, ancho, axis=1)
    lleno = uniform_filter1d((w > 2.2).astype(np.float32), ancho, axis=1)
    m = np.where((lleno > .8) & (t[None] > d[:, None] + 1) & (t[None] < i[:, None] - 1), m, 0)
    for _ in range(6):
        a, b = np.unravel_index(m.argmax(), m.shape)
        if m[a, b] < 4.2:
            break
        q = tramos_de(w[max(0, a - 1):a + 2].max(0) > 2, int(1.8 / DT), 2)
        q = next((x for x in q if x[0] <= b < x[1]), None)
        m[max(0, a - 12):a + 13] = 0
        if q is None or (q[1] - q[0]) * DT > 9:
            continue
        r.append({"tipo": "stop", "linea": [mapa(P, N, S[a], t[q[0]]), mapa(P, N, S[a], t[q[1] - 1])], "ancho": .4, "trazo": None, "color": "blanco", "_s": S[a]})
    return r


if __name__ == "__main__":
    tx0, ty0, tx1, ty1 = [int(v) for v in sys.argv[1:5]]
    caja = box(tx0 * 250 - 30, ty0 * 250 - 30, (tx1 + 1) * 250 + 30, (ty1 + 1) * 250 + 30)
    s, o = K.lee()
    vias = K.vias_coche(o, caja)
    pub = K.suelo_publico(s, vias, caja)
    man = K.manual()
    fr = K.franjas(vias, pub, man.get("vias"))
    foto = Foto()
    todas = []
    for v, g in vias:
        if v["tags"]["highway"] == "track" or g.length < 8:
            continue
        S, P, N, i, d, t, lab = reja(foto, fr[v["id"]])
        if len(S) < 12:
            continue
        L = lab[..., 0]
        z = cebras(S, P, N, i, d, t, L)
        quita = np.zeros(L.shape, bool)
        for q in z:
            quita[(S > q["_s"][0] - .6) & (S < q["_s"][1] + .6)] = True
        grande = v["tags"]["highway"] in ("primary", "secondary", "tertiary", "trunk", "motorway", "primary_link", "secondary_link", "trunk_link", "motorway_link")
        l = lineas(S, P, N, i, d, t, L, quita) if grande else []
        p = paradas(S, P, N, i, d, t, L, quita)
        # una línea de parar de verdad está cerca de un cruce o de un paso de cebra
        p = [q for q in p if q["_s"] < 16 or q["_s"] > S[-1] - 16 or any(min(abs(q["_s"] - x["_s"][0]), abs(q["_s"] - x["_s"][1])) < 7 for x in z)]
        for q in z + l + p:
            q["via"] = v["id"]
            todas.append(q)
    # fuera lo que se pisa: el mismo paso visto desde dos calles
    sale, ya = [], []
    for q in sorted((q for q in todas if q["tipo"] == "paso_cebra"), key=lambda q: -q["_f"]):
        g = Polygon(q["poligono"][0])
        if g.is_valid and not any(g.intersection(h).area > .25 * min(g.area, h.area) for h in ya):
            ya.append(g)
            sale.append(q)
    pasos = unary_union(ya).buffer(.3) if ya else Polygon()
    nada = [box(*q) for q in man.get("sin_marcas_auto", [])]
    ret = K.retoques()
    # donde los pasos se han leído a ojo, los automáticos sobran
    ojo = [box(*q) for q in man.get("sin_marcas_auto_cebra", []) + ret.get("sin_cebra", [])]
    sale = [q for q in sale if not (q["tipo"] in ("paso_cebra", "stop") and any((Polygon(q["poligono"][0]) if "poligono" in q else LineString(q["linea"])).centroid.within(h) for h in ojo))]
    for q in todas:
        if q["tipo"] != "paso_cebra":
            g = LineString(q["linea"]).difference(pasos)
            for h in (g.geoms if hasattr(g, "geoms") else [g]):
                if h.geom_type == "LineString" and h.length > (1.5 if q["tipo"] == "stop" else 6):
                    sale.append(dict(q, linea=[[round(x, 2), round(y, 2)] for x, y in h.coords]))
    geo = lambda q: Polygon(q["poligono"][0]) if "poligono" in q else LineString(q["linea"])
    # la avenida, leída a ojo: dentro de ella no vale nada automático, ni lo que se leyó antes con menos detalle
    import avenida_mano
    F = avenida_mano.formas()
    av, suyas = unary_union(F["calzada"] + F["mediana"]).buffer(.6), avenida_mano.marcas()
    pasa = unary_union([geo(q) for q in suyas if "poligono" in q])
    sale = [q for q in sale if geo(q).intersection(av).length < .5 * geo(q).length] + [q for q in map(dict, man.get("marcas", [])) if geo(q).intersection(pasa).area < .15 * max(geo(q).area, .1)]
    sale = [q for q in sale if q.get("a_mano") or not any(geo(q).representative_point().within(h) for h in nada)]
    # las líneas de parar, solo las que se han visto (hojas_stop.py)
    so = c.lee_json(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stop_ojo.json"))
    visto = [(np.array([float(v) for v in k.split("_")]), t) for t in ("stop", "ceda") for k in so[t]]
    ya_ = unary_union([geo(q) for q in suyas]).buffer(2.5)
    no_ = [np.array([float(v) for v in k.split("_")]) for k in so.get("no", [])]
    q_, sin_ver = [], []
    for q in sale:
        if q["tipo"] == "stop" and not q.get("a_mano"):
            m = geo(q).centroid
            d, t_ = min((float(np.hypot(*(p - (m.x, m.y)))), t_) for p, t_ in visto)
            if d > 1.4 or geo(q).within(ya_):
                if c.tesela(m.x, m.y) not in c.VIEJAS and not geo(q).within(ya_) and not any(float(np.hypot(*(p - (m.x, m.y)))) < 1.4 for p in no_):
                    sin_ver.append(q["linea"])
                continue
            q = dict(q, tipo=t_, trazo=[.4, .4] if t_ == "ceda" else None)
        q_.append(q)
    c.guarda_json(os.path.join(c.BAJADO, "limpio", "stop_sin_ver.json"), sin_ver)
    print("líneas de parar que nadie ha mirado:", len(sin_ver))
    # un paso de cebra no se pinta encima de la acera: se recorta a lo que hay de calzada
    calz = unary_union([Polygon(p["poligono"][0], p["poligono"][1:]).buffer(0) for i, j in c.teselas(tx0, ty0, tx1, ty1) for p in c.lee_json(os.path.join(c.DATOS, "calzadas", c.nombre(i, j) + ".json"))]).buffer(.12)
    import shapely
    shapely.prepare(calz)
    sale, hondo = [], calz.buffer(-2.15)
    for q in q_ + suyas + [dict(q) for q in ret.get("marcas", [])]:
        if q["tipo"] in ("stop", "ceda") and "linea" in q:
            l = max(getattr(LineString(q["linea"]).intersection(calz), "geoms", [LineString(q["linea"]).intersection(calz)]), key=lambda h: h.length)
            if l.geom_type != "LineString" or l.length < 1:
                continue
            q = dict(q, linea=[[round(x, 2), round(y, 2)] for x, y in l.coords])
        if q["tipo"] in ("eje", "carril") and "linea" in q:              # entre la raya y el bordillo tiene que caber un coche
            l = LineString(q["linea"]).intersection(hondo)
            for h in getattr(l, "geoms", [l]):
                if h.geom_type == "LineString" and h.length > 3:
                    sale.append(dict(q, linea=[[round(x, 2), round(y, 2)] for x, y in h.coords]))
            continue
        if q["tipo"] == "paso_cebra":
            p_ = [np.array(p) for p in q["poligono"][0]]
            if len(p_) != 4:                                              # los de la avenida llevan puntos de más en los lados largos
                w_ = [np.array(p) for p in Polygon(p_).minimum_rotated_rectangle.exterior.coords[:4]]
                u_ = p_[1] - p_[0]
                p_ = w_ if abs((w_[1] - w_[0]) @ u_) / np.hypot(*(w_[1] - w_[0])) > abs((w_[2] - w_[1]) @ u_) / np.hypot(*(w_[2] - w_[1])) else w_[1:] + w_[:1]
            a, b, e, g = p_
            z = np.linspace(0, 1, 81)
            en = shapely.contains_xy(calz, *((a + b) / 2 + ((e + g) / 2 - (a + b) / 2) * z[:, None]).T)
            if en.sum() < 5:
                q.get("a_mano") and print("paso a mano fuera de la calzada:", q["poligono"][0][0])
                continue
            if en.all():
                sale.append(q)
                continue
            u, v = z[en].min(), z[en].max()
            if (v - u) * np.hypot(*(g - a)) < 2.3:
                continue
            q = dict(q, poligono=[[[round(float(w), 2) for w in p] for p in (a + (g - a) * u, b + (e - b) * u, b + (e - b) * v, a + (g - a) * v)]])
        sale.append(q)
    for i, j in c.teselas(tx0, ty0, tx1, ty1):
        if "--solo-nuevas" not in sys.argv or (i, j) not in c.VIEJAS:
            q = box(i * 250, j * 250, i * 250 + 250, j * 250 + 250)
            r = []
            for m in sale:
                g = geo(m)
                lim = {k: v for k, v in m.items() if k[0] != "_" and k != "via"}
                if "poligono" in m:
                    if q.contains(g.representative_point()):
                        r.append(lim)
                elif g.intersects(q):
                    x = g.intersection(q)
                    for h in (x.geoms if hasattr(x, "geoms") else [x]):
                        if h.geom_type == "LineString" and h.length > .5:
                            r.append(dict(lim, linea=[[round(a, 2), round(b, 2)] for a, b in h.coords]))
            c.guarda_json(os.path.join(c.DATOS, "marcas", c.nombre(i, j) + ".json"), r, separators=(",", ":"))
    from collections import Counter
    print(Counter((q["tipo"], bool(q.get("trazo"))) for q in sale))
