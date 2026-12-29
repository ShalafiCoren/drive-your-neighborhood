# -*- coding: utf-8 -*-
"""Vuelve a escribir solo unas teselas del centro (calzadas, aceras y bordillos), con el mapa entero delante. Uso: python -I una_tesela.py i,j [i,j …]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import calles_teselas as KT
from shapely.geometry import Polygon, box

s, o = K.lee()
G = KT.de_punta_a_punta(s, o, box(-2 * 250 - 60, -5 * 250 - 60, 6 * 250 + 60, 2 * 250 + 60))
M, V = KT.Mapa(s, G), KT.zonas_vistas(G["vias"])
P = [(Polygon(p).buffer(.1), {"pintura": w["pintura"]}) for w in K.retoques().get("calles", ()) if w.get("pintura") for p in w.get("mediana", ())]
for q in sys.argv[1:]:
    i, j = [int(v) for v in q.split(",")]
    d, que = M.una(i, j)
    for capa, l in (("calzadas", KT.json_calzadas(d, i, j)), ("aceras", KT.json_aceras(d, i, j, P, V)), ("bordillos", KT.json_bordillos(d, i, j))):
        c.guarda_json(os.path.join(c.DATOS, capa, c.nombre(i, j) + ".json"), l, separators=(",", ":"))
    print("escrita", (i, j), que or "igual que antes")
