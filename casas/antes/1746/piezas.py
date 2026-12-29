# -*- coding: utf-8 -*-
"""Las piezas comunes del barrio: materiales, mallas, colores y las formas con las que se arma todo (prismas, panos calados, toldos, antenas…). Las usan casas.py, tapias.py, playa.py, moldes.py y haz_teselas.py.

Vertice de 32 bytes: sitio f32x3 (metros del mapa) | normal oct snorm16x2 | uv f32x2 (metros) | color unorm8x4 (sRGB, y sombra propia) | material u8x4 (material, semilla, marcas, libre).
"""
import hashlib
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
import shapely.ops  # noqa: E402

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), _JUEGO + "/pipeline/lib"]
import pack  # noqa: E402
import vistos  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS, SALE = os.environ.get("BARRIO_DATOS") or os.path.join(os.path.dirname(AQUI), "datos"), os.environ.get("BARRIO_SALE") or os.path.join(AQUI, "teselas")

L, BORDILLO = 250., .14
ENLUCIDO, LISO, CRISTAL, TEJA, AZOTEA, PERSIANA, MADERA, HIERRO, HORMIGON, LADRILLO, PIEDRA, HOJA, TELA, MAMPUESTO, LAJA, BLOQUE, LETRERO, APLACADO, VISTO, TABLAS = range(20)
PAJA = 29
GRAVA = ("3477605", "3477601")
REJA, CELOSIA, BALAUSTRE, MALLA, CANIZO, LAMAS, CHAPA, CHAPA_REJA, ADORNO = range(20, 29)                  # planos con dibujo calado (clase `calado`)
OBRA = {"liso": ENLUCIDO, "rugoso": ENLUCIDO, "monocapa": ENLUCIDO, "bloque": BLOQUE, "laja": LAJA, "mamposteria": MAMPUESTO, "piedra": MAMPUESTO, "ladrillo": LADRILLO, "azulejo": APLACADO, "aplacado": APLACADO, "piedra_irregular": MAMPUESTO, "lajas": LAJA}


NUMERO = {n: i for i, (n, _) in enumerate(vistos.VISTOS)}
DIBUJOS = {"puntas": 1, "doble": 4, "ondas": 5, "rombos": 6}              # rejas (barrotes() en barrio.wgsl)


def de_obra(ba):
    """Material y dibujo de un acabado: manda lo visto en la foto («aplacado» es liso con juntas; «bloque», rugoso)."""
    m = ba.get("material") or {"rugoso": "tirolesa_gruesa", "losa": "losa_lisa"}.get(ba.get("acabado"))
    if m in NUMERO:                                                       # medido en la foto: piedra, losa o azulejo con su tamano y sus tonos
        return VISTO, NUMERO[m]
    k = ba.get("visto") if ba.get("visto") in OBRA else ba.get("acabado", "liso")
    return OBRA.get(k, ENLUCIDO), int(k == "azulejo")
CALZADA, ACERA, RESTO, TIERRA, PINTURA, PARCHE, ARENA = range(7)                         # materiales del suelo
PAREDES = ["#f4f0e7", "#f1ead9", "#ebdfc8", "#f6f4ef", "#ead3b2", "#e3e5e3", "#efdcbc", "#f2e6d8", "#e8d9c4", "#f5efe0", "#dfcbb0", "#e9c9a4"]
CARPINTERIA = ["#f2f2f0", "#f2f2f0", "#e8e6e0", "#6b4a32", "#4a4d50", "#7a5a3c"]
PUERTAS = ["#6b452b", "#7c5334", "#4f3524", "#e9e7e2", "#5a6266", "#39503f"]
ZOCALOS = ["#b9a58a", "#9c8f80", "#c9bda8", "#a7a39b", "#8d6f58"]


DE_PALABRA = {"blanc": "f1efe9", "negr": "26282a", "gris": "8e9294", "marr": "6f5343", "crem": "ece1cf", "beis": "d9c7a8", "verd": "2f5140", "azul": "2f4f7f", "roj": "8e3b30", "mader": "8a5f3c", "rosa": "d8a99b", "ocre": "c79a4b"}


