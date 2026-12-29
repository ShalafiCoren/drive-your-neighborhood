# -*- coding: utf-8 -*-
"""Viste el suelo de las calles que nadie ha medido con lo que se ve en las medidas: arquetas en la acera, baldosa o adoquin de otro color delante de las cocheras,
alcorques, raya de aparcar, raya amarilla gastada, flechas, contenedores. Asi ninguna calle lleva mas detalle que otra.

De donde sale cada cosa:
- Lo que va con una casa (el pano delante de la cochera, el bordillo amarillo) se pone delante de su cochera, la de la ficha o la prestada (viste.py).
- El alcorque, donde hay un arbol en la acera (datos/arboles).
- Arquetas, colores, medidas y cuantas hay: sorteados entre los de las calles medidas (datos/calles), por tramos enteros de una calle medida de su tipo.
- Las rayas, iguales en toda la calle: siempre al mismo lado y con el mismo trazo.
Nada de esto es verdad de esa calle: va con `supuesta: true`. En cuanto se mida una, manda lo medido. Sin letreros, vallas de anuncio ni cosas que solo hay en un sitio.

Uso: viste_calles.py      ->  datos/calles_supuestas/<tx>_<ty>.json   [{"supuesta": true, "suelo": [...], "cosas": [...]}, ...] con la forma de datos/calles
"""
import collections
import glob
import hashlib
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compila
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

R = _RAIZ
D = os.path.join(R, "datos")
SALE = os.path.join(D, "calles_supuestas")
L = 250.0
PINTURA, AMARILLO = "#d9d7d0", ("#cdb27a", "#cdab68", "#cdb789")
TIPOS = {"residential", "living_street", "unclassified", "tertiary", "secondary", "primary"}
AVENIDA = {"tertiary", "secondary", "primary"}


def lee(p):
    return json.load(open(p, encoding="utf-8"))


def azar(*q):
    return random.Random(int(hashlib.md5("|".join(map(str, q)).encode()).hexdigest()[:12], 16))


def pol(a):
    return Polygon(a[0], a[1:]) if isinstance(a[0][0], (list, tuple)) else Polygon(a)


def capa(n, tes):
    g, c = [], []
    for x, y in tes:
        p = os.path.join(D, n, "%d_%d.json" % (x, y))
        for q in lee(p) if os.path.isfile(p) else []:
            k = pol(q["poligono"])
            k = k if k.is_valid else k.buffer(0)
            if not k.is_empty:
                g.append(k)
                c.append(q)
    return g, c


def medidas():
    """Todo lo medido: [(que, fichero, cosa, geometria)]"""
    s = []
    for f in sorted(glob.glob(os.path.join(D, "calles", "*.json"))):
        d = lee(f)
        if not isinstance(d, dict) or d.get("supuesta"):
            continue
        for k in ("suelo", "cosas"):
            for q in d.get(k) or []:
                g = LineString([p[:2] for p in q["linea"]]) if len(q.get("linea") or []) > 1 else pol(q["poligono"]) if q.get("poligono") else Point(q["x"], q["y"]) if "x" in q else None
                if g is not None:
                    s.append((q.get("que"), os.path.basename(f)[:-5], q, g))
    return s


