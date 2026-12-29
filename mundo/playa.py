# -*- coding: utf-8 -*-
"""El paseo y la playa: lo que trae datos\\calles\\playa.json (barrio-datos). Suelos con su cota, muros que bajan al mar, muelles de tablas sobre pilotes, casetas, barcas, sombrillas, bancos y juegos.
Se llama desde haz_teselas.py, que presta sus piezas (H = sus nombres). M = lo de cerca; F = lo mismo para verlo de lejos."""
import json
import math
import os

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box

DEL_SUELO = ("arena", "paseo", "caucho", "hormigon")                       # se quitan de la foto aerea y llevan material propio


def lee(datos):
    if not hasattr(lee, "j"):
        lee.j = []
        d = os.path.join(datos, "calles")
        for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if n.endswith(".json"):
                with open(os.path.join(d, n), encoding="utf-8") as f:
                    j = json.load(f)
                if isinstance(j, dict) and j.get("nivel_del_agua") is not None:
                    lee.j.append(j)
        p = os.path.join(datos, "mar.json")
        lee.orilla = None
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                m = json.load(f)
            lee.orilla = shapely.unary_union([LineString(q) for q in m["orilla"] if len(q) > 1])
            lee.nivel = float(m.get("nivel") or 0)
    return lee.j


def sin_plantas(datos, cuadro=None):
    """Donde no crece nada que no este medido: el mar, la arena, el paseo, los muelles y el suelo de los juegos."""
    if not hasattr(sin_plantas, "g"):
        l = [zona(q).buffer(.6) for j in lee(datos) for q in j.get("suelos") or [] if q["que"] not in ("parque", "arena_sumergida") and q.get("zona") and len(q["zona"]) > 2]
        p = os.path.join(datos, "mar.json")
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                m = json.load(f)
            l += [Polygon(q[0], [h for h in q[1:] if len(h) > 2]).buffer(0).buffer(1.2) for q in m["poligonos"]]
        sin_plantas.g = shapely.unary_union(l) if l else Polygon()
    return sin_plantas.g if cuadro is None else sin_plantas.g.intersection(cuadro)


def zona(q):
    z = q["zona"]
    g = Polygon(z if not isinstance(z[0][0], (list, tuple)) else z[0], [h for h in q.get("huecos") or [] if len(h) > 2])
    return g if g.is_valid else g.buffer(0)


def suelos(datos, cuadro):
    """[(poligono recortado a la tesela, dato)] de lo que va con material propio."""
    s = []
    for j in lee(datos):
        for q in j.get("suelos") or []:
            if q["que"] in DEL_SUELO and q.get("zona") and len(q["zona"]) > 2:
                g = zona(q)
                if g.intersects(cuadro):
                    s.append((g.intersection(cuadro), q))
    return s


def tris(g):
    q = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(g))).reshape(-1, 4, 2)[:, :3]
    a = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])
    q[a < 0] = q[a < 0][:, ::-1]
    return q


def pinta_suelos(H, M, Z, t, lista):
    """Lo que va pegado al suelo (lo de la clase `suelo`)."""
    x0, y0 = t[0] * H.L, t[1] * H.L
    for g, q in lista:
        que, col = q["que"], H.rgb(q.get("color") or "#a8a294")
        if que == "arena":                                                # mojada junto al agua: va en el alfa del color
            T = H.trocea(shapely.segmentize(g, 4.), x0, y0, 5.)
            if not len(T):
                continue
            v = T.reshape(-1, 2)
            z = Z(v[:, 0], v[:, 1]) + .02
            d = shapely.distance(lee.orilla, shapely.points(v)) if lee.orilla is not None else np.full(len(v), 99.)
            w = np.clip(d / 5., 0, 1)
            k = len(v)
            e = 1.
            n = np.c_[-(Z(v[:, 0] + e, v[:, 1]) - Z(v[:, 0] - e, v[:, 1])) / 2, -(Z(v[:, 0], v[:, 1] + e) - Z(v[:, 0], v[:, 1] - e)) / 2, np.ones(k)]
            n /= np.linalg.norm(n, axis=1, keepdims=True)
            M.P += [tuple(p) for p in np.c_[v, z].tolist()]
            M.N += [tuple(p) for p in n.tolist()]
            M.U += [tuple(p) for p in v.tolist()]
            M.C += [(*col, int(a * 255)) for a in w]
            M.E += [(H.ARENA, 0, 0, 0)] * k
            M.T += [(M.n + i, M.n + i + 1, M.n + i + 2) for i in range(0, k, 3)]
            M.n += k
        elif q.get("macizo"):
            continue                                                       # las losas con cota propia las levanta losas()
        else:
            H.pon_suelo(M, Z, H.trocea(g, x0, y0, 5.), True, H.ACERA, col, 7, None, 0 if q.get("material") == "baldosa" else 1)


