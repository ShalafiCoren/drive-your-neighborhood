# -*- coding: utf-8 -*-
"""Baja OpenStreetMap de un rectángulo de kilómetros enteros. Uso: python -I baja_osm.py [r1|r3]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json
import urllib.parse
import comun as c
from pyproj import Transformer

cual = sys.argv[1] if len(sys.argv) > 1 else "r3"
r = c.R1 if cual == "r1" else c.R3
t = Transformer.from_crs(c.EPSG, 4326, always_xy=True)
xs, ys = zip(*[t.transform(e, n) for e in (r[0], r[2]) for n in (r[1], r[3])])
caja = "%.4f,%.4f,%.4f,%.4f" % (min(ys), min(xs), max(ys), max(xs))
print("caja", caja)
q = "[out:json][timeout:180][maxsize:1073741824];(nwr(%s););out body;>;out skel qt;" % caja
SITIOS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter", "https://overpass.private.coffee/api/interpreter"]
for s in SITIOS:
    d = c.baja(s, os.path.join(c.BAJADO, "osm", "osm_%s.json" % cual), datos=urllib.parse.urlencode({"data": q}).encode(), tope=300, minimo=20000,
               vale=lambda b: b.lstrip()[:1] == b"{" and b'"elements"' in b, intentos=2, cabeceras={"Content-Type": "application/x-www-form-urlencoded"})
    if d:
        j = json.load(open(d, encoding="utf-8"))
        n = {}
        for e in j["elements"]:
            n[e["type"]] = n.get(e["type"], 0) + 1
        print(s, os.path.getsize(d) >> 10, "KB", n, j.get("osm3s"))
        break
else:
    sys.exit("ningún espejo ha contestado")
