# -*- coding: utf-8 -*-
"""Las laminas de las hojas finas: mechones de pino carrasco (de lado y de punta), ramitas de cipres recortado y de olivo. Se dibujan aguja a aguja, sin fotos.
Cada lamina, LADO x LADO, con todas sus reducciones: rojo = lo clara que es, verde = madera, azul = lo de atras, alfa = cuanto tapa. Las reducciones son la media: con un corte al azar por punto, de lejos tapan lo mismo que de cerca.
    python -X utf8 -I mechones.py hoja.png      # para mirarlas"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw

LADO, FINO = 128, 8
# El orden es el que espera verde.wgsl. Las matas son para cuando una pieza se pinta mas grande porque de lejos quedan menos: la de 2 lleva cinco o seis mechones de su tamano de verdad, la de 4 lleva veinte. Con un solo mechon agrandado, a cuarenta metros parecian palas de chumbera.
CUANTAS = dict(pino=4, punta=2, mata2=3, mata2_punta=1, mata4=3, mata4_punta=1, cipres=2, cipres2=2, olivo=2, brote_seco=2, brote_verde=2, brote_redondo=2, brote_cardo=2, brote_redondo_alto=1, brote_cardo_alto=1)
UNO = LADO * FINO


def _vacia():
    im = Image.new("RGBA", (UNO, UNO), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)


def _pinta(lienzo, P, w0, w1, claro, madera=0.):
    """Un trazo de P (puntos, 2; en 0..1, y hacia arriba) que adelgaza de w0 a w1 (en puntos de la lamina)."""
    q = np.stack([P[:, 0], 1 - P[:, 1]], 1) * UNO; n = len(q); claro = np.broadcast_to(claro, (n,))
    for i in range(n - 1): lienzo[1].line([tuple(q[i]), tuple(q[i + 1])], fill=(int(np.clip(claro[i], 0, 1.2) / 1.2 * 255), int(madera * 255), 0, 255), width=max(1, int(round((w0 + (w1 - w0) * i / (n - 1)) * FINO))))


def _reduce(x, k):
    h, w = x.shape[:2]; return x.reshape(h // k, k, w // k, k, -1).mean((1, 3))


def _acaba(x):
    """De la lamina grande a sus reducciones. El color se guarda sin mezclar con lo vacio."""
    x = np.asarray(x[0], np.float32) / 255; m = _reduce(np.concatenate([x[..., :3] * x[..., 3:], x[..., 3:]], -1), FINO); s = []
    while True:
        c = m[..., :3] / np.maximum(m[..., 3:], 1e-3)
        if m.shape[0] > 4:                                                     # lo vacio coge el color de al lado
            f = m.copy()
            for _ in range(6): g = np.pad(f, ((1, 1), (1, 1), (0, 0)), "edge"); f = np.where(m[..., 3:] > .02, m, sum(g[a:a + f.shape[0], b:b + f.shape[1]] for a in range(3) for b in range(3)) / 9)
            c = f[..., :3] / np.maximum(f[..., 3:], 1e-3)
        s.append(np.round(np.clip(np.concatenate([c, m[..., 3:]], -1), 0, 1) * 255).astype(np.uint8))
        if m.shape[0] == 1: return s
        m = _reduce(m, 2)


def _agujas(rng, n=62):
    """Las agujas de un mechon, en cm: [(puntos (7, 3))]. El brote sube por +y desde el origen; x a un lado, z hacia quien mira. Pares de agujas de 6 a 10 cm a lo largo de 13."""
    S = []
    for i in range(n):
        k = rng.beta(1.25, 1.0); t = k * 13.5; fi = rng.uniform(0, 2 * math.pi); th = math.radians(np.clip(rng.normal(50 - 36 * k, 9), 4, 80)); L = rng.uniform(6.2, 10.2) * (1 - .10 * k)      # en pincel: abiertas abajo, casi rectas en la punta. Mas abiertas, el mechon de lejos era un ovalo
        for z in (-1, 1):                                                       # van de dos en dos
            f, h = fi + z * rng.uniform(.02, .12), th + z * rng.uniform(.01, .07); u = np.linspace(0, 1, 7); g = h - .30 * u * h; r = np.concatenate([[0], np.cumsum(np.sin(g[1:]))]) * L / 6; y = np.concatenate([[0], np.cumsum(np.cos(g[1:]))]) * L / 6 - .5 * u * u * math.sin(h)
            S.append(np.stack([r * math.cos(f), t + y, r * math.sin(f)], 1))
    return S


def _lamina(mechones, varas, alto, ancho, centro=False):
    """Pinta mechones [(agujas ya en su sitio, en cm; lo claro que es)] y varas [(puntos, grueso en cm)] en una lamina de ancho x alto cm. centro: el origen va en medio y no abajo."""
    x, e = _vacia(), LADO / alto; a = lambda P: np.stack([.5 + P[:, 0] / ancho, (P[:, 1] + (alto / 2 if centro else .4)) / alto], 1); T = [(P[-1, 2], P, c) for S, c in mechones for P in S]; T.sort(key=lambda q: q[0]); puesto = False
    for z, P, c in T:
        if z > 0 and not puesto: [_pinta(x, a(V), w * e, w * e * .5, .72, 1.) for V, w in varas]; puesto = True
        f = np.clip(.76 + .030 * np.clip(P[:, 2], -12, 12), .42, 1.08) * rng_claro(P) * c * np.linspace(.50, 1.16, len(P)); _pinta(x, a(P), max(.135 * e, .26), max(.075 * e, .13), f)      # finas de verdad (poco mas de un milimetro) y con la punta clara: mas gordas, el mechon se cerraba y parecia una hoja de roble
    return x


def rng_claro(P):
    """Cada aguja, un poco mas clara o mas oscura que la de al lado: siempre la misma, sale de donde esta."""
    return .88 + .24 * (abs(math.sin(P[-1, 0] * 12.9898 + P[-1, 1] * 78.233) * 43758.5453) % 1)


def _gira(S, giro, vuelca, donde):
    """Un mechon tumbado `giro` en el papel, `vuelca` hacia quien mira y llevado a `donde`."""
    c, s, C, Q = math.cos(giro), math.sin(giro), math.cos(vuelca), math.sin(vuelca); M = np.array([[c, s * C, -s * Q], [-s, c * C, -c * Q], [0, Q, C]]); return [P @ M.T + donde for P in S]


def mechon(rng):
    """De lado: la punta de una rama, de abajo arriba."""
    u = np.linspace(0, 1, 9); return _lamina([(_agujas(rng), 1.)], [(np.stack([.35 * np.sin(u * 3 + rng.uniform(0, 6)), -.8 + 14.2 * u, 0 * u], 1), .45)], 22., 17.)


def de_punta(rng):
    """Mirando el mechon por la punta: las agujas salen en redondo."""
    return _lamina([(_gira(_agujas(rng, 58), rng.uniform(0, 6), 1.45, [0, 0, -8]), .95)], [], 19., 19., True)


def mata(rng, k, m, punta=False):
    """k veces mas grande que un mechon, con m mechones de tamano natural en una ramilla: los de abajo y los de dentro, mas oscuros."""
    A, B = 22. * k, 17. * k; L, V = [], []; u = np.linspace(0, 1, 9)
    if punta: A = B = 19. * k
    eje = np.stack([.05 * A * np.sin(u * 2.6 + rng.uniform(0, 6)) * u, A * .62 * u - .5, 0 * u], 1); V.append((eje, .5 * k ** .5))
    for i in range(m):
        h = (i + rng.uniform(.2, .8)) / m; q = eje[0] + (eje[-1] - eje[0]) * h ** .9 if not punta else np.zeros(3); s = 1 if i % 2 else -1; giro = s * rng.uniform(.35, 1.15) * (1.12 - .85 * h) if not punta else i * 2.39996 + rng.normal(0, .3); vuelca = rng.normal(0, .65) if not punta else rng.uniform(.3, 1.35)
        largo = (A * rng.uniform(.10, .30) * (1.15 - .9 * h) if not punta else A * .42 * math.sqrt(h) * .8); d = np.array([math.sin(giro) * math.cos(vuelca), math.cos(giro) * math.cos(vuelca), math.sin(vuelca)]); b = q + d * largo; b[2] *= .6
        L.append((_gira(_agujas(rng, 46), giro * .75 if not punta else giro, vuelca, b), rng.uniform(.70, 1.16) * (.74 + .34 * h if not punta else .82 + .22 * math.sin(vuelca)))); V.append((q + (b - q) * u[:, None], .30 * k ** .5))
    x = _lamina(L, V, A, B, punta); return x


def ramita(rng, muchas=0):
    """Cipres recortado: una vara con ramillas planas a los dos lados, cada una con sus puntas de escamas. 9 cm de alto y otros tantos de ancho."""
    x = _vacia(); T = []

    def rama(p, d, L, w, nivel, c):
        q = [np.array(p, float)]; a = d
        for _ in range(6): a += rng.normal(0, .05); q.append(q[-1] + np.array([math.sin(a), math.cos(a)]) * L / 6)
        q = np.array(q); T.append((nivel, q, w, c))
        if nivel == 3: return
        for j in range([12, 9, 6][nivel]):
            t = (j + .6 + rng.uniform(-.2, .2)) / [12, 9, 6][nivel]; i = min(int(t * 6), 5); s = 1 if j % 2 else -1; rama(q[i] + (q[i + 1] - q[i]) * (t * 6 - i), a + s * rng.uniform(.55, .85), L * [.58, .46, .42][nivel] * (1.10 - .62 * t) * rng.uniform(.85, 1.1), w * .80, nivel + 1, c * rng.uniform(.86, 1.12))
    if not muchas: rama([.5, -.02], rng.normal(0, .05), .84, 3.6, 0, .92)
    for i in range(muchas):                                                     # una mata: ramitas de su tamano, unas delante de otras, las de abajo mas oscuras
        h = (i + rng.random()) / muchas; rama([.5 + (rng.random() - .5) * .62 * (1 - .3 * h), -.02 + .56 * h], rng.normal(0, .42), .44, 1.9, 0, .62 + .42 * h + rng.normal(0, .07)); [_pinta(x, q, w, w * .8, np.clip(c * (.78 + .09 * nivel) * np.linspace(.92, 1.10, len(q)), .4, 1.1), 0.) for nivel, q, w, c in sorted(T, key=lambda q: q[0])]; T.clear()
    for nivel, q, w, c in sorted(T, key=lambda q: q[0]): _pinta(x, q, w, w * .8, np.clip(c * (.78 + .09 * nivel) * np.linspace(.92, 1.10, len(q)), .4, 1.1), 0.)
    return x


def ramo_olivo(rng, n=13):
    """Olivo: hojas de lanza, de dos en dos, sobre una vara fina. 18 cm de alto, en 14 de ancho."""
    x, A, B, T = _vacia(), 18., 14., []
    for i in range(n):
        t = (i + rng.uniform(.2, .8)) / n * 14.5; fi = i * 1.57 + rng.normal(0, .35)
        for z in (0, math.pi):
            f = fi + z; th = math.radians(rng.normal(52 - 1.4 * t, 9)); L = rng.uniform(4.2, 6.2); u = np.linspace(0, 1, 9); r, y = L * math.sin(th) * u, L * math.cos(th) * u - .35 * u * u; T.append((math.sin(f), np.stack([.5 + r * math.cos(f) / B, (t + y + .3) / A], 1), abs(math.cos(f)) * .5 + .5, u))
    _pinta(x, np.stack([.5 + .012 * np.sin(np.linspace(0, 4, 9)), np.linspace(-.02, .84, 9)], 1), 1.6, .9, .75, .8)
    for z, P, ancha, u in sorted(T, key=lambda q: q[0]):
        c = np.clip(.80 + .16 * z, .5, 1.1) * rng.uniform(.86, 1.14); q = np.interp(np.linspace(0, 1, 25), u, P[:, 0]), np.interp(np.linspace(0, 1, 25), u, P[:, 1]); v = np.linspace(0, 1, 25); w = 7.6 * ancha * np.sin(math.pi * np.clip(v * .94 + .05, 0, 1)) ** .8
        for k in range(24): _pinta(x, np.stack([q[0][k:k + 2], q[1][k:k + 2]], 1), max(w[k], .6), max(w[k + 1], .5), c * (.9 + .2 * v[k]))
    return x


# ---------------------------------------------------------------- las hierbas de un palmo: junta del bordillo y pie de las tapias (especies.py, brote). Aqui la madera es lo seco y el azul la flor
def _chapa(x, P, claro, seco=0., flor=0.):
    """Una hoja plana: su contorno (0..1, y hacia arriba)."""
    x[1].polygon([(float(a) * UNO, float(1 - b) * UNO) for a, b in P], fill=(int(np.clip(claro, 0, 1.2) / 1.2 * 255), int(seco * 255), int(flor * 255), 255))


def _briznas(rng, x, A, B, n, largo, abre, cae, grueso, seco, espigas=0):
    """n briznas que salen juntas del suelo y se vencen hacia fuera, en una lamina de A de alto y B de ancho (cm). seco: que parte es paja. espigas: cuantas acaban en una."""
    T = []
    for i in range(n):
        fi = rng.uniform(0, 2 * math.pi); con = i < espigas; th = min(abs(rng.normal(0, abre * (.6 if con else 1))), 1.35); L = rng.uniform(*largo) * (1.12 if con else 1 - .22 * th); u = np.linspace(0, 1, 13); g = th + cae * rng.uniform(.2, 1.) * u ** 1.6 * (.5 if con else 1)
        r, y = np.concatenate([[0], np.cumsum(np.sin(g[1:]))]) * L / 12 + rng.uniform(0, .7), np.concatenate([[0], np.cumsum(np.cos(g[1:]))]) * L / 12; T.append((r[-1] * math.sin(fi), np.stack([.5 + r * math.cos(fi) / B, (y + .15) / A], 1), rng.random() < seco, con, rng.uniform(.80, 1.16)))
    e = LADO / A
    for z, P, s, con, c in sorted(T, key=lambda q: q[0]):
        f = np.clip(.82 + .035 * z, .55, 1.05) * c * np.linspace(.42, 1.14, len(P)) ** .8; _pinta(x, P, grueso * e * (.6 if con else 1), grueso * e * .22, f, 1. if s else 0.)
        if con:                                                                # la espiga: raspas cortas a los dos lados de lo ultimo de la cana
            d = P[-1] - P[-4]; d = d / max(np.linalg.norm(d), 1e-6)
            for k in range(9):
                q = P[-1] - d * (k / 9) * 2.3 / A; m = 1 if k % 2 else -1; v = np.array([d[0] * .96 - d[1] * .24 * m, d[1] * .96 + d[0] * .24 * m]) * np.array([A / B, 1]); _pinta(x, np.stack([q, q + v * rng.uniform(.8, 1.7) / A]), .10 * e, .03 * e, rng.uniform(.85, 1.12) * c, 1. if s else 0.)
    return x


def brote_seco(rng):
    """Graminea seca, 17 cm de alto y otros tantos de ancho."""
    return _briznas(rng, _vacia(), 17., 17., 130, (5., 13.5), .50, .85, .19, 0., 17)


def brote_verde(rng):
    """Graminea verde a medio secar, 13 x 16 cm."""
    return _briznas(rng, _vacia(), 13., 16., 120, (4., 11.), .60, 1.0, .25, .38, 0)


def _hoja_redonda(rng, x, cx, cy, R, A, B, claro, seco, gira=None, plana=.55):
    """Hoja redonda con su muesca y un nervio claro, tumbada (plana = lo que se ve de canto)."""
    g = rng.uniform(0, 2 * math.pi) if gira is None else gira; a = np.linspace(.35, 2 * math.pi - .35, 22); r = R * (1 + .06 * np.sin(a * 5 + g)); X, Y = r * np.cos(a), r * np.sin(a); X, Y = np.r_[-.15 * R, X], np.r_[0, Y]; c, s = math.cos(g), math.sin(g)
    P = np.stack([cx + (X * c - Y * s) / B, cy + (X * s + Y * c) * plana / A], 1); _chapa(x, P, claro, seco)
    for k in (-.9, 0, .9): _pinta(x, np.array([[cx, cy], [cx + math.cos(g + math.pi + k) * R * .8 / B, cy + math.sin(g + math.pi + k) * R * .8 * plana / A]]), .07 * LADO / A, .03 * LADO / A, claro * 1.13, seco)


def brote_redondo(rng):
    """Malva o verdolaga: hojas redondas de centimetro y medio en rabos cortos, a ras de suelo. 8 cm de alto y 18 de ancho."""
    x, A, B, T = _vacia(), 8., 18., []
    for i in range(92):
        fi = rng.uniform(0, 2 * math.pi); r = 7.8 * rng.random() ** .60; h = (1 - (r / 8.8) ** 2) * rng.uniform(.6, 6.6) + .45; T.append((r * math.sin(fi), .5 + r * math.cos(fi) / B, h / A))
    for z, cx, cy in sorted(T): _pinta(x, np.array([[.5 + (cx - .5) * .12, .0], [.5 + (cx - .5) * .55, cy * .42], [cx, cy]]), .07 * LADO / A, .05 * LADO / A, .50, .35)
    for z, cx, cy in sorted(T): _hoja_redonda(rng, x, cx, cy, rng.uniform(.62, 1.05), A, B, np.clip(.62 + .042 * z + .40 * cy, .42, 1.12) * rng.uniform(.88, 1.12), float(rng.random() < .07))
    return x


def brote_redondo_alto(rng):
    """La misma, desde arriba: 18 x 18 cm."""
    x, A, T = _vacia(), 18., []
    for i in range(120): fi = rng.uniform(0, 2 * math.pi); r = 8. * rng.random() ** .55 * (.80 + .20 * math.sin(3 * fi + 1)); T.append((8 - r + rng.normal(0, 1.2), .5 + r * math.cos(fi) / A, .5 + r * math.sin(fi) / A))
    for z, cx, cy in sorted(T): _hoja_redonda(rng, x, cx, cy, rng.uniform(.62, 1.05), A, A, np.clip(.62 + .055 * z, .42, 1.12) * rng.uniform(.88, 1.12), float(rng.random() < .07), plana=.95)
    return x


def _hoja_dentada(x, p0, p1, cae, ancho, A, B, claro, seco, n=20):
    """Hoja de cardo: larga, con dientes, un nervio claro en medio. p0 -> p1 en cm; cae = lo que se vence la punta."""
    u = np.linspace(0, 1, n); C = p0 + (p1 - p0) * u[:, None] - np.stack([0 * u, cae * u * u], 1); d = np.gradient(C, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); s = np.stack([-d[:, 1], d[:, 0]], 1); w = ancho * np.sin(math.pi * np.clip(u * .90 + .06, 0, 1)) ** .7 * np.where(np.arange(n) % 2, 1.22, .42) * (.86 + .28 * np.abs(np.sin(np.arange(n) * 2.3 + p1[0])))
    a = np.array([1 / B, 1 / A]); P = np.concatenate([C + s * w[:, None], (C - s * w[:, None])[::-1]]) * a + np.array([.5, 0]); _chapa(x, P, claro, seco); _pinta(x, C * a + np.array([.5, 0]), .20 * LADO / A, .06 * LADO / A, claro * 1.22, seco)


def brote_cardo(rng):
    """Cerraja o cardo pequeno: hojas dentadas que salen de abajo y se vencen, y una cana con una flor. 13 cm de alto y 20 de ancho."""
    x, A, B, T = _vacia(), 13., 20., []
    for i in range(17): fi = i * 2.39996 + rng.normal(0, .3); L = rng.uniform(6.5, 9.6); th = rng.uniform(.62, 1.32); T.append((math.sin(fi), L * math.sin(th) * math.cos(fi), L * math.cos(th) + .5, rng.uniform(.4, 2.2) * math.sin(th)))
    T.sort(); medio = len(T) // 2
    for k, (z, X, Y, cae) in enumerate(T):
        if k == medio:
            for q in range(2):
                q0 = np.array([.5, .02]); q1 = np.array([.5 + rng.uniform(-.10, .10), rng.uniform(.72, .93)]); _pinta(x, np.stack([q0, (q0 + q1) / 2 + [rng.uniform(-.02, .02), 0], q1]), .30 * LADO / A, .18 * LADO / A, .84, .1); a = np.linspace(0, 2 * math.pi, 15); _chapa(x, np.stack([q1[0] + .62 * np.cos(a) / B, q1[1] + .55 * np.sin(a) / A], 1), 1.0, 0., float(q == 0))
        _hoja_dentada(x, np.array([0., .3]), np.array([X, Y]), cae, rng.uniform(.75, 1.15), A, B, np.clip(.78 + .20 * z, .5, 1.05) * rng.uniform(.9, 1.1), float(rng.random() < .10))
    return x


def brote_cardo_alto(rng):
    """El cardo desde arriba: una roseta de 19 cm."""
    x, A = _vacia(), 19.
    for i in range(20): fi = i * 2.39996 + rng.normal(0, .2); L = 9.2 - .19 * i * rng.uniform(.8, 1.2); _hoja_dentada(x, np.array([0., A / 2]), np.array([L * math.cos(fi), A / 2 + L * math.sin(fi)]), 0., rng.uniform(.8, 1.2), A, A, np.clip(.66 + .021 * i, .5, 1.1) * rng.uniform(.92, 1.08), float(rng.random() < .10))
    return x


def hace():
    """(todas las reducciones seguidas, de la grande a la de un punto: por reduccion, las ocho laminas)."""
    rng = np.random.default_rng(7); H = dict(pino=mechon, punta=de_punta, mata2=lambda r: mata(r, 2, 6), mata2_punta=lambda r: mata(r, 2, 6, True), mata4=lambda r: mata(r, 4, 23), mata4_punta=lambda r: mata(r, 4, 23, True), cipres=ramita, cipres2=lambda r: ramita(r, 9), olivo=ramo_olivo,
        brote_seco=brote_seco, brote_verde=brote_verde, brote_redondo=brote_redondo, brote_cardo=brote_cardo, brote_redondo_alto=brote_redondo_alto, brote_cardo_alto=brote_cardo_alto)
    L = [_acaba(H[k](rng)) for k, n in CUANTAS.items() for _ in range(n)]
    return np.concatenate([np.stack([q[k] for q in L]).ravel() for k in range(len(L[0]))]), dict(lado=LADO, laminas=len(L), **CUANTAS, tapa=[round(float(q[-1][0, 0, 3]) / 255, 3) for q in L]), L


if __name__ == "__main__":
    t, m, L = hace(); print(t.shape, m); v = []
    for q in L:
        im = []
        for k in (0, 2):
            a = q[k].astype(float) / 255; c = a[..., :1] * 1.2 * np.array([.42, .60, .34]) * (1 - a[..., 1:2]) + a[..., 1:2] * np.array([.42, .33, .26])
            im.append(np.asarray(Image.fromarray((255 * (c * a[..., 3:] + np.array([.50, .70, .88]) * (1 - a[..., 3:]))).clip(0, 255).astype(np.uint8)).resize((384, 384), Image.NEAREST)))
        v.append(np.concatenate(im, 0))
    Image.fromarray(np.concatenate(v, 1)).save(sys.argv[1])
