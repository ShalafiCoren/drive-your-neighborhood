# -*- coding: utf-8 -*-
"""De la ficha a la obra: los volúmenes, las caras y los sueltos de datos\\sitios\\<id>.json, hechos geometría de cerca y de lejos.

    from obra import *
    p = Pieza(id, sitio)
    o = Obra(p, salta={"nombre de un volumen", …})      lo que se salta se hace a mano en el guion del sitio
    o.todo()                                            volúmenes, caras, sueltos, plantas, choques y versión de lejos
Lo que no sabe hacer lo dice por pantalla: SIN HACER.

Ejes de una cara: x de izquierda a derecha vista desde fuera, z arriba, d hacia dentro del edificio (negativo = sale hacia la calle).
"""
import math
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib313"))
from pieza import *  # noqa: E402,F403
from shapely.geometry import LineString, Point, Polygon, box  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

DIBUJO = {None: 0, "lisa": 0, "puntas": 1, "doble": 2, "horizontal": 3, "horizontales": 3, "ondas": 5, "rombos": 6}
ESPECIE = {"naranjo": "naranjo", "limonero": "limonero", "palmera de abanico": "washingtonia", "washingtonia": "washingtonia", "ficus recortado": "ficus", "ficus": "ficus_grande", "cipres": "cipres", "pino carrasco": "pino", "pino": "pino",
           "mata de saladar": "bola", "olivo": "olivo", "cica": "cica", "datilera": "datilera", "palmera datilera": "datilera", "canaria": "canaria", "palmera canaria": "canaria", "palmera": "datilera", "adelfa": "adelfa", "pimentero": "pimentero",
           "eucalipto": "pimentero", "seto": "seto_hoja", "seto de cipres": "seto_cipres", "yuca": "yuca", "morera": "morera", "platanera": "platanera", "pindo": "pindo", "arbusto": "bola", "matojo": "matojo", "buganvilla": "buganvilla", "cardon": "cardon",
           "araucaria": "excelsa", "palmito": "yuca", "jacaranda": "morera", "arbol": "morera", "tipuana": "pimentero", "hierba": "hierba"}


def poligonos(g, minimo=1e-4):
    if g.is_empty:
        return []
    return [q for q in (g.geoms if hasattr(g, "geoms") else [g]) if q.geom_type == "Polygon" and q.area > minimo]


def anillo(r):
    return [tuple(v[:2]) for v in r.coords[:-1]]


def cara(M, P, n, col, mat, **k):
    """Un cuadro cualquiera mirando hacia n."""
    P = [np.asarray(v, float) for v in P]
    if np.cross(P[1] - P[0], P[2] - P[0]) @ np.asarray(n, float) < 0:
        P = P[::-1]
    if len(P) == 4:
        M.quad(*P, col, mat, **k)
    else:
        M.poli(P, col, mat, n, **k)


class Plano:
    """El plano de una pared. p(x, z, d) = punto del mundo."""
    def __init__(s, a, b):
        s.a, s.b = np.asarray(a, float)[:2], np.asarray(b, float)[:2]
        s.L = float(np.hypot(*(s.b - s.a)))
        s.t = (s.b - s.a) / max(s.L, 1e-9)
        s.n = np.array([s.t[1], -s.t[0]])
        s.t3, s.n3 = np.array([*s.t, 0.]), np.array([*s.n, 0.])

    def p(s, x, z, d=0.):
        return np.array([*(s.a + s.t * x - s.n * d), z])

    def caja(s, M, x, d, z, col, mat=ENLUCIDO, quita=(), **k):
        """quita: 'fondo', 'suelo', 'techo', 'frente', 'lados'"""
        (x0, x1), (d0, d1), (z0, z1) = sorted(x), sorted(d), sorted(z)
        c = s.p((x0 + x1) / 2, (z0 + z1) / 2, (d0 + d1) / 2)
        q = [i for i, n in enumerate(("derecha", "izquierda", "frente", "fondo", "techo", "suelo")) if n in quita or (i < 2 and "lados" in quita)]
        # u, v, w a derechas: t, fuera... (t x n) mira hacia abajo, así que u = t, v = -n (dentro), w = arriba; se cambian los índices de frente y fondo
        q = [{2: 3, 3: 2}.get(i, i) for i in q]
        M.caja(c, s.t3 * (x1 - x0) / 2, -s.n3 * (d1 - d0) / 2, np.array([0, 0, (z1 - z0) / 2]), col, mat, q, **k)

    def panel(s, M, x, z, d, col, mat=LISO, **k):
        (x0, x1), (z0, z1) = sorted(x), sorted(z)
        M.quad(s.p(x0, z0, d), s.p(x1, z0, d), s.p(x1, z1, d), s.p(x0, z1, d), col, mat, uv=[(x0, z0), (x1, z0), (x1, z1), (x0, z1)], **k)

    def reja(s, Q, x, z, d, col, est=0, mat=REJA, sem=3):
        (x0, x1), (z0, z1) = sorted(x), sorted(z)
        h = z1 - z0
        Q.quad(s.p(x0, z0, d), s.p(x1, z0, d), s.p(x1, z1, d), s.p(x0, z1, d), col, mat, uv=[(0, 0), (x1 - x0, 0), (x1 - x0, h), (0, h)], sem=sem, ex=est, w=min(255, int(round(h * 50))))

    def figura(s, M, f, d, col, mat, atras=False, **k):
        """Un dibujo de shapely en (x, z), puesto a una profundidad."""
        for q in poligonos(f):
            M.poli([s.p(x, z, d) for x, z in anillo(q.exterior)], col, mat, -s.n3 if atras else s.n3, huecos=[[s.p(x, z, d) for x, z in anillo(r)] for r in q.interiors], **k)

    def canto(s, M, contorno, d0, d1, col, mat, dentro=True, **k):
        """Las caras de canto de un contorno entre dos profundidades. dentro=True: miran hacia el hueco (jambas); False: hacia fuera."""
        for r in ([contorno] if not hasattr(contorno, "exterior") else [contorno.exterior]):
            c = anillo(r)
            if Polygon(c).exterior.is_ccw is False:
                c = c[::-1]
            for (x0, z0), (x1, z1) in zip(c, c[1:] + c[:1]):
                l = math.hypot(x1 - x0, z1 - z0)
                if l < 1e-6:
                    continue
                izq = (s.t3 * -(z1 - z0) + np.array([0, 0, x1 - x0])) / l                  # hacia dentro del contorno
                cara(M, [s.p(x0, z0, d0), s.p(x1, z1, d0), s.p(x1, z1, d1), s.p(x0, z0, d1)], izq if dentro else -izq, col, mat, **k)


