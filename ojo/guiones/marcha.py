# -*- coding: utf-8 -*-
"""Busca en un tramo en marcha lo que aparece de golpe y lo que parpadea, para saber dónde mirar. No decide nada: saca recortes de los momentos sospechosos y los miro yo.
    python -I marcha.py CRUDO.h264 CARPETA_TEMPORAL NOMBRE [cuantos=10] [tope=0.86]
Golpe: un trozo de imagen que cambia de un fotograma al siguiente más de lo que explica el movimiento, y solo en ese momento. Parpadeo: A, B, A.
Con el coche parado (NOMBRE acaba en _quieto) saca además el mapa de lo que no se está quieto."""
import json
import os
import subprocess
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

FF = os.environ.get("FFMPEG", "ffmpeg")
crudo, tmp, nom = sys.argv[1:4]
o = dict(cuantos=10, tope=.86)
for a in sys.argv[4:]:
    k, v = a.split("=")
    o[k] = float(v)
os.makedirs(tmp, exist_ok=True)
W, H, w, h, B = 1920, 1080, 480, 272, 16
F = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 18)


def lee(ancho, alto, filtro="", pix="gray"):
    c = 1 if pix == "gray" else 3
    p = subprocess.run([FF, "-v", "error", "-r", "30", "-i", crudo, "-vf", "%sscale=%d:%d:flags=area" % (filtro, ancho, alto), "-f", "rawvideo", "-pix_fmt", pix, "-threads", "4", "-"], capture_output=True, creationflags=0x4000 | 0x08000000)
    return np.frombuffer(p.stdout, np.uint8).reshape(-1, alto, ancho, *([3] if c == 3 else []))


def uno(k):
    p = subprocess.run([FF, "-v", "error", "-r", "30", "-i", crudo, "-vf", "select=eq(n\\,%d)" % k, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, creationflags=0x4000 | 0x08000000)
    return Image.frombytes("RGB", (W, H), p.stdout)


V = lee(w, h).astype(np.int16)
n = len(V)
print(nom, n, "fotogramas")


def resto(a, b, dx=7, dy=4):
    """Por bloques de 16: lo que queda al llevar a encima de b con el mejor desplazamiento."""
    m = None
    p = np.pad(a, ((dy, dy), (dx, dx)), mode="edge")
    for j in range(-dy, dy + 1):
        for i in range(-dx, dx + 1):
            d = np.abs(p[dy + j:dy + j + h, dx + i:dx + i + w] - b).reshape(h // B, B, w // B, B).mean((1, 3))
            m = d if m is None else np.minimum(m, d)
    return m


R1 = np.stack([resto(V[k], V[k + 1]) for k in range(n - 1)])
R2 = np.stack([resto(V[k], V[k + 2]) for k in range(n - 2)])
vec = np.stack([np.median(R1[max(0, k - 4):k + 5], 0) for k in range(n - 1)])
golpe = R1 - vec
par = np.minimum(R1[:-1], R1[1:]) - R2
fil = int(o["tope"] * h / B)
golpe[:, fil:] = 0
par[:, fil:] = 0


def elige(M, cuantos):
    s, M = [], M.copy()
    for _ in range(int(cuantos)):
        k, y, x = np.unravel_index(M.argmax(), M.shape)
        s.append((int(k), int(y), int(x), round(float(M[k, y, x]), 1)))
        M[max(0, k - 5):k + 6, max(0, y - 3):y + 4, max(0, x - 3):x + 4] = -1
    return s


for que, M, cuantos in (("golpe", golpe, o["cuantos"]), ("parpadeo", par, o["cuantos"])):
    L = elige(M, cuantos)
    print(que, "(fotograma, x, y en la imagen de 1920, fuerza):", [(k, x * B * 4 + 32, y * B * 4 + 32, f) for k, y, x, f in L])
    filas = []
    for k, y, x, f in L[:8]:
        cx, cy, a = x * B * 4 + 32, y * B * 4 + 32, 230
        x0, y0 = min(max(cx - a, 0), W - 2 * a), min(max(cy - 150, 0), H - 300)
        t = Image.new("RGB", (4 * 2 * a, 300))
        for q, d in enumerate((-1, 0, 1, 2)):
            i = uno(min(max(k + d, 0), n - 1)).crop((x0, y0, x0 + 2 * a, y0 + 300))
            ImageDraw.Draw(i).text((6, 4), "%s f%d  (%d,%d)  %.0f" % (que, k + d, cx, cy, f), font=F, fill="yellow", stroke_width=3, stroke_fill="black")
            t.paste(i, (q * 2 * a, 0))
        filas.append(t)
    s = Image.new("RGB", (filas[0].width, 300 * len(filas)))
    for q, t in enumerate(filas):
        s.paste(t, (0, 300 * q))
    s.save("%s/%s_%s.jpg" % (tmp, nom, que), quality=86)
if nom.endswith("_quieto"):
    G = lee(W // 2, H // 2)[6:].astype(np.float32)
    d = G.std(0)
    m = np.clip(d * 12, 0, 255).astype(np.uint8)
    base = np.asarray(uno(8).resize((W // 2, H // 2))).copy() // 2
    base[..., 0] = np.maximum(base[..., 0], m)
    Image.fromarray(base).save("%s/%s_mapa.jpg" % (tmp, nom), quality=88)
    print("quieto: %.2f de 255 de media; se mueve más de 4 niveles el %.1f %% de la imagen" % (d.mean(), 100 * (d > 4).mean()))
json.dump({"n": n}, open("%s/%s.json" % (tmp, nom), "w"))
