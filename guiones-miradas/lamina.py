# -*- coding: utf-8 -*-
"""La lamina de una finca: todo lo que hace falta para escribir su ficha, en una sola imagen.

Arriba, el alzado de cada frente con regla (metros desde el extremo izquierdo; altura sobre la acera). Si la casa tiene dos plantas
o esta a la vista, otro alzado en el plano de su pared. Abajo, dos vistas de la calle tal cual, la foto del Catastro (2014) y la
foto aerea con la parcela. A la derecha del alzado, los colores que mas se repiten, ya corregidos con lo blanco de la misma foto.

Uso: lamina.py REF [REF ...]     ->  miradas/laminas/<ref>.jpg
     lamina.py --calle mostoles  ->  todas las de la calle que ya tengan vista
     lamina.py --chale REF ...   ->  casas sueltas: el frente hasta 7 m de alto y, siempre, la casa en el plano de su pared
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageOps

import alzado as A
import red
from hoja import fuente
from plano import recorte
from vistas_de import llano

SAL = os.path.join(red.RAIZ, "laminas")
ANCHO = 2300
CHALE = False


def base():
    return json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))


def lineal(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(l):
    l = np.clip(l, 0, 1)
    return np.where(l <= .0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - .055) * 255


def muestras(im, k=9):
    """Colores dominantes de la parte baja del alzado, llevados a «al sol»: lo mas blanco de la foto se toma como cal (0,80)."""
    import cv2
    a = np.array(im)
    h = a.shape[0]
    z = a[int(h * .32):int(h * .93)].reshape(-1, 3)
    z = z[(z.max(1) > 45)]
    if len(z) < 500:
        return []
    z = z[np.random.default_rng(1).choice(len(z), min(len(z), 24000), replace=False)].astype(np.float32)
    lab = cv2.cvtColor((z[None] / 255).astype(np.float32), cv2.COLOR_RGB2LAB)[0]
    _, et, ce = cv2.kmeans(lab, k, None, (3, 30, .5), 3, cv2.KMEANS_PP_CENTERS)
    et = et.ravel()
    # referencia de blanco: pixeles claros y poco saturados
    mx, mn = z.max(1), z.min(1)
    cl = z[(mx > 205) & (mx - mn < 26)]
    if len(cl) > 300:
        w = lineal(np.percentile(cl, 70, axis=0))
        g = .80 / w
        g = np.clip(g, .72, 1.45)
    else:
        g = np.ones(3)
    sal = []
    for i in range(k):
        q = z[et == i]
        if len(q) < 50:
            continue
        m = np.median(q, 0)
        c = srgb(lineal(m) * g)
        sal.append((len(q) / len(z), tuple(int(v) for v in m), "#%02x%02x%02x" % tuple(int(round(v)) for v in np.clip(c, 0, 255))))
    return sorted(sal, reverse=True)


def pega_muestras(im, ms):
    fu = fuente(15)
    w = 128
    r = Image.new("RGB", (im.width + w, max(im.height, 26 * len(ms) + 4)), (28, 28, 28))
    r.paste(im, (0, 0))
    d = ImageDraw.Draw(r)
    for i, (p, _, hx) in enumerate(ms):
        y = 4 + i * 26
        d.rectangle([im.width + 5, y, im.width + 45, y + 22], fill=hx, outline=(90, 90, 90))
        d.text((im.width + 49, y + 3), hx, font=fu, fill=(235, 235, 235))
    return r


def una(ref, b=None, guarda=True):
    b = b or base()
    v = b[ref]
    filas, usadas = [], []
    fu = fuente(24)
    for f in v["frentes"]:
        if not f["da"] or f["largo"] < 1.6:
            continue
        p, q = f["linea"]
        L = f["largo"]
        ppm = min(118, (ANCHO - 150) / (L + 2))
        im, info = A.alzado(p, q, z1=7.0 if CHALE else 5.2 if L < 30 else 4.6, ppm=ppm)
        t = "FRENTE %s · %s · %.2f m de tapia" % (f["nombre"], f["calle"], L)
        if not im:
            filas.append((None, t + " · sin vista de calle"))
            continue
        filas.append((pega_muestras(im, muestras(A.alzado(p, q, z1=3.2, ppm=ppm * .6, regla=False)[0])), t + " · vista(s): " + ", ".join(info["miradas"])))
        usadas += [(m, p, q) for m in info["miradas"]]
        fa = f.get("fachada")
        if fa and (max((l["plantas"] or 1) for l in fa["lados"]) > 1 or fa["retiro"] < 2.5 or CHALE and fa["retiro"] < 16):
            alto = max((l["alto"] or 3.3) for l in fa["lados"]) + (3.6 if CHALE else 2)
            P, Q = fa["linea"]
            L2 = math.dist(P, Q)
            im2, i2 = A.alzado(P, Q, z1=alto, ppm=min(105, (ANCHO - 20) / (L2 + 2)), cerca=34)
            if im2:
                filas.append((im2, "CASA vista desde %s · pared a %.1f m de la tapia · empieza en x = %.1f del frente · la regla vale para la pared, no para la tapia" % (f["nombre"], fa["retiro"], fa["de"])))
    # Vistas tal cual (las dos primeras), foto de 2014 y foto aerea
    abajo = []
    vistas = []
    for m, p, q in usadas:
        if m not in vistas:
            vistas.append(m)
            abajo.append((A.marca(m, p, q), m))
        if len(abajo) == 2:
            break
    fc = os.path.join(red.RAIZ, "bajado", "catastro_foto", ref + ".jpg")
    if os.path.exists(fc):
        abajo.append((ImageOps.exif_transpose(Image.open(fc)).convert("RGB"), "Catastro, 2014 (puede haber cambiado)"))
    xs = [c for f in v["frentes"] for c in (f["linea"][0][0], f["linea"][1][0])]
    ys = [c for f in v["frentes"] for c in (f["linea"][0][1], f["linea"][1][1])]
    if xs:
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        r = max(16, (max(xs) - min(xs)) / 2 + 8, (max(ys) - min(ys)) / 2 + 8)
        r = min(r, 45)
        a, px = recorte(cx - r, cy - r, cx + r, cy + r, 2 * r / 560)
        d = ImageDraw.Draw(a)
        for f in v["frentes"]:
            p, q = f["linea"]
            d.line([px(*p), px(*q)], fill=(255, 40, 40) if f["da"] else (90, 170, 255), width=3)
            if f["da"]:
                m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                n = ((q[1] - p[1]) / f["largo"], -(q[0] - p[0]) / f["largo"])
                d.text(px(m[0] + n[0] * 1.6, m[1] + n[1] * 1.6), f["nombre"], font=fuente(26), fill=(255, 255, 0), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
                d.text(px(p[0] + n[0] * .8, p[1] + n[1] * .8), "0", font=fuente(17), fill=(255, 160, 160), anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0))
        abajo.append((a, "aérea: %d x %d m, norte arriba" % (2 * r, 2 * r)))
    hq = 520
    tiras = [(ImageOps.contain(i, (760, hq), Image.LANCZOS), t) for i, t in abajo]
    anch = sum(i.width + 8 for i, _ in tiras)
    if anch > ANCHO:
        k = ANCHO / anch
        tiras = [(i.resize((int(i.width * k), int(i.height * k)), Image.LANCZOS), t) for i, t in tiras]
    H = 44 + sum((i.height if i else 0) + 40 for i, _ in filas) + (max((i.height for i, _ in tiras), default=0) + 40)
    W = max([ANCHO] + [i.width for i, _ in filas if i])
    lam = Image.new("RGB", (W, H), (18, 18, 20))
    d = ImageDraw.Draw(lam)
    dirs = "; ".join("%s %s" % (x[0], x[1]) for x in v["dir"][:3])
    d.text((10, 8), "%s · %s · año %s · plantas %s · parcela %s m² · casa %s m² en planta" % (ref, dirs, v["ano"], "/".join(map(str, v["plantas"])) or "?", v["area"], v["ocupa"]), font=fuente(26), fill=(255, 255, 255))
    y = 46
    for i, t in filas:
        d.text((8, y), t, font=fu, fill=(255, 235, 130))
        y += 32
        if i:
            lam.paste(i, (4, y))
            y += i.height + 8
    x = 4
    for i, t in tiras:
        d.text((x + 2, y), t, font=fuente(20), fill=(170, 230, 255))
        lam.paste(i, (x, y + 28))
        x += i.width + 8
    if guarda:
        os.makedirs(SAL, exist_ok=True)
        lam.save(os.path.join(SAL, ref + ".jpg"), quality=88)
    return lam


if __name__ == "__main__":
    b = base()
    if sys.argv[1] == "--chale":
        CHALE = True
        sys.argv.pop(1)
    if sys.argv[1] == "--calle":
        refs = [k for k, v in b.items() if v["ocupa"] and v["frentes"] and any(f["da"] and llano(sys.argv[2]) in llano(f["calle"] or "") and A.candidatas(*f["linea"])[0] for f in v["frentes"])]
    else:
        refs = [k for a in sys.argv[1:] for k in b if k.startswith(a)]
    for r in refs:
        print(r, una(r, b).size, flush=True)