def rgb(h):
    h = str(h).lstrip("#")
    if len(h) != 6 or h.strip("0123456789abcdefABCDEF"):                  # un color dicho con una palabra: el de la calle
        h = next((v for k, v in DE_PALABRA.items() if k in h.lower()), "9a958c")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tono(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


class Azar:
    """Siempre el mismo para la misma casa."""

    def __init__(self, clave):
        self.r = np.random.default_rng(int(hashlib.md5(str(clave).encode()).hexdigest()[:12], 16))

    def __call__(self, a=0., b=1.):
        return a + (b - a) * float(self.r.random())

    def uno(self, lista):
        return lista[int(self.r.integers(len(lista)))]


class Malla:
    def __init__(self):
        self.P, self.N, self.U, self.C, self.E, self.T, self.n = [], [], [], [], [], [], 0

    def quad(self, a, b, c, d, uv, col, mat, sem=0, ex=0, ao=(255, 255, 255, 255), n=None):
        """a, b, c, d en sentido antihorario vistos desde fuera."""
        if n is None:
            ux, uy, uz, vx, vy, vz = b[0] - a[0], b[1] - a[1], b[2] - a[2], d[0] - a[0], d[1] - a[1], d[2] - a[2]
            n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
            l = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1.
            n = (n[0] / l, n[1] / l, n[2] / l)
        self.P += (a, b, c, d)
        self.N += (n, n, n, n)
        self.U += uv
        self.C += [(*col, q) for q in ao]
        self.E += [(mat, sem, ex, 0)] * 4
        k = self.n
        self.T += ((k, k + 1, k + 2), (k, k + 2, k + 3))
        self.n += 4

    def tris(self, P, T, n, uv, col, mat, sem=0, ex=0, ao=255):
        m = len(P)
        self.P += [tuple(p) for p in P]
        self.N += [tuple(q) for q in (n if np.ndim(n) == 2 else [n] * m)]
        self.U += [tuple(q) for q in uv]
        self.C += [(*col, ao)] * m
        self.E += [(mat, sem, ex, 0)] * m
        self.T += [(a + self.n, b + self.n, c + self.n) for a, b, c in T]
        self.n += m

    def caja(self, c, u, v, w, col, mat, sem=0, quita=()):
        """Caja de centro c y medios lados u, v, w (vectores)."""
        c, u, v, w = map(np.asarray, (c, u, v, w))
        for k, (n, a, b) in enumerate(((u, v, w), (-u, w, v), (v, w, u), (-v, u, w), (w, u, v), (-w, v, u))):
            if k in quita:
                continue
            la, lb = 2 * float(np.linalg.norm(a)), 2 * float(np.linalg.norm(b))
            p = [c + n - a - b, c + n + a - b, c + n + a + b, c + n - a + b]
            self.quad(*[tuple(map(float, q)) for q in p], [(0, 0), (la, 0), (la, lb), (0, lb)], col, mat, sem)

    def empaqueta(self):
        if not self.n:
            return None
        vb = pack.interleave(np.array(self.P, "<f4"), pack.snorm(pack.oct_encode(np.array(self.N, float)), 16), np.array(self.U, "<f4"), np.array(self.C, np.uint8), np.array(self.E, np.uint8))
        assert vb.shape[1] == 32, vb.shape
        # Una cara que mira al reves que su normal se ve por dentro: la tarjeta quita la de delante y pinta la del fondo, con la luz de la espalda. Se les da la vuelta aqui a todas, venga de donde venga.
        P, N, T = np.array(self.P, float), np.array(self.N, float), np.array(self.T, np.uint32)
        g, m = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), N[T].sum(1)
        k = (g * m).sum(1) < -.2 * np.linalg.norm(g, axis=1) * np.linalg.norm(m, axis=1)
        T[k] = T[k][:, [0, 2, 1]]
        return vb, T.ravel()


# ---------------------------------------------------------------- datos
def lee(capa, t, si=None):
    p = os.path.join(DATOS, capa, "%d_%d.json" % t)
    if not os.path.isfile(p):
        return si
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def pol(a):
    p = Polygon(a[0], [q for q in a[1:] if len(q) > 2])
    return p if p.is_valid else p.buffer(0)


def zona():
    p = os.path.join(DATOS, "zona.json")
    if not hasattr(zona, "z"):
        zona.z = json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else {}
    return zona.z


