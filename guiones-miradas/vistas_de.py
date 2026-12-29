# -*- coding: utf-8 -*-
"""Donde ponerse para ver cada casa: paseo por las calles, mirando de frente a cada acera.

Junta los frentes seguidos de la misma acera y los cubre con las vistas justas (64 grados de campo: a 6 m se ven 7,5 m de tapia).
Uso: vistas_de.py SALIDA.json [calle1 calle2 ...]      sin calles: todas
Solo fincas con casa. Cada vista dice que fincas coge.
"""
import collections
import json
import math
import os
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red

CAMPO = 64.0


def llano(t):
    return "".join(ch for ch in unicodedata.normalize("NFD", t or "") if unicodedata.category(ch) != "Mn").lower()


def frentes(b):
    for k, v in b.items():
        if not v["ocupa"]:
            continue
        for f in v["frentes"]:
            if f["largo"] < 2.0 or not f["da"] or not f["calle"] or f["al_eje"] > 17:
                continue
            (x0, y0), (x1, y1) = f["linea"]
            L = math.dist(*f["linea"])
            u = ((x1 - x0) / L, (y1 - y0) / L)
            yield {"ref": k, "f": f["nombre"], "calle": f["calle"], "p": (x0, y0), "q": (x1, y1), "L": L, "u": u, "n": (u[1], -u[0]), "d": f["al_eje"]}


def grupos(fr):
    """Frentes seguidos (final de uno = principio del otro) y casi en linea, de la misma calle."""
    libres = list(fr)
    while libres:
        g = [libres.pop(0)]
        cambia = True
        while cambia:
            cambia = False
            for o in list(libres):
                if o["calle"] != g[0]["calle"]:
                    continue
                recto = o["u"][0] * g[0]["u"][0] + o["u"][1] * g[0]["u"][1] > .985
                if recto and math.dist(g[-1]["q"], o["p"]) < 1.2:
                    g.append(o)
                elif recto and math.dist(o["q"], g[0]["p"]) < 1.2:
                    g.insert(0, o)
                else:
                    continue
                libres.remove(o)
                cambia = True
        yield g


def vistas(b, calles=()):
    fr = [f for f in frentes(b) if not calles or any(c in llano(f["calle"]) for c in calles)]
    sal = []
    for g in grupos(fr):
        a, z = g[0]["p"], g[-1]["q"]
        L = math.dist(a, z)
        u = ((z[0] - a[0]) / L, (z[1] - a[1]) / L)
        n = (u[1], -u[0])
        d = sorted(f["d"] for f in g)[len(g) // 2]
        d = min(max(d, 5.8), 11.0)                 # el coche va por su carril: nunca pegado a la tapia
        cubre = 2 * d * math.tan(math.radians(CAMPO / 2)) * .88
        m = max(1, math.ceil((L - .3 * cubre) / cubre))
        for i in range(m):
            s = L * (i + .5) / m
            px, py = a[0] + u[0] * s, a[1] + u[1] * s
            coge = []
            for f in g:
                s0 = (f["p"][0] - a[0]) * u[0] + (f["p"][1] - a[1]) * u[1]
                s1 = (f["q"][0] - a[0]) * u[0] + (f["q"][1] - a[1]) * u[1]
                if min(s1, s + cubre / 2) - max(s0, s - cubre / 2) > .5:
                    coge.append(f["ref"] + ":" + f["f"])
            sal.append({"n": "", "calle": g[0]["calle"], "x": round(px + n[0] * d, 2), "y": round(py + n[1] * d, 2),
                        "a": [round(px, 2), round(py, 2)], "cabeceo": -7 if d < 8 else -3, "coge": coge, "s": round(px * .5 + py * .87)})
    sal.sort(key=lambda q: (llano(q["calle"]), q["s"]))
    cuenta = collections.Counter()
    for q in sal:
        c = llano(q["calle"])
        for t in ("calle ", "avenida ", "islas ", "isla ", "del ", "de ", " "):
            c = c.replace(t, "")
        c = c[:10]
        cuenta[c] += 1
        q["n"] = "%s_%03d" % (c, cuenta[c])
        del q["s"]
    return sal


if __name__ == "__main__":
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    v = vistas(b, [llano(c) for c in sys.argv[2:]])
    json.dump(v, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(v), "vistas")
    print(collections.Counter(q["calle"] for q in v).most_common(60))
    vistas_ref = {c.split(":")[0] for q in v for c in q["coge"]}
    con = [k for k, w in b.items() if w["ocupa"]]
    print(len(vistas_ref), "fincas con vista de", len(con), "con casa. Sin vista:", [k for k in con if k not in vistas_ref][:40])
