# -*- coding: utf-8 -*-
"""Las calles, tesela a tesela, y solo las que cambian.

Lo que hay que mirar de punta a punta de una calle (sus dos bordes, su franja) se hace una vez para todo el mapa. Después cada tesela de 250 m se dibuja con
un margen de sobra alrededor, y se recorta: lo automático con 130 m, lo medido a mano encima con 45 m. Cada tesela guarda de qué está hecha: si no cambia
nada suyo, no se rehace.

    T, G = todas(s, o, caja, teselas, procesos=3)     T[i, j] = ({firme: polígonos}, medianas, isletas, [(acera, tipo)]) con 6 m de más por cada lado
Uso suelto (lo lanza todas() para repartir el trabajo): python -I calles_teselas.py k n tx0 ty0 tx1 ty1"""
import hashlib
import inspect
import math
import os
import pickle
import subprocess
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import avenida_mano
import calles as K
import numpy as np
import perfiles
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import linemerge, unary_union
from shapely.strtree import STRtree

MA, MB, MC = 130, 45, 6
SITIO = os.path.join(c.BAJADO, "limpio", "calles_tesela")
MARGEN = 60


def fina(g, t=.006):
    """Las curvas salen con un punto por milímetro. Con una flecha de medio centímetro sobra, y todo lo que viene detrás (aquí y en el juego) va diez veces más rápido."""
    q = g.simplify(t)
    return q if q.is_valid else q.buffer(0)


def cuadro(i, j, m=0):
    return box(i * 250 - m, j * 250 - m, i * 250 + 250 + m, j * 250 + 250 + m)


def sello(*q):
    h = hashlib.sha1()
    for v in q:
        h.update(v if isinstance(v, bytes) else repr(v).encode())
    return h.hexdigest()


def wkb(gs):
    return b"".join(shapely.to_wkb(np.array(list(gs), dtype=object), output_dimension=2)) if len(gs) else b""


FUENTE_G = [inspect.getsource(getattr(K, q)) for q in ("vias_coche", "suelo_publico", "es_via", "lados_manzana", "bordillos_medidos", "rellena", "suaviza", "franjas", "franja_poligono", "es_privada")]
FUENTE_A = [inspect.getsource(getattr(K, q)) for q in ("calzadas", "limpia", "corta", "partes", "firme")] + [inspect.getsource(fina), MA]
FUENTE_B = [inspect.getsource(getattr(K, q)) for q in ("medidas", "encima", "tapias_vistas", "rellena_aceras")] + [inspect.getsource(avenida_mano), MB, MC]


def de_punta_a_punta(s, o, caja):
    """Los bordes y la franja de cada calle, el suelo que no es de nadie y las calles que mandan enteras."""
    os.makedirs(SITIO, exist_ok=True)
    de = [os.path.join(c.BAJADO, "limpio", q) for q in ("catastro.pkl", "osm.pkl", "bordes.json", "bandas.json")] + [os.path.join(c.CASA, "guiones", "manual.json")]
    k1 = sello(FUENTE_G, caja.bounds, [(q, os.path.getsize(q), hashlib.sha1(open(q, "rb").read()).hexdigest()) for q in de], K.retoques().get("fincas"), K.retoques().get("fincas_menos"),
               hashlib.sha1(wkb([s["parcelas"][q]["g"] for q in sorted(s["parcelas"])])).hexdigest())
    f = os.path.join(SITIO, "calle_entera.pkl")
    G = pickle.load(open(f, "rb")) if os.path.exists(f) else {}                 # lo escribe este mismo guion
    if G.get("k1") != k1:
        t = time.time()
        man = K.manual()
        vias = K.vias_coche(o, caja)
        pub = K.suelo_publico(s, vias, caja)
        fr = K.franjas(vias, pub, man.get("vias"))
        G = {"k1": k1, "vias": vias, "pub": pub, "fr": fr, "tiras": {v["id"]: K.franja_poligono(fr[v["id"]]) for v, _ in vias}, "privadas": {v["id"] for v, g in vias if K.es_privada(v, g, pub)}}
        print("calles de punta a punta: %.0f s" % (time.time() - t), flush=True)
    k2 = sello(k1, inspect.getsource(perfiles), inspect.getsource(K.formas_de_calle), inspect.getsource(avenida_mano),
               [(os.path.basename(q), c.lee_json(q)) for q in sorted(__import__("glob").glob(os.path.join(c.DATOS, "calles", "*.json"))) if c.lee_json(q).get("perfil") and c.lee_json(q).get("miradores")],
               [f_.round(3).tolist() for q in sorted({perfiles.llano(c.lee_json(z).get("calle")) for z in __import__("glob").glob(os.path.join(c.DATOS, "calles", "*.json")) if c.lee_json(z).get("miradores")}) for f_ in perfiles.frentes(q)])
    if G.get("k2") != k2:
        G["k2"], G["calles"] = k2, K.formas_de_calle(G["vias"], G["fr"])
        with open(f + ".parte", "wb") as z:
            pickle.dump(G, z, protocol=5)
        os.replace(f + ".parte", f)
    return G


