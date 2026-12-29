# -*- coding: utf-8 -*-
"""Todos los sitios donde una calle pasa de una tesela de cerca a una del anillo, mirados desde el asiento.
    python -I cruces.py lista                 los escribe en lejos/pruebas/cruces.json y los cuenta
    python -I cruces.py fotos DESDE HASTA      los fotografia (12 m antes de la raya, mirando hacia fuera) y monta hojas de doce en registros/lejos/cruces_<n>.jpg"""
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import subprocess
import sys

import shapely
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import LineString, box
from shapely.ops import unary_union

CASA = _RAIZ + "/"
FOTOS = _RAIZ + "/registros/lejos/"          # carpeta de trabajo: no va a git
os.makedirs(FOTOS, exist_ok=True)
LISTA = CASA + "lejos/pruebas/cruces.json"


def lee(f):
    with open(f, encoding="utf-8") as h:
        return json.load(h)


def lista():
    cerca = [tuple(t) for t in lee(CASA + "mundo/indice.json")["teselas"]]
    lejos = {tuple(t) for t in lee(CASA + "mundo/indice_lejos.json")["teselas"]}
    g = unary_union([box(x * 250, y * 250, x * 250 + 250, y * 250 + 250) for x, y in cerca])
    r = []
    for q in lee(CASA + "datos/red.json")["tramos"]:
        l = LineString(q["linea"])
        for p in shapely.get_parts(l.intersection(g.boundary)):
            if p.is_empty:
                continue
            p = p.centroid
            s = l.project(p)
            a, b = l.interpolate(max(0, s - 6)), l.interpolate(min(l.length, s + 6))
            rumbo = math.atan2(b.x - a.x, b.y - a.y)
            fuera = (p.x + math.sin(rumbo) * 4, p.y + math.cos(rumbo) * 4)
            if g.contains(shapely.Point(fuera)):
                rumbo += math.pi
                fuera = (p.x + math.sin(rumbo) * 4, p.y + math.cos(rumbo) * 4)
            t = (math.floor(fuera[0] / 250), math.floor(fuera[1] / 250))
            if t in lejos and all(math.dist((p.x, p.y), (o["x"], o["y"])) > 7 for o in r):
                r.append(dict(x=round(p.x, 1), y=round(p.y, 1), rumbo=round(math.degrees(rumbo) % 360, 1), ancho=q["ancho"], calle=q.get("nombre"), tesela="%d_%d" % t))
    r.sort(key=lambda o: math.atan2(o["y"] + 500, o["x"] - 375))
    with open(LISTA, "w", encoding="utf-8") as h:
        json.dump(r, h, ensure_ascii=False, indent=0)
    print(len(r), "cruces")
    return r


def fotos(de, a):
    r = lee(LISTA)[de:a]
    v = []
    for k, o in enumerate(r):
        s, c = math.sin(math.radians(o["rumbo"])), math.cos(math.radians(o["rumbo"]))
        v.append("x%03d=%.1f,%.1f,%.1f,1.25,3,75" % (de + k, o["x"] - s * 11, o["y"] - c * 11, o["rumbo"]))
    for k in range(0, len(v), 12):
        p = subprocess.run([sys.executable, "-I", CASA + "lejos/guiones/mira.py", "w=1120", "h=630", "espera=16", *v[k:k + 12]], capture_output=True, text=True, encoding="utf-8")
        print(p.stdout[-300:].replace("\n", " ") if p.returncode else "tanda %d" % (k // 12), p.stderr[-400:], flush=True)
        im = Image.new("RGB", (3 * 700, 4 * 394), (20, 20, 20))
        d, f = ImageDraw.Draw(im), ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 19)
        for i, o in enumerate(r[k:k + 12]):
            n = FOTOS + "x%03d.png" % (de + k + i)
            if os.path.isfile(n):
                with Image.open(n) as q:
                    im.paste(q.convert("RGB").resize((696, 391)), (i % 3 * 700, i // 3 * 394))
            d.text((i % 3 * 700 + 6, i // 3 * 394 + 4), "%d  %.0f,%.0f  %s" % (de + k + i, o["x"], o["y"], o["tesela"]), fill=(255, 40, 40), font=f)
        im.save(FOTOS + "cruces_%d.jpg" % ((de + k) // 12), quality=88)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "lista":
        lista()
    else:
        fotos(int(sys.argv[2]), int(sys.argv[3]))
