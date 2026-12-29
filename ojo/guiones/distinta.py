# -*- coding: utf-8 -*-
"""¿Hay alguna casa que se distinga de sus vecinas? Cuenta, por casillas, cuánta geometría y cuántos materiales y colores distintos hay, y lo compara con lo de alrededor.
No escribe en ningún fichero dónde está: solo dice cuántas se salen y cuánto.
    python -I distinta.py VERSION [ver=1] [sal=FICHERO]      ver=1 enseña las casillas, para mirarlas; sal= las deja para sacar las vistas y se borra al acabar"""
import json
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import numpy as np  # noqa: E402

ver = sys.argv[1]
B = _RAIZ + "/listo/%s/barrio/" % ver
L = 12.                                                      # una parcela corriente tiene unos 12 m de frente
X0, Y0, NX, NY = -500., -1250., int(2000 / L) + 1, int(1750 / L) + 1
n = np.zeros((NY, NX))
mat = [[set() for _ in range(NX)] for _ in range(NY)]
col = [[set() for _ in range(NX)] for _ in range(NY)]
for tx, ty in [t[:2] for t in json.load(open(B + "indice.json", encoding="utf-8"))["teselas"]]:
    f = B + "teselas/%d_%d_c.pack" % (tx, ty)
    if not os.path.exists(f):
        continue
    b = open(f, "rb").read()
    k = int.from_bytes(b[4:8], "little")
    h = json.loads(b[8:8 + k])
    for c in ("casas", "calado"):
        a = h["arrays"].get(c + "_vb")
        if not a:
            continue
        v = np.frombuffer(b, np.uint8, a["bytes"], 8 + k + a["offset"]).reshape(a["shape"])
        p = np.frombuffer(v[:, :12].tobytes(), np.float32).reshape(-1, 3)
        i, j = ((p[:, 0] - X0) // L).astype(int), ((p[:, 1] - Y0) // L).astype(int)
        ok = (i >= 0) & (i < NX) & (j >= 0) & (j < NY)
        np.add.at(n, (j[ok], i[ok]), 1)
        q = np.unique(np.stack([j[ok], i[ok], v[ok, 28], v[ok, 24].astype(int) >> 4, v[ok, 25] >> 4, v[ok, 26] >> 4], 1), axis=0)
        for J, I, m, r, g, z in q.tolist():
            mat[J][I].add(m)
            col[J][I].add((r, g, z))
M, C = np.array([[len(s) for s in r] for r in mat]), np.array([[len(s) for s in r] for r in col])
con = n > 200
R = []
for j, i in zip(*np.nonzero(con)):
    a, b_ = slice(max(0, j - 4), j + 5), slice(max(0, i - 4), i + 5)
    w = con[a, b_]
    if w.sum() < 12:
        continue
    f = lambda A: A[j, i] / max(1, np.median(A[a, b_][w]))
    R.append((f(n), f(M), f(C), j, i))
R = np.array(R)
print(ver, "· casillas con casa:", len(R))
for q, k in (("geometría", 0), ("materiales", 1), ("colores", 2)):
    v = np.sort(R[:, k])[::-1]
    print("   %-10s veces lo de alrededor: mediana %.1f · la 1.ª de cada 100, %.1f · las cinco que más, %s" % (q, np.median(v), v[len(v) // 100], [round(float(x), 1) for x in v[:5]]))
s = (R[:, 0] / np.percentile(R[:, 0], 99) + R[:, 1] / np.percentile(R[:, 1], 99) + R[:, 2] / np.percentile(R[:, 2], 99)) / 3
o = np.argsort(-s)
print("   las tres cosas a la vez, 1 = la que gana a 99 de cada 100:", [round(float(x), 2) for x in s[o[:8]]])
if "ver=1" in sys.argv:
    for k in o[:12]:
        print("      casilla x %.0f a %.0f, y %.0f a %.0f · %.1f %.1f %.1f · %d vértices, %d materiales, %d colores" % (X0 + R[k, 4] * L, X0 + (R[k, 4] + 1) * L, Y0 + R[k, 3] * L, Y0 + (R[k, 3] + 1) * L, *R[k, :3], n[int(R[k, 3]), int(R[k, 4])], M[int(R[k, 3]), int(R[k, 4])], C[int(R[k, 3]), int(R[k, 4])]))
sal = next((a[4:] for a in sys.argv if a.startswith("sal=")), "")
if sal:
    json.dump([[X0 + (R[k, 4] + .5) * L, Y0 + (R[k, 3] + .5) * L, float(s[k])] for k in o[:14]], open(sal, "w"))
