# -*- coding: utf-8 -*-
"""Quien esta donde en el barrio -> gente_sitios.json. Lo lee drive-your-tesla/src/barrio/gentio.ts; los cuerpos los hace haz_gente.py.
    python -I haz_gente_sitios.py [--dibuja SALIDA.png]
Los sitios salen de los datos: marquesinas, bancos, mesas y sombrillas de datos/calles, la arena y la orilla. Todo esta aqui y nada se sortea en el juego: mismo barrio, misma gente.
Rumbos en radianes (0 = norte, horario), como el juego. Una persona mira hacia su rumbo; tumbada, los pies van hacia su rumbo."""
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import random
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, unary_union

AQUI = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
D = os.path.dirname(AQUI) + "/datos/"
sys.path.insert(0, AQUI)
SOL, SOL_ALTO = math.radians(205), math.radians(58)                           # el de dia.ts: la sombra cae hacia el rumbo contrario

F_JOVEN = ["Female_Adult_01", "Female_Adult_03", "Female_Adult_08", "Female_Adult_12", "Female_Adult_13", "Female_Adult_17", "Sports_Female_02"]
M_JOVEN = ["Male_Adult_01", "Male_Adult_09", "Male_Adult_11", "Male_Adult_16", "Sports_Male_04", "Male_Adult_08"]
SENTADAS = ["Female_Adult_14", "Business_Female_02"]                          # las mayores en pantalon: a la de la falda no se la sienta, que las manos se le hunden en ella
F_MAYOR, M_MAYOR = ["Female_Adult_02", "Female_Adult_14", "Business_Female_02"], ["Male_Adult_14", "Male_Adult_03", "Male_Adult_05"]
NINA, NINO = ["Female_Child_01", "Female_Child_02"], ["Male_Child_01", "Male_Child_02"]
TOALLAS = [("#c8452f", "#efe6d2"), ("#1f5f9e", "#f1efe8"), ("#e2b33a", "#f4ead0"), ("#2d8a83", "#eef0e4"), ("#7a3f86", "#efe2ea"), ("#e07a4a", "#fbf0dc"), ("#26364f", "#d9d4c6"), ("#5f9a4a", "#f2efdc"), ("#d8567c", "#f6e8e8")]
LONAS = [("#2a5f9c", "#f0efe9"), ("#c43d33", "#f0efe9"), ("#2f7d5b", "#f0efe9"), ("#d79a2b", "#f3ecd9"), ("#3d4d6b", "#c9d3df")]
GORRAS = [("#23314f", "#23314f"), ("#8d1f24", "#2a2c30"), ("#5b7f94", "#33465f"), ("#3a5b46", "#3a5b46"), ("#2b2d31", "#2b2d31"), ("#c9b58c", "#7a6540"), ("#7d3b52", "#7d3b52"), ("#2f6fb0", "#24507e")]      # ninguna blanca: de lejos parecen cascos
CINTAS = ["#1d2230", "#7a2430", "#2f4a63", "#54412c", "#30503f"]


def azar(clave):
    return random.Random("barrio " + str(clave))


def dir_(h):
    return np.array([math.sin(h), math.cos(h)])


def lado(h):
    return np.array([math.cos(h), -math.sin(h)])


class Sitios:
    def __init__(self):
        self.fijos, self.cosas, self.ultimos, self.andan, self.caminos, self.grupos = [], [], [], [], [], 0

    def junta(self, ids):
        """Estos van juntos: aparecen, se apartan y se desvanecen a la vez. Un niño va siempre con su adulto."""
        ids = [i for i in ids if i is not None]
        for i in ids[1:]:
            self.fijos[i]["g"] = self.fijos[ids[0]]["g"]

    def cosa(self, que, p, h, a="#888888", b="#dddddd", dibujo=0, talla=1.):
        self.cosas.append(dict(q=que, x=round(float(p[0]), 2), y=round(float(p[1]), 2), h=round(h, 3), a=a, b=b, d=dibujo, t=talla))

    def persona(self, quien, p, h, que, **k):
        """k: gorra=(a, b) o sombrero='#…' · mano='movil' · mira=indice de con quien habla · talla"""
        self.grupos += 1
        if que.startswith("banco"):                                           # en esas posturas la cadera queda medio metro por detras del origen: p es donde va la cadera
            x, y = cadera("f" if "emale" in quien else "m", que)
            p = np.asarray(p, float) - lado(h) * x - dir_(h) * y
        o = dict(m=quien, x=round(float(p[0]), 2), y=round(float(p[1]), 2), h=round(h, 3), c=que, g=self.grupos)
        o.update(k)
        self.fijos.append(o)
        self.ultimos = [quien, *self.ultimos][:9]
        return len(self.fijos) - 1

    def elige(self, r, L, vale=lambda q: True):
        """Uno de la lista que no este ya al lado."""
        c = [q for q in L if vale(q)]
        q = [x for x in c if x not in self.ultimos]
        return r.choice(q or c)


