# -*- coding: utf-8 -*-
"""Aplica lo corregido a mano (suelos_mano.json) a suelos_trozos.pkl, quita astillas, funde y simplifica a 0,5 m -> suelos_final.pkl.

suelos_mano.json = {"tandas": [{"puntos": [{"x", "y", "uso", "detalle"}], "poligonos": [{"poligono", "uso", "detalle", "solo": [usos que pisa]}]}…]}.
Cada tanda se hizo mirando el resultado de la anterior, y en ese orden se aplican. Un punto cambia el trozo entero en el que cae.
Uso: python -I suelos_remata.py [--sale OTRO.pkl]          (--sale: para probar sin pisar el bueno)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
import functools
import json
import pickle
import time
from collections import Counter
from shapely.strtree import STRtree
from suelos_parte import RESERVA, absorbe, cobertura, funde
MANO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "suelos_mano.json")


def aplica(tr, m, mar):
    n = Counter()
    G = np.array([g for *_, g in tr], object)
    T = STRtree(G)
    for q in m.get("puntos", []):
        i = T.query(Point(q["x"], q["y"]), predicate="within")
        if not len(i):
            print("   punto sin trozo:", q)
        for z in i:
            tr[z] = (q["uso"], q.get("detalle"), tr[z][2])
            n["puntos"] += 1
    for q in m.get("poligonos", []):
        z = Polygon(q["poligono"]).buffer(0)
        if z.intersects(mar):
            z = shapely.difference(z, mar, grid_size=.05)
        if q.get("solo"):                                                 # solo pisa a estos usos
            z = shapely.intersection(z, shapely.union_all([g for u, w, g in tr if u in q["solo"] and g.intersects(z)]), grid_size=.05)
        z = shapely.union_all([p for p in partes(z) if p.area > .5], grid_size=.05)     # sin las líneas que deja el corte
        if z.is_empty:
            continue
        sale = []
        for u, w, g in tr:
            if g.intersects(z):
                sale += [(u, w, h) for h in partes(shapely.difference(g, z, grid_size=.05)) if h.area > .3]
            else:
                sale.append((u, w, g))
        tr = sale + [(q["uso"], q.get("detalle"), h) for h in partes(z)]
        n["poligonos"] += 1
    return tr, n


SECO = ["cultivo_arbolado", "cultivo", "barbecho", "invernadero", "matorral", "pinar", "solar", "parque", "urbano", "tierra", "balsa", "playa", "industrial"]     # lo que un canal puede pisar


def capas(z, *nombres):
    """Los polígonos de esas capas de datos\\corona (y del centro) que tocan la forma `z`, juntos."""
    r = []
    x0, y0, x1, y1 = z.bounds
    for n in nombres:
        for i in range(int(np.floor(x0 / 250)), int(np.floor(x1 / 250)) + 1):
            for j in range(int(np.floor(y0 / 250)), int(np.floor(y1 / 250)) + 1):
                r += [g for g in _capa(n, i, j) if g.intersects(z)]
    return shapely.union_all(r, grid_size=.05) if r else Polygon()


@functools.lru_cache(400)
def _capa(n, i, j):
    for d in (SAL, c.DATOS):
        f = os.path.join(d, n, c.nombre(i, j) + ".json")
        if os.path.exists(f):
            l = c.lee_json(f)
            p = [q["poligono"] for e in l for q in e["partes"]] if n == "edificios" else [q["poligono"] for q in l]
            return [Polygon(a[0], a[1:]).buffer(0) for a in p if len(a[0]) > 2]
    return []


def abre(g, r):
    """Quita lo que es más estrecho que dos veces r y deja las esquinas como estaban."""
    h = g.buffer(-r, join_style="mitre", mitre_limit=3).buffer(r, join_style="mitre", mitre_limit=3)
    return shapely.intersection(g, h, grid_size=.05)


def compacta(g):
    """Una balsa es compacta: ni más de cuatro veces más larga que ancha con menos de 10 m de ancho, ni un hilo."""
    m = g.minimum_rotated_rectangle
    if m.geom_type != "Polygon":
        return False
    p = np.array(m.exterior.coords)
    a, b = sorted(np.hypot(*np.diff(p[:3], axis=0).T))
    a = min(a, 2 * g.area / max(b, .1))                                    # el ancho de verdad de una forma doblada
    return a > 3 and not (b > 4 * a and a < 10)


FALSOS = []                                                              # «edificios» que en la foto son una balsa


def agua_y_plastico(tr):
    """Balsas e invernaderos no pisan la calzada ni las casas, y las balsas son compactas. Lo que sobra es tierra."""
    r, n, m2 = [], Counter(), Counter()
    for u, w, g in tr:
        if u not in ("balsa", "invernadero") or w in ("canal", "charca"):
            r.append((u, w, g))
            continue
        cal = capas(g, "calzadas")
        cas = Polygon()
        if u == "balsa":                                                  # el Catastro da como construcción muchas balsas: esas no recortan, se apuntan
            ed = getattr(capas(g, "edificios"), "geoms", None)
            ed = list(ed) if ed is not None else [e for e in [capas(g, "edificios")] if not e.is_empty]
            es = [e for e in ed if e.area > 60 and e.intersection(g).area > .6 * e.area]
            FALSOS.extend(es)
            cas = shapely.union_all([e for e in ed if e not in es], grid_size=.05) if len(ed) > len(es) else Polygon()
        h = shapely.difference(g, shapely.union_all([cal.buffer(.3), cas], grid_size=.05), grid_size=.05) if not (cal.is_empty and cas.is_empty) else g
        bien = []
        for p in partes(h):
            q = abre(p, 4.6 if u == "balsa" and p.area > 350 else 2. if u == "balsa" else 1.5)
            bien += [z for z in partes(q) if z.area > (40 if u == "balsa" else 60) and (u != "balsa" or compacta(z))]
        if not bien:
            n[u + " fuera"] += 1
        resto = shapely.difference(g, shapely.union_all(bien, grid_size=.05), grid_size=.05) if bien else g
        r += [(u, w, z) for z in bien]
        for z in partes(resto):
            if z.area > .3:
                r.append(("tierra", "camino" if z.intersects(cal) and z.intersection(cal).area > .5 * z.area else None if u == "invernadero" else "borde", z))
                m2[u] += z.area
    print("agua y plástico:", dict(n), "| m² recortados", {k: round(v) for k, v in m2.items()})
    return r


if __name__ == "__main__":
    t0 = time.time()
    q = pickle.load(open(os.path.join(c.BAJADO, "limpio", "suelos_trozos.pkl"), "rb"))
    tr = [(u, w, g) for (u, w), g in zip(q["k"], shapely.from_wkb(q["g"]))]
    M = json.load(open(MANO, encoding="utf-8")) if os.path.exists(MANO) else {"tandas": []}
    mar = mar2()
    for i, m in enumerate(M["tandas"]):
        tr, n = aplica(tr, m, mar)
        k, G = funde(tr)
        tr = [(u, w, g) for (u, w), g in zip(k, G)]
        print("tanda", i + 1, dict(n), "->", len(tr), "trozos; %.0f s" % (time.time() - t0), flush=True)
    # la base aérea va vacía: el terreno y la pista, sin plataformas, rodaduras ni nada más
    tr = [("base_aerea", None, g) if u == "base_aerea" or (u == "pista" and w != "pista") else (u, w, g) for u, w, g in tr]
    # laguna salada solo hay en la reserva; fuera de ella el agua es de riego
    res = RESERVA if hasattr(RESERVA, "area") else Polygon(RESERVA)
    tr = [("balsa", None, g) if (u, w) == ("salina", "laguna") and not g.representative_point().within(res) and g.representative_point().x < 3900 else (u, w, g) for u, w, g in tr]
    # los canales (suelos_canal.py), que pisan lo que haya menos las charcas, las calzadas y el mar
    f = os.path.join(c.BAJADO, "limpio", "suelos_canales.pkl")
    if os.path.exists(f):
        for u, w, g in pickle.load(open(f, "rb")):
            g = shapely.from_wkb(g)
            g = shapely.difference(g, capas(g, "calzadas").buffer(.3), grid_size=.05)
            m = {"poligonos": [{"poligono": h.exterior.coords[:-1], "uso": u, "detalle": w, "solo": SECO} for h in partes(g) if h.area > 20]}
            tr, n = aplica(tr, m, mar)
        k, G = funde(tr)
        tr = [(u, w, g) for (u, w), g in zip(k, G)]
        print("canales puestos ->", len(tr), "trozos; %.0f s" % (time.time() - t0), flush=True)
    tr = agua_y_plastico(tr)
    c.guarda_json(os.path.join(VER, "edificios_que_son_balsas.json"), [{"x": round(e.representative_point().x, 1), "y": round(e.representative_point().y, 1), "tesela": c.nombre(*c.tesela(*e.representative_point().coords[0])), "m2": round(e.area)} for e in FALSOS])
    print("edificios que en la foto son balsas:", len(FALSOS), "de %.0f m2" % sum(e.area for e in FALSOS))
    tr, m = absorbe(tr)
    k, G = funde(tr)
    k, G = cobertura(k, G)
    S = shapely.coverage_simplify(G, .5)
    print("astillas", m, "| cobertura válida:", bool(shapely.coverage_is_valid(S)), "| trozos", len(S), "| vértices", int(shapely.get_num_coordinates(G).sum()), "->", int(shapely.get_num_coordinates(S).sum()))
    A = Counter()
    for z, g in zip(k, S):
        A[z[0]] += g.area / 1e4
    print("hectáreas", [(u, round(v, 1)) for u, v in A.most_common()])
    f = sys.argv[sys.argv.index("--sale") + 1] if "--sale" in sys.argv else os.path.join(c.BAJADO, "limpio", "suelos_final.pkl")
    with open(f + ".parte", "wb") as h:
        pickle.dump({"k": k, "g": shapely.to_wkb(S), "caja": q["caja"]}, h, protocol=5)
    os.replace(f + ".parte", f)
    print("guardado en %.0f s" % (time.time() - t0))
