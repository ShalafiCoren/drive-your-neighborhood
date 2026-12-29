# -*- coding: utf-8 -*-
"""Busca en los datos publicados lo que está plantado en medio de la calzada: paredes, coches aparcados, farolas, contenedores, árboles. No decide: da los sitios donde mirar.
    python -I enmedio.py VERSION [SALIDA.json] [hondo=0.9]
SOLO la zona de cerca: allí se mide contra el borde de la calzada que pisa el coche (cada 25 cm, un número por centímetro).
Fuera no vale: el eje de red.json no va por el medio de la calle, y el 23-dic dio por malos 346 trozos de pared y 346 coches que estaban bien.
Para fuera: cruza.py (paredes que cortan una calle) y muros_fuera.mjs (lo que hay dentro de la calzada que pisa el coche)."""
import gzip
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import numpy as np  # noqa: E402

ver = sys.argv[1]
sal = next((a for a in sys.argv[2:] if a.endswith(".json")), None)
HONDO = float(next((a[6:] for a in sys.argv[2:] if a.startswith("hondo=")), .9))
B = _RAIZ + "/listo/%s/barrio/" % ver
TIPOS = {"u8": np.uint8, "u16": np.uint16, "u32": np.uint32, "i16": np.int16, "i32": np.int32, "f32": np.float32}


def pack(f):
    b = open(f, "rb").read()
    n = int.from_bytes(b[4:8], "little")
    h = json.loads(b[8:8 + n])
    base = 8 + n
    r = {}
    for k, v in h["arrays"].items():
        q = b[base + v["offset"]:base + v["offset"] + v["bytes"]]
        if v["codec"] == "gz":
            q = gzip.decompress(q)
        r[k] = np.frombuffer(q, TIPOS[v["dtype"]]).reshape(v["shape"])
    return h["meta"], r


def base_de(f):
    """el principio de los datos: puede ir alineado"""
    b = open(f, "rb").read(16)
    return 8 + int.from_bytes(b[4:8], "little")


zz = lambda e: (e >> 1) ^ -(e & 1)


