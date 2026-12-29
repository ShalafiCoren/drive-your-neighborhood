# -*- coding: utf-8 -*-
"""Un trozo de foto con lo escrito encima, con números. Uso: python -I suelos_ver.py SALIDA x0 y0 x1 y1 [metros por píxel] [--limpia] [--num]
--limpia = solo la foto; --num = pone el número de trozo (los de suelos_final.pkl)"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
import pickle

# colores que se ven sobre la foto
COLV = {"cultivo_arbolado": (0, 255, 0), "cultivo": (170, 255, 90), "barbecho": (255, 170, 60), "invernadero": (0, 230, 255), "matorral": (255, 255, 0), "tierra": (255, 120, 180), "urbano": (255, 40, 40), "solar": (255, 90, 0),
        "industrial": (180, 120, 255), "balsa": (40, 80, 255), "pinar": (0, 150, 90), "parque": (0, 255, 170), "salina": (255, 150, 220)}

if __name__ == "__main__":
    a = [v for v in sys.argv[1:] if not v.startswith("--")]
    x0, y0, x1, y1 = [float(v) for v in a[1:5]]
    k = float(a[5]) if len(a) > 5 else (x1 - x0) / 1400
    im = foto1(x0, y0, x1, y1, k)
    if "--limpia" not in sys.argv:
        q = pickle.load(open(os.path.join(c.BAJADO, "limpio", "suelos_final_prueba.pkl" if "--prueba" in sys.argv else "suelos_final.pkl"), "rb"))
        G = shapely.from_wkb(q["g"])
        t = box(x0, y0, x1, y1)
        for i in np.nonzero(shapely.intersects(G, t))[0]:
            u = q["k"][i][0]
            for p in partes(G[i].buffer(-k * 1.2)):
                lineas(im, p, x0, y1, k, COLV.get(u, COLOR.get(u, (255, 0, 0))), 2)
        for i in np.nonzero(shapely.intersects(G, t))[0]:
            g = G[i].intersection(t)
            if g.area < (22 * k) ** 2:
                continue
            p = g.representative_point()
            s = {"cultivo_arbolado": "arb", "cultivo": "cul", "barbecho": "bar", "invernadero": "inv", "matorral": "mat", "tierra": "tie", "solar": "sol", "urbano": "urb", "industrial": "ind", "parque": "par", "balsa": "bal",
                 "deportivo": "dep", "salina": "sal", "playa": "pla", "pinar": "pin"}.get(q["k"][i][0], q["k"][i][0][:4])
            if "--num" in sys.argv:
                s += str(i)
            o = (int((p.x - x0) / k) - 12, int((y1 - p.y) / k) + 4)
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1)):
                cv2.putText(im, s, (o[0] + dx, o[1] + dy), 0, .4, (0, 0, 0), 1, cv2.LINE_AA)
            cv2.putText(im, s, o, 0, .4, (255, 255, 255), 1, cv2.LINE_AA)
    # rejilla cada 100 m
    for x in range(int(np.ceil(x0 / 100)) * 100, int(x1), 100):
        cv2.putText(im, str(x), (int((x - x0) / k) - 10, 10), 0, .33, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.line(im, (int((x - x0) / k), 13), (int((x - x0) / k), 20), (0, 255, 255), 1)
    for y in range(int(np.ceil(y0 / 100)) * 100, int(y1), 100):
        cv2.putText(im, str(y), (2, int((y1 - y) / k) + 3), 0, .33, (0, 255, 255), 1, cv2.LINE_AA)
    print(guarda_img(a[0] + ".jpg", im, 88), im.shape)
