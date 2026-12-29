# -*- coding: utf-8 -*-
"""Pinta lo que hay en datos\\ (lo mismo que lee el juego) encima de la foto. Uso: python -I pinta_datos.py x0 y0 x1 y1 pixeles salida.jpg [capas]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
from recorte import orto
from PIL import Image, ImageDraw, ImageFont
x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]; W = int(sys.argv[5])
capas = sys.argv[7].split(",") if len(sys.argv) > 7 else ["calzadas", "aceras", "bordillos", "edificios", "tapias", "marcas", "arboles", "mobiliario", "calles"]
S = 2 if W <= 1100 else 1
W *= S
im = orto(x0, y0, x1, y1, W).convert("RGBA"); k = W / (x1 - x0)
p = lambda q: ((q[0] - x0) * k, (y1 - q[1]) * k)
F = ImageFont.truetype("arial.ttf", 12 * S)
TIPO = {"baldosa_roja": (255, 90, 90, 90), "baldosa_gris": (0, 255, 120, 80), "mediana": (255, 220, 0, 120), "isleta": (0, 220, 220, 100)}
if "lineas" in capas:                                          # solo contornos, para ver la foto debajo
    TIPO = {k: (0, 0, 0, 0) for k in TIPO}
COL = {"asfalto": (60, 90, 255, 0 if "lineas" in capas else 80), "tierra": (200, 120, 0, 110), "hormigon": (150, 150, 255, 110), "adoquin": (255, 0, 255, 90)}
def lee(capa, i, j):
    f = os.path.join(c.DATOS, capa, c.nombre(i, j) + ".json")
    return c.lee_json(f) if os.path.exists(f) else []
capa2 = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(capa2)
def poli(an, relleno, borde):
    m = Image.new("L", im.size, 0); dm = ImageDraw.Draw(m)
    dm.polygon([p(q) for q in an[0]], fill=255)
    for a in an[1:]: dm.polygon([p(q) for q in a], fill=0)
    if relleno: capa2.paste(relleno, (0, 0), m)
    for a in an: ImageDraw.Draw(capa2).line([p(q) for q in a + a[:1]], fill=borde, width=S)
T = [(i, j) for i in range(int(x0 // 250), int(x1 // 250) + 1) for j in range(int(y0 // 250), int(y1 // 250) + 1)]
for i, j in T:
    if "calzadas" in capas:
        for q in lee("calzadas", i, j): poli(q["poligono"], COL[q["firme"]], (0, 40, 255, 255))
    if "aceras" in capas:
        for q in lee("aceras", i, j): poli(q["poligono"], TIPO.get(q["tipo"], (0, 255, 120, 80)), {"baldosa_roja": (255, 60, 60, 255), "mediana": (255, 220, 0, 255)}.get(q["tipo"], (0, 200, 80, 255)))
d = ImageDraw.Draw(capa2)
for i, j in T:
    if "edificios" in capas:
        for q in lee("edificios", i, j):
            for n, a in enumerate(q["partes"]):
                e = a["poligono"][0]
                for f in q["fachadas"]:
                    if f["parte"] == n:
                        u, v = e[f["lado"]], e[(f["lado"] + 1) % len(e)]
                        d.line([p(u), p(v)], fill={"calle": (255, 40, 40, 255), "patio": (255, 220, 0, 255), "medianera": (0, 0, 0, 255)}[f["tipo"]], width=2 * S)
                x = sum(u[0] for u in e) / len(e), sum(u[1] for u in e) / len(e)
                d.text(p(x), str(a["plantas"]), fill=(255, 255, 255, 255), font=F, anchor="mm", stroke_width=1, stroke_fill=(0, 0, 0, 255))
    if "bordillos" in capas:
        for q in lee("bordillos", i, j):
            l = [p(a) for a in q["linea"]]; d.line(l, fill=(255, 255, 255, 255), width=2 * S)
            if len(l) > 1:
                m = len(l) // 2; a, b = l[m - 1], l[m]; h = max(1e-6, ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** .5); r = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                d.line([r, (r[0] - (b[1] - a[1]) / h * 8 * S, r[1] + (b[0] - a[0]) / h * 8 * S)], fill=(255, 0, 255, 255), width=S)     # hacia la calzada (derecha)
    if "tapias" in capas:
        for q in lee("tapias", i, j): d.line([p(a) for a in q["linea"]], fill={"seto": (0, 255, 0, 255), "malla": (180, 180, 180, 255)}.get(q["tipo"], (255, 140, 0, 255)), width=2 * S)
    if "marcas" in capas:
        for q in lee("marcas", i, j):
            if "poligono" in q: poli(q["poligono"], (255, 255, 255, 120), (255, 255, 0, 255))
            else: d.line([p(a) for a in q["linea"]], fill=(255, 255, 0, 255), width=S)
    if "arboles" in capas:
        for a in lee("arboles", i, j):
            u = p(a); r = a[3] / 2 * k; d.ellipse([u[0] - r, u[1] - r, u[0] + r, u[1] + r], outline=(0, 255, 0, 255), width=S)
    if "mobiliario" in capas:
        for a in lee("mobiliario", i, j):
            u = p(a); d.rectangle([u[0] - 3 * S, u[1] - 3 * S, u[0] + 3 * S, u[1] + 3 * S], fill=(255, 0, 255, 255))
if "calles" in capas:                                         # lo medido a pie de calle
    import glob, math
    for f in glob.glob(os.path.join(c.DATOS, "calles", "*.json")):
        q = c.lee_json(f)
        for a in q.get("arboles", ()):
            u = p((a["x"], a["y"])); r = (a.get("copa") or 3) / 2 * k; d.ellipse([u[0] - r, u[1] - r, u[0] + r, u[1] + r], outline=(0, 255, 0, 255), width=S)
        for a in q.get("cosas", ()):
            u = p((a["x"], a["y"])); w = math.radians(a.get("rumbo") or 0); g = 2.0 * k
            col = (255, 255, 0, 255) if a["que"] == "farola" else (0, 255, 255, 255) if a["que"].startswith("semaf") else (255, 0, 255, 255)
            d.rectangle([u[0] - 3 * S, u[1] - 3 * S, u[0] + 3 * S, u[1] + 3 * S], fill=col); d.line([u, (u[0] + math.sin(w) * g, u[1] - math.cos(w) * g)], fill=col, width=S)
im = Image.alpha_composite(im, capa2).convert("RGB")
if S > 1: im = im.resize((im.width // S, im.height // S), Image.Resampling.LANCZOS)
im.save(sys.argv[6], quality=90)
