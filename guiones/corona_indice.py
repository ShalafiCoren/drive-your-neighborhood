# -*- coding: utf-8 -*-
"""datos\\corona\\indice.json: qué teselas hay, de qué corona son y qué capas tiene cada una. Uso: python -I corona_indice.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import coronas as Q

CAPAS = ("calzadas", "aceras", "bordillos", "marcas", "edificios", "parcelas", "suelos", "arboles", "plantaciones", "terreno", "orto")
hay = {q: {f.split(".")[0] for f in os.listdir(os.path.join(Q.RAIZ, q)) if not f.endswith(".parte")} if os.path.isdir(os.path.join(Q.RAIZ, q)) else set() for q in CAPAS}
r = {}
for k in Q.CAJAS:
    T = Q.teselas(k)
    for t in T:
        n = c.nombre(*t)
        r[n] = {"corona": k, "capas": [q for q in CAPAS if n in hay[q]]}
    print("corona", k, len(T), "teselas |", {q: sum(c.nombre(*t) in hay[q] for t in T) for q in CAPAS})
c.guarda_json(os.path.join(Q.RAIZ, "indice.json"), {"lado": 250, "teselas": r}, separators=(",", ":"))