class Mapa:
    """Todo lo que hace falta para dibujar una tesela cualquiera."""
    def __init__(self, s, G, sitio=SITIO):
        self.sitio = sitio
        self.s, self.G = s, dict(G, franja=lambda q: G["tiras"][q])
        self.av = avenida_mano.formas()
        avenida_mano.formas = lambda: self.av                                   # siempre sale lo mismo: una vez basta
        self.rp, self.re = sorted(s["parcelas"]), sorted(s["edificios"])
        self.tp, self.te = STRtree([s["parcelas"][q]["g"] for q in self.rp]), STRtree([s["edificios"][q]["g"] for q in self.re])
        self.tv = STRtree([g for _, g in G["vias"]])
        L = K.lados_manzana()
        self.lados, self.tl = L, STRtree([LineString([q["a"], q["b"]]) for q in L]) if L else None
        self.sello_lado = [repr((q["a"], q["b"], q["n"], q.get("ancho"), q.get("algo"), q.get("tipo"), q.get("muro"), q.get("casa"))) for q in L]
        R = K.retoques()
        self.ret = []
        for w in R.get("calles", ()):
            g = [Polygon(p) for k in ("calzada", "mediana", "quita") for p in w.get(k, ())] + [Polygon(p["poligono"]) for k in ("acera", "acera_junto") for p in w.get(k, ())]
            if w.get("hasta_la_acera"):
                g.append(Polygon(w["hasta_la_acera"]["zona"]))
            if w.get("isleta"):
                g.append(Point(*w["isleta"][:2]).buffer(w["isleta"][2] + 3))
            self.ret.append((unary_union([q.buffer(0) for q in g]) if g else Polygon(), repr(w)))
        import glob
        self.fichas = [(LineString(w["linea"]), repr((w["linea"], [(t.get("de"), t.get("a")) for t in w.get("tramos") or ()]))) for f in sorted(glob.glob(os.path.join(c.DATOS, "fichas", "*.json"))) for w in c.lee_json(f).get("frentes") or ()
                       if w.get("linea") and len(w["linea"]) == 2]
        self.suelo = [(Polygon(w["poligono"]).buffer(0), repr((w["que"], w["poligono"]))) for f in sorted(glob.glob(os.path.join(c.DATOS, "calles", "*.json"))) for w in c.lee_json(f).get("suelo") or () if w.get("poligono") and w["que"] in ("oreja", "aparcamiento")]
        f = os.path.join(c.BAJADO, "limpio", "fincas_tapia.json")
        self.tapia = set(c.lee_json(f)) if os.path.exists(f) else set()

    def cerca(self, C):
        """El catastro de alrededor, para no recorrer el pueblo entero en cada paso."""
        s = self.s
        P = {self.rp[k]: s["parcelas"][self.rp[k]] for k in sorted(self.tp.query(C, predicate="intersects"))}
        E = {self.re[k]: s["edificios"][self.re[k]] for k in sorted(self.te.query(C, predicate="intersects"))}
        con = {q: E.get(q) or s["edificios"][q] for q in P if q in s["edificios"]}                # `in s["edificios"]` dice si la finca tiene casa
        E = {**con, **E}
        return dict(s, parcelas=P, edificios=E, partes={q: s["partes"].get(q, []) for q in E})

    def una(self, i, j):
        f = os.path.join(self.sitio, "%d_%d.pkl" % (i, j))
        C, D = cuadro(i, j, MA), cuadro(i, j, MB)
        G, s = self.G, self.cerca(C)
        v = sorted(self.tv.query(C.buffer(20), predicate="intersects"))
        kA = sello(FUENTE_A, sorted(K.manual().items(), key=str), [(G["vias"][q][0]["id"], sorted(G["vias"][q][0]["tags"].items()), G["vias"][q][0]["id"] in G["privadas"]) for q in v], wkb([G["tiras"][G["vias"][q][0]["id"]] for q in v]),
                   wkb([p["g"] for _, p in sorted(s["parcelas"].items())]), wkb([p["g"] for _, l in sorted(s["partes"].items()) for p in l if p["plantas"] > 0]), wkb([K.corta(G["pub"], C)]),
                   [self.sello_lado[q] for q in sorted(self.tl.query(C, predicate="intersects"))] if self.tl is not None else 0)
        kB = sello(kA, FUENTE_B, [w for g, w in self.ret if g.intersects(D)], [w for g, w in self.fichas if g.buffer(6).intersects(D)], [w for g, w in self.suelo if g.intersects(D)],
                   sorted(q for q in s["parcelas"] if q in self.tapia), [wkb(list(F_["calzada"]) + [g for g, _ in F_["acera"]]) for F_ in G["calles"] if F_["zona"].buffer(8).intersects(D)])
        H = pickle.load(open(f, "rb")) if os.path.exists(f) else {}              # lo escribe este mismo guion
        if H.get("kB") == kB:
            return H["d"], ""
        que = "lo de encima"
        if H.get("a") and os.environ.get("CALLES_CONFIA") == "1":                # cambió el código sin cambiar lo que hace: vale lo automático ya dibujado
            H["kA"] = kA
        if H.get("kA") != kA:
            r, _, _, med, isl, aceras, _ = K.calzadas(s, None, C, hecho=G)
            H = {"kA": kA, "a": ({q: fina(K.corta(g, D)) for q, g in r.items()}, fina(K.corta(med, D)), fina(K.corta(isl, D)), [(fina(K.corta(g, D)), t) for g, t in aceras])}
            que = "entera"
        r, med, isl, aceras = H["a"]
        r, med, isl, aceras = K.medidas(s, D, None, None, dict(r), med, isl, list(aceras), hecho=G)
        E = cuadro(i, j, MC)
        H["kB"], H["d"] = kB, ({q: fina(K.corta(g, E)) for q, g in r.items()}, fina(K.corta(med, E)), fina(K.corta(isl, E)), [(fina(K.corta(g, E)), t) for g, t in aceras])
        with open(f + ".parte", "wb") as z:
            pickle.dump(H, z, protocol=5)
        os.replace(f + ".parte", f)
        return H["d"], que


