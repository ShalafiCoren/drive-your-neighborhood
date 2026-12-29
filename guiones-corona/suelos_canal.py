# -*- coding: utf-8 -*-
"""Los canales con agua a la vista: coge la línea de OpenStreetMap, la corre a la lámina de agua que se ve en la foto y la ensancha.

La línea de OSM va corrida hasta 10 m. Cada 4 m se corta la foto de través, y se busca la franja más lisa y más parecida al color del agua,
sin saltos de un corte al siguiente (programación dinámica). Uso: python -I suelos_canal.py [--pinta]  -> bajado\\limpio\\suelos_canales.pkl"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
import pickle
import shapely.ops
o = pickle.load(open(os.path.join(c.BAJADO, "limpio", "osm.pkl"), "rb"))
# vía: (uso, detalle, ancho en m, desde qué corrimiento hasta cuál se busca (a la izquierda es más), color BGR del agua)
OSC = (82, 88, 80)
CAN = {127217637: ("salina", "canal", 7., -6, 22, None), 1306191395: ("salina", "canal", 7., -2, 5, None), 127216878: ("salina", "canal", 7., -5, 5, OSC), 1335818733: ("salina", "canal", 4., -2.5, 2.5, OSC),
       106300916: ("balsa", "canal", 9., -5, 5, (118, 128, 100)), 1422462556: ("rambla", None, 9., -14, 14, None), 1335818743: ("salina", "canal", 5., -7, 7, (85, 95, 128))}
PASO, R, K = 4., 26., .5


def franja(l, ancho, desde, hasta, tono, no):
    """Los desplazamientos (a la izquierda, en m) de la lámina respecto a la línea, uno por corte."""
    n = max(2, int(l.length / PASO))
    t = np.linspace(0, l.length, n)
    p = np.array([l.interpolate(a).coords[0] for a in t])
    v = np.array([np.subtract(l.interpolate(min(a + 3, l.length)).coords[0], l.interpolate(max(a - 3, 0)).coords[0]) for a in t])
    v /= np.hypot(*v.T)[:, None]
    N = np.stack([-v[:, 1], v[:, 0]], 1)
    of = np.arange(-R - 6, R + 6 + 1e-6, K)
    X, Y = p[:, :1] + N[:, :1] * of, p[:, 1:] + N[:, 1:] * of
    im = np.zeros(X.shape + (3,), np.float32)
    # por ventanas de 250 m, para no abrir de golpe una foto enorme
    for a in range(0, n, 60):
        x, y = X[a:a + 60], Y[a:a + 60]
        x0, y1 = x.min() - 2, y.max() + 2
        f = foto1(x0, y.min() - 2, x.max() + 2, y1, .5).astype(np.float32)
        im[a:a + 60] = cv2.remap(f, ((x - x0) / .5 - .5).astype(np.float32), ((y1 - y) / .5 - .5).astype(np.float32), cv2.INTER_LINEAR)
    m = int(ancho / K / 2)
    # cada franja de «ancho»: lo lisa que es (en los tres canales) y lo que se parece al agua del propio canal
    g = im.mean(2)
    k = np.ones(2 * m + 1) / (2 * m + 1)
    med = np.stack([np.apply_along_axis(lambda q: np.convolve(q, k, "same"), 1, im[..., z]) for z in range(3)], -1)
    var = np.apply_along_axis(lambda q: np.convolve(q, k, "same"), 1, g ** 2) - np.apply_along_axis(lambda q: np.convolve(q, k, "same"), 1, g) ** 2
    s = np.sqrt(np.maximum(var, 0))
    ok = (of >= desde) & (of <= hasta) & ~shapely.contains_xy(no, X, Y)
    fijo = tono is not None
    for vuelta in range(1 if fijo else 4):
        co = s + (0 if tono is None else (.9 if fijo else .55) * np.abs(med - np.array(tono)).sum(-1) / 3)
        co = np.where(ok, co, 1e3)
        A = co.copy()
        B = np.zeros(A.shape, int)
        d = np.abs(of[:, None] - of[None]) * 5.
        for z in range(1, n):
            q = A[z - 1][None] + d
            B[z] = q.argmin(1)
            A[z] += q.min(1)
        w = np.zeros(n, int)
        w[-1] = A[-1].argmin()
        for z in range(n - 1, 0, -1):
            w[z - 1] = B[z, w[z]]
        if not fijo:
            tono = np.median(med[np.arange(n), w], 0)
    tono = np.median(med[np.arange(n), w], 0)
    return p + N * of[w][:, None], tono, float(np.median(s[np.arange(n), w])), of[w]


if __name__ == "__main__":
    q = pickle.load(open(os.path.join(c.BAJADO, "limpio", "suelos_trozos.pkl"), "rb"))
    G = shapely.from_wkb(q["g"])
    no = shapely.union_all([g for (u, w), g in zip(q["k"], G) if u == "salina" and w != "canal"] + [mar2()], grid_size=.05).buffer(-1.5)
    shapely.prepare(no)
    D = []
    for i, (u, w, an, de, ha, to) in CAN.items():
        l = LineString(o["vias"][i]["xy"])
        l = l.intersection(TODO.buffer(-1))
        for q in getattr(l, "geoms", [l]):
            if q.length < 30:
                continue
            if i == 127217637:                                             # hasta la curva casa la línea; luego el canal va de 5 a 18 m a su izquierda
                a, b = [shapely.ops.substring(q, *z) for z in ((0, 430), (470, q.length))]
                xy, tono, liso, of = franja(a, an, -3, 3, None, no)
                xz, tono, liso, of = franja(b, an, 4, 19, OSC, no)
                xy = np.vstack([xy, xz])
            else:
                xy, tono, liso, of = franja(q, an, de, ha, to, no)
            a = np.pad(xy, ((12, 12), (0, 0)), mode="reflect", reflect_type="odd")     # sin quiebros de un corte al siguiente
            g = np.exp(-.5 * (np.arange(-12, 13) / 4.) ** 2)
            xy = np.stack([np.convolve(a[:, e], g / g.sum(), "valid") for e in (0, 1)], 1)
            z = LineString(xy).simplify(.4)
            print(i, "%.0f m" % q.length, "color BGR", tono.round(), "rugosidad %.1f" % liso, "corrida de %.1f a %.1f, mediana %.1f" % (of.min(), of.max(), np.median(of)))
            D.append((u, w, z.buffer(an / 2, cap_style="flat")))
    # el cauce con cañas entre el pueblo y el campo, a mano
    D.append(("rambla", None, LineString([(-2160, -2605), (-2135, -2620), (-2105, -2642), (-2077, -2665), (-2045, -2700), (-2012, -2737), (-1992, -2762), (-1970, -2787), (-1950, -2811)]).buffer(7, cap_style="flat")))
    # la salida al mar, a mano: es recta y la línea de OSM va 20 m corrida
    D.append(("salina", "canal", LineString([(2740, 252), (2715, 187), (2705, 152), (2698.5, 110), (2697, 92)]).buffer(4, cap_style="flat")))
    with open(os.path.join(c.BAJADO, "limpio", "suelos_canales.pkl"), "wb") as h:
        pickle.dump([(u, w, shapely.to_wkb(g)) for u, w, g in D], h)
    if "--pinta" in sys.argv:
        r = []
        for x, y in ((2636, 1924), (2818, 2161), (3200, 2490), (3010, 2330), (2660, 1500), (2720, 1150), (2790, 600), (2770, 300), (2720, 150), (-3900, 3420), (-3650, 3700), (3400, -150), (2930, 2262), (-2110, -2655), (-1980, -2770), (2590, 1800)):
            a = foto1(x - 40, y - 40, x + 40, y + 40, .25)
            for u, w, g in D:
                g = g.intersection(box(x - 40, y - 40, x + 40, y + 40))
                for b in partes(g):
                    lineas(a, b, x - 40, y + 40, .25, (255, 0, 0), 1)
            cv2.putText(a, "%d,%d" % (x, y), (4, 14), 0, .45, (0, 255, 255), 1)
            r.append(a)
        print(guarda_img("z2.jpg", np.vstack([np.hstack(r[a:a + 4]) for a in range(0, 16, 4)])))
