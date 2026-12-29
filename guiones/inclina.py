# -*- coding: utf-8 -*-
"""Cuánto se inclinan los árboles altos en la foto: el láser da el sitio de verdad de las copas; la foto las saca corridas, más cuanto más altas.
Por cada tesela, el desplazamiento que mejor pone lo alto del láser (vegetación de más de 6 m) sobre lo verde de la foto y el suelo del láser fuera de lo verde.
Uso: python -I inclina.py        escribe bajado\\limpio\\inclina.json: {"tx_ty": [m este por metro de alto, m norte, claridad, puntos]}"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import numpy as np
from arboles import Vista
from terreno import Terreno
from tejados import nube
from tiras import Foto

if __name__ == "__main__":
    Z, foto = Terreno(), Foto(encajada=False)
    xyz, cl = nube()
    h = xyz[:, 2] - Z(xyz[:, 0], xyz[:, 1])
    alto = np.isin(cl, (3, 4, 5, 1)) & (h > 6) & (h < 20)
    bajo = (h < .5) & (h > -.5)
    s = {}
    nuevas = "--solo-nuevas" in sys.argv
    if nuevas:
        s = c.lee_json(os.path.join(c.BAJADO, "limpio", "inclina.json")) if os.path.exists(os.path.join(c.BAJADO, "limpio", "inclina.json")) else {}
    for i, j in c.teselas(-2, -5, 5, 1):
        if not nuevas or (i, j) not in c.VIEJAS:
            en = (xyz[:, 0] > i * 250) & (xyz[:, 0] < i * 250 + 250) & (xyz[:, 1] > j * 250) & (xyz[:, 1] < j * 250 + 250)
            A = np.nonzero(en & alto)[0]
            if len(A) < 150:
                continue
            v = Vista(foto, i, j)
            m = v.copa.astype(np.float32)
            B = np.nonzero(en & bajo)[0]
            # solo el suelo que está a menos de 8 m de algo alto
            from scipy.spatial import cKDTree
            d, _ = cKDTree(xyz[A, :2]).query(xyz[B, :2], distance_upper_bound=8)
            B = B[np.isfinite(d)]
            if len(B) < 150:
                continue
            H = np.median(h[A])
            tab = {}
            for dx in np.arange(-5, 5.01, .5):
                for dy in np.arange(-6, 4.01, .5):
                    r = []
                    for K, f in ((A, h[A] / H), (B, 0 * h[B])):          # lo alto se corre según su altura; el suelo no se mueve
                        x, y = xyz[K, 0] + dx * f, xyz[K, 1] + dy * f
                        a, b = v.pix(x, y)
                        a, b = np.clip(np.round(a).astype(int), 0, m.shape[0] - 1), np.clip(np.round(b).astype(int), 0, m.shape[1] - 1)
                        r.append(m[a, b].mean())
                    tab[dx, dy] = r[0] - r[1]
            q = max(tab.values())
            p = np.array([k for k, t in tab.items() if t > q - .006])
            dx, dy = p.mean(0)
            s["%d_%d" % (i, j)] = [round(float(dx / H), 3), round(float(dy / H), 3), round(float(q - tab[0., 0.]), 3), int(len(A))]
            print("%2d_%2d  %5d altos (%.1f m)  corre %+.1f %+.1f m -> por metro %+.3f %+.3f | %.3f contra %.3f sin mover" % (i, j, len(A), H, dx, dy, dx / H, dy / H, q, tab[0., 0.]), flush=True)
    c.guarda_json(os.path.join(c.BAJADO, "limpio", "inclina.json"), s)
