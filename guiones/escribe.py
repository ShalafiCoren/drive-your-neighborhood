# -*- coding: utf-8 -*-
"""Monta las teselas del contrato (datos\\<capa>\\<tx>_<ty>.json). Uso: python -I escribe.py tx0 ty0 tx1 ty1 [capas,separadas,por,comas]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math
import comun as c
import calles as K
import calles_teselas as KT
import casas
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union, linemerge
from shapely.strtree import STRtree

tx0, ty0, tx1, ty1 = [int(v) for v in sys.argv[1:5]]
CAPAS = sys.argv[5].split(",") if len(sys.argv) > 5 else ["calzadas", "aceras", "bordillos", "edificios", "red", "terreno", "orto"]
MARGEN = 60
caja = box(tx0 * 250 - MARGEN, ty0 * 250 - MARGEN, (tx1 + 1) * 250 + MARGEN, (ty1 + 1) * 250 + MARGEN)
teselas = c.teselas(tx0, ty0, tx1, ty1)
if "--solo-nuevas" in sys.argv:                       # se calcula todo junto, para que las costuras casen, y se escribe solo lo que llega al mar
    teselas = [t for t in teselas if t not in c.VIEJAS]
r2 = lambda v: round(float(v), 2)


def cuadro(i, j):
    return box(i * 250, j * 250, i * 250 + 250, j * 250 + 250)


def pon(capa, i, j, d):
    c.guarda_json(os.path.join(c.DATOS, capa, c.nombre(i, j) + ".json"), d, separators=(",", ":"))


s, o = K.lee()
T_, G_ = KT.todas(s, o, caja, sorted(c.teselas(tx0, ty0, tx1, ty1)))         # cada tesela, con 6 m de más por cada lado; solo se rehacen las que cambian
fr = G_["fr"]
suma = {}
for (i, j), (r, med, isl, aceras) in T_.items():
    for g, t in [*((g, f) for f, g in r.items()), *aceras, (med, "mediana"), (isl, "isleta")]:
        suma[t] = suma.get(t, 0) + g.intersection(cuadro(i, j)).area
print("metros cuadrados:", {k: round(v) for k, v in suma.items()}, flush=True)

if "calzadas" in CAPAS:
    for i, j in teselas:
        pon("calzadas", i, j, KT.json_calzadas(T_[i, j], i, j))
if "aceras" in CAPAS:
    PINTADAS = [(Polygon(p).buffer(.1), {"pintura": w["pintura"]}) for w in K.retoques().get("calles", ()) if w.get("pintura") for p in w.get("mediana", ())]
    VISTAS = KT.zonas_vistas(G_["vias"])
    for i, j in teselas:
        pon("aceras", i, j, KT.json_aceras(T_[i, j], i, j, PINTADAS, VISTAS))
if "bordillos" in CAPAS:
    for i, j in teselas:
        pon("bordillos", i, j, KT.json_bordillos(T_[i, j], i, j))

if "edificios" in CAPAS:
    HL = {}                                              # lo medido con el láser (tejados.py), por trozo de casa
    fh = os.path.join(c.BAJADO, "limpio", "alturas.json")
    if os.path.exists(fh):
        HL = c.lee_json(fh)
        # el alto se cuenta desde el suelo de alrededor de la casa, no desde el de su centro: debajo de un edificio grande el terreno del láser tiene bultos
        from terreno import Terreno
        Z_, n_ = Terreno(), 0
        for ref in s["partes"]:
            for p in s["partes"][ref]:
                h = HL.get(p["id"])
                gs = K.partes(p["g"]) if h and h.get("alero") and p["g"].intersects(caja) else []
                if not gs:
                    continue
                q = max(gs, key=lambda v: v.area)
                b = np.asarray(q.segmentize(1.5).buffer(.8).exterior.coords)[:, :2]
                m = q.centroid
                dz = float(Z_(np.array([m.x]), np.array([m.y]))[0]) - float(np.median(Z_(b[:, 0], b[:, 1])))
                if abs(dz) > .2:
                    n_ += 1
                    for w in [h, *(h.get("piezas") or ())]:
                        for k_ in ("alero", "cumbrera"):
                            if w.get(k_):
                                w[k_] = round(w[k_] + dz, 2)
        print("altos corregidos por el bulto del terreno:", n_, flush=True)
        for id_, h in c.lee_json(os.path.join(c.CASA, "guiones", "alturas_mano.json")).items():
            if isinstance(h, dict):
                HL[id_] = dict(HL.get(id_, {}), **h)
    # solo el borde de la calle con lo que no lo es: las rayas entre teselas no cuentan
    calle_ = unary_union([K.corta(unary_union([*r_.values(), *[g for g, _ in a_], m_, l_]), KT.cuadro(i, j, .02)) for (i, j), (r_, m_, l_, a_) in T_.items()])
    cuenta = casas.monta(s, HL, calle_, caja, set(teselas))
    for i, j in teselas:
        pon("edificios", i, j, cuenta.get((i, j), []))
    print("edificios", sum(len(v) for v in cuenta.values()), flush=True)

if "red" in CAPAS:
    R = K.red(K.vias_coche(o, box(*[v for v in (c.R3[0] - c.E0, c.R3[1] - c.N0, c.R3[2] - c.E0, c.R3[3] - c.N0)])))
    R = K.red_centrada(R, fr)
    # vías de OpenStreetMap que no están en la calle de verdad (retoques.json, sin_via): fuera de la red
    quita = [Point(*q) for q in K.retoques().get("sin_via", ())]
    antes = len(R["tramos"])
    R["tramos"] = [w for w in R["tramos"] if not any(LineString(w["linea"]).distance(q) < 1.5 for q in quita)]
    print("vías quitadas a mano:", antes - len(R["tramos"]))
    c.guarda_json(os.path.join(c.DATOS, "red.json"), R, separators=(",", ":"))
    print("red", len(R["nodos"]), "nudos", len(R["tramos"]), "tramos", flush=True)

if "terreno" in CAPAS:
    import subprocess
    subprocess.run([sys.executable, "-I", os.path.join(c.CASA, "guiones", "terreno.py"), *sys.argv[1:5], *(["--solo-nuevas"] if "--solo-nuevas" in sys.argv else [])], check=True, creationflags=0x4000)
if "orto" in CAPAS:
    from tiras import Foto
    from PIL import Image
    foto = Foto()                                        # el suelo de la foto cae en su sitio: medido con 156 piscinas
    for i, j in teselas:
        q = (np.arange(2048) + .5) * 250 / 2048
        X, Y = np.meshgrid(i * 250 + q, j * 250 + 250 - q)
        a = foto.color(X, Y)
        if a.any():
            r = os.path.join(c.DATOS, "orto", c.nombre(i, j) + ".jpg")
            os.makedirs(os.path.dirname(r), exist_ok=True)
            Image.fromarray(a[..., ::-1]).save(r + ".parte", "JPEG", quality=90)
            os.replace(r + ".parte", r)

c.guarda_json(os.path.join(c.DATOS, "origen.json"), {"epsg": c.EPSG, "x0": c.E0, "y0": c.N0})
ind = {}
for capa in ("calzadas", "aceras", "bordillos", "edificios", "parcelas", "tapias", "arboles", "marcas", "mobiliario", "lugares", "agua", "terreno", "orto"):
    d = os.path.join(c.DATOS, capa)
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not f.endswith(".parte"):
            ind.setdefault(f.split(".")[0], []).append(capa)
CENTRO = (0.5, -0.5)          # el centro de los anillos, redondeado a la rejilla: no señala ningún sitio
teselas_i = {}
for k, v in sorted(ind.items()):
    i, j = [int(q) for q in k.split("_")]
    d = math.hypot(i + .5 - CENTRO[0], j + .5 - CENTRO[1]) * 250
    teselas_i[k] = {"capas": v, "anillo": 1 if d <= 400 else 2 if d <= 1300 else 3}
c.guarda_json(os.path.join(c.DATOS, "indice.json"), {"lado": 250, "teselas": teselas_i}, separators=(",", ":"))
print("índice", len(teselas_i), "teselas")