r2 = lambda v: round(float(v), 2)


def anillos(p):
    p = orient(p, 1.0)
    s = []
    for q in [p.exterior, *p.interiors]:
        l = []
        for a, b in q.coords[:-1]:
            w = [r2(a), r2(b)]
            if not l or w != l[-1]:
                l.append(w)
        while len(l) > 1 and l[0] == l[-1]:
            l.pop()
        if len(l) > 2 or not s:
            s.append(l)
    return s


def json_calzadas(d, i, j):
    return [{"poligono": anillos(p), "firme": f, "nombre": None} for f, g in d[0].items() for p in K.partes(g.intersection(cuadro(i, j))) if p.area > .05]


def zonas_vistas(vias):
    """Lo que barrio-miradas ha visto en las aceras (retoques.json, aceras_vistas): dónde, y qué baldosa y color. Lo de abajo de la lista manda sobre lo de arriba."""
    Z = []
    for w in K.retoques().get("aceras_vistas", ()):
        if w.get("zona"):
            z = Polygon(w["zona"]).buffer(0)
        else:
            l = unary_union([g for v, g in vias if v["id"] == w.get("osm") or (w.get("calle") and v["tags"].get("name") == w["calle"])])
            l = linemerge(l) if l.geom_type == "MultiLineString" else l
            z = []
            for a in getattr(l, "geoms", [l]):
                if a.is_empty:
                    continue
                (x0, y0), (x1, y1) = a.coords[0], a.coords[-1]
                for sg in (1, -1):                                          # 1: a la izquierda de la línea
                    nx, ny = -(y1 - y0) * sg, (x1 - x0) * sg
                    if {"los dos": True, "norte": ny > 0, "sur": ny < 0, "este": nx > 0, "oeste": nx < 0}[w["lado"]]:
                        z.append(a.buffer(w.get("hasta", 8) * sg, single_sided=True))
            z = unary_union(z)
            x, y = w.get("x", (-1e5, 1e5)), w.get("y", (-1e5, 1e5))
            z = z.intersection(box(x[0], y[0], x[1], y[1])) if not z.is_empty else z
        if not z.is_empty:
            Z.append((z, w.get("de", "baldosa"), {k: w[k] for k in ("tipo", "losa", "color", "franjas", "bordillo") if k in w}))
    return Z


