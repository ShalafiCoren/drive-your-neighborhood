# -*- coding: utf-8 -*-
"""Monta lo que se usa para medir: LAZ por kilómetro y rásteres de 1 m (terreno limpio, superficie, altura y clase).

    python -I monta.py LIDAR E0 N0 E1 N1 SUFIJO          (kilómetros enteros; SUFIJO va en los nombres, p. ej. 2x2km)

Nube: 2.ª cobertura PNOA-LiDAR (vuelo ago-2016 a mar-2017) servida por IMIDA.
Terreno: MDT de 0,5 m de la 3.ª cobertura (vuelo ago-2023 a may-2024), sin los bultos que le quedan. Un bulto es lo que cumple las DOS cosas:
sobresale más de 0,20 m de su propia apertura morfológica de 21 m, y también del suelo de la nube de 2016-17. Un relleno de obra es ancho y no
cumple la primera, así que se conserva. En los bultos se pone el suelo de la nube, llevado a la cota del terreno de alrededor.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import laspy
import numpy as np
import rasterio
from mide_nube import junta
from pyproj import CRS
from rasterio.transform import from_origin
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
from scipy.spatial import cKDTree
from sombrea import superficie
cv2.setNumThreads(4)
CEL = 1.0


def guarda(ruta, a, e0, n1, tipo="float32", nodata=-9999):
    with rasterio.open(ruta, "w", driver="GTiff", width=a.shape[1], height=a.shape[0], count=1, dtype=tipo, crs="EPSG:25830", nodata=nodata,
                       transform=from_origin(e0, n1, CEL, CEL), compress="deflate", predictor=3 if tipo == "float32" else 2, tiled=True) as g:
        g.write((np.where(np.isfinite(a), a, nodata) if tipo == "float32" else a).astype(tipo), 1)
    print("  ->", ruta, a.shape, "%.1f MB" % (os.path.getsize(ruta) / 1e6), flush=True)


def en(a, x, y, e0, n1):
    """Valor bilineal de la rejilla a en los puntos (x, y)."""
    return cv2.remap(a.astype(np.float32), ((x - e0) / CEL - .5).astype(np.float32).reshape(-1, 1), ((n1 - y) / CEL - .5).astype(np.float32).reshape(-1, 1),
                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).ravel() if len(x) < 32000 else np.concatenate(
        [en(a, x[i:i + 30000], y[i:i + 30000], e0, n1) for i in range(0, len(x), 30000)])


def main(L, e0, n0, e1, n1, suf):
    e0, n0, e1, n1 = (int(float(v)) for v in (e0, n0, e1, n1))
    M = 40                                                                        # margen, para que los bordes salgan bien
    E0, N0, E1, N1 = e0 - M, n0 - M, e1 + M, n1 + M
    P, C, R, falta = junta(os.path.join(L, "imida_i3s"), E0, N0, E1, N1)
    print("puntos con margen: %d, trozos sin bajar: %d" % (len(P), falta), flush=True)
    b = (P[:, 2] > -5) & (P[:, 2] < 150) & (C != 7) & (C != 18)
    print("fuera por ruido: %d" % (~b).sum())
    P, C, R = P[b], C[b], R[b]
    al, an = int((N1 - N0) / CEL), int((E1 - E0) / CEL)
    X, Y = np.meshgrid(np.arange(E0 + CEL / 2, E1, CEL), np.arange(N1 - CEL / 2, N0, -CEL))

    # --- terreno
    s = C == 2
    q = np.c_[P[s, 0] - E0, P[s, 1] - N0]
    G = LinearNDInterpolator(q, P[s, 2])(X - E0, Y - N0)
    h = np.isnan(G)
    if h.any():
        G[h] = NearestNDInterpolator(q, P[s, 2])(X[h] - E0, Y[h] - N0)
    with rasterio.open(os.path.join(L, "listo", "terreno_1m_9x9km.tif")) as r:
        T = r.read(1, window=r.window(E0, N0, E1, N1)).astype(np.float32)
    assert T.shape == G.shape == (al, an), (T.shape, G.shape)
    G = G.astype(np.float32)
    ap = cv2.morphologyEx(T, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))
    bulto = ((T - ap > .20) & (T - G > .20)).astype(np.uint8)
    bulto = cv2.dilate(bulto, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    dif = np.where(bulto > 0, 0, np.clip(T - G, -3, 3)).astype(np.float32)        # diferencia suave entre vuelos, sin contar los bultos
    peso = (bulto == 0).astype(np.float32)
    dif = cv2.GaussianBlur(dif, (0, 0), 6) / np.maximum(cv2.GaussianBlur(peso, (0, 0), 6), .02)
    fus = cv2.GaussianBlur(bulto.astype(np.float32), (0, 0), 1.0)
    Z = T * (1 - fus) + (G + dif) * fus
    fus2 = cv2.GaussianBlur(cv2.dilate(bulto, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))).astype(np.float32), (0, 0), 1.0)
    Z = Z * (1 - fus2) + cv2.GaussianBlur(Z, (0, 0), 2.0) * fus2                  # los parches salen de triángulos: sin esto quedan aristas
    print("bultos quitados: %.2f %% de la superficie; bajaban de media %.2f m, máximo %.2f m" % (
        100 * bulto.mean(), float((T - Z)[bulto > 0].mean()), float((T - Z).max())))
    print("terreno limpio menos suelo de la nube: mediana %+.3f, p5 %+.2f, p95 %+.2f" % (float(np.median(Z - G)), *np.percentile(Z - G, [5, 95])))

    # --- superficie, altura y clase
    S = superficie(P, R, E0, N0, E1, N1, CEL)
    H = np.maximum(S - Z, 0)
    pr = (R & 15) <= 1
    d, i = cKDTree(P[pr][:, :2]).query(np.c_[X.ravel(), Y.ravel()], k=1, workers=4)
    K = C[pr][i].reshape(X.shape).astype(np.uint8)
    raso = (K == 3) & (H < .3)                                                    # en el solape de dos pasadas hay suelo marcado como vegetación baja
    print("vegetación baja de menos de 0,3 m que paso a suelo en el ráster: %.2f %%" % (100 * raso.mean()))
    K[raso] = 2
    # --- LAZ por kilómetro
    alto = P[:, 2] - en(Z, P[:, 0], P[:, 1], E0, N1)
    for N in range(n0, n1, 1000):
        for E in range(e0, e1, 1000):
            m = (P[:, 0] >= E) & (P[:, 0] < E + 1000) & (P[:, 1] >= N) & (P[:, 1] < N + 1000)
            c = laspy.LasHeader(point_format=6, version="1.4")
            c.scales, c.offsets = np.array([.001] * 3), np.array([E, N, 0.])
            c.add_crs(CRS.from_epsg(25830))
            c.add_extra_dim(laspy.ExtraBytesParams("alto", "float32", "metros sobre terreno"))
            f = laspy.LasData(c)
            f.x, f.y, f.z = P[m].T
            f.classification, f.return_number, f.number_of_returns = C[m], np.maximum(R[m] & 15, 1), np.maximum(R[m] >> 4, 1)
            f.alto = alto[m].astype(np.float32)
            ruta = os.path.join(L, "listo", "nube_2016_%d_%d.laz" % (E // 1000, N // 1000))
            f.write(ruta)
            print("  -> %s: %d puntos, %.2f p/m2, %.1f MB" % (ruta, m.sum(), m.sum() / 1e6, os.path.getsize(ruta) / 1e6), flush=True)
    r = slice(M, -M)
    o = os.path.join(L, "listo")
    guarda(os.path.join(o, "terreno_limpio_1m_%s.tif" % suf), Z[r, r], e0, n1)
    guarda(os.path.join(o, "superficie_1m_2016_%s.tif" % suf), S[r, r], e0, n1)
    guarda(os.path.join(o, "alto_1m_2016_%s.tif" % suf), H[r, r], e0, n1)
    guarda(os.path.join(o, "clase_1m_2016_%s.tif" % suf), K[r, r], e0, n1, "uint8", 0)
    k = K[r, r]
    print("reparto de la superficie: suelo %.1f %%, vegetación %.1f %%, edificio %.1f %%, otras %.1f %%" % (
        100 * (k == 2).mean(), 100 * np.isin(k, (3, 4, 5)).mean(), 100 * (k == 6).mean(), 100 * (~np.isin(k, (2, 3, 4, 5, 6))).mean()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:7])
