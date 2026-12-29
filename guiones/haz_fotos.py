# -*- coding: utf-8 -*-
"""Pone en su sitio lo que se ve en las fotos de la avenida: farolas, semáforos, palmeras, señales y postes.
Cada cosa leída (píxel x del pie en la foto) es una línea desde la cámara; con dos o más fotos hay cruce. Sujetan el conjunto los ficus y la punta de la
sombra de las farolas, que se ven en la aérea. El GPS del coche va corrido, siempre lo mismo.
Uso: python -I haz_fotos.py      escribe bajado\\limpio\\avenida_fotos.json"""
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import avenida as A
import numpy as np
from scipy.optimize import least_squares

IND = json.load(open(os.path.join(c.CASA, "miradas", "bajado", "kartaview", "5759113_indice.json"), encoding="utf-8"))
izq = lambda v: 1500 + (v - 78) * 2.577             # hoja de dos columnas, escala .39: columna izquierda
der = lambda v: 1500 + (v - 1066) * 2.577
# ficus leídos en la aérea (s, t del centro de la copa)
FICUS = {"f265": (264.9, -10.75), "f272": (272.25, -10.98), "f280": (279.8, -10.85), "f304": (304.05, -10.55), "f311": (311.25, -10.3), "f320": (319.7, -10.15), "f329": (329.1, -10.7), "f345": (344.9, -13.1), "f354": (354.0, -13.2),
         "f362": (361.9, -12.8), "f370": (370.25, -13.25), "f380": (380.0, -12.8), "f388": (388.1, -13.05), "f396": (396.5, -13.0), "f414": (414.1, -12.9), "f464": (464.2, -14.41), "f472": (472.4, -14.49), "f481": (481.5, -14.14), "f490": (490.0, -13.58),
         "f502": (502.4, -12.7), "f509": (509.4, -11.86), "f520": (520.3, -10.71), "f529": (529.2, -9.39), "f539": (539.2, -9.95), "f548": (548.2, -9.9), "f563": (563.0, -10.34)}
