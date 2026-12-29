# -*- coding: utf-8 -*-
"""Lo que se sabe de cada finca antes de mirar su foto: sus frentes a la calle, con largo y nombre, sus partes y su sitio en la calle.

Un frente es un lado de la parcela que no toca a otra parcela. Se da de izquierda a derecha visto DESDE LA CALLE
(el anillo de la parcela va antihorario, asi que cada lado ya sale en ese orden).

Uso: base.py RADIO [mas]   ->  miradas/base.json   (metros locales de datos/origen.json). Con `mas`, solo anade fincas nuevas
"""
import collections
import json
import math
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "guiones"))
import comun as c
import geo
import red
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

CENTRO = geo.a_utm(37 + 0.816936, -(0 + 0.805141))
P0 = Point(CENTRO[0] - c.E0, CENTRO[1] - c.N0)


def carga():
    # Lo escribe nuestro lee_catastro.py en este ordenador; no viene de fuera.
    s = pickle.load(open(os.path.join(c.BAJADO, "limpio", "catastro.pkl"), "rb"))
    r = json.load(open(os.path.join(c.DATOS, "red.json"), encoding="utf-8"))
    return s, r


def antihorario(g):
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda q: q.area)
    e = shapely.orient_polygons(g).exterior
    return list(e.coords)[:-1]


def parte_en_lados(pts, quita=0.12, giro=22):
    """Anillo -> lados rectos: junta los puntos casi alineados y corta en las esquinas."""
    a = LineString(pts + [pts[0]]).simplify(quita)
    q = list(a.coords)[:-1]
    return [(q[k], q[(k + 1) % len(q)]) for k in range(len(q))]


def frentes_de(g, vecinas, calles, arbol):
    """[{linea, largo, calle, dist}] de una parcela."""
    lados = parte_en_lados(antihorario(g))
    tapa = shapely.union_all([v.buffer(0.35) for v in vecinas]) if vecinas else None
    sal = []
    for p, q in lados:
        l = LineString([p, q])
        libre = l.difference(tapa) if tapa is not None else l
        for t in shapely.get_parts(libre):
            if t.length < 0.8:
                continue
            xy = list(t.coords)
            # `difference` puede dar la vuelta al trozo: se vuelve a poner como el lado.
            if (xy[-1][0] - xy[0][0]) * (q[0] - p[0]) + (xy[-1][1] - xy[0][1]) * (q[1] - p[1]) < 0:
                xy.reverse()
            m = t.interpolate(0.5, normalized=True)
            k = arbol.query_nearest(m, max_distance=40)
            nom, d, da = None, None, False
            if len(k):
                # de los tramos cercanos, el mas paralelo al frente
                cand = arbol.query(m.buffer(22))
                mejor = None
                for i in cand:
                    li, no = calles[i]
                    dd = li.distance(m)
                    s0 = li.project(m)
                    a1, b1 = li.interpolate(max(0, s0 - 3)), li.interpolate(min(li.length, s0 + 3))
                    an = math.atan2(b1.y - a1.y, b1.x - a1.x) - math.atan2(xy[-1][1] - xy[0][1], xy[-1][0] - xy[0][0])
                    pena = dd + 14 * abs(math.sin(an))
                    # la calle tiene que quedar del lado de fuera
                    pc = li.interpolate(s0)
                    nx, ny = xy[-1][1] - xy[0][1], -(xy[-1][0] - xy[0][0])
                    fuera = nx * (pc.x - m.x) + ny * (pc.y - m.y) > 0
                    if not fuera:
                        pena += 25
                    if mejor is None or pena < mejor[0]:
                        mejor = (pena, no, dd, abs(math.sin(an)) < .42 and fuera)
                if mejor:
                    nom, d, da = mejor[1], round(mejor[2], 1), mejor[3]
            sal.append({"linea": [[round(v, 2) for v in xy[0]], [round(v, 2) for v in xy[-1]]], "largo": round(t.length, 2), "calle": nom, "al_eje": d, "da": bool(da)})
    # juntar trozos seguidos casi en linea
    k = 0
    while k < len(sal) and len(sal) > 1:
        a, b = sal[k], sal[(k + 1) % len(sal)]
        if a is not b and math.dist(a["linea"][1], b["linea"][0]) < 0.3:
            r1 = math.atan2(a["linea"][1][1] - a["linea"][0][1], a["linea"][1][0] - a["linea"][0][0])
            r2 = math.atan2(b["linea"][1][1] - b["linea"][0][1], b["linea"][1][0] - b["linea"][0][0])
            if abs(math.degrees(math.atan2(math.sin(r2 - r1), math.cos(r2 - r1)))) < 12:
                a["linea"] = [a["linea"][0], b["linea"][1]]
                a["largo"] = round(math.dist(*a["linea"]), 2)
                sal.remove(b)
                continue
        k += 1
    sal.sort(key=lambda f: (not f["da"], -f["largo"]))        # primero los que dan de frente a una calle
    for k, f in enumerate(sal):
        f["nombre"] = "ABCDEFGHIJKLMNOP"[k] if k < 16 else str(k)
    return sal


