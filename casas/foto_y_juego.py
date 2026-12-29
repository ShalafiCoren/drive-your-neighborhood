# -*- coding: utf-8 -*-
"""La foto de la calle y el juego (con mis teselas), desde el mismo sitio.  python -I foto_y_juego.py SALIDA nombre [nombre…] [h=2.4 fov=80 solo=1]
nombre = una foto de miradas\\vistas\\paseo. Sale casas\\vistas\\SALIDA.jpg (izquierda, de verdad). Solo para mirar: no sale de aqui."""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding="utf-8")
A = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(os.path.dirname(A), "miradas", "vistas", "paseo")
M = json.load(open(os.path.join(P, "miradas.json"), encoding="utf-8"))
o, N, sale = {"h": 2.4, "fov": 80., "w": 1200, "al": 900}, [], sys.argv[1]
for a in sys.argv[2:]:
    if "=" in a:
        k, v = a.split("="); o[k] = float(v)
    else:
        N.append(a)
r = subprocess.run([sys.executable, "-I", os.path.join(A, "ver.py"), "w=%d" % o["w"], "h=%d" % o["al"], *["j_%s=%r,%r,%r,%r,%r,%r" % (n, M[n]["x"], M[n]["y"], M[n]["rumbo"], o["h"], -float(M[n].get("cabeceo") or 0), o["fov"]) for n in N]], capture_output=True, text=True, encoding="utf-8")
print(r.stdout[-700:], r.stderr[-500:])
w, h = 960, 720
H = Image.new("RGB", (2 * w, h * len(N)))
fu = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 18)
for i, n in enumerate(N):
    r_ = os.path.join(P, n + ".jpg")
    a = Image.open(r_).convert("RGB") if os.path.isfile(r_) else Image.new("RGB", (960, 720), (40, 40, 40))
    k = min(a.width / w, a.height / h); a = a.crop((int((a.width - w * k) / 2), int((a.height - h * k) / 2), int((a.width + w * k) / 2), int((a.height + h * k) / 2))).resize((w, h))
    b = Image.open(os.path.join(A, "vistas", "j_%s.png" % n)).convert("RGB").resize((w, h))
    H.paste(a, (0, h * i)); H.paste(b, (w, h * i)); ImageDraw.Draw(H).text((8, h * i + 6), n, font=fu, fill=(255, 230, 0), stroke_width=2, stroke_fill=(0, 0, 0))
H.save(os.path.join(A, "vistas", sale + ".jpg"), quality=88)
print(H.size)