class Muro(Plano):
    """Un paño de pared que se corta donde hay huecos. perfil: contorno en (x, z) si no es un rectángulo; grueso: si se ve por detrás."""
    def __init__(s, a, b, z0, z1, col, mat, perfil=None, grueso=None, d=0., de=None, visto=True):
        super().__init__(a, b)
        if d:
            s.a, s.b = s.a - s.n * d, s.b - s.n * d
        s.z0, s.z1, s.col, s.mat, s.grueso, s.de, s.visto = z0, z1, col, mat, grueso, de, visto
        s.forma = Polygon(perfil).buffer(0) if perfil is not None else box(0, z0, s.L, z1)
        s.huecos = []

    def pinta(s, M):
        f = s.forma
        if s.huecos:
            f = f.difference(unary_union([h.buffer(1e-4, join_style=2) for h, _ in s.huecos]))
        s.figura(M, f, 0., s.col, s.mat)
        if s.grueso:
            g = s.forma
            c = [h for h, r in s.huecos if r is None]
            if c:
                g = g.difference(unary_union(c))
            s.figura(M, g, s.grueso, s.col, s.mat, True)
            for q in poligonos(s.forma):
                s.canto(M, q, 0., s.grueso, s.col, s.mat, False)
        for h, r in s.huecos:
            s.canto(M, h, 0., s.grueso if r is None else r, s.col, s.mat if s.mat not in (LADRILLO, MAMPUESTO, PIEDRA) else ENLUCIDO)


def contorno(q):
    """El hueco de una pieza en (x, z): rectángulo, con arco encima o círculo."""
    (x0, x1), (z0, z1) = sorted(q["x"]), sorted(q["z"])
    if q.get("forma") in ("circulo", "círculo"):
        return Point((x0 + x1) / 2, (z0 + z1) / 2).buffer((x1 - x0) / 2, 5)
    a = q.get("arriba")
    if a:
        c, r, h = (x0 + x1) / 2, (x1 - x0) / 2, (x1 - x0) / 2 * (1. if a == "arco" else .35)
        k = 10
        return Polygon([(x0, z0), (x1, z0)] + [(c + r * math.cos(math.pi * i / k), z1 + h * math.sin(math.pi * i / k)) for i in range(k + 1)])
    return box(x0, z0, x1, z1)


def tejado(M, pol, z0, z1, cum, alero, teja, hastial=None, mat=TEJA, canto=.11, sota="#e4ddd0", vuelo=None, filo=None, mat_h=ENLUCIDO, fino=True, **k):
    """Un tejado sobre un polígono con su cumbrera (uno o dos puntos): sale a dos aguas, a cuatro, de una sola o en punta según dónde esté. hastial: color de los triángulos de pared."""
    P = antihorario(pol)
    n = len(P)
    c = [np.asarray(q, float)[:2] for q in cum]
    if len(c) == 2 and np.hypot(*(c[0] - c[1])) < .05:
        c = c[:1]
    borde = Polygon(P).exterior
    punta = [borde.distance(Point(q)) < .35 for q in c]                     # la cumbrera llega a la pared: hay hastial
    r = [int(np.argmin([np.hypot(*(q - p)) for q in c])) for p in P]
    vuelo = min(alero, .3) if vuelo is None else vuelo
    o = [np.array([d[1], -d[0]]) for d in (uni(P[(i + 1) % n] - P[i]) for i in range(n))]
    tipo, pend = [], []
    for i in range(n):
        j = (i + 1) % n
        m = (c[r[i]] + c[r[j]]) / 2
        run = abs((m - P[i]) @ o[i])
        if r[i] == r[j]:
            t = "hastial" if punta[r[i]] and run < .35 else "faldon"
        else:
            t = "alto" if run < .35 else "faldon"
        tipo.append(t)
        pend.append((z1 - z0) / max(run, .05) if t == "faldon" else 0.)
    w = [alero if t == "faldon" else vuelo for t in tipo]
    A = []
    for i in range(n):                                                      # cada esquina, corrida hacia fuera por sus dos lados
        h = i - 1
        B = np.array([o[h], o[i]])
        q = P[i] + (np.linalg.solve(B, [w[h], w[i]]) if abs(np.linalg.det(B)) > .05 else o[i] * w[i])
        l = [pend[e] * w[e] for e in (h, i) if tipo[e] == "faldon"]
        A.append(np.array([*q, z0 - (sum(l) / len(l) if l else 0.)]))
    R = []
    for e, q in enumerate(c):                                               # las puntas de la cumbrera
        v = np.zeros(2)
        z = z1
        for i in range(n):
            if tipo[i] == "hastial" and r[i] == e:
                v = v + o[i] * w[i]
        alto = [i for i in range(n) if tipo[i] == "alto"]
        if alto:
            v = v + o[alto[0]] * vuelo
            op = max(pend)
            z += op * vuelo
        R.append(np.array([*(q + v), z]))
    filo = filo or tono(teja, .72)
    b = np.array([0, 0, -canto])
    for i in range(n):
        j = (i + 1) % n
        if tipo[i] == "faldon":
            if r[i] == r[j]:
                M.agua([A[i], A[j], R[r[i]]], teja, mat, **k)
            else:
                M.agua([A[i], A[j], R[r[j]], R[r[i]]], teja, mat, **k)
            if fino:
                cara(M, [A[i] + b, A[j] + b, A[j], A[i]], (*o[i], 0), filo, mat if mat != TEJA else HORMIGON)
        elif tipo[i] == "hastial":
            if hastial:
                M.poli([(*P[i], z0), (*P[j], z0), (*c[r[i]], z1)], hastial, mat_h, (*o[i], 0))
            if fino and vuelo:
                cara(M, [A[i] + b, A[i], R[r[i]], R[r[i]] + b], (*o[i], 0), filo, HORMIGON)
                cara(M, [A[j], A[j] + b, R[r[i]] + b, R[r[i]]], (*o[i], 0), filo, HORMIGON)
        else:
            if hastial:
                M.poli([(*P[i], z0), (*P[j], z0), (*c[r[j]], z1), (*c[r[i]], z1)], hastial, mat_h, (*o[i], 0))
            if fino:
                cara(M, [R[r[i]] + b, R[r[j]] + b, R[r[j]], R[r[i]]], (*o[i], 0), filo, HORMIGON)
        if tipo[i] == "alto" or (tipo[i] == "faldon" and r[i] != r[j]):
            for e, q in ((i, r[i]), (j, r[j])):                             # el triángulo de pared del costado, si el tejado es de una sola agua
                pass
        if fino and w[i] > .02:                                             # lo que se ve por debajo del alero
            z = z0 - canto * .5
            if tipo[i] == "faldon":
                cara(M, [A[i] + b, A[j] + b, (*P[j], z), (*P[i], z)], (0, 0, -1), sota, ENLUCIDO)
            elif tipo[i] == "hastial":
                for a_, p_ in ((A[i], P[i]), (A[j], P[j])):
                    cara(M, [a_ + b, R[r[i]] + b, (*c[r[i]], z1 - canto), (*p_, z)], (0, 0, -1), sota, ENLUCIDO)