def alarga(fs, g, vecinas):
    """`frentes_de` quita 35 cm junto a cada vecina para no confundir un lado de calle con una medianera. Aqui se devuelven: cada punta vuelve hasta la
    linde, sin pasar de la esquina de la parcela. Sin esto, entre casa y casa faltan 70 cm de tapia. Pone en `corrido` cuanto se ha movido el principio."""
    if not vecinas:
        return fs
    v = shapely.union_all(vecinas)
    shapely.prepare(v)
    lados = [(p, q) for p, q in parte_en_lados(antihorario(g)) if math.dist(p, q) > .05]
    for f in fs:
        (x0, y0), (x1, y1) = f["linea"]
        L = math.dist((x0, y0), (x1, y1))
        u = ((x1 - x0) / L, (y1 - y0) / L)

        def sale(e, s, fin):
            """Metros que puede volver la punta `e` hacia fuera; `fin`: que esquina del lado le toca (0 el principio, 1 el final)."""
            tope = 0.0
            for l in lados:
                m = math.dist(*l)
                w = ((l[1][0] - l[0][0]) / m, (l[1][1] - l[0][1]) / m)
                if w[0] * u[0] + w[1] * u[1] > .97 and LineString(l).distance(Point(e)) < .03:
                    tope = max(tope, (l[fin][0] - e[0]) * s[0] + (l[fin][1] - e[1]) * s[1])
            for k in range(0, int(min(tope, .75) * 100) + 1):
                if Point(e[0] + s[0] * k / 100, e[1] + s[1] * k / 100).distance(v) < .015:
                    return k / 100
            return tope if tope <= .75 else 0.0            # no llega ni a la vecina ni a la esquina: se queda como estaba
        a, b = sale((x0, y0), (-u[0], -u[1]), 0), sale((x1, y1), u, 1)
        f["linea"] = [[round(x0 - u[0] * a, 2), round(y0 - u[1] * a, 2)], [round(x1 + u[0] * b, 2), round(y1 + u[1] * b, 2)]]
        f["largo"], f["corrido"] = round(L + a + b, 2), round(a, 2)
    return fs


def edificios_por_id():
    """Los de barrio-datos (datos/edificios), que dicen que lados de cada parte dan a la calle."""
    sal = {}
    d = os.path.join(c.DATOS, "edificios")
    for f in os.listdir(d):
        if f.endswith(".json"):
            for e in json.load(open(os.path.join(d, f), encoding="utf-8")):
                sal[e["id"]] = e
    return sal


def fachada_de(e, fr):
    """La pared de la casa que se ve desde un frente: linea de izquierda a derecha, retiro desde la tapia y sus lados (parte, lado)."""
    (x0, y0), (x1, y1) = fr["linea"]
    L = math.dist(*fr["linea"])
    u = ((x1 - x0) / L, (y1 - y0) / L)
    n = (u[1], -u[0])
    lados = []
    for q in e.get("fachadas") or []:
        if q.get("tipo") == "medianera":
            continue
        an = e["partes"][q["parte"]]["poligono"][0]
        if q["lado"] >= len(an):
            continue
        a, b = an[q["lado"]], an[(q["lado"] + 1) % len(an)]
        l = math.dist(a, b)
        if l < .8 or ((b[1] - a[1]) * n[0] - (b[0] - a[0]) * n[1]) / l < .94:
            continue
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        ret = -((m[0] - x0) * n[0] + (m[1] - y0) * n[1])          # metros hacia dentro desde la tapia
        s0, s1 = (a[0] - x0) * u[0] + (a[1] - y0) * u[1], (b[0] - x0) * u[0] + (b[1] - y0) * u[1]
        if s1 < -1 or s0 > L + 1 or ret > 22:
            continue
        lados.append({"parte": q["parte"], "lado": q["lado"], "de": round(s0, 2), "a": round(s1, 2), "retiro": round(ret, 2),
                      "plantas": e["partes"][q["parte"]].get("plantas"), "alto": e["partes"][q["parte"]].get("alto")})
    if not lados:
        return None
    lados.sort(key=lambda q: q["retiro"])
    # el plano que manda: el primero, desde la calle, que junta pared de sobra a menos de 0,7 m de fondo
    junta = lambda q: sum(w["a"] - w["de"] for w in lados if abs(w["retiro"] - q["retiro"]) < .7)
    r = next((q["retiro"] for q in lados if junta(q) > .3 * min(L, 14)), lados[0]["retiro"])
    cerca = [q for q in lados if q["retiro"] < r + 4.5]
    s0, s1 = min(q["de"] for q in cerca), max(q["a"] for q in cerca)
    p = [round(x0 + u[0] * s0 - n[0] * r, 2), round(y0 + u[1] * s0 - n[1] * r, 2)]
    q = [round(x0 + u[0] * s1 - n[0] * r, 2), round(y0 + u[1] * s1 - n[1] * r, 2)]
    return {"linea": [p, q], "retiro": round(r, 2), "de": s0, "lados": lados}


