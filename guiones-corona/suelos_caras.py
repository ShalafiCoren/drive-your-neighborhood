# -*- coding: utf-8 -*-
"""Parte el rectángulo en caras: los bordes de las parcelas y de los polígonos de OSM, cruzados. Cada cara sabe qué dice cada fuente.
Sale bajado\\limpio\\suelos_caras.pkl. Uso: python -I suelos_caras.py [x0 y0 x1 y1]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
import pickle
import time
import calles as K
import coronas as Q
from shapely.strtree import STRtree

RUST = lambda r: len(r) == 14 and r[5].isalpha()


def usos_osm(L, o):
    """[(orden, uso, detalle, geometría)] : lo que OSM dice claro. El orden menor manda."""
    r = []
    aer = [g for t, g, i in L if t.get("aeroway") == "aerodrome"]
    base = unary_union(aer).buffer(0) if aer else Polygon()
    pistas = []
    for v in o["vias"].values():
        t, a = v["tags"], v["tags"].get("aeroway")
        if a in ("runway", "stopway", "taxiway") and len(v["xy"]) > 1:
            w = float(str(t.get("width", "45" if a != "taxiway" else "20")).split()[0])
            cer = v["nodos"][0] == v["nodos"][-1] and len(v["xy"]) > 4
            if cer and Polygon(v["xy"]).buffer(0).area > 25 * LineString(v["xy"]).length:
                continue
            pistas.append((Polygon(v["xy"]).buffer(0) if cer and a != "taxiway" else LineString(v["xy"]).buffer(w / 2, cap_style="flat", join_style="mitre"), "pista" if a != "taxiway" else "rodadura"))
    for g, d in pistas:
        r.append((10, "pista", d, g))
    for t, g, i in L:
        a, n, le, la, am, to, b, w = (t.get(k) for k in ("aeroway", "natural", "leisure", "landuse", "amenity", "tourism", "building", "water"))
        if a == "apron":
            r.append((11, "pista", "plataforma", g))
        if b == "greenhouse" or la == "greenhouse_horticulture":
            r.append((20, "invernadero", "osm", g))
        if n == "water" or la in ("basin", "reservoir"):
            r.append((21, "balsa", w or "agua", g))
        if la == "salt_pond":
            r.append((30, "salina", None, g))
        if n == "beach":
            r.append((31, "playa", None, g))
        if n == "wetland":
            r.append((32, "marisma", t.get("wetland"), g))
        if le == "golf_course":
            r.append((40, "golf", None, g))
        if le in ("pitch", "track"):
            r.append((33, "deportivo", t.get("sport") or le, g))
        if le in ("stadium", "sports_centre") or la == "recreation_ground":
            r.append((41, "deportivo", "recinto", g))
        if la == "cemetery" or am == "grave_yard":
            r.append((39, "cementerio", None, g))
        if to in ("camp_site", "caravan_site"):
            r.append((42, "camping", None, g))
        if le in ("park", "garden", "playground") or la in ("village_green", "grass") or t.get("place") == "square":
            r.append((43 if la != "grass" else 44, "parque", {"playground": "juegos", "garden": "jardin"}.get(le) or ("plaza" if t.get("place") == "square" else "cesped" if la == "grass" else None), g))
        if am in ("parking", "parking_space"):
            r.append((38, "aparcamiento", None, g))
        if n == "wood" or la == "forest":
            r.append((45, "pinar", None, g))
        if n in ("scrub", "heath", "grassland"):
            r.append((46, "matorral", n, g))
        if n in ("sand", "dune", "bare_rock"):
            r.append((46, "tierra", n, g))
        if la in ("industrial", "retail", "commercial", "harbour"):
            r.append((60, "industrial", la, g))
        if la in ("construction", "greenfield", "brownfield"):
            r.append((61, "solar", la, g))
        if la == "landfill":
            r.append((62, "vertedero", None, g))
        if la == "farmyard":
            r.append((63, "corral", None, g))
        if la in ("orchard", "vineyard"):
            r.append((70, "cultivo_arbolado", None, g))
        if la in ("farmland", "meadow"):
            r.append((71, "labor", None, g))
        if la == "residential":
            r.append((80, "urbano", None, g))
    if not base.is_empty:
        r.append((15, "base_aerea", None, base))
    return r


def alisa(g, t=.3):
    return g.simplify(t)


if __name__ == "__main__":
    t0 = time.time()
    a = [float(v) for v in sys.argv[1:5]]
    caja = box(*a) if len(a) == 4 else TODO
    s, o = K.lee()
    L = [(t, g, i) for t, g, i in poligonos_osm(o) if g.intersects(caja)]
    U = [(q, u, d, g.intersection(caja)) for q, u, d, g in usos_osm(L, o) if g.intersects(caja)]
    mar = mar2().intersection(caja)
    P = [p for p in s["parcelas"].values() if p["g"].intersects(caja)]
    ru = [p for p in P if RUST(p["ref"])]
    ur = [p for p in P if not RUST(p["ref"])]
    # con casa: que lo construido llene la parcela o la parcela sea pequeña. Una nave en medio de una finca de una hectárea no hace pueblo de toda la finca
    def llena(p):
        e = s["edificios"].get(p["ref"])
        return p["g"].area < 150 or e is not None and (p["g"].area < 1500 or e["g"].area > .14 * p["g"].area)
    con = [p for p in ur if llena(p)]
    sin = [p for p in ur if not llena(p)]
    # donde no llega el Catastro (otros municipios), el pueblo son las calles de vecinos con sus casas
    cat = unary_union([p["g"].buffer(6) for p in P]).buffer(60).buffer(-60)
    ca = [LineString(v["xy"]).buffer(38) for v in o["vias"].values() if v["tags"].get("highway") in ("residential", "living_street") and len(v["xy"]) > 1 and not cat.contains(LineString(v["xy"]))]
    ca += [g.buffer(12) for t, g, i in L if t.get("building") in ("house", "residential", "apartments", "terrace", "semidetached_house", "detached") and not cat.intersects(g)]
    if ca:
        otro = unary_union(ca).buffer(25).buffer(-30).difference(cat).difference(mar).intersection(caja)
        for g in partes(otro):
            if g.area > 3000:
                U.append((79, "urbano", "sin catastro", g))
    print("parcelas", len(P), "rústicas", len(ru), "urbanas con casa o pequeñas", len(con), "urbanas vacías", len(sin), "| usos OSM", len(U))
    pueblo = unary_union([p["g"].buffer(.3, join_style="mitre") for p in con]).buffer(9, join_style="mitre", mitre_limit=2).buffer(-9, join_style="mitre", mitre_limit=2).simplify(.4)      # las calles del pueblo, tapadas
    pueblo = MultiPolygon([p for p in partes(pueblo) if p.area > 5000])                                                                        # una casa suelta en el campo no es pueblo
    dentro = MultiPolygon([p for p in partes(pueblo.buffer(42).buffer(-46).simplify(1.)) if p.area > 30000])                                    # las avenidas que cruzan el pueblo son pueblo aunque el Catastro las dé como vía rústica
    lin = [caja.boundary, mar.boundary, pueblo.boundary, dentro.boundary]
    for p in ru + sin:
        lin.append(alisa(p["g"]).boundary)
    for q, u, d, g in U:
        lin.append(alisa(g).boundary)
    m = shapely.union_all(shapely.set_precision(np.array(lin, object), .05), grid_size=.05)
    F = np.array([f for f in polygonize(m)], object)
    F = F[(shapely.area(F) > .01) & shapely.contains(caja, shapely.point_on_surface(F))]
    print("caras", len(F), "%.0f s" % (time.time() - t0), flush=True)
    R = shapely.point_on_surface(F)
    D = [{} for _ in F]
    def marca(clave, gs, vals):
        T = STRtree(gs)
        i, j = T.query(R, predicate="within")
        for a_, b_ in zip(i, j):
            v = vals[b_]
            if clave == "usos":
                D[a_].setdefault("usos", []).append(v)
            else:
                D[a_][clave] = v
    marca("mar", [mar], [1])
    marca("pueblo", [pueblo], [1])
    marca("dentro", [dentro], [1])
    marca("ref", [p["g"] for p in P], [p["ref"] for p in P])
    marca("usos", [g for *_, g in U], [(q, u, d) for q, u, d, g in U])
    for d in D:
        if "usos" in d:
            d["usos"].sort(key=lambda v: v[0])
    vac = {p["ref"] for p in sin}
    for d in D:
        r = d.get("ref")
        if r:
            d["clase"] = ("via" if K.es_via(r) else "rustica") if RUST(r) else "vacia" if r in vac else "urbana"
    with open(os.path.join(c.BAJADO, "limpio", "suelos_caras.pkl.parte"), "wb") as f:
        pickle.dump({"g": shapely.to_wkb(F), "d": D, "caja": caja.bounds}, f, protocol=5)
    os.replace(os.path.join(c.BAJADO, "limpio", "suelos_caras.pkl.parte"), os.path.join(c.BAJADO, "limpio", "suelos_caras.pkl"))
    print("listo en %.0f s" % (time.time() - t0))