# punta de la sombra de cada farola en la aérea (s, t): el pie está a la misma distancia de todas (mismo alto, mismo sol)
SOMBRA = {"La": (237.1, -10.7), "Lb": (257.32, -10.6), "Lc": (281.7, -10.48), "Ld": (296.2, -10.5), "Le": (320.3, -10.4), "Lf": (347.35, -10.75), "Lg": (372.5, -12.98), "Lh": (398.65, -12.78), "Li": (423.75, -10.7), "Lk": (474.3, -13.85)}
# lo leído en las fotos: foto -> {cosa: píxel}
V = {
 57: {"La": 2299, "Lb": 1948, "Lc": 1814, "Ld": 1778},
 58: {"Lb": 2546, "Lc": 1894, "Ld": 1788},
 59: {"Lc": 2528, "Ld": 2059, "Le": 1840},
 60: {"Ld": 3281, "Le": 2000, "Lf": 1899, "Lg": 1801, "f304": 2953, "f311": 2348},
 61: {"Le": 2652, "Lf": 2103, "Lg": 1894, "Lh": 1799, "f320": 3760, "sem_v": 2200, "NAa": 2020},
 62: {"Lf": 2626, "Lg": 2013, "Lh": 1840, "Li": 1773, "f345": 3348, "f354": 2546, "NAa": 2487},
 63: {"Lg": 2389, "Lh": 1974, "Li": 1845, "pal": 1866},
 64: {"Lh": 2180, "Li": 1907, "S1": 1843, "pal": 1882, "f388": 2850, "f396": 2397},
 65: {"Lh": 2361, "Li": 1930, "S1": 1871, "pal": 1872, "f396": 2814, "f414": 2118},
 66: {"Lh": 3489, "Li": 2139, "S1": 2082, "Lk": 1853, "pal": 1973, "tri": 2026, "f414": 2538},
 67: {"Li": 2376, "S1": 2392, "Lj": 2103, "Lk": 1943, "pal": 2059, "S2": 2835, "tri": 2281, "f414": 3484},
 68: {"Li": 3146, "S1": 3836, "Lj": 2278, "Lk": 2015, "pal": 2127, "S2": 3366, "tri": 3284, "S3": 2844, "Sm": 2754, "S4": 2342, "eco1": 3536, "eco2": 3720, "Nl": 520, "S7": 648, "S6": 1148, "SN": 1300, "palN": 1132},
 69: {"Lj": 2381, "Lk": 2008, "pal": 2106, "S4": 2484, "S5": 1889, "Nl": 36, "S7": 224, "S6": 898, "SN": 1142, "palN": 946, "WN": 1196},
 70: {"Lj": 2860, "Lk": 2135, "Ll": 1972, "pal": 2214, "S5": 2148, "S4": 3148, "NAb": 2360, "S6": 520, "SN": 1032, "palN": 864, "WN": 1162, "nar": 734},
 71: {"Lk": 2306, "Ll": 2000, "pal": 2302, "f472": 2613, "SN": 636, "palN": 570, "WN": 992, "NL2": 942},
 72: {"Lk": 2734, "Ll": 2108, "pal": 2497, "f490": 2381, "f481": 2667, "f472": 3649},
 73: {"Ll": 2309, "pal": 2895, "f490": 3020, "f502": 2423, "NAc": 2345},
 74: {"Ll": 2922, "f502": 3469, "W1": 1719},
 75: {"W1": 1465, "P1": 2129, "P2": 2201, "Z1": 2703},
 76: {"Lm": 3087, "Z1": 2510, "Ln": 2745, "P1": 1590, "P2": 1668},
 77: {"Ln": 2523, "Z1": 2525, "Lo": 2229, "W2": 2358, "Lp": 2136, "Lq": 2000},
 78: {"Ln": 3791, "Lo": 2196, "W2": 2562, "Lp": 1943, "Lq": 1755, "cur": 1750},
 79: {"Lo": 2551, "W2": 3613, "Lp": 2041, "Lq": 1794, "cur": 1830},
 80: {"Lo": 3819, "Lp": 2258, "Lq": 1917, "cur": 2116, "Lr": 1786},
}
# y del pie, cuando se ve bien: el suelo está a 1,25 m por debajo de la cámara y el horizonte en 1466
Y = {68: {"S1": 1910, "tri": 1820, "S3": 1660, "Sm": 1680, "S2": 1570, "S4": 1576, "eco1": 1720, "eco2": 1690, "S6": 1590, "S7": 1600}, 70: {"S5": 1702, "NAb": 1782, "S4": 1692, "Lj": 1652, "S6": 1668, "nar": 1662, "SN": 1602}, 71: {"SN": 1662}}
DESVIO = 6.6                                       # el móvil mira a la derecha del rumbo del coche
if __name__ == "__main__":
    fot = sorted(V)
    G = np.array([[IND[k]["x"] - 693000, IND[k]["y"] - 4188000] for k in fot])
    cosas = sorted({q for v in V.values() for q in v if q not in FICUS})
    nF, nC = len(fot), len(cosas)
    print(nF, "fotos,", nC, "cosas,", sum(len(v) for v in V.values()), "lecturas")
    fic = {k: np.array(A.a_xy(*q)) for k, q in FICUS.items()}
    st = [A.a_st(*g) for g in G + np.array([.3, -4.5])]
    ru = np.array([A.rumbo(s) for s, _ in st])
    recta = np.array([s < 470 or s > 545 for s, _ in st])

    def abre(p):
        f, dx, dy = p[0] * 1000, p[1], p[2]
        cam = G + np.array([dx, dy]) + np.stack([p[3:3 + 3 * nF:3], p[4:3 + 3 * nF:3]], 1)
        return f, cam, p[5:3 + 3 * nF:3], p[3 + 3 * nF:3 + 3 * nF + 2 * nC].reshape(nC, 2)

    def res(p, todo=False):
        f, cam, yaw, obj = abre(p)
        r, e_ = [], []
        for i, k in enumerate(fot):
            for q, px in V[k].items():
                x, y = fic[q] if q in fic else obj[cosas.index(q)]
                az = math.atan2(x - cam[i, 0], y - cam[i, 1]) - math.radians(yaw[i])
                az = (az + math.pi) % (2 * math.pi) - math.pi
                pred = 1920 + f * math.tan(np.clip(az, -1.3, 1.3))
                d = math.hypot(x - cam[i, 0], y - cam[i, 1])
                r.append((pred - px) / (8 + 900 / max(d, 4)))                      # de cerca pesa menos: el pie de un árbol no es un punto
            for q, py in Y.get(k, {}).items():
                x, y = obj[cosas.index(q)]
                z = max(3, (x - cam[i, 0]) * math.sin(math.radians(yaw[i])) + (y - cam[i, 1]) * math.cos(math.radians(yaw[i])))
                e_.append((1466 + f * 1.11 / z - py) / 9)
            r += [p[3 + 3 * i] / .7, p[4 + 3 * i] / .7, (yaw[i] - ru[i] - DESVIO) / (1.0 if recta[i] else 6.0)]
        r += [(p[0] - 3.0) / .4, (p[1] - .3) / 1.0, (p[2] + 4.5) / 1.0]
        for q, (s_, t_) in SOMBRA.items():
            x, y = A.a_xy(s_ + p[-2], t_ + p[-1])
            o = obj[cosas.index(q)]
            r += [(o[0] - x) / .4, (o[1] - y) / .4]
        return np.array(r + e_)
    p0 = [3.0, .3, -4.5]
    for r_ in ru:
        p0 += [0, 0, r_ + DESVIO]
    for q in cosas:                                        # arranque: por la foto más cercana, a la distancia que dé el lado de la calle
        k = max(k for k in fot if q in V[k])
        i = fot.index(k)
        a = math.degrees(math.atan((V[k][q] - 1920) / 3000)) + DESVIO
        z = 7.5 / math.tan(math.radians(a)) if a > 4 else 60
        if q in ("W1", "P1", "P2", "Nl", "S7", "S6", "SN", "palN", "WN", "NL2", "nar"):
            z = 25
        b = math.radians(ru[i] + a)
        p0 += [G[i, 0] + .3 + math.sin(b) * min(z, 80), G[i, 1] - 4.5 + math.cos(b) * min(z, 80)]
    p0 += [5.5, -.3]
    z = least_squares(res, p0, loss="soft_l1", max_nfev=600)
    f, cam, yaw, obj = abre(z.x)
    J = np.linalg.pinv(z.jac.T @ z.jac)
    sd = np.sqrt(np.diag(J))[3 + 3 * nF:3 + 3 * nF + 2 * nC].reshape(nC, 2)
    print("coste %.1f, f %.0f, GPS corrido %.1f, %.1f | del pie de la farola a la punta de su sombra: %.1f m a lo largo, %.1f de lado" % (z.cost, f, z.x[1], z.x[2], z.x[-2], z.x[-1]))
    sal = {"f": f, "camaras": {}, "cosas": {}}
    for i, q in enumerate(cosas):
        s, t = A.a_st(*obj[i])
        n = sum(q in v for v in V.values())
        print("  %-6s s %.1f t %.1f  (%.1f, %.1f) ±%.1f  %d fotos" % (q, s, t, obj[i][0], obj[i][1], max(sd[i]), n))
        sal["cosas"][q] = [round(float(obj[i][0]), 2), round(float(obj[i][1]), 2), round(float(s), 1), round(float(t), 1), round(float(max(sd[i])), 2), n]
    e = res(z.x)
    j = 0
    for i, k in enumerate(fot):
        n = len(V[k])
        s, t = A.a_st(*cam[i])
        print("  foto %d: s %.1f t %.1f mira %.1f (calle %.1f) errores %s" % (k, s, t, yaw[i], ru[i], " ".join("%s:%+.1f" % (q, w) for q, w in zip(V[k], e[j:j + n]))))
        sal["camaras"][str(k)] = [float(cam[i, 0]), float(cam[i, 1]), float(yaw[i])]
        j += n + 3
    c.guarda_json(os.path.join(c.BAJADO, "limpio", "avenida_fotos.json"), sal)
