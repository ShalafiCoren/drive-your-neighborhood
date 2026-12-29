# -*- coding: utf-8 -*-
"""Guarda DESDE DONDE se leyo cada frente (que parada, a que distancia), para que una parada nueva no cambie de sitio lo que ya estaba situado.

Lo de detras de la tapia (casa, plantas, chimeneas) se coloca con la distancia a la camara desde la que se leyo. Si despues se pasea por al lado, `alzado`
elegiria la parada nueva y lo moveria. Se guarda en miradas/desde/fija.json, y corta.py lo mete en cada ficha.

Uso: fija.py [--textos CARPETA] [--sin PREFIJO,PREFIJO] [--otra-vez REF ...]
  --textos  de donde leer la linea `L` con la que se leyo (si no, miradas/calles)
  --sin     paradas que no existian cuando se leyo
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alzado as A
import compila
import red

CARPETA = os.path.join(red.RAIZ, "calles")
SALE = os.path.join(red.RAIZ, "desde", "fija.json")


def lineas(carpeta):
    """{(ref, frente): linea} de las `L` de los textos."""
    s = {}
    for f in glob.glob(os.path.join(carpeta, "*.txt")):
        ref = fr = None
        for l in open(f, encoding="utf-8"):
            q = l.split()
            if not q:
                continue
            if q[0] == "##":
                ref, fr = q[1], "A"
            elif q[0] == "f" and ref:
                fr = q[1]
            elif q[0] == "L" and ref:
                s[ref, fr] = [[float(v) for v in p.split(",")] for p in q[1:3]]
    return s


if __name__ == "__main__":
    a = sys.argv[1:]
    op = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    fuera = tuple(t for t in (op("--sin") or "").split(",") if t)
    otra = tuple(a[a.index("--otra-vez") + 1:]) if "--otra-vez" in a else ()
    lin = lineas(op("--textos", CARPETA))
    m = A.miradas()
    for k in list(m):
        if fuera and k.startswith(fuera):
            del m[k]
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    d = {}
    ya = set(A.junta_calles("desde"))
    n = 0
    for f in sorted(glob.glob(os.path.join(red.RAIZ, "fichas", "*.json"))):
        x = json.load(open(f, encoding="utf-8"))
        r = x["id"]
        fr = {q["nombre"]: q for q in (b.get(r) or {}).get("frentes", [])}
        for k, q in (x.get("frentes") or {}).items():
            c = r + ":" + k
            if q.get("sin_dato") or (c in ya and r[:7] not in otra):
                continue
            l = lin.get((r[:7], k)) or (fr[k]["linea"] if k in fr else None)
            if not l:
                continue
            v = compila.Camaras({"linea": l}).vista
            if v:
                d[c] = [[round(float(t), 3) for t in w] for w in v]
                n += 1
    os.makedirs(os.path.dirname(SALE), exist_ok=True)
    # Puede haber otra persona fijando otra calle: se vuelve a leer justo antes de escribir y solo se ponen las nuevas.
    t = json.load(open(SALE, encoding="utf-8")) if os.path.exists(SALE) else {}
    t.update(d)
    with open(SALE + ".%d" % os.getpid(), "w", encoding="utf-8", newline="\n") as h:
        json.dump(t, h, ensure_ascii=False, indent=0)
    os.replace(SALE + ".%d" % os.getpid(), SALE)
    print("fijados", n, "de", len(t))
