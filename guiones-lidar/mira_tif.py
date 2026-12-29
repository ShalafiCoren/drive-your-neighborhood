# -*- coding: utf-8 -*-
"""Enseña qué trae un ráster: tamaño, sistema, tipo, rango, decimales y tamaño real de la celda de la fuente."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import sys
import numpy as np
import rasterio
sys.stdout.reconfigure(encoding="utf-8")
for f in sys.argv[1:]:
    print("==", os.path.basename(f), os.path.getsize(f))
    try:
        with rasterio.open(f) as r:
            a = r.read(1)
            print("   ", r.driver, r.width, "x", r.height, "bandas", r.count, r.dtypes[0], r.crs, "celda", r.res, "limites", tuple(r.bounds), "nodata", r.nodata)
    except Exception as e:
        print("   NO ES RÁSTER:", e, open(f, "rb").read(400))
        continue
    b = a[np.isfinite(a) & (np.abs(a.astype(float)) < 1e5)].astype(float)
    print("    min %.3f  p5 %.3f  mediana %.3f  p95 %.3f  max %.3f  ceros %.1f %%  con decimales %.1f %%" % (
        b.min(), *np.percentile(b, [5, 50, 95]), b.max(), 100 * (b == 0).mean(), 100 * (np.abs(b - np.round(b)) > 1e-4).mean()))
    print("    valores distintos", len(np.unique(b)), "ejemplo", np.unique(b)[:6], np.unique(b)[-6:])
    # dónde cambian los valores: columnas y filas con escalón
    dc = (np.diff(a.astype(float), axis=1) != 0).sum(0)
    df = (np.diff(a.astype(float), axis=0) != 0).sum(1)
    c, l = np.where(dc > 0)[0], np.where(df > 0)[0]
    if len(c) > 2 and len(l) > 2:
        print("    escalones en columnas:", c[:12], "salto típico", np.bincount(np.diff(c)).argmax(), "| en filas:", l[:12], "salto típico", np.bincount(np.diff(l)).argmax())
