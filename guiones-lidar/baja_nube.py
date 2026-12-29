# -*- coding: utf-8 -*-
"""Baja los trozos (nodos hoja) de la nube I3S que tocan un rectángulo UTM, del centro hacia fuera.

    python -I baja_nube.py CARPETA E0 N0 E1 N1 [--que 0,8,32] [--tope N]

--que: 0 = coordenadas, 8 = clase, 32 = retornos, 2 = intensidad, 4 = color. Por defecto 0,8,32.
Lo que ya está en disco no se pide. Una petición cada 1,5 s (red.py).
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red                                                                        # noqa: E402
import lepcc                                                                      # noqa: E402
import numpy as np                                                                # noqa: E402
from pyproj import Transformer                                                    # noqa: E402


def elige(carpeta, e0, n0, e1, n1):
    d = json.load(open(os.path.join(carpeta, "nodos.json"), encoding="utf-8"))
    t = Transformer.from_crs(3857, 25830, always_xy=True)
    sale = []
    for h in d["hojas"]:
        x0, y0, x1, y1 = h["caja"]
        E, N = t.transform([x0, x1, x0, x1], [y0, y0, y1, y1])
        if min(E) <= e1 and max(E) >= e0 and min(N) <= n1 and max(N) >= n0:
            h["d"] = max(abs(sum(E) / 4 - (e0 + e1) / 2), abs(sum(N) / 4 - (n0 + n1) / 2))
            sale.append(h)
    return d["url"], sorted(sale, key=lambda h: h["d"])


def sirve(que, b, n):
    if que == 0:
        try:
            return len(lepcc.xyz(b, comprueba=True)[0]) == n
        except Exception as e:                                                    # se cuenta como fallo y se vuelve a pedir
            print("   xyz malo:", e, flush=True)
            return False
    return len(b) == n if que in (8, 16, 32) else len(b) > 0


def main(a):
    que, tope = [0, 8, 32], None
    if "--que" in a:
        i = a.index("--que")
        que = [int(v) for v in a[i + 1].split(",")]
        del a[i:i + 2]
    if "--tope" in a:
        i = a.index("--tope")
        tope = int(a[i + 1])
        del a[i:i + 2]
    carpeta = a[0]
    url, hojas = elige(carpeta, *map(float, a[1:5]))
    dest = os.path.join(carpeta, "nodos")
    os.makedirs(dest, exist_ok=True)
    falta = [(h, q) for h in hojas for q in que if not os.path.exists(os.path.join(dest, "%d_%d.bin" % (h["id"], q)))]
    print("trozos: %d, puntos: %d, peticiones: %d, tiempo previsto: %.0f min" % (len(hojas), sum(h["n"] for h in hojas), len(falta), len(falta) * 1.55 / 60), flush=True)
    t0, malos, bytes_ = time.time(), 0, 0
    for k, (h, q) in enumerate(falta[:tope]):
        r = h["rec"]
        u = "%s/nodes/%s/geometries/0" % (url, r) if q == 0 else "%s/nodes/%s/attributes/%d" % (url, r, q)
        for v in range(4):
            e, c, b = red.pide(u)
            if e == 200 and sirve(q, b, h["n"]):
                f = os.path.join(dest, "%d_%d.bin" % (h["id"], q))
                open(f + ".parte", "wb").write(b)
                os.replace(f + ".parte", f)
                bytes_ += len(b)
                break
            print("   ", h["id"], q, "->", e, len(b), "esperaba", h["n"], b[:80], flush=True)
            time.sleep(3 * (v + 1))
        else:
            malos += 1
            if malos > 15:
                raise SystemExit("demasiados fallos seguidos; paro")
        if k % 50 == 49:
            print("  %d de %d, %.1f MB, %.0f min, fallos %d" % (k + 1, len(falta), bytes_ / 1e6, (time.time() - t0) / 60, malos), flush=True)
    print("FIN: %.1f MB, fallos %d, %.1f min" % (bytes_ / 1e6, malos, (time.time() - t0) / 60), flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
