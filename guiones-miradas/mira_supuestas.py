# -*- coding: utf-8 -*-
"""Dibuja una fila de casas supuestas (viste.py), una al lado de otra, para ver si la calle parece de aqui.
Uso: mira_supuestas.py SALIDA MANZANA [cuantas]     ej.: mira_supuestas.py x.jpg 31748 14"""
import copy
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ficha
from PIL import Image, ImageDraw
from hoja import fuente

R = _RAIZ + "/datos/supuestas"
VUELVE = {"celosia": "celosia", "reja": "reja", "malla": "malla", "balaustrada": "balaustrada", "lamas": "lamas"}


def cruda(f, fr):
    """De la forma del juego a la de las fichas, lo justo para el dibujo."""
    t2 = []
    for t in copy.deepcopy(fr["tramos"]):
        e, capas = t.pop("encima", None), []
        while e:
            s = e.pop("luego", None)
            e["que"] = e.get("visto", e["que"])
            if e.get("color_detras"):
                e["forro"] = e["color_detras"]
            capas.append(e)
            e = s
        if capas:
            t["encima"] = capas
        if t["que"] == "pilar":
            t["remate"] = {"losa": "plano"}.get(t.get("remate"), t.get("remate"))
        for z in ("base", "zocalo"):
            if isinstance(t.get(z), dict) and t[z].get("visto"):
                t[z]["acabado"] = t[z]["visto"]
        t2.append(t)
    ve = [dict(v, que=v.get("visto", v["que"])) for v in fr["verde"]]
    return {"id": f["id"], "frentes": {fr["nombre"]: {"tramos": t2, "verde": ve, "cosas": fr["cosas"]}}, "casa": {"color": f.get("color_pared") or "#e9e4d9"}}


if __name__ == "__main__":
    sal, man, n = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 12
    L = []
    for a in os.listdir(R):
        L += [f for f in json.load(open(os.path.join(R, a), encoding="utf-8")) if f["id"].startswith(man)]
    L.sort(key=lambda f: (round(math.atan2(f["frentes"][0]["linea"][1][1] - f["frentes"][0]["linea"][0][1], f["frentes"][0]["linea"][1][0] - f["frentes"][0]["linea"][0][0]), 1), f["frentes"][0]["linea"][0]))
    ims = []
    for f in L[:n]:
        q = f["frentes"][0]
        ppm = 42
        im = ficha.dibuja(cruda(f, q), q["nombre"], q["largo"], ppm, z0=-.3, z1=4.2, margen=0, limites=False)
        ImageDraw.Draw(im).text((3, 3), "%s<%s" % (f["id"][:7], f["modelo"][:7]), font=fuente(13), fill=(20, 20, 20))
        ims.append(im)
    filas, fila, w = [], [], 0
    for i in ims:
        if fila and w + i.width > 1600:
            filas.append(fila)
            fila, w = [], 0
        fila.append(i)
        w += i.width
    filas.append(fila)
    o = Image.new("RGB", (1620, sum(max(i.height for i in f) + 8 for f in filas)), (20, 20, 20))
    y = 0
    for f in filas:
        x = 0
        for i in f:
            o.paste(i, (x, y))
            x += i.width
        y += max(i.height for i in f) + 8
    o.save(sal, quality=88)
    print(sal, o.size, len(L))
