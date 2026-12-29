# -*- coding: utf-8 -*-
"""El suelo de una calle visto desde arriba, hecho con las miradas del paseo: bordillo, acera, pintura, tapas, y el pie de cada farola o
poste (salen como rayas que se alejan de la camara; el pie es donde empieza la raya). Arriba, la foto aerea del mismo trozo, con la misma regla.

Uso: suelo.py CALLE [ancho a cada lado = 9]      -> miradas/laminas/suelo_<calle>_NN.jpg
     suelo.py punto MIRADA px py [alto_px_y]     -> donde esta en el mapa lo que se apoya en ese pixel (y cuanto mide)

Regla: a lo largo, metros desde la primera parada; de lado, metros a la izquierda (+) o a la derecha (-) de quien anda en el sentido de las paradas."""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from PIL import Image, ImageDraw

import alzado as A
import red
from hoja import fuente
from plano import recorte

HC = 2.21                       # camara sobre el asfalto
PPM = 45


def paradas_de(calle):
    """Paradas de una calle, en orden: [(nombre, x, y)]."""
    d = {}
    for n, v in A.miradas().items():
        s = n.rsplit("_", 1)[0]
        if s.rsplit("_", 1)[0] == calle:
            d[s] = (v["x"], v["y"])
    return [(k,) + d[k] for k in sorted(d)]


def a_mapa(p, u, s, t):
    return p[0] + u[0] * s - u[1] * t, p[1] + u[1] * s + u[0] * t


def planta(nombres, p, u, s0, s1, lado, z=0.0):
    W, H = int((s1 - s0) * PPM), int(2 * lado * PPM)
    S, T = np.meshgrid(s0 + (np.arange(W) + .5) / PPM, lado - (np.arange(H) + .5) / PPM)
    X, Y = a_mapa(p, u, S, T)
    sal, mejor = np.zeros((H, W, 3), np.uint8), np.zeros((H, W))
    for n in nombres:
        v = A.miradas()[n]
        r = np.hypot(X - v["x"], Y - v["y"])
        lejos = 26 if n.endswith("_e") else 15          # calle adelante se aprovecha mas lejos: es pintura, no detalle
        if r.min() > lejos - 1:
            continue
        a, b, prof = A.proyecta(v, X, Y, np.full_like(X, z), 1400, 1100, HC)
        ok = (prof > .5) & (a > 4) & (a < 1396) & (b > 5) & (b < 1062) & (r < lejos)
        cal = np.where(ok, 1 / r, 0)
        gana = cal > mejor
        if not gana.any():
            continue
        foto = cv2.imread(os.path.join(A.PASEO, n + ".jpg"))
        im = cv2.remap(foto, np.where(ok, a, -1).astype(np.float32), np.where(ok, b, -1).astype(np.float32), cv2.INTER_AREA)
        sal[gana] = im[gana][:, ::-1]
        mejor = np.maximum(mejor, cal)
    return Image.fromarray(sal)


def orto(p, u, s0, s1, lado):
    W, H = int((s1 - s0) * PPM), int(2 * lado * PPM)
    S, T = np.meshgrid(s0 + (np.arange(W) + .5) / PPM, lado - (np.arange(H) + .5) / PPM)
    X, Y = a_mapa(p, u, S, T)
    x0, y0, x1, y1 = X.min() - 1, Y.min() - 1, X.max() + 1, Y.max() + 1
    im, px = recorte(x0, y0, x1, y1, .06)
    a = np.asarray(im)
    return Image.fromarray(cv2.remap(a, ((X - x0) / .06).astype(np.float32), ((y1 - Y) / .06).astype(np.float32), cv2.INTER_LINEAR))


