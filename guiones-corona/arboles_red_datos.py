# -*- coding: utf-8 -*-
"""Lo que aprende la red: los árboles de las 50 teselas del centro (hechos con cuidado, 1.340 mirados a ojo), puestos en su sitio de la foto, y lo mirado en la corona.

Uso: python -I arboles_red_datos.py        escribe bajado\\limpio\\arboles_corona\\red_etiquetas.json"""
import glob
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arboles_ver as V
import comun as c
import coronas as Q
import numpy as np
from scipy.spatial import cKDTree
from encaje import Campo
from especies import INCLINA

CLASE = {"pino": "pino", "pino_pinar": "pino", "washingtonia": "palmera", "datilera": "palmera", "canaria": "palmera", "cipres": "cipres", "excelsa": "cipres"}


def a_la_foto(x, y, alto, C):
    """Del tronco, en el mapa, a donde sale su copa en la foto."""
    a, b = INCLINA.get((int(x // 250), int(y // 250))) or INCLINA.get(int(x // 250), (0, 0))
    x, y = x + a * alto * .8, y + b * alto * .8
    dx, dy = C(x, y)
    return float(x + dx), float(y + dy)


if __name__ == "__main__":
    C = Campo()
    A = []
    for i, j in sorted(Q.CENTRO):
        for x, y, h, d, e in c.lee_json(os.path.join(c.DATOS, "arboles", c.nombre(i, j) + ".json")):
            A.append((*a_la_foto(x, y, h, C), d / 2, h, e))
    n = len(A)
    for f in sorted(glob.glob(os.path.join(c.DATOS, "calles", "*.json"))):
        d = c.lee_json(f)
        for t in (d.get("arboles") or []) if isinstance(d, dict) else []:
            if isinstance(t, dict) and "x" in t and t.get("copa"):
                p = a_la_foto(t["x"], t["y"], t.get("alto") or 5, C)
                if cKDTree(np.array([q[:2] for q in A])).query(p)[0] > 1.5:
                    A.append((*p, t["copa"] / 2, t.get("alto") or 5, t.get("especie", "ficus")))
    print(n, "árboles de la capa y", len(A) - n, "de las calles")
    ojo = c.lee_json(os.path.join(c.CASA, "guiones", "arboles_ojo.json"))
    no = [tuple(float(q) for q in k.split("_")) for k, v in ojo.items() if v == "no"]                     # esta clave ya va en metros de la foto
    si = [tuple(float(q) for q in k.split("_")) for k, v in ojo.items() if v != "no" and k != "sueltos"]
    K, KS = cKDTree(np.array([a[:2] for a in A])), cKDTree(np.array(si))
    # copas que el lector de ahora ve y que allí no se pusieron: no se sabe bien, cuentan poco
    duda = []
    for i, j in sorted(Q.CENTRO):
        v = V.Vista(i * 250 - 14, j * 250 - 14, i * 250 + 264, j * 250 + 264)
        for t in V.copas(v):
            if i * 250 <= t["x"] < i * 250 + 250 and j * 250 <= t["y"] < j * 250 + 250 and K.query((t["x"], t["y"]))[0] > max(1.6, t["R"]):
                duda.append((t["x"], t["y"], t["R"]))
    d = {"cajas": [[i * 250, j * 250, i * 250 + 250, j * 250 + 250] for i, j in sorted(Q.CENTRO)],
         "arboles": [[round(a[0], 2), round(a[1], 2), round(a[2], 2), round(a[3], 1), CLASE.get(a[4], "otro"), a[4], int(KS.query(a[:2])[0] < 1.6)] for a in A],
         "no": [[x, y] for x, y in no], "duda": [[round(q, 2) for q in t] for t in duda]}
    c.guarda_json(os.path.join(V.HECHO, "red_etiquetas.json"), d, separators=(",", ":"))
    import collections
    print(collections.Counter(a[4] for a in d["arboles"]), "| no", len(no), "| dudas", len(duda))
