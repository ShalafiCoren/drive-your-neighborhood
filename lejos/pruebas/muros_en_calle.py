# -*- coding: utf-8 -*-
"""Ningun muro, fachada ni objeto fijo del anillo dentro de una calle.
    python -I muros_en_calle.py [CARPETA=mundo] [margen=0.9] [--rompe]
Mira cada tramo de red.json: a menos de (medio ancho - margen) de su eje no puede haber nada con lo que se choque. --rompe corre la red ocho metros, para ver que la prueba sabe fallar."""
import json
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys

import numpy as np
import shapely
from shapely.geometry import LineString
sys.path[:0] = [_JUEGO + "/pipeline/lib"]
import pack  # noqa: E402

CASA = _RAIZ + "/"


def filas16(b, c):
    b = np.asarray(b, "u1")
    n = len(b) // 2
    v = b[:n].astype("i4") | b[n:].astype("i4") << 8
    v = (v >> 1) ^ -(v & 1)
    return np.cumsum(v.reshape(c, -1), 1).T & 65535


def filas(b, c):
    return (np.cumsum(np.asarray(b, "u1").reshape(c, -1).astype("i4"), 1) & 255).T


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = [q for q in sys.argv[1:] if not q.startswith("--")]
    base = CASA + "mundo/" + (a[0] + "/" if a and a[0] != "mundo" else "")
    margen = float(a[1]) if len(a) > 1 else .9
    red = json.load(open(CASA + "datos/red.json", encoding="utf-8"))["tramos"]
    d = 8. if "--rompe" in sys.argv else 0.
    G = [LineString(np.array(q["linea"]) + d) for q in red]
    W = np.array([float(q["ancho"]) / 2 for q in red])
    arbol = shapely.STRtree(G)
    P, K, T = [], [], []
    O = []
    for f in sorted(os.listdir(base + "anillo_suelo")):
        if not f.endswith(".pack"):
            continue
        m, A = pack.read_pack(base + "anillo_suelo/" + f)
        x0, y0 = m["tesela"][0] * 250 - 128, m["tesela"][1] * 250 - 128
        w, n, k = filas16(A["w_xy"], 2) / 128. + (x0, y0), np.asarray(A["w_n"]).view("<u2"), filas(A["w_k"], 2)
        o = 0
        for c in n:
            for i in range(o, o + c - 1):
                P.append([w[i], w[i + 1]]), K.append(k[i, 0]), T.append(f[:-5])
            o += c
        q = filas16(A["o_xy"], 2) / 128. + (x0, y0)
        O += [(x, y, f[:-5]) for x, y in q]
    g = shapely.linestrings(np.array(P))
    i, j = arbol.query(g, predicate="dwithin", distance=float(W.max()))
    e = shapely.distance(g[i], np.array(G, object)[j])
    m = e < W[j] - margen
    r = {}
    for a_, b, c in zip(i[m], j[m], e[m]):
        if a_ not in r or c < r[a_][0]:
            r[a_] = (float(c), int(b))
    n = np.array([K[q] for q in r]) if r else np.zeros(0)
    print("%d paredes miradas en %d teselas: %d muros, %d vallas y %d fachadas a mas de %.1f m por dentro" % (len(P), len(set(T)), (n == 0).sum(), (n == 1).sum(), (n == 2).sum(), margen))
    for q in sorted(r, key=lambda q: r[q][0])[:25]:
        c = np.mean(P[q], 0)
        print("   (%.0f, %.0f) %s clase %d a %.2f m del eje; tramo %d %s, ancho %.1f" % (*c, T[q], K[q], r[q][0], r[q][1], red[r[q][1]]["tipo"], red[r[q][1]]["ancho"]))
    p = shapely.points(np.array([q[:2] for q in O]))
    i, j = arbol.query(p, predicate="dwithin", distance=float(W.max()))
    m = shapely.distance(p[i], np.array(G, object)[j]) < W[j] - margen
    print("%d objetos: %d dentro de una calle" % (len(O), len(set(i[m]))), [tuple(round(v) for v in O[q][:2]) for q in sorted(set(i[m]))[:12]])
    return len(r) + len(set(i[m]))


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
