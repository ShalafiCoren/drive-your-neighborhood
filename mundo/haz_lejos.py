# -*- coding: utf-8 -*-
"""Lo que se ve mas alla de las teselas cargadas: el terreno a 50 m con su foto aerea, las casas en cajas, los arboles, las islas, La Manga y las sierras del horizonte.
    python -I haz_lejos.py
Lee datos\\lejos (barrio-datos) y, de las teselas, edificios y arboles: esos solo se pintan mientras su tesela no esta cargada. Salen lejos.pack y lejos.webp; los pinta src/barrio/lejos.ts."""
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import re
import struct
import sys

import numpy as np
import shapely
from PIL import Image
from shapely.geometry import Polygon

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_JUEGO + "/pipeline/lib"]
import pack  # noqa: E402

DATOS = os.environ.get("BARRIO_DATOS") or os.path.join(os.path.dirname(AQUI), "datos")
LEJOS = os.path.join(DATOS, "lejos")
PASO, L = 50, 250.                                                         # metros entre puntos del terreno lejano; lado de una tesela
PAREDES = [(241, 239, 233)] * 13 + [(244, 240, 231)] * 3 + [(235, 224, 200)] * 2 + [(234, 211, 178), (227, 229, 227), (220, 184, 120), (216, 198, 189)]      # las de las teselas (haz_anillo.py), con su reparto: casi todo es blanco
PALMERAS, FINOS = ("washingtonia", "datilera", "canaria", "pindo"), ("cipres",)


