# -*- coding: utf-8 -*-
"""Junta los r_NNN.json del vistazo en casas\\vistazo.json: {ref de 14: {ve, que, casa, tapia}}, con los colores ya en #rrggbb. Un fichero roto se salta y se dice.   python -I compila_vistazo.py"""
import json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
A = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(A); S = os.path.join(A, "vistazo")
P = json.load(open(os.path.join(R, "miradas", "paleta.json"), encoding="utf-8")); COL, FLO = P["colores"], P["flores"]
IND = json.load(open(os.path.join(S, "indice.json"), encoding="utf-8"))


def pinta(q, clave=""):
    """Cada nombre de color, por su numero. Las palabras que no son colores se quedan."""
    if isinstance(q, dict):
        return {k: (FLO.get(v, v) if k == "flor" else pinta(v, k)) for k, v in q.items()}
    if isinstance(q, list):
        return [pinta(v, clave) for v in q]
    if isinstance(q, str) and clave in ("pared", "pared2", "recerco", "color", "toldo", "toldo_alto", "tejadillo", "color_peto", "contraventana", "persiana", "reja", "teja", "pergola", "tela"):
        return COL.get(q, q)
    return q


DE = {}
for f in os.listdir(os.path.join(R, "datos", "edificios")):
    for e in json.load(open(os.path.join(R, "datos", "edificios", f), encoding="utf-8")):
        p = max(e["partes"], key=lambda q: (int(q.get("plantas") or 0), len(q["poligono"][0])), default=None)
        if p:
            c = p["poligono"][0]
            DE[e["id"][:14]] = ([round(sum(q[k] for q in c) / len(c), 1) for k in (0, 1)], max(int(q.get("plantas") or 1) for q in e["partes"]))
s, mal = {}, []
for k, refs in enumerate(IND):
    f = os.path.join(S, "r_%03d.json" % k)
    if not os.path.isfile(f):
        continue
    try:
        l = json.load(open(f, encoding="utf-8"))
    except ValueError as x:
        mal.append((k, str(x)[:80])); continue
    for q in l:
        i = int(q.get("i") or 0) - 1
        if 0 <= i < len(refs):
            sitio, plantas = DE.get(refs[i], (None, None))
            s[refs[i]] = {**pinta({"ve": q.get("ve"), "que": q.get("que"), "casa": q.get("casa"), "tapia": q.get("tapia")}), "sitio": sitio, "plantas": plantas}
t = os.path.join(A, "vistazo.json")
json.dump(s, open(t + ".%d" % os.getpid(), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
os.replace(t + ".%d" % os.getpid(), t)
print("%d casas vistas (%d enteras), %d con tapia; rotos: %s" % (len(s), sum(1 for q in s.values() if q["ve"] == 2 and q["casa"]), sum(1 for q in s.values() if (q["tapia"] or {}).get("se_ve")), mal))