def segun(r, clave, si):
    """Un color de zona.json, con su proporcion."""
    l = [q for q in zona().get(clave) or [] if q.get("color")]
    if not l:
        return rgb(r.uno(si))
    t = r() * sum(q["parte"] for q in l)
    for q in l:
        t -= q["parte"]
        if t <= 0:
            break
    return rgb(q["color"])


def toldo(M, p, u, n, x, w, z1, c0, c1, sem, sale=1.35):
    """Un toldo de tela, liso o a rayas, con su faldon. p = principio de la fachada; x, w = donde y cuanto; z1 = altura de arriba."""
    N = max(1, int(round(w / .14))) if c1 else 1
    for i in range(N):
        a0, a1, col = x + w * i / N, x + w * (i + 1) / N, c0 if not c1 or i % 2 == 0 else c1
        e = lambda s_, d_, y_: (p[0] + u[0] * s_ + n[0] * d_, p[1] + u[1] * s_ + n[1] * d_, y_)
        P_ = [e(a0, sale, z1 - .55), e(a1, sale, z1 - .55), e(a1, .02, z1), e(a0, .02, z1)]
        M.quad(*P_, [(a0, 0), (a1, 0), (a1, 1.4), (a0, 1.4)], col, TELA, sem)
        M.quad(P_[1], P_[0], P_[3], P_[2], [(a0, 0), (a1, 0), (a1, 1.4), (a0, 1.4)], tono(col, .7), TELA, sem)
        f_ = [e(a0, sale, z1 - .78), e(a1, sale, z1 - .78), e(a1, sale, z1 - .55), e(a0, sale, z1 - .55)]
        for q in (f_, [f_[1], f_[0], f_[3], f_[2]]):
            M.quad(*q, [(a0, 0), (a1, 0), (a1, .2), (a0, .2)], col, TELA, sem)


def aire(M, p, u, n, x, z, sem):
    """El aparato de aire de la fachada, en su escuadra."""
    e = lambda s_, d_, y_: (p[0] + u[0] * s_ + n[0] * d_, p[1] + u[1] * s_ + n[1] * d_, y_)
    M.caja(e(x, .20, z), (u[0] * .40, u[1] * .40, 0), (n[0] * .15, n[1] * .15, 0), (0, 0, .28), (222, 222, 216), LISO, sem)
    c0, A = np.array(e(x - .10, .352, z)), [2 * math.pi * i / 12 for i in range(13)]
    P = [tuple(c0)] + [tuple(c0 + np.array([u[0] * math.cos(t) * .21, u[1] * math.cos(t) * .21, math.sin(t) * .21])) for t in A]
    M.tris(P, [(0, i + 1, i + 2) for i in range(12)], (n[0], n[1], 0.), [(0, 0)] * 14, (92, 94, 96), HIERRO, sem)


def libres(a, b, tapan, aire=0.):
    """Los trozos de a-b que no pisan ningun hueco."""
    s, x = [], a
    for h in sorted(tapan):
        if h[0] - aire > x:
            s.append((x, h[0] - aire))
        x = max(x, h[1] + aire)
    if b > x:
        s.append((x, b))
    return [q for q in s if q[1] - q[0] > .06]


class Foto:
    """La foto aerea de una tesela, para saber de que color es cada tejado."""

    def __init__(self, t):
        from PIL import Image
        f = os.path.join(DATOS, "orto", "%d_%d.jpg" % t)
        self.t, self.a = t, None
        if os.path.isfile(f):
            self.a = np.asarray(Image.open(f).convert("RGB").resize((1000, 1000)), "f4")

    def color(self, g):
        """Mediana de lo que se ve dentro de un poligono, y cuanto tira a teja (0 gris, 1 rojo)."""
        if self.a is None:
            return None, 0.
        g = g.buffer(-.5) if g.area > 12 else g
        x0, y0, x1, y1 = g.bounds if not g.is_empty else (0, 0, 0, 0)
        X, Y = np.meshgrid(np.arange(x0, x1, .4), np.arange(y0, y1, .4))
        if not X.size:
            return None, 0.
        w = shapely.contains_xy(g, X.ravel(), Y.ravel())
        i, j = ((X.ravel()[w] - self.t[0] * L) * 4).astype(int), 999 - ((Y.ravel()[w] - self.t[1] * L) * 4).astype(int)
        k = (i >= 0) & (i < 1000) & (j >= 0) & (j < 1000)
        if k.sum() < 6:
            return None, 0.
        q = self.a[j[k], i[k]]
        l = q.sum(1)
        q = q[l >= np.percentile(l, 35)]                                 # lo que esta al sol
        m = np.median(q, 0)
        return m, float((m[0] - m[2]) / max(40., m[0]))


