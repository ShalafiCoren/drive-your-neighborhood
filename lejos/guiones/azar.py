# -*- coding: utf-8 -*-
"""Fotos desde el asiento en sitios elegidos al azar por las calles del anillo, para juzgarlo sin escoger lo bonito.
    python -I azar.py [semilla=1] [cuantas=12]      -> registros/lejos/azar_<semilla>.jpg"""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import json
import math
import random
import subprocess
import sys
C = _RAIZ + "/"
s, n = int(sys.argv[1]) if len(sys.argv) > 1 else 1, int(sys.argv[2]) if len(sys.argv) > 2 else 12
r = random.Random(s)
T = json.load(open(C + "datos/red.json", encoding="utf-8"))["tramos"]
hay = {tuple(t) for t in json.load(open(C + "mundo/indice_lejos.json", encoding="utf-8"))["teselas"]}
largo = lambda q: sum(math.dist(a, b) for a, b in zip(q["linea"][:-1], q["linea"][1:]))
P = [q for q in T if q["firme"] != "tierra" and largo(q) > 25]
v, m = [], [largo(q) for q in P]
while len(v) < n:
    q = r.choices(P, m)[0]
    k = r.randrange(len(q["linea"]) - 1)
    a, b = q["linea"][k], q["linea"][k + 1]
    u = r.random()
    x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
    if (math.floor(x / 250), math.floor(y / 250)) not in hay or math.dist(a, b) < 1:
        continue
    d = math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360
    w = max(0, q["ancho"] / 2 - 1.7) if q["sentido"] == 0 else 0            # por la derecha
    v.append("z%d%02d=%.1f,%.1f,%.1f,1.25,3,75" % (s, len(v), x + math.cos(math.radians(d)) * w, y - math.sin(math.radians(d)) * w, d))
print(" ".join(v))
subprocess.run([sys.executable, "-I", C + "lejos/guiones/mira.py", "w=1120", "h=630", "espera=14", "hoja=azar_%d" % s, *v], stdout=subprocess.DEVNULL)
