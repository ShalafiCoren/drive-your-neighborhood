# -*- coding: utf-8 -*-
"""La altura del terreno del mapa alrededor de un punto, para que un guion de Blender ponga su suelo justo encima.

    python altura_de.py rotonda_palmera 500.8 -527.1 9.5        -> mirar\\z_rotonda_palmera.json   (anillos cada 25 cm, 72 rumbos)
"""
import json
import math
import os
import sys

import numpy as np

B = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(B, "mundo"))
import haz_teselas as h  # noqa: E402

i, x, y, R = sys.argv[1], *map(float, sys.argv[2:5])
Z = h.Terreno()
r = np.arange(0, R + .01, .25)
a = np.radians(np.arange(72) * 5.)
q = np.array([np.asarray(Z.acera(x + k * np.sin(a), y + k * np.cos(a)), float) for k in r])
w = np.array([np.asarray(Z(x + k * np.sin(a), y + k * np.cos(a)), float) for k in r])
with open(os.path.join(B, "sitios", "mirar", "z_%s.json" % i), "w") as f:
    json.dump(dict(centro=[x, y], r=r.tolist(), acera=np.round(q, 3).tolist(), terreno=np.round(w, 3).tolist()), f)
for k in range(0, len(r), 3):
    print("%.2f m   acera %.2f a %.2f   terreno %.2f a %.2f" % (r[k], q[k].min(), q[k].max(), w[k].min(), w[k].max()))
