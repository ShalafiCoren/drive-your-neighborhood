# -*- coding: utf-8 -*-
"""Dos calles y unas casas inventadas, para probar la cadena sin esperar al mapa."""
import json, os
import numpy as np
from shapely.geometry import box, mapping, Polygon
from shapely.ops import unary_union
import shapely
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")
r = np.random.default_rng(4)
def guarda(capa, t, j):
    os.makedirs(os.path.join(D, capa), exist_ok=True); json.dump(j, open(os.path.join(D, capa, "%d_%d.json" % t), "w"))
an = lambda g: [[list(map(float, p)) for p in np.round(np.array(shapely.orient_polygons(g).exterior.coords)[:-1], 2)]] + [[list(map(float, p)) for p in np.round(np.array(q.coords)[:-1], 2)] for q in shapely.orient_polygons(g).interiors]
for t in ((0, -1), (0, 0), (0, -2), (1, -1), (-1, -1)):
    x0, y0 = t[0] * 250, t[1] * 250; C = box(x0, y0, x0 + 250, y0 + 250)
    ejes = [box(x - 3.6, y0 - 20, x + 3.6, y0 + 270) for x in (x0 + 40, x0 + 125, x0 + 210)] + [box(x0 - 20, y - 3.4, x0 + 270, y + 3.4) for y in (y0 + 60, y0 + 190)]
    cal = unary_union(ejes).buffer(3).buffer(-3); ace = cal.buffer(1.8, join_style="round").difference(cal)
    guarda("calzadas", t, [dict(poligono=an(p), firme="asfalto", nombre="Calle") for p in shapely.get_parts(cal.intersection(C))]); guarda("aceras", t, [dict(poligono=an(p), tipo="baldosa") for p in shapely.get_parts(ace.intersection(C))])
    libre = C.difference(cal.buffer(1.8)); ed, ta = [], []
    for m in shapely.get_parts(libre):
        a, b, c, d = m.bounds; x = a
        while x < c - 4:
            w = min(float(r.uniform(6, 11)), c - x)
            for (y1, y2, s) in ((b, b + float(r.uniform(9, 14)), 0), (d - float(r.uniform(9, 14)), d, 1)):
                g = box(x, y1, x + w, y2).intersection(m)
                if g.area < 25 or g.geom_type != "Polygon": continue
                p = an(g); n = int(r.choice([1, 1, 2, 2, 3])); F = []
                for k in range(len(p[0])):
                    q0, q1 = np.array(p[0][k]), np.array(p[0][(k + 1) % len(p[0])]); e = (q1 - q0) / max(np.hypot(*(q1 - q0)), 1e-6)
                    F.append(dict(parte=0, lado=k, tipo="medianera" if abs(e[1]) > .9 and x > a + .1 and x + w < c - .1 else "calle" if (abs(q0[1] - (y1 if not s else y2)) < .1 and abs(e[0]) > .9) or x <= a + .1 or x + w >= c - .1 else "patio"))
                ed.append(dict(id="%d_%d_%d_%d" % (*t, len(ed), n), uso="vivienda", ano=1985, suelo=0, partes=[dict(poligono=p, plantas=n, alto=round(3.05 * n + float(r.uniform(0, .4)), 2), cumbrera=None, tejado="plano")], color_pared=None, color_techo=None, fachadas=F))
            x += w
    guarda("edificios", t, ed)
print("ya")
