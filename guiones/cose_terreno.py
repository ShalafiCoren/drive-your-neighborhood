# -*- coding: utf-8 -*-
"""El terreno sin escalones entre teselas: las 50 del centro se escriben todas del mismo mapa (el de terreno.py, sin rehacerlo), y las coronas llegan a ellas en 30 m.
Al final mide todas las rayas entre teselas. Uso: python -I cose_terreno.py [--mide]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import coronas as Q
import corona_suelo as S
import numpy as np


def lee():
    T = {}
    for d in (os.path.join(c.DATOS, "terreno"), os.path.join(Q.RAIZ, "terreno")):
        for f in os.listdir(d):
            if f.endswith(".bin"):
                T.setdefault(tuple(int(v) for v in f[:-4].split("_")), (os.path.join(d, f), np.fromfile(os.path.join(d, f), "<f4").reshape(126, 126)))
    return T


def pon(f, h):
    h.astype("<f4").tofile(f + ".parte")
    os.replace(f + ".parte", f)


T = lee()
if "--mide" not in sys.argv:
    from terreno import Terreno
    Z, n = Terreno(), 0
    for i, j in Q.CENTRO:
        h = Z(*np.meshgrid(i * 250 + np.arange(126) * 2.0, j * 250 + np.arange(126) * 2.0)).astype("<f4")
        if np.abs(h - T[i, j][1]).max() > .0005:
            pon(T[i, j][0], h)
            n += 1
    z = S.con_el_centro(np.load(S.HECHO))
    try:
        np.save(S.HECHO, z.astype(np.float32))
    except OSError:
        print("OJO: otro guion está leyendo el mapa de las coronas; las teselas se escriben, pero hay que repetir este guion cuando acabe")
    m = 0
    for (i, j), (f, a) in T.items():
        if (i, j) not in Q.CENTRO:
            u, v = (j * 250 - S.Y0) // 2, (i * 250 - S.X0) // 2
            h = np.ascontiguousarray(z[u:u + 126, v:v + 126]).astype("<f4")
            if np.abs(h - a).max() > .0005:
                pon(f, h)
                m += 1
    print("teselas de terreno escritas de nuevo: %d del centro y %d de las coronas" % (n, m))
    T = lee()
mal, rayas = 0, 0
for (i, j), (_, a) in sorted(T.items()):
    for v, p, q in (((i + 1, j), a[:, -1], lambda h: h[:, 0]), ((i, j + 1), a[-1], lambda h: h[0])):
        if v in T:
            d = np.abs(p - q(T[v][1]))
            rayas += 1
            if d.max() > .02:
                mal += int((d > .02).sum()) * 2
                print("  no casa", (i, j), v, "%.2f m" % d.max())
print("%d rayas miradas; metros con más de 2 cm de escalón: %d" % (rayas, mal))
