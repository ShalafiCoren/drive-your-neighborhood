# -*- coding: utf-8 -*-
"""Baja una cobertura del WCS del IGN con decimales (formato ArcGrid) por bloques de 3 x 3 km y la monta en un GeoTIFF.

    python -I baja_wcs.py SERVICIO COBERTURA CELDA CARPETA SALIDA.tif E0 N0 E1 N1

El formato image/tiff de estos servicios redondea a metros enteros. ArcGrid da décimas.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red                                                                        # noqa: E402
from lee_asc import lee                                                           # noqa: E402
import numpy as np                                                                # noqa: E402
import rasterio                                                                   # noqa: E402
from rasterio.transform import from_origin                                        # noqa: E402

CRS = "http://www.opengis.net/def/crs/EPSG/0/25830"


def main(servicio, cob, celda, carpeta, salida, *r):
    celda = float(celda)
    e0, n0, e1, n1 = (int(float(v)) for v in r)
    an, al, paso = round((e1 - e0) / celda), round((n1 - n0) / celda), 3000
    todo = np.full((al, an), np.nan, np.float32)
    os.makedirs(carpeta, exist_ok=True)
    for N in range(n0, n1, paso):
        for E in range(e0, e1, paso):
            a, b = min(E + paso, e1), min(N + paso, n1)
            f = os.path.join(carpeta, "%s_%d_%d.asc" % (cob, E // 1000, N // 1000))
            url = ("%s?SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCoverage&COVERAGEID=%s&SUBSETTINGCRS=%s&OUTPUTCRS=%s&SUBSET=x(%d,%d)&SUBSET=y(%d,%d)"
                   "&SCALESIZE=x(%d),y(%d)&FORMAT=ArcGrid" % (servicio, cob, CRS, CRS, E, a, N, b, round((a - E) / celda), round((b - N) / celda)))
            for v in range(4):
                if not os.path.exists(f):
                    e, h, d = red.pide(url, espera=180)
                    if e != 200 or b"ncols" not in d:
                        print("   ", cob, E, N, "->", e, d[:200], flush=True)
                        time.sleep(5 * (v + 1))
                        continue
                    open(f, "wb").write(d)
                break
            c, m = lee(f)
            if c.get("nodata_value") is not None:
                m[m == c["nodata_value"]] = np.nan
            assert m.shape == (round((b - N) / celda), round((a - E) / celda)), (m.shape, c)
            j, i = round((c["xllcorner"] - e0) / celda), round((n1 - c["yllcorner"]) / celda) - m.shape[0]
            todo[i:i + m.shape[0], j:j + m.shape[1]] = m
        print(cob, "fila", N, "hecha", flush=True)
    with rasterio.open(salida, "w", driver="GTiff", width=an, height=al, count=1, dtype="float32", crs="EPSG:25830", nodata=-9999,
                       transform=from_origin(e0, n1, celda, celda), compress="deflate", predictor=3, tiled=True) as g:
        g.write(np.where(np.isfinite(todo), todo, -9999).astype(np.float32), 1)
    v = todo[np.isfinite(todo)]
    print("%s: %d x %d a %.1f m, vacías %.1f %%, min %.1f p50 %.1f p99 %.1f max %.1f, con decimales %.1f %%, %.1f MB" % (
        os.path.basename(salida), an, al, celda, 100 * np.isnan(todo).mean(), v.min(), np.median(v), np.percentile(v, 99), v.max(),
        100 * (np.abs(v - np.round(v)) > 1e-3).mean(), os.path.getsize(salida) / 1e6), flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(*sys.argv[1:10])