def cadera(g, que, de={}):
    """Donde queda la cadera de una postura de banco, medida desde el origen: (a la derecha, hacia delante)."""
    if not de:
        import sys
        sys.path.insert(0, _JUEGO + "/pipeline/lib")
        import pack
        m, b = pack.read_pack(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gente.pack"))
        c = b["clips"].reshape(-1, 41, 4)
        for k, j in m["movimientos"].items():
            a, n = m["clips"][j]
            de[k] = (c[a:a + n, 40, :2] / 32767. * 2).mean(0)
    return de["%s %s" % (g, que)]


def poligono(q):
    z = q.get("zona") or q.get("poligono")
    if not z:
        return LineString(q["linea"]).buffer((q.get("ancho") or 2) / 2)
    return Polygon(z[0], z[1:]).buffer(0) if isinstance(z[0][0], (list, tuple)) else Polygon(z).buffer(0)


def lee(f):
    with open(D + f, encoding="utf-8") as a:
        return json.load(a)


# ------------------------------------------------------------------ las paradas, a mano
def paradas(S):
    for f in ("calles/avenida_mirador.json", "calles/avenida_ojos.json"):
        for q in lee(f)["cosas"]:
            if q["que"] != "marquesina":
                continue
            g, o = math.radians(q["rumbo"]) + math.pi, np.array([q["x"], q["y"]])      # el rumbo del dato es hacia donde mira; su malla (haz_cosas.py) mira hacia -y
            en = lambda x, y: o + lado(g) * x + dir_(g) * y                    # noqa: E731  x a la derecha, y hacia el cristal de atras; la calle queda hacia -y
            bus = [round(float(z), 1) for z in en(-22 if "ancho" in q else -20, -6.5)] + [1.7]      # por donde llega el autobus
            if "ancho" in q:                                                  # la del techo recto: banco de 3,1 m
                S.persona("Female_Adult_14", en(.72, .36), g + math.pi, "banco_b", canas="#857d71", arriba="#8fa6b8", encorva=.09, ve=bus)
                S.cosa("carro", en(1.36, .12), g + math.pi + .25, "#8c1f2c", dibujo=1)
                S.persona("Male_Adult_14", en(-.62, .35), g + math.pi, "banco_a", gorra=GORRAS[5], encorva=.10, arriba="#cfd3cf", ve=bus)
                S.persona("Female_Adult_08", en(-2.05, -1.05), g + math.pi + .55, "movil", mano="movil")
            else:                                                             # la del techo curvo: banco de 2,5 m
                S.persona("Business_Female_02", en(-.35, .34), g + math.pi, "banco_c", arriba="#c7b28f", encorva=.08, ve=bus)
                a = S.persona("Male_Adult_09", en(1.55, -.62), g + math.pi - .9, "charla_b")
                b = S.persona("Female_Adult_17", en(2.45, -.95), g + math.pi + 1.45, "escucha")
                S.fijos[a]["mira"], S.fijos[b]["mira"] = b, a
                S.junta([a, b])


# ------------------------------------------------------------------ bancos y mesas
def bancos(S):
    for f in ("playa", "navalcarnero"):
        for k, q in enumerate([q for q in lee("calles/%s.json" % f)["cosas"] if q["que"] == "banco"]):
            r = azar("banco %s %d" % (f, k))
            if r.random() < .42:
                continue
            g, o = math.radians(q["rumbo"]), np.array([q["x"], q["y"]])
            u, v = dir_(g), lado(g)
            dos = r.random() < .55
            xs = [-.42, .40] if dos else [r.choice([-.35, .3])]
            mayores = r.random() < .6
            ids = []
            for i, x in enumerate(xs):
                L = (M_MAYOR if (i + k) % 2 else SENTADAS) if mayores else (M_JOVEN if (i + k) % 2 else F_JOVEN)
                quien = S.elige(r, L)
                e = viste(r, quien, sombrero=.45)
                ids.append(S.persona(quien, o + v * x - u * .03, g + r.uniform(-.06, .06), r.choice(["banco_a", "banco_b", "banco_c"]), **e))
            S.junta(ids)
            if len(ids) == 2 and r.random() < .7:
                S.fijos[ids[0]]["mira"], S.fijos[ids[1]]["mira"] = ids[1], ids[0]
    for k, q in enumerate([q for q in lee("calles/playa.json")["cosas"] if q["que"] == "mesa_picnic"]):
        r = azar("mesa %d" % k)
        if r.random() < .45:
            continue
        g, o = math.radians(q["rumbo"]), np.array([q["x"], q["y"]])
        # en playa.py el tablero va a lo largo del rumbo, y los asientos a los dos lados, a 0,72 m
        u, v = dir_(g), lado(g)
        ids = []
        for s, x in r.sample([(-1, -.45), (-1, .42), (1, -.40), (1, .45)], r.choice([2, 3])):
            quien = S.elige(r, r.choice([F_JOVEN, M_JOVEN, M_MAYOR, SENTADAS]))
            ids.append(S.persona(quien, o + v * .74 * s + u * x, g + math.pi / 2 * (-s), r.choice(["banco_a", "banco_b", "banco_c"]), **viste(r, quien, .3)))
        S.junta(ids)
        for i, a in enumerate(ids):
            S.fijos[a]["mira"] = ids[(i + 1) % len(ids)]


TOCADOS = {}


def viste(r, quien, sombrero=.35, gorra=.35):
    """Gorra o sombrero, si a esa cabeza se le han hecho; y las canas de los mayores."""
    if not TOCADOS:
        sys.path.insert(0, AQUI)
        import ast
        src = open(AQUI + "/haz_gente.py", encoding="utf-8").read()
        d = ast.literal_eval(src[src.index("PERSONAS = {") + 11:src.index("\n}\n", src.index("PERSONAS = {")) + 2])
        TOCADOS.update({k: v[2].split() for k, v in d.items()})
    o, t = {}, TOCADOS[quien]
    if "sombrero" in t and r.random() < sombrero:
        o["sombrero"] = r.choice(CINTAS)
        if "emale" in quien and r.random() < .5:
            o["toca"] = "pamela"
    elif t and r.random() < gorra:                                            # gorra, o uno de tela de ala corta
        o["gorra"] = list(r.choice(GORRAS))
        if "gorra" not in t or r.random() < .4:
            o["toca"] = "pescador"
    if quien in F_MAYOR and quien != "Business_Female_02":                    # ella ya trae el pelo entre rubio y gris
        o["canas"] = r.choice(["#8f877b", "#a0988c", "#7d766c"] if quien == "Female_Adult_02" else ["#aea89c", "#9d968b", "#b7b1a6", "#8f887d"])      # con el pelo recogido, el blanco parece un gorro
    if quien in F_MAYOR + M_MAYOR:
        o["encorva"] = round(r.uniform(.06, .16), 2)
    return o


# ------------------------------------------------------------------ la playa
POSTURAS = {}


def posturas():
    if not POSTURAS:
        import ast
        src = open(AQUI + "/haz_gente.py", encoding="utf-8").read()
        d = ast.literal_eval(src[src.index("PERSONAS = {") + 11:src.index("\n}\n", src.index("PERSONAS = {")) + 2])
        POSTURAS.update({k: v[3].split() for k, v in d.items()})
    return POSTURAS


def playa(S):
    J, mar = lee("calles/playa.json"), lee("mar.json")
    arena = [poligono(q) for q in J["suelos"] if q["que"] == "arena"]
    seca = unary_union(arena).buffer(-.6)
    orilla = unary_union([LineString(o) for o in mar["orilla"]])
    no = unary_union([poligono(q).buffer(.6) for q in J["suelos"] if q["que"] in ("rocas", "hormigon", "muelle", "pasarela")] + [Point(q["x"], q["y"]).buffer(q["largo"] / 2 + .5) for q in J["cosas"] if q["que"] == "barca" and q.get("sobre")])
    somb = [q for q in J["cosas"] if q["que"].startswith("sombrilla")]
    postes = [np.array([q["x"], q["y"]]) for q in somb]
    P = posturas()
    ocupado = []

    def cabe(p, r):
        q = Point(*p)
        return seca.contains(q) and not no.contains(q) and orilla.distance(q) > 1.6 and all(np.hypot(*(p - o)) > r + s for o, s in ocupado) and all(np.hypot(*(p - o)) > .34 + r * .25 for o in postes)

    def mar_desde(p):
        a = nearest_points(orilla, Point(*p))[0]
        return math.atan2(a.x - p[0], a.y - p[1])

    def tumba(r, p, h, L):
        """Alguien en su toalla. Devuelve si cabe."""
        que = r.choice(["tumba_a", "tumba_b", "bocabajo", "suelo_a", "suelo_b", "tumba_b", "suelo_a"])
        c = [q for q in L if que in P[q]]
        if not c or not cabe(p, .55):
            return None
        quien = S.elige(r, c)
        S.cosa("toalla", p, h, *r.choice(TOALLAS), dibujo=r.randrange(3))
        ocupado.append((p, .50))
        return S.persona(quien, p, h, que, **({} if que[:5] in ("tumba", "bocab") else viste(r, quien, .3, .4)))

    def sienta(r, p, h, L):
        c = [q for q in L if "silla_playa" in P[q]]
        if not c or not cabe(p, .45):
            return None
        quien = S.elige(r, c)
        S.cosa("silla", p, h, *r.choice(LONAS))
        ocupado.append((p, .45))
        return S.persona(quien, p, h, "silla_playa", **viste(r, quien, .34, .32))
    sombra = -dir_(SOL) / math.tan(SOL_ALTO)
    TODOS = F_JOVEN + M_JOVEN
    for k, q in enumerate(somb):
        r = azar("sombrilla %.1f %.1f" % (q["x"], q["y"]))
        o = np.array([q["x"], q["y"]])
        if not seca.contains(Point(*o)) or r.random() < .36:
            continue
        c = o + sombra * (float(q.get("alto") or 2.1) - .35 - .3)             # el centro de la sombra, a la altura de quien esta sentado
        h = mar_desde(o) + r.uniform(-.35, .35)
        u, v = dir_(h), lado(h)
        e = r.random()
        if e < .34:                                                           # dos en sus toallas
            S.junta([tumba(r, c + v * .62 * s + u * r.uniform(-.2, .2), h + r.uniform(-.12, .12), TODOS) for s in (-1, 1)])
            if r.random() < .7:
                S.cosa("cesta", c - u * 1.25 + v * r.uniform(-.5, .5), r.uniform(0, 6), r.choice(TOALLAS)[0])
        elif e < .62:                                                         # dos mayores en sus sillas, con la nevera en medio
            ids = [sienta(r, c + v * .55 * s, h - .10 * s, L) for s, L in ((-1, SENTADAS + F_JOVEN[1:2]), (1, M_MAYOR + ["Male_Adult_11", "Male_Adult_08"]))]
            S.junta(ids)
            if None not in ids and r.random() < .8:
                S.fijos[ids[0]]["mira"], S.fijos[ids[1]]["mira"] = ids[1], ids[0]
            S.cosa("nevera", c + v * r.choice([-1.05, 1.05]) - u * .1, h + r.uniform(-.3, .3), r.choice(["#2a5f9c", "#2a5f9c", "#b8322c"]))
        elif e < .86:                                                         # una familia: uno en la silla, otro en la toalla y el niño jugando con la arena, siempre a su lado
            a = sienta(r, c + v * .55, h, F_JOVEN + M_JOVEN)
            b = tumba(r, c - v * .55, h, TODOS)
            p = c + u * 1.15 + v * r.uniform(.25, .75)                        # a un brazo del adulto de la silla
            if a is not None and cabe(p, .4):
                n = S.elige(r, NINA + NINO)
                S.junta([a, b, S.persona(n, p, h + math.pi + r.uniform(-.7, .7), "suelo_c", **viste(r, n, 0, .5))])
                S.fijos[a]["mira"] = len(S.fijos) - 1
                ocupado.append((p, .4))
                S.cosa("cubo", p + u * .12 + v * .50, r.uniform(0, 6), r.choice(["#c43d33", "#e2b33a", "#2f6fb0"]))
                if r.random() < .5:
                    S.cosa("pelota", c + u * 2.3 - v * .9, r.uniform(0, 6))
        else:                                                                 # uno solo
            tumba(r, c, h, TODOS)
            S.cosa("cesta", c - u * 1.2, r.uniform(0, 6), r.choice(TOALLAS)[0])
    # ---- al sol, sin sombrilla
    x0, y0, x1, y1 = seca.bounds
    r, n = azar("al sol"), 0
    for _ in range(900):
        p = np.array([r.uniform(x0, x1), r.uniform(y0, y1)])
        if n > 13 or not cabe(p, 2.6):
            continue
        h = mar_desde(p) + r.uniform(-.4, .4)
        if tumba(r, p, h, TODOS) is not None:
            n += 1
            if r.random() < .5:
                tumba(r, p + lado(h) * 1.15, h + r.uniform(-.1, .1), TODOS)
    # ---- de pie en la orilla, mirando al agua
    linea = [g for g in (orilla.geoms if hasattr(orilla, "geoms") else [orilla])]
    s, r = 6., azar("orilla")
    tot = unary_union(arena)
    for g in linea:
        s = r.uniform(4, 14)
        while s < g.length:
            q = g.interpolate(s)
            p = np.array([q.x, q.y])
            s += r.uniform(9, 34)
            t = g.interpolate(min(s - 8, g.length))
            if tot.distance(q) > .3 or no.contains(q):
                continue
            # hacia dentro: el lado en el que hay arena
            e = g.interpolate(min(g.project(q) + .5, g.length))
            a = math.atan2(e.x - p[0], e.y - p[1])
            d = next((w for w in (a + math.pi / 2, a - math.pi / 2) if tot.contains(Point(*(p + dir_(w) * 1.2)))), None)
            if d is None:
                continue
            en = p + dir_(d) * r.uniform(.45, 1.1)
            if any(np.hypot(*(en - o)) < 1.2 for o, _ in ocupado):
                continue
            alma = d + math.pi + r.uniform(-.5, .5)
            quien = S.elige(r, TODOS + M_MAYOR[:1])
            que = "jarras" if "jarras" in P[quien] and r.random() < .75 else r.choice(["mira", "quieto", "espera"])
            i = S.persona(quien, en, alma, que, **viste(r, quien, .35, .4))
            ocupado.append((en, .5))
            if r.random() < .5:                                               # con alguien al lado: a veces un niño, siempre del lado de la arena
                L = NINA + NINO if r.random() < .5 else F_JOVEN + M_JOVEN
                w = en + lado(alma) * r.choice([-1, 1]) * (.52 if L[0] == NINA[0] else .72) + dir_(d) * .2
                n = S.elige(r, L)
                j = S.persona(n, w, alma + r.uniform(-.3, .3), r.choice(["mira", "quieto", "espera"]), **viste(r, n, .3, .5))
                S.junta([i, j])
                if r.random() < .5:
                    S.fijos[i]["mira"] = j
                ocupado.append((w, .5))

    # ---- en el agua, a donde cubre de la cintura al pecho: solo adultos
    r, agua, puestos = azar("en el agua"), unary_union([Polygon(q[0], q[1:]).buffer(0) for q in mar["poligonos"]]), []
    for _ in range(4000):
        if len(puestos) > 15:
            break
        g = r.choice(linea)
        q = g.interpolate(r.uniform(0, g.length))
        if tot.distance(q) > .5:                                              # solo delante de la playa
            continue
        a = r.uniform(0, 2 * math.pi)
        p = np.array([q.x, q.y]) + dir_(a) * r.uniform(17, 40)
        o = Point(*p)
        d = orilla.distance(o)
        if not agua.contains(o) or not 16 < d < 40 or no.distance(o) < 5 or any(np.hypot(*(p - w)) < 13 for w in puestos):
            continue
        puestos.append(p)
        z = mar["nivel"] - .78 - .42 * min(1., (d - 16) / 18)
        h, n = mar_desde(p) + r.uniform(-1.2, 1.2) + (math.pi if r.random() < .5 else 0), r.choice([1, 2, 2, 3])
        ids = []
        for k in range(n):
            b = h + k * 2 * math.pi / n + r.uniform(-.3, .3)
            quien = S.elige(r, ["Female_Adult_03", "Female_Adult_08", "Female_Adult_17", "Sports_Female_02", "Male_Adult_01", "Male_Adult_09", "Male_Adult_16", "Sports_Male_04"])      # en camiseta: con camisa o con chaqueta no se baña nadie
            ids.append(S.persona(quien, p + (dir_(b) * r.uniform(.62, .85) if n > 1 else 0), (b + math.pi if n > 1 else h), r.choice(["charla", "escucha", "charla_b"]) if n > 1 else r.choice(["mira", "quieto"]), z=round(z + r.uniform(-.05, .05), 2), **viste(r, quien, .12, .14)))
        S.junta(ids)
        for k, i in enumerate(ids):
            if n > 1:
                S.fijos[i]["mira"] = ids[(k + 1) % n]


# ------------------------------------------------------------------ quien se pasea
SALIDA = np.array([392.8, -458.4])                                      # la salida de la web: inicio_web de indice.json


def paseos(S):
    """Vueltas a las manzanas y tramos de acera (gente_caminos.py). En una vuelta entera todos van en el mismo sentido y al mismo paso; en un tramo de ida y vuelta van dos como mucho, cada uno por su lado."""
    import gente_caminos as K
    C = K.caminos([(q["x"], q["y"], .32) for q in S.fijos] + [(q["x"], q["y"], .3) for q in S.cosas if q["q"] == "carro"])
    andares = {"f": ["anda_a", "anda_b", "anda_c"], "m": ["anda_a", "anda_b", "anda_c"]}
    for k, q in enumerate(C):
        p, z = q["p"], q["libre"]
        S.caminos.append(dict(p=[round(float(x), 2) for a, b in zip(p, z if "doble" in q else np.clip((z - .42) / .18, 0, 1)) for x in (*a, b)], l=round(q["largo"], 2), c=int(q["cerrado"])))
        r = azar("camino %.0f %.0f" % (p[0][0], p[0][1]))
        cerca = float(np.hypot(*(p - SALIDA).T).min())
        ancha = float(np.percentile(abs(z), 30)) > (.6 if "doble" in q else .56)
        mar = p[:, 0].mean() > 880
        if q["cerrado"]:
            n, paso = max(1, int(round(q["largo"] / ((62 if cerca < 330 or mar else 95) if "doble" in q else 42)))), r.uniform(1.0, 1.22)
        else:
            n, paso = (2 if q["largo"] > 60 else 1) if cerca < 330 or mar else (2 if q["largo"] > 110 else 1), 0
            if cerca > 330 and not mar and r.random() < .25:
                continue
        s = r.uniform(0, 20)
        for j in range(n):
            v = paso or r.uniform(.95, 1.28)
            e = r.random()
            s0 = s if q["cerrado"] else (q["largo"] + 3.4 * v) * j * r.uniform(.85, 1.1) + r.uniform(0, 30)
            s += q["largo"] / n * r.uniform(.8, 1.15)
            S.grupos += 1
            solo = 0 if q["cerrado"] or n == 1 else (.30 if j else -.30)

            def anda(quien, l, **o):
                g = "f" if "emale" in quien else "m"
                mayor = quien in F_MAYOR + M_MAYOR
                S.andan.append(dict(m=quien, k=k, s=round(s0, 1), l=round(l, 2), v=round(v, 3), c=o.pop("c", None) or ("anda_paseo" if mayor and v < 1.05 else r.choice(andares[g])), g=S.grupos, **{**viste(r, quien, .30, .32), **o}))
                S.ultimos = [quien, *S.ultimos][:9]
            if ancha and (n == 1 or q["cerrado"]) and e < .52:                # dos juntos
                dentro = -q["calle"] * .27                                    # el lado que no da a la calzada
                if e < .24:                                                   # un adulto con un niño, y el niño por dentro
                    v = min(v, 1.08)
                    anda(S.elige(r, F_JOVEN + M_JOVEN + F_MAYOR[:1]), -dentro)
                    anda(S.elige(r, NINA + NINO), dentro)
                else:
                    mayores = r.random() < .45
                    v = min(v, 1.0) if mayores and not q["cerrado"] else v
                    a, b = (F_MAYOR, M_MAYOR) if mayores else (F_JOVEN, r.choice([M_JOVEN, F_JOVEN]))
                    anda(S.elige(r, a), .30)
                    anda(S.elige(r, b), -.30)
            elif ancha and q["cerrado"] and e > .82:                          # con su perro, que va un poco por delante y del lado de la correa
                quien = S.elige(r, r.choice([F_JOVEN, M_JOVEN, F_MAYOR, M_MAYOR]))
                perro = r.choice(["Dog_Beagle_01", "Dog_Beagle_01", "Dog_GermanShepard_01"])
                v = min(v, 1.12)
                anda(quien, -.20, mano="correa")
                S.andan.append(dict(m=perro, k=k, s=round(s0, 1), l=.34, d=.62 if "Beagle" in perro else .66, v=round(v, 3), c="anda_a", mano="collar", g=S.grupos))
            else:
                L = r.choice([F_JOVEN, M_JOVEN, F_JOVEN, M_JOVEN, F_MAYOR + M_MAYOR])
                quien = S.elige(r, L)
                if L[0] == F_MAYOR[0] and not q["cerrado"]:
                    v = min(v, .92)
                anda(quien, solo, **(dict(mano="movil") if L is not F_MAYOR and r.random() < .10 else {}))
    return C


def charlas(S, C):
    """Vecinos parados de charla, arrimados a la tapia donde la acera es ancha."""
    r, n = azar("charlas"), 0
    C = [{**q, "p": q["eje"][0], "libre": q["eje"][1]} if "eje" in q else q for q in C]
    sitios = [(q, i) for q in C for i in range(8, len(q["p"]) - 8, 9) if q["libre"][i] > .98]
    r.shuffle(sitios)
    puestos = []
    for q, i in sorted(sitios, key=lambda w: float(np.hypot(*(w[0]["p"][w[1]] - SALIDA))) + r.uniform(0, 260)):
        p = q["p"][i]
        d = q["p"][i + 1] - q["p"][i - 1]
        d /= max(np.hypot(*d), 1e-6)
        der = np.array([d[1], -d[0]])
        o = p - der * q["calle"] * min(q["libre"][i] - .28, .95)
        if any(np.hypot(*(o - w)) < 45 for w in puestos) or n >= 26:
            continue
        puestos.append(o)
        n += 1
        h = math.atan2(*d) + r.uniform(-.3, .3)
        L = r.choice([(F_MAYOR, M_MAYOR), (F_JOVEN, M_JOVEN), (F_MAYOR, F_JOVEN), (M_JOVEN, M_MAYOR)])
        a, b = S.elige(r, L[0]), S.elige(r, L[1])
        i0 = S.persona(a, o - dir_(h) * .43, h + r.uniform(-.2, .2), r.choice(["charla", "charla_b"]), **viste(r, a, .3, .3))
        i1 = S.persona(b, o + dir_(h) * .43, h + math.pi + r.uniform(-.2, .2), "escucha", **viste(r, b, .3, .3))
        S.fijos[i0]["mira"], S.fijos[i1]["mira"] = i1, i0
        S.junta([i0, i1])


def dibuja(S, f, caja):
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = caja
    k = min(1900 / (x1 - x0), 1100 / (y1 - y0))
    im = Image.new("RGB", (int((x1 - x0) * k), int((y1 - y0) * k)), (60, 110, 140))
    d = ImageDraw.Draw(im)
    P = lambda x, y: ((x - x0) * k, (y1 - y) * k)                              # noqa: E731
    for q in lee("calles/playa.json")["suelos"]:
        d.polygon([P(*z) for z in poligono(q).exterior.coords], fill={"arena": (214, 200, 160), "paseo": (170, 170, 165), "parque": (180, 160, 120)}.get(q["que"], (120, 130, 130)))
    for q in lee("calles/playa.json")["cosas"]:
        if q["que"].startswith("sombrilla"):
            a, b = P(q["x"], q["y"])
            d.ellipse([a - k, b - k, a + k, b + k], outline=(200, 60, 40))
    for q in S.cosas:
        a, b = P(q["x"], q["y"])
        d.rectangle([a - 2, b - 2, a + 2, b + 2], fill=(40, 70, 160))
    for q in S.fijos:
        a, b = P(q["x"], q["y"])
        d.ellipse([a - .25 * k, b - .25 * k, a + .25 * k, b + .25 * k], fill=(20, 20, 20))
        e = P(q["x"] + math.sin(q["h"]) * .8, q["y"] + math.cos(q["h"]) * .8)
        d.line([a, b, *e], fill=(220, 30, 30))
    im.save(f)


def pintado(x, y, r=.7, V={}):
    """[altura, cuesta hacia el este, cuesta hacia el norte] de la arena que se pinta (la malla de las teselas), que no es al milimetro la que pisa el coche: una toalla a dos centimetros del suelo parece una losa."""
    import pack

    def malla(t):
        if t not in V:
            f = AQUI + "/teselas/%d_%d.pack" % t
            V[t] = None
            if os.path.exists(f):
                _, b = pack.read_pack(f)
                P = np.frombuffer(b["suelo_vb"].tobytes(), np.uint8).reshape(-1, 32)
                p = np.frombuffer(P[:, :12].tobytes(), "<f4").reshape(-1, 3)
                V[t] = p[b["suelo_ib"].reshape(-1, 3).astype(int)].astype(float)
        return V[t]

    def z(x, y):
        t = malla((int(x // 250), int(y // 250)))
        if t is None:
            return None
        t = t[(t[:, :, 0].min(1) <= x) & (t[:, :, 0].max(1) >= x) & (t[:, :, 1].min(1) <= y) & (t[:, :, 1].max(1) >= y)]
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
        d = np.where(np.abs(d) < 1e-9, 1e-9, d)
        u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d
        v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
        k = (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1 + 1e-4)
        return float((u * a[:, 2] + v * b[:, 2] + (1 - u - v) * c[:, 2])[k].max()) if k.any() else None
    q = [z(x, y), z(x + r, y), z(x - r, y), z(x, y + r), z(x, y - r)]
    return None if None in q else [round(q[0], 3), round((q[1] - q[2]) / (2 * r), 4), round((q[3] - q[4]) / (2 * r), 4)]


def main():
    S = Sitios()
    paradas(S)
    n = [len(S.fijos)]
    bancos(S)
    n.append(len(S.fijos))
    playa(S)
    n.append(len(S.fijos))
    C = paseos(S)
    charlas(S, C)
    # quien pisa la arena: se pinta a ras del terreno (playa.py, pinta_suelos), y suelo.height() le suma los 14 cm de la acera
    A = unary_union([poligono(q) for q in lee("calles/playa.json")["suelos"] if q["que"] == "arena"]).buffer(.05)
    en_arena = 0
    for q in S.fijos + S.cosas:
        if A.contains(Point(q["x"], q["y"])):
            q["s"] = 1
            en_arena += 1
            if "z" not in q:
                a = pintado(q["x"], q["y"])
                if a is not None:
                    q["p"] = a
    print("en la arena: %d personas y cosas" % en_arena)
    # ningun niño sin su adulto: se comprueba al escribir
    for q in S.fijos + S.andan:
        if q["m"] in NINA + NINO:
            assert any(w["g"] == q["g"] and w["m"] not in NINA + NINO and not w["m"].startswith("Dog") for w in (S.fijos if "x" in q else S.andan)), q
    print("charlas %d, paseantes %d en %d caminos; con niño %d" % (len(S.fijos) - n[2], len(S.andan), len(S.caminos), sum(q["m"] in NINA + NINO for q in S.andan)))
    o = dict(fijos=S.fijos, cosas=S.cosas, caminos=S.caminos, andan=S.andan)
    with open(AQUI + "/gente_sitios.json.nuevo", "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(AQUI + "/gente_sitios.json.nuevo", AQUI + "/gente_sitios.json")
    print("paradas %d, bancos y mesas %d, playa %d; cosas %d" % (n[0], n[1] - n[0], n[2] - n[1], len(S.cosas)))
    if "--dibuja" in sys.argv:
        dibuja(S, sys.argv[sys.argv.index("--dibuja") + 1], (1140, -700, 1330, -590))


if __name__ == "__main__":
    main()
