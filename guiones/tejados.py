# -*- coding: utf-8 -*-
"""Alero, cumbrera y tipo de tejado de cada trozo de casa, con el láser de 2016-17 (0,4 puntos por m²).

A cada trozo se le prueban cuatro tejados (plano, un agua, dos aguas, cuatro aguas) en las dos direcciones de sus paredes y gana el que
explica mejor los puntos con menos números. Las casas pegadas con el mismo tejado se ajustan juntas: una hilera tiene una sola cumbrera.
Sale bajado\\limpio\\alturas.json: {trozo: {alero, cumbrera, tejado, caida, planos, puntos, error}}. Lo que no estaba en 2017 no sale: «sin láser».
Uso: python -I tejados.py x0 y0 x1 y1
"""
import glob
import math
import os
import sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import numpy as np
import shapely
from shapely.strtree import STRtree
from terreno import Terreno

S0 = .10                 # lo que se equivoca el láser en un tejado liso
VUELO = 2016


def nube():
    import laspy
    L = [laspy.read(f) for f in sorted(glob.glob(os.path.join(c.BAJADO, "lidar", "listo", "nube_2016_*.laz")))]
    return np.concatenate([np.c_[l.x - c.E0, l.y - c.N0, l.z] for l in L]), np.concatenate([np.asarray(l.classification) for l in L])


def direccion(g):
    """La dirección de las paredes: la que más metros suma, doblada a 90 grados."""
    a = np.asarray(g.exterior.coords)[:, :2]
    d = np.diff(a, axis=0)
    w = np.hypot(*d.T)
    t = np.arctan2(d[:, 1], d[:, 0]) * 4
    return math.atan2((w ** 2 * np.sin(t)).sum(), (w ** 2 * np.cos(t)).sum()) / 4


def robusta(A, z, w0=None):
    """Mínimos cuadrados que no hacen caso de chimeneas y antenas."""
    w = np.ones(len(z)) if w0 is None else w0
    for _ in range(12):
        x = np.linalg.lstsq(A * w[:, None], z * w, rcond=None)[0]
        e = np.abs(A @ x - z)
        w = 1 / np.sqrt(np.maximum(e, .05))
    return x, A @ x - z


def nota(e, k):
    """Cuanto menor, mejor: error robusto (el 85 % mejor de los puntos) más un castigo por cada número de más."""
    n = len(e)
    q = np.sort(np.abs(e))[:max(3, int(n * .85))]
    s2 = (q ** 2).mean() * 1.6 + S0 ** 2
    return n * math.log(s2) + 2.2 * k * math.log(n), math.sqrt(s2)


def mas(q, castigo):
    return q[0] + castigo, q[1]


def con_molde(P, z, q, g):
    """El tejado del vecino, puesto aquí: solo se mueve arriba o abajo. -> su nota y el tejado movido"""
    e = z - altura(ficha(q, g)["planos"] or [[0, 0, q[4]["z"]]], P)
    sube = np.median(e)
    d = dict(q[4], z=q[4]["z"] + sube)
    return (*nota(e - sube, 1.3), q[2], q[3], d)


