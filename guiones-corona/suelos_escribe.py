# -*- coding: utf-8 -*-
"""De bajado\\limpio\\suelos_final.pkl a datos\\corona\\suelos\\<i>_<j>.json y datos\\corona\\agua.json. Uso: python -I suelos_escribe.py [coronas: 0,1,2,3]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
import pickle
import coronas as Q
from suelos_monta import escribe


def con_base():
    """Las teselas de la base aérea. Desde el 23-dic van vacías a propósito (solo base_aerea y pista, sin plataformas ni rodaduras): no se vuelven a escribir."""
    r = set()
    for i in range(-16, 20):
        for j in range(-20, 16):
            f = os.path.join(SAL, "suelos", c.nombre(i, j) + ".json")
            if os.path.exists(f) and any(q["uso"] in ("base_aerea", "pista") for q in c.lee_json(f)):
                r.add((i, j))
    return r


if __name__ == "__main__":
    q = pickle.load(open(os.path.join(c.BAJADO, "limpio", "suelos_final.pkl"), "rb"))
    k, G = q["k"], shapely.from_wkb(q["g"])
    B = con_base()
    print(len(B), "teselas de la base, que no se tocan")
    for z in [int(v) for v in (sys.argv[1] if len(sys.argv) > 1 else "0,1,2,3").split(",")]:
        print("corona", z, end=": ")
        escribe(k, G, [t for t in (sorted(Q.CENTRO) if z == 0 else Q.teselas(z)) if tuple(t) not in B])
    # al sureste hay tierra que mar.json da por mar: 16 teselas que coronas.py no lista
    print("fuera de las coronas", end=": ")
    escribe(k, G, [(i, j) for i in range(-16, 20) for j in range(-20, 16) if Q.corona_de(i, j) is None and mar2().intersection(Q.cuadro(i, j)).area < .985 * 62500])
