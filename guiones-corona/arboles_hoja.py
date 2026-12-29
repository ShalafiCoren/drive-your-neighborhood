# -*- coding: utf-8 -*-
"""Hojas de recortes de las plantaciones medidas, con sus filas pintadas encima, para mirarlas una a una.

Uso: python -I arboles_hoja.py corona si|no|todas desde hasta salida.jpg [orden]     si = las que valen; no = las descartadas de más claro a menos"""
import glob
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arboles_ver as V
import comun as c
import numpy as np
import cv2


def lee(k):
    L = []
    for f in sorted(glob.glob(os.path.join(V.HECHO, "campos_%s_*.json" % k))):
        L += c.lee_json(f)
    return L


def recorte(q, n=300, lado=None):
    """La plantación en un cuadro de n px, dos veces: la foto sola y con las filas."""
    P = np.array([p for g in q["poligonos"] for p in g[0]]) if q["poligonos"] else np.array([q["origen"]])
    ce = np.array(q["origen"])
    lado = lado or min(max(np.ptp(P[:, 0]), np.ptp(P[:, 1]), 30) + 10, 75)
    if q["poligonos"] and lado >= 75:
        import shapely
        g = max((shapely.Polygon(g[0], g[1:]).buffer(0) for g in q["poligonos"]), key=lambda g: g.area)
        z = g.representative_point()
        ce = np.array([z.x, z.y])
    elif q["poligonos"]:
        ce = (P.min(0) + P.max(0)) / 2
    x0, y0 = ce - lado / 2
    r = lado / n
    im = cv2.resize(V.trozo(x0, y0, x0 + lado, y0 + lado, max(r, .12)), (n, n), interpolation=cv2.INTER_AREA)
    im = cv2.convertScaleAbs(im, alpha=1.2, beta=5)
    a = im.copy()
    pt = lambda p: (int((p[0] - x0) / r), int((y0 + lado - p[1]) / r))
    for g in q["poligonos"]:
        cv2.polylines(a, [np.array([pt(p) for p in g[0]], np.int32)], True, (0, 0, 255), 1)
    ru = math.radians(q["rumbo"])
    u, nn, o = np.array([math.sin(ru), math.cos(ru)]), np.array([math.cos(ru), -math.sin(ru)]), np.array(q["origen"])
    m = int(lado / q["filas"]) + 2
    k0 = round(float((ce - o) @ nn) / q["filas"])
    for i in range(k0 - m, k0 + m + 1):
        if q["arboles"]:
            A = np.array(q["pasos"])
            t = int(lado / q["arboles"]) + 2
            b = o + A[1] * i * (1 if A[1] @ nn > 0 else -1)
            j0 = round(float((ce - b) @ A[0]) / float(A[0] @ A[0]))
            for j in range(j0 - t, j0 + t + 1):
                cv2.circle(a, pt(b + A[0] * j), 2, (0, 255, 255), -1)
        else:
            b = o + nn * q["filas"] * i
            b = b + u * float((ce - b) @ u)
            cv2.line(a, pt(b - u * lado), pt(b + u * lado), (0, 255, 255), 1)
    return np.hstack([im, a])


if __name__ == "__main__":
    L = lee(sys.argv[1])
    que = sys.argv[2]
    L = [q for q in L if que == "todas" or q["vale"] == (que == "si")]
    L.sort(key=(lambda q: -q["area"]) if que == "si" else (lambda q: -(q["en_fila"] - q["entre"]) * math.log(max(q["c1"], 2))))
    if len(sys.argv) > 6:
        L.sort(key=lambda q: eval(sys.argv[6], {"q": q}))
    a, b = int(sys.argv[3]), int(sys.argv[4])
    n, col, filas = 300, 3, []
    S = L[a:b]
    for i in range(0, len(S), col):
        fila = []
        for k in range(col):
            z = np.zeros((n + 34, 2 * n + 6, 3), np.uint8)
            if i + k < len(S):
                q = S[i + k]
                z[34:, 3:-3] = recorte(q, n)
                t1 = "%d %s %.2fha %s" % (a + i + k, q["ref"][-9:], q["area"] / 1e4, ("SI" if q["vale"] else "no") + " " + q.get("modo", ""))
                t2 = "%.1fx%s r%.0f c%.0f/%.0f f%.2f-%.2f v%.2f ll%.2f co%.1f a%.1f b%.1f" % (q["filas"], "%.1f" % q["arboles"] if q["arboles"] else "-", q["rumbo"], q["c1"], q["c2"], q["en_fila"], q["entre"], q["verde"], q["llena"], q["copa"], q["a"] or 0, q["b"] or 0)
                cv2.putText(z, t1, (4, 13), 0, .45, (255, 255, 255), 1)
                cv2.putText(z, t2, (4, 29), 0, .42, (120, 255, 255), 1)
            fila.append(z)
        filas.append(np.hstack(fila))
    cv2.imencode(".jpg", np.vstack(filas), [1, 84])[1].tofile(sys.argv[5])
    print(len(L), "en la lista;", len(S), "pintadas")