def prueba(P, z, g, th):
    """Todos los tejados posibles de un trozo. P: puntos; g: su planta; th: dirección de las paredes."""
    r = []
    x, e = robusta(np.ones((len(z), 1)), z)
    r.append((*nota(e, 1), "plano", None, dict(z=float(x[0]))))
    if len(z) < 5:
        return r
    raro = 0 if g.area > .74 * g.convex_hull.area else 9.          # una planta en L o alrededor de un patio no lleva un solo tejado: hay que ganárselo
    B = np.asarray(g.exterior.coords)[:, :2]
    for t in (th, th + math.pi / 2):
        v = np.array([math.cos(t), math.sin(t)])              # cuesta arriba / de través a la cumbrera
        s, b = P @ v, B @ v
        b0, b1 = b.min(), b.max()
        if b1 - b0 < 2:
            continue
        x, e = robusta(np.c_[np.ones(len(z)), s - b0], z)      # un agua
        if .06 < abs(x[1]) < .42 and abs(x[1]) * (b1 - b0) < 2.4:
            r.append((*mas(nota(e, 2.5), raro), "un_agua", v if x[1] > 0 else -v, dict(z=float(x[0] if x[1] > 0 else x[0] + x[1] * (b1 - b0)), p=float(abs(x[1])), b=(b0, b1) if x[1] > 0 else (-b1, -b0))))
        if len(z) < 8:
            continue
        mejor = None                                           # dos aguas: la cumbrera puede no ir por el medio
        for f in np.linspace(.25, .75, 11):
            m = b0 + (b1 - b0) * f
            x, e = robusta(np.c_[np.ones(len(z)), -np.abs(s - m)], z)
            if .10 < x[1] < .75:
                q = (*mas(nota(e, 3.2 if abs(f - .5) > .01 else 2.7), raro), "dos_aguas", v, dict(z=float(x[0]), p=float(x[1]), m=float(m), b=(b0, b1)))
                if mejor is None or q[0] < mejor[0]:
                    mejor = q
        if len(z) >= 12:                                       # dos aguas con una pendiente a cada lado
            for f in np.linspace(.2, .8, 13):
                m = b0 + (b1 - b0) * f
                x, e = robusta(np.c_[np.ones(len(z)), -np.maximum(0, m - s), -np.maximum(0, s - m)], z)
                if .08 < x[1] < .9 and .08 < x[2] < .9:
                    q = (*mas(nota(e, 4.2), raro), "dos_aguas", v, dict(z=float(x[0]), p=float(x[1]), p2=float(x[2]), m=float(m), b=(b0, b1)))
                    if mejor is None or q[0] < mejor[0]:
                        mejor = q
        if mejor:
            r.append(mejor)
    u, v = np.array([math.cos(th), math.sin(th)]), np.array([-math.sin(th), math.cos(th)])       # cuatro aguas
    a, b, A, D = P @ u, P @ v, B @ u, B @ v
    d = np.minimum(np.minimum(a - A.min(), A.max() - a), np.minimum(b - D.min(), D.max() - b))
    if min(np.ptp(A), np.ptp(D)) > 5 and len(z) >= 10:
        x, e = robusta(np.c_[np.ones(len(z)), d], z)
        if .10 < x[1] < .75:
            r.append((*mas(nota(e, 3.4), raro), "cuatro_aguas", u if np.ptp(A) >= np.ptp(D) else v, dict(z=float(x[0]), p=float(x[1]), caja=(float(A.min()), float(A.max()), float(D.min()), float(D.max())), u=u.tolist(), v=v.tolist())))
    return r


def ficha(q, g):
    """De la cuenta ganadora a los números que se escriben. Los planos: z = a·x + b·y + c; el tejado es el más bajo de ellos en cada punto."""
    _, err, tipo, v, d = q
    B = np.asarray(g.exterior.coords)[:, :2]
    if tipo == "plano":
        return dict(tejado="plano", alero=d["z"], cumbrera=None, caida=None, planos=None, error=err)
    if tipo == "un_agua":
        s = B @ v
        base = d["z"] - d["p"] * d["b"][0]
        pl = [[v[0] * d["p"], v[1] * d["p"], base]]
        caida = math.degrees(math.atan2(-v[0], -v[1])) % 360
        return dict(tejado=tipo, alero=base + d["p"] * s.min(), cumbrera=base + d["p"] * s.max(), caida=caida, planos=pl, error=err)
    if tipo == "dos_aguas":
        s = B @ v
        p, m = d["p"], d["m"]
        p2 = d.get("p2", p)
        pl = [[v[0] * p, v[1] * p, d["z"] - p * m], [-v[0] * p2, -v[1] * p2, d["z"] + p2 * m]]
        cum = d["z"] - max(0, p2 * (s.min() - m), p * (m - s.max()))
        return dict(tejado=tipo, alero=d["z"] - (p * (m - s.min()) + p2 * (s.max() - m)) / 2 if s.min() < m < s.max() else float(altura(pl, B).min()), cumbrera=cum, caida=math.degrees(math.atan2(-v[1], v[0])) % 180, planos=pl, error=err)
    p, (a0, a1, b0, b1), u, w = d["p"], d["caja"], np.array(d["u"]), np.array(d["v"])
    pl = [[*(u * p), d["z"] - p * a0], [*(-u * p), d["z"] + p * a1], [*(w * p), d["z"] - p * b0], [*(-w * p), d["z"] + p * b1]]
    return dict(tejado=tipo, alero=d["z"], cumbrera=d["z"] + p * min(a1 - a0, b1 - b0) / 2, caida=math.degrees(math.atan2(v[0], v[1])) % 180, planos=pl, error=err)


def altura(planos, P):
    return np.min([P @ np.array(q[:2]) + q[2] for q in planos], 0)


