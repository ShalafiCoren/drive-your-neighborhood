# -*- coding: utf-8 -*-
"""¿Tiene tejado cada casa que lo lleva en el dato? Mira los triangulos de teja que caen dentro de cada parte. Sale con 1 si falta mas de una de cada cien.
Nacio el 23-dic: 1.655 de 2.936 estaban sin tejado porque el recorte de los faldones se hacia junto al origen del mapa; desde lejos quedaba la cumbrera en el aire.
python -I prueba_tejados.py [3_-2 ...]"""
import json, os, sys
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import numpy as np, shapely
from shapely.geometry import Polygon
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _JUEGO + "/pipeline/lib")
import pack
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.join(os.path.dirname(A), "datos", "edificios"); solo = sys.argv[1:]; tot, mal = 0, []
for f in sorted(os.listdir(D)):
    t = f[:-5]; p = os.path.join(A, "teselas", t + "_c.pack")
    if solo and t not in solo or not os.path.isfile(p): continue
    m, a = pack.read_pack(p); V, I = a.get("casas_vb"), a.get("casas_ib")
    if V is None: continue
    I = I.reshape(-1, 3); P = V[:, :12].copy().view("<f4").reshape(-1, 3).astype(float); T = P[I[V[I[:, 0], 28] == 3]][:, :, :2]
    ar = abs((T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 1, 1] - T[:, 0, 1]) * (T[:, 2, 0] - T[:, 0, 0])) / 2; c = T.mean(1)
    for e in json.load(open(os.path.join(D, f), encoding="utf-8")):
        fi = os.path.join(os.path.dirname(A), "datos", "fichas", str(e["id"]) + ".json"); fi = json.load(open(fi, encoding="utf-8")) if os.path.isfile(fi) else {}
        if fi.get("tejado") == "plano" or fi.get("viviendas"): continue
        for q in e["partes"]:
            if q.get("tejado") in (None, "plano"): continue
            g = Polygon(q["poligono"][0], q["poligono"][1:]).buffer(0)
            if g.area < 12: continue
            tot += 1; s = float(ar[shapely.contains_xy(g, c[:, 0], c[:, 1])].sum())
            if s < g.area * .5: mal.append((t, e["id"][:7], round(g.area), round(s), [round(v) for v in g.centroid.coords[0]]))
print("%d partes con tejado en el dato; %d sin el en el modelo" % (tot, len(mal))); print(*mal[:8], sep="\n"); sys.exit(1 if len(mal) > tot * .01 else 0)
