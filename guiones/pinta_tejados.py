# -*- coding: utf-8 -*-
"""Los tejados medidos encima de la foto: cumbreras en rojo, flecha cuesta abajo, alero y cumbrera en metros. Uso: python -I pinta_tejados.py x0 y0 x1 y1 px salida.jpg"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c, calles as K, numpy as np, cv2
cv2.setNumThreads(4)
from recorte import orto
from shapely.geometry import box, LineString, Polygon
x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]; px = int(sys.argv[5])
s, _ = K.lee(); H = c.lee_json(os.path.join(c.BAJADO, "limpio", "alturas.json"))
im = cv2.cvtColor(np.array(orto(x0, y0, x1, y1, px)), cv2.COLOR_RGB2BGR); k = px / (x1 - x0)
pt = lambda a: np.round(np.stack([(np.asarray(a)[:, 0] - x0) * k, (y1 - np.asarray(a)[:, 1]) * k], 1)).astype(np.int32)
caja = box(x0, y0, x1, y1)
COL = {"plano": (255, 200, 0), "un_agua": (0, 200, 255), "dos_aguas": (0, 0, 255), "cuatro_aguas": (255, 0, 255), None: (160, 160, 160)}
for ref, e in s["edificios"].items():
    if not e["g"].intersects(caja): continue
    for p in s["partes"].get(ref, []):
        if p["plantas"] <= 0: continue
        h0 = H.get(p["id"], {})
        for g, h in [(Polygon(q["poligono"]), q) for q in h0["piezas"]] if h0.get("piezas") else [(g, h0) for g in K.partes(p["g"])]:
            t = h.get("tejado")
            cv2.polylines(im, [pt(np.asarray(g.exterior.coords)[:, :2])], True, COL[t], 1, cv2.LINE_AA)
            if g.area < 14: continue
            q = g.representative_point(); a = pt([(q.x, q.y)])[0]
            if t in ("dos_aguas", "cuatro_aguas"):
                (a1, b1, c1), (a2, b2, c2) = h["planos"][:2]
                n = np.array([a1 - a2, b1 - b2]); L = np.hypot(*n); n = n / L; o = n * (c2 - c1) / L; d = np.array([-n[1], n[0]])
                l = LineString([o - d * 3000, o + d * 3000]).intersection(g)
                for z in getattr(l, "geoms", [l]):
                    if z.geom_type == "LineString" and not z.is_empty: cv2.line(im, *[tuple(int(v) for v in w) for w in pt([z.coords[0], z.coords[-1]])], (0, 0, 255), 2, cv2.LINE_AA)
            if t == "un_agua":
                v = np.array(h["planos"][0][:2]); v = -v / np.hypot(*v); b = pt([(q.x + v[0] * 2.5, q.y + v[1] * 2.5)])[0]; cv2.arrowedLine(im, tuple(int(z) for z in a), tuple(int(z) for z in b), (0, 220, 255), 2, cv2.LINE_AA, tipLength=.35)
            tx = "%.1f" % h["alero"] + ("/%.1f" % h["cumbrera"] if h.get("cumbrera") else "") if t else "-"
            for g_, w in (((0, 0, 0), 3), ((255, 255, 255), 1)): cv2.putText(im, tx, (int(a[0]) - 18, int(a[1]) + 4), 0, .38, g_, w, cv2.LINE_AA)
cv2.imencode(".jpg", im, [1, 90])[1].tofile(sys.argv[6])
