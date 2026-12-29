# -*- coding: utf-8 -*-
r"""Junta lo medido: bordillos (bordes.json), tapias (muros.json) y coches aparcados (coches.json).

1. Donde hay coches aparcados «encima de la acera», lo que se tomó por acera es la franja de aparcar: el bordillo pasa a 40 cm del costado de los
   coches, en todo el trozo seguido de la misma anchura. (Medido: con el bordillo bien puesto, el costado queda a 40 cm; los otros salen a -1,8 m.)
2. Donde la tapia de verdad está más cerca de la calzada que la línea del Catastro (60 cm o más, en un trozo largo y que se note), la finca se estira.

Entra bordes_fundidos.json (copia de bordes.json antes de esto; se hace sola). Salen bordes.json y fincas_tapia.json. Uso: python -I ajusta_bordes.py"""
import math
import os
import shutil
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import numpy as np
from muros import cadenas
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

D = os.path.join(c.BAJADO, "limpio")
f = lambda n: os.path.join(D, n + ".json")
if not os.path.exists(f("bordes_fundidos")):
    shutil.copy2(f("bordes"), f("bordes_fundidos"))
B = c.lee_json(f("bordes_fundidos"))
for k, q in enumerate(B):
    q["k"] = k
clave = lambda q: (round(q["a"][0], 1), round(q["a"][1], 1), round(q["b"][0], 1), round(q["b"][1], 1))
MU = {clave(q): q for q in c.lee_json(f("muros"))}
largo = lambda q: math.dist(q["a"], q["b"])

# ---------------------------------------------------------------- 1. los coches
por = {}
for q in c.lee_json(f("coches")):
    if q["bordillo"] and (q["cruz"] < .4 or q["cruz"] > .75):
        por.setdefault(q["trozo"], []).append((q["u0"] + q["sombra"], q))
CAD = cadenas([q for q in B if q.get("ancho") and q.get("algo")])
movidos, metros, sitios = 0, 0., []
for cad in CAD:
    S = np.cumsum([0] + [largo(q) for q in cad])
    mitad = (S[1:] + S[:-1]) / 2
    an = np.array([q["ancho"] for q in cad], float)
    mu = np.array([MU[clave(q)]["muro"] if clave(q) in MU and MU[clave(q)]["nota"] > 3 else 0. for q in cad])
    C = [(i, u, w) for i, q in enumerate(cad) for u, w in por.get(q["k"], ())]
    # una acera de hasta 2,1 m es normal: ahí el coche se ha juntado con la sombra de la tapia y no dice nada
    # y lo que toca la tapia no es un coche: es la sombra o una copa (se miró en Móstoles y en Lavapiés)
    malos = [(i, u, w) for i, u, w in C if an[i] - u > .75 and an[i] - mu[i] > 2.1 and u - mu[i] > 1.15]
    buenos = {i for i, u, _ in C if abs(an[i] - u + .4) < .75}
    if not malos:
        continue
    toca = {}
    for i, u, w in malos:
        cerca = [x for x in malos if abs(mitad[x[0]] - mitad[i]) < 30]
        normal = 3.4 < w["largo"] < 5.6 and w["ancho"] < 2.6
        if len(cerca) < 2 and not (normal and an[i] - mu[i] > 2.7):
            continue
        k = float(np.median([x[1] for x in cerca])) - .35
        for paso in (1, -1):
            j = i
            while 0 <= j < len(cad) and abs(mitad[j] - mitad[i]) < 60 and an[j] > k + .6 and abs(an[j] - an[i]) < 1.1 and not (j in buenos and j != i):
                toca.setdefault(j, []).append((abs(mitad[j] - mitad[i]), k))
                j += paso
    for j, l in toca.items():
        v = min(l)[1]
        if v < max(mu[j] + .8, .3):
            continue
        if v < an[j] - .4 and an[j] - mu[j] > 1.9:
            cad[j]["ancho_antes"], cad[j]["ancho"] = cad[j]["ancho"], round(v, 2)
            movidos += 1
            metros += largo(cad[j])
            sitios.append((cad[j]["a"], round(an[j] - v, 1), round(v - mu[j], 1)))