def json_aceras(d, i, j, pintadas=(), vistas=()):
    _, med, isl, aceras = d
    C = cuadro(i, j)
    if any(z.intersects(C) for z, _, _ in vistas):
        L = [(g.intersection(C), {"tipo": t}) for g, t in [*aceras, (med, "mediana"), (isl, "isleta")]]
        for z, de, q in vistas:
            if z.intersects(C):
                suya = [k for k, (g, w) in enumerate(L) if w["tipo"].startswith(de)]
                dentro = unary_union([L[k][0].intersection(z) for k in suya] or [Polygon()])
                L = [(g.difference(z), w) if k in suya else (g, w) for k, (g, w) in enumerate(L)] + [(dentro, {"tipo": de, **q})]
        return [{"poligono": anillos(p), **w, **next((q for h, q in pintadas if h.intersection(p).area > .5 * p.area), {})} for g, w in L for p in K.partes(g) if p.area > .08 and not p.buffer(-.03).is_empty]
    return [{"poligono": anillos(p), "tipo": t, **next((q for h, q in pintadas if h.intersection(p).area > .5 * p.area), {})} for g, t in [*aceras, (med, "mediana"), (isl, "isleta")] for p in K.partes(g.intersection(C)) if p.area > .05]


def json_bordillos(d, i, j):
    """Con la calzada a la derecha: el anillo de la calzada, al revés (así queda dentro = derecha)."""
    calz, med, isl, aceras = d
    todo = unary_union(list(calz.values()))
    pega = unary_union([*[g for g, _ in aceras], med, isl]).buffer(.04)
    shapely.prepare(todo)
    q, r = cuadro(i, j), []
    for f, g in calz.items():
        if f == "tierra":
            continue
        for p in K.partes(g):
            p = orient(p, 1.0)
            for a in [p.exterior, *p.interiors]:
                l = LineString(list(a.coords)[::-1]).intersection(pega)
                l = linemerge(l) if l.geom_type == "MultiLineString" else l
                for y in (l.geoms if hasattr(l, "geoms") else [l]):
                    if y.geom_type != "LineString" or y.length <= .4:
                        continue
                    x = y.intersection(q)
                    for l_ in (x.geoms if hasattr(x, "geoms") else [x]):
                        if l_.geom_type != "LineString" or l_.length <= .1:
                            continue
                        # el corte puede dar la vuelta a una línea: se comprueba con un punto a su derecha
                        m, n = l_.interpolate(.5, normalized=True), l_.interpolate(min(l_.length, l_.length * .5 + .05))
                        dx, dy = n.x - m.x, n.y - m.y
                        k = math.hypot(dx, dy) or 1
                        l_ = l_ if todo.contains(Point(m.x + dy / k * .1, m.y - dx / k * .1)) else LineString(list(l_.coords)[::-1])
                        r.append({"linea": [[r2(a_), r2(b_)] for a_, b_ in l_.coords], "alto": .14, "rebajado": []})
    return r


def todas(s, o, caja, teselas, procesos=3):
    t = time.time()
    G = de_punta_a_punta(s, o, caja)
    if procesos > 1 and len(teselas) > 3:
        tx = [min(q[0] for q in teselas), min(q[1] for q in teselas), max(q[0] for q in teselas), max(q[1] for q in teselas)]
        P = [subprocess.Popen([sys.executable, "-I", "-u", os.path.abspath(__file__), str(k), str(procesos), *map(str, tx)], creationflags=0x4000) for k in range(procesos)]
        mal = [p.wait() for p in P]
        assert not any(mal), mal
    M = Mapa(s, G)
    T, hechas = {}, []
    for i, j in teselas:
        T[i, j], que = M.una(i, j)
        que and hechas.append((i, j, que))
    print("calles: %d teselas en %.0f s%s" % (len(T), time.time() - t, ("; sin repartir: %s" % hechas) if hechas else ""), flush=True)
    return T, G


if __name__ == "__main__":
    k, n, tx0, ty0, tx1, ty1 = [int(q) for q in sys.argv[1:7]]
    s, o = K.lee()
    caja = box(tx0 * 250 - MARGEN, ty0 * 250 - MARGEN, (tx1 + 1) * 250 + MARGEN, (ty1 + 1) * 250 + MARGEN)
    M = Mapa(s, de_punta_a_punta(s, o, caja))
    for i, j in sorted(c.teselas(tx0, ty0, tx1, ty1), key=lambda q: abs(q[0]) + abs(q[1] + 1))[k::n]:
        t = time.time()
        _, que = M.una(i, j)
        if que:
            print("  tesela %d,%d: %s, %.1f s" % (i, j, que, time.time() - t), flush=True)
