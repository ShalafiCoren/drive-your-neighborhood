# -*- coding: utf-8 -*-
"""Abre los ficheros finales como los abriría cualquiera y dice sistema, densidad, clases y alturas. Pinta altura con colores por clase."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, laspy, numpy as np, rasterio
from sombrea import sombra
sys.stdout.reconfigure(encoding="utf-8")
o = os.path.join(sys.argv[1], "listo")
f = laspy.read(os.path.join(o, "nube_2016_693_4187.laz"))
x, y, z, c = np.asarray(f.x), np.asarray(f.y), np.asarray(f.z), np.asarray(f.classification)
print("LAZ:", f.header.version, "formato", f.header.point_format.id, "| CRS", f.header.parse_crs().to_epsg(), "| E %.1f-%.1f N %.1f-%.1f" % (x.min(), x.max(), y.min(), y.max()))
print("puntos %d -> %.3f p/m2 | primeros retornos %.3f p/m2" % (len(x), len(x) / 1e6, (np.asarray(f.return_number) == 1).sum() / 1e6))
print("clases:", {int(k): int(n) for k, n in zip(*np.unique(c, return_counts=True))})
print("suelo: p1 %.2f mediana %.2f p99 %.2f m" % tuple(np.percentile(z[c == 2], [1, 50, 99])))
a = np.asarray(f.alto)
print("alto sobre el terreno: suelo mediana %+.3f (p5 %+.2f p95 %+.2f) | edificio p10 %.2f p50 %.2f p90 %.2f | vegetación alta p50 %.2f p95 %.2f" % (
    np.median(a[c == 2]), *np.percentile(a[c == 2], [5, 95]), *np.percentile(a[c == 6], [10, 50, 90]), *np.percentile(a[c == 5], [50, 95])))
R = {}
for n in ("terreno_limpio_1m_2x2km", "superficie_1m_2016_2x2km", "alto_1m_2016_2x2km", "clase_1m_2016_2x2km"):
    with rasterio.open(os.path.join(o, n + ".tif")) as r:
        R[n[:5]] = v = r.read(1)
        ok = v != r.nodata
        print("%-26s EPSG:%s %s celda %s nodata %.2f %% min %.2f mediana %.2f max %.2f" % (n, r.crs.to_epsg(), v.shape, r.res, 100 * (~ok).mean(), v[ok].min(), np.median(v[ok]), v[ok].max()))
T, S, H, K = R["terre"], R["super"], R["alto_"], R["clase"]
im = cv2.cvtColor(sombra(S, 1.0), cv2.COLOR_GRAY2BGR).astype(np.float32)
col = {3: (150, 230, 170), 4: (90, 200, 90), 5: (30, 130, 20), 6: (70, 90, 240), 9: (230, 160, 40)}
for k, v in col.items():
    m = K == k
    im[m] = im[m] * .45 + np.array(v, np.float32) * .55
cv2.imencode(".png", im.astype(np.uint8))[1].tofile(os.path.join(sys.argv[1], "mira_2x2.png"))
q = cv2.applyColorMap((np.clip(H, 0, 12) / 12 * 255).astype(np.uint8), cv2.COLORMAP_TURBO)
q[H < .4] = (40, 40, 40)
cv2.imencode(".png", q[1000:2000, 1000:2000])[1].tofile(os.path.join(sys.argv[1], "mira_alto.png"))
cv2.imencode(".png", cv2.resize(sombra(T[1100:1600, 1250:1750], 1.0, alt=30, exag=4), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC))[1].tofile(os.path.join(sys.argv[1], "mira_terreno_limpio.png"))
