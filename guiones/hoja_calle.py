# -*- coding: utf-8 -*-
"""Una ruta estirada en tiras, con los bordes de calzada (azul) y de acera (verde) encima de la foto, para leer farolas, coches aparcados y bordillos.
Arriba, la izquierda del sentido de la marcha. La regla va en metros desde el eje y desde el principio de la ruta.
Uso: python -I hoja_calle.py salida "x,y x,y … | x,y x,y …" [px_por_m] [medio_ancho] [--limpia]      saca salida0.jpg, salida1.jpg… y salida.json
     python -I hoja_calle.py salida --pasa s,t s,t …                                        de la tira al mapa"""
import heapq
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import cv2
import numpy as np
from shapely.geometry import LineString


def ruta(puntos):
    """El camino más corto por la red entre los puntos dados, sin mirar sentidos."""
    R = c.lee_json(os.path.join(c.DATOS, "red.json"))
    N, G = R["nodos"], {}
    for t in R["tramos"]:
        if t["tipo"] == "track":
            continue
        L = sum(math.dist(p, q) for p, q in zip(t["linea"], t["linea"][1:])) * (1 if t["nombre"] else 1.3)
        G.setdefault(t["a"], []).append((t["b"], L, t["linea"]))
        G.setdefault(t["b"], []).append((t["a"], L, t["linea"][::-1]))
    cerca = lambda p: min(G, key=lambda k: math.dist(N[k], p))
    l = []
    for p, q in zip(puntos, puntos[1:]):
        a, b = cerca(p), cerca(q)
        d, v, h = {a: 0}, {}, [(0, a)]
        while h:
            w, k = heapq.heappop(h)
            if k == b:
                break
            if w > d[k]:
                continue
            for z, L, li in G[k]:
                if w + L < d.get(z, 1e9):
                    d[z], v[z] = w + L, (k, li)
                    heapq.heappush(h, (w + L, z))
        s, k = [], b
        while k != a:
            k, li = v[k]
            s.append(li)
        for li in s[::-1]:
            l += li
    r = [l[0]]
    for p in l[1:]:
        if math.dist(p, r[-1]) > .05:
            r.append(p)
    return LineString(r)


def todas(x0, y0, x1, y1, minimo=30):
    """Todas las calles con coche de un cuadro, cada una entera y de la más cercana al centro del cuadro a la más lejana."""
    from shapely.geometry import box
    from shapely.ops import linemerge
    por = {}
    for t in c.lee_json(os.path.join(c.DATOS, "red.json"))["tramos"]:
        if t["tipo"] in ("track", "construction") or len(t["linea"]) < 2:
            continue
        g = LineString(t["linea"]).intersection(box(x0, y0, x1, y1))
        por.setdefault(t["nombre"] or t["tipo"], []).extend([q for q in getattr(g, "geoms", [g]) if q.geom_type == "LineString" and q.length > .5])
    r = []
    for n, v in por.items():
        g = linemerge(v) if len(v) > 1 else v[0] if v else None
        r += [(n, q) for q in (getattr(g, "geoms", [g]) if g is not None else []) if q.length > minimo]
    m = LineString([((x0 + x1) / 2, (y0 + y1) / 2), ((x0 + x1) / 2 + .1, (y0 + y1) / 2)])
    return sorted(r, key=lambda q: q[1].distance(m))


def marco(l, S, h=3.0):
    P = np.array([l.interpolate(q).coords[0] for q in S])
    A = np.array([l.interpolate(max(0, q - h)).coords[0] for q in S])
    B = np.array([l.interpolate(min(l.length, q + h)).coords[0] for q in S])
    d = B - A
    d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]
    return P, np.stack([-d[:, 1], d[:, 0]], 1)