def antena(M, p, z, r, sem, h=None):
    """La antena de television de siempre: mastil y dos juegos de varillas."""
    h, a, c = h or r(1.6, 3.), r(0, 6.28), (150, 154, 156)
    u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    M.caja((p[0], p[1], z + h / 2), (.016, 0, 0), (0, .016, 0), (0, 0, h / 2), c, HIERRO, sem, (5,))
    for y, l, n, w in ((h - .08, .55, 9, .16), (h - .55, .40, 5, .30)):
        M.caja((p[0] + u[0] * l * .3, p[1] + u[1] * l * .3, z + y), (u[0] * l, u[1] * l, 0), (v[0] * .010, v[1] * .010, 0), (0, 0, .010), c, HIERRO, sem)
        for k in range(n):
            q = -l * .7 + 2 * l * k / (n - 1)
            M.caja((p[0] + u[0] * q, p[1] + u[1] * q, z + y), (v[0] * w * (1 - .35 * k / n), v[1] * w * (1 - .35 * k / n), 0), (u[0] * .006, u[1] * .006, 0), (0, 0, .006), c, HIERRO, sem, (0, 1))


def prisma(M, o, u, n, s0, s1, d0, d1, z0, z1, col, mat, sem=0, caras="fbltd", ao=(205, 255), ex=0):
    """Bloque recto a lo largo de una tapia: de s0 a s1 por u, de d0 a d1 hacia DENTRO (contra n), de z0 a z1. Las uv siguen el muro entero. caras: f frente, b espalda, l r lados, t arriba, d los dos lados."""
    e = lambda s, d, z: (o[0] + u[0] * s - n[0] * d, o[1] + u[1] * s - n[1] * d, z)
    a, b = ao
    h0, h1 = z0 - o[2], z1 - o[2]
    if "f" in caras:
        M.quad(e(s0, d0, z0), e(s1, d0, z0), e(s1, d0, z1), e(s0, d0, z1), [(s0, h0), (s1, h0), (s1, h1), (s0, h1)], col, mat, sem, ex, (a, a, b, b))
    if "b" in caras:
        M.quad(e(s1, d1, z0), e(s0, d1, z0), e(s0, d1, z1), e(s1, d1, z1), [(-s1, h0), (-s0, h0), (-s0, h1), (-s1, h1)], col, mat, sem, ex, (a, a, b, b))
    if "l" in caras or "d" in caras:
        M.quad(e(s0, d1, z0), e(s0, d0, z0), e(s0, d0, z1), e(s0, d1, z1), [(s0 - d1, h0), (s0 - d0, h0), (s0 - d0, h1), (s0 - d1, h1)], col, mat, sem, ex, (a, a, b, b))
    if "r" in caras or "d" in caras:
        M.quad(e(s1, d0, z0), e(s1, d1, z0), e(s1, d1, z1), e(s1, d0, z1), [(s1 + d0, h0), (s1 + d1, h0), (s1 + d1, h1), (s1 + d0, h1)], col, mat, sem, ex, (a, a, b, b))
    if "t" in caras:
        M.quad(e(s0, d0, z1), e(s1, d0, z1), e(s1, d1, z1), e(s0, d1, z1), [(s0, 0), (s1, 0), (s1, d1 - d0), (s0, d1 - d0)], col, mat, sem)


def torneado(M, c, perfil, col, mat, sem=0, lados=8):
    """Una pieza de revolucion: perfil = [(radio, z)…] de abajo a arriba."""
    A = [2 * math.pi * k / lados for k in range(lados + 1)]
    P, N_, U = [], [], []
    for i, (r, z) in enumerate(perfil):
        a, b = perfil[max(0, i - 1)], perfil[min(len(perfil) - 1, i + 1)]
        dr, dz = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dr, dz) or 1.
        for t in A:
            P.append((c[0] + r * math.cos(t), c[1] + r * math.sin(t), c[2] + z))
            N_.append((math.cos(t) * dz / l, math.sin(t) * dz / l, -dr / l))
            U.append((t * .1, z))
    m = lados + 1
    T = [q for i in range(len(perfil) - 1) for k in range(lados) for q in ((i * m + k, i * m + k + 1, (i + 1) * m + k + 1), (i * m + k, (i + 1) * m + k + 1, (i + 1) * m + k))]
    M.tris(P, T, N_, U, col, mat, sem)


