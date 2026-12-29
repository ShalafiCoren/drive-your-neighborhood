# -*- coding: utf-8 -*-
"""Baja la foto aérea del IGN (PNOA máxima actualidad) en cuadrados alineados de una rejilla que cubre el rectángulo entero.

Uso: python -I baja_orto.py E0 N0 E1 N1 lado_m pixeles carpeta
     python -I baja_orto.py 692000 4187000 694000 4189000 500 4096 pnoa500
Con un octavo dato `png`, sin la compresión del JPEG (el color no sale a cuadros de 2 m): unos 30 MB por cuadro.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import random
import comun as c

e0, n0, e1, n1, lado, px = [int(v) for v in sys.argv[1:7]]
carpeta = os.path.join(c.BAJADO, sys.argv[7])
png = len(sys.argv) > 8 and sys.argv[8] == "png"
cuadros = [(e, n) for e in range(e0, e1, lado) for n in range(n0, n1, lado)]
random.seed(4)
random.shuffle(cuadros)                     # sin orden: el servidor ve una zona entera, no un sitio primero
falta = 0
for k, (e, n) in enumerate(cuadros):
    u = ("https://www.ign.es/wms-inspire/pnoa-ma?service=WMS&version=1.3.0&request=GetMap&layers=OI.OrthoimageCoverage&styles=&crs=EPSG:%d"
         "&bbox=%d,%d,%d,%d&width=%d&height=%d&format=image/%s" % (c.EPSG, e, n, e + lado, n + lado, px, px, "png" if png else "jpeg"))
    d = c.baja(u, os.path.join(carpeta, "%d_%d.%s" % (e, n, "png" if png else "jpg")), pausa=1.5, minimo=3000, vale=lambda b: b[:2] == (b"\x89P" if png else b"\xff\xd8"))
    falta += d is None
    if k % 8 == 0:
        print(k + 1, "de", len(cuadros), flush=True)
print("faltan", falta)
