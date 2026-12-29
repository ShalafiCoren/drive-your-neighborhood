# -*- coding: utf-8 -*-
"""La lista de fincas con casa de un rectángulo, por calles, para quien mira las fotos de fachada. Uso: python -I fincas.py x0 y0 x1 y1 salida.json"""
import os, sys, math, re, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c, calles as K
from shapely.geometry import box, Point, LineString
x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]
s, o = K.lee(); caja = box(x0, y0, x1, y1)
TIPOS = {"CL": "calle", "AV": "avenida", "PZ": "plaza", "RD": "ronda", "PS": "paseo", "CM": "camino", "CR": "carretera", "UR": "urbanizacion", "PJ": "pasaje", "TR": "travesia", "LG": "lugar", "PO": "poligono", "PR": "prolongacion", "GL": "glorieta"}
def llano(t):
    t = "".join(q for q in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(q))
    return re.sub(r"[^a-z0-9 ]", " ", t)
nombres = {}
for v in o["vias"].values():
    n = v["tags"].get("name")
    if n and "highway" in v["tags"]: nombres.setdefault(" ".join(w for w in llano(n).split() if w not in ("de", "del", "la", "las", "los", "el", "y")), n)
def bonito(n):
    if not n: return None
    p = n.split(" ", 1); q = TIPOS.get(p[0], p[0].lower()) + " " + (p[1] if len(p) > 1 else "")
    k = " ".join(w for w in llano(q).split() if w not in ("de", "del", "la", "las", "los", "el", "y"))
    return nombres.get(k) or nombres.get(k.split(" ", 1)[-1])
dirs = {}
for d in s["direcciones"]: dirs.setdefault(d["id"].split(".")[-1], []).append(d)
r = []
for ref, e in s["edificios"].items():
    ct = e["g"].centroid
    if not caja.contains(ct): continue
    dd = dirs.get(ref, []); pl = [p["plantas"] for p in s["partes"].get(ref, [])]
    par = s["parcelas"].get(ref)
    r.append({"ref": ref, "calle": bonito(dd[0]["calle"]) if dd else None, "calle_catastro": dd[0]["calle"] if dd else None, "numeros": sorted({d["num"] for d in dd if d["num"]}, key=lambda q: (len(q), q)),
              "x": round(ct.x, 1), "y": round(ct.y, 1), "tesela": c.nombre(*c.tesela(ct.x, ct.y)), "ano": e["ano"], "uso": (e["uso"] or "").split("_", 1)[-1], "plantas": max(pl or [0]), "viviendas": int(e["viviendas"] or 0),
              "parcela_m2": round(par["g"].area) if par else None})
r.sort(key=lambda q: (q["calle"] or q["calle_catastro"] or "~", int(re.sub(r"\D", "", (q["numeros"] or ["0"])[0]) or 0)))
c.guarda_json(sys.argv[5], r, indent=0)
from collections import Counter
print(len(r), "fincas;", sum(1 for q in r if not q["numeros"]), "sin número"); print(Counter((q["calle"], q["calle_catastro"]) for q in r).most_common(60))
print(Counter(q["viviendas"] for q in r).most_common(12))
