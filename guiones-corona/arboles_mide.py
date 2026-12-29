# -*- coding: utf-8 -*-
"""Mide las copas de cada tesela en la foto y les pone altura. Escribe bajado\\limpio\\arboles_corona\\<i>_<j>.json (con todo lo medido, en el sitio de la foto).

Uso: python -I arboles_mide.py corona parte de [rehacer]      p. ej. 1 0 3 = la corona 1, el primero de tres procesos"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arboles_ver as V
import comun as c
import coronas as Q

if __name__ == "__main__":
    k, p, de = [int(q) for q in sys.argv[1:4]]
    t0, n = time.time(), 0
    T = [t for t in Q.teselas(k)]
    T.sort(key=lambda t: ((t[0] * 250) // 1000, (t[1] * 250) // 1000))                       # por kilómetros: la foto se lee una vez
    for i, j in T[len(T) * p // de:len(T) * (p + 1) // de]:
        f = os.path.join(V.HECHO, c.nombre(i, j) + ".json")
        if os.path.exists(f) and "rehacer" not in sys.argv:
            continue
        m = V.MARGEN
        if not V.hay_foto(i * 250, j * 250, i * 250 + 250, j * 250 + 250):
            print("sin foto", i, j, flush=True)
            continue
        v = V.Vista(i * 250 - m, j * 250 - m, i * 250 + 250 + m, j * 250 + 250 + m)
        q = [t for t in V.alturas(V.copas(v)) if i * 250 <= t["x"] < i * 250 + 250 and j * 250 <= t["y"] < j * 250 + 250]
        for t in q:
            for a in t:
                t[a] = round(t[a], 2) if t[a] is not None else None
        c.guarda_json(f, q, separators=(",", ":"))
        n += 1
    print("corona", k, "parte", p, n, "teselas en %.0f s" % (time.time() - t0), flush=True)
