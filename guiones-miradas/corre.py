# -*- coding: utf-8 -*-
"""Mover tapias: corre un frente D metros hacia la calle (+) o hacia dentro (-) y lo escribe en su texto de miradas/calles, como linea `L`.

Lo mide barrio-datos en la foto aerea (el pie de la tapia); la calle y las casas de alrededor se ajustan despues a esa linea.

Uso: corre.py 3179308:A=-.9 3178602:A=.6 ...        (se escribe siempre desde la linea que haya: la `L` si ya tiene, o la del Catastro)
"""
import glob
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red


def donde(ref):
    """(fichero, texto, principio, fin) del bloque de esa finca."""
    for f in sorted(glob.glob(os.path.join(red.RAIZ, "calles", "*.txt"))):
        s = open(f, encoding="utf-8").read()
        m = re.search(r"^## %s\b.*$" % ref, s, re.M)
        if m:
            j = re.search(r"^(## |#c ----)", s[m.end():], re.M)
            return f, s, m.start(), m.end() + j.start() if j else len(s)
    return None


def corre(ref, fr, d, b):
    q = donde(ref)
    if not q:
        return "%s: no esta en ningun texto" % ref
    f, s, i, j = q
    t = s[i:j].split("\n")
    k = next((n for n, l in enumerate(t) if l.split()[:2] == ["f", fr]), None)
    if k is None:
        # sin `f`, los tramos son del frente A: se abre delante del primer tramo
        k = next((n for n, l in enumerate(t) if l[:2] in ("t ", "e ")), None) if fr == "A" else None
        if k is None:
            return "%s: no tiene frente %s" % (ref, fr)
        t.insert(k, "f A")
    if t[k + 1].startswith("L "):
        a, c = [[float(v) for v in p.split(",")] for p in t[k + 1].split()[1:3]]
        t.pop(k + 1)
    else:
        v = next(v for r, v in b.items() if r.startswith(ref))
        a, c = next(z["linea"] for z in v["frentes"] if z["nombre"] == fr)
    L = math.dist(a, c)
    n = ((c[1] - a[1]) / L, -(c[0] - a[0]) / L)              # hacia la calle
    a, c = [(p[0] + n[0] * d, p[1] + n[1] * d) for p in (a, c)]
    t.insert(k + 1, "L %.2f,%.2f %.2f,%.2f" % (*a, *c))
    r = s[:i] + "\n".join(t) + s[j:]
    open(f, "w", encoding="utf-8", newline="\n").write(r)
    return "%s %s %+.2f  %s  (%s)" % (ref, fr, d, t[k + 1], os.path.basename(f))


if __name__ == "__main__":
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    for a in sys.argv[1:]:
        z, d = a.split("=")
        r, fr = z.split(":")
        print(corre(r, fr, float(d), b))
