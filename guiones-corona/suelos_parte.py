# -*- coding: utf-8 -*-
"""De las caras (Catastro y OSM) y de lo que ve la red en la foto, a trozos con un solo uso -> bajado\\limpio\\suelos_trozos.pkl. Lo sigue suelos_remata.py.
Uso: python -I suelos_parte.py [x0 y0 x1 y1]          (sin nada, los 9 x 9 km)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
import json
import pickle
import time
import coronas as Q
from collections import Counter, defaultdict
from rasterio.features import rasterize, shapes
from rasterio.transform import from_origin
from scipy.ndimage import distance_transform_edt, label
from shapely.strtree import STRtree
from suelos_pix import CL
from suelos_rasgos import lee_caras
from suelos_verpix import trozo
# la reserva de las salinas y los arenales: al este de Lo Pagán, sin el puerto ni la fábrica
RESERVA = Polygon([(2560, 1830), (3440, 2790), (3950, 2790), (4260, 1300), (4400, 560), (4180, 560), (4130, 260), (4300, 90), (4260, -20), (4420, -20), (5000, -2400), (5000, -5000), (4100, -4500), (4060, -2100), (2680, 60), (2740, 160), (2700, 700)])
CHARCAS = None
FIJOS = {"pista", "base_aerea", "salina", "playa", "golf", "deportivo", "cementerio", "camping", "parque"}
MENOR = dict(arb=450, cul=700, bar=350, mat=450, inv=250, mal=250, bal=120, pat=220, pin=300, arm=450, exp=350)       # m² que tiene que tener una mancha para contar
ANCHA = dict(bal=3, pin=3, inv=5, mal=5, arb=5, cul=7, bar=5, mat=5, pat=4, arm=5, exp=5)                         # y no deshacerse al comerle este lado (píxeles de 2 m)
CMP = {u: i for i, u in enumerate(CL)}


def media(g):
    """Probabilidades medias dentro de una forma."""
    x0, y0, x1, y1 = g.bounds
    x0, y0, x1, y1 = np.floor(x0 / 2) * 2, np.floor(y0 / 2) * 2, np.ceil(x1 / 2) * 2, np.ceil(y1 / 2) * 2
    p = trozo(x0, y0, x1, y1)
    if p.size == 0:
        return np.zeros(len(CL))
    m = rasterize([(g, 1)], out_shape=p.shape[:2], transform=from_origin(x0, y1, 2, 2), fill=0, dtype="uint8", all_touched=min(g.area, 1e9) < 100) > 0
    return p[m].mean(0) / 255. if m.any() else np.zeros(len(CL))


def trocea(g, no=()):
    """[(clase, polígono)] de una forma: las manchas que ve la red, limpias y con los bordes rectos. `no` = clases que no pueden salir."""
    x0, y0, x1, y1 = g.bounds
    x0, y0, x1, y1 = np.floor(x0 / 2) * 2 - 4, np.floor(y0 / 2) * 2 - 4, np.ceil(x1 / 2) * 2 + 4, np.ceil(y1 / 2) * 2 + 4
    p = trozo(x0, y0, x1, y1).astype(np.float32)
    tr = from_origin(x0, y1, 2, 2)
    m = rasterize([(g, 1)], out_shape=p.shape[:2], transform=tr, fill=0, dtype="uint8") > 0
    for u in no:
        p[..., CMP[u]] = 0
    if m.sum() < 12:
        m = rasterize([(g, 1)], out_shape=p.shape[:2], transform=tr, fill=0, dtype="uint8", all_touched=True) > 0
        if not m.any():
            return [("bar", g)]
        return [(CL[int(p[m].mean(0).argmax())], g)]
    w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.) + 1e-3
    s = np.stack([cv2.GaussianBlur(p[..., i] * m, (0, 0), 2.) / w for i in range(p.shape[2])], -1)
    l = np.where(m, s.argmax(-1) + 1, 0).astype(np.int32)
    tot = p[m].mean(0)
    bien = np.zeros(l.shape, bool)
    for i, u in enumerate(CL):
        a = (l == i + 1)
        if a.sum() * 4 < MENOR[u]:
            continue
        b = cv2.morphologyEx(a.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ANCHA[u], ANCHA[u])))
        k, n = label(b)
        if not n:
            continue
        ar = np.bincount(k.ravel())
        ok = ar * 4 >= MENOR[u]
        if u == "bal":
            ok &= np.bincount(k.ravel(), weights=p[..., i].ravel()) / np.maximum(ar, 1) > 150
        ok[0] = False
        bien |= ok[k]
    if not bien.any():
        return [(CL[int(tot.argmax())], g)]
    l = l * bien
    # lo que queda sin dueño, del más cercano
    ij = distance_transform_edt(~bien, return_distances=False, return_indices=True)
    l = l[ij[0], ij[1]]
    # y otra vuelta: lo que ha crecido como hilo se lo queda el vecino mayor
    us = [int(v) for v in np.unique(l[m])]
    if len(us) == 1:
        return [(CL[us[0] - 1], g)]
    q = [(v, Polygon(h["coordinates"][0], h["coordinates"][1:])) for h, v in shapes(l, transform=tr)]
    G = shapely.coverage_simplify(np.array([a for _, a in q], object), 3.2)
    r = []
    for (v, _), a in zip(q, G):
        for h in partes(shapely.intersection(shapely.make_valid(a), g, grid_size=.05)):
            if h.area > .5:
                r.append((CL[int(v) - 1], h))
    falta = shapely.difference(g, shapely.union_all([h for _, h in r], grid_size=.05), grid_size=.05) if r else g
    for h in partes(falta):
        if h.area > .5:
            r.append((CL[us[0] - 1], h))
    return r


def alto_medio(g):
    """Alto medio de la vegetación de 2009 dentro de una forma."""
    from suelos_pix import vegetacion
    x, y = g.centroid.x, g.centroid.y
    e, n = int(np.floor(x / 1000)), int(np.floor(y / 1000))
    if (e, n) not in _alto:
        _alto.clear()
        _alto[e, n] = vegetacion(e, n)
    X, Y = np.meshgrid(e * 1000 + np.arange(500) * 2 + 1, (n + 1) * 1000 - np.arange(500) * 2 - 1)
    m = shapely.contains_xy(g, X, Y)
    return float(_alto[e, n][m].mean()) if m.any() else 0.


_alto = {}


def destino(ctx, u, g, L):
    """(uso, detalle) de una mancha de clase `u` y forma `g` en su contexto. `L` = lugares: playa (con margen) y casas (árbol de edificios)."""
    a = g.area
    if ctx == "campo":
        if u == "pin":
            if len(L["casas"].query(g, predicate="dwithin", distance=12)):
                return "urbano", "jardin"
            return ("pinar", None) if a > 2500 else ("tierra", "arbolado")
        return {"arb": ("cultivo_arbolado", None), "arm": ("cultivo_arbolado", "malla"), "cul": ("cultivo", None), "bar": ("barbecho", None), "mat": ("matorral", None), "inv": ("invernadero", None),
                "mal": ("invernadero", "malla"), "bal": ("balsa", None), "pat": ("tierra", "corral"), "exp": ("tierra", None)}[u]
    if ctx in ("via", "resto"):
        if ctx == "resto" and a < 30000 and g.distance(mar2()) < 1.5 and g.intersects(L["playa"]):
            return "playa", None
        if u == "mat" and a > 500:
            return "matorral", "cuneta"
        if u in ("pin", "arb") and a > 900 and 2 * a / g.length > 8:
            return ("pinar", "cuneta") if u == "pin" else ("cultivo_arbolado", None) if ctx == "resto" and a > 2500 else ("tierra", "camino")
        if ctx == "resto" and a > 2500 and u in ("cul", "bar", "inv", "mal", "arm", "bal"):
            return destino("campo", u, g, L)
        return "tierra", "camino"
    if ctx == "solar":
        if u == "bar" and a > 2500:
            return "barbecho", None
        if u in ("bar", "mat", "exp"):
            return ("matorral", "solar") if u == "mat" and a > 8000 else ("solar", None)
        if u == "cul" and a < 2500:
            return "solar", None
        if u in ("arb", "arm", "cul") and a > 2500:
            return destino("campo", u, g, L)
        if u in ("inv", "mal") and a > 2500:
            return "invernadero", "malla" if u == "mal" else None
        if u in ("arb", "arm", "pin") and not len(L["casas"].query(g, predicate="dwithin", distance=15)):
            return "solar", "arbolado"
        return ("urbano", "jardin") if u in ("arb", "arm", "pin") else ("urbano", None)
    if ctx == "industrial":
        if u in ("bar", "mat") and a > 600 or u == "exp" and a > 3000:
            return ("matorral", "solar") if u == "mat" and a > 8000 else ("barbecho", None) if u == "bar" and a > 2500 else ("solar", None)
        if u in ("arb", "arm", "cul") and a > 2000:
            return destino("campo", u, g, L)
        return "industrial", None
    if ctx == "monte":
        if u in ("pin", "arb") and a > 300 and alto_medio(g) > 1.:             # pinos de verdad: el láser de 2009 los vio
            return "pinar", None
        if u in ("bar", "pat", "inv", "arm", "mal", "exp"):
            return ("playa", "duna") if g.intersects(L["playa"]) else ("tierra", "arena")
        if u == "bal":
            return "salina", "laguna"
        return "matorral", "saladar"
    if ctx == "mota":                                                      # los caminos entre charcas de la salina
        return ("matorral", "saladar") if u in ("mat", "cul") and a > 700 else ("tierra", "mota")
    raise KeyError(ctx)


def contextos(F, D):
    """uso fijo o contexto de cada cara."""
    global CHARCAS
    n = len(F)
    fijo, ctx = [None] * n, [None] * n
    CHARCAS = unary_union([f for f, d in zip(F, D) if any(z[1] == "salina" for z in d.get("usos") or [])] or [Point(1e6, 1e6)])
    shapely.prepare(CHARCAS)
    for i, d in enumerate(D):
        if d.get("mar"):
            continue
        us = d.get("usos") or []
        cl = d.get("clase")
        for o, u, w in us + [(99, None, None)]:
            if u in FIJOS:
                fijo[i] = (u, w)
            elif u == "balsa":
                p = media(F[i])
                if any(z[1] in ("salina", "marisma", "pinar") for z in us) or w not in ("basin", "reservoir", "wastewater", "pond", "agua") or F[i].centroid.x > 2600:
                    fijo[i] = ("salina", "laguna") if F[i].centroid.x > 2600 else ("balsa", None)
                elif p[CMP["bal"]] + p[CMP["mal"]] + .5 * p[CMP["pin"]] > .3 or F[i].area < 250:
                    fijo[i] = ("balsa", None)
                else:
                    continue
            elif u == "invernadero":
                p = media(F[i])
                if p[CMP["inv"]] + p[CMP["mal"]] + p[CMP["arm"]] > .5:
                    fijo[i] = ("invernadero", "malla" if p[CMP["mal"]] > p[CMP["inv"]] else None)
                else:
                    continue
            elif u == "aparcamiento":
                fijo[i] = ("urbano", "aparcamiento")
            elif u in ("marisma", "matorral", "pinar", "tierra"):
                ctx[i] = "monte" if F[i].centroid.x > 2600 else "campo"
            elif F[i].centroid.x > 2600 and RESERVA.contains(F[i].representative_point()) and u not in ("urbano", "industrial", "aparcamiento"):
                ctx[i] = "monte" if F[i].distance(CHARCAS) > 45 or F[i].area > 40000 else "mota"
            elif cl in ("via", None) and d.get("dentro") and u in (None, "urbano"):
                fijo[i] = ("urbano", None)
            elif cl == "via":
                ctx[i] = "via"
            elif d.get("pueblo") and cl not in ("rustica", "vacia"):
                fijo[i] = ("industrial", None) if any(z[1] == "industrial" for z in us) else ("urbano", None)
            elif u == "industrial":
                ctx[i] = "industrial"
            elif u == "solar" or cl == "vacia":
                ctx[i] = "solar"
            elif u == "urbano" and cl is None:
                fijo[i] = ("urbano", None)
            elif cl == "rustica" or u in ("cultivo_arbolado", "labor", "vertedero", "corral"):
                ctx[i] = "campo"
            elif cl == "urbana":                                          # una casa suelta: el suelo es el de su corral
                ctx[i] = "campo"
            else:
                ctx[i] = "resto"
            break
    return fijo, ctx


def absorbe(tr, menor=45.0, fino=1.6):
    """Las astillas se las queda el vecino con más borde común."""
    F = np.array([g for *_, g in tr], object)
    ar, pe = shapely.area(F), shapely.length(F)
    # cuánto queda al comerle 0,8 m: lo que desaparece es un hilo
    hilo = shapely.is_empty(shapely.buffer(F, -fino / 2))
    libre = np.array([u in ("balsa", "pista", "deportivo") for u, *_ in tr])
    chica = ((ar < menor) & ~(libre & (ar > 12))) | hilo
    T = STRtree(F)
    orden = np.nonzero(chica)[0][np.argsort(ar[chica])]
    jefe, vec = {}, defaultdict(list)
    a, b = T.query(F[orden], predicate="intersects")
    for x, y in zip(a, b):
        if orden[x] != y:
            vec[orden[x]].append(y)
    for _ in range(4):
        for i in orden:
            if i in jefe:
                continue
            v = [y for y in vec[i] if not chica[y] or y in jefe]
            if v:
                l = shapely.length(shapely.intersection(shapely.boundary(F[i]), shapely.boundary(F[v])))
                l = l * np.array([.25 if tr[y][0] in ("balsa", "invernadero", "deportivo", "pista") else 1. for y in v])
                if l.max() > .02:
                    jefe[i] = v[int(l.argmax())]
    r = list(tr)
    for i in orden:
        k, z = i, 0
        while k in jefe and z < 40:
            k, z = jefe[k], z + 1
        if k != i:
            r[i] = (tr[k][0], tr[k][1], tr[i][2])
    return r, len(jefe)


def funde(tr):
    g = defaultdict(list)
    for u, w, f in tr:
        g[(u, w)].append(f)
    k, G = [], []
    for z, l in g.items():
        for p in partes(shapely.union_all(l, grid_size=.05)):
            if p.area > .2:
                k.append(z), G.append(p)
    return k, np.array(G, object)


def cobertura(k, G):
    """Las mismas formas con los vértices de los vecinos puestos: cada nudo está en todos los que lo tocan."""
    F = np.array(list(polygonize(shapely.union_all(shapely.boundary(G), grid_size=.05))), object)
    p = shapely.point_on_surface(F)
    a, b = STRtree(G).query(p, predicate="within")
    de = dict(zip(a, b))
    i = [z for z in range(len(F)) if z in de]
    return [k[de[z]] for z in i], F[i]


if __name__ == "__main__":
    t0 = time.time()
    a = [float(v) for v in sys.argv[1:5]]
    caja = box(*a) if len(a) == 4 else TODO
    F, D = lee_caras()
    ok = shapely.intersects(F, caja.buffer(30))
    F, D = F[ok], [d for d, v in zip(D, ok) if v]
    fijo, ctx = contextos(F, D)
    print(len(F), "caras;", Counter(q for q in ctx if q), "; %.0f s" % (time.time() - t0), flush=True)
    tr = [(q[0], q[1], g) for q, g in zip(fijo, F) if q]
    gr = defaultdict(list)
    for i, q in enumerate(ctx):
        if q:
            gr[(D[i].get("ref") or ("suelta", i if q != "via" else 0), q)].append(F[i])
    pl = unary_union([g for u, w, g in tr if u == "playa"]).buffer(45)
    shapely.prepare(pl)
    import calles as K
    LU = {"playa": pl, "casas": STRtree([q["g"] for q in K.lee(sin_tapias=True)[0]["edificios"].values()])}
    n = 0
    for (ref, q), l in gr.items():
        g = shapely.union_all(l, grid_size=.05)
        for p in partes(g):
            x0, y0, x1, y1 = p.bounds
            tz = [p]
            if x1 - x0 > 900 or y1 - y0 > 900:                            # lo muy largo, por cuadros
                tz = [h for i in range(int(x0 // 800), int(x1 // 800) + 1) for j in range(int(y0 // 800), int(y1 // 800) + 1) for h in partes(shapely.intersection(p, box(i * 800, j * 800, i * 800 + 800, j * 800 + 800), grid_size=.05))]
            for z in tz:
                if z.area < 1:
                    tr.append((*destino(q, "bar", z, LU), z))
                    continue
                for u, h in trocea(z):
                    tr.append((*destino(q, u, h, LU), h))
                n += 1
                if n % 1500 == 0:
                    print("  ", n, "%.0f s" % (time.time() - t0), flush=True)
    print(n, "formas miradas ->", len(tr), "trozos; %.0f s" % (time.time() - t0), flush=True)
    tr, m = absorbe(tr)
    k, G = funde(tr)
    print("astillas", m, "| fundido", len(G), "; %.0f s" % (time.time() - t0), flush=True)
    f = os.path.join(c.BAJADO, "limpio", "suelos_trozos%s.pkl" % ("" if len(a) != 4 else "_prueba"))
    with open(f + ".parte", "wb") as h:
        pickle.dump({"k": k, "g": shapely.to_wkb(G), "caja": caja.bounds}, h, protocol=5)
    os.replace(f + ".parte", f)
    print("guardado", f, "%.0f s; ahora, suelos_remata.py" % (time.time() - t0))
