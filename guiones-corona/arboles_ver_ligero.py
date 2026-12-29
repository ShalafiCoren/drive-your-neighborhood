# -*- coding: utf-8 -*-
"""Pinta trozos de 130 m de la foto con los árboles que se van (rojo) y los que se quedan (verde). Lee solo el km que hace falta: menos de 200 MB. Lo usa arboles_quita.py."""
import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "guiones"))
import comun as c
import cv2
import numpy as np
from encaje import Campo


def pinta(sitios, van, lee, sale, lado=130, n=520):
    C, F = Campo(), []
    for s in sitios:
        x, y = [float(q) for q in s.split(",")]
        e, k = math.floor((x + c.E0) / 1000) * 1000, math.floor((y + c.N0) / 1000) * 1000
        im = cv2.imdecode(np.fromfile(os.path.join(c.BAJADO, "pnoa1000", "%d_%d.jpg" % (e, k)), np.uint8), 1)
        p = 4096 / 1000
        x0, y1 = x - lado / 2, y + lado / 2
        M = np.float32([[p * lado / n, 0, (x0 + c.E0 - e) * p], [0, p * lado / n, (k + 1000 - y1 - c.N0) * p]])
        a = cv2.warpAffine(im, M, (n, n), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
        del im
        for i in range(math.floor(x0 / 250), math.floor((x0 + lado) / 250) + 1):
            for j in range(math.floor((y1 - lado) / 250), math.floor(y1 / 250) + 1):
                Q = {tuple(t[:2]) for t in van.get(c.nombre(i, j), [])}
                for t in lee("arboles", i, j):
                    dx, dy = C(t[0], t[1])
                    q = (int((t[0] + float(dx) - x0) / lado * n), int((y1 - t[1] - float(dy)) / lado * n))
                    if 0 <= q[0] < n and 0 <= q[1] < n:
                        cv2.circle(a, q, max(2, int(t[3] / 2 / lado * n)), (0, 0, 255) if tuple(t[:2]) in Q else (0, 255, 0), 1)
        cv2.putText(a, s, (6, 16), 0, .5, (0, 0, 0), 3)
        cv2.putText(a, s, (6, 16), 0, .5, (255, 255, 255), 1)
        F.append(cv2.copyMakeBorder(a, 2, 2, 2, 2, cv2.BORDER_CONSTANT))
    while len(F) % 3:
        F.append(np.zeros_like(F[0]))
    cv2.imencode(".jpg", np.vstack([np.hstack(F[i:i + 3]) for i in range(0, len(F), 3)]), [1, 84])[1].tofile(sale)
