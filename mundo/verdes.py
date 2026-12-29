# -*- coding: utf-8 -*-
"""Donde va cada planta. Los arboles, de datos\\arboles (laser y foto) si estan; mientras, de la foto aerea: lo verde oscuro se cubre de copas. Los setos, buganvillas y naranjos de las tapias salen del dibujo de cada frente (haz_frentes.py).
Cada planta son ocho numeros: x, y, z, alto, ancho, rumbo, especie (plantas\\especies.json), tono."""
import json
import math
import os

import numpy as np
import shapely
from scipy import ndimage

AQUI = os.path.dirname(os.path.abspath(__file__))
L = 250.
with open(os.path.join(AQUI, "plantas", "especies.json"), encoding="utf-8") as f:
    ESPECIES = {e["nombre"]: e for e in json.load(f)["especies"]}
OTROS = {"seto": "seto_cipres", "cipres_seto": "seto_cipres", "pitosporo": "seto_hoja", "palmera": "datilera", "palmera_datilera": "datilera", "palmera_canaria": "canaria", "pino_carrasco": "pino", "falso_pimentero": "pimentero", "naranjos": "naranjo", "arbusto": "seto_hoja", "enredadera": "hiedra", "matorral": "matojo"}


def especie(n):
    n = (n or "").lower().replace(" ", "_")
    n = OTROS.get(n, n)
    return ESPECIES.get(n)


def pon(V, x, y, z, e, alto, ancho, rumbo, tono):
    V += (x, y, z, min(e["max"], max(e["min"], alto)), ancho, rumbo, e["n"], min(1., max(0., tono)))


def de_foto(foto, t, r):
    """Copas sacadas de la foto aerea: (x, y, radio, es_pinar)."""
    a = foto.a
    if a is None:
        return []
    q = a.reshape(500, 2, 500, 2, 3).mean((1, 3))                        # medio metro
    l = q.sum(2) / 3
    v = (q[..., 1] - q[..., 0] * .55 - q[..., 2] * .45)
    m = (v > 3.5) & (l < 98)
    m = ndimage.binary_opening(ndimage.binary_closing(m, iterations=1), iterations=1)
    d = ndimage.distance_transform_edt(m) * .5
    s = []
    zona, _ = ndimage.label(m)
    area = np.bincount(zona.ravel()) * .25
    libre = d.copy()
    while True:
        k = int(np.argmax(libre))
        i, j = divmod(k, 500)
        if libre[i, j] < .9 or len(s) > 900:
            break
        g = area[zona[i, j]] > 500
        R = min(float(libre[i, j]) * 1.12, r(2.3, 3.4) if g else 4.2)
        x, y = t[0] * L + (j + .5) * .5, t[1] * L + (499 - i + .5) * .5
        s.append((x + r(-.5, .5), y + r(-.5, .5), R, g))
        n = int(R / .5 * (1.55 if g else 1.35)) + 1
        i0, i1, j0, j1 = max(0, i - n), min(500, i + n + 1), max(0, j - n), min(500, j + n + 1)
        Y, X = np.ogrid[i0 - i:i1 - i, j0 - j:j1 - j]
        libre[i0:i1, j0:j1][(X * X + Y * Y) <= n * n] = 0
    return s


def medidos(datos):
    """Los arboles vistos y medidos calle a calle (datos\\calles\\*.json)."""
    if not hasattr(medidos, "l"):
        medidos.l, d = [], os.path.join(datos, "calles")
        for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if n.endswith(".json"):
                with open(os.path.join(d, n), encoding="utf-8") as f:
                    j = json.load(f)
                medidos.l += [q for q in (j.get("arboles") or [] if isinstance(j, dict) else []) if "x" in q]
    return medidos.l


def es_arriate(q):
    e = especie(q.get("especie"))
    return bool(e and e["modulo"] and float(q.get("copa") or 1) > 1.5)


