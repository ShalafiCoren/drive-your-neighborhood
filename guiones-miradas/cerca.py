# -*- coding: utf-8 -*-
"""Cada casa de cerca: su tapia puesta de frente desde las dos paradas que mejor la ven, a buen tamano y con la regla, para decidir acabados,
rejas, remates y lo que tape un coche en una de las dos.
Uso: cerca.py calle TROZO_DE_CALLE [--z 2.4]              hojas de cinco casas: miradas/laminas/cerca_<calle>_NN.jpg
     cerca.py SALIDA.jpg REF[:FRENTE] [REF ...] [--z 2.4]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from PIL import Image

import alzado as A
import red
from hoja import hoja


def vistas(b, ref, fr, z1=2.4, ppm=160, cuantas=2, z0=0.0):
    k = next(k for k in b if k.startswith(ref))
    f = next(f for f in b[k]["frentes"] if (f["nombre"] == fr if fr else f["da"]))
    p, q = f["linea"]
    cand, L, u, n = A.candidatas(p, q)
    e = A.mueve(p, q)
    x0, x1 = -.4, L + .4
    W, H = int((x1 - x0) * ppm), int((z1 - z0) * ppm)
    S, Z = np.meshgrid(x0 + (np.arange(W) + .5) / ppm, z1 - (np.arange(H) + .5) / ppm)
    r = []
    for c in cand:
        a, bb, prof = A.proyecta(c["v"], p[0] + u[0] * S + n[0] * e, p[1] + u[1] * S + n[1] * e, Z, *A.tam(c["v"]))
        w, h = A.tam(c["v"])
        ve = (a > 0) & (a < w) & (bb > 0) & (bb < h - 38) & (prof > .3)
        nota = float(ve.mean()) * float(np.median(c["cal"][c["cal"] > 0]))
        if ve.mean() > .3:
            r.append((nota, c["n"], a, bb))
    sal = []
    for _, nn, a, bb in sorted(r, key=lambda t: -t[0])[:cuantas]:
        im = cv2.remap(cv2.imread(A.ruta(nn)), a.astype(np.float32), bb.astype(np.float32), cv2.INTER_CUBIC)
        for m in np.arange(0, L + .01, .5):
            x = int((m - x0) * ppm)
            cv2.line(im, (x, H - (16 if m % 1 == 0 else 8)), (x, H), (0, 255, 255), 2)
            if m % 1 == 0:
                cv2.putText(im, "%d" % m, (x + 3, H - 5), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 255, 255), 1, cv2.LINE_AA)
        for m in range(1, int(z1) + 1):
            y = int((z1 - m) * ppm)
            cv2.line(im, (0, y), (14, y), (255, 255, 0), 2)
        sal.append((Image.fromarray(im[:, :, ::-1]), "%s %s  desde %s" % (ref[-3:], f["nombre"], nn.split("_", 1)[1])))
    return sal


def main():
    a = [x for x in sys.argv[2:] if not x.startswith("--")]
    z = 2.4
    if "--z" in sys.argv:
        z = float(sys.argv[sys.argv.index("--z") + 1])
        a = [x for x in a if x != sys.argv[sys.argv.index("--z") + 1]]
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    if sys.argv[1] == "calle":
        from tira import orden
        from vistas_de import llano
        l = ["%s:%s" % (f["ref"], f["f"]) for acera in orden(b, a[0]) for f in acera]
        for i in range(0, len(l), 5):
            s = os.path.join(red.RAIZ, "laminas", "cerca_%s_%02d.jpg" % (llano(a[0]).replace(" ", ""), i // 5 + 1))
            print(os.path.basename(s), hoja(s, 2, 950, junta(b, l[i:i + 5], z)), " ".join(r[:7] + r[14:] for r in l[i:i + 5]))
        return
    print(hoja(sys.argv[1], 2, 950, junta(b, a, z)))


def junta(b, refs, z):
    ims = []
    for r in refs:
        ref, _, fr = r.partition(":")
        v = vistas(b, ref, fr, z)
        ims += (v + [(Image.new("RGB", (400, 160)), "")] * 2)[:2]
    return ims


if __name__ == "__main__":
    main()