print("coches: %d trozos de bordillo, %.0f m de calle, se acercan a la tapia; lo que ganan (percentiles 10, 50, 90): %s" % (movidos, metros, np.percentile([s[1] for s in sitios], [10, 50, 90]).round(1)), "| acera que queda:", np.percentile([s[2] for s in sitios], [5, 25, 50, 75, 95]).round(1))

# los sitios que se han mirado uno a uno en la foto (coches_mirados.json): ahí el coche manda sin más preguntas
m_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "coches_mirados.json")
if os.path.exists(m_):
    Q = c.lee_json(m_)["coches"]
    linea = STRtree([LineString([q["a"], q["b"]]) for q in B])
    ve, n_ = {}, 0
    for x, y, la, an_, gi in Q:
        g = math.radians(gi)
        e1, e2 = np.array([math.cos(g), math.sin(g)]) * la / 2, np.array([-math.sin(g), math.cos(g)]) * an_ / 2
        P4 = [np.array([x, y]) + w for w in (e1 + e2, e1 - e2, -e1 - e2, e2 - e1)]
        t_ = [k for k in linea.query(Point(x, y), predicate="dwithin", distance=11) if B[k].get("ancho") and B[k].get("algo") and (np.array([x, y]) - B[k]["a"]) @ np.array(B[k]["n"]) > 0]
        if not t_:
            continue
        k = min(t_, key=lambda k: math.dist(((np.array(B[k]["a"]) + B[k]["b"]) / 2), (x, y)))
        N = np.array(B[k]["n"])
        u0 = min(float((p - B[k]["a"]) @ N) for p in P4) + max(0., -float(N @ np.array([-.88, .47]))) * .8
        ve.setdefault(k, []).append(u0)
    por_k = {k: float(np.median(v)) for k, v in ve.items()}
    for cad in CAD:
        S = np.cumsum([0] + [largo(q) for q in cad])
        mitad = (S[1:] + S[:-1]) / 2
        base = [q.get("ancho_antes") or q["ancho"] for q in cad]
        tengo = [(mitad[i], por_k[q["k"]], base[i]) for i, q in enumerate(cad) if q["k"] in por_k]
        for i, q in enumerate(cad):
            cerca_ = [(abs(mitad[i] - s_), u) for s_, u, b_ in tengo if abs(mitad[i] - s_) < 22 and abs(b_ - base[i]) < 1.0]
            if cerca_:
                nuevo = max(.6, float(np.median([u for d_, u in sorted(cerca_)[:3]])) - .35)
                if nuevo < base[i] - .5:
                    q["ancho_antes"], q["ancho"] = base[i], round(nuevo, 2)
                    n_ += 1
    print("sitios mirados: %d coches, %d trozos de bordillo se acercan a la tapia" % (len(Q), n_))

