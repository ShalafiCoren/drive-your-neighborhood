# -*- coding: utf-8 -*-
"""De las copas vistas (arboles.py) a la capa `arboles`: junta las dos mitades, las lleva al marco del mapa, quita lo que no es árbol, pone altura y especie, y escribe datos\\arboles.

Lo que se ha mirado a ojo (arboles_ojo.json: palmeras, pinos, cipreses…) manda sobre la regla.
Uso: python -I especies.py mira        solo cuenta
     python -I especies.py escribe
     python -I especies.py hojas x0 y0 x1 y1 salida_ [rmin]     hojas de recortes numerados para nombrarlas a ojo"""
import collections
import glob
import hashlib
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import numpy as np
import shapely
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
from encaje import Campo

LIMPIO = os.path.join(c.BAJADO, "limpio")
OJO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arboles_ojo.json")
PINARES = 260                                                    # m2 de copa seguida a partir de los que es un pinar o una arboleda


# cuánto se corre en la foto lo alto, en metros por metro de altura, según la columna de teselas (inclina.py, y ocho palmeras medidas a mano). La foto es un mosaico de varias pasadas.
INCLINA = {-2: (.06, -.07), -1: (.15, -.18), 0: (.04, -.19), 1: (-.14, -.2), 2: (-.19, -.19), 3: (-.06, -.24), 4: (-.07, -.2), 5: (.05, -.19),
           (0, -5): (.1, .26), (1, -5): (.12, .26), (2, -5): (.05, .18), (3, -5): (.08, .27)}          # la fila del sur es de otra pasada: ahí lo alto se va al norte


