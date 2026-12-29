# -*- coding: utf-8 -*-
"""Pinta una ficha de sitio en 3D, a lo bruto, desde una de sus vistas (o desde la camara que se diga), para ponerla al lado de la foto.
No es el juego: sirve para ver si la silueta, las alturas y los colores casan.

Uso: _pinta.py ID SALIDA.jpg [vista=0] [cam=x,y,ojo,rumbo,cabeceo[,campo]] [foto=RUTA] [raya] [w=1000 h=786]
     vista=N   usa la vista N de la ficha          foto=RUTA  la pone al lado (y, con `raya`, dibuja encima de ella las aristas)
Desde otro guion: caras(f) da los poligonos y pinta(f, cam, w, h) la imagen."""
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

R = _RAIZ + "/"


def hexa(c, C, si=(190, 190, 190)):
    c = C.get(c, c) if isinstance(c, str) else c
    try:
        return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    except Exception:
        return si


def area2(p):
    return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))


def orejas(p):
    """Triangulos de un poligono simple (indices)."""
    n = len(p)
    ix = list(range(n)) if area2(p) > 0 else list(range(n))[::-1]
    o = []

    def cr(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    vuelta = 0
    while len(ix) > 3 and vuelta < 2000:
        vuelta += 1
        for k in range(len(ix)):
            a, b, c = ix[k - 1], ix[k], ix[(k + 1) % len(ix)]
            if cr(p[a], p[b], p[c]) <= 1e-9:
                continue
            if any(q not in (a, b, c) and cr(p[a], p[b], p[q]) >= 0 and cr(p[b], p[c], p[q]) >= 0 and cr(p[c], p[a], p[q]) >= 0 for q in ix):
                continue
            o.append((a, b, c))
            ix.pop(k)
            break
        else:
            break
    if len(ix) >= 3:
        for k in range(1, len(ix) - 1):
            o.append((ix[0], ix[k], ix[k + 1]))
    return o


def anillo(c, r, n=36):
    return [[c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n)] for i in range(n)]


def limpia(p):
    p = p[0] if isinstance(p[0][0], (list, tuple)) else p
    p = [list(q[:2]) for q in p]
    return p[:-1] if len(p) > 3 and p[0] == p[-1] else p