class Obra:
    def __init__(s, p, salta=(), rebaje=.10, faldas=.5, lejos=True):
        s.p, s.f, s.M, s.Q, s.L, s.G = p, p.f, p.casas, p.calado, p.lejos, p.piso
        s.C = p.f.get("colores") or {}
        s.salta, s.rebaje, s.faldas, s.con_lejos = set(salta), rebaje, faldas, lejos
        s.muros, s.sobra, s.con_ventanas = [], [], {}
        s.endereza()

    def endereza(s):
        """Hay caras medidas de derecha a izquierda: se les da la vuelta, para que miren hacia fuera del edificio."""
        l = [Polygon(v["poligono"]).buffer(0) for v in s.f.get("volumenes") or [] if v.get("poligono") and v["z"][1] - v["z"][0] > 1.5]
        if not l:
            return
        g = unary_union(l)
        for c in s.f.get("caras") or []:
            C = Plano(*c["linea"])
            m = C.a + C.t * C.L / 2
            if g.contains(Point(*(m + C.n * .45))) and not g.contains(Point(*(m - C.n * .45))):
                print("cara del revés, girada:", c.get("nombre"))
                c["linea"] = [c["linea"][1], c["linea"][0]]
                for q in c.get("piezas") or []:
                    if q.get("x"):
                        q["x"] = [C.L - q["x"][1], C.L - q["x"][0]]
                    if q.get("puntos"):
                        q["puntos"] = [[C.L - x, z] for x, z in q["puntos"]]

    # -------------------------------------------------------- colores y materiales
    def c(s, n, si_no="#cfc8bc"):
        if not n:
            return si_no
        return n if n.startswith("#") else s.C.get(n, si_no)

    def mat(s, *textos, si_no=ENLUCIDO):
        t = " ".join(str(q).lower() for q in textos if q)
        for k, m in (("aplacado", APLACADO), ("azulejo", APLACADO), ("mamposter", MAMPUESTO), ("ladrillo", LADRILLO), ("sillar", PIEDRA), ("bloque visto", BLOQUE), ("laja", LAJA), ("pizarra", LAJA), ("cristal", CRISTAL), ("vidrio", CRISTAL), ("muro cortina", CRISTAL),
                     ("tablas", TABLAS), ("madera", MADERA), ("chapa", LISO), ("teja", TEJA), ("azotea", AZOTEA), ("hormig", HORMIGON), ("piedra", PIEDRA), ("persiana", PERSIANA)):
            if k in t and (k != "teja" or "teja" in t.replace("tejado", "")):       # «tejado» no dice de qué es
                return m
        return si_no

    # -------------------------------------------------------- volúmenes
    def volumenes(s, cuales=None):
        l = [v for v in s.f.get("volumenes") or [] if v.get("nombre") not in s.salta and v["que"] not in s.salta and (cuales is None or v.get("nombre") in cuales)]
        cubre = [(Polygon(v["poligono"]).buffer(.05), v["z"][0]) for v in l if v.get("poligono")]
        for v in l:
            z0, z1 = v["z"]
            col = s.c(v.get("color"))
            mat = s.mat(v.get("color"), v.get("acabado"))
            q = v["que"]
            if q == "prisma":
                P = antihorario(v["poligono"])
                g = Polygon(P)
                b = z0 - (s.faldas if z0 <= .05 else 0.)
                for i in range(len(P)):
                    s.muros.append(Muro(P[i], P[(i + 1) % len(P)], b, z1, col, mat, de=v))
                if not any(abs(z - z1) < .12 and w.covers(g) for w, z in cubre):
                    t = v.get("techo")
                    M = s.M
                    M.poli([(*q_, z1) for q_ in P], s.c(t, col if g.area < 14 or z1 < 3.2 else "#cfcac0"), s.mat(t, si_no=AZOTEA if g.area >= 14 and z1 >= 3.2 else mat), (0, 0, 1))
                if z0 > .3:
                    s.M.poli([(*q_, z0) for q_ in P], tono(col, .9), ENLUCIDO, (0, 0, -1))
            elif q in ("cilindro", "cono"):
                r0, r1 = v["radio"], v.get("radio_arriba", v["radio"])
                n = v.get("lados") or max(12, min(36, int(r0 * 8)))
                b = z0 - (s.faldas if z0 <= .05 else 0.)
                s.M.torno(v["centro"], [(r0, b), (r1, z1)], s.c(v.get("teja")) if v.get("teja") else col, TEJA if v.get("teja") else mat, n, duro=20 if n <= 16 else 40)
                if r1 > .05:
                    s.M.poli([(*q_, z1) for q_ in circulo(v["centro"], r1, n)], s.c(v.get("techo"), col), mat, (0, 0, 1))
            elif q == "cupula":
                s.M.cupula(v["centro"], v["radio"], z0, z1 - z0, col, mat)
            elif q == "piramide":
                g = Polygon(v["poligono"]).centroid
                tejado(s.M, v["poligono"], z0, z1, [v.get("cima") or (g.x, g.y)], v.get("alero", 0.), s.c(v.get("teja") or v.get("color")), mat=TEJA if v.get("teja") else mat)
            elif q in ("cuatro_aguas", "dos_aguas"):
                tejado(s.M, v["poligono"], z0, z1, v["cumbrera"], v.get("alero", 0.), s.c(v.get("teja")), col, mat=LISO if any(k in "%s %s" % (v.get("teja"), v.get("nota")) for k in ("uralita", "chapa", "fibrocemento")) else TEJA)
            else:
                print("SIN HACER volumen", q, v.get("nombre"))

    # -------------------------------------------------------- caras
    def busca_muro(s, C, q, muros):
        """La pared en la que cae un hueco: paralela a la cara, a su profundidad, y que lo contenga."""
        g = contorno(q)
        x0, z0, x1, z1 = g.bounds
        d = q["d"][0] if isinstance(q["d"], (list, tuple)) else q["d"]
        mejor = None
        for m in muros:
            if m.t @ C.t < .985:
                continue
            e = -(m.a - C.a) @ C.n
            a = (m.a - C.a) @ C.t
            dd = d - e
            if not -.16 <= dd <= .75 or x0 < a - .12 or x1 > a + m.L + .12 or z0 < m.z0 - .1 or z1 > m.z1 + .15:
                continue
            if m.forma.geom_type == "Polygon" and not m.forma.buffer(.05).contains(Polygon([(x - a, z) for x, z in g.exterior.coords])):
                continue
            k = abs(dd)
            if mejor is None or k < mejor[0]:
                mejor = (k, m, a, dd)
        return mejor

    def caras(s, cuales=None, sin=()):
        C_ = [c for c in s.f.get("caras") or [] if c.get("nombre") not in s.salta and (cuales is None or c["nombre"] in cuales)]
        for c in C_:
            C = Plano(*c["linea"])
            mios = []
            for q in c.get("piezas") or []:                                 # primero, las paredes recortadas de esta cara
                if q["que"] == "pared_recortada" and "pared_recortada" not in sin:
                    d0, d1 = q["d"]
                    xs = [v[0] for v in q["puntos"]]
                    zs = [v[1] for v in q["puntos"]]
                    m = Muro(*c["linea"], min(zs), max(zs), s.c(q["color"]), s.mat(q["color"], q.get("acabado")) if q["color"] != "teja" else HORMIGON, perfil=q["puntos"], grueso=d1 - d0, d=d0, de=q)
                    mios.append(m)
            s.muros += mios
            for q in c.get("piezas") or []:
                k = q["que"]
                if k in sin or k == "pared_recortada":
                    continue
                f = getattr(s, "pieza_" + k, None)
                if f is None:
                    print("SIN HACER pieza", k, "en", c.get("nombre"))
                    continue
                f(C, q, c)

    def pieza_cuerpo(s, C, q, c):
        d0, d1 = q["d"]
        if d0 == d1:
            return
        col, mat = s.c(q["color"]), s.mat(q["color"], q.get("acabado"))
        if abs(d1 - d0) <= .03:
            C.panel(s.M, q["x"], q["z"], min(d0, -.008), col, mat if mat != ENLUCIDO else LISO)
        else:
            z = [q["z"][0] - (s.faldas if q["z"][0] <= .02 else 0.), q["z"][1]]
            C.caja(s.M, q["x"], [d0, d1], z, col, mat, ("fondo",) + (("suelo",) if z[0] < .3 else ()))

    def pieza_bulto(s, C, q, c):
        """Pilares, losas, cornisas, placas y carteles: una caja lisa con su texto. Los adornos (escudo, mosaico, frontón) quedan en su mancha de color."""
        d0, d1 = sorted(q["d"]) if isinstance(q["d"], (list, tuple)) else (q["d"] - .06, q["d"])
        if q.get("puntos") or q.get("radio"):                               # un contorno cualquiera o un disco: su cara y su canto
            g = Polygon(q["puntos"]).buffer(0) if q.get("puntos") else Point(q["x"], q["z"]).buffer(q["radio"], 8)
            C.figura(s.M, g, d0, s.c(q["color"]), s.mat(q["color"], q.get("acabado")))
            for r in poligonos(g):
                C.canto(s.M, r, d0, d1, s.c(q["color"]), s.mat(q["color"], q.get("acabado")), False)
            return
        z = [q["z"][0] - (s.faldas if q["z"][0] <= .02 else 0.), q["z"][1]]
        C.caja(s.M, q["x"], [d0, d1], z, s.c(q["color"]), s.mat(q["color"], q.get("acabado")), () if d1 - d0 > .1 and z[0] > .3 else ("suelo",))
        if q.get("texto"):
            (x0, x1), (z0, z1) = q["x"], q["z"]
            mx, mz = (x1 - x0) * .12, (z1 - z0) * .24
            s.pieza_rotulo(C, dict(texto=q["texto"], x=[x0 + mx, x1 - mx], z=[z0 + mz, z1 - mz], d=d0 - .012, color=q.get("color_letra") or "#f1efe8", letra=q.get("letra")), c)

    pieza_pilar = pieza_losa = pieza_cornisa = pieza_cartel = pieza_escudo = pieza_placa = pieza_chapa = pieza_mosaico = pieza_triangulo = pieza_circulo = pieza_bulto

    def pieza_moldura(s, C, q, c):
        d = q["d"] if not isinstance(q["d"], (list, tuple)) else q["d"][0]
        C.caja(s.M, [q["x"][0], q["x"][1]], [d - q.get("sale", .06), d + .02], q["z"], s.c(q["color"]), s.mat(q["color"]), ("fondo",))

    def pieza_faldon(s, C, q, c):
        (x0, x1), (d0, d1), (z0, z1) = q["x"], q["d"], q["z"]
        col = s.c(q["color"])
        s.M.agua([C.p(x0, z0, d0), C.p(x1, z0, d0), C.p(x1, z1, d1), C.p(x0, z1, d1)], col, TEJA)
        C.panel(s.M, [x0, x1], [z0 - .07, z0], d0, tono(col, .75), HORMIGON)
        for x, n in ((x0, -C.t3), (x1, C.t3)):
            cara(s.M, [C.p(x, z0 - .07, d0), C.p(x, z0, d0), C.p(x, z1, d1), C.p(x, z0 - .07, d1)], n, s.c("cal", "#e8e2d6"), ENLUCIDO)
        cara(s.M, [C.p(x0, z0 - .07, d0), C.p(x1, z0 - .07, d0), C.p(x1, z0 - .07, d1), C.p(x0, z0 - .07, d1)], (0, 0, -1), s.c("cal", "#e8e2d6"), ENLUCIDO)

    def pieza_toldo(s, C, q, c):
        d = q["d"] if not isinstance(q["d"], (list, tuple)) else q["d"][0]
        (x0, x1), (z0, z1) = q["x"], q["z"]
        v = q.get("vuelo", 1.35 * (z1 - z0))
        for sube, n in ((.004, 1), (-.004, -1)):
            cara(s.M, [C.p(x0, z0 + .16 + sube, d - v), C.p(x1, z0 + .16 + sube, d - v), C.p(x1, z1 + sube, d), C.p(x0, z1 + sube, d)], np.array([0, 0, n * 1.]) + C.n3 * n * .3, s.c(q["color"]), TELA)
        C.panel(s.M, [x0, x1], [z0, z0 + .16], d - v, s.c(q["color"]), TELA)

    def pieza_barandilla(s, C, q, c):
        d = q["d"] if not isinstance(q["d"], (list, tuple)) else q["d"][0]
        s.baranda(C.p(q["x"][0], 0, d)[:2], C.p(q["x"][1], 0, d)[:2], q["z"], s.c(q["color"]), q.get("dibujo"), q.get("nota"))

    def baranda(s, a, b, z, col, dibujo=None, nota="", grueso=.022):
        """Un tramo de barandilla: el paño dibujado y el pasamanos macizo."""
        L_ = Plano(a, b)
        nota = str(nota or "")
        if "tubo" in nota or "horizontal" in str(dibujo) or "horizontal" in nota:
            n = 2 if "dos" in nota else 3 if "tres" in nota else 4
            for i in range(n):
                zz = z[1] - (z[1] - z[0]) * i / max(1, n - (0 if n < 3 else 0))
                s.M.barra((*a, zz), (*b, zz), grueso * .8, col, HIERRO, 5, tapas=False)
            k = max(1, int(round(L_.L / 2.)))
            for i in range(k + 1):
                q = L_.a + L_.t * L_.L * i / k
                s.M.barra((*q, z[0] - .1), (*q, z[1]), grueso * .8, col, HIERRO, 5, tapas=False)
            return
        if "cristal" in str(dibujo) or "cristal" in nota:
            L_.reja(s.Q, [0, L_.L], z, 0, "#cfe0e4", 26, VIDRIO)
        else:
            L_.reja(s.Q, [0, L_.L], z, 0, col, DIBUJO.get(dibujo, 0))
        s.M.barra((*a, z[1]), (*b, z[1]), grueso, col, HIERRO, 5, tapas=False)

    def pieza_rotulo(s, C, q, c):
        (x0, x1), (z0, z1) = q["x"], q["z"]
        d = q["d"] if not isinstance(q["d"], (list, tuple)) else q["d"][0]
        letra = str(q.get("letra"))
        fu = "C:/Windows/Fonts/" + ("timesbd.ttf" if "romana" in letra else "impact.ttf" if "estrecha" in letra else "arialbd.ttf")
        V, T, an = texto(q["texto"], (z1 - z0), fu, centro=True, resol=1)
        V = np.array(V)
        k = min(1., (x1 - x0) / max(an, .01)) if not q.get("estira") else (x1 - x0) / max(an, .01)
        P = np.array([C.p((x0 + x1) / 2 + a * k, z0 + b, min(d, -.006)) for a, b in V])
        T = [t if np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]) @ C.n3 > 0 else (t[0], t[2], t[1]) for t in T]
        s.M.mete(P, T, C.n3, None, s.c(q["color"]), LISO)

    def pieza_arco(s, C, q, c):
        s.pieza_hueco(C, {**q, "tipo": "arco"}, c)

    def pieza_hueco(s, C, q, c):
        tipo = str(q.get("tipo") or "ventana")
        g = contorno(q)
        x0, z0, x1, z1 = g.bounds
        h = s.busca_muro(C, q, s.muros)
        d = q["d"][0] if isinstance(q["d"], (list, tuple)) else q["d"]
        if "parte a parte" in tipo:                                         # se ve el cielo
            if h:
                m, a = h[1], h[2]
                m.huecos.append((Polygon([(x - a, z) for x, z in g.exterior.coords]), None))
            return
        minimo = {"puerta": .12, "saetera": .16, "vidriera": .16, "campana": .18, "arco": .2}.get(tipo, s.rebaje)
        if h:
            _, m, a, dd = h
            r = max(dd, minimo if dd > -.05 else 0.)
            if dd <= -.05:                                                  # sale de la pared: no se corta
                h = None
            else:
                m.huecos.append((Polygon([(x - a, z) for x, z in g.exterior.coords]).intersection(m.forma), r))
                e = -(m.a - C.a) @ C.n
                d = e + r
                k = id(m.de)
                s.con_ventanas[k] = s.con_ventanas.get(k, 0) + 1
        else:
            d = min(d, d)
        s.relleno(C, q, g, d, tipo, e if h else d)

    def relleno(s, C, q, g, d, tipo, fuera):
        """Lo que hay dentro del hueco: carpintería, hojas, cristal, persiana, reja y recercado."""
        x0, z0, x1, z1 = g.bounds
        w, a = x1 - x0, z1 - z0
        nc = str(q.get("color") or "cristal")
        col = s.c(nc)
        marco = s.c(q.get("marco"), None) if q.get("marco") else None
        ma = q.get("marco_ancho") or .06
        recto = g.area > .995 * w * a
        M = s.M
        if ma >= .12 and marco:                                             # recercado pintado o de piedra, por fuera
            r = g.buffer(ma, join_style=2, mitre_limit=3).difference(g)
            if z0 < .2 or tipo == "puerta":
                r = r.intersection(box(x0 - 9, z0, x1 + 9, z1 + 9))
            C.figura(M, r, fuera - .025, marco, s.mat(q.get("marco")))
            for k in poligonos(g.buffer(ma, join_style=2, mitre_limit=3)):
                C.canto(M, k, fuera - .025, fuera + .01, marco, ENLUCIDO, False)
            marco, ma = None, .06
        cristal = any(k in nc for k in ("cristal", "vidri", "oscuro")) or s.mat(nc) == CRISTAL
        if tipo == "arco":
            C.figura(M, g, d, col, ENLUCIDO)
        elif nc == "persiana" or "persiana" in nc:
            C.panel(M, [x0, x1], [z0, z1], d, col, PERSIANA)
        elif tipo in ("saetera", "campana"):
            C.figura(M, g, d, tono(col, .7), HIERRO)
        elif cristal:
            if not marco and nc.startswith("oscuro"):
                C.figura(M, g, d, col, CRISTAL)
            else:
                C.figura(M, g, d, marco or "#e6e6e4", LISO)
                n = q.get("hojas") or (max(1, int(round(w / (.95 if tipo in ("puerta", "cristalera") else .75)))) if w > .95 else 1)
                if recto:
                    k = (w - ma) / n
                    for i in range(n):
                        C.panel(M, [x0 + ma + k * i, x0 + k * (i + 1)], [z0 + ma, z1 - ma], d - .012, col, CRISTAL)
                else:
                    C.figura(M, g.buffer(-ma, join_style=2), d - .012, col, CRISTAL)
                p_ = q.get("persiana")
                if p_:
                    C.panel(M, [x0 + ma * .5, x1 - ma * .5], [z1 - (a - ma) * (p_ if isinstance(p_, (int, float)) and p_ < 1.01 else .5), z1 - .01], d - .03, s.c("persiana", "#efece4"), PERSIANA)
        else:                                                               # hoja maciza
            n = q.get("hojas") or (2 if w > 1.35 else 1)
            mt = s.mat(nc, q.get("nota"), si_no=MADERA if tipo == "puerta" and "chapa" not in str(q.get("nota")) else LISO)
            if recto:
                C.figura(M, g, d, marco or tono(col, .6), LISO)
                m_ = ma if marco else .02
                k = (w - m_) / n
                for i in range(n):
                    C.panel(M, [x0 + m_ + k * i, x0 + k * (i + 1)], [z0 + .01, z1 - m_], d - .012, col, mt)
            else:
                C.figura(M, g, d, col, mt)
        if q.get("reja"):
            C.reja(s.Q, [x0 - .04, x1 + .04], [z0 - .03, z1 + .03], fuera - .05, s.c(q["reja"] if isinstance(q["reja"], str) else "hierro", "#2c2c2e"), 0)

    # -------------------------------------------------------- lo suelto
    def sueltos(s, sin=()):
        for q in s.f.get("sueltos") or []:
            k = q["que"]
            if k in sin or k in s.salta:
                continue
            f = {"pilares redondos": s.s_pilares, "murete": s.s_muro, "muro": s.s_muro, "valla": s.s_valla, "reja": s.s_valla, "verja": s.s_valla, "barandilla": s.s_barandilla, "reloj": s.s_reloj, "cruz": s.s_cruz, "ventana": s.s_ventana, "puerta": s.s_ventana, "hueco": s.s_ventana,
                 "farola": s.s_farola, "farola de jardin": s.s_farola, "banderas": s.s_banderas, "mastil con bandera": s.s_banderas, "farol": s.s_farol, "antena": s.s_antena, "antenas": s.s_antena, "altavoz": s.s_nada, "campana": s.s_campana, "yugo": s.s_yugo}.get(k)
            if f is None:
                print("SIN HACER suelto", k)
                continue
            f(q)

    def s_nada(s, q):
        pass

    def tramos(s, q):
        l = q["linea"]
        return [(l[i], l[i + 1]) for i in range(len(l) - 1)]

    def s_pilares(s, q):
        for a, b in s.tramos(q):
            n = max(1, int(round(math.dist(a, b) / q["cada"])))
            for i in range(n + 1):
                c = np.array(a) + (np.array(b) - np.array(a)) * i / n
                s.M.cilindro(c, q["radio"], q["z"][0] - .3, q["z"][1], s.c(q["color"]), ENLUCIDO, 14, techo=False)

    def s_muro(s, q):
        a_, g = q["alto"], q.get("ancho", .2)
        z = q.get("sobre", 0.)
        col = s.c(q["color"])
        mat = s.mat(q["color"], q.get("acabado"))
        mat = ENLUCIDO if mat == HORMIGON else mat
        for a, b in s.tramos(q):
            P = Plano(a, b)
            P.caja(s.M, [-g / 2, P.L + g / 2], [-g / 2, g / 2], [z - .4, z + a_], col, mat, ("suelo",))
            if q.get("tapa"):
                P.caja(s.M, [-g / 2 - .03, P.L + g / 2 + .03], [-g / 2 - .04, g / 2 + .04], [z + a_, z + a_ + .06], s.c(q["tapa"]), HORMIGON)
            if z + a_ > .5:
                s.choque([P.p(-g / 2, 0, -g / 2), P.p(P.L + g / 2, 0, -g / 2), P.p(P.L + g / 2, 0, g / 2), P.p(-g / 2, 0, g / 2)], z + a_)

    def s_valla(s, q):
        nota = str(q.get("nota") or "")
        z0 = q["z"][0] if q.get("z") else q.get("sobre", 0.)
        z1 = q["z"][1] if q.get("z") else z0 + q["alto"]
        col = s.c(q["color"])
        malla = "malla" in nota or "malla" in str(q.get("color"))
        m = re.search(r"cada (\d+(?:,\d+)?) ?m", nota)
        cada = float(m.group(1).replace(",", ".")) if m else 2.5
        for a, b in s.tramos(q):
            P = Plano(a, b)
            n = max(1, int(round(P.L / cada)))
            for i in range(n):
                P.reja(s.Q, [P.L * i / n, P.L * (i + 1) / n], [z0 + .02, z1], 0., col, 1 if "punta" in nota else 0, REJA if not malla or "barrote" in nota or "electrosoldada" in nota else MALLA)
            if not q.get("postes"):
                for i in range(n + 1):
                    c = P.p(P.L * i / n, 0)
                    s.M.barra((c[0], c[1], z0 - .2), (c[0], c[1], z1 + .04), .03, col, HIERRO, 5)
            s.choque([P.p(0, 0, -.1), P.p(P.L, 0, -.1), P.p(P.L, 0, .1), P.p(0, 0, .1)], z1)
        for i, c in enumerate(q.get("postes") or []):
            s.M.barra((*c, z0 - .3), (*c, z1 + .06), .055, col, HIERRO, 6)

    def s_barandilla(s, q):
        z0 = q["z"][0] if q.get("z") else q.get("sobre", 0.)
        z1 = q["z"][1] if q.get("z") else z0 + q["alto"]
        for a, b in s.tramos(q):
            s.baranda(a, b, [z0, z1], s.c(q["color"]), q.get("dibujo"), q.get("nota"))

    def s_reloj(s, q):
        """Esfera con aro, doce rayas y dos agujas, a las diez y diez."""
        r = q.get("radio") or q["diametro"] / 2
        n = np.array([*rumbo(q["rumbo"]), 0.])
        t = np.array([-n[1], n[0], 0.])                                     # a la derecha de quien mira
        c = np.array([*q["sitio"], q["z"] if not isinstance(q["z"], (list, tuple)) else sum(q["z"]) / 2]) + n * .03
        u = np.array([0, 0, 1.])
        def disco_(ra, d, col, mat=LISO, k=28):
            s.M.poli([c + n * d + t * ra * math.cos(2 * math.pi * i / k) + u * ra * math.sin(2 * math.pi * i / k) for i in range(k)], col, mat, n)
        A = [[c + n * d + t * ra * math.cos(2 * math.pi * i / 28) + u * ra * math.sin(2 * math.pi * i / 28) for i in range(28)] for ra, d in ((r, -.06), (r, .03), (r * .92, .03))]
        s.M.loft(A, "#26282a", LISO, duro=30)
        disco_(r * .93, .012, s.c(q["color"], "#eceeec"))
        def raya_(ang, r0, r1, w, d=.02):
            a = math.radians(ang)
            e, f = t * math.sin(a) + u * math.cos(a), t * math.cos(a) - u * math.sin(a)
            cara(s.M, [c + n * d + e * r0 - f * w, c + n * d + e * r0 + f * w, c + n * d + e * r1 + f * w, c + n * d + e * r1 - f * w], n, "#1d1e20", LISO)
        for h in range(12):
            raya_(h * 30, r * (.70 if h % 3 else .62), r * .86, r * (.022 if h % 3 else .04))
        raya_(305, -r * .1, r * .5, r * .035, .026)
        raya_(60, -r * .12, r * .74, r * .026, .031)

    def s_cruz(s, q):
        z0, z1 = q["z"]
        g = max(q.get("grueso") or .06, .035) / 2
        d = np.array([*rumbo((q.get("rumbo") or 0) + 90), 0.]) if q.get("rumbo") is not None else s.lado(q["sitio"])
        c = np.array([*q["sitio"], 0.])
        col, u = s.c(q["color"]), np.array([0, 0, 1.])
        n = np.cross(d, u)
        zb = q.get("brazo_z") or z0 + (z1 - z0) * .68
        s.M.caja(c + u * (z0 + z1) / 2, d * g, u * (z1 - z0) / 2, -n * g if np.cross(d, u) @ -n > 0 else n * g, col, HIERRO)
        s.M.caja(c + u * zb, d * (q.get("ancho") or (z1 - z0) * .6) / 2, u * g, n * g, col, HIERRO)

    def lado(s, p):
        """La dirección de la pared más cercana, para lo que no dice hacia dónde mira."""
        m = min(s.muros, key=lambda q: LineString([q.a, q.b]).distance(Point(p[:2])), default=None)
        return m.t3 if m is not None else np.array([1., 0, 0])

    def s_ventana(s, q):
        """Un hueco suelto en una pared curva o en cualquier sitio: caja que asoma un centímetro, con el fondo metido."""
        n = rumbo(q["rumbo"])
        t = np.array([-n[1], n[0]])
        w = q["ancho"] / 2
        a = np.array(q["sitio"], float)
        C = Plano(a - t * w, a + t * w)
        z = q["z"]
        C.figura(s.M, box(-.05, z[0] - .05, 2 * w + .05, z[1] + .05).difference(box(0, z[0], 2 * w, z[1])), -.015, "#f0ebe0", ENLUCIDO)
        C.canto(s.M, box(-.05, z[0] - .05, 2 * w + .05, z[1] + .05), -.015, .12, "#f0ebe0", ENLUCIDO, False)
        s.relleno(C, {"x": [0, 2 * w], "z": z, "color": q["color"], "nota": q.get("nota")}, box(0, z[0], 2 * w, z[1]), -.008, "puerta" if q["que"] == "puerta" else "ventana", -.015)

    def s_farola(s, q):
        """Poste con lámpara plana en la punta; de jardín: farol de campana."""
        for c in q.get("sitios") or [q["sitio"]]:
            z0, z1 = q.get("z") or (0., q["alto"])
            col = s.c(q["color"])
            if q["que"] == "farola de jardin":
                s.M.barra((*c, z0 - .2), (*c, z1 - .5), .05, col, HIERRO, 8, .035)
                s.M.torno(c, [(.09, z1 - .5), (.16, z1 - .42), (.18, z1 - .12)], "#e9ebe6", LISO, 10)
                s.M.torno(c, [(.24, z1 - .12), (.20, z1 - .04), (.05, z1 + .06)], col, HIERRO, 10, tapa1=col)
                continue
            s.M.barra((*c, z0 - .3), (*c, z1), .075, col, HIERRO, 8, .045)
            g = q.get("rumbo", 270)
            d = np.array([*rumbo(g), 0.])
            s.M.caja(np.array([*c, z1 + .02]) + d * .28, d * .36, np.array([-d[1], d[0], 0]) * .13, np.array([0, 0, .035]), col, HIERRO)

    def s_farol(s, q):
        z0, z1 = q["z"]
        c = q["sitio"]
        col = s.c(q["color"])
        s.M.torno(c, [(.05, z0), (.09, z0 + (z1 - z0) * .15), (.12, z0 + (z1 - z0) * .72)], "#d9d2b8", LISO, 6, duro=20)
        s.M.torno(c, [(.15, z0 + (z1 - z0) * .72), (.03, z1)], col, HIERRO, 6, duro=20)

    def s_antena(s, q):
        z0, z1 = q["z"]
        for k in ((0, 0), (.5, .3))[:2 if q["que"] == "antenas" else 1]:
            c = np.array(q["sitio"]) + k
            s.M.barra((*c, z0 - .2), (*c, z1), .03, s.c(q["color"], "#b8babb"), HIERRO, 5)
            for i in range(3):
                z = z1 - .15 - i * .28
                s.M.barra((c[0] - .4 + .08 * i, c[1], z), (c[0] + .4 - .08 * i, c[1], z), .012, s.c(q["color"], "#b8babb"), HIERRO, 4)

    def s_banderas(s, q, colores=(("#c1272d", "#f2c230", "#c1272d"), ("#a3182c",), ("#1f3f94",))):
        n = 3 if q["que"] == "banderas" else 1
        for i in range(n):
            c = np.array(q["sitio"], float) + np.array([1.3, .5]) * (i - (n - 1) / 2)
            h = q["alto"]
            s.M.barra((*c, -.2), (*c, h), .045, "#e8eaea", LISO, 7, .03)
            s.bandera((*c, h - .15), colores[i % len(colores)])

    def bandera(s, c, tiras, largo=1.35, alto=.9, g=75):
        """Tela que cae medio abierta, con ondas."""
        c = np.asarray(c, float)
        d = np.array([*rumbo(g), 0.])
        e = np.array([-d[1], d[0], 0])
        pesos = [1, 2, 1] if len(tiras) == 3 else [1] * len(tiras)
        z = 0.
        for col, k in zip(tiras, pesos):
            h = alto * k / sum(pesos)
            A = []
            for i in range(9):
                u = i / 8
                q = c + d * largo * u * .93 + e * .09 * math.sin(u * 9.) * u ** .5 - np.array([0, 0, 1.]) * (.22 * u ** 1.6)
                A.append((q - np.array([0, 0, z]), q - np.array([0, 0, z + h])))
            for lado in (1, -1):
                s.M.loft([[a, b][::lado] for a, b in A], col, TELA, cierra=False)
            z += h

    def s_campana(s, q):
        z0, z1 = q["z"]
        r, h = (q.get("diametro") or q["ancho"]) / 2, z1 - z0
        s.M.torno(q["sitio"], [(r * .96, z0), (r, z0 + .02), (r * .82, z0 + h * .22), (r * .66, z0 + h * .55), (r * .58, z0 + h * .84), (r * .3, z1)], s.c(q["color"]), LISO, 16, duro=60, tapa1=s.c(q["color"]))
        s.M.poli([(*v, z0 + .01) for v in circulo(q["sitio"], r * .95, 16)], "#2b2a28", HIERRO, (0, 0, -1))

    def s_yugo(s, q):
        z0, z1 = q["z"]
        t = s.lado(q["sitio"])
        u = np.array([0, 0, 1.])
        s.M.caja(np.array([*q["sitio"], (z0 + z1) / 2]), t * q["ancho"] / 2, np.cross(u, t) * .11, u * (z1 - z0) / 2, s.c(q["color"]), MADERA)

    # -------------------------------------------------------- plantas, choques y lo de lejos
    def plantas(s, sin=()):
        for q in s.f.get("plantas") or []:
            if q["que"] in sin:
                continue
            e = ESPECIE.get(q["que"]) or ESPECIE.get(q["que"].split(" ")[0])
            if e is None:
                print("SIN HACER planta", q["que"])
                continue
            l = [q["sitio"]] if q.get("sitio") else list(q.get("sitios") or [])
            if q.get("linea"):
                g = LineString(q["linea"])
                n = max(1, int(round(g.length / q.get("cada", 4.))))
                l += [g.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)]
            for i, c in enumerate(l):
                h = q["alto"] if not isinstance(q["alto"], (list, tuple)) else sum(q["alto"]) / 2
                k = 1 + .10 * math.sin(i * 7.3 + c[0])
                copa = q.get("copa") or {"cipres": .9, "washingtonia": 3.4, "naranjo": h * .8, "pino": h * .8, "bola": h * 1.3}.get(e, h * .75)
                s.p.plantas.append([c[0], c[1], h * (k if len(l) > 1 else 1), copa, e] + ([q["z0"]] if "z0" in q else []))

    def choque(s, P, alto):
        g = Polygon([tuple(v[:2]) for v in P])
        if g.is_valid and g.area > .01:
            s.p.choca.append(([tuple(v[:2]) for v in P], max(.3, min(float(alto), 3.5))))

    def choques(s):
        for v in s.f.get("volumenes") or []:
            if v["z"][0] < 1.6 and v["z"][1] > .35:
                P = v.get("poligono") or (circulo(v["centro"], v["radio"], 12) if v.get("centro") else None)
                if P is not None and v["que"] in ("prisma", "cilindro", "monton"):
                    s.choque(P, v["z"][1])

    def paredes(s):
        """Al final, cuando ya se sabe dónde van los huecos."""
        for m in s.muros:
            if m.visto:
                m.pinta(s.M)

    def desde_lejos(s, piso=3.05, minimo=2.2):
        L_ = s.L
        for v in s.f.get("volumenes") or []:
            if v.get("nombre") in s.salta or v["que"] in s.salta:
                continue
            z0, z1 = v["z"]
            col = s.c(v.get("color"))
            if v["que"] == "prisma":
                g = Polygon(v["poligono"])
                if (z1 - z0 < minimo and g.area < 40) or z1 < 1.2:
                    continue
                g = g.simplify(.35)
                P = antihorario(list(g.exterior.coords)[:-1])
                n = s.con_ventanas.get(id(v), 0)
                mat = s.mat(v.get("color"), v.get("acabado"))
                L_.prisma(P, z0 - (.5 if z0 < .1 else 0), z1, col, ENLUCIDO if mat not in (CRISTAL, LISO, LADRILLO) else mat, techo=s.c(v.get("techo"), "#cfcac0"), mat_techo=s.mat(v.get("techo"), si_no=AZOTEA), ex=max(1, int(round((z1 - z0) / piso))) if n >= 3 else 0)
            elif v["que"] in ("cuatro_aguas", "dos_aguas"):
                tejado(L_, v["poligono"], z0, z1, v["cumbrera"], min(.25, v.get("alero", 0.)), s.c(v.get("teja")), col, fino=False)
            elif v["que"] == "piramide":
                g = Polygon(v["poligono"]).centroid
                tejado(L_, v["poligono"], z0, z1, [v.get("cima") or (g.x, g.y)], min(.25, v.get("alero", 0.)), s.c(v.get("teja") or v.get("color")), mat=TEJA if v.get("teja") else ENLUCIDO, fino=False)
            elif v["que"] in ("cilindro", "cono", "cupula"):
                n = min(10, v.get("lados") or 10)
                r1 = v.get("radio_arriba", v["radio"]) if v["que"] != "cupula" else v["radio"] * .5
                L_.torno(v["centro"], [(v["radio"], z0 - (.5 if z0 < .1 else 0)), (r1, z1)], s.c(v.get("teja") or v.get("color")), TEJA if v.get("teja") else s.mat(v.get("color")), n, duro=None)
                if r1 > .3:
                    L_.poli([(*q, z1) for q in circulo(v["centro"], r1, n)], col, AZOTEA, (0, 0, 1))
        for c in s.f.get("caras") or []:
            if c.get("nombre") in s.salta:
                continue
            C = Plano(*c["linea"])
            for q in c.get("piezas") or []:
                if q["que"] == "cuerpo" and q["d"][0] != q["d"][1]:
                    a = abs(q["x"][1] - q["x"][0]) * abs(q["z"][1] - q["z"][0])
                    if abs(q["d"][1] - q["d"][0]) <= .1 and a > 2.5:
                        C.panel(L_, q["x"], q["z"], -.05, s.c(q["color"]), ENLUCIDO)
                    elif a > 4 and abs(q["d"][1] - q["d"][0]) > .3:
                        C.caja(L_, q["x"], q["d"], q["z"], s.c(q["color"]), ENLUCIDO, ("fondo", "suelo"))
                elif q["que"] == "pared_recortada":
                    g = Polygon(q["puntos"]).buffer(0).simplify(.15)
                    if g.area > 2:
                        m = Muro(*c["linea"], 0, 1, s.c(q["color"]), ENLUCIDO, perfil=list(g.exterior.coords)[:-1], grueso=q["d"][1] - q["d"][0], d=q["d"][0])
                        m.pinta(L_)

    def todo(s, sueltos_sin=(), plantas_sin=()):
        s.volumenes()
        s.caras()
        s.sueltos(sueltos_sin)
        s.plantas(plantas_sin)
        s.paredes()
        s.choques()
        if s.f.get("sustituye"):
            s.p.sustituye = list(s.f.get("fincas") or [])
        if s.con_lejos:
            s.desde_lejos()
        return s


def fotos_de_la_ficha(p, cuales=None, ojo=None, tam=(1100, 620), **k):
    """Las vistas de la ficha, desde el asiento del coche: mirar\\<id>_<n>.jpg"""
    p.escena(**k)
    for i, v in enumerate(p.f.get("vistas") or []):
        if cuales is None or i in cuales:
            p.foto(os.path.join(SITIOS, "mirar", "%s_%d.jpg" % (p.id, i)), v["desde"], v["rumbo"], -v["cabeceo"], v["campo"], ojo or v["ojo"], tam=tam)
