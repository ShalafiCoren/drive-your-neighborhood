# -*- coding: utf-8 -*-
"""Dónde está de verdad la tapia de cada finca, medido en la foto desde el bordillo hacia dentro.

El Catastro acierta con las casas, pero en algunas manzanas la línea de parcela va 1 o 2 m por detrás (o por delante) de la tapia que hay.
La acera es lisa a lo largo de la calle; de la tapia para adentro hay de todo (patios, cocheras, plantas). El muro es donde se pasa de liso a
revuelto. Se busca de -3,5 a 3,2 m de la línea del Catastro, con programación dinámica a lo largo de la manzana.

Sale bajado\\limpio\\muros.json: [{a, b, n, muro, ancho, nota}] = por trozo de línea de parcela, a cuántos metros hacia la calle está la tapia
(negativo: más adentro), a cuántos el bordillo y cuánto se nota (diferencia de «revuelto»). Uso: python -I muros.py [x0 y0 x1 y1]"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import cv2
import numpy as np
from scipy.ndimage import uniform_filter1d
from shapely.geometry import LineString
from shapely.strtree import STRtree
from especies import INCLINA
from tiras import Foto
cv2.setNumThreads(4)

DS, DU = .25, .1
U = np.arange(-5.2, 8.01, DU)
W = np.arange(-3.5, 3.21, DU)
iu = lambda v: np.clip(np.round((np.asarray(v) - U[0]) / DU).astype(int), 0, len(U) - 1)


def inclina(x, y):
    t = c.tesela(x, y)
    v = INCLINA.get(t) or INCLINA.get(t[0]) or (0, 0)
    return v


def cadenas(L):
    r = []
    for q in L:
        if r and math.dist(r[-1][-1]["b"], q["a"]) < .6 and r[-1][-1]["n"][0] * q["n"][0] + r[-1][-1]["n"][1] * q["n"][1] > .97:
            r[-1].append(q)
        else:
            r.append([q])
    return r


SOMBRA = np.array([-.88, .47])


def camina(lab, k, N, luz):
    """Otra manera, para contrastar: desde el bordillo hacia dentro, con el color corriente (mediana de 10 m de calle), hasta que deja de ser acera.
    Un alcorque o un coche no llegan a la mitad de la mediana y no engañan. Si la sombra de la tapia cae en la acera, la tapia está al otro lado de la
    franja oscura. -> (sitio, cuánto cambia el color) por cada paso de calle."""
    n = min(len(lab) // 2 * 2 - 1, 41)
    v = np.lib.stride_tricks.sliding_window_view(np.pad(lab[::2], ((n // 4, n // 4), (0, 0), (0, 0)), mode="edge"), n // 4 * 2 + 1, axis=0)
    M = np.median(v, axis=-1)                                          # (pasos/2, U, 3)
    sale = np.full((len(lab), 2), np.nan)
    for i in range(len(lab)):
        m, sn, kk = M[min(i // 2, len(M) - 1)], float(N[i] @ SOMBRA), k[i]
        z = m[iu(kk - 1.25):iu(kk - .4) + 1]
        if len(z) < 4:
            continue
        c0 = np.median(z, axis=0)
        d = np.sqrt(((m[:, 0] - c0[0]) * .7) ** 2 + ((m[:, 1] - c0[1]) * 1.5) ** 2 + ((m[:, 2] - c0[2]) * 1.2) ** 2)
        malo = d > 7.5
        a = iu(kk - .4)
        while a > 3 and not malo[a - 2:a + 1].all():
            a -= 1
        if a <= 3:
            continue
        e = a
        fuerza = float(d[max(0, a - 6):a + 1].max())
        if sn > .15 and m[max(0, a - 4):a - 1, 0].min() < .8 * c0[0]:       # la sombra: hasta su otro borde, y no más de lo que da una tapia de 2,6 m
            b, tope = max(0, a - 4) + int(m[max(0, a - 4):a - 1, 0].argmin()), a - int(round((.6 * 2.6 * sn + .4) / DU))      # desde dentro de lo oscuro
            while b > max(tope, 1) and not (m[b, 0] > .85 * c0[0]):
                b -= 1
            if b <= max(tope, 1):                                      # más ancha que la sombra de una tapia: la da una casa o un árbol, y no se sabe
                continue
            e = b + 1
        sale[i] = U[e], fuerza
    return sale


def mide(foto, cad, H):
    P, N, de = [], [], []
    for k, q in enumerate(cad):
        a, b = np.array(q["a"]), np.array(q["b"])
        l = math.dist(a, b)
        for s in np.arange(DS / 2, l, DS):
            P.append(a + (b - a) * s / l), N.append(q["n"]), de.append(k)
    P, N, de = np.array(P), np.array(N, float), np.array(de)
    if len(P) < 24:
        return None
    im = foto.color(P[:, 0][:, None] + N[:, 0][:, None] * U[None], P[:, 1][:, None] + N[:, 1][:, None] * U[None])
    lab = cv2.cvtColor(cv2.GaussianBlur(im, (3, 3), 0).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    d = np.zeros(lab.shape[:2], np.float32)
    z = np.abs(lab[4:] - lab[:-4])
    d[2:-2] = np.minimum(z[..., 0] + .8 * z[..., 1] + .8 * z[..., 2], 26)
    d[:2], d[-2:] = d[2], d[-3]
    n = min(len(P) // 2 * 2 - 1, 41)                                   # 10 m de calle
    k = uniform_filter1d(np.array([cad[t]["ancho"] for t in de], float), min(n, 21), mode="nearest")
    filas = np.arange(len(P))
    # lo que tapa una sombra o una copa no dice nada: no cuenta. La luz de la calle se mira junto al bordillo
    luz = np.array([np.percentile(lab[i, iu(k[i] - .5):iu(k[i] + 1.6), 0], 60) for i in filas])
    luz = np.percentile(np.lib.stride_tricks.sliding_window_view(np.pad(luz, 40, mode="edge"), 81), 65, axis=-1)
    L_, a_ = lab[..., 0], lab[..., 1]
    ve = ((L_ > .60 * luz[:, None]) & ~((a_ < -3.5) & (L_ < .9 * luz[:, None]))).astype(np.float32)
    ve2 = ve.copy()
    ve2[2:-2] = np.minimum(ve[4:], ve[:-4])                            # las dos puntas de la diferencia, a la luz
    junta = lambda q: uniform_filter1d(q, n, axis=0, mode="nearest")
    vE, vM = junta(ve2), junta(ve)
    E = junta(d * ve2) / np.maximum(vE, .02)
    med = np.stack([junta(lab[..., q] * ve) for q in range(3)], -1) / np.maximum(vM, .02)[..., None]
    E, med = np.where(vE > .12, E, 0), np.where((vM > .12)[..., None], med, 0)
    cE = np.cumsum(np.pad(E * (vE > .12), ((0, 0), (1, 0))), axis=1)
    cv = np.cumsum(np.pad((vE > .12).astype(np.float32), ((0, 0), (1, 0))), axis=1)
    cM = np.cumsum(np.pad(med, ((0, 0), (1, 0), (0, 0))), axis=1)
    cm = np.cumsum(np.pad((vM > .12).astype(np.float32), ((0, 0), (1, 0))), axis=1)
    S = np.full((len(P), len(W)), -30., np.float32)
    T = np.zeros_like(S)
    for a, w in enumerate(W):
        j, i0, o0, o1 = iu(w), iu(w - 1.5), iu(w + .2), iu(k - .3)
        i1 = iu(w - .1)
        nd, nf = cv[:, i1] - cv[:, i0], cv[filas, o1] - cv[filas, o0]
        dentro = (cE[:, i1] - cE[:, i0]) / np.maximum(nd, 1)
        fuera = (cE[filas, o1] - cE[filas, o0]) / np.maximum(nf, 1)
        n1, n2 = cm[:, j + 4] - cm[:, j + 1], cm[:, j - 1] - cm[:, j - 4]
        paso = np.abs((cM[:, j + 4] - cM[:, j + 1]) / np.maximum(n1, 1)[:, None] - (cM[:, j - 1] - cM[:, j - 4]) / np.maximum(n2, 1)[:, None]) @ np.array([.6, 1, .8]) * ((n1 > 1) & (n2 > 1))
        fe = np.minimum(nd / 5, 1) * np.minimum(nf / 4, 1)              # con media acera a oscuras se fía a medias
        dentro, fuera = dentro * fe, fuera * fe
        T[:, a] = dentro - fuera
        S[:, a] = 1.3 * (dentro - fuera) + .3 * np.minimum(paso, 14) - .5 * abs(w) - 1.6 * np.maximum(k - w - 2.4, 0) - 8 * np.maximum(1.0 - (k - w), 0)
        S[k - w < .7, a] = -30
    D, atras = S[0].copy(), np.zeros(S.shape, np.int16)
    ar = np.arange(len(W))
    for s in range(1, len(P)):
        mejor, cual = D.copy(), ar.copy()
        for g, coste in ((1, 1.2), (-1, 1.2), (2, 2.6), (-2, 2.6)):
            q = np.full(len(W), -1e9)
            q[max(0, g):len(W) + min(0, g)] = D[max(0, -g):len(W) + min(0, -g)] - coste
            z = q > mejor
            mejor[z], cual[z] = q[z], (ar - g)[z]
        t = int(D.argmax())
        z = D[t] - 22 > mejor                                          # un salto: la casa de al lado va por otra línea
        mejor[z], cual[z] = D[t] - 22, t
        D, atras[s] = mejor + S[s], cual
    a = int(D.argmax())
    cam = np.zeros(len(P), int)
    for s in range(len(P) - 1, -1, -1):
        cam[s] = a
        a = atras[s, a]
    w, nota = W[cam].copy(), T[filas, cam].copy()
    # si entre la línea del Catastro y lo encontrado casi todo está a oscuras, no se sabe: se queda la línea
    cl = np.cumsum(np.pad(vM, ((0, 0), (1, 0))), axis=1)
    j0, j1 = iu(np.minimum(w, 0)), iu(np.maximum(w, 0))
    claro = (cl[filas, j1] - cl[filas, j0]) / np.maximum(j1 - j0, 1)
    oscuro = (np.abs(w) > .35) & (claro < np.where(N @ np.array([-.88, .47]) > .3, .65, .5))     # si la sombra de la tapia cae en la acera, más exigente
    w[oscuro], nota[oscuro] = 0, 0
    otra = camina(lab, k, N, luz)
    r = []
    for t, q in enumerate(cad):
        z = de == t
        if not z.any():
            continue
        v = float(np.median(w[z]))
        m = P[z].mean(0)
        l = inclina(*m)
        ln = l[0] * q["n"][0] + l[1] * q["n"][1]
        h = H(q, v)
        v -= max(ln, 0) * h                                            # lo alto sale corrido hacia la calle: se devuelve a su pie
        o, fz = otra[z, 0], otra[z, 1]
        hay = np.isfinite(o).mean() > .5
        o, fz = (round(float(np.nanmedian(o)) - max(ln, 0) * h, 2), round(float(np.nanmedian(fz)), 1)) if hay else (None, 0)
        r.append({"a": q["a"], "b": q["b"], "n": q["n"], "muro": round(v, 2), "ancho": q["ancho"], "nota": round(float(np.median(nota[z])), 1), "alto": h, "borde": o, "fuerza": fz})
    return r


if __name__ == "__main__":
    C = [float(v) for v in sys.argv[1:5]] or [-500, -1250, 1500, 500]
    L = [q for q in c.lee_json(os.path.join(c.BAJADO, "limpio", "bordes.json")) if q.get("ancho") and q.get("algo") and C[0] < q["a"][0] < C[2] and C[1] < q["a"][1] < C[3]]
    s, _ = K.lee()
    HL = c.lee_json(os.path.join(c.BAJADO, "limpio", "alturas.json"))
    casas = [(g, HL.get(p["id"], {}).get("alero") or .35 + 3 * p["plantas"]) for ref in s["partes"] for p in s["partes"][ref] if p["plantas"] > 0 for g in K.partes(p["g"])]
    arb = STRtree([g for g, _ in casas])

    def H(q, v):
        """Lo que hay en la línea: si es una casa pegada, su alto; si no, una tapia corriente."""
        l = LineString([q["a"], q["b"]])
        i = arb.query(l, predicate="dwithin", distance=1.0)
        i = [k for k in i if l.buffer(1.0, cap_style="flat").intersection(casas[k][0]).length > .8 * l.length]
        return round(float(max(casas[k][1] for k in i)), 1) if i else 1.5

    foto, sale = Foto(), []
    cads = cadenas(L)
    for k, cad in enumerate(cads):
        r = mide(foto, cad, H)
        if r:
            sale += r
        if k % 500 == 0:
            print(k, "de", len(cads), flush=True)
    c.guarda_json(os.path.join(c.BAJADO, "limpio", "muros%s.json" % ("" if len(sys.argv) < 5 else "_prueba")), sale)
    M, T = np.array([q["muro"] for q in sale]), np.array([q["nota"] for q in sale])
    print(len(sale), "trozos; muro", np.percentile(M, [5, 25, 50, 75, 95]).round(2), "nota", np.percentile(T, [5, 25, 50, 75, 95]).round(1))
