# -*- coding: utf-8 -*-
"""En un ráster sobremuestreado al vecino más próximo, dice dónde caen los bordes de las celdas de la fuente (resto respecto a su paso)."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import sys
import numpy as np
import rasterio
sys.stdout.reconfigure(encoding="utf-8")
for f in sys.argv[2:]:
    paso = float(sys.argv[1]) if "mds05" not in f else 5.0
    with rasterio.open(f) as r:
        a, res, x0, y1 = r.read(1).astype(float), r.res[0], r.bounds.left, r.bounds.top
    k = round(paso / res)
    dc, df = (np.diff(a, axis=1) != 0).sum(0), (np.diff(a, axis=0) != 0).sum(1)
    fc = [int(dc[i::k].sum()) for i in range(k)]
    ff = [int(df[i::k].sum()) for i in range(k)]
    i, j = int(np.argmax(fc)), int(np.argmax(ff))
    print("%-30s columnas %s -> borde en x = %.2f + n*%.1f  (limpio %.0f %%) | filas %s -> borde en y = %.2f - n*%.1f (limpio %.0f %%)" % (
        os.path.basename(f), fc, x0 + (i + 1) * res, paso, 100 * fc[i] / sum(fc), ff, y1 - (j + 1) * res, paso, 100 * ff[j] / sum(ff)))
