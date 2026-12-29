# -*- coding: utf-8 -*-
"""Camara de cualquier foto (libre o de calle): ajustar, medir, enderezar una pared y comparar con la ficha.
foto.py ID ini NOMBRE RUTA x,y,ojo,rumbo,cabeceo[,f]      f = focal en pixeles; si falta, 0.75 x lado largo (telefono)
foto.py ID calle NN                                       trae la vista NN de vistas.json (con lo que ajusto cam.py) como foto "NN"
foto.py ID ajusta NOMBRE "px,py=X,Y,Z" ... [libre=x,y,ojo,rumbo,cabeceo,alabeo,f] [dist=20]
foto.py ID tri "N:px,py" "N:px,py" ...
foto.py ID suelo N px,py ... | nivel N z px,py ... | alto N X,Y px,py ... | pared N X0,Y0 X1,Y1 px,py ... | pixel N X,Y,Z ...
foto.py ID recti N X0,Y0 X1,Y1 z0 z1 SAL.jpg [pxm=60] [m=1] [desde=0]    la pared, de frente, con regla en metros
foto.py ID planta N x0,y0 x1,y1 SAL.jpg [pxm=20] [z=0]          el suelo, visto desde arriba
foto.py ID pinta N SAL.jpg [w=1000] [raya]                      la ficha junto a la foto
"""
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

SP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SP)
R = _RAIZ + "/"
K = ("x", "y", "ojo", "rumbo", "cabeceo", "alabeo", "f")


def fich(ide):
    return os.path.join(SP, "fotos_%s.json" % ide)


def carga(ide):
    return json.load(open(fich(ide), encoding="utf-8")) if os.path.exists(fich(ide)) else {}


def guarda(ide, q):
    json.dump(q, open(fich(ide), "w", encoding="utf-8"), indent=0, ensure_ascii=False)


def ejes(q):
    c, r, a = math.radians(q["cabeceo"]), math.radians(q["rumbo"]), math.radians(q["alabeo"])
    fw = np.array([math.sin(r) * math.cos(c), math.cos(r) * math.cos(c), -math.sin(c)])
    de = np.array([math.cos(r), -math.sin(r), 0.0])
    up = np.cross(de, fw)
    return fw, de * math.cos(a) + up * math.sin(a), up * math.cos(a) - de * math.sin(a)


def pixel(q, P):
    fw, de, up = ejes(q)
    v = np.asarray(P, float) - np.array([q["x"], q["y"], q["ojo"]])
    p = v @ fw
    p = np.where(np.abs(p) < .02, .02, p)
    return q["w"] / 2 + q["f"] * (v @ de) / p, q["h"] / 2 - q["f"] * (v @ up) / p, p


def rayo(q, px, py):
    fw, de, up = ejes(q)
    d = fw * q["f"] + de * (px - q["w"] / 2) + up * (q["h"] / 2 - py)
    return d / np.linalg.norm(d), np.array([q["x"], q["y"], q["ojo"]])


def ajusta(q, pares, libre, dist=20.0):
    sig = {"x": dist, "y": dist, "ojo": .35, "rumbo": 40.0, "cabeceo": 15.0, "alabeo": 1.5, "f": .12 * q["f"]}
    p0 = {k: q[k] for k in K}
    mejor = None
    for sx, sy, sr in ((0, 0, 0), (3, 0, 0), (-3, 0, 0), (0, 3, 0), (0, -3, 0), (0, 0, 12), (0, 0, -12)):
        p = dict(q)
        p["x"] += sx if "x" in libre else 0
        p["y"] += sy if "y" in libre else 0
        p["rumbo"] += sr if "rumbo" in libre else 0

        def res(p):
            r = []
            for (u, v), P in pares:
                a, b, pr = pixel(p, P)
                pen = 0 if pr > .1 else 500
                if u is not None:
                    r.append((float(a) - u) / 4.0 + pen)
                if v is not None:
                    r.append((float(b) - v) / 4.0 + pen)
            return np.array(r + [(p[k] - p0[k]) / sig[k] for k in libre])
        lam, r0 = 1e-2, res(p)
        for _ in range(200):
            J = []
            for k in libre:
                t = dict(p)
                h = 1e-3 if k != "f" else .1
                t[k] += h
                J.append((res(t) - r0) / h)
            J = np.array(J).T
            A, g = J.T @ J, J.T @ r0
            d = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), -g)
            t = dict(p)
            for k, w in zip(libre, d):
                t[k] += float(w)
            r1 = res(t)
            if r1 @ r1 < r0 @ r0:
                p, r0, lam = t, r1, lam / 3
                if np.abs(d).max() < 1e-6:
                    break
            else:
                lam *= 4
                if lam > 1e9:
                    break
        if mejor is None or r0 @ r0 < mejor[0]:
            mejor = (float(r0 @ r0), p)
    p = mejor[1]
    e = []
    for (u, v), P in pares:
        a, b, _ = pixel(p, P)
        e.append((round(float(a) - u, 1) if u is not None else None, round(float(b) - v, 1) if v is not None else None))
    p["rumbo"] %= 360
    return p, e