def haz(radio):
    s, r = carga()
    ed = edificios_por_id()
    calles = [(LineString(t["linea"]), t.get("nombre") or "") for t in r["tramos"] if len(t["linea"]) > 1]
    arbol = STRtree([l for l, _ in calles])
    # Las del anillo 1 de barrio-datos y, ademas, los solares y fincas sin casa que caen dentro.
    lista = os.path.join(c.DATOS, "fincas_anillo1.json")
    suyas = {q["ref"] for q in json.load(open(lista, encoding="utf-8"))} if os.path.exists(lista) else set()
    refs = [k for k, v in s["parcelas"].items() if k in suyas or v["g"].distance(P0) < radio]
    todas = list(s["parcelas"].values())
    ap = STRtree([v["g"] for v in todas])
    dirs = collections.defaultdict(list)
    for d in s["direcciones"]:
        dirs[(d["id"] or "").split(".")[-1][:14]].append([d["calle"], d["num"], round(d["x"], 1), round(d["y"], 1)])
    sal = {}
    for k in refs:
        v = s["parcelas"][k]
        vec = [todas[i] for i in ap.query(v["g"].buffer(0.6)) if todas[i]["ref"] != k and todas[i]["g"].distance(v["g"]) < 0.5]
        e = s["edificios"].get(k)
        sal[k] = {
            "id": k, "dist": round(v["g"].distance(P0)), "area": round(v["g"].area), "dir": dirs.get(k, []),
            "ano": e and e["ano"], "uso": e and e["uso"], "viviendas": e and e["viviendas"], "superficie": e and e["superficie"],
            "plantas": sorted({p["plantas"] for p in s["partes"].get(k, [])}, reverse=True),
            "ocupa": round(e["g"].area) if e else 0,
            "vecinas": [w["ref"] for w in vec],
            "frentes": alarga(frentes_de(v["g"], [w["g"] for w in vec], calles, arbol), v["g"], [w["g"] for w in vec]),
            "suelo": (ed.get(k) or {}).get("suelo"),
            "foto": os.path.exists(os.path.join(red.RAIZ, "bajado", "catastro_foto", k + ".jpg")),
        }
    for k, v in sal.items():
        if k in ed:
            for f in v["frentes"]:
                if f["da"]:
                    f["fachada"] = fachada_de(ed[k], f)
    return sal


if __name__ == "__main__":
    radio = float(sys.argv[1])
    d = haz(radio)
    if "mas" in sys.argv[2:]:
        # Solo anade las que faltan. Las que ya estan no se tocan: sus frentes tienen letra (A, B...) y las fichas hechas dependen de ella.
        ya = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
        print("estaban", len(ya), "y entran", len([k for k in d if k not in ya]))
        d = {**ya, **{k: v for k, v in d.items() if k not in ya}}
    sale = os.path.join(red.RAIZ, "base.json")
    with open(sale + ".nuevo", "w", encoding="utf-8") as h:                  # de golpe: otros pueden estar leyendola
        json.dump(d, h, ensure_ascii=False, indent=0)
    os.replace(sale + ".nuevo", sale)
    con = [v for v in d.values() if v["ocupa"]]
    print(len(d), "fincas,", len(con), "con casa,", sum(1 for v in d.values() if v["foto"]), "con foto")
    print("sin frente:", [k for k, v in d.items() if not v["frentes"]][:20])
    n = collections.Counter(f["calle"] for v in d.values() for f in v["frentes"][:1])
    print(n.most_common(40))