if __name__ == "__main__":
    sal = sys.argv[1]
    if sys.argv[2] == "--pasa":
        l = LineString(c.lee_json(sal + ".json"))
        for q in sys.argv[3:]:
            s, t = [float(v) for v in q.split(",")]
            P, N = marco(l, [s])
            print(q, "->", (P[0] + N[0] * t).round(1).tolist())
        sys.exit()
    from tiras import Foto
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    import shapely
    limpia = "--limpia" in sys.argv
    arg = [q for q in sys.argv[3:] if not q.startswith("--")]
    k, T = float(arg[0]) if arg else 14., float(arg[1]) if len(arg) > 1 else 13.
    if sys.argv[2].startswith("todas:"):                  # todas:x0,y0,x1,y1
        w = todas(*[float(v) for v in sys.argv[2][6:].split(",")])
        for n, (q, l) in enumerate(w):
            print(chr(97 + n) if n < 26 else "z%d" % n, q, round(l.length))
        rutas = [l for _, l in w]
    else:
        rutas = [ruta([tuple(float(v) for v in q.split(",")) for q in w.split()]) for w in sys.argv[2].split("|")]
    c.guarda_json(sal + ".json", [list(p) for p in rutas[0].coords])
    if len(rutas) > 1:                                    # varias calles seguidas en la misma hoja, cada una con su letra
        for n, l in enumerate(rutas):
            c.guarda_json("%s_%s.json" % (sal, chr(97 + n) if n < 26 else "z%d" % n), [list(p) for p in l.coords])
    foto, trozo, alto = Foto(), 1500 / k, int(2 * T * k)
    tiras = []
    for n, l, a in [(n, l, a) for n, l in enumerate(rutas) for a in np.arange(0, l.length, trozo)]:
        S = np.arange(a, min(l.length, a + trozo), 1 / k)
        P, N = marco(l, S)
        t = T - (np.arange(alto) + .5) / k
        X, Y = P[:, 0][None] + t[:, None] * N[:, 0][None], P[:, 1][None] + t[:, None] * N[:, 1][None]
        im = cv2.convertScaleAbs(foto.color(X, Y), alpha=1.25, beta=0)
        if not limpia:
            x0, y0, x1, y1 = X.min(), Y.min(), X.max(), Y.max()
            for capa, col in (("aceras", (60, 230, 60)), ("calzadas", (255, 90, 40))):
                g = [Polygon(q["poligono"][0], q["poligono"][1:]).buffer(0) for i in range(int(x0 // 250), int(x1 // 250) + 1) for j in range(int(y0 // 250), int(y1 // 250) + 1)
                     for f in [os.path.join(c.DATOS, capa, c.nombre(i, j) + ".json")] if os.path.exists(f) for q in c.lee_json(f)]
                if g:
                    g = unary_union(g)
                    shapely.prepare(g)
                    m = shapely.contains_xy(g, X.ravel(), Y.ravel()).reshape(X.shape).astype(np.uint8)
                    b = cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
                    im[b > 0] = col
        if "--muros" in sys.argv:                          # amarillo: línea del Catastro; magenta: tapia medida en la foto (muros.py)
            if "MU" not in globals():
                f = os.path.join(c.BAJADO, "limpio", "muros_prueba.json" if "--prueba" in sys.argv else "muros.json")
                MU = c.lee_json(f)
            tr = LineString(P[::7]) if len(P) > 14 else LineString([P[0], P[-1]])
            for q in MU:
                if abs(q["a"][0] - X.mean()) > 80 or abs(q["a"][1] - Y.mean()) > 80:
                    continue
                for w, col in ((0, (0, 235, 255)), (q["muro"], (255, 60, 255) if q["nota"] > 3 else (160, 90, 160))):
                    p = [(q[e][0] + q["n"][0] * w, q[e][1] + q["n"][1] * w) for e in ("a", "b")]
                    z = []
                    for u in p:
                        i = int(np.hypot(P[:, 0] - u[0], P[:, 1] - u[1]).argmin())
                        z.append((i, float((np.array(u) - P[i]) @ N[i])))
                    if all(0 < i < len(P) - 1 and abs(v) < T for i, v in z):
                        cv2.line(im, (z[0][0], int((T - z[0][1]) * k)), (z[1][0], int((T - z[1][1]) * k)), col, 1, cv2.LINE_AA)
        if "--propuesta" in sys.argv:                      # lo que va a cambiar: bordillo nuevo (naranja) y viejo (blanco), finca nueva (magenta), coches (cian)
            if "PR" not in globals():
                f = lambda q: c.lee_json(os.path.join(c.BAJADO, "limpio", q + ".json"))
                PR = (f("bordes"), f("coches"), f("fincas_tapia"))

            def raya(p, col, g=1):
                z = []
                for u in p:
                    i = int(np.hypot(P[:, 0] - u[0], P[:, 1] - u[1]).argmin())
                    z.append((i, float((np.array(u) - P[i]) @ N[i])))
                if all(0 < i < len(P) - 1 and abs(v) < T for i, v in z):
                    cv2.line(im, (z[0][0], int((T - z[0][1]) * k)), (z[1][0], int((T - z[1][1]) * k)), col, g, cv2.LINE_AA)
            cerca = lambda q: abs(q[0] - X.mean()) < 80 and abs(q[1] - Y.mean()) < 80
            for q in PR[0]:
                if q.get("ancho_antes") and cerca(q["a"]):
                    for w, col in ((q["ancho_antes"], (255, 255, 255)), (q["ancho"], (0, 140, 255))):
                        raya([(q[e][0] + q["n"][0] * w, q[e][1] + q["n"][1] * w) for e in ("a", "b")], col, 2)
            for q in PR[2].values():
                if cerca(q[0]):
                    for u, v in zip(q, q[1:] + q[:1]):
                        raya([u, v], (255, 60, 255))
            for q in PR[1]:
                if cerca((q["x"], q["y"])):
                    g = math.radians(q["giro"])
                    u, v = np.array([math.cos(g), math.sin(g)]) * q["largo"] / 2, np.array([-math.sin(g), math.cos(g)]) * q["ancho"] / 2
                    e = [np.array([q["x"], q["y"]]) + w for w in (u + v, u - v, -u - v, -u + v)]
                    for x, y in zip(e, e[1:] + e[:1]):
                        raya([x, y], (255, 255, 0))
        m = np.full((alto + 26, 1560, 3), 25, np.uint8)
        m[24:24 + alto, 50:50 + im.shape[1]] = im
        for v in range(-int(T), int(T) + 1):
            y = 24 + int(round((T - v) * k))
            cv2.line(m, (40 if v % 5 else 32, y), (49, y), (255, 255, 255), 1)
            if v % 5 == 0:
                cv2.putText(m, "%d" % v, (2, y + 4), 0, .4, (255, 255, 255), 1, cv2.LINE_AA)
        for v in range(int(math.ceil(a / 5) * 5), int(a + trozo) + 1, 5):
            x = 50 + int((v - a) * k)
            if x < 50 + im.shape[1]:
                cv2.line(m, (x, 24), (x, 24 + (12 if v % 10 == 0 else 6)), (0, 255, 255), 1)
                cv2.line(m, (x, 24 + alto), (x, 24 + alto - (12 if v % 10 == 0 else 6)), (0, 255, 255), 1)
                if v % 10 == 0:
                    cv2.putText(m, "%d" % v, (x - 10, 15), 0, .42, (0, 255, 255), 1, cv2.LINE_AA)
        p = ("%s " % (chr(97 + n) if n < 26 else "z%d" % n) if len(rutas) > 1 else "") + "(%.0f, %.0f)" % tuple(P[0])
        cv2.putText(m, p, (60, 20 + 24), 0, .45, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(m, p, (60, 20 + 24), 0, .45, (0, 255, 255), 1, cv2.LINE_AA)
        tiras.append(m)
    por = max(1, 1560 // (alto + 26))
    for h in range(0, len(tiras), por):
        cv2.imencode(".jpg", np.vstack(tiras[h:h + por]), [1, 90])[1].tofile("%s%d.jpg" % (sal, h // por))
    print("rutas de", [round(l.length) for l in rutas], "m en %d tiras y %d hojas" % (len(tiras), math.ceil(len(tiras) / por)))