def cuerpos(f):
    """[(poligono 3D, color, raya?)…]"""
    C, o = f.get("colores") or {}, []

    def pared(p, z0, z1, col, q=None):
        q = q or p
        for i in range(len(p)):
            a, b, c, d = p[i], p[(i + 1) % len(p)], q[(i + 1) % len(p)], q[i]
            o.append(([[*a, z0], [*b, z0], [*c, z1], [*d, z1]], col, len(p) < 20))

    def tapa(p, z, col):
        for t in orejas(p):
            o.append(([[*p[i], z] for i in t], col, False))
    for v in f.get("volumenes") or []:
        que, (z0, z1) = v["que"], v["z"]
        col = hexa(v.get("color"), C)
        if que == "prisma":
            p = limpia(v["poligono"])
            pared(p, z0, z1, col)
            tapa(p, z1, hexa(v.get("techo") or v.get("color"), C))
            tapa(p, z0, col)
        elif que in ("cilindro", "cono"):
            r = v["radio"]
            r1 = v.get("radio_arriba", r if que == "cilindro" else 0.02)
            p, q = anillo(v["centro"], r), anillo(v["centro"], r1)
            pared(p, z0, z1, hexa(v.get("teja") or v.get("color"), C), q)
            tapa(q, z1, hexa(v.get("techo") or v.get("color"), C))
        elif que == "cupula":
            n = 8
            for i in range(n):
                a, b = math.pi / 2 * i / n, math.pi / 2 * (i + 1) / n
                pared(anillo(v["centro"], v["radio"] * math.cos(a), 28), z0 + (z1 - z0) * math.sin(a), z0 + (z1 - z0) * math.sin(b), hexa(v.get("teja") or v.get("color"), C), anillo(v["centro"], max(.01, v["radio"] * math.cos(b)), 28))
        elif que == "piramide":
            p = limpia(v["poligono"])
            c = v.get("cima") or [sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p)]
            for i in range(len(p)):
                o.append(([[*p[i], z0], [*p[(i + 1) % len(p)], z0], [*c, z1]], hexa(v.get("teja") or v.get("color"), C), True))
        elif que in ("cuatro_aguas", "dos_aguas"):
            p = limpia(v["poligono"])
            cu = v.get("cumbrera")
            if not cu:
                c = [sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p)]
                cu = [c, c]
            te = hexa(v.get("teja") or v.get("color"), C)
            m = [min(range(len(cu)), key=lambda k: math.dist(q, cu[k])) for q in p]
            for i in range(len(p)):
                j = (i + 1) % len(p)
                a, b, ca, cb = [*p[i], z0], [*p[j], z0], [*cu[m[i]][:2], z1], [*cu[m[j]][:2], z1]
                if m[i] == m[j]:
                    recto = que == "dos_aguas"
                    o.append(([a, b, ca], col if recto else te, True))
                else:
                    o.append(([a, b, cb, ca], te, True))
        elif que == "monton":
            p = limpia(v["poligono"])
            q = limpia(v["arriba"]) if v.get("arriba") else None
            c = [sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p)]
            k = v.get("k", .55)
            te = hexa(v.get("techo") or v.get("color"), C)
            if v.get("lomos"):                                            # lomos paralelos: cumbre arriba, valle entre uno y otro, y el talud hasta el pie
                l, zv = v["lomos"], v.get("valle_z", z1 - 1.5)
                m = lambda i, j, e: [(l[i][e][0] + l[j][e][0]) / 2, (l[i][e][1] + l[j][e][1]) / 2]
                b = []
                for e in (0, 1):
                    s = []
                    for i in range(len(l)):
                        s.append([*l[i][e], z1])
                        if i + 1 < len(l):
                            s.append([*m(i, i + 1, e), zv])
                    b.append(s)
                for i in range(len(b[0]) - 1):
                    o.append(([b[0][i], b[0][i + 1], b[1][i + 1], b[1][i]], te, True))
                anel = b[0] + b[1][::-1]
                for i in range(len(p)):
                    a_, b_ = p[i], p[(i + 1) % len(p)]
                    ca, cb = [min(anel, key=lambda t: math.dist(t[:2], w)) for w in (a_, b_)]
                    o.append(([[*a_, z0], [*b_, z0], cb], col, False))
                    o.append(([[*a_, z0], cb, ca], col, False))
                for i in range(len(anel)):                                # cada diente del borde baja a su punto del pie
                    a_, b_ = anel[i], anel[(i + 1) % len(anel)]
                    w = min(p, key=lambda t: math.dist(t, a_[:2]))
                    o.append(([a_, b_, [*w, z0]], col, False))
            elif q:
                pared(p, z0, z1, col, [min(q, key=lambda t: math.dist(t, w)) for w in p])
                tapa(q, z1, te)
            else:
                q = [[c[0] + (a - c[0]) * k, c[1] + (b - c[1]) * k] for a, b in p]
                pared(p, z0, z1, col, q)
                tapa(q, z1, te)
    for c in f.get("caras") or []:
        a, b = c["linea"]
        L = math.dist(a, b)
        u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        n = (u[1], -u[0])                                                 # hacia fuera
        zb = c.get("z0", 0)

        def P(x, d, z):
            return [a[0] + u[0] * x - n[0] * d, a[1] + u[1] * x - n[1] * d, z + zb]
        for q in sorted(c.get("piezas") or [], key=lambda q: -(max(q["d"]) if isinstance(q.get("d"), list) else q.get("d") or 0)):
            g = hexa(q.get("color") or q.get("cristal") or q.get("marco"), C, (70, 80, 90) if q["que"] == "hueco" else (190, 190, 190))
            if q.get("puntos"):
                d = (q.get("d") or 0) if not isinstance(q.get("d"), list) else min(q["d"])
                p = [list(w) for w in q["puntos"]]
                for t in orejas(p):
                    o.append(([P(p[i][0], d - .03, p[i][1]) for i in t], g, False))
                continue
            x, z, d = q.get("x"), q.get("z"), q.get("d") or 0
            if not (isinstance(x, list) and isinstance(z, list)) or not all(isinstance(w, (int, float)) for w in x + z):
                continue
            if q["que"] in ("cuerpo", "moldura", "peto", "pilar", "caja", "cornisa", "losa") or isinstance(d, list):
                d0, d1 = (d if isinstance(d, list) else [d - (q.get("sale") or .15), d])
                p = [P(x[0], d0, 0)[:2], P(x[1], d0, 0)[:2], P(x[1], d1, 0)[:2], P(x[0], d1, 0)[:2]]
                pared(p, z[0] + zb, z[1] + zb, g)
                tapa(p, z[1] + zb, g)
                tapa(p, z[0] + zb, g)
            elif q["que"] == "barandilla":
                k = max(2, int((x[1] - x[0]) / .5))
                for i in range(k + 1):
                    xx = x[0] + (x[1] - x[0]) * i / k
                    o.append(([P(xx - .02, d - .03, z[0]), P(xx + .02, d - .03, z[0]), P(xx + .02, d - .03, z[1]), P(xx - .02, d - .03, z[1])], g, False))
                o.append(([P(x[0], d - .03, z[1] - .05), P(x[1], d - .03, z[1] - .05), P(x[1], d - .03, z[1]), P(x[0], d - .03, z[1])], g, False))
            else:
                e = d - .04 if d >= 0 else d - .02
                if d > 0:                                                 # el hueco va metido: se pinta en la cara, que es lo que se ve
                    e = -.04
                if q.get("marco") and q.get("marco_ancho"):
                    w = q["marco_ancho"]
                    o.append(([P(x[0] - w, e + .01, z[0]), P(x[1] + w, e + .01, z[0]), P(x[1] + w, e + .01, z[1] + w), P(x[0] - w, e + .01, z[1] + w)], hexa(q["marco"], C), False))
                if q.get("arriba") == "arco":
                    w = (x[1] - x[0]) / 2
                    p = [[x[0], z[0]], [x[1], z[0]]] + [[(x[0] + x[1]) / 2 + w * math.cos(t), z[1] + w * math.sin(t)] for t in np.linspace(0, math.pi, 9)]
                    o.append(([P(k, e, v) for k, v in p], g, False))
                else:
                    o.append(([P(x[0], e, z[0]), P(x[1], e, z[0]), P(x[1], e, z[1]), P(x[0], e, z[1])], g, False))
    # sueltos
    def palo(a, b, g0, g1, col):
        a, b = np.array(a, float), np.array(b, float)
        d = (b - a) / max(1e-6, np.linalg.norm(b - a))
        s = np.cross(d, [0, 0, 1.0]) if abs(d[2]) < .95 else np.array([1.0, 0, 0])
        s /= np.linalg.norm(s)
        t = np.cross(d, s)
        r0 = [a + s * g0 / 2, a + t * g0 / 2, a - s * g0 / 2, a - t * g0 / 2]
        r1 = [b + s * g1 / 2, b + t * g1 / 2, b - s * g1 / 2, b - t * g1 / 2]
        for i in range(4):
            o.append(([list(r0[i]), list(r0[(i + 1) % 4]), list(r1[(i + 1) % 4]), list(r1[i])], col, False))

    def bola(c, rx, rz, col, n=8):
        for i in range(-3, 3):
            a, b = math.pi / 2 * i / 3, math.pi / 2 * (i + 1) / 3
            pared(anillo(c, max(.01, rx * math.cos(a)), n), c[2] + rz * math.sin(a), c[2] + rz * math.sin(b), col, anillo(c, max(.01, rx * math.cos(b)), n))
    for q in (f.get("sueltos") or []) + (f.get("plantas") or []):
        que, s = str(q.get("que", "")).lower(), q.get("sitio")
        g = hexa(q.get("color"), C, (120, 120, 120))
        h = q.get("alto") or 3
        z = q.get("z")
        zb = q.get("base", 0) or 0
        if que.startswith("aspas"):
            A, t = math.radians(q["rumbo"]), math.radians(q.get("sube", 0))
            nn = np.array([math.sin(A) * math.cos(t), math.cos(A) * math.cos(t), math.sin(t)])
            de = np.array([math.cos(A), -math.sin(A), 0.0])
            up = np.cross(nn, de) if np.cross(nn, de)[2] > 0 else -np.cross(nn, de)
            H = np.array([*s, z])
            k = q.get("palos", 8)
            for i in range(k):
                w = math.radians(q.get("primero", 0) + 360 * i / k)
                palo(H, H + q["largo"] * (math.cos(w) * up + math.sin(w) * de), .22, .12, g)
            if q.get("palo_delante"):
                palo(H - nn * 2, H + nn * q["palo_delante"]["largo"], .2, .1, g)
        elif q.get("de") and q.get("a") and len(q["de"]) == 3:
            palo(q["de"], q["a"], q.get("grueso", .15) if not isinstance(q.get("grueso"), list) else q["grueso"][0], q.get("grueso", .15) if not isinstance(q.get("grueso"), list) else q["grueso"][1], g)
        elif q.get("linea") and ("valla" in que or "reja" in que or "tapia" in que or "muro" in que or "seto" in que or "baranda" in que):
            for a, b in zip(q["linea"], q["linea"][1:]):
                if "valla" in que or "reja" in que or "baranda" in que:
                    n = max(1, int(math.dist(a, b) / 2.5))
                    for i in range(n + 1):
                        c = [a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n]
                        palo([*c, zb], [*c, zb + h], .06, .06, g)
                    palo([*a, zb + h], [*b, zb + h], .05, .05, g)
                    palo([*a, zb + h * .5], [*b, zb + h * .5], .03, .03, g)
                    palo([*a, zb + .15], [*b, zb + .15], .03, .03, g)
                else:
                    o.append(([[*a, zb], [*b, zb], [*b, zb + h], [*a, zb + h]], g, True))
        elif not s:
            continue
        elif "palmera" in que or "washingtonia" in que:
            palo([*s, zb], [*s, zb + h * .82], .45, .3, (122, 104, 84))
            r = q.get("copa", 2.2 if h > 4 else 1.2)
            for i in range(14):
                w = 2 * math.pi * i / 14
                p0, p1, p2 = [*s, zb + h * .82], [s[0] + .55 * r * math.cos(w), s[1] + .55 * r * math.sin(w), zb + h], [s[0] + r * math.cos(w), s[1] + r * math.sin(w), zb + h * .82 - .2 * r]
                v = (-math.sin(w) * .22, math.cos(w) * .22)
                cl = (92, 116, 62) if i % 2 else (74, 98, 50)
                o.append(([[p0[0], p0[1], p0[2]], [p1[0] + v[0], p1[1] + v[1], p1[2]], [p1[0] - v[0], p1[1] - v[1], p1[2]]], cl, False))
                o.append(([[p1[0] + v[0], p1[1] + v[1], p1[2]], [p1[0] - v[0], p1[1] - v[1], p1[2]], p2], cl, False))
        elif any(w in que for w in ("arbol", "olivo", "ficus", "naranjo", "taray", "mata", "arbusto", "pino", "cipres", "adelfa", "jacaranda", "olmo", "seto", "falso")):
            r = q.get("copa", h * .35)
            if h > 1.6:
                palo([*s, zb], [*s, zb + h * .5], .25, .2, (110, 92, 74))
                bola([*s, zb + h * .68], r, h * .33, (84, 110, 62))
            else:
                bola([*s, zb + h * .45], max(.4, r), h * .5, (110, 118, 82))
        elif "farola" in que or "mastil" in que or "mástil" in que or "poste" in que or "torre de luz" in que or "bandera" in que:
            palo([*s, zb], [*s, zb + h], .16, .1, g)
            if "farola" in que or "luz" in que:
                bola([*s, zb + h], .25, .15, (230, 230, 225))
        elif que in ("puerta", "ventana", "hueco", "reloj", "roseton", "rosetón", "ojo de buey") and q.get("rumbo") is not None and isinstance(z, (list, int, float)):
            t = math.radians(q["rumbo"])
            nn, de = (math.sin(t), math.cos(t)), (-math.cos(t), math.sin(t))
            w = q.get("ancho") or 2 * q.get("radio", .5)
            z0, z1 = z if isinstance(z, list) else (z - w / 2, z + w / 2)
            c = (s[0] + nn[0] * .08, s[1] + nn[1] * .08)
            if q.get("radio"):
                m = (z0 + z1) / 2
                o.append(([[c[0] + de[0] * q["radio"] * math.cos(k), c[1] + de[1] * q["radio"] * math.cos(k), m + q["radio"] * math.sin(k)] for k in np.linspace(0, 2 * math.pi, 20, endpoint=False)], g, False))
            else:
                o.append(([[c[0] - de[0] * w / 2, c[1] - de[1] * w / 2, z0], [c[0] + de[0] * w / 2, c[1] + de[1] * w / 2, z0], [c[0] + de[0] * w / 2, c[1] + de[1] * w / 2, z1], [c[0] - de[0] * w / 2, c[1] - de[1] * w / 2, z1]], g, False))
        elif "cruz" in que:
            zz = z if isinstance(z, list) else [zb, zb + h]
            palo([*s, zz[0]], [*s, zz[1]], .12, .12, g)
            t = math.radians(q.get("rumbo", 0))
            b = (q.get("ancho") or .6 * (zz[1] - zz[0])) / 2
            k = zz[0] + (zz[1] - zz[0]) * .68
            palo([s[0] - math.cos(t) * b, s[1] + math.sin(t) * b, k], [s[0] + math.cos(t) * b, s[1] - math.sin(t) * b, k], .12, .12, g)
        else:
            zz = z if isinstance(z, list) else [zb, zb + h]
            w = (q.get("ancho") or .6) / 2
            l = (q.get("largo") or q.get("fondo") or q.get("ancho") or .6) / 2
            t = math.radians(q.get("rumbo", 0) or 0)
            p = [[s[0] + math.cos(t) * a * w + math.sin(t) * b * l, s[1] - math.sin(t) * a * w + math.cos(t) * b * l] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            pared(p, zz[0], zz[1], g)
            tapa(p, zz[1], g)
    return o


SOL = np.array([math.sin(math.radians(160)) * .64, math.cos(math.radians(160)) * .64, .77])


def pinta(f, cam, w=1000, h=786, raya=None):
    """cam: x, y, ojo, rumbo, cabeceo, campo. Con buffer de profundidad, en numpy."""
    F = w / 2 / math.tan(math.radians(cam.get("campo", 75) / 2))
    c, r = math.radians(cam["cabeceo"]), math.radians(cam["rumbo"])
    im = np.zeros((h, w, 3), np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    yn = (yy + .5 - h / 2) / F
    up = -(yn * math.cos(c) + math.sin(c))
    im[...] = np.where(up[..., None] > 0, np.array([150, 190, 226], np.float32), np.array([176, 168, 156], np.float32))
    zb = np.full((h, w), 1e9, np.float32)
    # suelo de colores
    C = f.get("colores") or {}
    xn = (xx + .5 - w / 2) / F
    fw = math.cos(c) - yn * math.sin(c)
    dx, dy = math.sin(r) * fw + math.cos(r) * xn, math.cos(r) * fw - math.sin(r) * xn
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(up < -1e-4, -cam["ojo"] / up, np.inf)
    gx, gy = cam["x"] + dx * t, cam["y"] + dy * t
    for s in f.get("suelo") or []:
        if s.get("poligono"):
            p = limpia(s["poligono"])
            m = np.zeros((h, w), bool)
            ok = np.isfinite(gx)
            for i in range(len(p)):
                (x0, y0), (x1, y1) = p[i], p[i - 1]
                if y0 == y1:
                    continue
                with np.errstate(invalid="ignore"):
                    cr = ((y0 > gy) != (y1 > gy)) & (gx < (x1 - x0) * (gy - y0) / (y1 - y0) + x0)
                m ^= cr & ok
            im[m] = hexa(s.get("color"), C, (176, 168, 156))

    def pr(q):
        a, b, d = q[0] - cam["x"], q[1] - cam["y"], q[2] - cam["ojo"]
        fo, de = a * math.sin(r) + b * math.cos(r), a * math.cos(r) - b * math.sin(r)
        return fo * math.cos(c) - d * math.sin(c), de, fo * math.sin(c) + d * math.cos(c)      # profundidad, derecha, arriba
    L = []
    for p, col, ra in cuerpos(f):
        q = [pr(v) for v in p]
        N = np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0]))
        nn = np.linalg.norm(N)
        if nn < 1e-9:
            continue
        N = N / nn
        if np.dot(N, np.subtract([cam["x"], cam["y"], cam["ojo"]], p[0])) < 0:
            N = -N
        luz = .62 + .38 * max(0, float(np.dot(N, SOL)))
        # recorte por delante
        n0, z = [], .15
        for i in range(len(q)):
            a, b = q[i], q[(i + 1) % len(q)]
            if a[0] > z:
                n0.append(a)
            if (a[0] > z) != (b[0] > z):
                k = (z - a[0]) / (b[0] - a[0])
                n0.append(tuple(a[j] + (b[j] - a[j]) * k for j in range(3)))
        if len(n0) < 3:
            continue
        s = [(w / 2 + F * v[1] / v[0], h / 2 - F * v[2] / v[0], 1 / v[0]) for v in n0]
        for i in range(1, len(s) - 1):
            a, b, d = s[0], s[i], s[i + 1]
            x0, x1 = max(0, int(min(a[0], b[0], d[0]))), min(w - 1, int(max(a[0], b[0], d[0])) + 1)
            y0, y1 = max(0, int(min(a[1], b[1], d[1]))), min(h - 1, int(max(a[1], b[1], d[1])) + 1)
            if x0 > x1 or y0 > y1:
                continue
            D = (b[1] - d[1]) * (a[0] - d[0]) + (d[0] - b[0]) * (a[1] - d[1])
            if abs(D) < 1e-6:
                continue
            X, Y = xx[y0:y1 + 1, x0:x1 + 1] + .5, yy[y0:y1 + 1, x0:x1 + 1] + .5
            u = ((b[1] - d[1]) * (X - d[0]) + (d[0] - b[0]) * (Y - d[1])) / D
            v = ((d[1] - a[1]) * (X - d[0]) + (a[0] - d[0]) * (Y - d[1])) / D
            t_ = 1 - u - v
            m = (u >= -1e-4) & (v >= -1e-4) & (t_ >= -1e-4)
            zz = 1 / np.maximum(1e-9, u * a[2] + v * b[2] + t_ * d[2])
            m &= zz < zb[y0:y1 + 1, x0:x1 + 1]
            zb[y0:y1 + 1, x0:x1 + 1][m] = zz[m]
            im[y0:y1 + 1, x0:x1 + 1][m] = np.array(col, np.float32) * luz
        if ra:
            L.append(s)
    o = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
    if raya is not None:
        d = ImageDraw.Draw(raya, "RGBA")
        for s in L:
            d.line([(a, b) for a, b, _ in s] + [s[0][:2]], fill=(255, 40, 40, 200), width=1)
    return o


