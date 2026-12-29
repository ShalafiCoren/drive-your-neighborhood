# -*- coding: utf-8 -*-
"""Prueba a ciegas: ocho casas al azar, su foto del Catastro y el juego, sin decir cual es cual.  python -I a_ciegas.py [semilla]
Sale casas\\vistas\\ciego\\01.jpg … (izquierda y derecha al azar); la solucion, en casas\\ciego.json: no se le dice a quien mira."""
import json, math, os, random, subprocess, sys
from PIL import Image, ImageFile
ImageFile.LOAD_TRUNCATED_IMAGES = True
sys.stdout.reconfigure(encoding="utf-8")
A = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(A); F = os.path.join(R, "miradas", "bajado", "catastro_foto"); S = os.path.join(A, "vistas", "ciego")
V = json.load(open(os.path.join(A, "vistazo.json"), encoding="utf-8")); r = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 11); E = {}
for f in sorted(os.listdir(os.path.join(R, "datos", "edificios"))):
    for e in json.load(open(os.path.join(R, "datos", "edificios", f), encoding="utf-8")):
        m = None
        for q in e.get("fachadas") or []:
            if q.get("tipo") == "calle":
                c = e["partes"][q["parte"]]["poligono"][0]; p, z = c[q["lado"] % len(c)], c[(q["lado"] + 1) % len(c)]; W = math.dist(p, z)
                if W > .5 and (m is None or W > m[0]):
                    m = (W, p, z, float(q.get("retiro") or 5))
        n = e["id"][:14]
        if m and m[3] < 9 and (V.get(n) or {}).get("ve") == 2 and V[n]["casa"] and os.path.isfile(os.path.join(F, n + ".jpg")):
            E[n] = m
N, arg = r.sample(sorted(E), 8), []
for n in N:
    W, p, q, ret = E[n]; u = ((q[0] - p[0]) / W, (q[1] - p[1]) / W); nn = (u[1], -u[0]); d = ret + 6.5
    arg.append("c_%s=%r,%r,%r,1.65,-3,64" % (n[:7], (p[0] + q[0]) / 2 + nn[0] * d, (p[1] + q[1]) / 2 + nn[1] * d, math.degrees(math.atan2(-nn[0], -nn[1])) % 360))
q = subprocess.run([sys.executable, "-I", os.path.join(A, "ver.py"), "w=1000", "h=750", "espera=24", *arg], capture_output=True, text=True, encoding="utf-8")
print(q.stdout[:60], q.stderr[-300:])
os.makedirs(S, exist_ok=True); w, h, sol = 800, 560, {}
def corta(a):
    k = min(a.width / w, a.height / h); x, y = (a.width - w * k) / 2, (a.height - h * k) / 2
    return a.crop((int(x), int(y), int(x + w * k), int(y + h * k))).resize((w, h), Image.LANCZOS)
for i, n in enumerate(N):
    v = [corta(Image.open(z).convert("RGB")) for z in (os.path.join(F, n + ".jpg"), os.path.join(A, "vistas", "c_%s.png" % n[:7]))]
    g = r.random() < .5
    H = Image.new("RGB", (2 * w + 12, h), (128, 128, 128)); H.paste(v[g], (0, 0)); H.paste(v[not g], (w + 12, 0))
    H.save(os.path.join(S, "%02d.jpg" % (i + 1)), quality=88); sol["%02d" % (i + 1)] = {"casa": n, "juego": "izquierda" if g else "derecha"}
json.dump(sol, open(os.path.join(A, "ciego.json"), "w", encoding="utf-8"), indent=1); print(len(sol), "pares")
