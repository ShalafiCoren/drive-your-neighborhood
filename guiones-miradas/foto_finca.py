# -*- coding: utf-8 -*-
"""La foto de fachada del Catastro de unas fincas sueltas (edificios publicos y comercios de la lista de sitios). Una por segundo.
Uso: foto_finca.py REF [REF…]     (14 letras)  ->  miradas/bajado/catastro_foto/<REF>.jpg"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red

for r in sys.argv[1:]:
    d = os.path.join(red.RAIZ, "bajado", "catastro_foto", r[:14] + ".jpg")
    if not os.path.isfile(d):
        c, b, t = red.baja("http://ovc.catastro.meh.es/OVCServWeb/OVCWcfLibres/OVCFotoFachada.svc/RecuperarFotoFachadaGet?ReferenciaCatastral=" + r[:14], d, pausa=1.2, valido=lambda b, t: b[:2] == b"\xff\xd8")
    print(r, "->", d if os.path.isfile(d) else "no hay foto (%s)" % c)
