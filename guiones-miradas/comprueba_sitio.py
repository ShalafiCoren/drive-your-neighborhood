# -*- coding: utf-8 -*-
"""Comprueba una ficha de sitio (datos/sitios/<id>.json) y la dibuja: la planta sobre la foto aerea y cada cara con su regla.
Uso: comprueba_sitio.py ID [ID…]     ->  miradas/laminas/sitios/<id>_ficha.jpg     (o `todas`)"""
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw

import planta
from hoja import fuente

R = _RAIZ
NO = "buzon alarma perro matricula telefonillo vecin apellido familia camara vigilancia".split()
HACE_FALTA = ("id", "nombre", "tipo", "zona", "sitio", "inconfundible", "colores", "seguro")
VOL = {"prisma", "cilindro", "cono", "cupula", "piramide", "cuatro_aguas", "dos_aguas", "monton"}


def col(c, C, si=(200, 200, 200)):
    c = C.get(c, c)
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) if isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c) else si


def cotas(l):
    return l[0] if l and isinstance(l[0][0], (list, tuple)) else l


def mira(ide):
    p = os.path.join(R, "datos", "sitios", ide + ".json")
    t = open(p, encoding="utf-8").read()
    f, mal = json.loads(t), []
    mal += ["falta `%s`" % k for k in HACE_FALTA if f.get(k) in (None, "", [], {})]
    mal += ["palabra que no puede ir: " + w for w in NO if w in t.lower()]
    C = f.get("colores") or {}
    for v in f.get("volumenes") or []:
        if v.get("que") not in VOL:
            mal.append("volumen desconocido: %s" % v.get("que"))
        z = v.get("z") or [0, 0]
        if not (len(z) == 2 and -3 <= z[0] < z[1] <= 80):
            mal.append("z rara en %s: %s" % (v.get("que"), z))
        for q in cotas(v.get("poligono") or []):
            if math.dist(q, f["sitio"]) > 400:
                mal.append("un punto a mas de 400 m del sitio: %s" % q)
                break
    for c in f.get("caras") or []:
        L = math.dist(*c["linea"])
        for q in c.get("piezas") or []:
            x = q.get("x")
            if isinstance(x, list) and all(isinstance(v, (int, float)) for v in x) and not (-1.5 <= x[0] < x[1] <= L + 1.5):
                mal.append("cara %s: %s con x %s fuera de 0-%.1f" % (c.get("nombre"), q.get("que"), x, L))
    # dibujo
    ims = []
    pts = [q for v in f.get("volumenes") or [] for q in cotas(v.get("poligono") or [])] + [q for c in f.get("caras") or [] for q in c["linea"]] + [v["centro"] for v in f.get("volumenes") or [] if v.get("centro")] + [q["sitio"] for q in f.get("sueltos") or [] if q.get("sitio")] + [f["sitio"]]
    r = max(12, max(max(abs(q[0] - f["sitio"][0]), abs(q[1] - f["sitio"][1])) for q in pts) + 6)
    x0, y1 = f["sitio"][0] - r, f["sitio"][1] + r
    im, k = planta.foto(x0, f["sitio"][1] - r, f["sitio"][0] + r, y1, 900)
    d, s, fu = ImageDraw.Draw(im, "RGBA"), 900 / (2 * r), fuente(14)
    P = lambda q: ((q[0] - x0) * s, (y1 - q[1]) * s)
    for v in f.get("volumenes") or []:
        c = col(v.get("techo") or v.get("teja") or v.get("color"), C)
        if v.get("poligono"):
            l = [P(q) for q in cotas(v["poligono"])]
            d.polygon(l, fill=c + (120,), outline=(255, 40, 40, 255))
            m = (sum(a for a, _ in l) / len(l), sum(b for _, b in l) / len(l))
        elif v.get("centro"):
            m, a = P(v["centro"]), v.get("radio", 1) * s
            d.ellipse([m[0] - a, m[1] - a, m[0] + a, m[1] + a], fill=c + (120,), outline=(255, 40, 40, 255))
        else:
            continue
        d.text((m[0] - 14, m[1] - 8), "%g-%g" % tuple(v.get("z") or (0, 0)), font=fu, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    for c in f.get("caras") or []:
        a, b = [P(q) for q in c["linea"]]
        d.line([a, b], fill=(0, 255, 255, 255), width=4)
        d.text(a, str(c.get("nombre")), font=fu, fill=(0, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    for q in f.get("sueltos") or []:
        if q.get("sitio"):
            a = P(q["sitio"])
            d.ellipse([a[0] - 4, a[1] - 4, a[0] + 4, a[1] + 4], fill=(255, 220, 0, 255))
            d.text((a[0] + 5, a[1] - 8), str(q.get("que")), font=fuente(12), fill=(255, 220, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    for v in f.get("vistas") or []:
        if v.get("desde") and v.get("rumbo") is not None:
            a = P(v["desde"])
            t = math.radians(v["rumbo"])
            d.line([a, (a[0] + 40 * math.sin(t), a[1] - 40 * math.cos(t))], fill=(80, 255, 80, 255), width=3)
    ims.append(im)
    for c in f.get("caras") or []:
        L = math.dist(*c["linea"])
        zs = [q["z"][1] for q in c.get("piezas") or [] if isinstance(q.get("z"), list) and isinstance(q["z"][1], (int, float))] + [v["z"][1] for v in f.get("volumenes") or [] if v.get("z")]
        zt = min(60, max(zs or [5]) + 1.5)
        pm = min(60, 1300 / (L + 2), 800 / (zt + 1))
        im = Image.new("RGB", (int((L + 2) * pm), int((zt + 1) * pm)), (150, 190, 225))
        d, h = ImageDraw.Draw(im, "RGBA"), im.height
        Q = lambda x, z: ((x + 1) * pm, h - (z + .6) * pm)
        d.rectangle([0, Q(0, 0)[1], im.width, h], fill=(170, 165, 158))
        u = [(c["linea"][1][i] - c["linea"][0][i]) / L for i in (0, 1)]
        n = (u[1], -u[0])
        vol = []
        for v in f.get("volumenes") or []:                               # los cuerpos, proyectados sobre la cara, de atras adelante
            l = cotas(v.get("poligono") or []) or ([[v["centro"][0] + v.get("radio", 1) * math.cos(t), v["centro"][1] + v.get("radio", 1) * math.sin(t)] for t in [i * math.pi / 8 for i in range(16)]] if v.get("centro") else [])
            if l:
                xs = [(q[0] - c["linea"][0][0]) * u[0] + (q[1] - c["linea"][0][1]) * u[1] for q in l]
                hf = max((q[0] - c["linea"][0][0]) * n[0] + (q[1] - c["linea"][0][1]) * n[1] for q in l)
                vol.append((hf, min(xs), max(xs), v))
        for hf, a, b, v in sorted(vol, key=lambda q: q[0]):
            z0, z1 = v["z"]
            g = col(v.get("teja") or v.get("color"), C)
            if v["que"] in ("cono", "piramide", "cuatro_aguas", "cupula", "monton", "dos_aguas"):
                m = (a + b) / 2
                q = [Q(a, z0), Q(b, z0), Q(m, z1)] if v["que"] in ("cono", "piramide", "monton") else [Q(a, z0), Q(b, z0), Q(b - (b - a) * .2, z1), Q(a + (b - a) * .2, z1)]
                d.polygon(q, fill=g, outline=(90, 90, 90))
            else:
                d.rectangle([*Q(a, z1), *Q(b, z0)], fill=g, outline=(90, 90, 90))
        for q in sorted(c.get("piezas") or [], key=lambda q: -(q["d"][0] if isinstance(q.get("d"), list) else q.get("d") or 0)):
            if q.get("puntos"):
                d.polygon([Q(*w) for w in q["puntos"]], fill=col(q.get("color"), C), outline=(70, 70, 70))
                continue
            x, z = q.get("x"), q.get("z")
            if not (isinstance(x, list) and isinstance(z, list) and all(isinstance(v, (int, float)) for v in x + z)):
                continue
            g = col(q.get("color") or q.get("cristal") or q.get("marco"), C, (70, 80, 90) if q["que"] == "hueco" else (200, 200, 200))
            if q["que"] == "rotulo":
                d.text(Q(x[0], z[1]), q.get("texto", ""), font=fuente(max(9, int((z[1] - z[0]) * pm))), fill=g)
            elif q["que"] == "barandilla":
                for i in range(int((x[1] - x[0]) / .15) + 1):
                    d.line([Q(x[0] + i * .15, z[0]), Q(x[0] + i * .15, z[1])], fill=g, width=1)
                d.line([Q(x[0], z[1]), Q(x[1], z[1])], fill=g, width=2)
            else:
                d.rectangle([*Q(x[0], z[1]), *Q(x[1], z[0])], fill=g, outline=col(q.get("marco"), C, (70, 70, 70)), width=max(1, int((q.get("marco_ancho") or .02) * pm)))
                if q.get("arriba") == "arco":
                    w = (x[1] - x[0]) / 2
                    d.pieslice([*Q(x[0], z[1] + w), *Q(x[1], z[1] - w)], 180, 360, fill=g)
        for i in range(0, int(L) + 1):
            d.line([Q(i, 0), (Q(i, 0)[0], Q(i, 0)[1] + (10 if i % 5 else 16))], fill=(60, 60, 60))
            if i % 5 == 0:
                d.text((Q(i, 0)[0] + 2, Q(i, 0)[1] + 3), str(i), font=fu, fill=(20, 20, 20))
        for i in range(0, int(zt) + 1):
            d.line([(0, Q(0, i)[1]), (8, Q(0, i)[1])], fill=(60, 60, 60))
            if i % 2 == 0:
                d.text((10, Q(0, i)[1] - 8), str(i), font=fu, fill=(20, 20, 20))
        d.text((40, 4), "%s: %s" % (ide, c.get("nombre")), font=fuente(16), fill=(10, 10, 10))
        ims.append(im)
    w = max(i.width for i in ims)
    o, y = Image.new("RGB", (w, sum(i.height + 8 for i in ims)), (25, 25, 25)), 0
    for i in ims:
        o.paste(i, (0, y))
        y += i.height + 8
    s = os.path.join(R, "miradas", "laminas", "sitios", ide + "_ficha.jpg")
    os.makedirs(os.path.dirname(s), exist_ok=True)
    o.save(s, quality=88)
    print(ide, "BIEN" if not mal else "MAL", o.size, s)
    for m in mal:
        print("   -", m)
    return not mal


if __name__ == "__main__":
    l = sys.argv[1:]
    if l == ["todas"]:
        l = sorted(n[:-5] for n in os.listdir(os.path.join(R, "datos", "sitios")) if n.endswith(".json"))
    sys.exit(0 if all([mira(i) for i in l]) else 1)
