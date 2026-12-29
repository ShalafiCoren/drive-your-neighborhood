# -*- coding: utf-8 -*-
"""Las montañas de sal y las naves de la salinera.

Falta: las balsas rosas, las motas de piedra, la barandilla de madera y la torre eléctrica. De cerca, algún conito de la punta de un lomo enseña la base y las naves van sin detalle.
De lejos, la tierra asoma hasta 28 cm en dos montones viejos del sur y del este. Los montones viejos no están en la ficha: se añaden para tapar el terreno.

La carretera pasa a más de 400 m, así que lo que se ve es la malla de lejos.
El terreno del mapa ya trae los montones que midió el láser en 2009, hasta 6 m: no se puede excavar, así que la sal los cubre (medio metro por encima).
mirar\\z_salinas.npz: ese terreno a 1 m, desde (3880, -120), con el cero en el suelo del sitio.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from obra import *  # noqa: E402,F403
import shapely  # noqa: E402
from mathutils.geometry import delaunay_2d_cdt  # noqa: E402
from shapely.geometry import MultiPoint  # noqa: E402
from shapely.ops import polylabel  # noqa: E402

baja()
A = pedido()
p = Pieza("salinas", (4015.0, 60.0))
for v in p.f["volumenes"]:                                                  # las paredes empiezan bajo el suelo, no a 20 o 60 cm
    if v["que"] == "prisma":
        v["z"][0] = 0.
o = Obra(p, salta={"monton", "nave del sur, tejado"}, lejos=False)
M, L, C = p.casas, p.lejos, p.f["colores"]
Z = np.array([0, 0, 1.])
CENTRO = np.array([4015., 60.])

# ---------------------------------------------------------------- el terreno
with np.load(os.path.join(SITIOS, "mirar", "z_salinas.npz")) as q:
    TZ, X0, Y0 = q["z"].astype(float), float(q["x0"]), float(q["y0"])


def suelo(x, y):
    x, y = np.asarray(x, float) - X0, np.asarray(y, float) - Y0
    i, j = np.clip(np.floor(x).astype(int), 0, TZ.shape[1] - 2), np.clip(np.floor(y).astype(int), 0, TZ.shape[0] - 2)
    u, w = np.clip(x - i, 0, 1), np.clip(y - j, 0, 1)
    return (TZ[j, i] * (1 - u) + TZ[j, i + 1] * u) * (1 - w) + (TZ[j + 1, i] * (1 - u) + TZ[j + 1, i + 1] * u) * w


# los montones del láser: caja donde buscarlos y altura desde la que son sal
BULTOS = [((3890, 55, 3966, 122), .70), ((4040, 145, 4070, 184), 1.30), ((4098, -58, 4172, 52), 1.15), ((4056, -44, 4106, 38), .85), ((4128, -78, 4185, 6), 1.15), ((4130, -119, 4160, -80), 1.6)]


def bultos():
    r = []
    for (x0, y0, x1, y1), z in BULTOS:
        c = [box(x - .5, y - .5, x + .5, y + .5) for y in np.arange(y0, y1 + 1.) for x in np.arange(x0, x1 + 1.) if suelo(x, y) > z]
        r += [Polygon(q.exterior).simplify(.9) for q in poligonos(unary_union(c).buffer(1.2).buffer(-1.0), 40.)]
    return r


# ---------------------------------------------------------------- la sal
CONOS = {"montaña grande": (1,), "montaña segunda": (0,), "monton del este": (0, 1)}      # la punta (0 oeste, 1 este) en que cada lomo acaba en medio cono; la otra cae lisa o cortada


class Monton:
    def __init__(s, v):
        s.v, s.z1 = v, v["z"][1]
        s.zv, s.col = v.get("valle_z", s.z1), C[v["color"]]
        s.lomos = [np.array(l, float) for l in v.get("lomos") or []]
        s.arriba = Polygon(v["arriba"]).buffer(0) if v.get("arriba") else MultiPoint([tuple(q) for l in s.lomos for q in l]).convex_hull if s.lomos else None
        s.P = Polygon(v["poligono"]).buffer(0)
        if s.arriba is not None:                                            # el pie, a no más de 14 m de la cima: si no, la ladera sale tendida
            s.P = s.P.intersection(s.arriba.buffer(14.))
        s.dm = s.P.exterior.distance(polylabel(s.P, .5))
        s.chata = "chata" in str(v.get("nota")) or "recogida" in v["nombre"]

    def z(s, x, y):
        q = shapely.points(x, y)
        d = np.where(shapely.contains_xy(s.P, x, y), shapely.distance(s.P.exterior, q), 0.)
        if s.arriba is not None:
            b = s.zv * (d / np.maximum(1e-6, d + shapely.distance(s.arriba, q))) ** 1.15
            D = np.array([shapely.distance(LineString(l), q) for l in s.lomos])
            a, e = np.array([l[0] for l in s.lomos])[D.argmin(0)], np.array([l[1] for l in s.lomos])[D.argmin(0)]
            k = ((np.asarray(x) - a[:, 0]) * (e - a)[:, 0] + (np.asarray(y) - a[:, 1]) * (e - a)[:, 1]) / np.sum((e - a) ** 2, 1)
            c = CONOS.get(s.v["nombre"], ())
            b = np.where((k > 1) & (1 in c) | (k < 0) & (0 in c), b * .28, b)        # entre cono y cono, el surco baja casi hasta el suelo
            b = np.maximum(b, np.minimum(s.z1 - .72 * D.min(0), 1.4 * d))              # cada lomo, una tienda de campaña
        elif s.chata:
            b = np.minimum(d * .70, s.z1 * (.92 + .08 * np.sin(np.asarray(x) * .5) * np.sin(np.asarray(y) * .43)))
        else:
            b = s.z1 * (1 - (1 - np.minimum(1, d / s.dm)) ** 1.35)
        return np.where(d > 0, b, 0.)


SAL = [Monton(v) for v in p.f["volumenes"] if v["que"] == "monton"]
VIEJOS = bultos()
DOMINIOS = [Polygon(q.exterior) for q in poligonos(unary_union([m.P for m in SAL] + VIEJOS).buffer(1.).buffer(-1.), 30.)]


def altura(x, y, capa=.50):
    """La sal encima de todo: lo que dice la ficha o, si el terreno sube más, medio metro sobre él."""
    h = np.max([m.z(x, y) for m in SAL], 0)
    return np.maximum(h, suelo(x, y) + capa)


def color(x, y, z):
    a = np.array([m.z(x, y) for m in SAL])
    r = np.array([rgb(m.col) for m in SAL] + [rgb(mezcla(C["sal"], C["sal_vieja"], .5))], float)
    c = r[np.where(a.max(0) > .1, a.argmax(0), len(SAL))]
    x, y = np.asarray(x), np.asarray(y)
    t_ = np.clip(1 - (z - suelo(x, y)) / 1.1, 0, 1) * .45 + .10 * np.clip(np.sin(x * .31 + 2 * np.sin(y * .17)) * np.sin(y * .27), 0, 1)
    return np.clip(c + (np.array(rgb(C["suelo_sal"])) - c) * t_[:, None], 0, 255)


def malla2(borde, puntos, aristas):
    """Triángulos de un contorno con puntos y aristas obligados dentro: (V, T, cuáles son del borde)."""
    V = [np.asarray(q, float) - CENTRO for q in borde] + [np.asarray(q, float) - CENTRO for q in puntos]
    n = len(borde)
    v_, _, f_, *_ = delaunay_2d_cdt([Vector(q) for q in V], [(a + n, b + n) for a, b in aristas], [list(range(n))], 1, 1e-3)
    P = np.array([(q.x, q.y) for q in v_], float) + CENTRO
    T = []
    for f in f_:
        for k in range(1, len(f) - 1):
            a, b, c = f[0], f[k], f[k + 1]
            s = (P[b] - P[a])[0] * (P[c] - P[a])[1] - (P[b] - P[a])[1] * (P[c] - P[a])[0]
            if abs(s) > 1e-4:
                T.append((a, b, c) if s > 0 else (a, c, b))
    return P, np.array(T)


def alza(dom, P, hondo):
    z = altura(P[:, 0], P[:, 1])
    b = shapely.distance(dom.exterior, shapely.points(P[:, 0], P[:, 1])) < .03
    return np.where(b, suelo(P[:, 0], P[:, 1]) - hondo, z)


def con_aristas(M, P, T, col, grados):
    """Mete una malla con la normal suave salvo donde el doblez pasa de `grados`."""
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    u = n / np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]
    de = [[] for _ in P]
    for i, t_ in enumerate(T):
        for a in t_:
            de[a].append(i)
    k = math.cos(math.radians(grados))
    N = np.array([uni(sum(n[j] for j in de[a] if u[j] @ u[i] > k)) for i, t_ in enumerate(T) for a in t_])
    M.mete(P[T.ravel()], np.arange(len(T) * 3).reshape(-1, 3), N, P[T.ravel()][:, :2], col[T.ravel()], ENLUCIDO)


def crestas(dom, paso=None):
    """Los lomos y los surcos de este contorno: puntos y aristas. paso=None: solo las puntas."""
    pts, ar = [], []
    for m in SAL:
        if not m.lomos or not dom.contains(m.P.representative_point()):
            continue
        l = [q for q in m.lomos]
        for q in l + [(a + b) / 2 for a, b in zip(l[:-1], l[1:])]:
            n = 1 if paso is None else max(1, int(round(np.hypot(*(q[1] - q[0])) / paso)))
            k = len(pts)
            pts += [q[0] + (q[1] - q[0]) * i / n for i in range(n + 1)]
            ar += [(k + i, k + i + 1) for i in range(n)]
    return pts, ar


def rejilla(dom, g):
    x0, y0, x1, y1 = dom.bounds
    q = np.array([(x + (g / 2 if k % 2 else 0), y) for k, y in enumerate(np.arange(y0, y1, g * .87)) for x in np.arange(x0, x1, g)])
    q = q + np.random.default_rng(3).uniform(-.18, .18, q.shape) * g
    d = dom.buffer(-g * .45)
    return q[shapely.contains_xy(d, q[:, 0], q[:, 1])]


def sal_cerca(M, dom, g=2.5):
    borde = [dom.exterior.interpolate(i / k, normalized=True).coords[0] for k in [max(8, int(dom.exterior.length / 2.6))] for i in range(k)]
    dom2 = Polygon(borde)
    pts, ar = crestas(dom, 2.1)
    q = rejilla(dom2, g)
    if pts:
        a = np.array(pts)
        q = q[np.array([np.min(np.hypot(*(a - v).T)) > 1.25 for v in q])]
    P, T = malla2(borde, pts + list(q), ar)
    z = alza(dom2, P, .4)
    r = np.random.default_rng(8)
    z = z + np.where(z > suelo(P[:, 0], P[:, 1]) + 1., r.uniform(-.10, .10, len(z)), 0.)
    con_aristas(M, np.c_[P, z], T, color(P[:, 0], P[:, 1], z), 34)


def sal_lejos(L, dom, tope, borde_t=2.4):
    """Pocos triángulos: el contorno, las puntas de lomos y surcos, y luego el punto que peor queda, hasta el tope."""
    d = dom.buffer(1.3).simplify(borde_t)                                   # un poco más ancho: que no asome la tierra por el pie
    borde = anillo(Polygon(d.exterior).exterior)
    d = Polygon(borde)
    pts, ar = crestas(dom)
    q = rejilla(d, 2.2)
    H_, SU = altura(q[:, 0], q[:, 1]), suelo(q[:, 0], q[:, 1])
    while True:
        P, T = malla2(borde, pts, ar)
        z = alza(d, P, .6)
        if len(T) >= tope:
            break
        a, b, c = (P[T[:, k]] for k in range(3))
        de = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]
        r = q[:, None] - a[None]
        u = (r[..., 0] * (c - a)[:, 1] - r[..., 1] * (c - a)[:, 0]) / de
        w = ((b - a)[:, 0] * r[..., 1] - (b - a)[:, 1] * r[..., 0]) / de
        den = (u >= -1e-6) & (w >= -1e-6) & (u + w <= 1 + 1e-6)
        i = den.argmax(1)
        k = np.arange(len(q))
        zt = z[T[i, 0]] * (1 - u[k, i] - w[k, i]) + z[T[i, 1]] * u[k, i] + z[T[i, 2]] * w[k, i]
        e = np.where(den.any(1), H_ - zt, 0.)
        e = np.where(e > 0, e, -.5 * e) + 4 * np.maximum(0, SU + .15 - np.where(den.any(1), zt, 99.))      # lo que más pesa: que no asome la tierra
        m = int(e.argmax())
        if e[m] < .40:
            break
        pts.append(q[m])
        q, H_, SU = np.delete(q, m, 0), np.delete(H_, m), np.delete(SU, m)
    con_aristas(L, np.c_[P, z], T, color(P[:, 0], P[:, 1], z), 24)
    return len(T)


def conitos(M):
    """La fila de conitos que deja la cinta en cada lomo: medio metro en la segunda, menos en la grande."""
    r = np.random.default_rng(5)
    for m, h, paso in ((SAL[0], .34, 2.3), (SAL[1], .52, 1.7)):
        for l in m.lomos:
            n = int(np.hypot(*(l[1] - l[0])) / paso)
            for i in range(n + 1):
                c = l[0] + (l[1] - l[0]) * i / max(1, n) + r.normal(0, .12, 2)
                z, k = float(altura(c[:1], c[1:])[0]), h * r.uniform(.7, 1.2)
                M.torno(c, [(k * 1.5, z - 1.25 * k - .1), (0., z + k)], mezcla(C["sal"], C["sal_vieja"], r.uniform(0, .5)), ENLUCIDO, 5, duro=None)


# ---------------------------------------------------------------- las naves
def paredes_(M, P, z0, z1, col, sin=()):
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        if not any(np.hypot(*((a + b) / 2 - q)) < .3 for q in sin):
            w = float(np.hypot(*(b - a)))
            M.quad((*a, z0), (*b, z0), (*b, z1), (*a, z1), col, ENLUCIDO, [(0, z0), (w, z0), (w, z1), (0, z1)])


def naves_lejos(L):
    V = [v for v in p.f["volumenes"] if v["que"] in ("prisma", "dos_aguas")]
    g = [antihorario(v["poligono"]) for v in V if v["nombre"] == "almacen grande, paredes"]
    m = [(q[i] + q[(i + 1) % 4]) / 2 for q in g for i in range(4)]
    m += [np.array([3978.98, 341.08])] * 2                                  # y la que comparten la nave larga y la del norte
    dentro = [a for i, a in enumerate(m) if sum(np.hypot(*(a - b)) < .3 for b in m) > 1]                       # las medianeras del almacén no se ven
    for v in V:
        if v["que"] == "prisma":
            P = antihorario(v["poligono"])
            paredes_(L, P, -.5, v["z"][1], C[v["color"]], dentro)
            if v.get("techo"):
                L.poli([(*q, v["z"][1]) for q in P], C[v["techo"]], LISO, Z)
        else:
            tejado(L, v["poligono"], *v["z"], v["cumbrera"], v["alero"], C[v["teja"]], C[v["color"]], mat=LISO, fino=False)
    ventanas(L, ("nave larga por el este",))


def ventanas(L, cuales):
    """Las filas de ventanas, pintadas: cada una, un panel 2 cm por delante."""
    for c in p.f["caras"]:
        if c["nombre"] in cuales:
            P = Plano(*c["linea"])
            for q in c["piezas"]:
                P.panel(L, q["x"], q["z"], -.02, q["color"], LISO)


def silos(M, lados, cerca):
    c, d, e = np.array([4070., 88.]), rumbo(24), rumbo(114)
    for x, y, r, z in ((-1.2, -1.1, 1.15, 11.0), (-1.2, 1.4, 1.15, 10.6), (1.4, .1, 1.35, 9.6))[:3 if cerca else 2]:
        q = c + d * x + e * y
        M.torno(q, [(r, -.3), (r, z - .8), (.0 if lados < 9 else .25, z)], C["chapa"], LISO, lados, duro=40)
    if cerca:
        for x, y in ((-2.4, -2.4), (-2.4, 2.4), (2.4, 2.4), (2.4, -2.4)):
            q = c + d * x + e * y
            M.barra((*q, -.3), (*q, 8.2), .09, C["hierro"], HIERRO, 5)
        for a, b in (((-2.4, -2.4), (-2.4, 2.4)), ((-2.4, 2.4), (2.4, 2.4)), ((2.4, 2.4), (2.4, -2.4)), ((2.4, -2.4), (-2.4, -2.4))):
            for z in (4.2, 8.2):
                M.barra((*(c + d * a[0] + e * a[1]), z), (*(c + d * b[0] + e * b[1]), z), .07, C["hierro"], HIERRO, 5)


def cintas(M, cerca):
    for q in p.f["sueltos"]:
        if q["que"] == "cinta de la sal":
            a, b = np.array(q["de"]), np.array(q["a"])
            M.barra(a, b, q["grueso"] / 2, C["hierro"], HIERRO, 4 if cerca else 3, duro=30, tapas=cerca)
            if cerca:
                s = uni(np.cross(b - a, Z))
                for k in (.12, .45, .8):
                    c = a + (b - a) * k
                    for l in (-1, 1):
                        M.barra((*(c + s * l * .9)[:2], float(suelo(c[0], c[1])) - .3), c + s * l * .3, .06, C["hierro"], HIERRO, 5)


# ---------------------------------------------------------------- se monta
n = 0
for dom in sorted(DOMINIOS, key=lambda q: -q.area):
    m = [q.v["nombre"] for q in SAL if dom.contains(q.P.representative_point())]
    lom = sum(len(q.lomos) for q in SAL if dom.contains(q.P.representative_point()))
    tope = 20 + 7 * lom + dom.area / 65 * (.68 if lom > 9 else .78 if lom else 1.10 if not m else .55) if dom.area > 700 else 30
    k = sal_lejos(L, dom, tope)
    n += k
    print("SAL %5.0f m2  %3d de lejos  %s" % (dom.area, k, ", ".join(m) or "montón viejo del láser"))
print("LEJOS, sal", n)
naves_lejos(L)
silos(L, 5, False)
cintas(L, False)
print("LEJOS", L.tris)
for dom in DOMINIOS:
    sal_cerca(M, dom)
print("CERCA, sal", M.tris)
conitos(M)
silos(M, 14, True)
cintas(M, True)
v = next(q for q in p.f["volumenes"] if q["nombre"] == "nave del sur, tejado")
tejado(M, v["poligono"], *v["z"], v["cumbrera"], v["alero"], C["chapa"], C["cal"], mat=LISO)
o.todo(sueltos_sin=("cinta de la sal", "silos", "barandilla de madera", "torre electrica"))
print("CERCA", M.tris)

# ¿asoma el terreno por encima de la sal?
for nombre, malla in (("lejos", L), ("cerca", M)):
    a = malla.arbol()
    for dom in DOMINIOS:
        q = rejilla(dom, 1.5)
        q = q[shapely.contains_xy(dom.buffer(-1.6), q[:, 0], q[:, 1])]
        z = np.array([(a.ray_cast(Vector((*c, 40.)), Vector((0, 0, -1)))[0] or Vector((0, 0, -9))).z for c in q])
        d = z - suelo(q[:, 0], q[:, 1])
        if len(d) and d.min() < .05:
            i = int(d.argmin())
            print("ASOMA %s: %.2f m en (%.0f, %.0f), %.0f %% de los puntos" % (nombre, -d[i], *q[i], 100 * np.mean(d < .05)))
p.guarda(sombra="rapido" not in A)

FOTOS = {"a": ((3935.0, 5.0), (4000.0, 45.0, 4.0), 75, 3.0), "b": ((4035.0, 150.0), (4015.0, 60.0, 4.0), 75, 4.0), "c": ((4110.0, -75.0), (4085.0, 10.0, 3.0), 75, 6.0), "d": ((3900.0, -70.0), (4010.0, 40.0, 5.0), 60, 20.0), "e": ((4030.0, 420.0), (4020.0, 200.0, 4.0), 60, 5.0), "f": ((4062.0, 48.0), (4030.0, 40.0, 3.0), 85, 7.0), "g": ((4012.0, 330.0), (3985.0, 300.0, 3.5), 75, 3.0)}
if "foto" in A:
    for modo, cual in (("cerca", ("casas", "calado", "suelo")), ("lejos", ("lejos",))):
        if modo not in A:
            continue
        p.escena(cual=cual, suelo="#a99f92", fuerza=2.3, cielo=.55)
        q = Malla()                                                         # el terreno de verdad, solo para la foto
        x, y = np.arange(0, TZ.shape[1], 3), np.arange(0, TZ.shape[0], 3)
        i, j = np.meshgrid(x, y)
        w = len(x)
        T = np.array([f for b in range(len(y) - 1) for a in range(w - 1) for f in ((b * w + a, b * w + a + 1, (b + 1) * w + a + 1), (b * w + a, (b + 1) * w + a + 1, (b + 1) * w + a))])
        q.mete(np.c_[i.ravel() + X0, j.ravel() + Y0, TZ[j.ravel(), i.ravel()]], T, (0, 0, 1.), None, "#a58f74", ENLUCIDO)
        p._objeto("plantas", q.junta())
        for k, (desde, mira, campo, ojo) in FOTOS.items():
            if k in A:
                p.foto(os.path.join(SITIOS, "mirar", "salinas_%s_%s.jpg" % (modo, k)), desde, mira=mira, campo=campo, ojo=ojo, tam=(1200, 600))
        for i, v in enumerate(p.f["vistas"]):
            if str(i) in A:
                p.foto(os.path.join(SITIOS, "mirar", "salinas_%s_%d.jpg" % (modo, i)), v["desde"], v["rumbo"], v["cabeceo"], 30 if "tele" in A else v["campo"], v["ojo"], tam=(1400, 500))