def une(a, b, j=.02):
    """Dos plantas pegadas, en una (el trozo grande si no llegan a tocarse)."""
    u = K.partes(a.buffer(j, join_style="mitre").union(b.buffer(j, join_style="mitre")).buffer(-j, join_style="mitre"))
    return max(u or [a, b], key=lambda w: w.area)


def celdas(g, vecinos):
    """Parte una planta por las líneas de las paredes de los cuerpos vecinos y por sus propias esquinas entrantes."""
    from shapely.geometry import LineString
    from shapely.ops import polygonize, unary_union
    lineas = []
    c_ = np.asarray(shapely.orient_polygons(g).exterior.coords)[:-1, :2]
    n = len(c_)
    for k in range(n):                                          # esquinas entrantes: se prolongan sus dos paredes
        a, b, d = c_[k - 1], c_[k], c_[(k + 1) % n]
        u, w = b - a, d - b
        if u[0] * w[1] - u[1] * w[0] < -.15 * np.hypot(*u) * np.hypot(*w):
            if np.hypot(*u) > 1.2:
                lineas.append(LineString([b, b + u / np.hypot(*u) * 16]))
            if np.hypot(*w) > 1.2:
                lineas.append(LineString([b, b - w / np.hypot(*w) * 16]))
    for v in vecinos:
        q = np.asarray(v.exterior.coords)[:, :2]
        for a, b in zip(q[:-1], q[1:]):
            l = np.hypot(*(b - a))
            if l > 2.2:
                u = (b - a) / l
                lineas.append(LineString([a - u * 12, b + u * 12]))
    if not lineas:
        return [g]
    dentro = unary_union(lineas).intersection(g)
    p = [q for q in polygonize(unary_union([g.boundary, dentro])) if g.buffer(.01).contains(q.representative_point())]
    # los recortes finos, con el vecino que más borde comparte
    while len(p) > 1:
        p.sort(key=lambda q: q.buffer(-.6).area)
        if p[0].buffer(-.6).area > 2.2:
            break
        q = p.pop(0)
        k = max(range(len(p)), key=lambda i: q.buffer(.02).intersection(p[i].boundary).length)
        p[k] = une(p[k], q)
    return p


def a_piezas(t, vecinos):
    """Si un trozo no lo explica un solo tejado, sus piezas: [(planta, tejado)]. None si no gana nada."""
    p = celdas(t["g"], vecinos)
    if not 1 < len(p) < 40:
        return None
    P, z = t["P"], t["z"]
    pz = []
    for q in p:
        m = shapely.contains_xy(q.buffer(.05), P[:, 0], P[:, 1])
        pz.append([q, m, min(prueba(P[m], z[m], q, t["th"]), key=lambda r: r[0]) if m.sum() >= 3 else None])
    # se juntan las piezas vecinas que llevan el mismo tejado
    while len(pz) > 1:
        mejor = None
        for i in range(len(pz)):
            for j in range(i):
                a, b = pz[i], pz[j]
                l = a[0].buffer(.03).intersection(b[0].boundary).length
                if l < 1.0:
                    continue
                m = a[1] | b[1]
                u = une(a[0], b[0])
                if u.area < .97 * (a[0].area + b[0].area):               # no llegan a tocarse de verdad
                    continue
                if a[2] is None or b[2] is None:
                    if m.sum() < 3:
                        gana = 50 + l
                        q = None
                    else:
                        q = min(prueba(P[m], z[m], u, t["th"]), key=lambda r: r[0])
                        gana = 40 + l
                else:
                    q = min(prueba(P[m], z[m], u, t["th"]), key=lambda r: r[0])
                    gana = a[2][0] + b[2][0] + 2.0 - q[0]              # cada pieza de más tiene que valer la pena
                if gana > 0 and (mejor is None or gana > mejor[0]):
                    mejor = (gana, i, j, [u, m, q])
        if mejor is None:
            break
        _, i, j, q = mejor
        pz = [w for k, w in enumerate(pz) if k not in (i, j)] + [q]
    if len(pz) < 2 or any(q[2] is None for q in pz):
        return None
    if sum(q[2][0] for q in pz) + 3 * len(pz) > t["r"][0][0]:
        return None
    return [(q[0], q[2]) for q in pz]