def pilar_blando(M, o, u, n, a, b, d0, d1, z0, h, col, mat, sem=0, ex=0, radio=.055):
    """Pilar encalado a mano: esquinas romas y cabeza redonda. z0 = suelo; h = alto."""
    m, k, hw, hd = (a + b) / 2, (d0 + d1) / 2, (b - a) / 2, (d1 - d0) / 2
    radio = min(radio, hw * .8, hd * .8)
    def anillo(mete):
        r = max(.004, radio - mete * .35)
        s = []
        for q, (i, j) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):  # alrededor, en el sentido contrario al reloj visto desde arriba
            for w in (0, .5, 1):
                t = (q + w - 1) * math.pi / 2
                s.append((i * (hw - mete - r) + r * math.cos(t), j * (hd - mete - r) + r * math.sin(t), math.cos(t), math.sin(t)))
        return s
    # (metido, alto): recto hasta casi arriba y luego la cabeza
    P = [(0., -.3), (0., .01), (0., h - .045), (.010, h - .012), (.034, h + .016), (.080, h + .032)]
    A = [(anillo(min(q, hw - .02, hd - .02)), y) for q, y in P]
    pt = lambda x, y, z: (o[0] + u[0] * (m + x) + n[0] * y - n[0] * k, o[1] + u[1] * (m + x) + n[1] * y - n[1] * k, z0 + z)
    N12 = len(A[0][0])
    peri = np.r_[0, np.cumsum([math.hypot(A[0][0][(i + 1) % N12][0] - A[0][0][i][0], A[0][0][(i + 1) % N12][1] - A[0][0][i][1]) for i in range(N12)])]
    for (r0, y0), (r1, y1), (q0, _), (q1, _) in zip(A[:-1], A[1:], P[:-1], P[1:]):
        baja = math.atan2(q1 - q0, max(1e-6, y1 - y0))                    # lo tumbada que esta la cara
        ca, sa = math.cos(baja), math.sin(baja)
        for i in range(N12):
            j = (i + 1) % N12
            c0, c1, c2, c3 = r0[i], r0[j], r1[j], r1[i]
            M.quad(pt(c0[0], c0[1], y0), pt(c1[0], c1[1], y0), pt(c2[0], c2[1], y1), pt(c3[0], c3[1], y1), [(peri[i], y0), (peri[i + 1], y0), (peri[i + 1], y1), (peri[i], y1)], col, mat, sem, ex, n=(0., 0., 1.))
            M.N[-4:] = [((u[0] * w[2] + n[0] * w[3]) * ca, (u[1] * w[2] + n[1] * w[3]) * ca, sa) for w in (c0, c1, c2, c3)]
    r1, y1 = A[-1]
    M.tris([pt(0, 0, y1 + .004)] + [pt(w[0], w[1], y1) for w in r1], [(0, i + 1, (i + 1) % N12 + 1) for i in range(N12)], (0., 0., 1.), [(0, 0)] + [(w[0], w[1]) for w in r1], col, mat, sem, ex)


def adorno(Q, o, u, n, x, y, d, col, sem, k=1.):
    """Las cuatro volutas de hierro forjado del centro de una reja."""
    w, h = .15 * k, .175 * k
    e = lambda a, b: (o[0] + u[0] * (x + a) - n[0] * d, o[1] + u[1] * (x + a) - n[1] * d, y + b)
    Q.quad(e(-w, -h), e(w, -h), e(w, h), e(-w, h), [(-.15, -.175), (.15, -.175), (.15, .175), (-.15, .175)], col, ADORNO, sem, 0, (235,) * 4)


