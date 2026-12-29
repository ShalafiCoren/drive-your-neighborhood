# -*- coding: utf-8 -*-
"""Escribe datos\\parcelas: cada finca con sus lados clasificados (calle, vecino, campo). Uso: python -I parcelas.py tx0 ty0 tx1 ty1
o, para una corona (coronas.py): python -I parcelas.py --corona k [parte de]      -> datos\\corona\\parcelas"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math
import comun as c
import calles as K
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.strtree import STRtree

CORONA = int(sys.argv[2]) if sys.argv[1] == "--corona" else None
if CORONA:
    import corona_calles
    import coronas
    tx0, ty0, tx1, ty1 = coronas.CAJAS[CORONA]
    PARTE, DE = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, 1)
    SUYAS, RAIZ = set(coronas.teselas(CORONA)[PARTE::DE]), coronas.RAIZ
else:
    tx0, ty0, tx1, ty1 = [int(v) for v in sys.argv[1:5]]
    SUYAS, RAIZ = set(c.teselas(tx0, ty0, tx1, ty1)), c.DATOS
caja = box(tx0 * 250 - 40, ty0 * 250 - 40, (tx1 + 1) * 250 + 40, (ty1 + 1) * 250 + 40)
s, o = corona_calles.lee(CORONA) if CORONA else K.lee()
vias = K.vias_coche(o, caja.buffer(400))
ejes = [(v, g) for v, g in vias if v["tags"]["highway"] not in ("motorway", "motorway_link")]
aE = STRtree([g for _, g in ejes])
todas = [p for p in s["parcelas"].values() if p["g"].intersects(caja)]
son_via = set()
aV = STRtree([g for _, g in vias])
for p in todas:
    if K.es_via(p["ref"]):
        son_via.add(p["ref"])
    elif p["ref"] not in s["edificios"]:
        largo = sum(vias[i][1].intersection(p["g"]).length for i in aV.query(p["g"], predicate="intersects") if vias[i][0]["tags"]["highway"] != "track")
        if largo > 30 and p["g"].area / largo < 20:
            son_via.add(p["ref"])
fincas = [p for p in todas if p["ref"] not in son_via]
aP = STRtree([p["g"] for p in fincas])
# zonas de OSM que dicen qué es lo que no tiene casa
zonas = []
for v in o["vias"].values():
    t = v["tags"]
    k = "parque" if t.get("leisure") in ("park", "garden", "playground") else "deporte" if t.get("leisure") in ("pitch", "sports_centre", "stadium", "track") else "agua" if t.get("natural") == "water" \
        else "aparcamiento" if t.get("amenity") == "parking" else "cultivo" if t.get("landuse") in ("orchard", "farmland") else None
    if k and len(v["xy"]) > 3 and v["xy"][0] == v["xy"][-1]:
        g = Polygon(v["xy"])
        g = g if g.is_valid else shapely.make_valid(g)
        if g.intersects(caja):
            zonas.append((k, g))
aZ = STRtree([g for _, g in zonas]) if zonas else None
r2 = lambda v: round(float(v), 2)


A_MANO = K.retoques().get("finca_tipo", {})


def tipo(p):
    if p["ref"] in A_MANO:
        return A_MANO[p["ref"]]
    e = s["edificios"].get(p["ref"])
    if e and any(q["plantas"] for q in s["partes"].get(p["ref"], [])):
        return "casa" if "residential" in (e["uso"] or "") else "edificio"
    if aZ is not None:
        m = {}
        for i in aZ.query(p["g"], predicate="intersects"):
            m[zonas[i][0]] = m.get(zonas[i][0], 0) + zonas[i][1].intersection(p["g"]).area
        if m and max(m.values()) > .5 * p["g"].area:
            return max(m, key=m.get)
    return "cultivo" if len(p["ref"]) == 14 and p["ref"][5].isalpha() and p["ref"][6:9].isdigit() and p["ref"][9:].isdigit() else "solar"


def clase(x, y, nx, ny, yo):
    """Qué hay al otro lado de la linde: otra finca, una calle o nada."""
    q = Point(x + nx * .45, y + ny * .45)
    for i in aP.query(q, predicate="intersects"):
        if fincas[i] is not yo:
            otra = fincas[i]
            return ("vecino", None) if s["edificios"].get(otra["ref"]) or s["edificios"].get(yo["ref"]) else ("campo", None)
    if aV2 is not None and len(aV2.query(q, predicate="intersects")):
        k = aE.nearest(q)
        return "calle", ejes[k][0]["tags"].get("name") if k is not None and ejes[k][1].distance(q) < 14 else None
    k = aE.nearest(q)
    if k is not None:
        v, g = ejes[k]
        if g.distance(q) < 14:
            return ("calle", v["tags"].get("name")) if v["tags"]["highway"] not in ("track",) else ("campo", None)
    return "campo", None


# la tapia no entra en la calzada dibujada: lo poco que la pisa se le quita. Las calles y aparcamientos de dentro de una finca no cuentan
_c = []
for i in range(tx0 - 1, tx1 + 2):
    for j in range(ty0 - 1, ty1 + 2):
        for d_ in (c.DATOS, os.path.join(c.DATOS, "corona")):
            f_ = os.path.join(d_, "calzadas", c.nombre(i, j) + ".json")
            if os.path.exists(f_):
                _c += [Polygon(q["poligono"][0], q["poligono"][1:]).buffer(0) for q in c.lee_json(f_) if q["firme"] != "tierra"]
                break
aC = STRtree(_c) if _c else None


def sin_pisar(g):
    k = aC.query(g, predicate="intersects") if aC is not None else ()
    if not len(k):
        return g
    q = shapely.union_all([_c[i] for i in k])
    a = q.intersection(g).area
    if a < .15 or a > 25 or a > .08 * g.area:
        return g
    r = max(K.partes(g.difference(q.buffer(.3))), key=lambda h: h.area, default=g)
    return r if r.area > .85 * g.area else g


# una calle que pasa por dentro de una finca de casas la parte en trozos: así la tapia va a los lados de la calle y no de través
_a = [Polygon(q["poligono"][0], q["poligono"][1:]).buffer(0) for i in range(tx0 - 1, tx1 + 2) for j in range(ty0 - 1, ty1 + 2)
      for f_ in [next((h for h in (os.path.join(d_, "aceras", c.nombre(i, j) + ".json") for d_ in (c.DATOS, os.path.join(c.DATOS, "corona"))) if os.path.exists(h)), None)] if f_
      for q in c.lee_json(f_) if q["tipo"] not in ("mediana", "isleta")]
_v = _c + _a
aV2 = STRtree(_v) if _v else None
DE_PASO = [g for v, g in vias if v["tags"]["highway"] in ("residential", "living_street", "unclassified", "tertiary", "pedestrian")]
DE_PASO = STRtree([g.buffer(9.5) for g in DE_PASO] + [Polygon(p["poligono"]).buffer(5) for w in K.retoques().get("calles", ()) if w.get("interior") and w.get("acera") for p in w["acera"]])


def sin_calles(g):
    k = aV2.query(g.buffer(-.4), predicate="intersects") if aV2 is not None else ()
    if not len(k):
        return [g]
    d = DE_PASO.query(g, predicate="intersects")
    if not len(d):
        return [g]
    q = shapely.union_all([_v[i] for i in k]).buffer(.02).intersection(g).intersection(shapely.union_all(DE_PASO.geometries[d]))
    q = [h for h in K.partes(q) if h.area > 40 and not h.buffer(-1.3).is_empty]
    if not q:
        return [g]
    z = [h for h in K.partes(g.difference(shapely.union_all(q).buffer(.02, join_style="mitre"))) if h.area > 8 and not h.buffer(-.8).is_empty]
    return sorted(z, key=lambda h: -h.area) or [g]


sale = {}
n = 0
for p in fincas:
    g0 = p["g"]
    ct = g0.centroid
    t = c.tesela(ct.x, ct.y)
    if t not in SUYAS:
        continue
    trozos = [q for g in K.partes(g0) for q in (sin_calles(sin_pisar(g)) if tipo(p) == "casa" else [sin_pisar(g)])]
    for nt, g in enumerate(trozos):
        g = orient(g.simplify(.04), 1.0)
        if g.area < 4:
            continue
        pts, lados = [], []
        q = list(g.exterior.coords)
        for (ax, ay), (bx, by) in zip(q, q[1:]):
            L = math.hypot(bx - ax, by - ay)
            if L < .02:
                continue
            nx, ny = (by - ay) / L, -(bx - ax) / L                    # hacia fuera: el anillo es antihorario
            m = max(1, int(L / .75))
            cl = [clase(ax + (bx - ax) * (h + .5) / m, ay + (by - ay) * (h + .5) / m, nx, ny, p) for h in range(m)]
            # manchas de menos de 1,5 m no cuentan
            i = 0
            grupos = []
            while i < m:
                j = i
                while j < m and cl[j] == cl[i]:
                    j += 1
                grupos.append([i, j, cl[i]])
                i = j
            k = 0
            while len(grupos) > 1 and k < len(grupos):
                if (grupos[k][1] - grupos[k][0]) * L / m < 1.5:
                    v = grupos[k - 1] if k else grupos[1]
                    v[0], v[1] = min(v[0], grupos[k][0]), max(v[1], grupos[k][1])
                    grupos.pop(k)
                    k = 0
                else:
                    k += 1
            f = []
            for z in grupos:
                if f and f[-1][2] == z[2]:
                    f[-1][1] = z[1]
                else:
                    f.append(z)
            for a, b, (tp, calle) in f:
                pts.append([r2(ax + (bx - ax) * a / m), r2(ay + (by - ay) * a / m)])
                x = {"lado": len(pts) - 1, "tipo": tp}
                if calle:
                    x["calle"] = calle
                lados.append(x)
        sale.setdefault(t, []).append({"id": p["ref"], "poligono": [pts] + [[[r2(a), r2(b)] for a, b in h.coords[:-1]] for h in g.interiors], "tipo": tipo(p), "lados": lados, **({"trozo": nt + 1} if len(trozos) > 1 else {})})
        n += 1
for i, j in sorted(SUYAS):
    if "--solo-nuevas" not in sys.argv or (i, j) not in c.VIEJAS:
        c.guarda_json(os.path.join(RAIZ, "parcelas", c.nombre(i, j) + ".json"), sale.get((i, j), []), separators=(",", ":"))
from collections import Counter
print(n, "fincas", Counter(q["tipo"] for v in sale.values() for q in v), Counter(l["tipo"] for v in sale.values() for q in v for l in q["lados"]))
