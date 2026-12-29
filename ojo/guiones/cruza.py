# -*- coding: utf-8 -*-
"""Paredes de la zona de fuera que CRUZAN una calle: el trozo de pared corta la línea del eje. No mira distancias al eje, que fuera no va por el medio.
    python -I cruza.py VERSION SALIDA.json [VERSION_ANTERIOR] [solo=tx_ty,tx_ty]     con la anterior, dice además qué cruces han desaparecido"""
import gzip
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import numpy as np  # noqa: E402

args = [a for a in sys.argv[1:] if "=" not in a]
solo = next((set(a[5:].split(",")) for a in sys.argv if a.startswith("solo=")), None)
TIPOS = {"u8": np.uint8, "u16": np.uint16, "f32": np.float32, "u32": np.uint32}
CALLE = ("motorway", "trunk", "primary", "secondary", "tertiary", "residential", "living_street", "unclassified", "road")


def lee(f):
    b = open(f, "rb").read()
    n = int.from_bytes(b[4:8], "little")
    h = json.loads(b[8:8 + n])
    r = {}
    for k, v in h["arrays"].items():
        q = b[8 + n + v["offset"]:8 + n + v["offset"] + v["bytes"]]
        r[k] = np.frombuffer(gzip.decompress(q) if v["codec"] == "gz" else q, TIPOS[v["dtype"]])
    return h["meta"], r


def filas16(b, c, suma=True):
    t = len(b) // 2
    e = b[:t].astype(np.int64) | b[t:].astype(np.int64) << 8
    d = ((e >> 1) ^ -(e & 1)).reshape(c, t // c)
    return ((np.cumsum(d, 1) if suma else d) & 65535).T


def filas8(b, c):
    return (np.cumsum(b.astype(np.int64).reshape(c, len(b) // c), 1) & 255).T


def paredes(f, tx, ty):
    m, a = lee(f)
    s = filas16(a["m_p"], 4, False)                          # salto desde el q de antes hasta p, y de p a q
    s = ((s + 32768) & 65535) - 32768
    q = np.cumsum(s[:, :2] + s[:, 2:], 0)
    p = q - s[:, 2:]
    p, q = ((x & 65535) / 128 - 128 for x in (p, q))
    z, b = filas16(a["m_z"], 6), filas8(a["m_b"], 7)
    return np.concatenate([p + [tx * 250, ty * 250], q + [tx * 250, ty * 250]], 1), z[:, 0] / 128, b[:, 6]


def cruces(ver):
    B = _RAIZ + "/listo/%s/barrio/" % ver
    T = [t for t in json.load(open(B + "suelo/red.json", encoding="utf-8"))["tramos"] if t["tipo"].startswith(CALLE) and not t.get("tunel")]
    E = np.array([(*a[:2], *b[:2], i) for i, t in enumerate(T) for a, b in zip(t["linea"], t["linea"][1:])])
    r = []
    for tx, ty in [x[:2] for x in json.load(open(B + "indice_lejos.json", encoding="utf-8"))["teselas"]]:
        if solo and "%d_%d" % (tx, ty) not in solo:
            continue
        W, alto, clase = paredes(B + "anillo/%d_%d.pack" % (tx, ty), tx, ty)
        x0, y0 = tx * 250 - 140, ty * 250 - 140
        e = E[(np.maximum(E[:, 0], E[:, 2]) > x0) & (np.minimum(E[:, 0], E[:, 2]) < x0 + 530) & (np.maximum(E[:, 1], E[:, 3]) > y0) & (np.minimum(E[:, 1], E[:, 3]) < y0 + 530)]
        if not len(e) or not len(W):
            continue
        d = W[:, 2:] - W[:, :2]
        for ax, ay, bx, by, i in e:
            ex, ey = bx - ax, by - ay
            den = d[:, 0] * ey - d[:, 1] * ex
            with np.errstate(divide="ignore", invalid="ignore"):
                u = ((ax - W[:, 0]) * ey - (ay - W[:, 1]) * ex) / den
                v = ((ax - W[:, 0]) * d[:, 1] - (ay - W[:, 1]) * d[:, 0]) / den
            for k in np.nonzero((np.abs(den) > 1e-6) & (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1))[0]:
                t = T[int(i)]
                r.append(dict(x=round(float(ax + v[k] * ex), 1), y=round(float(ay + v[k] * ey), 1), clase=int(clase[k]), alto=round(float(alto[k]), 1), largo=round(float(np.hypot(*d[k])), 1), tipo=t["tipo"], puente=t.get("puente"), capa=t.get("capa"), tesela="%d_%d" % (tx, ty)))
    return r


def sitios(r):
    g = []
    for q in r:
        s = next((s for s in g if math.dist((q["x"], q["y"]), (s[0]["x"], s[0]["y"])) < 14), None)
        s.append(q) if s else g.append([q])
    return g


a = cruces(args[0])
g = sitios(a)
json.dump([s[0] for s in g], open(args[1], "w"))
print(args[0], "·", len(a), "trozos de pared cortan un eje ·", len(g), "sitios")
for s in g[:60]:
    print("   (%.1f, %.1f) %s · %s · %d trozos, alto %.1f m, clase %s" % (s[0]["x"], s[0]["y"], s[0]["tesela"], s[0]["tipo"], len(s), max(q["alto"] for q in s), sorted({q["clase"] for q in s})))
if len(args) > 2:
    h = [s for s in sitios(cruces(args[2])) if not any(math.dist((s[0]["x"], s[0]["y"]), (q["x"], q["y"])) < 14 for q in a)]
    print("   quitados desde", args[2] + ":", len(h), [(s[0]["x"], s[0]["y"], s[0]["tesela"], s[0]["tipo"]) for s in h][:40])
    json.dump([s[0] for s in h], open(args[1].replace(".json", "_quitados.json"), "w"))