def lomo(M, o, u, n, s0, s1, g, z, col, sem, d0=0., tapas=False, mat=ENLUCIDO, ex=0):
    """El canto redondo de una tapia encalada, de grueso g."""
    k, m, R = 6, (d0 + g) / 2, (g - d0) / 2
    P = [(m - R * math.cos(math.pi * i / k), .62 * R * math.sin(math.pi * i / k)) for i in range(k + 1)]
    e = lambda s, q: (o[0] + u[0] * s - n[0] * q[0], o[1] + u[1] * s - n[1] * q[0], z + q[1])
    N_ = [(n[0] * math.cos(math.pi * i / k), n[1] * math.cos(math.pi * i / k), math.sin(math.pi * i / k)) for i in range(k + 1)]
    for i in range(k):
        M.quad(e(s0, P[i]), e(s1, P[i]), e(s1, P[i + 1]), e(s0, P[i + 1]), [(s0, i * .03), (s1, i * .03), (s1, i * .03 + .03), (s0, i * .03 + .03)], col, mat, sem, ex, n=(0., 0., 1.))
        M.N[-4:] = [N_[i], N_[i], N_[i + 1], N_[i + 1]]
    if tapas:
        for s, w in ((s0, -1), (s1, 1)):
            q = [e(s, p) for p in P]
            c_ = e(s, (m, 0))
            for i in range(k):
                T = [c_, q[i], q[i + 1]] if w > 0 else [c_, q[i + 1], q[i]]
                M.tris(T, [(0, 1, 2)], (u[0] * w, u[1] * w, 0.), [(0, 0), (.1, 0), (.1, .1)], col, mat, sem, ex)


def pano(Q, o, u, n, s0, s1, d, z0, z1, col, mat, sem=0, est=0, ao=235):
    """Un plano calado: uv desde su esquina de abajo; en `libre`, su alto (2 cm por unidad)."""
    e = lambda s, z: (o[0] + u[0] * s - n[0] * d, o[1] + u[1] * s - n[1] * d, z)
    h = z1 - z0
    Q.quad(e(s0, z0), e(s1, z0), e(s1, z1), e(s0, z1), [(s0, 0), (s1, 0), (s1, h), (s0, h)], col, mat, sem, est, (ao,) * 4)
    Q.E[-4:] = [(mat, sem, est, min(255, int(round(h * 50))))] * 4


def nombres_de_chapas():
    if not hasattr(nombres_de_chapas, "n"):
        with open(os.path.join(os.path.dirname(SALE), "letreros", "nombres.json"), encoding="utf-8") as f:
            nombres_de_chapas.n = json.load(f)["nombres"]
    return nombres_de_chapas.n


def tejadillo(M, o, u, n, s0, s1, d0, d1, z, sem, r, col=(176, 112, 80)):
    """Dos hiladas de teja a dos aguas sobre un pilar o una puerta."""
    e = lambda s, d, y: (o[0] + u[0] * s - n[0] * d, o[1] + u[1] * s - n[1] * d, y)
    m, alto = (d0 + d1) / 2, (d1 - d0) * .22
    L_ = math.hypot((d1 - d0) / 2, alto)
    M.quad(e(s0, d0, z + .02), e(s1, d0, z + .02), e(s1, m, z + .02 + alto), e(s0, m, z + .02 + alto), [(s0, 0), (s1, 0), (s1, L_), (s0, L_)], col, TEJA, sem)
    M.quad(e(s1, d1, z + .02), e(s0, d1, z + .02), e(s0, m, z + .02 + alto), e(s1, m, z + .02 + alto), [(s1, 0), (s0, 0), (s0, L_), (s1, L_)], col, TEJA, sem)
    for s, k in ((s0, 0), (s1, 1)):
        A, B, C = e(s, d1, z), e(s, d0, z), e(s, m, z + .02 + alto)
        if k:
            A, B = B, A
        nn = (-u[0], -u[1], 0.) if not k else (u[0], u[1], 0.)
        M.tris([A, B, C], [(0, 1, 2)], nn, [(0, 0), (.3, 0), (.15, .1)], tono(col, .8), HORMIGON, sem)
    prisma(M, o, u, n, s0, s1, d0, d1, z - .03, z + .02, tono(col, .75), HORMIGON, sem, "fbd")


def lee_de(carpeta, t):
    p = os.path.join(carpeta, "%d_%d.json" % t)
    if not os.path.isfile(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)