# lo leído a mano en las tiras (hoja_calle.py), calle a calle: manda sobre lo de arriba
TAPIA = {}
from hoja_calle import marco, ruta      # noqa: E402
for w in c.lee_json(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bordillos_a_mano.json")):
    l = LineString(w["linea"]) if "linea" in w else ruta([tuple(float(v) for v in q.split(",")) for q in w["ruta"].split()])
    sg, n_ = 1 if w["lado"] == "i" else -1, 0
    for q in B:
        m = (np.array(q["a"]) + q["b"]) / 2
        if l.distance(Point(m)) > 14:
            continue
        s_ = l.project(Point(m))
        if not w["s"][0] <= s_ <= w["s"][1]:
            continue
        P_, N_ = marco(l, [s_])
        t_ = float((m - P_[0]) @ N_[0]) * sg
        if t_ < 1.5 or float(np.array(q["n"]) @ N_[0]) * sg > -.8:             # del otro lado, o de una calle que cruza
            continue
        n_ += 1
        if w.get("sin_coches"):
            q["ancho"] = q.pop("ancho_antes", q.get("ancho"))
        if "bordillo" in w or w.get("sin_coches"):
            q["a_mano"], q["manda"], q["algo"], q["fia"] = True, True, True, 1
        if "bordillo" in w:
            q.setdefault("ancho_antes", q.get("ancho"))
            q["ancho"] = round(max(.3, t_ - w["bordillo"]), 2)
        if "tapia" in w:
            TAPIA[clave(q)] = round(t_ - w["tapia"], 2)
    print("a mano:", w["que"], w["s"], n_, "trozos")
# y las calles con perfil medido a pie de calle: la acera de cada lado, desde la tapia de cada ficha. Es lo que más manda
import perfiles      # noqa: E402
for nombre, m, u, n, S_, T_, W_ in perfiles.lados():
    n_, dif = 0, []
    for q in B:
        z = (np.array(q["a"]) + q["b"]) / 2
        s_, t_ = float((z - m) @ u), float((z - m) @ n)
        if not S_[0] - 1.5 < s_ < S_[-1] + 1.5 or np.array(q["n"]) @ n < .95:
            continue
        pared, w = float(np.interp(s_, S_, T_)), float(W_[np.abs(S_ - s_).argmin()])
        if abs(t_ - pared) > 3.6:
            continue
        nuevo = round(pared + w - t_, 2)
        dif.append(nuevo - (q.get("ancho") or nuevo))
        q.setdefault("ancho_antes", q.get("ancho") or nuevo)
        q["ancho"], q["a_mano"], q["manda"], q["algo"], q["fia"] = nuevo, True, True, True, 1
        if not (q.get("tipo") or "").startswith("baldosa"):
            q["tipo"] = "baldosa_gris"
        n_ += 1
    print("perfil:", nombre, "%.0f m, %d trozos; el bordillo se mueve (percentiles 10, 50, 90): %s" % (S_[-1] - S_[0], n_, np.percentile(dif, [10, 50, 90]).round(2) if dif else "-"))
for q in B:
    q.pop("k")
if "--solo-fincas" not in sys.argv:                                   # bordes.json obliga a rehacer las calles enteras; las fincas, solo su último paso
    c.guarda_json(f("bordes"), B)

# ---------------------------------------------------------------- 2. las tapias
s, _ = K.lee(sin_tapias=True)
P = [p for p in s["parcelas"].values() if not K.es_via(p["ref"])]
arb = STRtree([p["g"] for p in P])
casas = {ref: unary_union([g for p in s["partes"].get(ref, []) if p["plantas"] > 0 for g in K.partes(p["g"])]) for ref in s["edificios"]}
suma, resta, cuanto = {}, {}, {}


def tapia_(q):
    """Las dos maneras de medirla (muros.py) tienen que decir lo mismo; si no, no se sabe. Comprobado a ojo en 18 frentes: así falla menos de 40 cm."""
    if q["alto"] >= 2.4 or q.get("borde") is None or q["fuerza"] < 12:
        return np.nan
    if q["nota"] > 2 and abs(q["muro"] - q["borde"]) < .8:
        v = (q["muro"] + q["borde"]) / 2
        return v + .2 if v < 0 else v                                  # por dentro, el canto claro de la tapia se confunde con la acera
    if q["nota"] == 0 and np.array(q["n"]) @ np.array([-.88, .47]) > .3 and q["fuerza"] > 18:
        return q["borde"]                                              # la sombra de la tapia tapaba la acera: solo vale la segunda manera
    return np.nan


for cad in cadenas(c.lee_json(f("muros"))):
    m = np.array([tapia_(q) for q in cad])
    L = np.array([largo(q) for q in cad])
    S = np.cumsum(L) - L / 2
    if np.isfinite(m).sum() < 2:
        continue
    fijo = np.array([TAPIA.get(clave(q), np.nan) for q in cad])
    # alisado: mediana de 14 m a cada lado, con lo que se note
    v = np.array([np.nanmedian(m[np.abs(S - x) < 14]) if np.isfinite(m[np.abs(S - x) < 14]).sum() >= max(2, .4 * (np.abs(S - x) < 14).sum()) else np.nan for x in S])
    v = np.where(np.isfinite(fijo), fijo, v)
    for q, x, mano in zip(cad, v, np.isfinite(fijo)):
        cerca = -120 < q["a"][0] < 520 and -540 < q["a"][1] < 100      # en el centro se afina más; lejos, solo lo que se ve de sobra
        if not np.isfinite(x) or ((x < (.55 if cerca else .8) and x > (-.8 if cerca else -1.1)) or q["alto"] >= 2.4) and not mano:
            continue
        x = float(np.clip(x, -2.5, min(3, q["ancho"] - .9)))
        a, b, n = np.array(q["a"]), np.array(q["b"]), np.array(q["n"])
        l = LineString([a, b])
        for i in arb.query(l, predicate="dwithin", distance=.35):
            z = l.intersection(P[i]["g"].buffer(.35))
            if z.length < .3:
                continue
            t = [float(l.project(Point(w))) / l.length for g in getattr(z, "geoms", [z]) for w in g.coords]
            p0, p1 = a + (b - a) * min(t), a + (b - a) * max(t)
            ref = P[i]["ref"]
            if ref not in casas or casas[ref].is_empty:              # un solar: no hay tapia que mover
                continue
            if x > 0:
                suma.setdefault(ref, []).append(Polygon([p0 - n * .3, p1 - n * .3, p1 + n * x, p0 + n * x]))
            else:
                resta.setdefault(ref, []).append(Polygon([p0 + n * .1, p1 + n * .1, p1 + n * x, p0 + n * x]))
            cuanto.setdefault(ref, []).append((round(x, 2), l.length))
G = {p["ref"]: p["g"] for p in P}
sale, orden = {}, sorted(set(suma) | set(resta))
for ref in orden:
    g = G[ref]
    if ref in suma:
        g = unary_union([g, *suma[ref]])
        g = g.buffer(.7, join_style="mitre").buffer(-.7, join_style="mitre")          # las esquinas entre dos lados que se mueven
        g = g.difference(unary_union([G[P[i]["ref"]] for i in arb.query(g) if P[i]["ref"] != ref]))
    if ref in resta:
        g = g.difference(unary_union(resta[ref]).difference(casas.get(ref, Polygon()).buffer(.3)))
    g = g.buffer(-.15, join_style="mitre").buffer(.15, join_style="mitre")
    g = max(K.partes(g), key=lambda q: q.area, default=None)
    if g is None or g.area < .6 * G[ref].area:
        continue
    G[ref] = g
    sale[ref] = [[round(x, 2), round(y, 2)] for x, y in g.simplify(.05).exterior.coords[:-1]]

# las que barrio-miradas ha medido en la calle y no van por el Catastro («corrida»): mandan sobre todo lo anterior
import glob      # noqa: E402
for h in sorted(glob.glob(os.path.join(c.DATOS, "fichas", "*.json"))):
    d = c.lee_json(h)
    ref = os.path.basename(h)[:14]
    L = [w for w in d.get("frentes") or () if w.get("corrida") and w.get("linea") and len(w["linea"]) == 2]
    if not L or ref not in G or ref in K.retoques().get("fincas", {}):
        continue
    g = G0 = next(p["g"] for p in P if p["ref"] == ref)
    for w in L:
        p, q = np.array(w["linea"][0], float), np.array(w["linea"][1], float)
        u = (q - p) / math.dist(p, q)
        n = np.array([u[1], -u[0]])                              # hacia la calle
        g = g.difference(Polygon([p - u * .5, q + u * .5, q + u * .5 + n * 6, p - u * .5 + n * 6]))
        dentro = Polygon([p, q, q - n * 3.2, p - n * 3.2])
        g = unary_union([g, dentro])
    g = g.buffer(.6, join_style="mitre").buffer(-.6, join_style="mitre")
    for w in L:                                                  # la esquina no puede volver a salir por fuera de la línea
        p, q = np.array(w["linea"][0], float), np.array(w["linea"][1], float)
        u = (q - p) / math.dist(p, q)
        n = np.array([u[1], -u[0]])
        g = g.difference(Polygon([p - u * .5, q + u * .5, q + u * .5 + n * 6, p - u * .5 + n * 6]))
    otras = unary_union([(Polygon(sale[z["ref"]]) if z["ref"] in sale else z["g"]) for z in P if z["ref"] != ref and z["g"].distance(G0) < 1])
    g = max(K.partes(g.difference(otras).buffer(-.1, join_style="mitre").buffer(.1, join_style="mitre")), key=lambda z: z.area)
    print("por su ficha:", ref, "%.0f -> %.0f m2" % (G0.area, g.area))
    sale[ref] = [[round(x, 2), round(y, 2)] for x, y in g.simplify(.04).exterior.coords[:-1]]
c.guarda_json(f("fincas_tapia"), sale)
A = np.array([x for l in cuanto.values() for x, _ in l])
print("tapias: %d fincas cambian; metros de línea movidos: %.0f; cuánto (percentiles 5, 25, 50, 75, 95): %s" % (len(sale), sum(w for l in cuanto.values() for _, w in l), np.percentile(A, [5, 25, 50, 75, 95]).round(2)))
