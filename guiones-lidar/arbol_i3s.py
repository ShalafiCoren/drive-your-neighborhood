# -*- coding: utf-8 -*-
"""Recorre el árbol de una capa I3S de nube de puntos y apunta los nodos que tocan un rectángulo UTM.

    python -I arbol_i3s.py CAPA_URL CARPETA E0 N0 E1 N1

Guarda cada página de nodos en CARPETA\\paginas y el resultado en CARPETA\\nodos.json. No baja puntos.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red                                                                        # noqa: E402
import numpy as np                                                                # noqa: E402
from pyproj import Transformer                                                    # noqa: E402


def pagina(url, carpeta, n):
    f = os.path.join(carpeta, "paginas", "%d.json" % n)
    if not os.path.exists(f):
        os.makedirs(os.path.dirname(f), exist_ok=True)
        for v in range(4):
            e, h, d = red.pide("%s/nodepages/%d?f=json" % (url, n))
            if e == 200 and d[:1] == b"{" and b'"nodes"' in d:
                open(f, "wb").write(d)
                break
            print("  página", n, "->", e, d[:150], flush=True)
        else:
            raise SystemExit("no llega la página %d" % n)
    return json.load(open(f, encoding="utf-8"))["nodes"]


def giro(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def caja(o):
    """Caja recta (xmin, ymin, xmax, ymax) que envuelve a la caja girada del nodo, en las coordenadas de la capa."""
    m = np.abs(giro(o["quaternion"])) @ np.array(o["halfSize"], float)
    c = o["center"]
    return c[0] - m[0], c[1] - m[1], c[0] + m[0], c[1] + m[1]


def main(url, carpeta, *r):
    e0, n0, e1, n1 = map(float, r)
    t = Transformer.from_crs(25830, 3857, always_xy=True)
    s = np.linspace(0, 1, 101)
    X, Y = t.transform(np.r_[e0 + (e1 - e0) * s, e0 + (e1 - e0) * s, np.full(101, e0), np.full(101, e1)],
                       np.r_[np.full(101, n0), np.full(101, n1), n0 + (n1 - n0) * s, n0 + (n1 - n0) * s])
    W, E, S, N = X.min(), X.max(), Y.min(), Y.max()
    print("rectángulo en Mercator: %.0f %.0f %.0f %.0f" % (W, S, E, N))
    cola, hojas, nivel, vistos = [0], [], 0, 0
    while cola:
        sig, usados = [], []
        for i in cola:
            nd = pagina(url, carpeta, i // 64)[i % 64]
            x0, y0, x1, y1 = caja(nd["obb"])
            vistos += 1
            if x0 > E or x1 < W or y0 > N or y1 < S:
                continue
            usados.append(nd)
            if nd.get("childCount"):
                sig += range(nd["firstChild"], nd["firstChild"] + nd["childCount"])
            else:
                hojas.append(dict(id=i, rec=nd.get("resourceId", i), n=nd["vertexCount"], caja=[x0, y0, x1, y1], nivel=nivel, z=nd["obb"]["center"][2]))
        print("nivel %d: miro %d, tocan %d, puntos %d, lado típico %.0f m" % (nivel, len(cola), len(usados), sum(u["vertexCount"] for u in usados),
              np.median([max(u["obb"]["halfSize"][:2]) * 2 for u in usados]) if usados else 0), flush=True)
        cola, nivel = sig, nivel + 1
    json.dump(dict(url=url, rect=[e0, n0, e1, n1], hojas=hojas), open(os.path.join(carpeta, "nodos.json"), "w"))
    print("hojas:", len(hojas), "| puntos en hojas:", sum(h["n"] for h in hojas), "| páginas leídas:", len(os.listdir(os.path.join(carpeta, "paginas"))))
    lon = np.array([h["n"] for h in hojas])
    if len(lon):
        print("puntos por hoja: min %d mediana %d max %d" % (lon.min(), np.median(lon), lon.max()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(*sys.argv[1:7])
