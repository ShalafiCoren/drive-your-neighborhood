# -*- coding: utf-8 -*-
"""Monta un GeoTIFF de terreno en EPSG:25830 con las teselas Terrarium de Mapterhorn (niveles 17 y 16).

    python -I terreno.py CARPETA_TESELAS SALIDA.tif E0 N0 E1 N1 CELDA

Va por bloques de 1 km para no llenar la memoria. Donde no hay nivel 17 usa el 16. Dice cuánto sale de cada uno.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import sys

import cv2
import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject

LADO = 2 * 20037508.342789244
cv2.setNumThreads(2)


def lee(carpeta, z, x, y):
    f = os.path.join(carpeta, "%d_%d_%d.webp" % (z, x, y))
    if not os.path.exists(f):
        return None
    a = cv2.imdecode(np.fromfile(f, np.uint8), cv2.IMREAD_COLOR).astype(np.float32)          # BGR
    return a[..., 2] * 256 + a[..., 1] + a[..., 0] / 256 - 32768


def mosaico(carpeta, z, X0, Y0, X1, Y1):
    """Junta las teselas del nivel z que tapan la caja Mercator. Devuelve matriz (NaN donde no hay) y transformación."""
    t = LADO / (1 << z)
    x0, x1 = int((X0 + LADO / 2) // t), int((X1 + LADO / 2) // t)
    y0, y1 = int((LADO / 2 - Y1) // t), int((LADO / 2 - Y0) // t)
    m = np.full(((y1 - y0 + 1) * 512, (x1 - x0 + 1) * 512), np.nan, np.float32)
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            a = lee(carpeta, z, x, y)
            if a is not None:
                m[(y - y0) * 512:(y - y0 + 1) * 512, (x - x0) * 512:(x - x0 + 1) * 512] = a
    return m, from_origin(x0 * t - LADO / 2, LADO / 2 - y0 * t, t / 512, t / 512)


def main(carpeta, salida, e0, n0, e1, n1, celda):
    e0, n0, e1, n1, celda = map(float, (e0, n0, e1, n1, celda))
    an, al = round((e1 - e0) / celda), round((n1 - n0) / celda)
    k = round(1000 / celda)
    tr = Transformer.from_crs(25830, 3857, always_xy=True)
    perfil = dict(driver="GTiff", width=an, height=al, count=1, dtype="float32", crs="EPSG:25830", transform=from_origin(e0, n1, celda, celda),
                  nodata=-9999, tiled=True, blockxsize=512, blockysize=512, compress="deflate", predictor=3, zlevel=6, BIGTIFF="IF_SAFER")
    de17 = total = 0
    with rasterio.open(salida, "w", **perfil) as g:
        for i in range(0, al, k):
            for j in range(0, an, k):
                h, w = min(k, al - i), min(k, an - j)
                E, N = e0 + j * celda, n1 - i * celda
                X, Y = tr.transform([E, E + w * celda, E, E + w * celda], [N, N, N - h * celda, N - h * celda])
                caja = min(X) - 20, min(Y) - 20, max(X) + 20, max(Y) + 20
                sale = np.full((h, w), np.nan, np.float32)
                for z in (17, 16):
                    m, t = mosaico(carpeta, z, *caja)
                    d = np.full((h, w), np.nan, np.float32)
                    reproject(m, d, src_transform=t, src_crs="EPSG:3857", dst_transform=from_origin(E, N, celda, celda), dst_crs="EPSG:25830",
                              src_nodata=np.nan, dst_nodata=np.nan, resampling=Resampling.bilinear)
                    p = np.isnan(sale)
                    if z == 17:
                        de17 += np.isfinite(d).sum()
                    sale[p] = d[p]
                    if np.isfinite(sale).all():
                        break
                total += h * w
                g.write(np.where(np.isfinite(sale), sale, -9999), 1, window=((i, i + h), (j, j + w)))
    print("%s: %d x %d, celda %.2f, nivel 17 en el %.1f %%, %.1f MB" % (os.path.basename(salida), an, al, celda, 100 * de17 / total, os.path.getsize(salida) / 1e6))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:8])