def al_pie(x, y, alto):
    """De donde sale la copa en la foto al sitio del tronco."""
    a, b = INCLINA.get((int(x // 250), int(y // 250))) or INCLINA.get(int(x // 250), (0, 0))
    return x - a * alto * .8, y - b * alto * .8


def azar(x, y, k=0):
    """Un número fijo para cada sitio, para que rehacer no cambie el árbol."""
    return int(hashlib.md5(("%.1f %.1f %d" % (x, y, k)).encode()).hexdigest()[:8], 16) / 0xffffffff


def lee():
    T = []
    for n in ("oeste", "este", "costa"):
        T += (c.lee_json(os.path.join(LIMPIO, "arboles_vistos_%s.json" % n)) if os.path.exists(os.path.join(LIMPIO, "arboles_vistos_%s.json" % n)) else [])
    x, y = Campo().inv([t["x"] for t in T], [t["y"] for t in T])
    for t, a, b in zip(T, x, y):
        t["fx"], t["fy"], t["x"], t["y"] = t["x"], t["y"], float(a), float(b)          # f*: en la foto tal cual
    # el mismo árbol visto desde dos teselas vecinas
    xy = np.array([(t["x"], t["y"]) for t in T])
    A = STRtree(shapely.points(xy))
    fuera = set()
    for i, j in zip(*A.query(shapely.points(xy), predicate="dwithin", distance=1.6)):
        if i < j and T[i]["tesela"] != T[j]["tesela"] and i not in fuera and j not in fuera:
            fuera.add(i if T[i]["R"] < T[j]["R"] else j)
    return [t for k, t in enumerate(T) if k not in fuera]


def capas():
    q = collections.defaultdict(list)
    for capa in ("calzadas", "aceras", "parcelas", "edificios"):
        for f in glob.glob(os.path.join(c.DATOS, capa, "*.json")):
            for p in c.lee_json(f):
                L = [e["poligono"] for e in p["partes"]] if capa == "edificios" else [p["poligono"]]
                for a in L:
                    g = Polygon(a[0], a[1:])
                    if not g.is_valid:
                        g = g.buffer(0)
                    q[capa].append((g, p))
    return {k: (STRtree([g for g, _ in v]), v) for k, v in q.items()}


def donde(T, Q):
    P = shapely.points([(t["x"], t["y"]) for t in T])
    for capa, (A, v) in Q.items():
        for t in T:
            t[capa] = None
        for i, j in zip(*A.query(P, predicate="intersects")):
            if T[i][capa] is None:
                T[i][capa] = v[j][1]
    A, v = Q["edificios"]
    for i, j in zip(*A.query(P, predicate="intersects")):
        T[i]["en_casa"] = float(shapely.distance(v[j][0].boundary, P[i]))
    return T


RASGOS = ("L", "a", "b", "grano", "larga", "d", "R")


def clave(t):
    return "%.0f_%.0f" % (t["fx"], t["fy"])


def _z(T):
    return np.array([[t[k] for k in RASGOS] + [min(t["laser"] or 0, 8), t["laser"] is None, t["R"] - t["d"], abs(t["b"])] for t in T], float)


def aprende(T, ojo):
    """Con los que se han mirado a ojo, a distinguir una copa del césped de plástico, las sombras y los bordes. -> función que da la probabilidad de que NO sea un árbol."""
    S = [t for t in T if clave(t) in ojo and not t["pinar"]]
    X, y = _z(S), np.array([1. if ojo[clave(t)] == "no" else 0. for t in S])
    m, s = X.mean(0), X.std(0) + 1e-6
    f = lambda X: (lambda Z: np.c_[Z, Z[:, :8] ** 2 - 1, np.ones(len(Z))])(np.clip((X - m) / s, -3, 3))

    def entrena(X, y):
        A, w = f(X), np.zeros(f(X[:1]).shape[1])
        for _ in range(25):                                                     # logística con freno (Newton)
            p = 1 / (1 + np.exp(-A @ w))
            H = A.T @ (A * (p * (1 - p))[:, None]) + np.eye(len(w)) * 2.0
            w -= np.linalg.solve(H, A.T @ (p - y) + 2.0 * w)
        return w
    g = np.random.default_rng(5).integers(0, 6, len(y))
    p = np.zeros(len(y))
    for k in range(6):
        w = entrena(X[g != k], y[g != k])
        p[g == k] = 1 / (1 + np.exp(-f(X[g == k]) @ w))
    print("aprendido de %d mirados (%d no son árbol): acierta %.0f %% de los que no y %.0f %% de los árboles, en los que no ha visto" % (len(y), y.sum(), 100 * (p[y > .5] > .5).mean(), 100 * (p[y < .5] < .5).mean()))
    w = entrena(X, y)
    return lambda T: 1 / (1 + np.exp(-f(_z(T)) @ w))


def vale(t, no=0.):
    """¿Es una planta? Manda lo mirado a ojo; si no, lo aprendido de lo mirado (`no`), y que sea verde de verdad."""
    if t["huerto"] and not t["laser"]:
        return False                                                            # monte bajo: es verde, pero no son árboles
    if t["aceras"] and t["R"] < 2.4 and t["larga"] < 1.9 and t["a"] < -1.25:
        return True                                                             # el árbol de la acera o de la mediana: la sombra en el suelo no es verde
    if not t["pinar"] and no > .5:
        return False
    if t.get("en_casa", 0) > .9 and not (t["laser"] and t["laser"] > 5):
        return False
    if t["laser"]:
        return t["a"] < -.9
    lim = -1.9 if t["parcelas"] and t["parcelas"]["tipo"] in ("casa", "jardin") else -2.5
    if t["calzadas"] is not None:
        lim = -3.0
    return t["a"] < lim and (t["R"] < 3.2 or t["a"] < -3) and t["grano"] > 3


def pon(t, ojo):
    """-> [x, y, alto, copa, especie] o None si no es un árbol."""
    x, y, R, h = t["x"], t["y"], t["R"], t["laser"]
    visto = ojo.get(clave(t))
    if visto == "no":
        return None
    if isinstance(visto, dict):
        x, y, R, h, visto = x + visto["dx"], y + visto["dy"], visto["R"], visto.get("alto", h), visto["e"]
    k, k2 = azar(x, y), azar(x, y, 1)
    copa = 2 * R
    suelo = t["parcelas"]["tipo"] if t["parcelas"] else "calle"
    if visto:
        e = visto
    elif t["pinar"]:
        if R < 1.35:
            return None                                                         # el pico de una copa que asoma por el borde
        e = "pino_pinar"
        copa = min(copa, 9.5)
    elif t["aceras"] and copa < 5:
        e, h = "ficus", (h if h and 1.5 < h < 7 else 1.1 * copa + 1.4)          # árbol de calle: tronco limpio y copa redonda
    elif t["huerto"]:
        e = "olivo" if t["b"] < 1.5 else "limonero" if azar(round(x / 40), round(y / 40)) < .7 else "naranjo"          # un huerto entero es de lo mismo
        h, copa = min(h or 3, 4.2), min(copa, 5.4)
    elif h and h > 9 and copa < .42 * h:
        e = "washingtonia"
    elif h and h > 6.5 and copa > 4.2:
        e = "pino"
    elif copa > 4.6:
        e = "pimentero" if t["b"] > 3.2 else "olivo" if t["a"] > -2.2 and k < .6 else "ficus" if k < .6 else "pino" if (h or 5) > 4 else "ficus"
    elif copa > 2.6:
        e = "olivo" if t["a"] > -2.1 and t["b"] < 2.5 else "limonero" if t["b"] > 4 and k < .7 else "naranjo" if k < .5 else "ficus" if k < .65 else "limonero" if k < .8 else "pimentero"
    else:
        e = "adelfa" if k < .3 else "seto_hoja" if k < .55 else "naranjo" if k < .75 else "bola" if k < .85 else "cica"
    # la altura
    if e in ("washingtonia", "cipres"):
        alto = h or 7 + 4 * k2
        copa = min(copa, 3.4 if e == "washingtonia" else 1.8)
    elif e in ("datilera", "canaria"):
        alto = max(h or 0, copa * .75, 3.) if h else 3.2 + .5 * copa * k2
    elif t["pinar"] and e.startswith("pino"):
        alto = h if h and h > 5 else t["pinar"] * (.9 + .2 * k2)
        copa = min(copa, 10.5)
    else:
        copa = min(copa, 11.)
        tipo = .8 * copa + .7 + .5 * k2
        alto = tipo if not h else max(h, .55 * copa + .5)          # el láser es de hace ocho años: si la copa es mucho más ancha que alta, ha crecido
        if h and h > 2.4 * copa + 2 and not visto:
            alto = 1.3 * copa + 1                                     # el láser dio en otra cosa: un cable, un poste, un alero
    if e in ("adelfa", "seto_hoja", "bola", "cica"):
        alto = min(alto, 3.2 if e == "adelfa" else 2.4)
    x, y = al_pie(x, y, alto)
    return [round(x, 2), round(y, 2), round(float(alto), 2), round(float(copa), 2), "pino" if e == "pino_pinar" else e]


if __name__ == "__main__":
    orden = sys.argv[1]
    T = donde(lee(), capas())
    ojo = c.lee_json(OJO) if os.path.exists(OJO) else {}
    # un pinar es una masa de copas con más árboles altos alrededor; lo demás son jardines, setos y arriates que se tocan
    alta = [t for t in T if t["masa"] and (t["laser"] or 0) > 6]
    A = STRtree(shapely.points([(t["x"], t["y"]) for t in alta]))
    cerca = collections.defaultdict(list)
    for i, j in zip(*A.query(shapely.points([(t["x"], t["y"]) for t in T]), predicate="dwithin", distance=11)):
        cerca[i].append(alta[j]["laser"])
    import calles
    s_, o_ = calles.lee()
    H = [Polygon(v["xy"]).buffer(0) for v in o_["vias"].values() if v["tags"].get("landuse") == "orchard" and len(v["xy"]) > 3]
    H = shapely.union_all([g for g in H if -600 < g.centroid.x < 1600 and -1350 < g.centroid.y < 600])
    en = shapely.contains(H, shapely.points([(t["x"], t["y"]) for t in T])) if not H.is_empty else np.zeros(len(T), bool)
    for t, q in zip(T, en):
        t["huerto"] = bool(q) or bool(t["parcelas"]) and t["parcelas"]["tipo"] == "cultivo"
    for i, t in enumerate(T):
        t["pinar"] = float(np.median(cerca[i])) if t["masa"] and len(cerca[i]) >= 5 and (t["laser"] is None or t["laser"] > 5) else 0
    # en el agua no hay árboles, por mucha alga que se vea
    f = os.path.join(c.DATOS, "mar.json")
    if os.path.exists(f):
        m = c.lee_json(f)["poligonos"][0]
        agua = shapely.contains(Polygon(m[0], m[1:]).buffer(1.), shapely.points([(t["x"], t["y"]) for t in T]))
        T = [t for t, q in zip(T, agua) if not q]
    P = aprende(T, ojo)(T) if len(ojo) > 100 else np.zeros(len(T))
    V = [t for t, p in zip(T, P) if (ojo[clave(t)] != "no" if clave(t) in ojo else vale(t, p))]
    if orden == "hojas":
        import cv2
        from tiras import Foto
        x0, y0, x1, y1 = [float(v) for v in sys.argv[2:6]]
        rmin = float(sys.argv[7]) if len(sys.argv) > 7 else 1.3
        S = [t for t in V if x0 <= t["x"] < x1 and y0 <= t["y"] < y1 and not t["pinar"] and t["R"] >= rmin and clave(t) not in ojo]
        S.sort(key=lambda t: (round(-t["y"] / 25), t["x"]))
        foto, lado, k, col = Foto(encajada=False), 13., 11, 12
        n, por = int(lado * k), 12 * 9
        idx = {}
        for h in range(0, len(S), por):
            filas = []
            for f in range(h, min(h + por, len(S)), col):
                fila = []
                for i in range(f, f + col):
                    if i >= min(h + por, len(S)):
                        fila.append(np.zeros((n + 4, n + 4, 3), np.uint8))
                        continue
                    t = S[i]
                    X, Y = np.meshgrid(t["fx"] + (np.arange(n) + .5) / k - lado / 2, t["fy"] - (np.arange(n) + .5) / k + lado / 2)
                    im = foto.color(X, Y)
                    im = cv2.convertScaleAbs(im, alpha=1.25, beta=6)
                    cv2.circle(im, (n // 2, n // 2), int(t["R"] * k), (0, 255, 255), 1)
                    a = "%d" % i
                    cv2.putText(im, a, (3, 13), 0, .45, (0, 0, 0), 3)
                    cv2.putText(im, a, (3, 13), 0, .45, (255, 255, 255), 1)
                    b = ("%.0f" % t["laser"]) if t["laser"] else "-"
                    cv2.putText(im, b, (n - 24, 13), 0, .42, (0, 0, 0), 3)
                    cv2.putText(im, b, (n - 24, 13), 0, .42, (80, 255, 80), 1)
                    fila.append(cv2.copyMakeBorder(im, 2, 2, 2, 2, cv2.BORDER_CONSTANT))
                    idx[i] = clave(t)
                filas.append(np.hstack(fila))
            cv2.imencode(".jpg", np.vstack(filas), [1, 88])[1].tofile("%s%d.jpg" % (sys.argv[6], h // por))
        c.guarda_json(sys.argv[6] + "indice.json", idx)
        print(len(S), "recortes en", math.ceil(len(S) / por), "hojas")
        sys.exit()
    R = [(t, pon(t, ojo)) for t in V]
    R = [(t, q) for t, q in R if q]
    for x, y, h, copa, e in ojo.get("sueltos", ()):                   # palmeras altas con el tronco medido por el láser
        x, y = (float(v) for v in Campo().inv(x, y))
        R = [(t, q) for t, q in R if math.hypot(q[0] - x, q[1] - y) > 2.2 or q[2] > 4 and q[4] == "pino"]
        R.append((dict(pinar=0, laser=h, calzadas=None), [round(x, 2), round(y, 2), h, copa, e]))
    print(len(T), "copas;", len(V), "valen;", len(R), "escritas |", collections.Counter(q[4] for _, q in R).most_common())
    a1 = [(t, q) for t, q in R if -100 < q[0] < 500 and -520 < q[1] < 80]
    print("anillo 1:", len(a1), "| en pinar", sum(bool(t["pinar"]) for t, _ in a1), "| con láser", sum(bool(t["laser"]) for t, _ in a1), "| en la calzada", sum(t["calzadas"] is not None for t, _ in a1), "| miradas a ojo", len(ojo))
    if orden == "escribe":
        por = collections.defaultdict(list)
        for t, q in R:
            por[int(q[0] // 250), int(q[1] // 250)].append(q)
        for i, j in c.teselas(-2, -5, 5, 1):
            if (i, j) in c.VIEJAS or "--costa" in sys.argv:
                c.guarda_json(os.path.join(c.DATOS, "arboles", "%d_%d.json" % (i, j)), sorted(por[i, j]))
        print("escritas")
