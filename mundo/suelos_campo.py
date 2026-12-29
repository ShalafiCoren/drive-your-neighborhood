# -*- coding: utf-8 -*-
"""Dos suelos de campo para haz_materiales.py: la pinocha de debajo de los pinos y la tierra seca de los solares. Cada uno se repite sin costura.
Devuelven lo mismo que las demas capas: metros, color, altura en metros y cuanto lo tine el color del vertice (aqui, 0: traen el suyo)."""
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

N = 1024


def _lineas(m, l, doble=2):
    """Dibuja palitos (x, y, rumbo, largo, ancho, curva, tono 0..1, orden 0..1) que dan la vuelta por los bordes -> tono, orden y cuanto cubre."""
    n = N * doble
    T, O = Image.new("L", (n, n), 0), Image.new("L", (n, n), 0)
    a, b, e = ImageDraw.Draw(T), ImageDraw.Draw(O), n / m
    for x, y, r, w, g, c, t, o in l:
        s = np.linspace(-.5, .5, 5)
        k = r + c * s
        px = x * e + np.cumsum(np.cos(k)) * w / 5 * e
        py = y * e + np.cumsum(np.sin(k)) * w / 5 * e
        px, py = px - px.mean() + x * e, py - py.mean() + y * e
        for i in (-n, 0, n) if px.min() < 0 or px.max() >= n else (0,):
            for j in (-n, 0, n) if py.min() < 0 or py.max() >= n else (0,):
                q = list(zip((px + i).tolist(), (py + j).tolist()))
                a.line(q, fill=int(1 + 254 * t), width=max(1, round(g * e)))
                b.line(q, fill=int(40 + 215 * o), width=max(1, round(g * e)))
    f = lambda I: np.asarray(I.resize((N, N), Image.BOX), "f4") / 255
    c = np.asarray(Image.fromarray(((np.asarray(O) > 0) * 255).astype("u1")).resize((N, N), Image.BOX), "f4") / 255
    return f(T) / np.maximum(c, .02), f(O) / np.maximum(c, .02), c


def _rampa(t, *colores):
    """Tono 0..1 -> color, por los colores dados ('rrggbb', como se ven) en lineal."""
    C = (np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in colores]) / 255.) ** 2.2
    k = np.clip(t, 0, 1) * (len(C) - 1)
    i = np.minimum(k.astype(int), len(C) - 2)
    return (C[i] + (C[i + 1] - C[i]) * (k - i)[..., None]).astype("f4")


def _piedras(R, m, n, a, b):
    """Piedrecitas redondas: altura y numero de cada una."""
    H, I = np.zeros((N, N), "f4"), np.zeros((N, N), "f4")
    e = N / m
    for k in range(n):
        x, y, r, q, g = R.random() * N, R.random() * N, (a + (b - a) * R.random() ** 3) * e / 2, R.uniform(.6, 1), R.uniform(0, math.pi)
        w = int(r * 1.3) + 2
        i, j = np.arange(int(y) - w, int(y) + w + 1), np.arange(int(x) - w, int(x) + w + 1)
        u, v = (j - x)[None, :] * math.cos(g) + (i - y)[:, None] * math.sin(g), -(j - x)[None, :] * math.sin(g) + (i - y)[:, None] * math.cos(g)
        d = (u / r) ** 2 + (v / (r * q)) ** 2
        h = np.sqrt(np.clip(1 - d, 0, 1)) * r / e * .55
        s = np.ix_(i % N, j % N)
        I[s] = np.where(h > H[s], R.random(), I[s])
        H[s] = np.maximum(H[s], h)
    return H, I


def pinocha(ruido, suave):
    """Agujas de pino secas, de 6 a 11 cm y a pares, sobre tierra parda. 2 m."""
    m, R, l = 2., np.random.default_rng(81), []
    n = 8200
    for k in range(n):
        x, y, r, w, o = R.random() * m, R.random() * m, R.random() * 2 * math.pi, R.uniform(.055, .11), k / n
        t = float(np.clip(R.normal(.30 + .38 * o, .17), 0, 1))
        for v in (R.uniform(.05, .22), -R.uniform(.05, .22)):              # las dos salen del mismo punto
            l.append((x + math.cos(r + v) * w / 2, y + math.sin(r + v) * w / 2, r + v, w, .0011, R.normal(0, .35), t, o))
    for k in range(26):                                                  # palitos y trozos de corteza
        l.insert(int(R.integers(len(l) // 3, len(l))), (R.random() * m, R.random() * m, R.random() * 6.28, R.uniform(.03, .13), R.uniform(.002, .0045), R.normal(0, .5), R.uniform(0, .25), .8))
    t, o, c = _lineas(m, l)
    tierra = _rampa(.5 + .13 * ruido(N, 16, 6, .66, 82), "5d4836", "8a6f54", "a98e70")
    aguja = _rampa(t, "4a3526", "7d5a3d", "a67c55", "bd9a70", "b3a184")
    k = np.clip(c * 1.25, 0, 1)[..., None]
    hondo = np.clip(.42 + .72 * o, 0, 1)[..., None]                      # las de abajo, a la sombra de las de encima
    return m, tierra * (1 - k) * .75 + aguja * k * hondo, (.0010 + .0062 * o) * c + ruido(N, 40, 4, .6, 83) * .0010, np.zeros((N, N))


def solar(ruido, suave):
    """Tierra clara y seca, con chinas, polvo y briznas de paja. 3 m."""
    m, R = 3., np.random.default_rng(91)
    H, I = _piedras(R, m, 1500, .006, .038)
    base = _rampa(.5 + .12 * ruido(N, 12, 6, .66, 92), "8f7a5e", "b39c7b", "cdb999")
    hay = suave(.0004, .0016, H)[..., None]
    piedra = _rampa(I, "8d8375", "b5a994", "c9c0ae", "a5947c")
    l = [(R.random() * m, R.random() * m, R.random() * 6.28, R.uniform(.02, .10), .0011, R.normal(0, .6), float(np.clip(R.normal(.6, .22), 0, 1)), .7) for _ in range(620)]
    t, _, c = _lineas(m, l)
    paja = _rampa(t, "7a6748", "b09a6c", "d3c194")
    c = np.clip(c * 1.1, 0, 1)[..., None]
    a = base * (1 - hay) + piedra * hay
    return m, a * (1 - c) + paja * c, H + ruido(N, 18, 6, .62, 93) * .0022 + c[..., 0] * .0012, np.zeros((N, N))
