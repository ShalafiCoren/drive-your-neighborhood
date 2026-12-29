# -*- coding: utf-8 -*-
"""Lee la rejilla de texto (ArcGrid) que devuelve el WCS dentro de un multipart y dice si trae decimales."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import re
import sys
import numpy as np


def lee(ruta):
    t = open(ruta, "rb").read()
    i = t.find(b"ncols")
    if i < 0:
        raise ValueError("no hay rejilla: %r" % t[:300])
    cab, resto = {}, t[i:]
    for _ in range(10):
        m = re.match(rb"\s*([A-Za-z_]+)\s+(-?[\d.eE+]+)\s*\n", resto)
        if not m:
            break
        cab[m[1].decode().lower()] = float(m[2])
        resto = resto[m.end():]
    fin = resto.find(b"--wcs")
    v = np.array(resto[:fin if fin >= 0 else None].split(), dtype=np.float64)
    a = v.reshape(int(cab["nrows"]), int(cab["ncols"]))
    return cab, a


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for f in sys.argv[1:]:
        cab, a = lee(f)
        nd = cab.get("nodata_value")
        b = a[a != nd] if nd is not None else a.ravel()
        print("==", os.path.basename(f), cab)
        print("   min %.3f mediana %.3f p95 %.3f max %.3f | ceros %.1f %% | con decimales %.1f %% | distintos %d" % (
            b.min(), np.median(b), np.percentile(b, 95), b.max(), 100 * (b == 0).mean(),
            100 * (np.abs(b - np.round(b)) > 1e-4).mean(), len(np.unique(b))))
        print("   ejemplos", np.unique(b)[1:12], np.unique(b)[-6:])
