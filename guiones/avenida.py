# -*- coding: utf-8 -*-
"""Estira la avenida del centro: una tira larga con su sur abajo, para leer a ojo ficus, farolas, pintura y semáforos.
s = metros a lo largo desde el oeste; t = metros a la izquierda del sentido oeste-este (norte positivo).
Uso: python -I avenida.py salida.jpg s0 s1 [t0 t1 px_por_metro contraste]        y como módulo: eje(), a_xy(s, t), a_st(x, y)"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import numpy as np
import cv2
cv2.setNumThreads(4)
from shapely.geometry import LineString, Point

# línea central pintada, leída en la foto (se afina abajo con la propia pintura)
CENTRO = [(-154, -26), (-99, -60.5), (-57, -90), (-28, -109.8), (0, -128.2), (30, -145.4), (60, -161.9), (100, -183.4), (140, -204.2), (180, -225.4), (220, -246.8), (250, -262.9), (266, -271.8), (277, -279.3), (286, -288), (293, -298),
          (299, -310), (305, -322.6), (315, -345), (325, -367), (334, -387), (341, -401.5), (350, -416.5), (362, -430.5), (378, -443.6), (400, -457.4), (425, -472.6), (455, -492), (480, -509)]


def suave(l, r=6):
    n = int(l.length / .5)
    S = np.linspace(0, l.length, n + 1)
    P = np.array([l.interpolate(q).coords[0] for q in S])
    k = int(r / .5)
    e = np.pad(P, ((k, k), (0, 0)), mode="reflect", reflect_type="odd")
    w = np.hanning(2 * k + 3)[1:-1]
    w /= w.sum()
    return np.stack([np.convolve(e[:, q], w, "valid") for q in (0, 1)], 1)


P_ = suave(LineString(CENTRO))
S_ = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P_, axis=0).T))])
D_ = np.gradient(P_, axis=0)
D_ /= np.hypot(*D_.T)[:, None]
L_ = LineString(P_)


def a_xy(s, t):
    s, t = np.asarray(s, float), np.asarray(t, float)
    x, y = np.interp(s, S_, P_[:, 0]), np.interp(s, S_, P_[:, 1])
    dx, dy = np.interp(s, S_, D_[:, 0]), np.interp(s, S_, D_[:, 1])
    return x - dy * t, y + dx * t


_campo = None


def al_mapa(x, y):
    """De la foto tal cual al marco del mapa (el del Catastro)."""
    global _campo
    if _campo is None:
        from encaje import Campo
        _campo = Campo()
    return _campo.inv(x, y)


def a_mapa(s, t):
    return al_mapa(*a_xy(s, t))


def a_st(x, y):
    p = Point(x, y)
    s = L_.project(p)
    q = L_.interpolate(s)
    dx, dy = np.interp(s, S_, D_[:, 0]), np.interp(s, S_, D_[:, 1])
    return s, -(x - q.x) * dy + (y - q.y) * dx


def rumbo(s):
    return math.degrees(math.atan2(np.interp(s, S_, D_[:, 0]), np.interp(s, S_, D_[:, 1]))) % 360


if __name__ == "__main__":
    from tiras import Foto
    s0, s1 = float(sys.argv[2]), float(sys.argv[3])
    t0, t1, k = ([float(v) for v in sys.argv[4:7]] + [-14, 14, 16][len(sys.argv[4:7]):])
    con = float(sys.argv[7]) if len(sys.argv) > 7 else 2.0
    f = Foto(encajada=False)                                # aquí se lee en la foto tal cual; a_mapa() lleva lo leído al mapa
    filas = []
    fila = 1700 / k
    a = s0
    while a < s1 - .01:
        b = min(a + fila, s1)
        S = np.arange(a, b, 1 / k)[:1700]
        T = np.arange(t1, t0, -1 / k)
        X, Y = a_xy(np.repeat(S[None], len(T), 0), np.repeat(T[:, None], len(S), 1))
        im = f.color(X, Y)
        lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB)
        if con:
            lab[..., 0] = cv2.createCLAHE(con, (6, 6)).apply(lab[..., 0])
        im = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        for g in range(math.ceil(a / 5) * 5, int(b) + 1, 5):
            q = int((g - a) * k)
            cv2.line(im, (q, 0), (q, 8 if g % 10 else 16), (0, 255, 255), 1)
            cv2.line(im, (q, im.shape[0] - (8 if g % 10 else 16)), (q, im.shape[0]), (0, 255, 255), 1)
            if g % 10 == 0:
                cv2.putText(im, str(g), (q + 2, 14), 0, .45, (0, 0, 0), 3, cv2.LINE_AA)
                cv2.putText(im, str(g), (q + 2, 14), 0, .45, (0, 255, 255), 1, cv2.LINE_AA)
        for g in range(math.ceil(t0), int(t1) + 1):
            q = int((t1 - g) * k)
            cv2.line(im, (0, q), (5 if g % 5 else 12, q), (255, 255, 0), 1)
            if g % 5 == 0:
                cv2.putText(im, str(g), (14, q + 4), 0, .42, (0, 0, 0), 3, cv2.LINE_AA)
                cv2.putText(im, str(g), (14, q + 4), 0, .42, (255, 255, 0), 1, cv2.LINE_AA)
        if im.shape[1] < 1700:
            im = np.hstack([im, np.zeros((im.shape[0], 1700 - im.shape[1], 3), np.uint8)])
        filas += [im, np.zeros((6, 1700, 3), np.uint8)]
        a = b
    cv2.imencode(".jpg", np.vstack(filas), [1, 92])[1].tofile(sys.argv[1])
    print("largo", round(S_[-1], 1))
