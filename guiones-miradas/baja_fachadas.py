# -*- coding: utf-8 -*-
"""Foto de fachada del Catastro (servicio publico OVCFotoFachada) de todas las fincas de unos kilometros enteros.

Uso: baja_fachadas.py E0km N0km E1km N1km [--solo N] [--pausa 1.1]
Se piden barajadas: el orden no dice que casa interesa. Una por segundo como mucho.
Guarda la foto en miradas/bajado/catastro_foto/<ref14>.jpg y, si no hay, un .no con lo que contesto.
"""
import argparse
import hashlib
import os
import pickle
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "guiones"))
import comun as c
from shapely.geometry import box

ap = argparse.ArgumentParser()
ap.add_argument("km", type=int, nargs=4)
ap.add_argument("--solo", type=int, default=0)
ap.add_argument("--pausa", type=float, default=1.1)
ap.add_argument("--junto", nargs="*", default=[], help="solo las fincas que dan a calles de estos tipos: primary secondary tertiary")
a = ap.parse_args()

# El pickle lo escribe nuestro propio lee_catastro.py en este ordenador; no viene de fuera.
s = pickle.load(open(os.path.join(c.BAJADO, "limpio", "catastro.pkl"), "rb"))
caja = box(a.km[0] * 1000 - c.E0, a.km[1] * 1000 - c.N0, a.km[2] * 1000 - c.E0, a.km[3] * 1000 - c.N0)
refs = sorted(r for r, b in s["edificios"].items() if b["g"].intersects(caja) and len(r) == 14)
if a.junto:                                          # las calles por las que mas se pasa, en toda la zona a la vez
    import json
    import shapely
    calles = shapely.STRtree([shapely.LineString(t["linea"]) for t in json.load(open(os.path.join(os.path.dirname(red.RAIZ), "datos", "red.json"), encoding="utf-8"))["tramos"] if t["tipo"] in a.junto])
    refs = [r for r in refs if calles.query((s["parcelas"].get(r) or s["edificios"][r])["g"], predicate="dwithin", distance=14).size]
random.Random(11).shuffle(refs)
if a.solo:
    refs = refs[:a.solo]
D = os.path.join(red.RAIZ, "bajado", "catastro_foto")
os.makedirs(D, exist_ok=True)
URL = "https://ovc.catastro.meh.es/OVCServWeb/OVCWcfLibres/OVCFotoFachada.svc/RecuperarFotoFachadaGet?ReferenciaCatastral="
bien = no = fallo = 0
t0 = time.time()
racha = 0
ultimo = 0.0
for n, r in enumerate(refs):
    dj, dn = os.path.join(D, r + ".jpg"), os.path.join(D, r + ".no")
    if os.path.exists(dj):
        bien += 1
        continue
    if os.path.exists(dn):
        no += 1
        continue
    falta = a.pausa - (time.monotonic() - ultimo)          # de una peticion a la siguiente, nunca menos de `pausa`
    if falta > 0:
        time.sleep(falta)
    ultimo = time.monotonic()
    cod, b, t = red.baja(URL + r, pausa=.1, plazo=40, reintentos=2)
    if cod == 200 and b[:2] == b"\xff\xd8":
        with open(dj, "wb") as f:
            f.write(b)
        bien += 1
        racha = 0
    elif cod in (200, 404) or (cod == 500 and b):
        with open(dn, "wb") as f:
            f.write(("%s %s %d\n" % (cod, t, len(b))).encode() + b[:600])
        no += 1
        racha = 0
    else:
        fallo += 1
        racha += 1
        print("falla", r, cod, t, b[:120], flush=True)
        if racha > 8:
            print("ocho fallos seguidos: espero 5 min", flush=True)
            time.sleep(300)
            racha = 0
    if n % 50 == 0:
        print("%d de %d: %d con foto, %d sin foto, %d fallos, %.0f s" % (n + 1, len(refs), bien, no, fallo, time.time() - t0), flush=True)
print("FIN", len(refs), bien, no, fallo, flush=True)