def filas16(b, c):
    t = len(b) // 2
    e = b[:t].astype(np.int64) | b[t:].astype(np.int64) << 8
    d = ((e >> 1) ^ -(e & 1)).reshape(c, t // c)
    return (np.cumsum(d, 1) & 65535).T


def filas8(b, c):
    return (np.cumsum(b.astype(np.int64).reshape(c, len(b) // c), 1) & 255).T


cer = [tuple(t[:2]) for t in json.load(open(B + "indice.json", encoding="utf-8"))["teselas"]]
lej = []                                                     # fuera, no: ver arriba
red = json.load(open(B + "suelo/red.json", encoding="utf-8"))["tramos"]
COCHE = ("motorway", "trunk", "primary", "secondary", "tertiary", "residential", "living_street", "unclassified", "service", "road")
E = []                                                       # ejes: x0 y0 x1 y1 ancho
for t in red:
    if t["tipo"].startswith(COCHE):
        l = t["linea"]
        for a, b in zip(l, l[1:]):
            E.append((a[0], a[1], b[0], b[1], t["ancho"], 1 if t["tipo"].startswith("service") else 0))
E = np.array(E, np.float64)
C = {}                                                       # los ejes por casillas de 25 m
for i, (x0, y0, x1, y1, *_r) in enumerate(E):
    n = max(1, int(math.hypot(x1 - x0, y1 - y0) // 10) + 1)
    for k in range(n + 1):
        C.setdefault((int((x0 + (x1 - x0) * k / n) // 25), int((y0 + (y1 - y0) * k / n) // 25)), set()).add(i)


def eje(x, y):
    """lo que falta hasta el borde según el eje más cercano: metros dentro de la calzada (negativo, fuera), y si es de servicio"""
    m, s = -99, 0
    for i in range(-1, 2):
        for j in range(-1, 2):
            for q in C.get((int(x // 25) + i, int(y // 25) + j), ()):
                x0, y0, x1, y1, w, v = E[q]
                dx, dy = x1 - x0, y1 - y0
                u = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy + 1e-9)))
                d = w / 2 - math.hypot(x - x0 - u * dx, y - y0 - u * dy)
                if d > m:
                    m, s = d, v
    return m, s


borde = {}
for tx, ty in cer:
    f = B + "suelo/%d_%d.pack" % (tx, ty)
    if os.path.exists(f):
        borde[(tx, ty)] = pack(f)[1]["borde"]


def dentro(x, y):
    """metros por dentro del borde de la calzada; -99 si no se sabe"""
    k = (int(x // 250), int(y // 250))
    if k in borde:
        i, j = min(1000, round((x - 250 * k[0]) * 4)), min(1000, round((y - 250 * k[1]) * 4))
        return (128 - int(borde[k][j, i])) / 100
    return None


m, s = pack(B + "suelo/suelo.pack")
MUROS = [(*q[:5], m["muros"][c], "cerca") for q, c in zip(s["muros"].tolist(), s["clase"].tolist())]
OBJ = [(*q[:4], m["cosas"][int(q[4])]["name"], "cerca") for q in s["objetos"].tolist()]
if os.path.exists(B + "suelo/troncos.pack"):
    mt, t = pack(B + "suelo/troncos.pack")
    OBJ += [(*q[:4], mt["tipos"][int(q[4])], "cerca") for q in t["objetos"].tolist()]
for tx, ty in lej:
    f = B + "anillo_suelo/%d_%d.pack" % (tx, ty)
    if not os.path.exists(f):
        print("FALTA", f)
        continue
    mt, a = pack(f)
    W, wn, K = filas16(a["w_xy"], 2) / 128 - 128, a["w_n"], filas8(a["w_k"], 2)
    o = 0
    for n in wn.tolist():
        for i in range(n - 1):
            p, q = W[o + i], W[o + i + 1]
            MUROS.append((250 * tx + p[0], 250 * ty + p[1], 250 * tx + q[0], 250 * ty + q[1], 0, ["muro", "valla", "fachada", "coche"][min(3, int(K[o + i][0]))], "fuera"))
        o += n
    O, k3 = filas16(a["o_xy"], 2) / 128 - 128, filas8(a["o_k"], 3)
    OBJ += [(250 * tx + p[0], 250 * ty + p[1], k[0] / 100, 0, mt["tipos"][int(k[2])], "fuera") for p, k in zip(O.tolist(), k3.tolist())]
CER = set(cer)
MUROS = [q for q in MUROS if (int(q[0] // 250), int(q[1] // 250)) in CER]
OBJ = [q for q in OBJ if (int(q[0] // 250), int(q[1] // 250)) in CER]
print(ver, "·", len(cer), "teselas de cerca,", len(lej), "de fuera ·", len(MUROS), "trozos de pared,", len(OBJ), "objetos")
R = []
for x0, y0, x1, y1, _z, c, z in MUROS:
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(1, int(L / .5))
    pts = [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(n + 1)]
    v = []
    for x, y in pts:
        d = dentro(x, y) if z == "cerca" else None
        if d is None:
            d = eje(x, y)[0]
        v.append(d)
    q = max(v)
    if q >= HONDO:
        x, y = pts[v.index(q)]
        e, sv = eje(x, y)
        if e < .3:                                           # dentro de un asfalto que no es de una calle: patios y aparcamientos
            continue
        R.append((c, z, round(x, 1), round(y, 1), round(q, 2), round(e, 2), round(sum(d >= HONDO for d in v) * L / len(v), 1), sv))
for x, y, r, _z, c, z in OBJ:
    q = dentro(x, y) if z == "cerca" else None
    e, sv = eje(x, y)
    if q is None:
        q = e
    if q >= HONDO and e >= .3:
        R.append((c, z, round(x, 1), round(y, 1), round(q, 2), round(e, 2), 0, sv))
# se juntan los que están a menos de 12 m y son de lo mismo
G = []
for q in sorted(R, key=lambda q: -q[4]):
    g = next((g for g in G if g[0][0] == q[0] and math.dist(g[0][2:4], q[2:4]) < 12), None)
    g.append(q) if g else G.append([q])
import collections  # noqa: E402

print("dentro de la calzada más de %.1f m, por clase y zona (en calles; en vías de servicio):" % HONDO)
for (c, z), n in sorted(collections.Counter((g[0][0], g[0][1]) for g in G).items()):
    print("   %-11s %-6s %4d sitios (%d en vías de servicio)" % (c, z, n, sum(1 for g in G if g[0][0] == c and g[0][1] == z and g[0][7])))
if sal:
    json.dump([{"que": g[0][0], "zona": g[0][1], "x": g[0][2], "y": g[0][3], "dentro": g[0][4], "eje": g[0][5], "largo": round(sum(q[6] for q in g), 1), "servicio": g[0][7], "n": len(g)} for g in G], open(sal, "w"), indent=0)
print("los más metidos, en calles:")
for g in [g for g in G if not g[0][7]][:45]:
    c, z, x, y, q, e, L, sv = g[0]
    print("   %-11s %-6s (%7.1f, %7.1f)  a %.1f m por dentro del bordillo · %d trozos, %.0f m" % (c, z, x, y, q, len(g), sum(k[6] for k in g)))

# ---- coches aparcados: cruzados o en medio
mc = m.get("coches") or {}
if mc:
    n0, nc = mc["muro0"], mc["n"]
    M, malos = s["muros"][n0:], []
    por = len(M) // max(1, nc)
    for k in range(nc):
        q = M[k * por:(k + 1) * por]
        x, y = float((q[:, 0] + q[:, 2]).mean() / 2), float((q[:, 1] + q[:, 3]).mean() / 2)
        d = np.hypot(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
        i = int(d.argmax())
        h = math.degrees(math.atan2(q[i, 2] - q[i, 0], q[i, 3] - q[i, 1])) % 180
        mejor = None
        for a in range(-1, 2):
            for b in range(-1, 2):
                for e in C.get((int(x // 25) + a, int(y // 25) + b), ()):
                    x0, y0, x1, y1, w, v = E[e]
                    dx, dy = x1 - x0, y1 - y0
                    u = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy + 1e-9)))
                    t = math.hypot(x - x0 - u * dx, y - y0 - u * dy)
                    if mejor is None or t < mejor[0]:
                        mejor = (t, math.degrees(math.atan2(dx, dy)) % 180, w, v)
        if not mejor:
            continue
        g = abs(h - mejor[1])
        g = min(g, 180 - g)
        malos.append((round(mejor[0], 1), round(g), round(x, 1), round(y, 1), round(dentro(x, y) or 0, 1), round(mejor[2], 1), mejor[3]))
    print(nc, "coches aparcados ·", por, "paredes por coche")
    ce = sorted(q for q in malos if q[0] < 1.6)
    print("   con el centro a menos de 1,6 m del eje de la calle:", len(ce), [(q[2], q[3], "a %.1f del eje, girado %d" % (q[0], q[1])) for q in ce[:25]])
    lib = [(round(q[5] / 2 + q[0] - .95, 1), *q) for q in malos if not q[6]]      # el hueco que deja por el lado más ancho
    tapa = sorted(q for q in lib if q[0] < 2.3)
    dz = lambda x, y: "cerca" if (int(x // 250), int(y // 250)) in cer else "fuera"
    print("   dejan menos de 2,3 m para pasar (calle cortada):", len(tapa), "· cerca", sum(dz(q[3], q[4]) == "cerca" for q in tapa), "· fuera", sum(dz(q[3], q[4]) == "fuera" for q in tapa), [(q[3], q[4], "hueco %.1f, eje a %.1f, calle de %.1f" % (q[0], q[1], q[6])) for q in tapa[:16]])
    json.dump([{"x": q[3], "y": q[4], "hueco": q[0], "eje": q[1], "ancho": q[6], "zona": dz(q[3], q[4])} for q in sorted(lib, key=lambda q: q[1]) if q[1] < 1.6 or q[0] < 2.3], open((sal or "coches.json").replace(".json", "_coches.json"), "w"), indent=0)
    ce2 = [q for q in malos if q[0] < 1.6 and not q[6]]
    print("   con el centro a menos de 1,6 m del eje, sin contar vías de servicio: cerca %d, fuera %d" % (sum(dz(q[2], q[3]) == "cerca" for q in ce2), sum(dz(q[2], q[3]) == "fuera" for q in ce2)))
    cr = sorted((q for q in malos if 12 < q[1] < 38 and q[4] > .5), key=lambda q: -q[4])
    print("   torcidos entre 12 y 38 grados respecto a la calle y dentro del asfalto:", len(cr), [(q[2], q[3], "girado %d, eje a %.1f" % (q[1], q[0])) for q in cr[:25]])
