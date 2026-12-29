# -*- coding: utf-8 -*-
"""Pone de frente una tapia o una fachada vista de lado: del paseo (y del recorrido de KartaView) a un alzado con regla en metros.

Cada mirada del paseo sabe desde donde esta hecha y hacia donde mira; el Catastro dice por donde pasa la tapia. Con eso cada punto
del plano de la tapia cae en un pixel de la foto. El resultado sirve para MEDIR y describir; no es una textura.

    im, info = alzado(p, q, plano="tapia")     p, q: extremos de la linea, de izquierda a derecha vistos desde la calle
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import nivel
import red
from hoja import fuente

PASEO = os.path.join(red.RAIZ, "vistas", "paseo")
CAMPO = 75.0                # medido con 40 parejas de miradas de la misma parada (calibra.py): 74,99 grados, error 0,05 mrad
CONVERGENCIA = 1.348        # (longitud + 3) * sen(latitud), huso 30
ALTO_CAMARA = 2.08          # sobre la acera: 2,21 sobre el asfalto (calibra_alto.py casa el suelo entre paradas) menos 13 cm de bordillo
ALTURAS = {"mirador": 2.29}  # la misma cuenta en otras calles: en la avenida la camara va a 2,42 del asfalto
_miradas = None


def miradas():
    """Todas las tomas: las del paseo y las fotos libres de KartaView que «Datos» ya ha colocado (miradas/karta.json)."""
    global _miradas
    if _miradas is None:
        f = os.path.join(PASEO, "miradas.json")
        _miradas = {k: v for k, v in json.load(open(f, encoding="utf-8")).items() if v} if os.path.exists(f) else {}
        for k, v in _miradas.items():
            v.setdefault("hc", ALTURAS.get(k.split("_")[0], ALTO_CAMARA))
        f = os.path.join(red.RAIZ, "karta.json")
        if os.path.exists(f):
            _miradas.update(json.load(open(f, encoding="utf-8")))
    return _miradas


def tam(v):
    return v.get("W", 1400), v.get("H", 1100)


def ruta(n):
    f = miradas().get(n, {}).get("foto")                       # karta.json las guarda desde la carpeta del proyecto
    if f and not os.path.isabs(f):
        f = os.path.join(os.path.dirname(red.RAIZ), f)
    return f or os.path.join(PASEO, n + ".jpg")


def ejes(v):
    # El rumbo del enlace es respecto al norte verdadero y el mapa va en UTM: aqui se separan 1,35 grados.
    # Y en el enlace un cabeceo positivo es mirar hacia abajo (medido).
    h, p = math.radians(v["rumbo"] - (0 if "f" in v else CONVERGENCIA)), math.radians(-v["cabeceo"])      # lo de KartaView ya viene en rumbo del mapa
    F = np.array([math.sin(h) * math.cos(p), math.cos(h) * math.cos(p), math.sin(p)])
    R = np.array([math.cos(h), -math.sin(h), 0.0])
    U = np.array([-math.sin(h) * math.sin(p), -math.cos(h) * math.sin(p), math.cos(p)])
    return F, R, U


def proyecta(v, X, Y, Z, W, H, hc=None):
    """Puntos del mundo (Z sobre la acera) -> pixel (u, v) y profundidad."""
    F, R, U = ejes(v)
    d = np.stack([np.asarray(X, float) - v["x"], np.asarray(Y, float) - v["y"], np.asarray(Z, float) - (v.get("hc", ALTO_CAMARA) if hc is None else hc)], -1)
    z = d @ F
    f = v["f"] * W / v["W"] if "f" in v else (W / 2) / math.tan(math.radians(CAMPO / 2))
    zz = np.where(z > .05, z, np.nan)
    return W / 2 + f * (d @ R) / zz, H / 2 - f * (d @ U) / zz, z


_planos = None


def junta_calles(que):
    """miradas/<que>/<calle>.json, todos en uno. Cada calle escribe el suyo: asi dos ayudantes a la vez no se pisan."""
    d, r = os.path.join(red.RAIZ, que), {}
    for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if n.endswith(".json"):
            r.update(json.load(open(os.path.join(d, n), encoding="utf-8")))
    return r


def guarda_calle(que, calle, dato):
    d = os.path.join(red.RAIZ, que)
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, calle + ".json")
    with open(f + ".nuevo", "w", encoding="utf-8") as h:
        json.dump(dato, h, ensure_ascii=False, indent=0)
    os.replace(f + ".nuevo", f)


def clave(p, q):
    return "%.1f,%.1f,%.1f,%.1f" % (p[0], p[1], q[0], q[1])


def mueve(p, q):
    """Cuanto esta la tapia de verdad mas hacia la calle que la linea del Catastro (medido por planos.py casando la misma piedra desde
    dos paradas). En Majahonda son 0,7 m, y en la foto aerea se ve igual; en la avenida casi coinciden. No es la camara: en las dos aceras
    de una calle sale hacia la calle."""
    global _planos
    if _planos is None:
        _planos = junta_calles("planos")
    return _planos.get(clave(p, q), 0.0)


def candidatas(p, q, cerca=26, movido=True):
    """Miradas que ven algo de la linea p-q, con el trozo que ven y lo de frente que les pilla."""
    e = mueve(p, q) if movido else 0.0
    p, q = np.array(p, float), np.array(q, float)
    L = float(np.linalg.norm(q - p))
    u = (q - p) / L
    n = np.array([u[1], -u[0]])
    p, q = p + n * e, q + n * e
    s = np.linspace(0, L, max(12, int(L * 4)))
    pts = p[None] + u[None] * s[:, None]
    sal = []
    for k, v in miradas().items():
        if k.endswith("_e"):                            # calle adelante y hacia abajo: es para el suelo, no para las tapias
            continue
        c = np.array([v["x"], v["y"]])
        fuera = float((c - p) @ n)                      # distancia de la camara al plano, por fuera
        if fuera < 1.2 or fuera > cerca:
            continue
        w, h = tam(v)
        a, b, z = proyecta(v, pts[:, 0], pts[:, 1], np.full(len(s), 1.0), w, h)
        r = np.linalg.norm(pts - c[None], axis=1)
        cos = fuera / r
        ve = (z > .3) & (a > 12) & (a < w - 12) & (cos > (.2 if "f" in v else .34)) & (r < cerca * 1.3)
        if ve.sum() >= 3:
            if not k.startswith("majahonda"):               # aquella calle ya esta medida con su altura fija; en las demas, el laser dice cuanto sube la acera
                h_ = nivel.camara(v, p, u, n, L, v.get("hc", ALTO_CAMARA) + .13)
                v = dict(v, hc=round(h_, 3)) if h_ else v
            sal.append({"n": k, "v": v, "ve": ve, "cal": np.where(ve, cos / r * (.55 if "f" in v else 1), 0), "s": s, "fuera": fuera})      # a igual sitio, antes la del paseo: mira de lado
    return sal, L, u, n


def reparte(cand, S):
    """De que mirada sale cada columna: la que ve ese metro mas de cerca y mas de frente; se castiga cambiar de mirada. -1 = ninguna."""
    paso = S[1] - S[0]
    Q = np.zeros((len(cand), len(S)))
    for i, c in enumerate(cand):
        Q[i] = np.interp(S, c["s"], c["cal"], left=c["cal"][0], right=c["cal"][-1])
    mejor = np.full(len(S), -1)
    puesto = np.zeros(len(S), bool)
    for i in np.argsort(-Q.sum(1)):                      # primero la que mas cubre; las demas solo donde esa no llega o ve fatal
        ve = Q[i] > 0
        falta = ve & (~puesto)
        if puesto.any():
            falta |= ve & puesto & (Q[i] > 2.6 * np.take_along_axis(Q, mejor[None], 0)[0])
        if falta.sum() < .25 / paso:
            continue
        mejor[falta] = i
        puesto |= falta
    return mejor


def desde_donde(cand, S, mejor, p, u):
    """[[de, a, distancia de la camara a la tapia, su x], ...]: hace falta para quitar la perspectiva a lo que esta detras, y vale cuando la captura ya no este."""
    sal, k = [], 0
    while k < len(S):
        j = k
        while j + 1 < len(S) and mejor[j + 1] == mejor[k]:
            j += 1
        if mejor[k] >= 0:
            c = cand[mejor[k]]
            sal.append([round(float(S[k]), 2), round(float(S[j]), 2), round(c["fuera"], 2), round(float((c["v"]["x"] - p[0]) * u[0] + (c["v"]["y"] - p[1]) * u[1]), 2), c["v"].get("hc", ALTO_CAMARA)])
        k = j + 1
    return sal


def alzado(p, q, z0=-.5, z1=5.2, margen=1.0, ppm=None, solo=None, quita=(), cerca=26, regla=True):
    """Alzado con regla. `solo`: nombre de la mirada que se quiere usar. Devuelve (imagen, informacion)."""
    import cv2
    cand, L, u, n = candidatas(p, q, cerca)
    cand = [c for c in cand if os.path.exists(ruta(c["n"]))]               # las de una calle cerrada ya no tienen foto
    p, q = np.array(p, float) + n * mueve(p, q), np.array(q, float) + n * mueve(p, q)
    cand = [c for c in cand if c["n"] not in quita and (not solo or c["n"] == solo)]
    if not cand:
        return None, {"largo": L, "miradas": []}
    ppm = ppm or max(45, min(120, 1500 / (L + 2 * margen)))
    W, H = int((L + 2 * margen) * ppm), int((z1 - z0) * ppm)
    S = (np.arange(W) + .5) / ppm - margen
    mejor = reparte(cand, S)
    z = z1 - (np.arange(H) + .5) / ppm
    sal = np.full((H, W, 3), 40, np.uint8)
    usadas = []
    for i in sorted(set(mejor[mejor >= 0])):
        c = cand[i]
        foto = np.array(Image.open(ruta(c["n"])).convert("RGB"))
        h, w = foto.shape[:2]
        cols = np.where(mejor == i)[0]
        X = p[0] + u[0] * S[cols]
        Y = p[1] + u[1] * S[cols]
        XX, ZZ = np.meshgrid(X, z)
        YY, _ = np.meshgrid(Y, z)
        a, b, _ = proyecta(c["v"], XX, YY, ZZ, w, h)
        m = cv2.remap(foto, a.astype(np.float32), b.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(40, 40, 40))
        sal[:, cols] = m
        usadas.append(c["n"])
    im = Image.fromarray(sal)
    if regla:
        d = ImageDraw.Draw(im, "RGBA")
        fu = fuente(max(11, int(ppm * .16)))
        x = lambda s: (s + margen) * ppm
        y = lambda h: (z1 - h) * ppm
        for m in range(0, int(L) + 1):
            d.line([x(m), y(0), x(m), y(z1)], fill=(255, 255, 0, 60 if m % 5 else 130), width=1)
            d.text((x(m) + 2, y(0) + 3), str(m), font=fu, fill=(255, 255, 0, 255), stroke_width=1, stroke_fill=(0, 0, 0, 255))
        for k in range(0, int(z1 * 2) + 1):
            h = k / 2
            d.line([0, y(h), W, y(h)], fill=(0, 255, 255, 110 if k % 2 == 0 else 50), width=1)
            if k % 2 == 0:
                d.text((3, y(h) - fu.size - 1), "%d m" % h, font=fu, fill=(0, 255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0, 255))
        for s in (0, L):
            d.line([x(s), 0, x(s), H], fill=(255, 40, 40, 230), width=3)
        for k in range(1, W):
            if mejor[k] != mejor[k - 1]:
                d.line([k, 0, k, H], fill=(255, 0, 255, 160), width=1)
    return im, {"largo": round(L, 2), "miradas": usadas, "ppm": ppm, "vista": desde_donde(cand, S, mejor, p, u)}


def marca(nombre, p, q, alto=2.2, rotulo=""):
    """La mirada tal cual, con los dos extremos del frente pintados encima."""
    v = miradas()[nombre]
    im = Image.open(ruta(nombre)).convert("RGB")
    d = ImageDraw.Draw(im)
    for e, col in ((p, (255, 40, 40)), (q, (255, 40, 40))):
        a, b, z = proyecta(v, [e[0], e[0]], [e[1], e[1]], [0, alto], im.width, im.height)
        if z.min() > .3 and np.isfinite(a).all():
            d.line([a[0], b[0], a[1], b[1]], fill=col, width=4)
    if rotulo:
        d.text((14, 12), rotulo, font=fuente(30), fill=(255, 235, 60), stroke_width=3, stroke_fill=(0, 0, 0))
    return im


if __name__ == "__main__":
    # Uso: alzado.py REF FRENTE SALIDA.jpg [mirada]
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    ref = next(k for k in b if k.startswith(sys.argv[1]))
    f = next(f for f in b[ref]["frentes"] if f["nombre"] == sys.argv[2])
    im, info = alzado(*f["linea"], solo=sys.argv[4] if len(sys.argv) > 4 else None)
    print(ref, info)
    if im:
        im.save(sys.argv[3], quality=90)
        print(im.size)
