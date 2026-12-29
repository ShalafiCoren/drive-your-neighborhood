# -*- coding: utf-8 -*-
"""Levanta cualquier ficha tal como viene, sin nada hecho a mano: un borrador para ver qué falta.

    python -I corre.py ficha.py iglesia_lopagan foto          -> borradores\\iglesia_lopagan.json y .npz, y mirar\\iglesia_lopagan_0.jpg …
Dice con «SIN HACER» lo que la ficha pide y obra.py no sabe poner. Un borrador NO se entrega: se copia su guion, se hace a mano lo que falta y se mira.
"""
import os
import sys
import traceback

os.environ["SITIOS_SALE"] = "borradores"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from obra import *  # noqa: E402,F403

baja()
A = pedido()
f_ = ficha(A[0])
p = Pieza(A[0], f_["sitio"])
o = Obra(p)
for q in p.f.get("volumenes") or []:                                      # lo redondo viene como centro y radio
    if not q.get("poligono") and q.get("centro") and q.get("radio"):
        q["poligono"] = [list(v) for v in circulo(q["centro"], q["radio"], 20)]
for paso in (o.volumenes, o.caras, o.sueltos, o.plantas, o.paredes, o.choques, o.desde_lejos):
    try:
        paso()
    except Exception as e:
        t = traceback.extract_tb(e.__traceback__)[-1]
        print("SE PARA EN %s: %s: %s (%s:%d)" % (paso.__name__, type(e).__name__, str(e)[:120], os.path.basename(t.filename), t.lineno))
if p.f.get("sustituye"):
    p.sustituye = list(p.f.get("fincas") or [])
for q in p.f.get("suelo") or []:
    print("SIN HACER suelo", str(q.get("que"))[:60])
p.guarda(sombra=False)
if "foto" in A:
    fotos_de_la_ficha(p, (0,) if "una" in A else None, tam=(1000, 560))