class Calle:
    """Un tramo con lo que hay a cada lado: donde esta el bordillo y donde acaba la acera, cada dos metros."""

    def __init__(self, i, t, calz, acer):
        self.i, self.t = i, t
        self.ln = LineString(t["linea"])
        z = self.ln.buffer(16)
        self.c, self.a = unary_union([g for g in calz.cerca(z)]).buffer(.02), unary_union([g for g in acer.cerca(z)]).buffer(.02)
        self.junto = unary_union([self.c, self.a]).buffer(.03)
        self.n = max(1, int(self.ln.length // 2))
        self.s = [self.ln.length * (k + .5) / self.n for k in range(self.n)]
        self.lado = {1: [], -1: []}                                      # 1 = a la derecha de quien va; (bordillo, fin de la acera)
        for s in self.s:
            p, u = self.en(s)
            for m in (1, -1):
                v = (u[1] * m, -u[0] * m)
                self.lado[m].append((self.sale(p, v, self.c), self.sale(p, v, self.junto)))

    def en(self, s):
        a, b = self.ln.interpolate(max(0, s - .6)), self.ln.interpolate(min(self.ln.length, s + .6))
        w = math.dist((a.x, a.y), (b.x, b.y)) or 1
        p = self.ln.interpolate(s)
        return (p.x, p.y), ((b.x - a.x) / w, (b.y - a.y) / w)

    @staticmethod
    def sale(p, v, g):
        """A que distancia se sale del poligono andando desde p hacia v. None = no se sale en 14 m o p no esta dentro."""
        r = LineString([p, (p[0] + v[0] * 14, p[1] + v[1] * 14)]).intersection(g)
        for q in shapely.get_parts(r):
            if q.length > .05 and q.distance(Point(p)) < .05:
                return q.length if q.length < 13.9 else None
        return None

    def borde(self, s, m):
        return self.lado[m][min(self.n - 1, max(0, int(s / self.ln.length * self.n)))]

    def ancho(self):
        w = sorted(a[0] + b[0] for a, b in zip(self.lado[1], self.lado[-1]) if a[0] and b[0])
        return w[len(w) // 2] if w else None

    def punto(self, s, m, d):
        p, u = self.en(s)
        return round(p[0] + u[1] * m * d, 2), round(p[1] - u[0] * m * d, 2)


class Capa:
    def __init__(self, g):
        self.g, self.t = g, shapely.STRtree(g)

    def cerca(self, z):
        return [self.g[k] for k in self.t.query(z)]


def main():
    tes = [tuple(t) for t in lee(os.path.join(R, "mundo", "indice.json"))["teselas"]]
    dentro = unary_union([box(x * L, y * L, x * L + L, y * L + L) for x, y in tes])
    calz, cq = capa("calzadas", tes)
    acer, _ = capa("aceras", tes)
    C, A = Capa(calz), Capa(acer)
    med = medidas()
    hechas = unary_union([g.buffer(15) for q, f, _, g in med if q in ("arqueta", "raya_aparcar", "raya_amarilla", "baldosa", "tapa", "adoquin", "flecha_recta") or q and q.startswith("bordillo")])
    marcas = unary_union([(LineString(q["linea"]) if len(q.get("linea") or []) > 1 else pol(q["poligono"])).buffer(1.5) for x, y in tes for q in (lee(os.path.join(D, "marcas", "%d_%d.json" % (x, y))) if os.path.isfile(os.path.join(D, "marcas", "%d_%d.json" % (x, y))) else [])
                          if q["tipo"] in ("eje", "borde", "carril", "separador") and (len(q.get("linea") or []) > 1 or q.get("poligono"))])
    cebras = unary_union([pol(q["poligono"]).buffer(1.2) for x, y in tes for q in (lee(os.path.join(D, "marcas", "%d_%d.json" % (x, y))) if os.path.isfile(os.path.join(D, "marcas", "%d_%d.json" % (x, y))) else []) if q["tipo"] in ("paso_cebra", "stop", "ceda") and q.get("poligono")])
    # --- el ropero: lo que se sortea
    arq = [(q["a_la_tapia"], q.get("lado", .38), q.get("color", "#6b5a4c")) for k, _, q, _ in med if k == "arqueta" and .2 <= q.get("a_la_tapia", 9) <= 2.4]
    panos = [("baldosa", q["color"]) for k, _, q, g in med if k == "baldosa" and q.get("color") and g.area < 24 and "paso" not in (q.get("nota") or "")] + [("adoquin", q.get("color") or "#a5674c") for k, _, q, _ in med if k == "adoquin"]
    trazos = [(q.get("trazo", .95), q.get("hueco", .95)) for k, _, q, _ in med if k == "raya_aparcar" and q.get("trazo")]
    cubos = [{a: q[a] for a in ("alto", "ancho", "fondo", "color", "color_tapa") if a in q} for k, _, q, _ in med if k == "contenedor" and q.get("ancho")]
    print("ropero: %d arquetas, %d panos, %d trazos, %d contenedores; calles medidas: %.1f km2 fuera" % (len(arq), len(panos), len(trazos), len(cubos), hechas.area / 1e6))
    red = lee(os.path.join(D, "red.json"))["tramos"]
    ejes = [LineString(t["linea"]) for t in red]
    arbol_ejes = shapely.STRtree(ejes)
    grupos = collections.defaultdict(list)
    for i, t in enumerate(red):
        if t["tipo"] not in TIPOS or t.get("rotonda") or (t.get("firme") or "asfalto") != "asfalto" or ejes[i].length < 12 or not dentro.contains(ejes[i].centroid):
            continue
        grupos[t.get("nombre") or "sin %d" % i].append(i)
    sale = collections.defaultdict(lambda: {"suelo": [], "cosas": []})
    cuenta = collections.Counter()

    def pon(capa_, q, x, y):
        t = (int(x // L), int(y // L))
        if t in tes_:
            sale[t][capa_].append(q)
            cuenta[q["que"]] += 1
    tes_ = set(tes)
    calles, km = {}, 0.0
    for nombre, l in sorted(grupos.items()):
        al = azar(nombre, "calle")
        ct = [Calle(i, red[i], C, A) for i in l]
        for c in ct:
            calles[c.i] = c
        w = sorted(c.ancho() or 0 for c in ct)[len(ct) // 2]
        avenida = red[l[0]]["tipo"] in AVENIDA or w > 10
        una = red[l[0]]["sentido"] == 1
        # lo que es igual en toda la calle
        p_aparca = 0 if avenida or w < 4.7 else .88
        aparca = al.choice((1, -1)) if al.random() < p_aparca else 0
        dos = aparca and w > 8.2 and al.random() < .6
        amarilla = -aparca if aparca and not dos and al.random() < .34 else 0
        tz, am = al.choice(trazos), al.choice(AMARILLO)
        cada, gusto = al.uniform(20, 46), al.sample(arq, 4)
        flecha = una and not avenida and al.random() < .55
        largo = sum(c.ln.length for c in ct)
        cubos_ = [al.choice(cubos)] * max(1, round(largo / 190)) if not avenida and largo > 70 and al.random() < .8 else []
        # el sentido de cada tramo puede ir al reves que el de al lado: el lado se fija por el rumbo general de la calle
        u0 = max(((c.ln.coords[-1][0] - c.ln.coords[0][0], c.ln.coords[-1][1] - c.ln.coords[0][1]) for c in ct), key=lambda v: math.hypot(*v))
        for c in ct:
            v = (c.ln.coords[-1][0] - c.ln.coords[0][0], c.ln.coords[-1][1] - c.ln.coords[0][1])
            vuelta = 1 if v[0] * u0[0] + v[1] * u0[1] >= 0 else -1
            km += c.ln.length / 1000
            otros = unary_union([ejes[k] for k in arbol_ejes.query(c.ln.buffer(14)) if k != c.i and red[k].get("nombre") != nombre and red[k]["tipo"] in TIPOS] or [Point(1e7, 1e7)])
            r = azar(nombre, c.i, "tramo")

            def libre(x, y, d=7.5):
                p = Point(x, y)
                return otros.distance(p) > d and not hechas.contains(p) and not cebras.contains(p)
            # rayas a lo largo del bordillo
            for m0, que in ([(aparca, "raya_aparcar")] if aparca else []) + ([(-aparca, "raya_aparcar")] if dos else []) + ([(amarilla, "raya_amarilla")] if amarilla else []):
                m, d = m0 * vuelta, 2.05 if que == "raya_aparcar" else .28
                tramo = []

                def cierra():
                    if len(tramo) > 3:
                        g = LineString(tramo).simplify(.07)
                        if g.length > 7 and not g.intersects(marcas):
                            pts = [[round(a, 2), round(b, 2)] for a, b in g.coords]
                            q = {"que": que, "linea": pts, "largo": round(g.length, 1), "ancho": .1, "color": PINTURA if que == "raya_aparcar" else am}
                            q.update({"trazo": tz[0], "hueco": tz[1]} if que == "raya_aparcar" else {"gastado": True})
                            k = g.interpolate(.5, normalized=True)
                            pon("suelo", q, k.x, k.y)
                    tramo.clear()
                antes = None
                for k, s in enumerate(c.s):
                    b = c.lado[m][k][0]
                    p = c.punto(s, m, b - d) if b and b - d > 1.2 else None
                    if p is None or not libre(*p, 8.5) or antes is not None and abs(b - antes) > .8 or s < 5 or s > c.ln.length - 5:
                        cierra()
                    if p is not None and libre(*p, 8.5) and 5 <= s <= c.ln.length - 5:
                        tramo.append(p)
                        antes = b
                    else:
                        antes = None
                cierra()
            # arquetas en la acera
            for m in (1, -1):
                s = r.uniform(2, cada)                                    # a veces van dos juntas: la de la luz y la del agua
                while s < c.ln.length - 2:
                    b, e = c.borde(s, m)
                    if b and e and e - b > .75:
                        t_, lado, col = r.choice(gusto if r.random() < .75 else arq)
                        d = max(b + .32, e - min(t_, e - b - .3))
                        x, y = c.punto(s, m, d)
                        if libre(x, y, 5):
                            _, u = c.en(s)
                            pon("suelo", {"que": "arqueta", "x": x, "y": y, "rumbo": round(math.degrees(math.atan2(-u[1] * m, u[0] * m)) % 360, 1), "lado": lado, "color": col}, x, y)
                    s += cada * r.uniform(.3, 1.7)
            # la flecha del sentido
            if flecha and c.ln.length > 34 and r.random() < .7:
                s = r.uniform(11, 17)
                b1, b2 = c.borde(s, 1)[0], c.borde(s, -1)[0]
                if b1 and b2:
                    m = aparca * vuelta if aparca else 1
                    d = ((b1 if m > 0 else b2) - (2.05 if aparca else 0) - (b2 if m > 0 else b1)) / 2      # el centro de lo que queda para pasar
                    a, z = c.punto(s, m, d), c.punto(s + 4.4, m, d)
                    if libre(*a) and libre(*z):
                        pon("suelo", {"que": "flecha_recta", "linea": [list(a), list(z)], "ancho": .75, "color": PINTURA}, *a)
            # un contenedor cada dos manzanas
            if cubos_ and c.ln.length > 30:
                cubo = cubos_[-1]
                for _ in range(8):
                    s, m = r.uniform(9, c.ln.length - 9), (aparca or r.choice((1, -1))) * vuelta
                    b, e = c.borde(s, m)
                    if b and e and b > 2.4:
                        x, y = c.punto(s, m, b - cubo.get("fondo", 1.1) / 2 - .12)
                        if libre(x, y, 11):
                            _, u = c.en(s)
                            pon("cosas", {"que": "contenedor", "x": x, "y": y, "rumbo": round(math.degrees(math.atan2(-u[1] * m, u[0] * m)) % 360, 1), **cubo}, x, y)
                            cubos_.pop()
                            break
    # --- delante de cada cochera
    ids = list(calles)
    arbol = shapely.STRtree([calles[i].ln for i in ids])
    juntas = Capa(calz)
    casas = []
    for x, y in tes:
        p = os.path.join(D, "supuestas", "%d_%d.json" % (x, y))
        casas += lee(p) if os.path.isfile(p) else []
    casas += [lee(p) for p in glob.glob(os.path.join(D, "fichas", "*.json"))]
    for f in casas:
        r = azar(f["id"], "vado")
        for fr in (f.get("frentes") or [])[:1 if f.get("supuesta") else 9]:
            if fr.get("supuesto"):
                continue
            (x0, y0), (x1, y1) = fr["linea"][0], fr["linea"][-1]
            w = math.dist((x0, y0), (x1, y1)) or 1
            u = ((x1 - x0) / w, (y1 - y0) / w)
            n = (u[1], -u[0])
            k = arbol.nearest(Point((x0 + x1) / 2, (y0 + y1) / 2))
            calle = red[ids[k]].get("nombre") or ids[k]
            g = azar(calle, "gusto")
            parte, suyo = g.uniform(.3, .8), g.choice(panos)
            for t in fr["tramos"]:
                if t["que"] != "cochera" and not (t["que"] == "puerta" and r.random() < .12):
                    continue
                a, b = t["de"] - .12, t["a"] + .12
                c_ = ((x0 + u[0] * (a + b) / 2), (y0 + u[1] * (a + b) / 2))
                rayo = LineString([(c_[0] + n[0] * .05, c_[1] + n[1] * .05), (c_[0] + n[0] * 7, c_[1] + n[1] * 7)])
                z = unary_union(juntas.cerca(rayo))
                q = rayo.intersection(z)
                if q.is_empty or hechas.contains(Point(c_[0] + n[0], c_[1] + n[1])):
                    continue
                hondo = q.distance(Point(rayo.coords[0])) + .05           # de la tapia al bordillo
                if not .7 < hondo < 6:
                    continue
                e = lambda s, d: [round(x0 + u[0] * s + n[0] * d, 2), round(y0 + u[1] * s + n[1] * d, 2)]
                if r.random() < parte:
                    que, col = suyo if r.random() < .6 else r.choice(panos)
                    pon("suelo", {"que": que, "poligono": [e(a, -.4), e(b, -.4), e(b, hondo + .1), e(a, hondo + .1)], "color": col, **({"pieza": .2} if que == "baldosa" else {})}, *e((a + b) / 2, hondo / 2))
                if t["que"] == "cochera" and r.random() < .11:
                    pon("suelo", {"que": "bordillo_amarillo", "linea": [e(a, hondo), e(b, hondo)], "hacia": [round(-n[0], 4), round(-n[1], 4)], "largo": round(b - a, 2)}, *e((a + b) / 2, hondo))
    # --- los arboles que crecen en la acera, en su alcorque
    ya = unary_union([g for k, _, _, g in med if k == "alcorque"] or [Point(1e7, 1e7)])
    for x, y in tes:
        p = os.path.join(D, "arboles", "%d_%d.json" % (x, y))
        for q in lee(p) if os.path.isfile(p) else []:
            a = Point(q[0], q[1])
            zona = [g for g in A.cerca(a.buffer(.1)) if g.contains(a)]
            if not zona or q[2] < 1.2 or ya.distance(a) < 2.5:             # en las calles medidas tambien: los ficus de la avenida lo llevan (visto en foto)
                continue
            k = arbol.nearest(a)
            c = calles[ids[k]]
            s = c.ln.project(a)
            _, u = c.en(s)
            b = unary_union(juntas.cerca(a.buffer(3)) or [Point(1e7, 1e7)]).distance(a)
            lado = .5 if b > .75 else max(.3, b - .18)
            if b < .4 or c.ln.distance(a) > 16:
                continue
            e = lambda i, j: [round(q[0] + u[0] * i + u[1] * j, 2), round(q[1] + u[1] * i - u[0] * j, 2)]
            h = azar(round(q[0]), round(q[1])).uniform(.48, .62)
            pon("suelo", {"que": "alcorque", "poligono": [e(-h, -lado), e(h, -lado), e(h, lado), e(-h, lado)], "color": "#5d4c3c"}, q[0], q[1])
    os.makedirs(SALE, exist_ok=True)
    for t in tes:
        d = os.path.join(SALE, "%d_%d.json" % t)
        q = sale.get(t) or {"suelo": [], "cosas": []}
        with open(d + ".nuevo", "w", encoding="utf-8", newline="\n") as h:
            json.dump([{"supuesta": True, "por": "barrio-miradas", "de": "ropero de calles medidas", "seguro": .3, **q}], h, ensure_ascii=False)
        compila.cambia_de_golpe(d)
    print("%.1f km de calle, %d calles" % (km, len(grupos)), dict(cuenta))
    # la vara: cosas de suelo por cada 100 m de calle, lo medido contra lo vestido
    lm = sum(ejes[i].intersection(hechas).length for l in grupos.values() for i in l)
    nm = collections.Counter(q for q, f, _, g in med if hechas.contains(g.centroid) and not f.startswith(("playa", "aparcamiento")))
    raya = lambda que: sum(g.length for q, f, _, g in med if q == que and hechas.contains(g.centroid) and not f.startswith("aparcamiento"))
    print("metros medidos: %d; raya de aparcar medida en %.0f %%, amarilla en %.0f %%; vestida en %.0f %% y %.0f %%" % (lm, 100 * raya("raya_aparcar") / lm, 100 * raya("raya_amarilla") / lm, *(100 * sum(q["largo"] for v in sale.values() for q in v["suelo"] if q["que"] == k) / (km * 1000 - lm) for k in ("raya_aparcar", "raya_amarilla"))))
    for k in ("arqueta", "baldosa", "adoquin", "raya_aparcar", "raya_amarilla", "alcorque", "bordillo_amarillo", "flecha_recta", "contenedor"):
        print("  %-18s por cada 100 m: medido %5.2f · vestido %5.2f" % (k, 100 * nm[k] / max(1, lm), cuenta[k] / max(1, km * 10 - lm / 100)))


if __name__ == "__main__":
    main()