def corta(d, o, z):
    t = (z - o[2]) / d[2]
    return round(float(o[0] + d[0] * t), 2), round(float(o[1] + d[1] * t), 2)


def pared(q, px, py, a, b):
    d, o = rayo(q, px, py)
    L = math.dist(a, b)
    u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    n = (u[1], -u[0])
    t = ((a[0] - o[0]) * n[0] + (a[1] - o[1]) * n[1]) / (d[0] * n[0] + d[1] * n[1])
    x, y = o[0] + d[0] * t, o[1] + d[1] * t
    return round(float((x - a[0]) * u[0] + (y - a[1]) * u[1]), 2), round(float(o[2] + d[2] * t), 2)


def tri(q, l):
    A, b, E = np.zeros((3, 3)), np.zeros(3), np.eye(3)
    for n, px, py in l:
        d, o = rayo(q[n], px, py)
        A += E - np.outer(d, d)
        b += (E - np.outer(d, d)) @ o
    P = np.linalg.solve(A, b)
    return [round(float(v), 2) for v in P], [round(float(np.linalg.norm((E - np.outer(d, d)) @ (P - o))), 2) for d, o in (rayo(q[n], x, y) for n, x, y in l)]


def abre(q):
    return ImageOps.exif_transpose(Image.open(q["ruta"])).convert("RGB")


def coge(im, u, v, ok):
    a = np.asarray(im, np.float32)
    H, W = a.shape[:2]
    ok &= (u >= 0) & (v >= 0) & (u < W - 1) & (v < H - 1)
    u, v = np.where(ok, u, 0), np.where(ok, v, 0)
    i, j = v.astype(int), u.astype(int)
    k, m = (v - i)[..., None], (u - j)[..., None]
    o = a[i, j] * (1 - k) * (1 - m) + a[i, j + 1] * (1 - k) * m + a[i + 1, j] * k * (1 - m) + a[i + 1, j + 1] * k * m
    o[~ok] = 20
    return Image.fromarray(np.clip(o, 0, 255).astype(np.uint8))