def main():
    if sys.argv[1] == "punto":
        n, px, py = sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
        v = A.miradas()[n]
        F, R, U = A.ejes(v)
        f = 700 / math.tan(math.radians(A.CAMPO / 2))
        d = F + R * (px - 700) / f - U * (py - 550) / f
        for z, q in ((0.0, "asfalto"), (.13, "acera")):
            k = (z - HC) / d[2]
            x, y = v["x"] + d[0] * k, v["y"] + d[1] * k
            alto = ""
            if len(sys.argv) > 5:
                e = F + R * (px - 700) / f - U * (float(sys.argv[5]) - 550) / f
                alto = "  mide %.2f m" % (HC + e[2] * math.hypot(d[0] * k, d[1] * k) / math.hypot(e[0], e[1]) - z)
            ej = os.path.join(red.RAIZ, "calles", n.rsplit("_", 2)[0] + "_ejes.json")
            enh = ""
            if os.path.exists(ej):
                ejes = json.load(open(ej, encoding="utf-8"))
                for i, h in enumerate(ejes, 1):
                    (ex, ey), (ux, uy) = h["p"], h["u"]
                    s, t = (x - ex) * ux + (y - ey) * uy, -(x - ex) * uy + (y - ey) * ux
                    if s <= h["largo"] or i == len(ejes):
                        enh = "   hoja %d  s %.1f  t %+.1f" % (i, s, t)
                        break
            print("%s: %.2f, %.2f  a %.1f m%s%s" % (q, x, y, math.hypot(d[0], d[1]) * k, alto, enh))
        return
    calle, lado = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 9.0
    ps = paradas_de(calle)
    nombres = [n for n in A.miradas() if n.rsplit("_", 2)[0] == calle]
    k = nh = 0
    os.makedirs(os.path.join(red.RAIZ, "calles"), exist_ok=True)
    trozos = []
    while k < len(ps) - 1:                                  # trozos casi rectos de unos 45 m
        j = k + 1
        while j + 1 < len(ps) and math.dist(ps[k][1:], ps[j + 1][1:]) < 50:
            a = math.atan2(ps[j + 1][2] - ps[k][2], ps[j + 1][1] - ps[k][1]) - math.atan2(ps[k + 1][2] - ps[k][2], ps[k + 1][1] - ps[k][1])
            if abs((a + math.pi) % (2 * math.pi) - math.pi) > .16:
                break
            j += 1
        trozos.append((k, j))
        k = j
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    ejes = []
    for k, j in trozos:
        nh += 1
        p, q = ps[k][1:], ps[j][1:]
        L = math.dist(p, q)
        u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        s0, s1 = -7.0, L + 7.0
        ims = [orto(p, u, s0, s1, lado), planta(nombres, p, u, s0, s1, lado)]
        fu = fuente(18)
        for im in ims:
            d = ImageDraw.Draw(im, "RGBA")
            for m in range(int(math.ceil(s0)), int(s1) + 1):
                x = (m - s0) * PPM
                d.line([x, 0, x, im.height], fill=(255, 255, 0, 90 if m % 5 == 0 else 28))
                if m % 5 == 0:
                    d.text((x + 3, im.height - 24), str(m), font=fu, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
            for m in range(-int(lado), int(lado) + 1):
                y = (lado - m) * PPM
                d.line([0, y, im.width, y], fill=(0, 255, 255, 80 if m % 2 == 0 else 26))
                if m % 2 == 0:
                    d.text((3, y - 21), "%+d" % m, font=fu, fill=(0, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
            P = lambda x, y: (((x - p[0]) * u[0] + (y - p[1]) * u[1] - s0) * PPM, (lado - (-(x - p[0]) * u[1] + (y - p[1]) * u[0])) * PPM)
            for v in b.values():
                for f in v["frentes"]:
                    if f["da"] and v["ocupa"] and min(math.dist(f["linea"][0], p), math.dist(f["linea"][0], q)) < 60:
                        e = A.mueve(*f["linea"])
                        (x0, y0), (x1, y1) = f["linea"]
                        l = math.dist(*f["linea"])
                        n = ((y1 - y0) / l * e, -(x1 - x0) / l * e)
                        d.line([P(x0 + n[0], y0 + n[1]), P(x1 + n[0], y1 + n[1])], fill=(255, 40, 40, 230), width=3)
            for nn, x, y in ps[k:j + 1]:
                a, c = P(x, y)
                d.ellipse([a - 7, c - 7, a + 7, c + 7], outline=(60, 255, 120), width=3)
                d.text((a + 9, c - 10), nn[-3:], font=fu, fill=(60, 255, 120), stroke_width=2, stroke_fill=(0, 0, 0))
        r = Image.new("RGB", (ims[0].width, ims[0].height * 2 + 6))
        r.paste(ims[0], (0, 0))
        r.paste(ims[1], (0, ims[0].height + 6))
        ejes.append({"p": [round(v, 2) for v in p], "u": [round(v, 5) for v in u], "largo": round(L, 2)})
        s = os.path.join(red.RAIZ, "laminas", "suelo_%s_%02d.jpg" % (calle, nh))
        r.save(s, quality=88)
        print(os.path.basename(s), r.size, ps[k][0], "a", ps[j][0], "origen %.2f, %.2f  sentido %.4f, %.4f" % (p[0], p[1], u[0], u[1]))
    with open(os.path.join(red.RAIZ, "calles", calle + "_ejes.json"), "w", encoding="utf-8") as h:      # para calles.py: pasar (hoja, s, t) a metros del mapa
        json.dump(ejes, h)


if __name__ == "__main__":
    main()