def lee(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def teselas(capa):
    d = os.path.join(DATOS, capa)
    return sorted(tuple(map(int, f[:-5].split("_"))) for f in (os.listdir(d) if os.path.isdir(d) else []) if re.match(r"^-?\d+_-?\d+\.json$", f))


def en_cajas(g, hondo=0):
    """Un poligono como una o varias cajas giradas: [(x, y, medio largo, medio ancho, giro)]."""
    if g.is_empty or g.area < 6:
        return []
    if g.geom_type != "Polygon":
        return [c for p in shapely.get_parts(g) if p.geom_type == "Polygon" for c in en_cajas(p, hondo)]
    e = shapely.oriented_envelope(g)
    if e.geom_type != "Polygon":
        return []
    c = np.array(e.exterior.coords)
    a, b = c[1] - c[0], c[2] - c[1]
    la, lb = np.hypot(*a), np.hypot(*b)
    if la < lb:
        a, b, la, lb = b, a, lb, la
    m = c[:4].mean(0)
    if hondo < 3 and g.area / max(.1, la * lb) < .74 and g.area > 70:       # en L o en U: se parte por la mitad del lado largo
        ua, ub = a / la, b / lb
        q = lambda s0, s1: Polygon([m + ua * s0 - ub * lb, m + ua * s1 - ub * lb, m + ua * s1 + ub * lb, m + ua * s0 + ub * lb])
        return en_cajas(g.intersection(q(-la, 0)).buffer(0), hondo + 1) + en_cajas(g.intersection(q(0, la)).buffer(0), hondo + 1)
    k = min(1., math.sqrt(g.area / max(.1, la * lb)) + .04)                 # la caja, con la misma planta que la casa
    return [(m[0], m[1], la / 2 * k, lb / 2 * k, math.atan2(a[1], a[0]))]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if not os.path.isdir(LEJOS):
        print("sin datos de lejos")
        return
    m = lee(os.path.join(LEJOS, "terreno.json"))
    Z = np.fromfile(os.path.join(LEJOS, "terreno.bin"), "<f4").reshape(m["ny"], m["nx"])
    x0, y0, nx, ny = m["x0"], m["y0"], m["nx"], m["ny"]

    def z_en(x, y):
        a, b = np.clip((x - x0) / m["paso"], 0, nx - 1.001), np.clip((y - y0) / m["paso"], 0, ny - 1.001)
        i, j = int(a), int(b)
        u, v = a - i, b - j
        return float((Z[j, i] * (1 - u) + Z[j, i + 1] * u) * (1 - v) + (Z[j + 1, i] * (1 - u) + Z[j + 1, i + 1] * u) * v)
    alto = Z[::PASO // m["paso"], ::PASO // m["paso"]].astype("<f4")

    # ------------------------------------------------ casas: cajas por trozos
    r = np.random.default_rng(7)
    cajas, trozos = [], []                                                  # trozo: [x0, y0, x1, y1, z1, primera, cuantas, tesela o null]

    def mete(lista, tx):
        """lista: [(poligono, z, alto, a dos aguas, color del tejado)]"""
        n0, B = len(cajas), []
        for g, z, h, teja, col in lista:
            pa = PAREDES[int(r.integers(len(PAREDES)))]
            for x, y, a, b, gi in en_cajas(g):
                cajas.append((x, y, z - 1.2, h + 1.2, a, b, gi, struct.unpack("<f", struct.pack("<I", (int(col[0]) >> 3) | (int(col[1]) >> 3) << 5 | (int(col[2]) >> 3) << 10 | (pa[0] >> 3) << 15 | (pa[1] >> 3) << 20 | (pa[2] >> 3) << 25 | int(teja) << 30))[0]))
                B.append((x - a - b, y - a - b, x + a + b, y + a + b, z + h))
        if B:
            B = np.array(B)
            trozos.append([*B[:, :2].min(0).round(1).tolist(), *B[:, 2:4].max(0).round(1).tolist(), round(float(B[:, 4].max()), 1), n0, len(cajas) - n0, tx])

    T = set(teselas("edificios"))
    d = os.path.join(LEJOS, "casas")
    por = {}                                                                # cada una con su tesela: cuando se carga la de verdad (de cerca o del anillo), estas se quitan
    for f in sorted(os.listdir(d)):
        for q in lee(os.path.join(d, f))["casas"]:
            g = Polygon(q["c"]).buffer(0) if len(q["c"]) > 2 else Polygon()
            t = (math.floor(g.centroid.x / L), math.floor(g.centroid.y / L)) if not g.is_empty else None
            if t and t not in T:
                por.setdefault(t, []).append((g, q["z"], q["h"], q.get("t") == "teja", q.get("col") or (200, 195, 188)))
    for t in sorted(por):
        mete(por[t], "%d_%d" % t)
    for t in sorted(T):
        l = []
        for e in lee(os.path.join(DATOS, "edificios", "%d_%d.json" % t)):
            for p in e["partes"]:
                a = p["poligono"]
                g = Polygon(a[0] if isinstance(a[0][0], (list, tuple)) else a).buffer(0)
                if g.is_empty or not p.get("alto"):
                    continue
                teja = p.get("tejado") not in (None, "plano")
                col = e.get("color_techo") or ("#b98f6d" if teja else "#cfc9bf")
                col = tuple(int(col[i:i + 2], 16) for i in (1, 3, 5)) if isinstance(col, str) else col
                l.append((g, z_en(g.centroid.x, g.centroid.y), float(p.get("cumbrera") or p["alto"]), teja, col))
        mete(l, "%d_%d" % t)
    h = lee(os.path.join(LEJOS, "horizonte.json"))
    por = {}
    for q in h["manga"]["casas"]:
        por.setdefault(int(q["c"][0][1] // 2500), []).append((Polygon(q["c"]).buffer(0), 1.5, q["h"], False, q.get("col") or (214, 206, 192)))
    for k in sorted(por):
        mete([q for q in por[k] if not q[0].is_empty], None)

    f = os.path.join(DATOS, "base.json")                                   # dentro de la base no hay nada
    f = f if os.path.isfile(f) else os.path.join(DATOS, "corona", "base.json")
    base = Polygon(lee(f)["valla"][0]) if os.path.isfile(f) else Polygon()
    # ------------------------------------------------ arboles: uno por punto (x, y, z, alto, ancho, clase, tono, 0)
    arb, bosques = [], []

    def planta(lista, tx):
        lista = [q for q in lista if not base.contains(shapely.Point(q[0], q[1]))]
        if not lista:
            return
        n0 = len(arb)
        arb.extend(lista)
        B = np.array(lista)
        bosques.append([*(B[:, :2].min(0) - 6).round(1).tolist(), *(B[:, :2].max(0) + 6).round(1).tolist(), round(float((B[:, 2] + B[:, 3]).max()), 1), n0, len(lista), tx])

    por = {}
    for q in lee(os.path.join(LEJOS, "arboles.json")):
        g = Polygon(q["p"]).buffer(0)
        if g.is_empty or g.area < 8:
            continue
        a = max(2.2, min(8., q["h"] * .95))
        n = int(np.clip(g.area / (a * a * .62), 1, 260))
        b, k = g.bounds, 0
        while n and k < n * 14:
            k += 1
            x, y = r.uniform(b[0], b[2]), r.uniform(b[1], b[3])
            if g.contains(shapely.Point(x, y)):
                n -= 1
                al = q["h"] * r.uniform(.75, 1.15)
                por.setdefault((int(x // L), int(y // L)), []).append((x, y, z_en(x, y), al, a * r.uniform(.85, 1.35), 0., r.uniform(0, 1), 0.))
    A_ = set(teselas("arboles"))
    for k in sorted(por):
        if k not in A_:                                                     # los del centro salen de sus propias listas, aqui debajo
            planta(por[k], "%d_%d" % k)
    for t in teselas("arboles"):
        l = [(q[0], q[1], z_en(q[0], q[1]), float(q[2]), float(q[3]), 1. if q[4] in PALMERAS else 2. if q[4] in FINOS else 0., r.uniform(0, 1), 0.) for q in lee(os.path.join(DATOS, "arboles", "%d_%d.json" % t)) if float(q[2]) > 2.2]
        planta(l, "%d_%d" % t)

    # ------------------------------------------------ islas, el suelo de La Manga y las sierras: una malla suelta
    P, C, I = [], [], []

    def cara(p, col):
        n = len(P)
        P.extend(p)
        C.extend([(*col, 255)] * len(p))
        I.extend([n, n + 1, n + 2] if len(p) == 3 else [n, n + 1, n + 2, n, n + 2, n + 3])
    for q in h["islas"]:
        z = np.array(q["z"], float).reshape(q["ny"], q["nx"])
        x, y = q["x0"] + np.arange(q["nx"]) * q["paso"], q["y0"] + np.arange(q["ny"]) * q["paso"]
        for j in range(q["ny"] - 1):
            for i in range(q["nx"] - 1):
                if max(z[j, i], z[j, i + 1], z[j + 1, i], z[j + 1, i + 1]) > 0:
                    k = float(r.uniform(.86, 1.12))
                    cara([(x[i], y[j], z[j, i]), (x[i + 1], y[j], z[j, i + 1]), (x[i + 1], y[j + 1], z[j + 1, i + 1]), (x[i], y[j + 1], z[j + 1, i])], tuple(int(v * k) for v in (128, 118, 92)))
    for a in h["manga"]["suelo"]:
        g = Polygon(a).buffer(0)
        for t in shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(g))).reshape(-1, 4, 2)[:, :3]:
            if (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[1, 1] - t[0, 1]) * (t[2, 0] - t[0, 0]) < 0:
                t = t[::-1]
            cara([(*v, 1.3) for v in t], (196, 182, 156))
    s = h["sierras"]
    X, Y, ojo = s["desde"]
    N, D = len(s["alto"]), s["lejos"] if isinstance(s["lejos"], list) else [s["lejos"]] * len(s["alto"])
    pts = []
    for k in range(N + 1):
        i = k % N
        az = math.radians(i * s["paso"])
        d_ = max(6000., float(D[i] or 15000))
        pts.append((X + math.sin(az) * d_, Y + math.cos(az) * d_, ojo + math.tan(math.radians(s["alto"][i])) * d_, s["alto"][i]))
    for a, b in zip(pts[:-1], pts[1:]):
        if max(a[3], b[3]) > -.05:
            cara([(a[0], a[1], -60.), (b[0], b[1], -60.), b[:3], a[:3]], (138, 128, 108))

    A = dict(alto=alto, cajas=np.array(cajas, "<f4"), arboles=np.array(arb, "<f4").reshape(-1, 8), malla=np.frombuffer(b"".join(struct.pack("<3f4B", *p, *c) for p, c in zip(P, C)), "u1").reshape(-1, 16), indices=np.array(I, "<u4"))
    f = os.path.join(AQUI, "lejos.pack")
    b = pack.write_pack(f + ".nuevo", dict(x0=x0, y0=y0, paso=PASO, nx=int(alto.shape[1]), ny=int(alto.shape[0]), casas=trozos, bosques=bosques), A)
    os.replace(f + ".nuevo", f)
    # la foto: 4096 puntos para nueve kilometros
    W, H = (nx - 1) * m["paso"], (ny - 1) * m["paso"]
    im = Image.new("RGB", (W // 2, H // 2), (60, 84, 92))
    d = os.path.join(LEJOS, "orto")
    for n in os.listdir(d):
        q = re.match(r"^(-?\d+)_(-?\d+)\.jpg$", n)
        if q:
            i, j = int(q[1]), int(q[2])
            with Image.open(os.path.join(d, n)) as k:
                im.paste(k.convert("RGB").resize((500, 500)), ((i * 1000 - x0) // 2, (y0 + H - (j + 1) * 1000) // 2))
    f = os.path.join(AQUI, "lejos.webp")
    im.resize((4096, 4096), Image.LANCZOS).save(f + ".nuevo", "WEBP", quality=80, method=4)
    os.replace(f + ".nuevo", f)
    print("lejos: %d cajas en %d trozos, %d arboles en %d, %d triangulos sueltos, %.1f MB + foto %.1f MB" % (len(cajas), len(trozos), len(arb), len(bosques), len(I) // 3, b / 1e6, os.path.getsize(f) / 1e6))


if __name__ == "__main__":
    main()