def pon_medidos(V, Z, t, datos, r):
    """-> los que hay cerca de esta tesela, para no poner otro adivinado al lado."""
    s = []
    for q in medidos(datos):
        x, y = float(q["x"]), float(q["y"])
        if not (t[0] * L - 12 < x < t[0] * L + L + 12 and t[1] * L - 12 < y < t[1] * L + L + 12):
            continue
        s.append((x, y))
        if not (t[0] * L <= x < t[0] * L + L and t[1] * L <= y < t[1] * L + L):
            continue
        e = especie(q.get("especie")) or ESPECIES["pino"]
        if e["nombre"] == "ficus" and float(q.get("copa") or 0) > 6:
            e = ESPECIES["ficus_grande"]
        if e["nombre"] == "pino" and float(q.get("copa_desde") or 9) < 3.6:
            e = ESPECIES["pino_borde"]
        v = lambda k, a, b: float(q[k]) if isinstance(q.get(k), (int, float)) else r(a, b)
        if es_arriate(q):                                                 # matas redondas, mas altas en medio, cada una de su tamano; el cerco lo hace playa.py
            R, g, h = float(q["copa"]) / 2, float(q.get("rumbo") or 0), v("alto", 1.2, 1.6)
            for i in np.arange(-R + .45, R - .2, .92):
                for j in np.arange(-R * .55 + .4, R * .55 - .1, .86):
                    k = math.hypot(i / R, j / (R * .55))
                    if k > 1.05:
                        continue
                    a, b = i + r(-.14, .14), j + r(-.12, .12)
                    X, Y = x + a * math.cos(g) + b * math.sin(g), y - a * math.sin(g) + b * math.cos(g)
                    w = ESPECIES["adelfa" if r() < .62 else "bola"]
                    H = h * (1.02 - .38 * k * k) * r(.82, 1.12)
                    pon(V, X, Y, float(Z(np.array([X]), np.array([Y]))[0]) + .02, w, H, r(1.05, 1.45), r(0, 6.28), r())
            continue
        alto = v("alto", 8.4, 11.) if e["nombre"].startswith("pino") else v("alto", e["alto"] * .85, e["alto"] * 1.15)
        pon(V, x, y, float(Z(np.array([x]), np.array([y]))[0]) + .1, e, alto, v("copa", 7.4, 9.2) * (1.14 if e["nombre"] == "pino_borde" else 1) if e["nombre"].startswith("pino") else v("copa", e["ancho"] * .85, e["ancho"] * 1.15), r(0, 6.28), (.93 if q.get("falda") else .2) if "falda" in q else r(.45, 1.) if e["nombre"].startswith("pino") else r())
    return s


def al_jardin(x, y, tapias):
    """El laser da el centro de la copa, y las de los jardines cuelgan sobre la acera: un arbol mas cerca de la tapia que del bordillo es de dentro. -> su sitio detras de la tapia, a metro y pico."""
    A, B = tapias
    if not len(A):
        return x, y, None
    d = B - A
    l2 = np.maximum(1e-6, (d ** 2).sum(1))
    k = np.clip((((x, y) - A) * d).sum(1) / l2, 0, 1)
    P = A + d * k[:, None]
    q = np.hypot(x - P[:, 0], y - P[:, 1])
    i = int(np.argmin(q))
    n = np.array([d[i][1], -d[i][0]]) / math.sqrt(l2[i])                 # hacia la calle
    s = float(((x, y) - P[i]) @ n)
    if q[i] > 2.6 or s < -1.15:
        return x, y, None
    p = P[i] - n * 1.25
    return float(p[0]), float(p[1]), math.atan2(-n[0], -n[1])      # y el rumbo hacia dentro


def rotondas(V, Z, t, isletas, r, fuera=None):
    """Palmeras en el centro de las rotondas: una en medio y un corro, segun lo que quepa."""
    for g in getattr(isletas, "geoms", [isletas]):
        if g.is_empty or g.area < 90 or 12.566 * g.area / g.length ** 2 < .72:      # solo las redondas
            continue
        c = g.centroid
        if (math.floor(c.x / L), math.floor(c.y / L)) != tuple(t) or fuera is not None and fuera(c.x, c.y):
            continue
        R = math.sqrt(g.area / math.pi)
        e = ESPECIES["canaria" if r() < .4 else "datilera"]
        n = 0 if R < 6.5 else 4 if R < 10 else 6
        a0 = r(0, 6.283)
        for x, y, k in [(c.x, c.y, 1.)] + [(c.x + math.cos(a0 + 6.283 * i / n) * R * .56, c.y + math.sin(a0 + 6.283 * i / n) * R * .56, .82) for i in range(n)]:
            h = float(Z(np.array([x]), np.array([y]))[0]) + float(Z.acera(np.array([x]), np.array([y]))[0])
            pon(V, x, y, h, e, e["alto"] * k * r(.88, 1.06), e["ancho"] * k, r(0, 6.283), r())


def _dejado(x, y):
    """Cuanto se deja crecer la hierba por aqui, .1 a 1.7: cambia despacio, de una calle a otra."""
    def v(i, j):
        return math.fmod(abs(math.sin(i * 127.1 + j * 311.7) * 43758.5453), 1.)
    a, b = x / 85., y / 85.
    i, j = math.floor(a), math.floor(b)
    u, w = a - i, b - j
    u, w = u * u * (3 - 2 * u), w * w * (3 - 2 * w)
    k = (v(i, j) * (1 - u) + v(i + 1, j) * u) * (1 - w) + (v(i, j + 1) * (1 - u) + v(i + 1, j + 1) * u) * w
    return .1 + 1.6 * k ** 1.4


