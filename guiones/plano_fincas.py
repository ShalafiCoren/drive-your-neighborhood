# -*- coding: utf-8 -*-
"""Plano de un cuadro con la foto y encima: finca del Catastro (amarillo), finca corregida (magenta), líneas de las fichas (cian) y calzada (azul).
Uso: python -I plano_fincas.py x0 y0 x1 y1 px_por_m salida.jpg"""
import glob
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import cv2
import numpy as np
from shapely.geometry import box
from tiras import Foto

if __name__ == "__main__":
    x0, y0, x1, y1, k = [float(v) for v in sys.argv[1:6]]
    X, Y = np.meshgrid(np.arange(x0, x1, 1 / k), np.arange(y1, y0, -1 / k))
    im = cv2.convertScaleAbs(Foto().color(X, Y), alpha=1.2)
    px = lambda p: [int((p[0] - x0) * k), int((y1 - p[1]) * k)]
    caja = box(x0, y0, x1, y1)
    for sin, col in ((True, (0, 235, 255)), (False, (255, 60, 255))):
        for p in K.lee(sin_tapias=sin)[0]["parcelas"].values():
            if p["g"].intersects(caja) and not K.es_via(p["ref"]):
                for g in K.partes(p["g"]):
                    cv2.polylines(im, [np.array([px(q) for q in g.exterior.coords])], True, col, 1, cv2.LINE_AA)
    for i in range(int(x0 // 250), int(x1 // 250) + 1):
        for j in range(int(y0 // 250), int(y1 // 250) + 1):
            f = os.path.join(c.DATOS, "calzadas", c.nombre(i, j) + ".json")
            for q in c.lee_json(f) if os.path.exists(f) else ():
                for a in q["poligono"]:
                    cv2.polylines(im, [np.array([px(v) for v in a])], True, (255, 90, 40), 1, cv2.LINE_AA)
    for f in glob.glob(os.path.join(c.DATOS, "fichas", "*.json")):
        for w in c.lee_json(f).get("frentes") or ():
            if w.get("linea"):
                cv2.line(im, px(w["linea"][0]), px(w["linea"][1]), (255, 255, 0), 2 if w.get("corrida") else 1, cv2.LINE_AA)
    for v in range(int(np.ceil(x0 / 10) * 10), int(x1), 10):
        cv2.putText(im, str(v), (int((v - x0) * k), 12), 0, .4, (255, 255, 255), 1, cv2.LINE_AA)
    for v in range(int(np.ceil(y0 / 10) * 10), int(y1), 10):
        cv2.putText(im, str(v), (2, int((y1 - v) * k)), 0, .4, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imencode(".jpg", im, [1, 90])[1].tofile(sys.argv[6])
    print(im.shape)