def main():
    ide, sal = sys.argv[1:3]
    a = dict(v.split("=", 1) for v in sys.argv[3:] if "=" in v)
    f = json.load(open(R + "datos/sitios/%s.json" % ide, encoding="utf-8"))
    w, h = int(a.get("w", 1000)), int(a.get("h", 786))
    if "cam" in a:
        v = [float(k) for k in a["cam"].split(",")]
        cam = dict(x=v[0], y=v[1], ojo=v[2], rumbo=v[3], cabeceo=v[4], campo=v[5] if len(v) > 5 else 75)
    else:
        v = f["vistas"][int(a.get("vista", 0))]
        cam = dict(x=v["desde"][0], y=v["desde"][1], ojo=v.get("ojo", 2.35), rumbo=v["rumbo"], cabeceo=v.get("cabeceo", 0), campo=v.get("campo", 75))
    fo = None
    if a.get("foto"):
        fo = ImageOps.exif_transpose(Image.open(a["foto"])).convert("RGB")
        if "raya" in sys.argv:
            h = int(w * fo.height / fo.width)
        fo = fo.resize((int(fo.width * h / fo.height), h), Image.LANCZOS)
    im = pinta(f, cam, w, h, fo if "raya" in sys.argv else None)
    if fo is not None:
        o = Image.new("RGB", (im.width + fo.width + 6, h), (20, 20, 20))
        o.paste(fo, (0, 0))
        o.paste(im, (fo.width + 6, 0))
        im = o
    im.save(sal, quality=88)
    print(sal, im.size)


if __name__ == "__main__":
    main()
