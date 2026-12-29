# -*- coding: utf-8 -*-
"""Sombreado de un trozo de un ráster de alturas: python -I mira_terreno.py ENTRADA.tif SALIDA.png E0 N0 E1 N1 [exageración]"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
import rasterio
from sombrea import sombra
sys.stdout.reconfigure(encoding="utf-8")
e0, n0, e1, n1 = map(float, sys.argv[3:7])
with rasterio.open(sys.argv[1]) as r:
    a = r.read(1, window=r.window(e0, n0, e1, n1)).astype(float)
    cel = r.res[0]
a[a <= -9000] = np.nan
im = sombra(a, cel, alt=30, exag=float(sys.argv[7]) if len(sys.argv) > 7 else 3)
cv2.imencode(".png", im)[1].tofile(sys.argv[2])
f = np.abs(np.fft.rfft(a - np.nanmean(a, 1, keepdims=True), axis=1)).mean(0)
fr = np.fft.rfftfreq(a.shape[1], cel)
print(a.shape, "z %.2f mediana %.2f a %.2f" % (np.nanmin(a), np.nanmedian(a), np.nanmax(a)), "| energía por longitud de onda:", {"%.1f m" % (1 / q): round(float(np.interp(q, fr, f)), 2) for q in (1 / 20, 1 / 8, 1 / 4, 1 / 2.5, 1 / 1.5, 1 / 1.1) if q < fr[-1]})