def brotes(V, Z, t, calzada, acera, frentes, r):
    """Las hierbas de un palmo que salen solas: en la junta del bordillo, del lado de la calzada, y al pie de las tapias. A rachas, y mas en unas calles que en otras."""
    e = ESPECIES.get("brote") or dict(n=33)
    cuadro = shapely.box(t[0] * L, t[1] * L, t[0] * L + L, t[1] * L + L)
    def racha(punto, largo, cada, sube, quita=()):
        s = r(0, cada)
        while s < largo:
            x, y = punto(s)
            if r() < _dejado(x, y):
                a = s
                for _ in range(1 + int(r(0, 5.6))):
                    a += .05 + .42 * r() ** 2
                    if a > largo or any(p < a < q for p, q in quita):
                        continue
                    x, y = punto(a)
                    if not (t[0] * L <= x < t[0] * L + L and t[1] * L <= y < t[1] * L + L):
                        continue
                    z = float(Z(np.array([x]), np.array([y]))[0]) + (float(Z.acera(np.array([x]), np.array([y]))[0]) if sube else 0.)
                    V.extend((x, y, z - .004, .055 + .125 * r() ** 1.8, .15, r(0, 6.283), e["n"], r()))
            s += cada * (.45 + 1.1 * r())
    # el bordillo
    if not calzada.is_empty and not acera.is_empty:
        junta = shapely.line_merge(calzada.buffer(-.045).boundary.intersection(acera.buffer(.25)).intersection(cuadro))
        for q in getattr(junta, "geoms", [junta]):
            if q.geom_type == "LineString" and q.length > 1.5:
                racha(lambda s, q=q: q.interpolate(s).coords[0], q.length, 4.6, False)
    # las tapias: nada delante de una puerta, que ahi se pisa
    for f in frentes:
        (ax, ay), (bx, by) = f["linea"][0], f["linea"][-1]
        W = math.hypot(bx - ax, by - ay)
        if W < .8:
            continue
        ux, uy = (bx - ax) / W, (by - ay) / W
        a, puertas = 0., []
        for q in f["tramos"]:
            w = float(q.get("ancho") or 0)
            if q["que"] not in ("muro", "pilar"):
                puertas.append((a - .1, a + w + .1))
            a += w
        racha(lambda s: (ax + ux * s + uy * .035, ay + uy * s - ux * .035), W, 5.2, True, puertas)


