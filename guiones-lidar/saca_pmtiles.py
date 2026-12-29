# -*- coding: utf-8 -*-
"""Saca de un PMTiles remoto las teselas que tocan un rectángulo UTM (EPSG:25830) y las deja sueltas en disco.

    python -I saca_pmtiles.py URL CARPETA E0 N0 E1 N1 Z [Z ...] [--solo-indice]

Lee la cabecera y los índices por trozos (Range), junta las teselas vecinas en pocas peticiones y no repite lo que ya está.
"""
import gzip
import json
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red                                                                        # noqa: E402  el freno y el registro
from pyproj import Transformer                                                    # noqa: E402

LADO = 2 * 20037508.342789244


def trozo(url, a, n, vueltas=5):
    """n bytes desde a. Tiene que llegar justo eso (206) o se repite."""
    for v in range(vueltas):
        e, h, d = red.pide(url, espera=120, headers={"Range": "bytes=%d-%d" % (a, a + n - 1)})
        if e == 206 and len(d) == n:
            return d
        if e == 200:
            raise SystemExit("el servidor no admite trozos (Range)")
        print("   trozo", a, n, "->", e, len(d), d[:120] if not e or e >= 400 else "", flush=True)
        time.sleep(4 * (v + 1))
    raise SystemExit("no llega el trozo")


def varint(b, i):
    r = s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 127) << s
        if c < 128:
            return r, i
        s += 7


def indice(b, comp):
    if comp == 2:
        b = gzip.decompress(b)
    elif comp != 1:
        raise SystemExit("compresión de índice no prevista: %d" % comp)
    n, i = varint(b, 0)
    ids, t = [], 0
    for _ in range(n):
        d, i = varint(b, i)
        t += d
        ids.append(t)
    rep, lon, des = [], [], []
    for _ in range(n):
        v, i = varint(b, i)
        rep.append(v)
    for _ in range(n):
        v, i = varint(b, i)
        lon.append(v)
    for k in range(n):
        v, i = varint(b, i)
        des.append(des[k - 1] + lon[k - 1] if v == 0 and k else v - 1)
    return list(zip(ids, rep, lon, des))


def numero(z, x, y):
    acc, a = ((1 << (2 * z)) - 1) // 3, z - 1
    while a >= 0:
        s = 1 << a
        rx, ry = s & x, s & y
        acc += ((3 * rx) ^ ry) << a
        if ry == 0:
            if rx:
                x, y = s - 1 - x, s - 1 - y
            x, y = y, x
        a -= 1
    return acc


def busca(ent, t):
    """Última entrada con id <= t."""
    lo, hi = 0, len(ent) - 1
    r = None
    while lo <= hi:
        m = (lo + hi) // 2
        if ent[m][0] <= t:
            r, lo = ent[m], m + 1
        else:
            hi = m - 1
    return r


def teselas(rect, z):
    """Teselas del nivel z que tocan el rectángulo UTM (se mira todo el borde, que en Mercator no es recto)."""
    e0, n0, e1, n1 = rect
    tr = Transformer.from_crs(25830, 3857, always_xy=True)
    p = [(e0 + (e1 - e0) * k / 50, n) for k in range(51) for n in (n0, n1)] + [(e, n0 + (n1 - n0) * k / 50) for k in range(51) for e in (e0, e1)]
    X, Y = tr.transform([q[0] for q in p], [q[1] for q in p])
    t = LADO / (1 << z)
    f = lambda v: int((v + LADO / 2) // t)
    g = lambda v: int((LADO / 2 - v) // t)
    return [(x, y) for x in range(f(min(X)), f(max(X)) + 1) for y in range(g(max(Y)), g(min(Y)) + 1)]


def main(a):
    solo = "--solo-indice" in a
    a = [x for x in a if not x.startswith("--")]
    url, carpeta, rect, zz = a[0], a[1], [float(v) for v in a[2:6]], [int(v) for v in a[6:]]
    os.makedirs(carpeta, exist_ok=True)
    fc = os.path.join(carpeta, "_cabecera.bin")
    if not os.path.exists(fc):
        open(fc, "wb").write(trozo(url, 0, 16384))
    c = open(fc, "rb").read()
    assert c[:7] == b"PMTiles" and c[7] == 3, c[:8]
    ro, rl, mo, ml, lo, ll, to, tl, na, ne, nc = struct.unpack("<11Q", c[8:96])
    agrupado, comp, compt, tipo, zmin, zmax = c[96:102]
    print("teselas", na, "| niveles", zmin, "a", zmax, "| tipo", tipo, "| agrupado", agrupado, "| compresión índice", comp)
    fm = os.path.join(carpeta, "_meta.json")
    if not os.path.exists(fm) and ml < 5 << 20:
        m = trozo(url, mo, ml)
        m = gzip.decompress(m) if comp == 2 else m
        open(fm, "wb").write(m)
        print("meta:", m[:600].decode("utf-8", "replace"))
    raiz = indice(c[ro:ro + rl] if ro + rl <= len(c) else trozo(url, ro, rl), comp)
    hojas, plan, faltan = {}, {}, {}
    for z in zz:
        lista = teselas(rect, z)
        falta = 0
        for x, y in lista:
            t = numero(z, x, y)
            ent, base = raiz, None
            while True:
                r = busca(ent, t)
                if r is None:
                    break
                if r[1] == 0:                                                     # apunta a otra hoja del índice
                    k = (r[3], r[2])
                    if k not in hojas:
                        fh = os.path.join(carpeta, "_hoja_%d_%d.bin" % k)
                        if not os.path.exists(fh):
                            open(fh, "wb").write(trozo(url, lo + k[0], k[1]))
                        hojas[k] = indice(open(fh, "rb").read(), comp)
                    ent = hojas[k]
                    continue
                if t < r[0] + r[1]:
                    base = r
                break
            if base:
                plan[(z, x, y)] = (base[3], base[2])
            else:
                falta += 1
        faltan[z] = falta
        hay = [v for k, v in plan.items() if k[0] == z]
        print("nivel %d: %d teselas en el rectángulo, %d existen, %d no; %.1f MB" % (z, len(lista), len(hay), falta, sum(v[1] for v in hay) / 1e6), flush=True)
    json.dump({"%d/%d/%d" % k: v for k, v in plan.items()}, open(os.path.join(carpeta, "_plan.json"), "w"))
    if solo:
        return
    pend = sorted((v[0], v[1], k) for k, v in plan.items() if not os.path.exists(os.path.join(carpeta, "%d_%d_%d.webp" % k)))
    grupos = []
    for des, lon, k in pend:                                                      # junta vecinas: hueco de hasta 256 KB, 24 MB por petición
        if grupos and des - grupos[-1][1] < 262144 and des + lon - grupos[-1][0] < 24 << 20:
            grupos[-1][1] = max(grupos[-1][1], des + lon)
            grupos[-1][2].append((des, lon, k))
        else:
            grupos.append([des, des + lon, [(des, lon, k)]])
    print("peticiones:", len(grupos), "| %.1f MB" % (sum(g[1] - g[0] for g in grupos) / 1e6), flush=True)
    for i, (d0, d1, ks) in enumerate(grupos):
        b = trozo(url, to + d0, d1 - d0)
        for des, lon, k in ks:
            open(os.path.join(carpeta, "%d_%d_%d.webp" % k), "wb").write(b[des - d0:des - d0 + lon])
        if i % 10 == 9 or i == len(grupos) - 1:
            print("  %d de %d" % (i + 1, len(grupos)), flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(sys.argv[1:])
