# -*- coding: utf-8 -*-
"""Una hoja con varios sitios: la foto, la calzada que hay en datos\\ (azul), los ejes de OSM (rojo, con su número) y las parcelas (amarillo).
Uso: python -I sitios.py salida.jpg radio px columnas x,y x,y ..."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c, numpy as np, cv2
cv2.setNumThreads(4)
import calles as K
from recorte import orto
from shapely.geometry import box, LineString

sal, R, px, col = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
s, o = K.lee()
r = []
for q in sys.argv[5:]:
    x, y = [float(v) for v in q.split(",")]
    k = px / (2 * R)
    im = cv2.cvtColor(np.array(orto(x - R, y - R, x + R, y + R, px)), cv2.COLOR_RGB2BGR)
    pt = lambda p: np.round(np.stack([(np.asarray(p)[:, 0] - x + R) * k, (y + R - np.asarray(p)[:, 1]) * k], 1)).astype(np.int32)
    caja = box(x - R, y - R, x + R, y + R)
    for p in s["parcelas"].values():
        if p["g"].intersects(caja):
            for z in K.partes(p["g"]):
                cv2.polylines(im, [pt(np.asarray(z.exterior.coords)[:, :2])], True, (0, 210, 255), 1, cv2.LINE_AA)
    for i in range(int((x - R) // 250), int((x + R) // 250) + 1):
        for j in range(int((y - R) // 250), int((y + R) // 250) + 1):
            f = os.path.join(c.DATOS, "calzadas", c.nombre(i, j) + ".json")
            for z in c.lee_json(f) if os.path.exists(f) else []:
                capa = im.copy()
                cv2.fillPoly(capa, [pt(a) for a in z["poligono"]], (255, 60, 40))
                im = cv2.addWeighted(capa, .28, im, .72, 0)
    for v in o["vias"].values():
        if "highway" in v["tags"] and LineString(v["xy"]).intersects(caja):
            cv2.polylines(im, [pt(v["xy"])], False, (0, 0, 255), 2, cv2.LINE_AA)
            g = LineString(v["xy"]).intersection(caja).representative_point()
            a = pt([(g.x, g.y)])[0]
            for g_, w in (((0, 0, 0), 3), ((255, 255, 255), 1)):
                cv2.putText(im, "%s %s" % (v["id"], v["tags"]["highway"][:7]), (max(0, a[0] - 60), a[1]), 0, .42, g_, w, cv2.LINE_AA)
    for g_, w in (((0, 0, 0), 4), ((0, 255, 255), 1)):
        cv2.putText(im, q, (6, 20), 0, .6, g_, w, cv2.LINE_AA)
    r.append(im)
while len(r) % col:
    r.append(np.zeros_like(r[0]))
cv2.imencode(".jpg", np.vstack([np.hstack(r[k:k + col]) for k in range(0, len(r), col)]), [1, 88])[1].tofile(sal)