def regla(im, x0, z1, pxm, m=1.0, signo=-1):
    """Rejilla cada m metros. x0: valor del borde izquierdo; z1: valor del borde de arriba."""
    d, fu = ImageDraw.Draw(im, "RGBA"), ImageFont.truetype("arial.ttf", 13)
    dec = 0 if m >= 1 else 1
    v = math.ceil(x0 / m) * m
    while (v - x0) * pxm < im.width:
        a = (v - x0) * pxm
        d.line([a, 0, a, im.height], fill=(255, 255, 0, 80))
        d.text((a + 2, 1), "%.*f" % (dec, v), font=fu, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        v += m
    v = math.floor(z1 / m) * m
    while (z1 - v) * pxm < im.height:
        a = (z1 - v) * pxm
        d.line([0, a, im.width, a], fill=(0, 255, 255, 80))
        d.text((1, a + 1), "%.*f" % (dec, v), font=fu, fill=(0, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
        v -= m
    return im


def recti(q, a, b, z0, z1, pxm=60, m=1.0, desde=0.0, hasta=None):
    L = math.dist(a, b)
    hasta = L if hasta is None else hasta
    u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    w, h = int((hasta - desde) * pxm), int((z1 - z0) * pxm)
    yy, xx = np.mgrid[0:h, 0:w]
    s, z = desde + (xx + .5) / pxm, z1 - (yy + .5) / pxm
    U, V, p = pixel(q, np.stack([a[0] + u[0] * s, a[1] + u[1] * s, z], -1))
    return regla(coge(abre(q), U, V, p > .1), desde, z1, pxm, m)


if __name__ == "__main__":
    ide, que = sys.argv[1:3]
    a = sys.argv[3:]
    q = carga(ide)
    num = lambda s: [None if v == "-" else float(v) for v in s.split(",")]
    op = dict(s.split("=", 1) for s in a if "=" in s and "," not in s.split("=", 1)[0])
    if que == "ini":
        n, ruta, v = a[0], a[1], num(a[2])
        im = ImageOps.exif_transpose(Image.open(ruta))
        q[n] = {"ruta": ruta, "w": im.width, "h": im.height, "x": v[0], "y": v[1], "ojo": v[2], "rumbo": v[3], "cabeceo": v[4], "alabeo": 0.0, "f": v[5] if len(v) > 5 else .75 * max(im.size)}
        guarda(ide, q)
        print(n, q[n])
    elif que == "calle":
        import cam
        c = cam.carga(ide)
        for n in a:
            v = c[n]
            q[n] = {"ruta": R + "miradas/vistas/sitios/%s/%s.jpg" % (ide, n), "w": 1400, "h": 1100, "x": v["x"], "y": v["y"], "ojo": v["ojo"], "rumbo": v["rumbo"], "cabeceo": v["cabeceo"], "alabeo": 0.0, "f": 912.0}
            print(n, {k: round(q[n][k], 2) for k in K})
        guarda(ide, q)
    elif que == "ajusta":
        n = a[0]
        pares = []
        for s in a[1:]:
            if s.startswith(("libre=", "dist=")):
                continue
            i, p = s.split("=")
            pares.append((tuple(num(i)), tuple(num(p))))
        libre = op.get("libre", "x,y,ojo,rumbo,cabeceo,alabeo,f").split(",")
        p, e = ajusta(q[n], pares, libre, float(op.get("dist", 20)))
        q[n] = p
        guarda(ide, q)
        print(n, {k: round(p[k], 2) for k in K}, "error px", e)
    elif que == "tri":
        l = []
        for s in a:
            n, v = s.rsplit(":", 1)
            l.append((n, *num(v)))
        print(*tri(q, l))
    elif que == "recti":
        l = [s for s in a if "=" not in s]
        im = recti(q[l[0]], num(l[1]), num(l[2]), float(l[3]), float(l[4]), float(op.get("pxm", 60)), float(op.get("m", 1)), float(op.get("desde", 0)), float(op["hasta"]) if "hasta" in op else None)
        im.save(l[5], quality=90)
        print(l[5], im.size)
    elif que == "planta":
        l = [s for s in a if "=" not in s]
        (x0, y0), (x1, y1), pxm = num(l[1]), num(l[2]), float(op.get("pxm", 20))
        yy, xx = np.mgrid[0:int((y1 - y0) * pxm), 0:int((x1 - x0) * pxm)]
        U, V, p = pixel(q[l[0]], np.stack([x0 + (xx + .5) / pxm, y1 - (yy + .5) / pxm, np.full(xx.shape, float(op.get("z", 0)))], -1))
        im = regla(coge(abre(q[l[0]]), U, V, p > .1), x0, y1, pxm, float(op.get("m", 5)))
        im.save(l[3], quality=90)
        print(l[3], im.size)
    elif que == "pinta":
        sys.path.insert(0, R + "miradas/sitios")
        import _pinta
        l = [s for s in a if "=" not in s]
        c = q[l[0]]
        w = int(op.get("w", 1000))
        h = int(w * c["h"] / c["w"])
        fo = abre(c).resize((w, h), Image.LANCZOS)
        if abs(c["alabeo"]) > .05:
            fo = fo.rotate(-c["alabeo"], resample=Image.BICUBIC)
        f = json.load(open(R + "datos/sitios/%s.json" % ide, encoding="utf-8"))
        v = dict(x=c["x"], y=c["y"], ojo=c["ojo"], rumbo=c["rumbo"], cabeceo=c["cabeceo"], campo=2 * math.degrees(math.atan(c["w"] / 2 / c["f"])))
        im = _pinta.pinta(f, v, w, h, fo if "raya" in a else None)
        o = Image.new("RGB", (2 * w + 6, h), (20, 20, 20))
        o.paste(fo, (0, 0))
        o.paste(im, (w + 6, 0))
        o.save(l[1], quality=88)
        print(l[1], o.size)
    else:
        n = a[0]
        c = q[n]
        if que == "suelo":
            for s in a[1:]:
                print(s, "->", corta(*rayo(c, *num(s)), 0))
        elif que == "nivel":
            for s in a[2:]:
                print(s, "->", corta(*rayo(c, *num(s)), float(a[1])))
        elif que == "alto":
            X = num(a[1])
            for s in a[2:]:
                d, o = rayo(c, *num(s))
                print(s, "->", round(float(o[2] + math.hypot(X[0] - o[0], X[1] - o[1]) * d[2] / math.hypot(d[0], d[1])), 2))
        elif que == "pared":
            for s in a[3:]:
                print(s, "->", pared(c, *num(s), num(a[1]), num(a[2])))
        elif que == "pixel":
            for s in a[1:]:
                u, v, _ = pixel(c, num(s))
                print(s, "->", round(float(u)), round(float(v)))
