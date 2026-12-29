# -*- coding: utf-8 -*-
"""Busca fallos del mapa que se notan al conducir. Usa lo que ha hecho haz_suelo.py. Escribe <sale>\\fallos.json y un resumen.

    python -I mira_mapa.py [--datos …] [--sale …]

    sin_calzada   el eje de una calle de red.json se sale de la calzada (o pasa a menos de 90 cm del borde): de dónde a dónde
    estrecha      calzada de menos de 2,6 m en una calle para coches
    casa_encima   trozos de casa sobre la calzada
    tapia_encima  metros de tapia (haz_frentes.py) sobre la calzada
    raya_fuera    pintura del suelo que cae fuera de la calzada
    carril        entre un eje pintado y el bordillo quedan menos de 2,3 m: el bordillo está dentro del carril
    salto         el suelo de la calle cambia de pendiente de golpe, o la pendiente pasa del 20 %
"""
import argparse
import json
import os
import re
import sys

import numpy as np
import shapely

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import haz_suelo as H

sys.stdout.reconfigure(encoding="utf-8")
p = argparse.ArgumentParser()
p.add_argument("--datos", default=os.path.join(H.CASA, "datos"))
p.add_argument("--sale", default=H.AQUI)
o = p.parse_args()
P, m = H.Pisa(o.sale), H.Mapa(o.datos)
hay = set(m.teselas)
red = json.load(open(os.path.join(o.datos, "red.json"), encoding="utf-8"))
no = re.compile("foot|steps|path|pedestrian|cycleway|construction|proposed|track|motorway|trunk")
F = dict(sin_calzada=[], estrecha=[], casa_encima=[], tapia_encima=[], raya_fuera=[], carril=[], salto=[])
metros = 0
calle = H.une([g for t in m.teselas for g in [H.une([H.poligono(q["poligono"]) for q in m.capa("calzadas", t)])]])
shapely.prepare(calle)
orilla = calle.boundary
shapely.prepare(orilla)


def rachas(malo, s, xy, valor):
    """Trozos seguidos donde algo va mal: metro de principio y de fin, punto del medio y el peor valor."""
    i = 0
    while i < len(malo):
        if malo[i]:
            j = i
            while j + 1 < len(malo) and malo[j + 1]:
                j += 1
            k = (i + j) // 2
            yield float(s[i]), float(s[j]), xy[k], float(np.nanmax(valor[i:j + 1]))
            i = j
        i += 1


for n, t in enumerate(red["tramos"]):
    if no.search(t["tipo"]):
        continue
    L = np.array(t["linea"], float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]
    if d[-1] < 2:
        continue
    s = np.arange(0, d[-1], 1.0)
    x, y = np.interp(s, d, L[:, 0]), np.interp(s, d, L[:, 1])
    ok = np.array([(int(a), int(b)) in hay for a, b in zip(np.floor(x / 250), np.floor(y / 250))])
    if not ok.any():
        continue
    metros += int(ok.sum())
    xy = np.c_[x, y]
    quien = dict(tramo=n, nombre=t.get("nombre", ""), tipo=t["tipo"], osm=t.get("osm"))
    dentro = shapely.contains_xy(calle, x, y)
    lejos = shapely.distance(orilla, shapely.points(xy))
    b = np.where(dentro, -lejos, lejos)
    for a, c, q, v in rachas(ok & (b > -.9), s, xy, b):
        if c - a >= 1 or v > 0:
            F["sin_calzada"].append(dict(quien, x=round(float(q[0]), 1), y=round(float(q[1]), 1), metros=round(c - a + 1, 1), fuera=round(v, 2)))
    for a, c, q, v in rachas(ok & (b <= -.9) & (b > -1.3), s, xy, b):
        if c - a >= 3:
            F["estrecha"].append(dict(quien, x=round(float(q[0]), 1), y=round(float(q[1]), 1), metros=round(c - a + 1, 1), ancho=round(-2 * v, 2)))
    z = P.terreno(x, y)
    if len(z) > 8:
        g = np.gradient(z)
        c2 = np.zeros(len(z))
        c2[3:-3] = np.abs(z[6:] - 2 * z[3:-3] + z[:-6]) / 9        # 1/m: el inverso del radio de la joroba
        bien = np.convolve(~ok, np.ones(7), "same") < .5             # cerca del fin del mapa no hay con qué comparar
        for a, c, q, v in rachas(bien & ((c2 > .035) | (np.abs(g) > .20)), s, xy, np.maximum(c2, np.abs(g) * .1)):
            F["salto"].append(dict(quien, x=round(float(q[0]), 1), y=round(float(q[1]), 1), metros=round(c - a + 1, 1), radio=round(1 / max(float(c2[int(a):int(c) + 1].max()), 1e-6), 1), pendiente=round(float(np.abs(g[int(a):int(c) + 1]).max()) * 100, 1)))
