# -*- coding: utf-8 -*-
"""Todas las pruebas del anillo que no piden tarjeta, de una vez (unos 20 s). Sale con 0 si todo esta bien.
    python -I comprueba.py [--rompe]
Lista y ficheros, peso, escalon entre teselas, muros y arboles dentro de las calles, base vacia, paredes que no caben en 16 bits, y los textos de barrio.wgsl que anillo.ts sustituye.
El coche de prueba que recorre las calles es de fisica: drive-your-tesla/test/barrio_anillo.ts."""
import json
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import re
import subprocess
import sys

import numpy as np
sys.path[:0] = [_JUEGO + "/pipeline/lib"]
import pack  # noqa: E402
C = _RAIZ + "/"
J = _JUEGO + "/src/barrio/"
sys.stdout.reconfigure(encoding="utf-8")
mal = []
ROMPE = "--rompe" in sys.argv                                              # estropea a proposito, para ver que la prueba sabe fallar


def di(bien, que):
    print(("BIEN  " if bien else "MAL   ") + que, flush=True)
    if not bien:
        mal.append(que)


L = {tuple(t) for t in json.load(open(C + "mundo/indice_lejos.json", encoding="utf-8"))["teselas"]}
F = {k: {tuple(map(int, f[:-5].split("_"))): os.path.getsize(C + "mundo/" + k + "/" + f) / 1024 for f in os.listdir(C + "mundo/" + k) if f.endswith(".pack")} for k in ("anillo", "anillo_suelo")}
di(L == set(F["anillo"]) == set(F["anillo_suelo"]), "%d teselas en la lista y en las dos carpetas" % len(L))
v = F["anillo"]
g = sorted((k for k in v if v[k] > 120), key=lambda k: -v[k])
di(max(v.values()) <= 150, "peso: media %.0f KB, la mayor %.0f (tope 150); pasan de 120: %s" % (sum(v.values()) / len(v), max(v.values()), ", ".join("%d_%d %.0f" % (*k, v[k]) for k in g) or "ninguna"))

# ---- la altura en la raya
B = {}
for t in L:
    m, A = pack.read_pack(C + "mundo/anillo_suelo/%d_%d.pack" % t)
    b = np.asarray(A["z"], "u1")
    n = len(b) // 2
    d = b[:n].astype("i8") | b[n:].astype("i8") << 8
    d = ((d >> 1) ^ -(d & 1)).reshape(126, 126)
    z = m["zb"] + (np.cumsum(np.cumsum(d, 0), 1) & 65535) / 128
    if ROMPE and t == (0, 4):
        z = z + .05
    B[t] = (z[0], z[-1], z[:, 0], z[:, -1])
p, donde, n, pares = -1., None, 0, 0
for (x, y), (s, no, o, e) in B.items():
    for q, a, i in (((x + 1, y), e, 2), ((x, y + 1), no, 0)):
        if q in B:
            k = float(np.abs(a - B[q][i]).max())
            pares += 1
            n += k > .02
            if k > p:
                p, donde = k, ((x, y), q)
di(n == 0 and pares > 1500, "escalon entre teselas: %d rayas miradas; el mayor, %.2f cm (%s); con mas de 2 cm: %d" % (pares, p * 100, donde, n))

# ---- lo que se prueba aparte
for f, que in (("muros_en_calle.py", "nada con lo que se choque dentro de una calle"), ("base_vacia.py", "nada dentro de la base")):
    r = subprocess.run([sys.executable, "-I", C + "lejos/pruebas/" + f], capture_output=True, text=True, encoding="utf-8") if not ROMPE or f.startswith("base") else subprocess.run([sys.executable, "-I", C + "lejos/pruebas/" + f, "mundo", ".9", "--rompe"], capture_output=True, text=True, encoding="utf-8")
    cerca = [q for q in re.findall(r"a ([\d.]+) m del eje", r.stdout) if float(q) < 1.85]
    di(r.returncode == 0 if f.startswith("base") else not cerca and "0 fachadas" in r.stdout, que + ": " + " ".join(r.stdout.split("\n")[0].split()))

r = subprocess.run([sys.executable, "-I", C + "lejos/pruebas/remates.py"] + ["--rompe"] * ROMPE, capture_output=True, text=True, encoding="utf-8")
di(r.returncode == 0 and r.stdout.startswith("0 teselas"), "paredes que caben en 16 bits: " + r.stdout.split("\n")[0])

# ---- anillo.ts parte de barrio.wgsl: si alguien cambia alli estas lineas, el anillo no carga
s, w = open(J + "anillo.ts", encoding="utf-8").read(), open(J + "wgsl/barrio.wgsl", encoding="utf-8").read()
q = re.findall(r"cambia\('((?:[^'\\]|\\.)*)', '", s)
falta = [a for a in q if a not in w]
di(len(q) > 8 and not falta, "los %d textos de barrio.wgsl que anillo.ts sustituye siguen alli%s" % (len(q), "; FALTAN: " + " | ".join(falta) if falta else ""))
print("TODO BIEN" if not mal else "HAY %d MAL" % len(mal))
sys.exit(1 if mal else 0)
