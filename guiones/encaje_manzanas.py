# -*- coding: utf-8 -*-
"""Lo que le queda por casar a cada manzana, después del campo suave de encaje.py: a dónde habría que mover sus casas del Catastro para que cayeran
encima de la foto. Uso: python -I encaje_manzanas.py x0 y0 x1 y1 [salida.json]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import numpy as np
from encaje import A, cuentas, r
from scipy.ndimage import gaussian_filter
from shapely.geometry import box
from tiras import Foto

if __name__ == "__main__":
    s, _ = K.lee(sin_tapias=True)
    caja = box(*[float(v) for v in sys.argv[1:5]])
    por = {}
    for ref, e in s["edificios"].items():
        if e["g"].within(caja) and not ref[5].isalpha():
            por.setdefault(ref[:5], []).append(ref)
    foto, sale = Foto(), {}
    for m, refs in sorted(por.items()):
        sub = dict(s, edificios={q: s["edificios"][q] for q in refs})
        q, T = cuentas(foto, sub, caja)
        if len(q) < 3:
            continue
        t = gaussian_filter(np.sum(T, axis=0), 1.2)
        n = t.shape[0]
        i, j = np.unravel_index(t.argmax(), t.shape)
        # cuánto destaca: diferencia con lo que hay sin mover, y con el resto
        nota = float((t.max() - np.median(t)) / (t.std() + 1e-6))
        dx, dy = (j - n // 2) * r, -(i - n // 2) * r
        sale[m] = {"casas": len(q), "x": round(float(np.mean([p[0] for p in q])), 1), "y": round(float(np.mean([p[1] for p in q])), 1), "dx": round(dx, 2), "dy": round(dy, 2), "nota": round(nota, 1),
                   "sin_mover": round(float((t[n // 2, n // 2] - np.median(t)) / (t.std() + 1e-6)), 1)}
        print(m, sale[m], flush=True)
    if len(sys.argv) > 5:
        c.guarda_json(sys.argv[5], sale, indent=0)