for t in m.teselas:
    for e in m.capa("edificios", t):
        g = H.une([H.poligono(q["poligono"]) for q in e.get("partes", []) if (q.get("alto") or 3) > 1.2], .01)
        if g.is_empty or not calle.intersects(g):
            continue
        i = calle.intersection(g)
        if i.area > .3:
            q = i.representative_point()
            F["casa_encima"].append(dict(id=e.get("id"), x=round(q.x, 1), y=round(q.y, 1), m2=round(i.area, 1), entra=round(float(max(shapely.distance(orilla, shapely.points(shapely.get_coordinates(i))))), 2)))
    f = os.path.join(o.sale, "frentes", "%d_%d.json" % t)
    for q in json.load(open(f, encoding="utf-8")).get("frentes", ()) if os.path.exists(f) else ():
        g = shapely.LineString(q["linea"]).intersection(calle)
        if g.length > .4:
            hondo = float(max(shapely.distance(orilla, shapely.points(shapely.get_coordinates(shapely.segmentize(g, .5))))))
            if hondo > .12:
                p = g.representative_point()
                F["tapia_encima"].append(dict(id=q.get("finca") or q.get("id"), x=round(p.x, 1), y=round(p.y, 1), metros=round(g.length, 1), entra=round(hondo, 2)))
    for q in m.capa("marcas", t):
        L = [shapely.LineString(q["linea"])] if q.get("linea") and len(q["linea"]) > 1 else [shapely.Polygon(q["poligono"][0]).boundary] if q.get("poligono") else []
        for g in L:
            s = np.arange(0, g.length, 1.0)
            if not len(s):
                continue
            p = shapely.line_interpolate_point(g, s)
            xy = shapely.get_coordinates(p)
            aqui = np.array([(int(a), int(b)) in hay for a, b in zip(np.floor(xy[:, 0] / 250), np.floor(xy[:, 1] / 250))])
            b = np.where(shapely.contains_xy(calle, xy[:, 0], xy[:, 1]), -1, 1) * shapely.distance(orilla, p)
            for a, c, k, v in rachas(aqui & (b > .25), s, xy, b):
                if c - a >= 1:
                    F["raya_fuera"].append(dict(que=q["tipo"], x=round(float(k[0]), 1), y=round(float(k[1]), 1), metros=round(c - a + 1, 1), fuera=round(v, 2)))
            if q["tipo"] in ("eje", "carril"):
                for a, c, k, v in rachas(aqui & (b <= .25) & (b > -2.3), s, xy, b):
                    if c - a >= 3:
                        F["carril"].append(dict(que=q["tipo"], x=round(float(k[0]), 1), y=round(float(k[1]), 1), metros=round(c - a + 1, 1), queda=round(-v, 2)))
F["casa_encima"].sort(key=lambda q: -q["m2"])
for k in ("tapia_encima", "raya_fuera", "carril"):
    F[k].sort(key=lambda q: -q["metros"])
F["sin_calzada"].sort(key=lambda q: -q["metros"])
F["salto"].sort(key=lambda q: q["radio"])
json.dump(F, open(os.path.join(o.sale, "fallos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("teselas %d, %.1f km de calles para coches" % (len(hay), metros / 1000))
print("sin calzada: %d sitios, %.0f m (%.1f %%)" % (len(F["sin_calzada"]), sum(q["metros"] for q in F["sin_calzada"]), 100 * sum(q["metros"] for q in F["sin_calzada"]) / max(metros, 1)))
print("estrechas: %d sitios, %.0f m" % (len(F["estrecha"]), sum(q["metros"] for q in F["estrecha"])))
print("casas encima de la calzada: %d, %.0f m2" % (len(F["casa_encima"]), sum(q["m2"] for q in F["casa_encima"])))
print("tapias encima de la calzada: %d, %.0f m" % (len(F["tapia_encima"]), sum(q["metros"] for q in F["tapia_encima"])))
print("pintura fuera de la calzada: %d sitios, %.0f m" % (len(F["raya_fuera"]), sum(q["metros"] for q in F["raya_fuera"])))
print("carriles con el bordillo dentro: %d sitios, %.0f m" % (len(F["carril"]), sum(q["metros"] for q in F["carril"])))
print("saltos del suelo: %d" % len(F["salto"]))
for k in F:
    print(k, "→", "; ".join(" ".join("%s=%s" % (a, b) for a, b in q.items() if a not in ("tipo", "osm", "tramo")) for q in F[k][:6]))