if __name__ == "__main__":
    x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]
    s, _ = K.lee()
    Z = Terreno()
    xyz, cl = nube()
    m = (xyz[:, 0] > x0 - 40) & (xyz[:, 0] < x1 + 40) & (xyz[:, 1] > y0 - 40) & (xyz[:, 1] < y1 + 40)
    xyz, cl = xyz[m], cl[m]
    pts = shapely.points(xyz[:, :2])
    T = STRtree(pts)
    trozos = []
    for ref, e in s["edificios"].items():
        ct = e["g"].centroid
        if not (x0 - 30 < ct.x < x1 + 30 and y0 - 30 < ct.y < y1 + 30):
            continue
        for p in s["partes"].get(ref, []):
            if p["plantas"] > 0:
                gs = K.partes(p["g"])
                if gs:
                    trozos.append(dict(id=p["id"], ref=ref, ano=e["ano"] or 0, plantas=p["plantas"], g=max(gs, key=lambda q: q.area)))
    print(len(trozos), "trozos")
    por = {"sin laser (posterior al vuelo)": 0, "sin laser (no estaba)": 0, "sin puntos": 0}
    vivos = []
    for t in trozos:
        g = t["g"]
        if t["ano"] > VUELO:
            por["sin laser (posterior al vuelo)"] += 1
            t["sin"] = "posterior"
            continue
        i = T.query(g.buffer(-.25), predicate="contains")
        if len(i) < 3:
            i = T.query(g, predicate="contains")
        q, k = xyz[i], cl[i]
        h = q[:, 2] - Z(q[:, 0], q[:, 1]) if len(i) else np.array([])
        t["n0"] = len(i)
        if len(i) < 2:
            por["sin puntos"] += 1
            t["sin"] = "sin puntos"
            continue
        alto = h > 1.6
        if alto.mean() < .45:
            por["sin laser (no estaba)"] += 1
            t["sin"] = "no estaba"
            continue
        b = alto & ((k == 6) if ((k == 6) & alto).sum() >= max(3, .4 * alto.sum()) else np.ones(len(k), bool))
        # lo que sobresale mucho (un árbol encima) o se hunde (un patio) no es el tejado
        n = min(t["plantas"], 12)
        suyos = b & (h > 2.9 * n - 1.5) & (h < 3.1 * n + 2.3)        # los que casan con sus plantas: lo demás es del cuerpo de al lado
        b = suyos if suyos.sum() >= max(3, .4 * b.sum()) else b
        md = np.median(h[b])
        b &= np.abs(h - md) < (2.0 if n == 1 else 2.6)
        t["P"], t["z"], t["th"] = q[b, :2], q[b, 2], direccion(g)
        if len(t["z"]) < 2:
            t["sin"] = "sin puntos"
            por["sin puntos"] += 1
            continue
        t["r"] = sorted(prueba(t["P"], t["z"], g, t["th"]), key=lambda r: r[0])
        vivos.append(t)
    print(por, "| medidos", len(vivos), "| puntos por trozo (mediana)", np.median([len(t["z"]) for t in vivos]))
    # casas pegadas con el mismo tejado: se ajustan juntas mientras no empeore
    G = [t["g"] for t in vivos]
    R = STRtree(G)
    padre = list(range(len(vivos)))

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i
    grupo = {i: [i] for i in range(len(vivos))}
    nota_g = {i: t["r"][0] for i, t in enumerate(vivos)}
    pares = []
    for i, g in enumerate(G):
        for j in R.query(g.buffer(.3), predicate="intersects"):
            if j > i:
                l = g.buffer(.3).intersection(G[j].exterior).length
                if l > 3 and (vivos[i]["plantas"] == vivos[j]["plantas"] or abs(np.median(vivos[i]["z"]) - np.median(vivos[j]["z"])) < 1.3):
                    # ¿a qué altura llega cada tejado a la junta?
                    q = shapely.get_coordinates(shapely.segmentize(g.buffer(.3).intersection(G[j].exterior), 1.0))
                    za, zb = [altura(w["planos"], q) if w["planos"] else np.full(len(q), w["alero"]) for w in (ficha(vivos[i]["r"][0], g), ficha(vivos[j]["r"][0], G[j]))]
                    pares.append((float(np.median(np.abs(za - zb))), i, int(j)))
    pares.sort()
    juntos = 0
    for dif, i, j in pares:
        a, b = raiz(i), raiz(j)
        if a == b or dif > .75 or len(grupo[a]) + len(grupo[b]) > 40:
            continue
        ga, gb = [vivos[k] for k in grupo[a]], [vivos[k] for k in grupo[b]]
        P = np.concatenate([t["P"] for t in ga + gb])
        z = np.concatenate([t["z"] for t in ga + gb])
        u = shapely.union_all([t["g"].buffer(.05, join_style="mitre") for t in ga + gb])
        u = max(K.partes(u), key=lambda q: q.area)
        q = min(prueba(P, z, u, direccion(u)), key=lambda r: r[0])
        # juntas valen más que separadas (la nota ya cuenta los números que se ahorran)
        if q[0] < nota_g[a][0] + nota_g[b][0] - 1:
            padre[b] = a
            grupo[a] += grupo.pop(b)
            nota_g[a] = q
            nota_g.pop(b)
            juntos += 1
    # una casa que sale distinta a la de al lado, con los mismos pisos y casi la misma planta: si el tejado del vecino le va igual de bien, es ese
    cambian = 0
    for _ in range(2):
        for i, t in enumerate(vivos):
            a = raiz(i)
            if len(grupo[a]) > 1:
                continue
            g = G[i]
            for j in R.query(g.buffer(.3), predicate="intersects"):
                b = raiz(j)
                if b == a or vivos[j]["plantas"] != t["plantas"] or not .6 < g.area / G[j].area < 1.6 or g.buffer(.3).intersection(G[j].exterior).length < 3:
                    continue
                q = nota_g[b]
                if q[2] == "plano" or (nota_g[a][2] == q[2] and abs(nota_g[a][3] @ q[3]) > .98 and abs(nota_g[a][4]["z"] - q[4]["z"]) < .15):
                    continue
                w = con_molde(t["P"], t["z"], q, g)
                if w[0] < nota_g[a][0] + 3 and w[1] < .45:
                    nota_g[a] = w
                    cambian += 1
                    break
    print("casas que toman el tejado de su vecina:", cambian)
    # casas gemelas: misma planta y mismos pisos a menos de 250 m. Si la mayoría de las gemelas lleva otro tejado y a esta le va casi igual, es ese
    def talla(g):
        w = g.minimum_rotated_rectangle.exterior.coords
        a, b = sorted((math.dist(w[0][:2], w[1][:2]), math.dist(w[1][:2], w[2][:2])))
        return a, b, g.area
    TA = [talla(g) for g in G]
    cen = np.array([[g.centroid.x, g.centroid.y] for g in G])
    gemelas = 0
    for i, t in enumerate(vivos):
        a = raiz(i)
        if len(grupo[a]) > 1 or TA[i][2] < 25:
            continue
        l = [j for j in np.nonzero(np.hypot(*(cen - cen[i]).T) < 250)[0] if j != i and vivos[j]["plantas"] == t["plantas"] and all(abs(p - q) < .06 * q + .1 for p, q in zip(TA[j], TA[i]))
             and abs(math.sin(vivos[j]["th"] * 2 - t["th"] * 2)) < .15]
        if len(l) < 2:
            continue
        tipos = Counter(nota_g[raiz(j)][2] for j in l)
        tipo, veces = tipos.most_common(1)[0]
        if tipo == "plano" or veces < .6 * len(l) or nota_g[a][2] == tipo:
            continue
        mejor = None
        for j in l:
            q = nota_g[raiz(j)]
            if q[2] == tipo and tipo == "dos_aguas":
                v = q[3]
                d = dict(q[4], m=q[4]["m"] + float((cen[i] - cen[j]) @ v))
                w = con_molde(t["P"], t["z"], (*q[:4], d), G[i])
                if mejor is None or w[0] < mejor[0]:
                    mejor = w
        if mejor and mejor[0] < nota_g[a][0] + 8 and mejor[1] < .5:
            nota_g[a] = mejor
            gemelas += 1
    print("casas que toman el tejado de sus gemelas:", gemelas)
    # los trozos que no caben en un solo tejado
    piezas = {}
    for i, t in enumerate(vivos):
        a = raiz(i)
        q = nota_g[a]
        e = np.abs((altura(ficha(q, t["g"])["planos"], t["P"]) if q[2] != "plano" else q[4]["z"]) - t["z"])
        if len(t["z"]) < 14 or (np.percentile(e, 80) < .3 and np.percentile(e, 92) < .7):
            continue
        ve = [G[j] for j in R.query(t["g"].buffer(.3), predicate="intersects") if j != i and vivos[j]["plantas"] > t["plantas"]]
        w = a_piezas(t, ve)
        if w:
            piezas[i] = w
    print("trozos partidos en piezas:", len(piezas), "->", sum(len(w) for w in piezas.values()), "piezas")
    sal = {}
    for a, l in grupo.items():
        for i in l:
            t = vivos[i]
            f = ficha(nota_g[a], t["g"])
            q = t["g"].centroid
            suelo = float(Z(np.array([q.x]), np.array([q.y]))[0])
            r = dict(tejado=f["tejado"], alero=round(f["alero"] - suelo, 2), cumbrera=None if f["cumbrera"] is None else round(f["cumbrera"] - suelo, 2),
                     caida=None if f["caida"] is None else round(f["caida"], 1), puntos=len(t["z"]), juntas=len(l), error=round(f["error"], 2))
            if f["planos"]:
                r["planos"] = [[round(float(v[0]), 5), round(float(v[1]), 5), round(float(v[2]), 3)] for v in f["planos"]]
            sal[t["id"]] = r
            if i in piezas:
                r["piezas"] = []
                for g_, q_ in piezas[i]:
                    f = ficha(q_, g_)
                    w = dict(poligono=[[round(x, 2), round(y, 2)] for x, y in np.asarray(shapely.orient_polygons(g_).exterior.coords)[:-1, :2]], tejado=f["tejado"], alero=round(f["alero"] - suelo, 2),
                             cumbrera=None if f["cumbrera"] is None else round(f["cumbrera"] - suelo, 2), caida=None if f["caida"] is None else round(f["caida"], 1), error=round(f["error"], 2))
                    if f["planos"]:
                        w["planos"] = [[round(float(v[0]), 5), round(float(v[1]), 5), round(float(v[2]), 3)] for v in f["planos"]]
                    r["piezas"].append(w)
    for t in trozos:
        if t.get("sin"):
            sal[t["id"]] = {"sin_laser": t["sin"]}
    fh = os.path.join(c.BAJADO, "limpio", sys.argv[sys.argv.index("--sale") + 1] if "--sale" in sys.argv else "alturas.json")
    if "--suma" in sys.argv:                                     # lo ya medido en otra zona se queda como está
        sal_todo = dict(sal, **c.lee_json(fh))
    c.guarda_json(fh, sal_todo if "--suma" in sys.argv else sal, separators=(",", ":"))
    v = [q for q in sal.values() if "tejado" in q]
    print(Counter(q["tejado"] for q in v), "| ajustadas en grupo", sum(q["juntas"] > 1 for q in v), "| error p50 y p90", np.percentile([q["error"] for q in v], [50, 90]).round(2))
    print("alero p5..p95", np.percentile([q["alero"] for q in v], [5, 25, 50, 75, 95]).round(2), "| cumbrera menos alero", np.percentile([q["cumbrera"] - q["alero"] for q in v if q["cumbrera"]], [5, 25, 50, 75, 95]).round(2))

    e = []
    for i, t in enumerate(vivos):
        if i in piezas:
            for g_, q_ in piezas[i]:
                m = shapely.contains_xy(g_, t["P"][:, 0], t["P"][:, 1])
                if m.any():
                    e += np.abs((altura(ficha(q_, g_)["planos"], t["P"][m]) if q_[2] != "plano" else q_[4]["z"]) - t["z"][m]).tolist()
        else:
            q = nota_g[raiz(i)]
            e += np.abs((altura(ficha(q, t["g"])["planos"], t["P"]) if q[2] != "plano" else q[4]["z"]) - t["z"]).tolist()
    print("lo escrito contra los puntos: error mediano %.2f, p80 %.2f, p90 %.2f" % tuple(np.percentile(e, [50, 80, 90])))
    # prueba: se ajusta con 2 de cada 3 puntos y se mide en el tercero
    rng = np.random.default_rng(3)
    con, plano, nn = [], [], 0
    for t in vivos:
        if len(t["z"]) < 12:
            continue
        m = rng.random(len(t["z"])) < .667
        if m.sum() < 7 or (~m).sum() < 3:
            continue
        q = min(prueba(t["P"][m], t["z"][m], t["g"], t["th"]), key=lambda r: r[0])
        f = ficha(q, t["g"])
        z_ = altura(f["planos"], t["P"][~m]) if f["planos"] else np.full((~m).sum(), f["alero"])
        con += np.abs(z_ - t["z"][~m]).tolist()
        plano += np.abs(np.median(t["z"][m]) - t["z"][~m]).tolist()
        nn += 1
    print("puntos no usados de", nn, "trozos: error mediano %.2f m (p80 %.2f); si todo fuera plano %.2f (p80 %.2f)" % (np.median(con), np.percentile(con, 80), np.median(plano), np.percentile(plano, 80)))
