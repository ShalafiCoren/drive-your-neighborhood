# -*- coding: utf-8 -*-
"""Tiras de casas pegadas: varias fincas seguidas de una acera en una sola imagen, de frente y con la regla de cada una.

Uso: tira.py calle TROZO_DE_CALLE [--por 6]          hojas miradas/laminas/tira_<calle>_NN.jpg y su lista .json
     tira.py ficha TROZO_DE_CALLE [--por 6]          lo mismo, con el dibujo de cada ficha debajo de su foto
En cada casa la regla vuelve a empezar: x = 0 en su linea roja. Debajo, su foto de 2014. La linde del mapa y la de la foto no caen justo en el mismo
sitio (varian hasta medio metro): sin ficha se ve cada casa con medio metro de mas por cada lado, y con ficha, justo de donde a donde dice la ficha.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageOps

import alzado as A
import ficha as F
import red
from hoja import fuente
from vistas_de import grupos, llano

SAL = os.path.join(red.RAIZ, "laminas")
Z0, Z1 = -.35, 4.3
VISTAS = {}                         # desde donde se vio cada metro; lo usa corta.py para que la ficha lo lleve dentro


def frentes(b, trozo):
    for k, v in b.items():
        if not v["ocupa"]:
            continue
        for f in v["frentes"]:
            if f["da"] and f["largo"] >= 2 and llano(trozo) in llano(f["calle"] or ""):
                (x0, y0), (x1, y1) = f["linea"]
                L = math.dist(*f["linea"])
                u = ((x1 - x0) / L, (y1 - y0) / L)
                yield {"ref": k, "f": f["nombre"], "calle": f["calle"], "p": (x0, y0), "q": (x1, y1), "L": L, "u": u, "fr": f}


def orden(b, trozo):
    """Casas seguidas de cada acera, de izquierda a derecha vistas desde la calle; las aceras largas primero."""
    gs = list(grupos(frentes(b, trozo)))
    # juntar los grupos de la misma acera aunque los separe un callejon
    for g in gs:
        for f in g:
            f["acera"] = (round(math.degrees(math.atan2(f["u"][1], f["u"][0])) / 30), )
    por = {}
    for g in gs:
        u = g[0]["u"]
        clave = (g[0]["acera"], round((g[0]["p"][0] * u[1] - g[0]["p"][1] * u[0]) / 9))
        por.setdefault(clave, []).append(g)
    sal = []
    for c, l in por.items():
        u = l[0][0]["u"]
        l.sort(key=lambda g: g[0]["p"][0] * u[0] + g[0]["p"][1] * u[1])
        sal.append([f for g in l for f in g])
    sal.sort(key=lambda s: -sum(f["L"] for f in s))
    return sal


def tope(f):
    """De donde a donde se ensena esa tapia, en su regla."""
    try:
        t = F.lee(f["ref"])["frentes"][f["f"]]["tramos"]
        return t[0]["de"], t[-1]["a"]
    except (OSError, KeyError, IndexError):
        return -.5, f["L"] + .5


def una_tira(trozo, casas, b, ppm, con_ficha):
    fu = fuente(max(13, int(ppm * .21)))
    cols = []
    for f in casas:
        L, (s0, s1) = f["L"], tope(f)
        M = max(0.0, -s0, s1 - L)
        w, h = int((s1 - s0) * ppm), int((Z1 - Z0) * ppm)
        corta = lambda i: i.crop((int(round((M + s0) * ppm)), 0, int(round((M + s0) * ppm)) + w, i.height))
        im, info = A.alzado(f["p"], f["q"], z0=Z0, z1=Z1, margen=M, ppm=ppm, regla=False)
        VISTAS.setdefault(f["ref"], {})[f["f"]] = info.get("vista") or []
        im = corta(im) if im else Image.new("RGB", (w, h), (55, 55, 60))
        d = ImageDraw.Draw(im, "RGBA")
        for m in range(1, int(s1) + 1):
            d.line([(m - s0) * ppm, 0, (m - s0) * ppm, Z1 * ppm], fill=(255, 255, 0, 70), width=1)
            d.text(((m - s0) * ppm + 2, Z1 * ppm + 2), str(m), font=fu, fill=(255, 255, 0, 255), stroke_width=1, stroke_fill=(0, 0, 0, 255))
        for k in range(0, 10):
            y = (Z1 - k / 2) * ppm
            d.line([0, y, w, y], fill=(0, 255, 255, 120 if k % 2 == 0 else 55), width=1)
            if k % 2 == 0 and k:
                d.text((3, y - fu.size - 1), "%d" % (k // 2), font=fu, fill=(0, 255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0, 255))
        for m in (0, L):
            d.line([(m - s0) * ppm + 1, 0, (m - s0) * ppm + 1, h], fill=(255, 40, 40, 255 if m == 0 else 110), width=2)
        d.text((6, 3), f["ref"][4:7] + ("" if f["f"] == "A" else " " + f["f"]), font=fuente(max(16, int(ppm * .3))), fill=(255, 90, 90), stroke_width=2, stroke_fill=(0, 0, 0))
        trozos = [im]
        if con_ficha:
            try:
                dib = corta(F.dibuja(F.lee(f["ref"]), f["f"], L, ppm, z0=Z0, z1=Z1, margen=M, fr=f["fr"]))
            except OSError:
                dib = Image.new("RGB", (w, h), (70, 30, 30))
            trozos.append(dib)
        else:
            fc = os.path.join(red.RAIZ, "bajado", "catastro_foto", f["ref"] + ".jpg")
            if os.path.exists(fc):
                i = ImageOps.exif_transpose(Image.open(fc)).convert("RGB")
                trozos.append(i.resize((w, max(1, int(i.height * w / i.width))), Image.LANCZOS))
        cols.append((trozos, w))
    H = [max((t[i].height if i < len(t) else 0) for t, _ in cols) for i in range(2)]
    W = sum(w + 2 for _, w in cols)
    r = Image.new("RGB", (W, sum(H) + 4), (18, 18, 20))
    x = 0
    for t, w in cols:
        y = 0
        for i, im in enumerate(t):
            r.paste(im, (x, y))
            y += H[i] + 4
        x += w + 2
    return r


def main():
    que, trozo = sys.argv[1], sys.argv[2]
    por = int(sys.argv[sys.argv.index("--por") + 1]) if "--por" in sys.argv else 6
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    os.makedirs(SAL, exist_ok=True)
    nombre = llano(trozo).replace(" ", "")
    n = 0
    lista = []
    for acera in orden(b, trozo):
        i = 0
        while i < len(acera):
            tanda = [acera[i]]
            i += 1
            while i < len(acera) and len(tanda) < por and sum(f["L"] for f in tanda) + acera[i]["L"] < 36:
                tanda.append(acera[i])
                i += 1
            n += 1
            ppm = min(105, 2250 / sum(b_ - a for a, b_ in map(tope, tanda)))
            im = una_tira(trozo, tanda, b, ppm, que == "ficha")
            s = os.path.join(SAL, "tira_%s_%02d%s.jpg" % (nombre, n, "_ficha" if que == "ficha" else ""))
            im.save(s, quality=88)
            lista.append({"tira": s, "casas": [{"id": f["ref"], "frente": f["f"], "largo": round(f["L"], 2)} for f in tanda]})
            print(os.path.basename(s), im.size, "%.0f px/m" % ppm, " ".join("%s:%s(%.1f)" % (f["ref"][:7], f["f"], f["L"]) for f in tanda))
    json.dump(lista, open(os.path.join(SAL, "tira_%s.json" % nombre), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    if que != "ficha":
        A.guarda_calle("desde", nombre, {k + ":" + f: w for k, v in VISTAS.items() for f, w in v.items()})


if __name__ == "__main__":
    main()
