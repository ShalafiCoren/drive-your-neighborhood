# -*- coding: utf-8 -*-
"""Dentro de la valla de la base (datos\\corona\\base.json) no puede haber nada: ni paredes ni arboles, ni en las teselas ni en lejos.pack.   python -I base_vacia.py"""
import json
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys

import numpy as np
import shapely
from shapely.geometry import Polygon
sys.path[:0] = [_JUEGO + "/pipeline/lib"]
import pack  # noqa: E402
C = _RAIZ + "/"
b = Polygon(json.load(open(C + "datos/corona/base.json", encoding="utf-8"))["valla"][0]).buffer(-7)
shapely.prepare(b)
mal = 0
for f in sorted(os.listdir(C + "mundo/anillo")):
    x, y = map(int, f[:-5].split("_"))
    if not b.intersects(shapely.box(x * 250, y * 250, x * 250 + 250, y * 250 + 250)):
        continue
    m, A = pack.read_pack(C + "mundo/anillo/" + f)
    q = np.asarray(A["m_p"], "u1")
    n = len(q) // 2
    if n:
        v = q[:n].astype("i4") | q[n:].astype("i4") << 8
        e = (np.cumsum(((v >> 1) ^ -(v & 1)).reshape(4, -1).T.reshape(-1, 2), 0) & 65535).reshape(-1, 4) / 128. + [x * 250 - 128, y * 250 - 128] * 2
        mat = np.cumsum(np.asarray(A["m_b"], "u1").reshape(7, -1)[0].astype(int)) & 255
        k = shapely.contains_xy(b, *((e[:, :2] + e[:, 2:]) / 2).T)
        if k.any():
            mal += int(k.sum())
            print(f, int(k.sum()), "paredes dentro; materiales", np.unique(mat[k], return_counts=True), ((e[k][:3, :2]).round()).tolist())
    q = np.asarray(A["v"], "u1")
    n = len(q) // 8
    if n:
        v = (np.cumsum(q.reshape(8, n).astype("i4"), 1) & 255).T
        k = shapely.contains_xy(b, x * 250 + (v[:, 0] | v[:, 1] << 8) / 256, y * 250 + (v[:, 2] | v[:, 3] << 8) / 256)
        if k.any():
            mal += int(k.sum())
            print(f, int(k.sum()), "arboles dentro")
m, A = pack.read_pack(C + "mundo/lejos.pack")
for n in ("cajas", "arboles"):
    a = np.asarray(A[n])
    k = shapely.contains_xy(b, a[:, 0], a[:, 1])
    mal += int(k.sum())
    print("lejos.pack:", int(k.sum()), n, "dentro")
print("BIEN" if not mal else "MAL: %d" % mal)
sys.exit(1 if mal else 0)
