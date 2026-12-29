# -*- coding: utf-8 -*-
"""Calzadas, aceras, bordillos y red a partir de las parcelas del Catastro y los ejes de OSM.

La idea: la calle es lo que queda ENTRE las parcelas. Metiendo hacia dentro el ancho de la acera sale el bordillo, paralelo a la línea de
fachada y con las esquinas como están. El eje de OSM solo dice por dónde va cada calle y cómo se llama. Donde no hay parcelas a los lados
(campo), la calzada es el eje con su ancho.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math
import pickle
import comun as c
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, MultiPoint, MultiPolygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

# medio ancho máximo que puede tener la calzada a cada lado del eje, y ancho corriente donde no hay parcelas que la encajen
TOPE = {"motorway": 7, "trunk": 7, "primary": 9, "secondary": 8, "tertiary": 9, "residential": 7.5, "living_street": 6, "unclassified": 5, "service": 4,
        "motorway_link": 4, "trunk_link": 4, "primary_link": 4, "secondary_link": 4, "tertiary_link": 4, "track": 1.8, "construction": 3, "busway": 3.5}
ANCHO = {"motorway": 11, "trunk": 9, "primary": 7.4, "secondary": 7, "tertiary": 7, "residential": 6, "living_street": 5, "unclassified": 4.6, "service": 3.6,
         "motorway_link": 5.5, "trunk_link": 5.5, "primary_link": 5, "secondary_link": 5, "tertiary_link": 5, "track": 3, "construction": 5, "busway": 3.5}
CARRILES = {"motorway": 2, "trunk": 2, "primary": 2, "secondary": 2, "tertiary": 2, "residential": 2, "living_street": 1, "unclassified": 2, "service": 1, "track": 1}
LIMITE = {"motorway": 120, "trunk": 90, "primary": 50, "secondary": 50, "tertiary": 50, "residential": 30, "living_street": 20, "unclassified": 50, "service": 20, "track": 30}
TIERRA = ("dirt", "ground", "unpaved", "compacted", "gravel", "fine_gravel", "sand", "earth", "grass")


def lee_osm():                  # los .pkl los escriben lee_catastro.py y lee_osm.py en esta misma carpeta: no vienen de fuera
    with open(os.path.join(c.BAJADO, "limpio", "osm.pkl"), "rb") as f:
        return pickle.load(f)


def lee(sin_tapias=False):
    return lee_catastro(sin_tapias), lee_osm()


def lee_catastro(sin_tapias=False):
    with open(os.path.join(c.BAJADO, "limpio", "catastro.pkl"), "rb") as f:
        s = pickle.load(f)
    # casas que el Catastro pinta lejos de donde están: se llevan a su sitio (retoques.json, mueve_casas)
    for w in retoques().get("mueve_casas", ()):
        for p in s["partes"].get(w["ref"], ()):
            if p["id"].split("_")[-1] in w["partes"]:
                p["g"] = shapely.transform(p["g"], lambda q, m=np.array(w["partes"][p["id"].split("_")[-1]]): q + m)
        if w["ref"] in s["edificios"]:
            s["edificios"][w["ref"]]["g"] = unary_union([p["g"] for p in s["partes"][w["ref"]]])
    # la tapia de verdad no siempre va por la línea del Catastro: lo medido en la foto (ajusta_bordes.py) y, por encima, lo puesto a mano
    f = os.path.join(c.BAJADO, "limpio", "fincas_tapia.json")
    for l in (c.lee_json(f) if os.path.exists(f) and not sin_tapias else {}, retoques().get("fincas", {}) if not sin_tapias else {}):
        for ref, p in l.items():
            if ref in s["parcelas"]:
                s["parcelas"][ref]["g"] = Polygon(p).buffer(0)
    if not sin_tapias:
        for w in retoques().get("fincas_menos", ()):
            z = Polygon(w["poligono"])
            for p in s["parcelas"].values():
                if p["g"].intersects(z) and not es_via(p["ref"]):
                    p["g"] = max(partes(p["g"].difference(z)), key=lambda q: q.area)
    return s


def firme(t):
    s = t.get("surface", "")
    if s in TIERRA or (t["highway"] == "track" and s not in ("asphalt", "concrete", "paved")):
        return "tierra"
    return "hormigon" if s == "concrete" else "adoquin" if s in ("paving_stones", "sett", "cobblestone") else "asfalto"


_man = None


def manual():
    global _man
    if _man is None:
        f = os.path.join(c.CASA, "guiones", "manual.json")
        _man = c.lee_json(f) if os.path.exists(f) else {}
    return _man


def vias_coche(o, caja):
    r = []
    M = manual().get("vias", {})
    for v in o["vias"].values():
        h = v["tags"].get("highway")
        m = M.get(str(v["id"]), {})
        if h in ANCHO and v["tags"].get("area") != "yes" and not m.get("quita"):
            if "tramo" in m:                                 # solo estos vértices: el resto no existe
                a, b = m["tramo"]
                v = dict(v, xy=v["xy"][a:b], nodos=v["nodos"][a:b])
            if "eje" in m:
                assert len(m["eje"]) == len(v["xy"]), v["id"]    # punto por punto: los cruces son esos mismos
                v = dict(v, xy=[tuple(p) for p in m["eje"]])
            if "firme" in m:
                v = dict(v, tags=dict(v["tags"], surface=m["firme"]))
            g = LineString(v["xy"])
            if g.length > .5 and g.intersects(caja):
                r.append((v, g))
    return r


def partes(g):
    if g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]


def es_via(ref):
    """En rústica, los caminos, las carreteras y las ramblas son parcelas con número 09001 en adelante (30035A01109012)."""
    return len(ref) == 14 and ref[5].isalpha() and ref[9:11] == "09"


def suelo_publico(s, vias, caja):
    """Lo que no es de ninguna parcela, más las parcelas que son una calle: las de vías públicas y las estrechas y sin casa por donde pasa una."""
    a = STRtree([g for _, g in vias])
    g = []
    for p in s["parcelas"].values():
        if not p["g"].intersects(caja) or es_via(p["ref"]):
            continue
        if p["ref"] not in s["edificios"]:
            largo = sum(vias[i][1].intersection(p["g"]).length for i in a.query(p["g"], predicate="intersects") if vias[i][0]["tags"]["highway"] != "track")
            if largo > 30 and p["g"].area / largo < 20:
                continue
        g.append(p["g"])
    return caja.difference(unary_union(g))


class Rayos:
    """Lanza muchos rayos a la vez contra los bordes de unos polígonos o contra líneas sueltas. Dice a qué distancia choca cada uno y con cuál."""
    def __init__(self, geos, lineas=False):
        if lineas:
            self.s = np.array(geos, dtype=object)
        else:
            q = [np.asarray(a.coords)[:, :2] for g in geos for p in partes(g) for a in [p.exterior, *p.interiors]]
            self.s = shapely.linestrings(np.concatenate([np.stack([a[:-1], a[1:]], 1) for a in q])) if q else np.array([], dtype=object)
        self.t = STRtree(self.s)

    def tira(self, O, D, largo, vale=None, desde=0.0):
        O, D = np.asarray(O, float), np.asarray(D, float)
        r = shapely.linestrings(np.stack([O + D * desde, O + D * largo], 1))
        i, j = self.t.query(r, predicate="intersects")
        dist, quien = np.full(len(O), np.inf), np.full(len(O), -1)
        if vale is not None and len(i):
            z = vale(i, j)
            i, j = i[z], j[z]
        if len(i):
            d = shapely.distance(shapely.points(O[i]), shapely.intersection(r[i], self.s[j]))
            for a in np.argsort(-d, kind="stable"):
                dist[i[a]], quien[i[a]] = d[a], j[a]
        return dist, quien


_lados = {}


def lados_manzana():
    """bordes.json con lo leído a ojo encima: en `aceras_lado`, los lados que caen en la caja y miran hacia `hacia` llevan ese ancho, o ninguno."""
    f = os.path.join(c.BAJADO, "limpio", "bordes.json")
    if not os.path.exists(f):
        return []
    k = os.path.getmtime(f)
    if k in _lados:
        return _lados[k]
    L = c.lee_json(f)
    _lados.clear()
    _lados[k] = L
    for m in manual().get("aceras_lado", []):
        x0, y0, x1, y1 = m["caja"]
        for q in L:
            if not q.get("a_mano") and x0 < q["a"][0] < x1 and y0 < q["a"][1] < y1 and q["n"][0] * m["hacia"][0] + q["n"][1] * m["hacia"][1] > .7 * math.hypot(*m["hacia"]):
                q["algo"], q["fia"], q["manda"] = True, 1, True
                if m.get("ancho") is not None:
                    q["ancho"] = m["ancho"]
                    q["tipo"] = m.get("tipo", "baldosa_gris")
                else:
                    q["tipo"] = "tierra"
                    q["ancho"] = m.get("arcen", q.get("ancho") or 1)
    return L


def bordillos_medidos():
    """Los trozos de bordillo que se han medido en la foto (bordes.json): línea, normal hacia la calle y su ficha."""
    r = []
    for q in lados_manzana():
        if q.get("ancho") and q.get("algo"):
            n = q["n"]
            r.append((LineString([(q["a"][0] + n[0] * q["ancho"], q["a"][1] + n[1] * q["ancho"]), (q["b"][0] + n[0] * q["ancho"], q["b"][1] + n[1] * q["ancho"])]), n, q))
    return r


def rellena(v, bien):
    x = np.arange(len(v))
    return np.interp(x, x[bien], v[bien]) if bien.any() else v


def suaviza(v, n=5):
    from scipy.ndimage import median_filter, uniform_filter1d
    return uniform_filter1d(median_filter(v, min(n, len(v)), mode="nearest"), min(n, len(v)), mode="nearest")


def franjas(vias, pub, man=None, BA=None):
    """Los dos bordes de cada vía, metro a metro: el bordillo medido desde la parcela si lo hay, y si no el borde del firme visto en la foto."""
    from bandas import puntos
    man = man or {}
    BA = BA if BA is not None else c.lee_json(os.path.join(c.BAJADO, "limpio", "bandas.json"))
    bm = bordillos_medidos()
    bm = [q for q in bm if q[2]["fia"] > .3]
    ar = Rayos([g for g, _, _ in bm], lineas=True) if bm else None
    nb = np.array([q[1] for q in bm]) if bm else None
    manda = np.array([bool(q[2].get("manda")) for q in bm] + [False])
    r = {}
    for v, g in vias:
        b, h = BA.get(str(v["id"])), v["tags"]["highway"]
        m = man.get(str(v["id"]), {})
        S, P, N = puntos(g)
        medio = ANCHO[h] / 2
        if b and len(b["s"]) == len(S):
            i, d, fia = np.array(b["i"]), np.array(b["d"]), np.array(b["fia"])
        else:
            i, d, fia = np.full(len(S), medio), np.full(len(S), -medio), np.zeros(len(S))
        bien = fia > .35
        if bien.sum() < .15 * len(S):                       # la foto no dice nada: el ancho corriente, centrado
            i, d, bien = np.full(len(S), medio), np.full(len(S), -medio), np.ones(len(S), bool)
        i, d = rellena(i, bien), rellena(d, bien)
        cen = suaviza((i + d) / 2, 9)
        lados = []
        for sg, borde in ((1, i), (-1, d)):
            K, hay = borde.copy(), np.zeros(len(S), bool)
            tope = m.get("izq" if sg > 0 else "der", 2.6 if h not in ("track",) else 0)
            ab = m.get("abre")
            if ab and (ab["lado"] == "izq") == (sg > 0):         # aquí la calzada llega más allá del firme oscuro (carril bici, aparcamiento)
                q = ab["caja"]
                tope = np.where((P[:, 0] > q[0]) & (P[:, 1] > q[1]) & (P[:, 0] < q[2]) & (P[:, 1] < q[3]), ab["tope"], tope)
            if ar is not None and np.max(tope) > 0:
                n = N * sg
                dist, cual = ar.tira(P + N * cen[:, None], n, 13, desde=.8, vale=lambda i, j: (nb[j] * n[i]).sum(1) < -.6)
                ok = np.isfinite(dist) & ((np.abs(cen + sg * np.where(np.isfinite(dist), dist, 0) - borde) < tope) | manda[cual])
                K[ok], hay[ok] = (cen + sg * dist)[ok], True
            # donde hay bordillo medido manda; en los huecos cortos (la boca de otra calle) se sigue recto entre los dos lados
            if hay.any():
                x = np.arange(len(S))
                y = x[hay]
                antes = np.searchsorted(y, x, side="right") - 1
                desp = np.searchsorted(y, x, side="left")
                for q in x[~hay]:
                    a, z = antes[q], desp[q]
                    if a >= 0 and z < len(y) and y[z] - y[a] < 28:
                        K[q] = np.interp(q, [y[a], y[z]], [K[y[a]], K[y[z]]])
                    elif a >= 0 and q - y[a] < 9:
                        K[q] = K[y[a]]
                    elif z < len(y) and y[z] - q < 9:
                        K[q] = K[y[z]]
            lados.append(suaviza(K, 11))
        i, d = lados
        if h == "track":                                    # un camino de campo: el ancho de un coche con holgura, por donde dice OSM
            m_ = np.clip((i + d) / 2, -1, 1)
            i, d = np.minimum(i, m_ + 1.7), np.maximum(d, m_ - 1.7)
        menos = 2.6 if h == "track" else 3.0                # nadie conduce por menos
        falta = np.where(i - d < menos, menos - (i - d), 0) / 2
        r[v["id"]] = {"S": S, "P": P, "N": N, "i": i + falta, "d": d - falta, "fia": fia, "c": cen if m.get("eje_de_banda") else (i + d) / 2}
    return r


def franja_poligono(f):
    I, D = f["P"] + f["N"] * f["i"][:, None], f["P"] + f["N"] * f["d"][:, None]
    q = [Polygon([I[k], I[k + 1], D[k + 1], D[k]]).buffer(.02) if Polygon([I[k], I[k + 1], D[k + 1], D[k]]).is_valid else MultiPoint([I[k], I[k + 1], D[k + 1], D[k]]).convex_hull for k in range(len(I) - 1)]
    return unary_union(q)


def corta(g, caja):
    """Lo de dentro de un cuadro, solo polígonos."""
    try:
        q = shapely.clip_by_rect(g, *caja.bounds)
        q = q if q.is_valid else shapely.make_valid(q)
    except shapely.errors.GEOSException:               # un anillo que toca el borde en un punto: por el camino lento
        q = shapely.make_valid(g).intersection(caja)
    return q if q.geom_type in ("Polygon", "MultiPolygon") else unary_union(partes(q) or [Polygon()])


def limpia(g, menor=1.0):
    return unary_union([q for q in partes(g) if q.area > menor]) if not g.is_empty else g


def es_privada(v, g, pub):
    return g.difference(pub).length > .5 * g.length and v["tags"]["highway"] != "track"


def calzadas(s, o, caja, man=None, hecho=None):
    """-> {firme: polígonos}, suelo público, vías, medianas, isletas, aceras [(polígono, tipo)]"""
    man = man if man is not None else manual()
    if hecho:                                          # lo que se mira de punta a punta de la calle ya viene hecho
        vias, pub, fr = [w for w in hecho["vias"] if w[1].distance(caja) < 20], corta(hecho["pub"], caja), hecho["fr"]
        dibuja = lambda v: corta(hecho["franja"](v["id"]), caja)
        privada_ = lambda v, g: v["id"] in hecho["privadas"]
    else:
        vias = vias_coche(o, caja)
        pub = suelo_publico(s, vias, caja)
        fr = franjas(vias, pub, man.get("vias"))
        dibuja = lambda v: franja_poligono(fr[v["id"]])
        privada_ = lambda v, g: es_privada(v, g, pub)
    # en el campo la raya del Catastro no dice por dónde va la carretera: ahí solo mandan las fincas del pueblo (corona_calles.py)
    pub_ = corta(hecho["pisable"], caja) if hecho and hecho.get("pisable") is not None else pub.buffer(.25)
    casas = unary_union([g for ref, e in s["edificios"].items() if e["g"].intersects(caja) for p in s["partes"].get(ref, []) if p["plantas"] > 0 for g in partes(p["g"])])
    casas_9 = casas.buffer(.9)
    por, dentro_ = {}, []              # por firme
    for v, g in vias:
        z = dibuja(v)
        privada = privada_(v, g)
        if v["tags"]["highway"] == "track" or firme(v["tags"]) == "tierra":
            pass
        elif privada:
            z = z.difference(casas_9)
            dentro_.append(z)
        else:
            z0 = z
            z = z.intersection(pub_)
            if (man.get("vias") or {}).get(str(v["id"]), {}).get("libre"):       # la calle está, aunque el Catastro la meta en una finca
                z = z.union(z0.intersection(g.buffer(2.4)).difference(casas.buffer(.5)))
        por.setdefault(firme(v["tags"]), []).append(z)
    for q in man.get("calzada_mano", []):
        z = Polygon(q["poligono"]).buffer(0) if "poligono" in q else LineString(q["linea"]).buffer(q["ancho"] / 2, cap_style="flat")
        if z.intersects(caja):
            por.setdefault(q.get("firme", "asfalto"), []).append(z.difference(casas.buffer(.3)))
    duro = unary_union([z for f, l in por.items() if f != "tierra" for z in l]).buffer(.02)
    # esquinas redondas: lo que se rellena al cerrar con 4 m, menos lo que es una mediana (largo y estrecho entre dos calzadas)
    lleno = duro.buffer(4.0, quad_segs=6).buffer(-4.0, quad_segs=6)
    medianas, tapa = [], []
    for q in partes(lleno.difference(duro)):
        if q.area < .3:
            tapa.append(q)
            continue
        w = q.minimum_rotated_rectangle.exterior.coords
        a, b = math.dist(w[0], w[1]), math.dist(w[1], w[2])
        if max(a, b) > 11 and q.area > 6 and q.area / max(a, b) < 5:
            medianas.append(q)
        else:
            tapa.append(q)
    fuera_ = unary_union([box(*q) for q in man.get("sin_mediana_auto", [])]) if man.get("sin_mediana_auto") else Polygon()
    tapa += [q for q in medianas if q.intersects(fuera_)]
    medianas = [q for q in medianas if not q.intersects(fuera_)]
    med = unary_union(medianas).buffer(-.25).buffer(.25) if medianas else Polygon()
    a_mano = [LineString(q["linea"]).buffer(q["ancho"] / 2, cap_style="round") for q in man.get("medianas", [])]
    med = unary_union([med, *a_mano]) if a_mano else med
    med = limpia(med.difference(casas), 3)
    calz = unary_union([duro, *tapa]).difference(med)
    calz = calz.difference(casas.buffer(.2, join_style="mitre"))
    calz = limpia(calz.buffer(-.6).buffer(.6), 10)
    # huecos pequeños dentro de la calzada: si no hay parcela dentro, es una isleta (rotondas) o un fallo de la foto
    isletas, llenos = [], []
    for q in partes(calz):
        dentro = []
        for h in q.interiors:
            z = Polygon(h)
            if z.area < 4:
                continue
            if z.area < 4000 and z.intersection(pub).area > .8 * z.area and not z.intersects(casas):
                isletas.append(z)
            dentro.append(h)
        llenos.append(Polygon(q.exterior, dentro))
    calz = unary_union(llenos).simplify(.1)
    med = med.difference(calz)
    isl = unary_union(isletas).difference(calz).difference(med.buffer(.01)) if isletas else Polygon()
    tierra = unary_union(por.get("tierra", [])) if por.get("tierra") else Polygon()
    tierra = limpia(tierra.difference(casas.buffer(.3)).buffer(1).buffer(-1).difference(calz.buffer(.01)), 6).simplify(.08) if not tierra.is_empty else tierra
    r = {"asfalto": calz}
    for f in ("hormigon", "adoquin"):
        if por.get(f):
            z = limpia(calz.intersection(unary_union(por[f])).buffer(-.3).buffer(.3), 8)
            z = z.difference(unary_union([dibuja(v) for v, _ in vias if firme(v["tags"]) == "asfalto"]).buffer(.05)) if not z.is_empty else z
            if not z.is_empty:
                r[f] = z
                r["asfalto"] = r["asfalto"].difference(z)
    if not tierra.is_empty:
        r["tierra"] = tierra
    # aceras: de la línea de parcela al bordillo, con el color que se ve en la foto
    todo = unary_union(list(r.values()))
    zonas = {}
    tr = [q for q in lados_manzana() if q.get("ancho") and q.get("algo") and caja.contains(Point(q["a"]))]
    if tr:
        # la acera llega de la parcela hasta donde empieza la calzada que ha salido, mida lo que mida
        O = np.array([[(q["a"][0] + q["b"][0]) / 2, (q["a"][1] + q["b"][1]) / 2] for q in tr])
        D = np.array([q["n"] for q in tr])
        dist, _ = Rayos([todo]).tira(O - D * .3, D, 9.5)
        for q, d in zip(tr, dist):
            q["w"] = (d - .3 if np.isfinite(d) else q["ancho"]) + .45
    ant = None
    for q in tr:
        if q["tipo"] == "tierra":
            ant = None
            continue
        n, den = q["n"], max(0, -(q.get("muro") or 0)) + (.05 if q.get("casa", True) else 0)      # si la finca no tiene casa, la acera se mete lo que se vea
        A, B, w = np.array(q["a"]), np.array(q["b"]), q["w"]
        n = np.array(n)
        zonas.setdefault(q["tipo"], []).append(Polygon([A - n * den, B - n * den, B + n * w, A + n * w]))
        if ant is not None and math.dist(ant["b"], q["a"]) < 6:
            # la esquina entre dos lados: el abanico de una normal a la otra
            zonas[q["tipo"]].append(MultiPoint([A + n * w, A - n * den, np.array(ant["b"]) + np.array(ant["n"]) * ant["w"], ant["b"], A]).convex_hull)
        ant = q
    sin_casa = unary_union([p["g"] for p in s["parcelas"].values() if p["ref"] not in s["edificios"] and p["g"].intersects(caja)])
    aceras, ya = [], todo
    for tipo in ("baldosa_roja", "baldosa_gris"):
        if tipo in zonas:
            z = unary_union(zonas[tipo]).buffer(.01).intersection(pub.union(sin_casa)).difference(ya)
            z = limpia(z.buffer(.3).buffer(-.6).buffer(.3).difference(ya), 2)
            aceras.append((z, tipo))
            ya = ya.union(z)
    if dentro_:
        d = unary_union(dentro_)
        z = limpia(d.buffer(1.1).difference(ya).difference(casas.buffer(.05)).difference(pub).buffer(-.2).buffer(.2).difference(ya), 1.5)
        aceras.append((z, "baldosa_gris"))
    for q in man.get("aceras_mano", []):
        z = Polygon(q["poligono"]) if "poligono" in q else LineString(q["linea"]).buffer(q["ancho"] / 2, cap_style="flat")
        z = z.difference(unary_union([todo, *[a for a, _ in aceras]]))
        aceras.append((limpia(z, .5), q["tipo"]))
    # las esquinas y los huecos cortos: la acera no se interrumpe entre dos lados de la misma manzana
    con_casa = unary_union([p["g"] for p in s["parcelas"].values() if p["ref"] in s["edificios"] and p["g"].intersects(caja)])
    ya = unary_union([a for a, _ in aceras])
    hueco = ya.buffer(3).buffer(-3).intersection(todo.buffer(2.6)).difference(unary_union([todo, ya, med, isl])).difference(con_casa.buffer(-.4))
    for q in partes(limpia(hueco.buffer(-.1).buffer(.1), .4)):
        k = max(range(len(aceras)), key=lambda i: aceras[i][0].intersection(q.buffer(.2)).area, default=None)
        if k is not None:
            aceras[k] = (unary_union([aceras[k][0], q.difference(todo)]), aceras[k][1])
    # tipos de acera leídos a ojo
    for q in man.get("aceras_tipo", []):
        g = next((g for v, g in vias if v["id"] == q["via"]), None)
        if g is None:
            continue
        z = g.buffer(q["hasta"] * (1 if q["lado"] == "izq" else -1), single_sided=True) if q["lado"] != "ambos" else g.buffer(q["hasta"], cap_style="flat")
        otras = [(a.difference(z), t_) for a, t_ in aceras]
        dentro = unary_union([a.intersection(z) for a, _ in aceras])
        aceras = [(a, t_) for a, t_ in otras if not a.is_empty] + [(dentro, q["tipo"])]
    junta = {}
    for a, t_ in aceras:
        junta.setdefault(t_, []).append(a)
    aceras = [(limpia(unary_union(a), .5), t_) for t_, a in junta.items()]
    return r, pub, vias, med, isl, aceras, fr


def formas_de_calle(vias, fr):
    """Las calles con perfil medido a pie de calle que mandan enteras (perfiles.formas). Hay que verlas de punta a punta."""
    import avenida_mano
    import perfiles
    con_perfil = {perfiles.llano(c.lee_json(f).get("calle")) for f in __import__("glob").glob(os.path.join(c.DATOS, "calles", "*.json")) if c.lee_json(f).get("perfil") and c.lee_json(f).get("miradores")}
    if not con_perfil:
        return []
    suyas = unary_union([g for v, g in vias if perfiles.llano(v["tags"].get("name")) in con_perfil] or [Polygon()]).buffer(60)
    otras = unary_union([franja_poligono(fr[v["id"]]) for v, g in vias if perfiles.llano(v["tags"].get("name")) not in con_perfil and v["tags"]["highway"] != "track" and g.intersects(suyas)] + avenida_mano.formas()["calzada"])
    return perfiles.formas(otras)


def medidas(s, caja, vias, fr, r, med, isl, aceras, hecho=None):
    """Encima de lo automático, lo medido: la avenida del centro, leída metro a metro (avenida_mano.py), y las calles con perfil tomado a pie de calle (perfiles.py)."""
    import avenida_mano
    casas = unary_union([g for ref, e in s["edificios"].items() if e["g"].intersects(caja) for p in s["partes"].get(ref, []) if p["plantas"] > 0 for g in partes(p["g"])])
    fincas = unary_union([p["g"] for p in s["parcelas"].values() if p["ref"] in s["edificios"] and p["g"].intersects(caja)])
    import time
    t0 = time.time()
    dice = (lambda q: None) if hecho else (lambda q: print("   %4.0f s %s" % (time.time() - t0, q), flush=True))
    r, med, isl, aceras = encima(avenida_mano.formas(), r, med, isl, aceras, caja, casas, fincas)
    dice("la avenida")
    for F in (hecho["calles"] if hecho else formas_de_calle(vias, fr)):
        if not F["zona"].buffer(8).intersects(caja):
            continue
        r, med, isl, aceras = encima(F, r, med, isl, aceras, caja, casas, fincas)
        # detrás de la acera medida no hay otra: fuera lo que la foto hubiera puesto ahí
        suyas = unary_union([g for g, _ in F["acera"]]).buffer(.03)
        aceras = [(unary_union([g.difference(F["detras"].difference(suyas)), Polygon()]), t_) for g, t_ in aceras]
        aceras = [(limpia(g, .5), t_) for g, t_ in aceras if not g.is_empty]
    dice("calles con perfil")
    # lo que barrio-miradas ha visto en el suelo de cada calle: el aparcamiento en batería es calzada, y la oreja es acera que sale a la calzada
    suelo = [w for f in sorted(__import__("glob").glob(os.path.join(c.DATOS, "calles", "*.json"))) for w in c.lee_json(f).get("suelo") or () if w.get("poligono")]
    apar = unary_union([Polygon(w["poligono"]).buffer(0) for w in suelo if w["que"] == "aparcamiento"] or [Polygon()]).intersection(caja).difference(casas.buffer(.2)).difference(fincas.buffer(-.25))
    if not apar.is_empty:
        aceras = [(limpia(g.difference(apar), .3), t_) for g, t_ in aceras]
        isl, med = isl.difference(apar), med.difference(apar)
        r["asfalto"] = unary_union([r["asfalto"], apar]).buffer(.04).buffer(-.04).difference(unary_union([g for g, _ in aceras] + [med, isl]))
    for w in suelo:
        g = Polygon(w["poligono"]).buffer(0) if w["que"] == "oreja" else None
        if g is None or not g.intersects(caja) or not aceras:
            continue
        r = {f_: q.difference(g) for f_, q in r.items()}
        k = max(range(len(aceras)), key=lambda z: aceras[z][0].intersection(g.buffer(.4)).area)
        aceras[k] = (unary_union([aceras[k][0], g]).buffer(.03).buffer(-.03).difference(unary_union(list(r.values()))), aceras[k][1])
    dice("orejas y aparcamientos en batería")
    # los retoques, todos los de un mismo firme de una vez: cada pasada rehace el mapa entero y tarda
    Q = retoques().get("calles", ())
    fuera = unary_union([Polygon(p).buffer(0) for w in Q for p in w.get("quita", ())])       # calzada que no lo es
    if fuera.intersects(caja):
        r = {f_: g.difference(fuera) for f_, g in r.items()}
        aceras = [(g.difference(fuera), t_) for g, t_ in aceras]
    for firme_ in ("asfalto", "tierra", "hormigon"):
        q = [w for w in Q if w.get("firme", "asfalto") == firme_ and not w.get("interior") and (w.get("calzada") or w.get("mediana") or w.get("acera") or w.get("hasta_la_acera"))]
        if q:
            # «hasta la acera»: de tapia a tapia, menos una acera de ancho fijo a cada lado
            anchas = [(Polygon(w["hasta_la_acera"]["zona"]).buffer(0), w["hasta_la_acera"]["acera"]) for w in q if w.get("hasta_la_acera")]
            anchas = [g.difference(fincas.intersection(g.buffer(6)).buffer(a_)).buffer(-.4).buffer(.4) for g, a_ in anchas if g.intersects(caja)]
            F = {"calzada": [Polygon(p) for w in q for p in w.get("calzada", ())] + anchas, "mediana": [Polygon(p) for w in q for p in w.get("mediana", ())], "acera": [(Polygon(p["poligono"]), p["tipo"]) for w in q for p in w.get("acera", ())]}
            r, med, isl, aceras = encima(F, r, med, isl, aceras, caja, casas, fincas, firme=firme_, medianas=False)
    q = [w for w in Q if w.get("interior")]                          # calles y aparcamientos que van por dentro de una finca: solo respetan las casas
    if q:
        F = {"calzada": [Polygon(p) for w in q for p in w["calzada"]], "mediana": [], "acera": [(Polygon(p["poligono"]), p["tipo"]) for w in q for p in w.get("acera", ())]}
        r, med, isl, aceras = encima(F, r, med, isl, aceras, caja, casas, Polygon(), medianas=False)
    # rotondas medidas: el centro es un círculo, y la calzada llega hasta él
    for w in Q:
        if w.get("isleta"):
            x_, y_, R_ = w["isleta"]
            g = Point(x_, y_).buffer(R_, quad_segs=24)
            if g.buffer(8).intersects(caja):
                vieja = unary_union([q for q in partes(isl) + partes(med) if q.intersection(g).area > .5 * q.area] or [Polygon()])
                falta = vieja.union(Point(x_, y_).buffer(R_ + w.get("calzada_hasta", 1), quad_segs=24)).difference(g).intersection(caja)
                isl, med = unary_union([isl.difference(vieja.buffer(.05)).difference(g), g.intersection(caja)]), med.difference(vieja.buffer(.05)).difference(g)
                aceras = [(q.difference(g).difference(falta), t_) for q, t_ in aceras]
                r = {f_: q.difference(g) for f_, q in r.items()}
                r["asfalto"] = unary_union([r["asfalto"], falta]).buffer(.04).buffer(-.04).difference(unary_union([g, *[q for f_, q in r.items() if f_ != "asfalto"], *[q for q, _ in aceras]]))
    dice("retoques")
    # un firme distinto queda a 5 cm del asfalto (el margen de «encima»): se estira hasta tocarlo
    for f_ in ("tierra", "hormigon"):
        if f_ in r and not r[f_].is_empty:
            cerco = r[f_].buffer(1)
            otros = unary_union([g.intersection(cerco) for q, g in r.items() if q != f_] + [g.intersection(cerco) for g, _ in aceras] + [med.intersection(cerco), isl.intersection(cerco)])
            r[f_] = r[f_].buffer(.07, join_style="mitre").difference(otros)
    # la acera acaba en la tapia de verdad (fincas_tapia.json), no en la línea del Catastro
    f = os.path.join(c.BAJADO, "limpio", "fincas_tapia.json")
    if os.path.exists(f):
        tapia = unary_union([s["parcelas"][q]["g"] for q in c.lee_json(f) if q in s["parcelas"]]).buffer(-.05)
        # las aceras de las calles que van por dentro de una finca se quedan
        tapia = tapia.difference(unary_union([Polygon(p["poligono"]).buffer(.05) for w in Q if w.get("interior") for p in w.get("acera", ())] or [Polygon()]))
        aceras = [(limpia(g.difference(tapia), .5), t_) for g, t_ in aceras]
    dice("las aceras, hasta la tapia")
    no_calz, no_acera = tapias_vistas(caja, unary_union(list(r.values())), callado=bool(hecho))
    if not no_calz.is_empty:
        hecho or print("tapias vistas: quitan %.0f m2 de calzada y %.0f de acera" % (sum(g.intersection(no_calz).area for g in r.values()), sum(g.intersection(no_acera).area for g, _ in aceras)), flush=True)
        r = {f_: limpia(g.difference(no_calz), 2) for f_, g in r.items()}
        aceras = [(limpia(g.difference(no_acera), .3), t_) for g, t_ in aceras]
    dice("tapias vistas")
    aceras = rellena_aceras(s, caja, r, med, isl, aceras, Polygon(), [caja] if hecho else None)
    dice("aceras que faltaban")
    # aceras que faltaban: se da el sitio a bulto y se quedan con lo que no es calzada, ni casa, ni finca, ni otra acera
    J = [(Polygon(p["poligono"]).buffer(0), p["tipo"]) for w in Q for p in w.get("acera_junto", ()) if Polygon(p["poligono"]).buffer(0).intersects(caja)]
    for g, t_ in J:
        cerco = box(*g.bounds).buffer(3)
        ya = unary_union([h.intersection(cerco) for h in (*r.values(), med, isl, *[a for a, _ in aceras])] + [casas.intersection(cerco).buffer(.1), fincas.intersection(cerco).buffer(-.25)])
        g = limpia(g.intersection(caja).difference(ya).buffer(-.15).buffer(.15).difference(ya), 2)
        k = next((n for n, (_, q) in enumerate(aceras) if q == t_), None)
        aceras = aceras + [(g, t_)] if k is None else [(unary_union([a, g]) if n == k else a, q) for n, (a, q) in enumerate(aceras)]
    return r, med, isl, aceras


def tapias_vistas(caja, calz=None, delante=.5, detras=3.0, callado=False):
    """Las tapias que barrio-miradas ha visto y medido en la calle (fichas, frentes[].linea). Quien va del principio al final de la línea tiene la calle a la
    derecha. -> (zona donde no puede haber calzada, zona donde no puede haber acera)."""
    import glob
    A, B = [], []
    for f in glob.glob(os.path.join(c.DATOS, "fichas", "*.json")):
        for w in c.lee_json(f).get("frentes") or ():
            l, t = w.get("linea"), [q for q in w.get("tramos") or () if q.get("a") is not None and q.get("de") is not None]
            if not l or len(l) != 2 or not t:
                continue
            p, q = np.array(l[0], float), np.array(l[1], float)
            L = math.dist(p, q)
            if L < .8 or not LineString([p, q]).buffer(5).intersects(caja):
                continue
            u = (q - p) / L
            n = np.array([u[1], -u[0]])                          # hacia la calle
            p, q = p + u * max(0, min(z["de"] for z in t)), p + u * min(L, max(z["a"] for z in t))
            if math.dist(p, q) < .5:
                continue
            k, mal = max(1, round(math.dist(p, q))), 0
            cerca = shapely.clip_by_rect(calz, *LineString([p, q]).buffer(6).bounds) if calz is not None else None
            for z in range(k):
                a, b = p + (q - p) * z / k, p + (q - p) * (z + 1) / k
                if cerca is not None and cerca.intersects(Point((a + b) / 2 - n * 1.3)):
                    mal += 1
                    continue
                A.append(Polygon([a + n * delante, b + n * delante, b - n * detras, a - n * detras]))
                B.append(Polygon([a, b, b - n * detras, a - n * detras]))
            if mal and not callado:
                print("  ojo: %s %s tiene %d m de línea con calle por detrás; ahí no se recorta" % (os.path.basename(f)[:7], w.get("nombre"), mal), flush=True)
    return unary_union([g for g in A if g.intersects(caja)] or [Polygon()]), unary_union([g for g in B if g.intersects(caja)] or [Polygon()])


def rellena_aceras(s, caja, r, med, isl, aceras, no, cuadros=None):
    """Donde entre la calzada y una finca del pueblo quedan menos de 3,5 m y no hay nada dibujado, hay acera: la foto no la dio por una sombra o un coche.
    No se rellena junto a un campo, ni donde la foto enseña tierra al borde, ni en `no` (lo medido a mano)."""
    duro = unary_union([g for f, g in r.items() if f != "tierra"])
    P = [p["g"] for p in s["parcelas"].values() if not es_via(p["ref"]) and not p["ref"][5].isalpha() and p["g"].intersects(caja)]
    arb = STRtree(P)
    tierra = [q for q in lados_manzana() if q.get("tipo") == "tierra"]
    T = STRtree([LineString([q["a"], q["b"]]) for q in tierra]) if tierra else None
    x0, y0, x1, y1 = caja.bounds
    nuevas = {}
    for q in cuadros or [box(i * 250, j * 250, i * 250 + 250, j * 250 + 250) for i in range(int(x0 // 250), int(x1 // 250) + 1) for j in range(int(y0 // 250), int(y1 // 250) + 1)]:
        m = q.buffer(6)
        corta_ = lambda g: corta(g, m)
        d = corta_(duro)
        k = arb.query(m, predicate="intersects")
        if d.is_empty or not len(k):
            continue
        fi = unary_union([P[w].intersection(m) for w in k])
        z = unary_union([d.buffer(h).intersection(fi.buffer(3.5 - h)) for h in (.6, 1.2, 1.8, 2.4, 3.0)]).intersection(q)
        hay = unary_union([shapely.make_valid(q_) for q_ in (d, fi, corta_(med), corta_(isl), corta_(no), *[corta_(g) for g, _ in aceras], *([corta_(r["tierra"])] if "tierra" in r else []))])
        if T is not None:
            w = [tierra[u] for u in T.query(m, predicate="intersects")]
            hay = unary_union([hay, *[Polygon([np.array(u["a"]) - np.array(u["n"]) * .3, np.array(u["b"]) - np.array(u["n"]) * .3, np.array(u["b"]) + np.array(u["n"]) * ((u.get("ancho") or 1) + 1.2),
                                               np.array(u["a"]) + np.array(u["n"]) * ((u.get("ancho") or 1) + 1.2)]) for u in w]])
        z = limpia(z.difference(hay).buffer(-.3).buffer(.3).difference(hay), 1.2)
        for g in partes(z):
            n = max(range(len(aceras)), key=lambda u: aceras[u][0].intersection(g.buffer(.4)).area, default=None)
            t_ = aceras[n][1] if n is not None and aceras[n][0].intersects(g.buffer(.4)) else "baldosa_gris"
            nuevas.setdefault(t_ if t_.startswith("baldosa") else "baldosa_gris", []).append(g)
    cuadros or print("aceras que faltaban:", {t_: (len(l), round(sum(g.area for g in l))) for t_, l in nuevas.items()}, flush=True)
    sale, puestas = [], set()
    for g, t_ in aceras:
        if t_ in nuevas and t_ not in puestas:
            g = unary_union([g, *nuevas[t_]]).buffer(.03).buffer(-.03).difference(duro)
            puestas.add(t_)
        sale.append((g, t_))
    return sale + [(unary_union(l), t_) for t_, l in nuevas.items() if t_ not in puestas]


def retoques():
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "retoques.json")
    return c.lee_json(f) if os.path.exists(f) else {}


def encima(F, r, med, isl, aceras, caja, casas, fincas, firme="asfalto", medianas=True):
    """Pone unas formas leídas a mano encima de lo automático: donde dicen algo, mandan."""
    c_ = unary_union(F["calzada"]) if F["calzada"] else Polygon()
    if not unary_union([c_, *[g for g, _ in F["acera"]], *F["mediana"]]).intersects(caja):
        return r, med, isl, aceras
    c_ = c_.intersection(caja)
    # solo lo que hay cerca de lo que se toca: el resto del mapa no cambia
    cerco = box(*unary_union([c_, *[g for g, _ in F["acera"]], *F["mediana"]]).bounds).buffer(12)
    casas, fincas = casas.intersection(cerco), fincas.intersection(cerco)
    solida = fincas.buffer(-.25)
    m_ = unary_union(F["mediana"]).intersection(caja) if F["mediana"] else Polygon()
    a_ = [(g.intersection(caja).difference(solida), t_) for g, t_ in F["acera"]]
    ac = unary_union([g for g, _ in a_]).difference(c_)
    c_ = c_.difference(casas.buffer(.2)).difference(solida)
    # donde se ha leído calzada o acera, fuera todo lo automático; y las medianas y aceras sueltas que quedaran dentro
    toca = unary_union([c_, ac, m_]).buffer(.05)
    r = {f: g.difference(toca) for f, g in r.items()}
    cerca = unary_union([c_, ac]).buffer(1.6)
    med = unary_union([g for g in partes(med.difference(toca)) if not (medianas and g.intersection(cerca).area > .5 * g.area)] or [Polygon()])
    isl = unary_union([g for g in partes(isl.difference(toca)) if g.area > 2] or [Polygon()])
    asf = unary_union([r.get(firme, Polygon()), c_.difference(m_)]).buffer(.04).buffer(-.04)
    r[firme] = limpia(asf.difference(ac).difference(m_).difference(unary_union([g for f_, g in r.items() if f_ != firme] or [Polygon()])), 4)
    if "tierra" in r and firme != "tierra":
        r["tierra"] = limpia(r["tierra"].difference(r["asfalto"].buffer(.01)), 4)
    todo = unary_union(list(r.values()))
    med = unary_union([med, m_]).difference(todo)
    por = {}
    for g, t_ in aceras:
        por.setdefault(t_, []).append(g.difference(toca))
    for g, t_ in a_:
        por.setdefault(t_, []).append(g.difference(c_))
    ya, sale = unary_union([todo, med, isl]), []
    for t_ in ("baldosa_roja", "baldosa_gris"):
        if t_ in por:
            g = limpia(unary_union(por[t_]).difference(ya).buffer(-.12).buffer(.12).difference(ya), .8)
            sale.append((g, t_))
            ya = ya.union(g)
    sale += [(unary_union(v).difference(ya), t_) for t_, v in por.items() if t_ not in ("baldosa_roja", "baldosa_gris")]
    return r, med, isl, sale


def red(vias, vuelta=None):
    """Nudos y tramos: cada vía se corta donde se cruza con otra."""
    veces = {}
    for v, _ in vias:
        n = v["nodos"]
        for i, k in enumerate(n):
            veces[k] = veces.get(k, 0) + (2 if i in (0, len(n) - 1) else 1)
    nodos, ind, tramos = [], {}, []

    def nudo(k, xy):
        if k not in ind:
            ind[k] = len(nodos)
            nodos.append([round(xy[0], 2), round(xy[1], 2)])
        return ind[k]
    for v, _ in vias:
        t, n, xy = v["tags"], v["nodos"], v["xy"]
        h = t["highway"]
        uno = t.get("oneway")
        sentido = 1 if uno in ("yes", "1", "true") or t.get("junction") in ("roundabout", "circular") or (h in ("motorway", "motorway_link") and uno != "no") else 0
        if uno == "-1":
            n, xy, sentido = n[::-1], xy[::-1], 1
        car = t.get("lanes")
        car = int(car) if car and car.isdigit() else (1 if sentido and h not in ("motorway", "trunk") else CARRILES.get(h, 1))
        lim = t.get("maxspeed", "")
        base = {"ancho": ANCHO[h] if not (sentido and h in ("primary", "secondary", "tertiary", "residential")) else max(3.5, 3.5 * car), "carriles": car, "sentido": sentido,
                "nombre": t.get("name"), "limite": int(lim) if lim.isdigit() else LIMITE.get(h, 30), "tipo": h, "firme": firme(t), "osm": v["id"]}
        if t.get("junction") in ("roundabout", "circular"):
            base["rotonda"] = True
            if not lim.isdigit():                              # ninguna rotonda se coge a la velocidad de su carretera
                base["limite"] = min(base["limite"], 40)
        if not lim.isdigit():
            base["limite_supuesto"] = True                     # no hay dato: es el corriente de ese tipo de vía
        a = 0
        for i in range(1, len(n)):
            if veces[n[i]] > 1 or i == len(n) - 1:
                linea = [[round(p[0], 2), round(p[1], 2)] for p in xy[a:i + 1]]
                tramos.append(dict({"a": nudo(n[a], xy[a]), "b": nudo(n[i], xy[i]), "linea": linea}, **base))
                a = i
    return {"nodos": nodos, "tramos": tramos}


def sin_vueltas(l):
    """Quita los puntos en los que la línea se da la vuelta sobre sí misma."""
    l = [np.asarray(p, float) for p in l]
    k = 1
    while 0 < k < len(l) - 1:
        u, w = l[k] - l[k - 1], l[k + 1] - l[k]
        if np.hypot(*u) < .05 or np.hypot(*w) < .05 or u @ w < -.1 * np.hypot(*u) * np.hypot(*w):
            l.pop(k)
            k = max(1, k - 1)
        else:
            k += 1
    return l


def red_centrada(R, fr):
    """Lleva cada tramo al medio de su calzada y vuelve a coser los nudos."""
    N_ = [None] * len(R["nodos"])
    puntas = {}
    for k, t in enumerate(R["tramos"]):
        f = fr.get(t["osm"])
        if f is None:
            continue
        eje_ = LineString(f["P"])
        l = LineString(t["linea"])
        n = max(2, int(l.length / 2) + 1)
        S = [eje_.project(l.interpolate(q)) for q in np.linspace(0, l.length, n)]
        x = np.interp(S, f["S"], np.arange(len(f["S"])))
        i0 = np.clip(np.floor(x).astype(int), 0, len(f["S"]) - 1)
        P = np.stack([np.interp(x, np.arange(len(f["S"])), f["P"][:, q]) for q in (0, 1)], 1)
        c_ = np.interp(x, np.arange(len(f["S"])), f["c"])
        t["_l"] = P + f["N"][i0] * c_[:, None]
        t["ancho"] = round(float(np.median((f["i"] - f["d"])[i0])), 2)
        for nodo, q in ((t["a"], 0), (t["b"], -1)):
            puntas.setdefault(nodo, []).append((k, q))
    for nodo, ls in puntas.items():
        p = np.array([R["tramos"][k]["_l"][q] for k, q in ls])
        medio = p.mean(0)
        if len(ls) >= 3:
            # el cruce: donde mejor se cortan los ejes, sin alejarse más de 4 m de la media
            A, b = np.eye(2) * .05, medio * .05
            for (k, q), o in zip(ls, p):
                l = R["tramos"][k]["_l"]
                z = l[min(len(l) - 1, 5)] if q == 0 else l[max(0, len(l) - 6)]
                d = z - o
                h = np.hypot(*d)
                if h < .5:
                    continue
                d = d / h
                M = np.eye(2) - np.outer(d, d)
                A, b = A + M, b + M @ z
            x = np.linalg.solve(A, b)
            medio = x if np.hypot(*(x - medio)) < 4 else medio
        N_[nodo] = medio
    for i, n in enumerate(N_):
        if n is not None:
            R["nodos"][i] = [round(float(n[0]), 2), round(float(n[1]), 2)]
    for t in R["tramos"]:
        if "_l" not in t:
            continue
        l = t.pop("_l")
        a, b = np.array(R["nodos"][t["a"]]), np.array(R["nodos"][t["b"]])
        largo = np.hypot(*(l[1:] - l[:-1]).T).sum()
        r_ = min(6, largo / 3)
        z = [q for q in l if np.hypot(*(q - a)) > r_ and np.hypot(*(q - b)) > r_]
        g = LineString(sin_vueltas([a, *z, b])).simplify(.08)
        t["linea"] = [[round(p[0], 2), round(p[1], 2)] for p in g.coords]
        if t["sentido"] == 0 and t["ancho"] < 4.6:
            t["carriles"] = 1
    return R
