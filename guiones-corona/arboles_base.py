# -*- coding: utf-8 -*-
"""Lo que hace falta del Catastro y de OpenStreetMap para los árboles, por corona y sin lo demás: así cada proceso gasta 100 MB y no 700.

Uso: python -I arboles_base.py            escribe bajado\\limpio\\arboles_corona\\base_<corona>.pkl (1, 2 y 3)
     import arboles_base as B; b = B.lee(1)"""
import os
import pickle
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "guiones"))
import comun as c
import coronas as Q
import calles as K
import shapely
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

HECHO = os.path.join(c.BAJADO, "limpio", "arboles_corona")


def lee(k):
    """dict: zona, parcelas {ref: polígono}, rustica {ref}, casas [polígonos], huella {ref: m2 de casa}, vias [(tipo, tags, línea)], agua, invernaderos, pistas, huertos, arboles_osm. Lo escribe este mismo guion."""
    return pickle.load(open(os.path.join(HECHO, "base_%d.pkl" % k), "rb"))


if __name__ == "__main__":
    os.makedirs(HECHO, exist_ok=True)
    s, o = K.lee(sin_tapias=True)
    f = os.path.join(c.BAJADO, "limpio", "catastro_03.pkl")                  # el municipio de al lado; lo escribe lee_catastro.py en esta misma carpeta
    if os.path.exists(f):
        q = pickle.load(open(f, "rb"))
        s = dict(s, **{w: {**s[w], **q[w]} for w in ("edificios", "partes", "parcelas")})
        print("con", len(q["parcelas"]), "parcelas del municipio de al lado")
    A = [(w["tags"], Polygon(w["xy"]).buffer(0)) for w in o["vias"].values() if len(w["xy"]) > 3 and w["xy"][0] == w["xy"][-1]]
    for k in (1, 2, 3):
        zona = unary_union([Q.cuadro(*t) for t in Q.teselas(k)])
        caja = box(*zona.buffer(80).bounds)
        cerca = zona.buffer(80)
        shapely.prepare(cerca)
        d = {"zona": zona, "parcelas": {}, "caminos": {}, "huella": {}, "uso": {}}
        for ref, p in s["parcelas"].items():
            g = p["g"].buffer(0)
            if cerca.intersects(g):
                d["caminos" if K.es_via(ref) else "parcelas"][ref] = g
        for ref, e in s["edificios"].items():
            if ref in d["parcelas"]:
                d["huella"][ref], d["uso"][ref] = e["g"].area, e["uso"]
        d["casas"] = [g for v in s["partes"].values() for p in v if p["plantas"] > 0 for g in K.partes(p["g"]) if cerca.intersects(g)]
        d["vias"] = [(v["tags"]["highway"], v["tags"], g) for v, g in K.vias_coche(o, caja) if cerca.intersects(g)]
        for n, f in (("agua", lambda q: q.get("natural") == "water" or q.get("leisure") == "swimming_pool" or q.get("landuse") in ("salt_pond", "basin")),
                     ("invernaderos", lambda q: q.get("building") == "greenhouse"), ("pistas", lambda q: q.get("leisure") in ("pitch", "track") or q.get("aeroway") in ("runway", "taxiway", "apron")),
                     ("huertos", lambda q: q.get("landuse") == "orchard"), ("edificios_osm", lambda q: q.get("building") and q.get("building") != "greenhouse"),
                     ("parques", lambda q: q.get("leisure") in ("park", "garden") or q.get("natural") == "wood" or q.get("landuse") in ("grass", "forest"))):
            d[n] = [g for q, g in A if f(q) and g.area > 1 and cerca.intersects(g)]
        d["filas_osm"] = [w["xy"] for w in o["vias"].values() if w["tags"].get("natural") == "tree_row"]
        d["arboles_osm"] = [(v["x"], v["y"], v["tags"]) for v in o["nodos"].values() if v["tags"].get("natural") == "tree" and caja.contains(shapely.Point(v["x"], v["y"]))]
        with open(os.path.join(HECHO, "base_%d.pkl" % k), "wb") as f:
            pickle.dump(d, f)
        print("corona", k, {n: len(v) for n, v in d.items() if hasattr(v, "__len__")}, os.path.getsize(os.path.join(HECHO, "base_%d.pkl" % k)) // 1024, "KB", flush=True)