def arboles(V, Z, t, foto, datos, estorba, r, sabido=None, aceras=None, tapias=None, casas=None, vistas=None):
    """estorba: calzadas y casas, donde no puede haber tronco, y los jardines de delante de los que hay ficha. sabido: alrededor de esas casas, sin adivinar palmeras ni pinos, que se habrian visto."""
    if sabido is not None:
        shapely.prepare(sabido)
    p = os.path.join(datos, "arboles", "%d_%d.json" % t)
    shapely.prepare(estorba)
    vistos = pon_medidos(V, Z, t, datos, r)
    for g in (casas, vistas):
        if g is not None:
            shapely.prepare(g)
    junto = lambda x, y, d: any((x - a) ** 2 + (y - b) ** 2 < d * d for a, b in vistos)
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as f:
            l = json.load(f)
        P_ = np.array([q[:2] for q in l], float).reshape(-1, 2)
        for q in l:
            x, y, alto, copa = map(float, q[:4])
            e = especie(q[4] if len(q) > 4 else None) or ESPECIES["pino" if alto > 6 else r.uno(["naranjo", "limonero", "olivo", "pimentero"])]
            if tapias is not None and not (e["nombre"] == "ficus" and copa <= 6):      # los ficus de la acera si son de la acera
                x, y, metido = al_jardin(x, y, tapias)
                if metido is not None and (junto(x, y, 4.) or any(g is not None and shapely.contains_xy(g, x, y) for g in (casas, vistas))):      # en lo que se ha visto, sus plantas las dice la ficha
                    continue
            else:
                metido = None
            if metido is None and (shapely.contains_xy(estorba, x, y) or junto(x, y, 4.)):
                continue
            if alto > 5 and metido is None:                                                  # el tronco, a un metro largo de tapias y casas: si no, inclinado, las atraviesa
                d_ = shapely.distance(estorba, shapely.Point(x, y))
                if d_ < 1.1:
                    k_ = np.array(shapely.shortest_line(estorba, shapely.Point(x, y)).coords)
                    v_ = (k_[1] - k_[0]) / max(d_, .05)
                    x, y = x + float(v_[0]) * (1.1 - d_), y + float(v_[1]) * (1.1 - d_)
                    if shapely.contains_xy(estorba, x, y):
                        continue
            if e["nombre"] == "pino" and (np.hypot(*(P_ - (x, y)).T) < 9).sum() > 3:      # en un pinar: los de fuera, con la copa baja; los de dentro, arriba
                e = ESPECIES["pino_borde" if shapely.distance(estorba, shapely.Point(x, y)) < 10 else "pino_pinar"]
            if e["nombre"] == "ficus" and copa > 6:
                e = ESPECIES["ficus_grande"]
            elif e["nombre"] == "ficus" and aceras is not None and shapely.contains_xy(aceras, x, y):      # los de la acera estan podados en tambor, todos parecidos
                alto, copa = min(3.9, max(3.4, alto)), min(3.4, max(2.7, copa))      # medido en las fotos de la avenida: la copa, dos o tres veces el tronco libre
            rumbo = r(0, 6.28)
            if e["nombre"].startswith("pino"):                            # el tronco se ladea hacia el rumbo: junto a una tapia, hacia el jardin
                k_ = np.array(shapely.shortest_line(estorba, shapely.Point(x, y)).coords)
                d_ = k_[-1] - k_[0]
                if metido is not None:
                    rumbo = metido + (rumbo / 6.28 - .5) * 1.4
                elif .02 < np.hypot(*d_) < 3.2:
                    rumbo = math.atan2(d_[0], d_[1]) + (rumbo / 6.28 - .5) * 1.4
            pon(V, x, y, float(Z(np.array([x]), np.array([y]))[0]) + .1, e, alto, copa, rumbo, r())
        return len(l)
    l = de_foto(foto, t, r)
    for x, y, R, pinar in l:
        if shapely.contains_xy(estorba, x, y) or junto(x, y, 6.2):
            continue
        z = float(Z(np.array([x]), np.array([y]))[0]) + .1
        if pinar:
            d_ = shapely.distance(estorba, shapely.Point(x, y))
            if d_ < 9 and r() < .85 or d_ < 15 and r() < .45:             # los del borde tienen la copa baja y ancha: les da el sol de lado
                pon(V, x, y, z, ESPECIES["pino_borde"], r(8.6, 11.), max(7.6, R * 3.1), r(0, 6.28), r(.3, 1.))
            else:
                pon(V, x, y, z, ESPECIES["pino_pinar"], r(8.2, 11.5), R * 2.6, r(0, 6.28), r())
        else:
            k = r()
            n = ("naranjo" if k < .45 else "limonero" if k < .6 else "olivo" if k < .75 else "pimentero") if R < 1.5 else ("pimentero" if k < .3 else "ficus" if k < .55 else "pino" if k < .7 else "canaria" if k < .82 else "olivo")
            if sabido is not None and n in ("pimentero", "pino", "canaria") and shapely.contains_xy(sabido, x, y):
                n = "ficus" if R > 1.8 else "limonero"
            e = ESPECIES.get(n) or ESPECIES["naranjo"]
            pon(V, x, y, z, e, e["alto"] * min(1.3, max(.7, R * 2 / e["ancho"])), R * 2, r(0, 6.28), r())
    return len(l)


def frente(V, f, zs, r):
    """Las plantas de una tapia: {"que", "x" y "ancho" en metros desde la izquierda, "dentro", "alto", "z0": de donde arranca (coronacion), "tono"}."""
    p, q = np.array(f["linea"][0], float), np.array(f["linea"][-1], float)
    u = (q - p) / math.hypot(*(q - p))
    n = np.array([u[1], -u[0]])
    rumbo = math.atan2(n[0], n[1])
    for g in f.get("verde") or []:
        e = especie(g["que"])
        if not e:
            continue
        x, w, d = float(g["x"]), float(g.get("ancho") or 1.), float(g.get("dentro", .5))
        if e["modulo"]:
            k = max(1, int(round(w * (.7 if e["nombre"].startswith("buganvilla") else 1))))      # la buganvilla se abre mas alla de su metro
            for i in range(k):
                s = x + (i + .5) * w / k
                c = p + u * s - n * d
                z = zs(s) + (float(g.get("z0") or 1.9) if e["pie"] == "coronacion" or g.get("colgada") else 0.)
                pon(V, c[0], c[1], z, e, float(g.get("alto") or e["alto"]) * r(.96, 1.04), float(g.get("grueso") or e["ancho"]), rumbo, float(g.get("tono", .5)) + r(-.08, .08))
        else:
            c = np.array(g["sitio"], float) if g.get("sitio") else p + u * (x + w / 2) - n * d
            pon(V, c[0], c[1], zs(x + w / 2) + float(g.get("desde") or 0), e, float(g.get("alto") or e["alto"]), w, r(0, 6.28), float(g.get("tono", r())))
