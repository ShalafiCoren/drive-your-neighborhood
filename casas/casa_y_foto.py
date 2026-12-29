# -*- coding: utf-8 -*-
"""Unas casas de frente en el juego, junto a su foto del Catastro.  python -I casa_y_foto.py SALIDA ref7 [ref7…] [lejos=4 h=1.8 fov=70]      o  azar=12 [tesela=0_-3 plantas=2]
La camara va delante de la fachada, en la calle. Sale casas\\vistas\\SALIDA.jpg (izquierda, la foto). Solo para mirar."""
import json, math, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFile, ImageFont
ImageFile.LOAD_TRUNCATED_IMAGES = True
sys.stdout.reconfigure(encoding="utf-8")
A = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(A); F = os.path.join(R, "miradas", "bajado", "catastro_foto")
o, N, sale = {"lejos": 4., "h": 1.8, "fov": 70., "w": 1000, "al": 750, "azar": 0, "tesela": "", "plantas": 0}, [], sys.argv[1]
for a in sys.argv[2:]:
    if "=" in a:
        k, v = a.split("="); o[k] = v if k == "tesela" else float(v)
    else:
        N.append(a)
V = json.load(open(os.path.join(A, "vistazo.json"), encoding="utf-8"))
E = {}
for f in os.listdir(os.path.join(R, "datos", "edificios")):
    if o["tesela"] and f[:-5] != o["tesela"]:
        continue
    for e in json.load(open(os.path.join(R, "datos", "edificios", f), encoding="utf-8")):
        m = None
        for q in e.get("fachadas") or []:
            if q.get("tipo") == "calle":
                c = e["partes"][q["parte"]]["poligono"][0]; p, q_ = c[q["lado"] % len(c)], c[(q["lado"] + 1) % len(c)]; W = math.dist(p, q_)
                if W > .5 and (m is None or W > m[0]):
                    m = (W, p, q_, float(q.get("retiro") or 5))
        if m:
            E[e["id"][:14]] = (m, max(int(k.get("plantas") or 1) for k in e["partes"]))
if o["azar"]:
    l = [r for r in E if (V.get(r) or {}).get("ve") == 2 and V[r]["casa"] and (not o["plantas"] or E[r][1] == o["plantas"])]
    random.Random(5).shuffle(l); N = l[:int(o["azar"])]
N = [next((r for r in E if r.startswith(n)), None) for n in N]; N = [n for n in N if n]
arg = []
for n in N:
    (W, p, q, ret), _ = E[n]
    u = ((q[0] - p[0]) / W, (q[1] - p[1]) / W); nn = (u[1], -u[0]); m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); d = ret + o["lejos"]
    arg.append("k_%s=%r,%r,%r,%r,%r,%r" % (n[:7], m[0] + nn[0] * d, m[1] + nn[1] * d, math.degrees(math.atan2(-nn[0], -nn[1])) % 360, o["h"], -4., o["fov"]))
r = subprocess.run([sys.executable, "-I", os.path.join(A, "ver.py"), "w=%d" % o["w"], "h=%d" % o["al"], "espera=30", *arg], capture_output=True, text=True, encoding="utf-8")
print(r.stdout[-300:], r.stderr[-400:])
w, h, col = 480, 360, 2
H = Image.new("RGB", (2 * w * col, h * ((len(N) + col - 1) // col)), (25, 25, 25)); fu = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 16)
for i, n in enumerate(N):
    x, y = (i % col) * 2 * w, (i // col) * h
    try:
        a = Image.open(os.path.join(F, n + ".jpg")).convert("RGB"); a.thumbnail((w, h)); H.paste(a, (x, y))
    except OSError:
        pass
    H.paste(Image.open(os.path.join(A, "vistas", "k_%s.png" % n[:7])).convert("RGB").resize((w, h)), (x + w, y))
    ImageDraw.Draw(H).text((x + 5, y + 4), "%s %dp %s/%s" % (n[:7], E[n][1], ((V.get(n) or {}).get("casa") or {}).get("bajo"), ((V.get(n) or {}).get("casa") or {}).get("alta")), font=fu, fill=(255, 230, 0), stroke_width=2, stroke_fill=(0, 0, 0))
H.save(os.path.join(A, "vistas", sale + ".jpg"), quality=88); print(H.size)
