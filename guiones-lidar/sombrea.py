# -*- coding: utf-8 -*-
"""Superficie (primeros retornos) de la nube a CELDA m y su sombreado, con capas opcionales encima.

    python -I sombrea.py LIDAR E0 N0 E1 N1 CELDA SALIDA.png [--clases] [--plantas FICHERO.geojson] [--tif SALIDA.tif]
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import json
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from mide_nube import junta
from scipy.interpolate import LinearNDInterpolator
cv2.setNumThreads(2)


def superficie(P, R, e0, n0, e1, n1, cel):
    """Malla triangular con los primeros retornos. Si dos caen casi en el mismo sitio, manda el más alto."""
    pr = P[(R & 15) <= 1]
    pr = pr[np.argsort(-pr[:, 2])]
    _, u = np.unique((pr[:, :2] / 0.25).astype(np.int64), axis=0, return_index=True)
    pr = pr[np.sort(u)]
    X, Y = np.meshgrid(np.arange(e0 + cel / 2, e1, cel), np.arange(n1 - cel / 2, n0, -cel))
    return LinearNDInterpolator(pr[:, :2] - [e0, n0], pr[:, 2])(X - e0, Y - n0)


def sombra(z, cel, az=315, alt=40, exag=1.0):
    gy, gx = np.gradient(np.nan_to_num(z, nan=float(np.nanmedian(z))) * exag, cel)
    pend, asp = np.arctan(np.hypot(gx, gy)), np.arctan2(-gx, gy)
    a, h = np.radians(az), np.radians(alt)
    return (np.clip(np.sin(h) * np.cos(pend) + np.cos(h) * np.sin(pend) * np.cos(a - asp), 0, 1) * 255).astype(np.uint8)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    L, sale, cel = a[0], a[6], float(a[5])
    e0, n0, e1, n1 = map(float, a[1:5])
    m = 20                                                                        # margen para que el borde salga bien
    P, C, R, falta = junta(os.path.join(L, "imida_i3s"), e0 - m, n0 - m, e1 + m, n1 + m)
    z = superficie(P, R, e0, n0, e1, n1, cel)
    print("superficie", z.shape, "huecos %.2f %%" % (100 * np.isnan(z).mean()), "z %.1f a %.1f" % (np.nanmin(z), np.nanmax(z)), "trozos sin bajar", falta)
    im = cv2.cvtColor(sombra(z, cel), cv2.COLOR_GRAY2BGR)
    px = lambda E, N: (int((E - e0) / cel * 16), int((n1 - N) / cel * 16))
    if "--clases" in a:
        col = {3: (120, 220, 120), 4: (60, 180, 60), 5: (0, 120, 0), 6: (40, 60, 230), 9: (220, 140, 0)}
        for c, k in col.items():
            for x, y, _ in P[C == c]:
                cv2.circle(im, px(x, y), int(.55 / cel * 16), k, -1, cv2.LINE_AA, 4)
    if "--plantas" in a:
        for f in json.load(open(a[a.index("--plantas") + 1], encoding="utf-8"))["features"]:
            for pol in (f["geometry"] or {}).get("coordinates", []):
                for r in pol:
                    cv2.polylines(im, [np.array([px(*q) for q in r], np.int32)], True, (0, 220, 255), 1, cv2.LINE_AA, 4)
    cv2.imencode(".png", im)[1].tofile(sale)
    if "--tif" in a:
        import rasterio
        from rasterio.transform import from_origin
        with rasterio.open(a[a.index("--tif") + 1], "w", driver="GTiff", width=z.shape[1], height=z.shape[0], count=1, dtype="float32", crs="EPSG:25830",
                           transform=from_origin(e0, n1, cel, cel), nodata=-9999, compress="deflate", predictor=3, tiled=True) as g:
            g.write(np.where(np.isfinite(z), z, -9999).astype(np.float32), 1)
    print("->", sale, im.shape)