def altura_en(P, zs, x, y):
    """La cota de una losa en un punto: la del borde mas cercano."""
    if not isinstance(zs, (list, tuple)):
        return float(zs)
    d = np.hypot(P[:, 0] - x, P[:, 1] - y)
    k = np.argsort(d)[:3]
    w = 1 / np.maximum(.2, d[k])
    return float((np.array(zs)[k] * w).sum() / w.sum())


def tubo(M, H, a, b, r0, r1, col, mat, sem=0, lados=6):
    """Un palo de a hasta b."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    l = np.linalg.norm(d)
    d = d / max(1e-6, l)
    s = np.cross(d, [0, 0, 1.]) if abs(d[2]) < .95 else np.array([1., 0, 0])
    s /= np.linalg.norm(s)
    m = np.cross(d, s)
    for i in range(lados):
        c0, c1 = 2 * math.pi * i / lados, 2 * math.pi * (i + 1) / lados
        n0, n1 = s * math.cos(c0) + m * math.sin(c0), s * math.cos(c1) + m * math.sin(c1)
        P = [a + n0 * r0, b + n0 * r1, b + n1 * r1, a + n1 * r0]
        nn = (n0 + n1) / np.linalg.norm(n0 + n1)
        if np.cross(P[1] - P[0], P[2] - P[0]) @ nn < 0:
            P = P[::-1]
        M.quad(*[tuple(p) for p in P], [(0, 0), (l, 0), (l, .1), (0, .1)], col, mat, sem, n=tuple(nn))


def cono(M, c, r, h, col, mat, sem=0, lados=10, rayas=None, caida=.0):
    """Un tejadillo de sombrilla."""
    c = np.array(c, float)
    for i in range(lados):
        a0, a1 = 2 * math.pi * i / lados, 2 * math.pi * (i + 1) / lados
        p0, p1 = c + [math.cos(a0) * r, math.sin(a0) * r, 0], c + [math.cos(a1) * r, math.sin(a1) * r, 0]
        n = np.cross(p1 - p0, c + [0, 0, h] - p0)
        n /= np.linalg.norm(n)
        k = rayas if rayas and i % 2 else col
        M.tris([tuple(p0), tuple(p1), tuple(c + [0, 0, h])], [(0, 1, 2)], tuple(n), [(0, 0), (.6, 0), (.3, 1)], k, mat, sem)
        M.tris([tuple(p1), tuple(p0), tuple(c + [0, 0, h - .03])], [(0, 1, 2)], tuple(-n), [(0, 0), (.6, 0), (.3, 1)], tuple(int(v * .7) for v in k), mat, sem)
        if caida:
            q0, q1 = p0 - [0, 0, caida], p1 - [0, 0, caida]
            m = np.array([math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0])
            M.quad(tuple(q0), tuple(q1), tuple(p1), tuple(p0), [(0, 0), (.6, 0), (.6, caida), (0, caida)], k, mat, sem, n=tuple(m))


def losas(H, M, F, Z, datos, t, sem=0):
    """Paseo de hormigon con su muro al mar, muelles y pasarelas de tablas con sus pilotes."""
    cuadro = box(t[0] * H.L, t[1] * H.L, t[0] * H.L + H.L, t[1] * H.L + H.L)
    for j in lee(datos):
        for q in j.get("suelos") or []:
            if not (q.get("macizo") or q["que"] in ("muelle", "pasarela")):
                continue
            g = zona(q)
            if not cuadro.contains(g.representative_point()) and not (q.get("macizo") and g.intersects(cuadro)):
                continue
            P, zs, col, canto, madera = np.array(g.exterior.coords)[:, :2], q.get("z", 1.2), H.rgb(q.get("color") or "#9c978a"), float(q.get("canto") or .3), q.get("material") == "madera"
            ln = np.array(q["linea"], float) if q.get("linea") else None
            if ln is not None and isinstance(zs, (list, tuple)):           # pasarela: baja en los primeros metros
                L_ = LineString(ln)
                baja = float(q.get("bajada") or L_.length)
                alt = lambda x, y: float(np.interp(L_.project(Point(x, y)), [0, baja, L_.length + .01], [zs[0], zs[-1], zs[-1]]))
            else:
                Zv = np.array(q["zona"], float) if isinstance(zs, (list, tuple)) else P
                alt = lambda x, y, Zv=Zv: altura_en(Zv, zs, x, y)
            gt = g.intersection(cuadro) if q.get("macizo") else g
            T = tris(shapely.segmentize(gt, 6.))
            if ln is not None:
                u = (ln[-1] - ln[0]) / np.hypot(*(ln[-1] - ln[0]))
            else:
                e = np.array(shapely.oriented_envelope(g).exterior.coords)
                a, b = e[1] - e[0], e[2] - e[1]
                u = (a if np.hypot(*a) > np.hypot(*b) else b)
                u = u / np.hypot(*u)
            for m in (M, F):
                v = T.reshape(-1, 2)
                uv = np.c_[v @ np.array([-u[1], u[0]]), v @ u]             # las tablas van de lado a lado
                m.tris([(x, y, alt(x, y)) for x, y in v], np.arange(len(v)).reshape(-1, 3).tolist(), (0., 0., 1.), uv.tolist(), col, H.TABLAS if madera else H.HORMIGON, sem)
                for g1 in shapely.get_parts(gt):
                    c = np.array(shapely.orient_polygons(shapely.segmentize(g1, 8.)).exterior.coords)
                    for a, b in zip(c[:-1], c[1:]):
                        W = math.hypot(*(b - a))
                        if W < .02 or q.get("macizo") and not g.exterior.distance(Point((a + b) / 2)) < .05:
                            continue
                        za, zb = alt(*a), alt(*b)
                        m.quad((a[0], a[1], za - canto), (b[0], b[1], zb - canto), (b[0], b[1], zb), (a[0], a[1], za), [(0, 0), (W, 0), (W, canto), (0, canto)], tuple(int(v_ * .82) for v_ in col), H.MADERA if madera else H.HORMIGON, sem)
            for x, y in q.get("pilotes") or []:
                z = alt(x, y)
                tubo(M, H, (x, y, -1.8), (x, y, z - .04), .13, .12, (92, 84, 72), H.MADERA, sem, 6)


def base(H, Z, datos, x, y, sobre=None):
    """A que altura se apoya algo en un sitio."""
    if sobre == "muelle":
        for j in lee(datos):
            l = [(zona(q).distance(Point(x, y)), q.get("z", 1.2)) for q in j.get("suelos") or [] if q["que"] == "muelle"]
            if l:
                z = min(l, key=lambda k: k[0])[1]
                return float(z if not isinstance(z, (list, tuple)) else z[0])
    p = Point(x, y)
    for j in lee(datos):
        for q in j.get("suelos") or []:
            if q.get("macizo") and zona(q).buffer(.3).contains(p):
                return altura_en(np.array(q["zona"], float), q["z"], x, y)
    x_, y_ = np.array([x]), np.array([y])
    return float(Z(x_, y_)[0] + Z.acera(x_, y_)[0])


def muros(H, M, F, Z, datos, t):
    cuadro = box(t[0] * H.L, t[1] * H.L, t[0] * H.L + H.L, t[1] * H.L + H.L)
    for j in lee(datos):
        for q in j.get("obras") or []:
            ln = LineString(q["linea"])
            if not ln.intersects(cuadro):
                continue
            col, an = H.rgb(q.get("color") or "#cfc6b6"), float(q.get("ancho") or .35)
            for g in shapely.get_parts(ln.intersection(cuadro)):
                if g.geom_type != "LineString" or g.length < .2:
                    continue
                c = np.array(shapely.segmentize(g, 6.).coords)
                for a, b in zip(c[:-1], c[1:]):
                    W = math.hypot(*(b - a))
                    if W < .05:
                        continue
                    u = (b - a) / W
                    n = np.array([u[1], -u[0]])
                    if q["que"] == "muro_mar":
                        z0, z1 = float(q.get("abajo") or -.5), float(q.get("arriba") or 2.)
                    else:
                        zs = [base(H, Z, datos, *(a + (b - a) * k)) for k in (.1, .9)]
                        z1 = max(zs) + float(q.get("alto") or .45)
                        z0 = min(zs) - (.9 if q["que"] == "murete" else .1)
                    for m in (M, F):
                        H.prisma(m, (a[0], a[1], z0), u, n, -.01, W + .01, -an / 2, an / 2, z0, z1, col, H.ENLUCIDO, 0, "fbdt", (225, 255))


def arriates(H, M, F, Z, datos, t):
    """El cerco de obra de cada arriate del paseo, con su tierra dentro: sin el, las matas parecian una caja de hojas puesta encima del bordillo."""
    import verdes
    for j in lee(datos):
        for q in j.get("arboles") or []:
            x, y = float(q.get("x") or 0), float(q.get("y") or 0)
            if not (t[0] * H.L <= x < t[0] * H.L + H.L and t[1] * H.L <= y < t[1] * H.L + H.L) or not verdes.es_arriate(q):
                continue
            R, g = float(q["copa"]) / 2 + .12, float(q.get("rumbo") or 0)
            a, b, u, v = R, R * .55 + .12, np.array([math.cos(g), -math.sin(g)]), np.array([math.sin(g), math.cos(g)])
            k = [np.array([x, y]) + u * i * a + v * j_ * b for i, j_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            z = [base(H, Z, datos, *p) for p in k]
            z0, z1 = min(z) - .25, max(z) + .24
            for p, w in zip(k, k[1:] + k[:1]):                            # de izquierda a derecha visto desde fuera
                W = float(np.hypot(*(w - p)))
                d = (w - p) / W
                n = np.array([d[1], -d[0]])
                for m in (M, F):
                    H.prisma(m, (p[0], p[1], z0), d, n, 0, W, 0, .14, z0, z1, H.rgb("#cfc8bb"), H.ENLUCIDO, 0, "fbdt", (225, 255))
            for m in (M, F):
                m.quad(*[(*p, z1 - .06) for p in k], [(0, 0), (2 * a, 0), (2 * a, 2 * b), (0, 2 * b)], H.rgb("#6e5a44"), H.HORMIGON, 0)


def casetas(H, M, F, Z, datos, t):
    cuadro = box(t[0] * H.L, t[1] * H.L, t[0] * H.L + H.L, t[1] * H.L + H.L)
    for j in lee(datos):
        for q in j.get("casetas") or []:
            g = shapely.orient_polygons(Polygon(q["poligono"]).buffer(0))
            if g.is_empty or not cuadro.contains(g.centroid):
                continue
            z, h, te, col = base(H, Z, datos, g.centroid.x, g.centroid.y, q.get("sobre")), float(q.get("alto") or 2.8), H.rgb(q.get("techo") or "#d8d3c9"), H.rgb(q.get("color") or q.get("techo") or "#e6e2d8")
            abierto = "toldo" in q["que"] or "carpa" in q["que"]
            e = np.array(shapely.oriented_envelope(g).exterior.coords)[:4]
            c = np.array(g.exterior.coords)
            for a, b in zip(c[:-1], c[1:]):
                W = math.hypot(*(b - a))
                if W < .2:
                    continue
                if abierto:                                                # lona sobre postes: solo el faldon de arriba
                    for m in (M, F):
                        m.quad((*a, z + h - .45), (*b, z + h - .45), (*b, z + h), (*a, z + h), [(0, 0), (W, 0), (W, .45), (0, .45)], te, H.TELA, 0)
                        m.quad((*b, z + h - .45), (*a, z + h - .45), (*a, z + h), (*b, z + h), [(0, 0), (W, 0), (W, .45), (0, .45)], te, H.TELA, 0)
                    tubo(M, H, (*a, z), (*a, z + h), .04, .04, (190, 192, 190), H.HIERRO)
                    continue
                u = (b - a) / W
                n = np.array([u[1], -u[0]])
                hu = [(W * .5 - min(1.1, W * .32), W * .5 + min(1.1, W * .32), 1.0, 2.1)] if W > 2.6 and "aseos" not in q["que"] else []      # el mostrador
                H.pared(M, tuple(a), tuple(b), z, z + h, hu, col, H.ENLUCIDO, 0)
                for x in hu:
                    k = lambda s, v, d: (a[0] + u[0] * s - n[0] * d, a[1] + u[1] * s - n[1] * d, z + v)
                    M.quad(k(x[0], x[2], .25), k(x[1], x[2], .25), k(x[1], x[3], .25), k(x[0], x[3], .25), [(0, 0), (x[1] - x[0], 0), (x[1] - x[0], 1.1), (0, 1.1)], (52, 50, 48), H.LISO, 0)
                    H.toldo(M, a, u, n, x[0] - .3, x[1] - x[0] + .6, z + 2.55, te, (241, 239, 233), 0, 1.1)
                F.quad((*a, z), (*b, z), (*b, z + h), (*a, z + h), [(0, 0), (W, 0), (W, h), (0, h)], col, H.ENLUCIDO, 0)
            if q.get("aguas") == 2 or "tejado" in q["que"]:                 # a dos aguas, teja o chapa roja
                a, b = e[1] - e[0], e[2] - e[1]
                if np.hypot(*a) < np.hypot(*b):
                    e = np.roll(e, -1, axis=0)
                    a, b = e[1] - e[0], e[2] - e[1]
                la, lb = np.hypot(*a), np.hypot(*b)
                ua, ub, v, al = a / la, b / lb, .35, lb * .22
                P = lambda s, d, y: (*(e[0] + ua * s + ub * d), z + h + y)
                pt = math.hypot(lb / 2 + v, al)
                for m in (M, F):
                    for d0, dm in ((-v, lb / 2), (lb + v, lb / 2)):
                        K = [P(-v, d0, -.1), P(la + v, d0, -.1), P(la + v, dm, al), P(-v, dm, al)]
                        nn = np.cross(np.subtract(K[1], K[0]), np.subtract(K[2], K[0]))
                        m.quad(*(K if nn[2] > 0 else [K[1], K[0], K[3], K[2]]), [(0, 0), (la, 0), (la, pt), (0, pt)], te, H.TEJA, 0)
                        m.quad(*(K[::-1] if nn[2] > 0 else [K[1], K[0], K[3], K[2]][::-1]), [(0, 0), (la, 0), (la, pt), (0, pt)], H.tono(te, .6), H.ENLUCIDO, 0)
                    for s, o in ((0, -1), (la, 1)):
                        K = [P(s, 0, -.02), P(s, lb, -.02), P(s, lb / 2, al)]
                        nn = np.cross(np.subtract(K[1], K[0]), np.subtract(K[2], K[0]))
                        w = np.array([*(ua * o), 0])
                        m.tris(K if nn @ w > 0 else K[::-1], [(0, 1, 2)], tuple(w), [(0, 0), (lb, 0), (lb / 2, al)], col, H.ENLUCIDO, 0)
            else:
                T = tris(g.buffer(.12, join_style="mitre"))
                v = T.reshape(-1, 2)
                pico = .9 if abierto else 0.
                ce = np.array([g.centroid.x, g.centroid.y])
                R = max(np.hypot(*(np.array(g.exterior.coords) - ce).T))
                if pico:                                                   # lona con pico en medio
                    r_ = np.array(g.exterior.coords)
                    for a, b in zip(r_[:-1], r_[1:]):
                        K = [(*a, z + h), (*b, z + h), (*ce, z + h + pico)]
                        nn = np.cross(np.subtract(K[1], K[0]), np.subtract(K[2], K[0]))
                        nn = nn / max(1e-6, np.linalg.norm(nn))
                        for m in (M, F):
                            m.tris(K, [(0, 1, 2)], tuple(nn), [(0, 0), (1, 0), (.5, 1)], te, H.TELA, 0)
                            m.tris(K[::-1], [(0, 1, 2)], tuple(-nn), [(0, 0), (1, 0), (.5, 1)], H.tono(te, .75), H.TELA, 0)
                else:
                    for m in (M, F):
                        m.tris([(x, y, z + h + .05) for x, y in v], np.arange(len(v)).reshape(-1, 3).tolist(), (0., 0., 1.), v.tolist(), te, H.HORMIGON, 0)


def barca(H, ms, q, z, r):
    """Casco por secciones, con su cubierta; motor, parabrisas o palo segun el tipo."""
    L, B, col, tipo = float(q.get("largo") or 5), float(q.get("ancho") or 2.1), H.rgb(q.get("color") or "#d8d8d2"), q.get("tipo") or "lancha"
    g = math.radians(float(q.get("rumbo") or 0))
    f, l = np.array([math.sin(g), math.cos(g), 0]), np.array([math.cos(g), -math.sin(g), 0])
    o = np.array([float(q["x"]), float(q["y"]), z])
    k = L / 5.2
    en = lambda s, d, y: tuple(o + f * s + l * d + np.array([0, 0, y]))
    franja = H.rgb(r.uno(["#2f4a7a", "#7a2f34", "#e8e6e0", "#e8e6e0", "#3a6a5a", "#22384f"]))

    def casco(cx, b, alto, col_):
        N = 9
        E = []
        for i in range(N):
            t = i / (N - 1)
            w = b / 2 * (.86 + .14 * min(1, t / .3)) * (1 if t < .5 else math.sqrt(max(0., 1 - ((t - .5) / .5) ** 2.4)))
            y = alto * (.78 + .42 * t * t)
            E.append((-L / 2 + L * t, max(w, .015), y))
        for a, c in zip(E[:-1], E[1:]):
            for s in (1, -1):
                q0, q1 = (a[0], a[1] * s, a[2]), (c[0], c[1] * s, c[2])
                m0, m1 = (a[0], a[1] * .86 * s, .06 * k), (c[0], c[1] * .72 * s, .10 * k)
                y0, y1 = (a[0], a[1] * .5 * s, -.16 * k), (c[0], c[1] * .3 * s, -.12 * k)
                for A, C, D, G, co in ((m0, m1, q1, q0, col_), (y0, y1, m1, m0, franja)):
                    P = [en(p[0], cx + p[1], p[2]) for p in (A, C, D, G)]
                    if s > 0:
                        P = P[::-1]
                    nn = np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0]))
                    if nn @ (l * s) < 0:
                        P = P[::-1]
                    for m in ms:
                        m.quad(*P, [(0, 0), (1, 0), (1, .4), (0, .4)], co, H.LISO, 0)
            P = [en(a[0], cx - a[1] * .9, a[2] - .05 * k), en(a[0], cx + a[1] * .9, a[2] - .05 * k), en(c[0], cx + c[1] * .9, c[2] - .05 * k), en(c[0], cx - c[1] * .9, c[2] - .05 * k)]
            if np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0]))[2] < 0:
                P = P[::-1]
            dentro = tipo in ("bote", "lancha") and a[0] < L * .12
            for m in ms:
                m.quad(*P, [(0, 0), (1, 0), (1, 1), (0, 1)], H.tono(col_, .62 if dentro else 1.03), H.LISO, 0)
        a = E[0]
        P = [en(a[0], cx + a[1], a[2]), en(a[0], cx - a[1], a[2]), en(a[0], cx - a[1] * .8, -.1 * k), en(a[0], cx + a[1] * .8, -.1 * k)]
        if np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0])) @ -f < 0:
            P = P[::-1]
        for m in ms:
            m.quad(*P, [(0, 0), (1, 0), (1, .5), (0, .5)], col_, H.LISO, 0)
        return E
    M = ms[0]
    if tipo == "catamaran":
        for s in (-1, 1):
            casco(s * B * .36, B * .26, .75 * k * .6, col)
        for m in ms:
            m.caja(en(0, 0, .52), tuple(f * L * .22), tuple(l * B * .36), (0, 0, .05), H.tono(col, .95), H.LISO, 0)
        M.caja(en(-L * .05, 0, .95), tuple(f * L * .14), tuple(l * B * .22), (0, 0, .40), (228, 228, 224), H.LISO, 0)
        for m in ms:
            tubo(m, H, en(L * .06, 0, .5), en(L * .02, 0, 1.25 * L + .5), .06, .035, (206, 208, 208), H.HIERRO)
        tubo(M, H, en(L * .05, 0, 1.6), en(-L * .34, 0, 1.55), .05, .05, (206, 208, 208), H.HIERRO)
        return
    casco(0, B, .62 * k if tipo != "vela ligera" else .32, col)
    if tipo == "vela ligera":
        tubo(M, H, en(L * .12, 0, .3), en(L * .08, 0, L * 1.55), .03, .018, (206, 208, 208), H.HIERRO, 0, 5)
        return
    if tipo == "lancha":
        M.caja(en(L * .06, 0, .80 * k), tuple(f * L * .07), tuple(l * B * .24), (0, 0, .24 * k), (226, 226, 222), H.LISO, 0)
        P = [en(L * .12, B * .26, .98 * k), en(L * .12, -B * .26, .98 * k), en(L * .05, -B * .22, 1.36 * k), en(L * .05, B * .22, 1.36 * k)]
        for K in (P, P[::-1]):
            M.quad(*K, [(0, 0), (1, 0), (1, .4), (0, .4)], (40, 48, 54), H.CRISTAL, 0)
        if r() < .30:                                                      # toldo de lona
            for a, b in ((-.16, -.36), (-.16, .36), (.10, -.36), (.10, .36)):
                tubo(M, H, en(L * a, B * b, .6 * k), en(L * a, B * b, 1.85), .015, .015, (200, 202, 202), H.HIERRO, 0, 4)
            for m in ms:
                m.caja(en(-L * .03, 0, 1.88), tuple(f * L * .17), tuple(l * B * .42), (0, 0, .025), H.rgb(r.uno(["#2c4766", "#e6e2d6", "#7a7f80"])), H.TELA, 0)
    M.caja(en(-L * .53, 0, .55 * k), tuple(f * .16), tuple(l * .15), (0, 0, .30), (38, 40, 44), H.LISO, 0)
    M.caja(en(-L * .55, 0, .10 * k), tuple(f * .07), tuple(l * .05), (0, 0, .32), (60, 62, 66), H.LISO, 0)


def juego(H, M, q, z, r):
    """Juegos: torre con su tejadillo, tobogan, puente y columpios."""
    g = math.radians(float(q.get("rumbo") or 0))
    f, l, W = np.array([math.sin(g), math.cos(g), 0]), np.array([math.cos(g), -math.sin(g), 0]), float(q.get("ancho") or 6)
    o = np.array([float(q["x"]), float(q["y"]), z])
    en = lambda s, d, y: o + f * s + l * d + np.array([0, 0, y])
    troncos = q["que"] == "juego_madera"
    palo, tabla = ((122, 90, 58), (150, 112, 74)) if troncos else ((196, 60, 50), (236, 180, 50))
    techo = (112, 84, 56) if troncos else (54, 110, 176)
    n = 3 if troncos else 2
    P = [(-W / 2 + W * i / (n - 1), 0 if i % 2 == 0 else W * .16) for i in range(n)]
    for i, (s, d) in enumerate(P):
        h = 1.25 + .35 * (i % 2)
        for a, b in ((-.6, -.6), (-.6, .6), (.6, .6), (.6, -.6)):
            tubo(M, H, en(s + a, d + b, 0), en(s + a, d + b, h + 1.7), .07 if troncos else .045, .07 if troncos else .045, palo, H.MADERA if troncos else H.LISO)
        M.caja(tuple(en(s, d, h)), tuple(f * .65), tuple(l * .65), (0, 0, .05), tabla, H.MADERA if troncos else H.LISO)
        for a, b, u, v in ((0, -.62, f * .6, l * .03), (0, .62, f * .6, l * .03)):
            M.caja(tuple(en(s + a, d + b, h + .45)), tuple(u), tuple(v), (0, 0, .30), tabla if troncos else (70, 150, 90), H.MADERA if troncos else H.LISO)
        cono(M, en(s, d, h + 1.7), 1.05, .75, techo, H.MADERA if troncos else H.LISO, 0, 4)
        if i:
            s0, d0 = P[i - 1]
            h0 = 1.25 + .35 * ((i - 1) % 2)
            a, b = en(s0 + .6, d0, h0), en(s - .6, d, h)
            N = 9
            for k in range(N):
                c = a + (b - a) * (k + .5) / N - np.array([0, 0, .16 * math.sin(math.pi * (k + .5) / N)])
                M.caja(tuple(c), tuple((b - a) / N * .40 * [1, 1, 0]), tuple(l * .42), (0, 0, .025), tabla, H.MADERA)
    s, d = P[0]
    a, b = en(s, d - .6, 1.25), en(s, d - 3.0, .12)                           # el tobogan
    w = f * .28
    K = [tuple(a - w), tuple(b - w), tuple(b + w), tuple(a + w)]
    if np.cross(np.subtract(K[1], K[0]), np.subtract(K[2], K[0]))[2] < 0:
        K = K[::-1]
    M.quad(*K, [(0, 0), (2.6, 0), (2.6, .5), (0, .5)], (226, 196, 60) if not troncos else (180, 184, 186), H.LISO)
    M.quad(*K[::-1], [(0, 0), (2.6, 0), (2.6, .5), (0, .5)], (150, 130, 50), H.LISO)
    if not troncos:                                                         # los columpios
        c = en(0, 3.4, 0)
        for s in (-1.6, 1.6):
            for e in (-.7, .7):
                tubo(M, H, c + f * s + l * e, c + f * s * .95 + np.array([0, 0, 2.2]), .035, .035, palo, H.LISO)
        tubo(M, H, c - f * 1.6 + np.array([0, 0, 2.2]), c + f * 1.6 + np.array([0, 0, 2.2]), .04, .04, palo, H.LISO)
        for s in (-.7, .7):
            for e in (-.2, .2):
                tubo(M, H, c + f * (s + e) + np.array([0, 0, 2.2]), c + f * (s + e) + np.array([0, 0, .5]), .008, .008, (90, 92, 94), H.HIERRO, 0, 4)
            M.caja(tuple(c + f * s + np.array([0, 0, .48])), tuple(f * .22), tuple(l * .09), (0, 0, .02), (40, 40, 42), H.LISO)


def cosas(H, M, F, Z, datos, t):
    x0, y0 = t[0] * H.L, t[1] * H.L
    for j in lee(datos):
        agua = float(j["nivel_del_agua"])
        for q in j.get("cosas") or []:
            if "x" not in q or not (x0 <= q["x"] < x0 + H.L and y0 <= q["y"] < y0 + H.L):
                continue
            x, y, que = float(q["x"]), float(q["y"]), q["que"]
            r = H.Azar("%s %.1f %.1f" % (que, x, y))
            if que == "barca":
                barca(H, (M, F), q, (base(H, Z, datos, x, y, q.get("sobre")) + .18) if q.get("sobre") else agua, r)
                continue
            z = base(H, Z, datos, x, y, q.get("sobre"))
            g = math.radians(float(q.get("rumbo") or r(0, 360)))
            u, v = np.array([math.sin(g), math.cos(g), 0]), np.array([math.cos(g), -math.sin(g), 0])
            o = np.array([x, y, z])
            if que in ("sombrilla", "sombrilla_paja"):
                h, w, col = float(q.get("alto") or 2.1), float(q.get("ancho") or 2.) / 2, H.rgb(q.get("color") or "#d9d9d8")
                paja = que.endswith("paja")
                tubo(M, H, o - [0, 0, .1], o + [0, 0, h], .045 if paja else .030, .045 if paja else .030, (120, 98, 70) if paja else (222, 222, 218), H.MADERA if paja else H.LISO, 0, 5)
                if not paja and max(col) - min(col) < 20:                  # en la foto salen casi todas blancas: de colores, que es como son
                    col = H.rgb(r.uno(["#d9d6cc", "#c9473e", "#2f6fb0", "#e0b23c", "#3f8f6a", "#d9d6cc", "#d0703a"]))
                for m in (M, F):
                    cono(m, o + [0, 0, h - (.62 if paja else .30)], w * 1.05, .62 if paja else .34, col, H.PAJA if paja else H.TELA, 0, 8, None if paja or r() < .5 else (238, 236, 230), .12)
            elif que == "toldo":
                h, w, col = float(q.get("alto") or 2.5), float(q.get("ancho") or 3.) / 2, H.rgb(q.get("color") or "#e4e3de")
                for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1)):
                    tubo(M, H, o + u * w * a + v * w * b, o + u * w * a + v * w * b + [0, 0, h], .03, .03, (200, 202, 200), H.HIERRO)
                for m in (M, F):
                    cono(m, o + [0, 0, h], w * 1.42, .55, col, H.TELA, 0, 4)
            elif que == "mesa_picnic":
                M.caja(tuple(o + [0, 0, .74]), tuple(u * .92), tuple(v * .38), (0, 0, .03), (138, 108, 78), H.MADERA)
                for s in (-1, 1):
                    M.caja(tuple(o + v * .72 * s + [0, 0, .44]), tuple(u * .92), tuple(v * .14), (0, 0, .025), (138, 108, 78), H.MADERA)
                    M.caja(tuple(o + u * .62 * s + [0, 0, .40]), tuple(u * .03), tuple(v * .70), (0, 0, .04), (116, 90, 64), H.MADERA)
                    for e in (-1, 1):
                        tubo(M, H, o + u * .62 * s + v * .62 * e, o + u * .62 * s + v * .22 * e + [0, 0, .73], .035, .035, (116, 90, 64), H.MADERA, 0, 4)
            elif que == "banco":
                for d_, y_, a_, h_ in ((.0, .44, .20, .02), (-.24, .70, .02, .16)):
                    M.caja(tuple(o + u * d_ + [0, 0, y_]), tuple(v * .85), tuple(u * a_), (0, 0, h_), (142, 112, 80), H.MADERA)
                for s in (-1, 1):
                    M.caja(tuple(o + v * .68 * s + [0, 0, .22]), tuple(v * .04), tuple(u * .20), (0, 0, .22), (70, 72, 74), H.HIERRO)
            elif que in ("juego_infantil", "juego_madera"):
                juego(H, M, q, z, r)


def rocas(H, M, F, Z, datos, t):
    cuadro = box(t[0] * H.L, t[1] * H.L, t[0] * H.L + H.L, t[1] * H.L + H.L)
    for j in lee(datos):
        for q in j.get("suelos") or []:
            if q["que"] != "rocas":
                continue
            g = zona(q)
            if not cuadro.contains(g.representative_point()):
                continue
            r = H.Azar("rocas %.0f" % g.centroid.x)
            a, b, c, d = g.bounds
            col, alto = H.rgb(q.get("color") or "#a59c8b"), float(q.get("alto") or 1.)
            borde = g.exterior
            for _ in range(int(min(420, g.area * 2.2))):
                p = Point(r(a, c), r(b, d))
                if not g.contains(p):
                    continue
                R, y = r(.28, .58), min(1., p.distance(borde) / 1.6) * alto
                z0 = max(float(Z(np.array([p.x]), np.array([p.y]))[0]), -.8) + y * r(.3, .9)
                v = [np.array([math.cos(k * math.pi / 3 + i * .5) * math.cos(e), math.sin(k * math.pi / 3 + i * .5) * math.cos(e), math.sin(e)]) for i, e in enumerate((-.5, .45)) for k in range(6)] + [np.array([0, 0, 1.]), np.array([0, 0, -1.])]
                v = [k * R * r(.72, 1.2) * np.array([1.15, 1., .8]) + [p.x, p.y, z0] for k in v]
                T = []
                for k in range(6):
                    n = (k + 1) % 6
                    T += [(k, n, 6 + k), (n, 6 + n, 6 + k), (6 + k, 6 + n, 12)]
                ce = np.array([p.x, p.y, z0])
                co = H.tono(col, r(.82, 1.16))
                for i0, i1, i2 in T:
                    A, B, C = v[i0], v[i1], v[i2]
                    nn = np.cross(B - A, C - A)
                    nn = nn / max(1e-9, np.linalg.norm(nn))
                    if nn @ ((A + B + C) / 3 - ce) < 0:
                        A, B, C, nn = A, C, B, -nn
                    for m in (M, F):
                        m.tris([tuple(A), tuple(B), tuple(C)], [(0, 1, 2)], tuple(nn), [(0, 0), (.6, 0), (.3, .5)], co, H.HORMIGON, 0)


def todo(H, M, F, Z, datos, t):
    if not lee(datos):
        return
    losas(H, M, F, Z, datos, t)
    muros(H, M, F, Z, datos, t)
    arriates(H, M, F, Z, datos, t)
    casetas(H, M, F, Z, datos, t)
    cosas(H, M, F, Z, datos, t)
    rocas(H, M, F, Z, datos, t)
