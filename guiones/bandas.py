# -*- coding: utf-8 -*-
"""Por dónde va de verdad cada calle en la foto: la franja del color del firme alrededor del eje de OSM, aunque el eje esté corrido.

Sirve donde no hay parcelas que digan el borde: caminos, calles de dentro de las urbanizaciones, calles con un solar a un lado.
Por cada vía, cada metro, se busca la franja [d, i] (derecha, izquierda) con más píxeles del color del firme dentro y menos fuera; avanza suave.
Sale `bajado\\limpio\\bandas.json`: {id_osm: {"s":[…], "i":[…], "d":[…], "fia":[…]}}. Uso: python -I bandas.py x0 y0 x1 y1
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
from tiras import Foto
import numpy as np
import cv2
cv2.setNumThreads(4)
from scipy.ndimage import uniform_filter1d
from shapely.geometry import LineString, Point, box

DT, T = 0.15, 10.5
ts = np.arange(-T, T + 1e-9, DT)
C = np.arange(-4.5, 4.51, .3)
H = np.arange(1.2, 5.71, .15)
MOV = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]


def puntos(l, paso=1.0):
    n = max(3, int(l.length / paso) + 1)
    S = np.linspace(0, l.length, n)
    P = np.array([l.interpolate(q).coords[0] for q in S])
    A = np.array([l.interpolate(max(0, q - 3)).coords[0] for q in S])
    B = np.array([l.interpolate(min(l.length, q + 3)).coords[0] for q in S])
    d = B - A
    d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]
    return S, P, np.stack([-d[:, 1], d[:, 0]], 1)


def centro(pub, S, P, N):
    """El medio de la calle, de parcela a parcela, visto desde el eje de OSM (que a veces va pegado a un lado)."""
    from scipy.ndimage import median_filter
    a, _ = pub.tira(P, N, 14)
    b, _ = pub.tira(P, -N, 14)
    hay = np.isfinite(a) & np.isfinite(b) & (a + b > 5) & (a + b < 17)
    m = np.where(hay, (np.where(hay, a, 0) - np.where(hay, b, 0)) / 2, 0)
    if hay.sum() < 6:
        return np.zeros(len(S))
    x = np.arange(len(S))
    return np.clip(median_filter(np.interp(x, x[hay], m[hay]), min(15, len(S)), mode="nearest"), -4, 4)


def banda(foto, l, medio, pub=None):
    S, P, N = puntos(l)
    m0 = centro(pub, S, P, N) if pub is not None else np.zeros(len(S))
    X = P[:, 0][:, None] + N[:, 0][:, None] * ts[None]
    Y = P[:, 1][:, None] + N[:, 1][:, None] * ts[None]
    lab = cv2.cvtColor(foto.color(X, Y).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    n = max(3, min(len(S), 9) // 2 * 2 + 1)
    pad = np.pad(lab, ((n // 2, n // 2), (0, 0), (0, 0)), mode="edge")
    med = np.median(np.lib.stride_tricks.sliding_window_view(pad, n, axis=0), axis=-1)
    ci, hi = np.meshgrid(np.arange(len(C)), np.arange(len(H)), indexing="ij")
    alto = np.clip(np.round((C[ci] + H[hi] + T) / DT).astype(int), 0, len(ts))
    bajo = np.clip(np.round((C[ci] - H[hi] + T) / DT).astype(int), 0, len(ts))
    nota = -np.abs(C[ci][None] - m0[:, None, None]) * .3 - np.abs(H[hi] - medio)[None] * .35
    for vuelta in range(2):
        # el color del firme cambia a lo largo de la calle: referencia por tramos de unos 40 m
        ref = np.zeros((len(S), 3), np.float32)
        for a in range(0, len(S), 20):
            q = slice(max(0, a - 10), a + 30)
            j = np.round((m0 + T) / DT).astype(int)
            px = np.concatenate([med[s, max(0, j[s] - 7):j[s] + 8] for s in range(*q.indices(len(S)))]) if vuelta == 0 else np.concatenate([med[s, max(0, lo[s] + 3):max(lo[s] + 5, up[s] - 3)] for s in range(*q.indices(len(S)))])
            ref[a:a + 20] = np.median(px, axis=0)
        d = (med - ref[:, None]) * np.array([.75, 1.6, 1.3])
        sim = np.exp(-(d ** 2).sum(-1) / 42)
        cs = np.cumsum(np.pad((sim - .5) * DT, ((0, 0), (1, 0))), axis=1)
        E = cs[:, alto] - cs[:, bajo] + nota
        D = E[0].copy()
        atras = np.zeros((len(S),) + D.shape, np.int8)
        for s in range(1, len(S)):
            mejor = np.full(D.shape, -1e9, np.float32)
            for m, (da, db) in enumerate(MOV):
                q = np.full(D.shape, -1e9, np.float32)
                a0, a1, b0, b1 = max(0, da), D.shape[0] + min(0, da), max(0, db), D.shape[1] + min(0, db)
                q[a0:a1, b0:b1] = D[a0 - da:a1 - da, b0 - db:b1 - db] - (.5 if m else 0)
                z = q > mejor
                mejor[z] = q[z]
                atras[s][z] = m
            D = mejor + E[s]
        a, b = np.unravel_index(D.argmax(), D.shape)
        cam = np.zeros((len(S), 2), int)
        for s in range(len(S) - 1, -1, -1):
            cam[s] = a, b
            da, db = MOV[atras[s, a, b]]
            a, b = a - da, b - db
        lo, up = bajo[cam[:, 0], cam[:, 1]], alto[cam[:, 0], cam[:, 1]]
    k = int(1.5 / DT)
    f = [sim[s, lo[s]:up[s]].mean() - .5 * (sim[s, max(0, lo[s] - k - 1):max(1, lo[s] - 1)].mean() + sim[s, min(len(ts) - 1, up[s] + 1):up[s] + k + 1].mean() if up[s] + 1 < len(ts) else .5) for s in range(len(S))]
    cc, hh = uniform_filter1d(C[cam[:, 0]], min(9, len(S))), uniform_filter1d(H[cam[:, 1]], min(9, len(S)))
    return S, cc + hh, cc - hh, np.clip(uniform_filter1d(np.array(f), min(11, len(S))) * 1.6, 0, 1)


if __name__ == "__main__":
    x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]
    caja = box(x0, y0, x1, y1)
    s, o = K.lee()
    foto = Foto()
    f = os.path.join(c.BAJADO, "limpio", "bandas.json")
    r = c.lee_json(f) if os.path.exists(f) and "--sigue" in sys.argv else {}
    vias = [(v, g) for v, g in K.vias_coche(o, caja) if str(v["id"]) not in r]
    pub = K.suelo_publico(s, K.vias_coche(o, caja.buffer(300)), caja.buffer(300))
    pub = K.Rayos([pub])
    for k, (v, g) in enumerate(vias):
        S, i, d, fia = banda(foto, g, K.ANCHO[v["tags"]["highway"]] / 2, pub if v["tags"]["highway"] not in ("track", "service") else None)
        r[str(v["id"])] = {"s": [round(float(q), 1) for q in S], "i": [round(float(q), 2) for q in i], "d": [round(float(q), 2) for q in d], "fia": [round(float(q), 2) for q in fia]}
        if k % 100 == 0:
            print(k, "de", len(vias), flush=True)
            c.guarda_json(f, r)
    c.guarda_json(f, r)
    print(len(r), "vías; fía media", round(float(np.mean([np.mean(q["fia"]) for q in r.values()])), 2))
