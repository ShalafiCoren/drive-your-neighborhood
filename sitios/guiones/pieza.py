# -*- coding: utf-8 -*-
"""Con esto se modela cada sitio reconocible. Se usa dentro de Blender: blender --background --python <id>.py -- [vista N …]

Una Pieza tiene cuatro mallas, con el mismo vértice que mundo\\haz_teselas.py (P sitio, N normal, U metros, C color y sombra propia, E material-semilla-extra-libre, T triángulos):
  casas  lo de cerca        lejos  menos de 800 triángulos, para verlo a más de 260 m
  calado rejas y mallas     suelo  lo que se pisa (césped, bordillos), con los materiales del suelo
Metros del mapa en x, y; z desde el suelo del sitio. guarda() deja hechos\\<id>.npz y hechos\\<id>.json; foto() saca la vista desde donde diga la ficha.
"""
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

AQUI = os.path.dirname(os.path.abspath(__file__))
SITIOS = os.path.dirname(AQUI)
BARRIO = os.path.dirname(SITIOS)
ENLUCIDO, LISO, CRISTAL, TEJA, AZOTEA, PERSIANA, MADERA, HIERRO, HORMIGON, LADRILLO, PIEDRA, HOJA, TELA, MAMPUESTO, LAJA, BLOQUE, LETRERO, APLACADO, VISTO, TABLAS = range(20)
REJA, CELOSIA, BALAUSTRE, MALLA, CANIZO, LAMAS, CHAPA, CHAPA_REJA, ADORNO, PAJA = range(20, 30)
VIDRIO = 30                                                             # cristal claro, en `calado`: ex = tanto por ciento que tapa
PLATEADO = 2                                                            # ex de LISO: chapa pintada de plata
CALZADA, ACERA, RESTO, TIERRA, PINTURA, PARCHE, ARENA = range(7)         # materiales de la malla `suelo`; en ACERA, la semilla dice cuál: 1 bordillo, 5 bloques de color y blancos, 6 adoquín, 7 baldosa, 8 grava


def rgb(h):
    if not isinstance(h, str):
        return tuple(int(v) for v in h)[:3]
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tono(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in rgb(c))


def mezcla(a, b, t):
    return tuple(int(round(p + (q - p) * t)) for p, q in zip(rgb(a), rgb(b)))


def ficha(i):
    with open(os.path.join(BARRIO, "datos", "sitios", i + ".json"), encoding="utf-8") as f:
        return json.load(f)


def uni(v):
    v = np.asarray(v, float)
    return v / max(1e-12, float(np.linalg.norm(v)))


def rumbo(g):
    """Vector de un rumbo (0 norte, horario)."""
    a = math.radians(g)
    return np.array([math.sin(a), math.cos(a)])


class Malla:
    def __init__(self):
        self.l, self.n = [], 0
        self.M = None                                                     # transformación que se aplica a todo lo que entra

    def mete(self, P, T, N=None, U=None, col=(200, 200, 200), mat=LISO, sem=0, ex=0, w=0, ao=255):
        P = np.asarray(P, float).reshape(-1, 3)
        T = np.asarray(T, int).reshape(-1, 3)
        if not len(T):
            return
        if N is None:
            N = caras_planas(P, T)
            if N is None:                                                 # cada triángulo, con sus puntos
                P, U = P[T.ravel()], (None if U is None else np.asarray(U, float)[T.ravel()])
                C0 = None if np.ndim(col) < 2 else np.asarray(col)[T.ravel()]
                col = col if C0 is None else C0
                T = np.arange(len(P)).reshape(-1, 3)
                g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
                N = np.repeat(g / np.maximum(1e-12, np.linalg.norm(g, axis=1))[:, None], 3, 0)
        N = np.asarray(N, float)
        N = np.tile(N, (len(P), 1)) if N.ndim == 1 else N
        U = np.zeros((len(P), 2)) if U is None else np.asarray(U, float).reshape(-1, 2)
        C = np.zeros((len(P), 4), np.uint8)
        if np.ndim(col) == 2:
            C[:, :3] = np.asarray(col)[:, :3]
        else:
            C[:, :3] = rgb(col)
        C[:, 3] = ao
        E = np.zeros((len(P), 4), np.uint8)
        E[:] = (mat, sem, ex, w)
        if self.M is not None:
            P = P @ self.M[:3, :3].T + self.M[:3, 3]
            N = N @ np.linalg.inv(self.M[:3, :3])
            N /= np.maximum(1e-12, np.linalg.norm(N, axis=1))[:, None]
            if np.linalg.det(self.M[:3, :3]) < 0:
                T = T[:, [0, 2, 1]]
        self.l.append((P, N, U, C, E, T + self.n))
        self.n += len(P)

    # ------------------------------------------------------------ planos
    def quad(self, a, b, c, d, col, mat=LISO, uv=None, **k):
        """a, b, c, d en sentido antihorario vistos desde fuera."""
        a, b, c, d = (np.asarray(q, float) for q in (a, b, c, d))
        if uv is None:
            w, h = np.linalg.norm(b - a), np.linalg.norm(d - a)
            uv = [(0, 0), (w, 0), (w, h), (0, h)]
        n = uni(np.cross(b - a, d - a)) if np.linalg.norm(np.cross(b - a, d - a)) > 1e-9 else uni(np.cross(c - b, d - b))
        self.mete([a, b, c, d], [(0, 1, 2), (0, 2, 3)], n, uv, col, mat, **k)

    def poli(self, P, col, mat=LISO, n=None, huecos=(), uv=None, **k):
        """Un polígono plano (3D), con agujeros. Los anillos, en cualquier sentido; la cara mira hacia n."""
        an = [np.asarray(q, float) for q in (P, *huecos)]
        t = tessellate_polygon([[Vector(p) for p in q] for q in an])
        V = np.concatenate(an)
        if n is None:
            n = newell(an[0])
        n = uni(n)
        T = []
        for f in t:
            g = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
            if np.linalg.norm(g) < 1e-10:
                continue
            T.append(f if g @ n > 0 else (f[0], f[2], f[1]))
        if uv is None:
            e = uni(np.cross((0, 0, 1), n)) if abs(n[2]) < .95 else np.array([1., 0, 0])
            f_ = np.cross(n, e)
            uv = np.c_[V @ e, V @ f_ if abs(n[2]) >= .95 else V[:, 2]]
        self.mete(V, T, n, uv, col, mat, **k)

    def caja(self, c, u, v, w, col, mat=LISO, quita=(), **k):
        """Caja de centro c y medios lados u, v, w (vectores). quita: 0 +u, 1 -u, 2 +v, 3 -v, 4 +w, 5 -w"""
        c, u, v, w = (np.asarray(q, float) for q in (c, u, v, w))
        for i, (n, a, b) in enumerate(((u, v, w), (-u, -v, w), (v, -u, w), (-v, u, w), (w, u, v), (-w, u, -v))):
            if i not in quita:
                self.quad(c + n - a - b, c + n + a - b, c + n + a + b, c + n - a + b, col, mat, **k)

    def barra(self, a, b, r, col, mat=HIERRO, lados=6, r2=None, tapas=True, **k):
        """Un tubo de a hasta b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = uni(b - a)
        e = uni(np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)))
        f = np.cross(d, e)
        r2 = r if r2 is None else r2
        an = [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, lados, endpoint=False)]
        self.loft([[a + (e * x + f * y) * r for x, y in an], [b + (e * x + f * y) * r2 for x, y in an]], col, mat, tapa0=tapas, tapa1=tapas, **k)

    # ------------------------------------------------------------ prismas y tejados
    def prisma(self, poli, z0, z1, col, mat=ENLUCIDO, techo=None, mat_techo=None, suelo=False, tapa=True, **k):
        """Un polígono del mapa levantado de z0 a z1. techo: color de la tapa."""
        p = antihorario(poli)
        s = 0.
        for i in range(len(p)):
            a, b = p[i], p[(i + 1) % len(p)]
            w = float(np.hypot(*(b - a)))
            if w < 1e-4:
                continue
            self.quad((*a, z0), (*b, z0), (*b, z1), (*a, z1), col, mat, [(s, z0), (s + w, z0), (s + w, z1), (s, z1)], **k)
            s += w
        if tapa:
            self.poli([(*q, z1) for q in p], techo or col, mat if mat_techo is None else mat_techo, (0, 0, 1), **k)
        if suelo:
            self.poli([(*q, z0) for q in p], col, mat, (0, 0, -1), **k)

    def cuatro_aguas(self, rect, z0, z1, teja, alero=.0, cumbrera=None, canto=.12, sota="#e8e2d6", **k):
        """Tejado a cuatro aguas sobre un rectángulo [4 puntos]. cumbrera: largo de la cima (0 = pirámide); None = a 45 grados en planta."""
        p = agranda(antihorario(rect), alero)
        l = [np.hypot(*(p[(i + 1) % 4] - p[i])) for i in range(4)]
        if l[0] < l[1]:
            p = np.roll(p, -1, 0)
            l = l[1:] + l[:1]
        L_, W = l[0], l[1]
        m0, m1 = (p[1] + p[2]) / 2, (p[3] + p[0]) / 2                       # medios de los lados cortos
        c, d = (m0 + m1) / 2, uni(m0 - m1)
        q = (max(0., L_ - W) if cumbrera is None else cumbrera) / 2
        r0, r1 = c + d * q, c - d * q                                       # r0 junto a p1-p2, r1 junto a p3-p0
        A = [(*v, z0) for v in p]
        R0, R1 = (*r0, z1), (*r1, z1)
        self.agua([A[0], A[1], R0, R1] if q > 1e-3 else [A[0], A[1], R0], teja, **k)
        self.agua([A[1], A[2], R0], teja, **k)
        self.agua([A[2], A[3], R1, R0] if q > 1e-3 else [A[2], A[3], R0], teja, **k)
        self.agua([A[3], A[0], R1], teja, **k)
        self._canto(p, z0, canto, sota)

    def dos_aguas(self, rect, z0, z1, teja, alero=.0, hastial=None, canto=.12, sota="#e8e2d6", mat_h=ENLUCIDO, largo=None, vuelo=.0, **k):
        """Tejado a dos aguas; la cumbrera va a lo largo del lado mayor (o de `largo`=0/1). hastial: color de los triángulos."""
        p0 = antihorario(rect)
        l = [np.hypot(*(p0[(i + 1) % 4] - p0[i])) for i in range(4)]
        if (l[0] < l[1]) if largo is None else largo:
            p0 = np.roll(p0, -1, 0)
        d, e = uni(p0[1] - p0[0]), uni(p0[2] - p0[1])
        W = np.hypot(*(p0[2] - p0[1]))
        cae = (z1 - z0) / (W / 2) * alero
        p = np.array([p0[0] - e * alero - d * vuelo, p0[1] - e * alero + d * vuelo, p0[2] + e * alero + d * vuelo, p0[3] + e * alero - d * vuelo])
        m0, m1 = (p[1] + p[2]) / 2, (p[3] + p[0]) / 2
        z = z0 - cae
        A = [(*v, z) for v in p]
        self.agua([A[0], A[1], (*m0, z1), (*m1, z1)], teja, **k)
        self.agua([A[2], A[3], (*m1, z1), (*m0, z1)], teja, **k)
        if hastial is not None:
            for a, b in ((p0[1], p0[2]), (p0[3], p0[0])):
                self.poli([(*a, z0), (*b, z0), (*((a + b) / 2), z1 - .02)], hastial, mat_h)
        for a, b in ((A[1], (*m0, z1)), ((*m0, z1), A[2]), (A[3], (*m1, z1)), ((*m1, z1), A[0])):      # canto de los hastiales
            a, b = np.array(a), np.array(b)
            q = np.array([0, 0, -canto])
            self.quad(a + q, b + q, b, a, sota, ENLUCIDO)
        for a, b in ((A[0], A[1]), (A[2], A[3])):
            a, b = np.array(a), np.array(b)
            q = np.array([0, 0, -canto])
            self.quad(a + q, b + q, b, a, sota, ENLUCIDO)
        for a, b, c, d_ in ((A[1], A[0], (*m1, z1), (*m0, z1)), (A[3], A[2], (*m0, z1), (*m1, z1))):   # por debajo
            q = np.array([0, 0, -canto])
            self.quad(*(np.array(v) + q for v in (a, b, c, d_)), sota, ENLUCIDO)

    def agua(self, P, teja, mat=TEJA, **k):
        """Un paño de tejado; el primer lado es el alero. La teja baja hacia él."""
        P = [np.asarray(p, float) for p in P]
        n = newell(np.array(P))
        n = n if n[2] > 0 else -n
        e = uni(P[1] - P[0])
        f = uni(np.cross(n, e))
        f = f if f[2] > 0 else -f
        self.poli(P, teja, mat, n, uv=[((p - P[0]) @ e, (p - P[0]) @ f) for p in P], **k)

    def _canto(self, p, z0, canto, col):
        for i in range(len(p)):
            a, b = p[i], p[(i + 1) % len(p)]
            self.quad((*a, z0 - canto), (*b, z0 - canto), (*b, z0), (*a, z0), col, ENLUCIDO)
        self.poli([(*q, z0 - canto) for q in p], col, ENLUCIDO, (0, 0, -1))

    # ------------------------------------------------------------ curvos
    def loft(self, anillos, col, mat=LISO, cierra=True, tapa0=False, tapa1=False, color=None, duro=None, uv=None, **k):
        """Superficie entre anillos de los mismos puntos (antihorarios vistos desde el final). color(i, j) = color de cada cuadro, o None para saltarlo.
        Los normales salen suaves; duro = grados a partir de los que una arista se ve (None: nunca)."""
        A = np.asarray(anillos, float)
        m, n = A.shape[:2]
        J = n if cierra else n - 1
        su = np.concatenate([[0], np.cumsum(np.linalg.norm(A[1:, 0] - A[:-1, 0], axis=1))])
        rv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([A[m // 2], A[m // 2][:1]]), axis=0), axis=1))])
        F, G = np.zeros((m - 1, J, 3)), np.zeros((m - 1, J))               # normal de cada cuadro
        for j in range(J):
            j1 = (j + 1) % n
            a, b, c, d = A[:-1, j], A[:-1, j1], A[1:, j1], A[1:, j]
            g = np.cross(c - a, d - b)
            G[:, j] = np.linalg.norm(g, axis=1)
            F[:, j] = g
        U_ = F / np.maximum(1e-12, G)[..., None]
        cos = None if duro is None else math.cos(math.radians(duro))
        grupos = {}
        for i in range(m - 1):
            for j in range(J):
                if G[i, j] < 1e-10:
                    continue
                c = col if color is None else color(i, j)
                if c is None:
                    continue
                grupos.setdefault(rgb(c), []).append((i, j))
        for c, qs in grupos.items():
            idx, P, N, U, T = {}, [], [], [], []

            def punto(i, j, qi, qj):
                jj = j % n if cierra else j
                veci = [(a, b % J if cierra else b) for a in (i - 1, i) for b in (jj - 1, jj) if 0 <= a < m - 1 and (cierra or 0 <= b < J)]
                s = np.zeros(3)
                for a, b in veci:
                    if cos is None or U_[a, b] @ U_[qi, qj] >= cos:
                        s += F[a, b]
                s = uni(s) if np.linalg.norm(s) > 1e-12 else U_[qi, qj]
                key = (i, j, tuple(np.round(s, 3)))
                if key not in idx:
                    idx[key] = len(P)
                    P.append(A[i, jj])
                    N.append(s)
                    U.append((rv[j] if j < len(rv) else rv[-1], su[i]) if uv is None else uv(i, j))
                return idx[key]
            for i, j in qs:
                a, b, d, e = punto(i, j, i, j), punto(i, j + 1, i, j), punto(i + 1, j + 1, i, j), punto(i + 1, j, i, j)
                for t in ((a, b, d), (a, d, e)):
                    q = [P[v] for v in t]
                    if np.linalg.norm(np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))) > 1e-9:
                        T.append(t)
            self.mete(P, T, N, U, c, mat, **k)
        for si, i, s in ((tapa0, 0, -1), (tapa1, m - 1, 1)):
            if si:
                v = newell(A[i])
                ce = A.mean(1)
                d = (ce[min(m - 1, i + 1)] - ce[max(0, i - 1)]) * s
                self.poli(A[i], col if si is True else si, mat, v if v @ d > 0 else -v, **k)

    def torno(self, c, perfil, col, mat=LISO, lados=16, duro=35, a0=0., a1=360., color=None, **k):
        """Perfil [(radio, z)…] de abajo arriba girado alrededor de la vertical de c."""
        t = np.radians(np.linspace(a0, a1, lados, endpoint=a1 - a0 < 359.9))
        an = [[(c[0] + r * math.cos(q), c[1] + r * math.sin(q), z + (c[2] if len(c) > 2 else 0)) for q in t] for r, z in perfil]
        self.loft(an, col, mat, cierra=a1 - a0 >= 359.9, duro=duro, color=color, **k)

    def cilindro(self, c, r, z0, z1, col, mat=LISO, lados=16, r1=None, techo=True, **k):
        r1 = r if r1 is None else r1
        self.torno(c, [(r, z0), (r1, z1)], col, mat, lados, **k)
        if techo:
            t = np.linspace(0, 2 * math.pi, lados, endpoint=False)
            self.poli([(c[0] + r1 * math.cos(q), c[1] + r1 * math.sin(q), z1) for q in t], col if techo is True else techo, mat, (0, 0, 1))

    def cupula(self, c, r, z0, h, col, mat=LISO, lados=20, filas=7, **k):
        self.torno(c, [(r * math.cos(t), z0 + h * math.sin(t)) for t in np.linspace(0, math.pi / 2, filas)], col, mat, lados, duro=None, **k)

    def barrido(self, camino, seccion, col, mat=LISO, arriba=(0, 0, 1), escala=None, duro=40, tapas=True, **k):
        """Una sección [(x, y)…] llevada por un camino 3D. x va a la derecha de la marcha, y hacia arriba."""
        C = np.asarray(camino, float)
        S = np.asarray(seccion, float)
        an = []
        for i in range(len(C)):
            d = uni((uni(C[i] - C[i - 1]) if i else 0) + (uni(C[i + 1] - C[i]) if i < len(C) - 1 else 0))
            e = uni(np.cross(d, arriba))
            f = np.cross(e, d)
            q = 1. if escala is None else escala[i]
            an.append([C[i] + e * x * q + f * y * q for x, y in S])
        if area(S) > 0:
            an = [q[::-1] for q in an]
        self.loft(an, col, mat, duro=duro, tapa0=tapas, tapa1=tapas, **k)

    # ------------------------------------------------------------ dibujos sobre otra malla
    def calca(self, arbol, V, T, origen, u, v, dire, col, mat=LISO, sube=.006, **k):
        """Proyecta un dibujo plano (V: (x, y) en metros, T) sobre una superficie. origen + u·x + v·y, y de ahí en la dirección `dire` hasta tocar."""
        P, N = [], []
        o, u, v, d = (np.asarray(q, float) for q in (origen, u, v, dire))
        d = uni(d)
        mal = 0
        for x, y in V:
            q = o + u * x + v * y
            h = arbol.ray_cast(Vector(q), Vector(d))
            if h[0] is None:
                mal += 1
                P.append(q + d * 1e3)
                N.append(-d)
                continue
            n = np.array(h[1])
            n = n if n @ d < 0 else -n
            P.append(np.array(h[0]) + n * sube)
            N.append(n)
        P, N = np.array(P), np.array(N)
        ok = [t for t in T if max(abs((P[t[a]] - P[t[b]]) @ d) for a, b in ((0, 1), (1, 2), (2, 0))) < .6]
        ok = [t if np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]) @ d < 0 else (t[0], t[2], t[1]) for t in ok]
        self.mete(P, ok, N, None, col, mat, **k)
        return mal

    def junta(self):
        if not self.l:
            return None
        return [np.concatenate([q[i] for q in self.l]) for i in range(6)]

    def arbol(self):
        P, _, _, _, _, T = self.junta()
        return BVHTree.FromPolygons([tuple(p) for p in P], [tuple(int(v) for v in t) for t in T])

    @property
    def tris(self):
        return sum(len(q[5]) for q in self.l)


# ---------------------------------------------------------------- cuentas
def caras_planas(P, T):
    g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    g = g / np.maximum(1e-12, np.linalg.norm(g, axis=1))[:, None]
    return g[0] if np.all(g @ g[0] > .9999) else None


def newell(P):
    P = np.asarray(P, float)
    Q = np.roll(P, -1, 0)
    return uni([np.sum((P[:, 1] - Q[:, 1]) * (P[:, 2] + Q[:, 2])), np.sum((P[:, 2] - Q[:, 2]) * (P[:, 0] + Q[:, 0])), np.sum((P[:, 0] - Q[:, 0]) * (P[:, 1] + Q[:, 1]))])


def area(p):
    p = np.asarray(p, float)
    q = np.roll(p, -1, 0)
    return float(np.sum(p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]) / 2)


def antihorario(p):
    p = np.asarray(p, float)[:, :2]
    p = p[:-1] if len(p) > 3 and np.allclose(p[0], p[-1]) else p
    return p if area(p) > 0 else p[::-1]


def agranda(p, d):
    """El polígono (antihorario) con todos sus lados hacia fuera d metros."""
    if not d:
        return np.asarray(p, float)
    p = np.asarray(p, float)
    n, s = len(p), []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        u, v = uni(b - a), uni(c - b)
        nu, nv = np.array([u[1], -u[0]]), np.array([v[1], -v[0]])
        k = nu + nv
        s.append(b + k * d / max(.2, 1 + nu @ nv))
    return np.array(s)


def rect(c, largo, ancho, g):
    """Rectángulo de centro c; el lado largo va hacia el rumbo g."""
    d = rumbo(g)
    e = np.array([d[1], -d[0]])
    c = np.asarray(c, float)[:2]
    return np.array([c + d * a * largo / 2 + e * b * ancho / 2 for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))])[::-1]


def circulo(c, r, n=24, a0=0.):
    return np.array([(c[0] + r * math.cos(t + a0), c[1] + r * math.sin(t + a0)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)])


def disco(r0, r1, n=28):
    """Corona plana para calcar: (V, T)."""
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    if r0 <= 0:
        V = [(0., 0.)] + [(r1 * math.cos(a), r1 * math.sin(a)) for a in t]
        return V, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    V = [(r * math.cos(a), r * math.sin(a)) for r in (r0, r1) for a in t]
    return V, [q for i in range(n) for q in ((i, n + i, n + (i + 1) % n), (i, n + (i + 1) % n, (i + 1) % n))]


def plano(polis, paso=.0):
    """Polígonos 2D [(exterior, [agujeros]) o exterior] -> (V, T); paso > 0 los parte para que se doblen con la superficie."""
    V, T = [], []
    for q in polis:
        an = [q[0], *q[1]] if isinstance(q, tuple) else [q]
        t = tessellate_polygon([[Vector((x, y, 0)) for x, y in a] for a in an])
        k = len(V)
        V += [tuple(p) for a in an for p in a]
        T += [tuple(k + i for i in f) for f in t]
    if paso:
        b = bmesh.new()
        vs = [b.verts.new((x, y, 0)) for x, y in V]
        for f in T:
            try:
                b.faces.new([vs[i] for i in f])
            except ValueError:
                pass
        for _ in range(5):
            e = [q for q in b.edges if q.calc_length() > paso]
            if not e:
                break
            bmesh.ops.subdivide_edges(b, edges=e, cuts=1)
            bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3])
        b.verts.index_update()
        V, T = [(v.co.x, v.co.y) for v in b.verts], [tuple(v.index for v in f.verts) for f in b.faces]
        b.free()
    return V, T


def texto(t, alto, fuente="C:/Windows/Fonts/arialbd.ttf", centro=True, espacio=1., resol=2, grueso=0.):
    """Un rótulo como triángulos planos: (V, T, ancho). grueso > 0: además, el contorno para darle bulto."""
    c = bpy.data.curves.new("t", "FONT")
    c.body = t
    c.font = bpy.data.fonts.load(fuente, check_existing=True)
    c.resolution_u = resol
    c.space_character = espacio
    c.fill_mode = "FRONT"
    o = bpy.data.objects.new("t", c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    m.calc_loop_triangles()
    V = np.array([v.co[:2] for v in m.vertices]) if len(m.vertices) else np.zeros((0, 2))
    T = [tuple(q.vertices) for q in m.loop_triangles]
    bpy.data.objects.remove(o)
    k = alto / max(1e-6, float(np.ptp(V[:, 1])))
    V = (V - V.min(0)) * k
    w = float(np.ptp(V[:, 0]))
    if centro:
        V = V - [w / 2, alto / 2]
    return V, T, w


def bordes(V, T):
    """Las aristas de fuera de un dibujo plano, con lo macizo a la izquierda."""
    s = {}
    for t in T:
        a, b, c = t
        if (V[b][0] - V[a][0]) * (V[c][1] - V[a][1]) - (V[b][1] - V[a][1]) * (V[c][0] - V[a][0]) < 0:
            a, b, c = a, c, b
        for e in ((a, b), (b, c), (c, a)):
            s[e] = 1
    return [e for e in s if (e[1], e[0]) not in s]


def letras(M, t, alto, o, u, n, grueso, col, canto=None, mat=LISO, fuente="C:/Windows/Fonts/arialbd.ttf", espacio=1., resol=2, atras=False, ancho=None, estira=1.):
    """Letras de bulto centradas en o, a lo largo de u, mirando hacia n (vectores 3D). ancho: metros que tiene que ocupar; estira: cuánto se ensancha cada letra."""
    V, T, w = texto(t, alto, fuente, True, espacio, resol)
    estira = ancho / w if ancho else estira
    V, w = V * [estira, 1.], w * estira
    o, u, n = (np.asarray(q, float) for q in (o, u, n))
    v = np.cross(n, u)
    P = np.array([o + u * x + v * y for x, y in V])
    T = [t_ if np.cross(P[t_[1]] - P[t_[0]], P[t_[2]] - P[t_[0]]) @ n > 0 else (t_[0], t_[2], t_[1]) for t_ in T]
    M.mete(P + n * grueso, T, n, V, col, mat)
    if atras:
        M.mete(P, [(a, c, b) for a, b, c in T], -n, V, canto or col, mat)
    if grueso > 0:
        for a, b in bordes(V, T):
            M.quad(P[a], P[b], P[b] + n * grueso, P[a] + n * grueso, canto or tono(col, .82), mat)
    return w


# ---------------------------------------------------------------- suelos de rotonda y de plaza
def corona(M, c, r0, r1, z0, z1, col, mat=ACERA, lados=96, a0=0., a1=360., **k):
    """Anillo de suelo de r0 (a la altura z0) a r1 (z1), entre los rumbos a0 y a1. uv: metros a lo largo del arco y hacia fuera."""
    t = np.radians(np.linspace(a0, a1, lados + 1))
    rm = (r0 + r1) / 2
    P = [(c[0] + r * math.sin(q), c[1] + r * math.cos(q), z) for r, z in ((r0, z0), (r1, z1)) for q in t]
    U = [(rm * q, v) for v in (0., r1 - r0) for q in t]
    n = lados + 1
    T = [f for i in range(lados) for f in ((i, n + i + 1, n + i), (i, i + 1, n + i + 1))]
    s = (z0 - z1) / max(1e-6, r1 - r0)
    N = [uni((math.sin(q) * s, math.cos(q) * s, 1.)) for _ in (0, 1) for q in t]
    M.mete(P, T, N, U, col, mat, **k)


def muro_curvo(M, c, r, z0, z1, col, mat=HORMIGON, fuera=True, lados=96, a0=0., a1=360., **k):
    """Cara vertical de un anillo."""
    t = np.radians(np.linspace(a0, a1, lados + 1))
    P = [(c[0] + r * math.sin(q), c[1] + r * math.cos(q), z) for z in (z0, z1) for q in t]
    N = [(math.sin(q) * (1 if fuera else -1), math.cos(q) * (1 if fuera else -1), 0) for _ in (0, 1) for q in t]
    n = lados + 1
    T = [f if fuera else (f[0], f[2], f[1]) for i in range(lados) for f in ((i, n + i, n + i + 1), (i, n + i + 1, i + 1))]
    M.mete(P, T, N, [(r * q, z - z0) for z in (z0, z1) for q in t], col, mat, **k)


def bordillo_redondo(G, M, c, r0, r1, z0, z1, col, bloque=2.1, lados=96, **k):
    """Bordillo de rotonda a bloques, uno de color y uno blanco. La tapa va con el suelo (G) y las caras con lo de cerca (M)."""
    ex = int(round(bloque * 20))
    corona(G, c, r0, r1, z1, z1, col, ACERA, lados, sem=5, ex=ex, **k)
    muro_curvo(M, c, r1, z0, z1, col, HORMIGON, True, lados, ex=ex, **k)
    muro_curvo(M, c, r0, z0, z1, col, HORMIGON, False, lados, ex=ex, **k)


def loma(G, c, r, base, alto, col, anillos=12, lados=60, mat=ACERA, sem=8, seco=None, **k):
    """Montículo suave: base en el borde, alto en el centro, con el perfil en coseno que conoce el coche."""
    z = lambda q: base + (alto - base) * (1 + math.cos(math.pi * q / r)) / 2
    dz = lambda q: -(alto - base) * math.pi / r * math.sin(math.pi * q / r) / 2
    P, N, U, T = [(c[0], c[1], alto)], [(0, 0, 1.)], [(0., 0.)], []
    for i in range(1, anillos + 1):
        q = r * i / anillos
        for j in range(lados):
            a = 2 * math.pi * j / lados
            P.append((c[0] + q * math.cos(a), c[1] + q * math.sin(a), z(q)))
            N.append(uni((-dz(q) * math.cos(a), -dz(q) * math.sin(a), 1.)))
            U.append((q * math.cos(a), q * math.sin(a)))
    en = lambda i, j: 0 if i == 0 else 1 + (i - 1) * lados + j % lados
    for i in range(anillos):
        for j in range(lados):
            if i:
                T += [(en(i, j), en(i + 1, j), en(i + 1, j + 1)), (en(i, j), en(i + 1, j + 1), en(i, j + 1))]
            else:
                T.append((0, en(1, j), en(1, j + 1)))
    if seco:                                                              # a manchas entre el verde y lo seco
        q = np.array(P)
        m = .5 + .5 * np.sin(q[:, 0] * .55 + 1.7 * np.sin(q[:, 1] * .31)) * np.sin(q[:, 1] * .47 + 1.3 * np.sin(q[:, 0] * .23 + 1.))
        g = np.random.default_rng(5).uniform(-.12, .12, len(q))
        col = np.array([mezcla(col, seco, min(1., max(0., v))) for v in m * .75 + g])
    G.mete(P, T, N, U, col, mat, sem=sem, **k)
    return dict(centro=[round(float(v), 2) for v in c[:2]], radio=r, base=base, alto=alto), z


def piedras(M, puntos, col, lado=.36, alto=.32, semilla=1, z=lambda x, y: 0.):
    """Una hilera de piedras sueltas siguiendo una línea [(x, y)…]."""
    g = np.random.default_rng(semilla)
    p = np.asarray(puntos, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    x = 0.
    while x < s[-1]:
        w = lado * g.uniform(.7, 1.35)
        q = np.array([np.interp(x + w / 2, s, p[:, 0]), np.interp(x + w / 2, s, p[:, 1])])
        a, h, f = g.uniform(0, 6.28), alto * g.uniform(.65, 1.15), g.uniform(.8, 1.2)
        an = []
        for k, zz in ((1., -.06), (1.02, .45), (.62, 1.)):
            an.append([(q[0] + math.cos(a + t) * w * .56 * k * (1 + .16 * math.sin(3 * t + a)), q[1] + math.sin(a + t) * w * .56 * k * f, z(*q) + h * zz) for t in np.linspace(0, 2 * math.pi, 6, endpoint=False)])
        M.loft(an, tono(col, g.uniform(.86, 1.12)), HORMIGON, duro=35, tapa1=True)
        x += w * .96


# ---------------------------------------------------------------- la pieza entera
class Pieza:
    def __init__(self, i, sitio, suelo=None, **meta):
        self.id, self.sitio, self.suelo, self.meta = i, [float(v) for v in sitio], [float(v) for v in (suelo or sitio)], meta
        self.casas, self.lejos, self.calado, self.piso = Malla(), Malla(), Malla(), Malla()
        self.sustituye, self.quita, self.choca, self.plantas = [], [], [], []
        self.f = ficha(i) if os.path.isfile(os.path.join(BARRIO, "datos", "sitios", i + ".json")) else {}

    def mallas(self):
        return (("casas", self.casas), ("lejos", self.lejos), ("calado", self.calado), ("suelo", self.piso))

    def sombra(self, rayos=28, lejos=5., suelo=True):
        """La sombra propia de cada punto: cuánto cielo ve. Va en el alfa del color."""
        l = [m.junta() for k, m in self.mallas() if k in ("casas", "suelo") and m.l]
        P, T, n = [], [], 0
        for q in l:
            P.append(q[0])
            T.append(q[5] + n)
            n += len(q[0])
        if not P:
            return
        P, T = np.concatenate(P), np.concatenate(T)
        a = BVHTree.FromPolygons([tuple(p) for p in P], [tuple(int(v) for v in t) for t in T])
        g = np.random.default_rng(3)
        z = np.sqrt((np.arange(rayos) + .5) / rayos)
        t = np.arange(rayos) * 2.399963
        r = np.sqrt(1 - z * z)
        H = np.c_[r * np.cos(t), r * np.sin(t), z]
        for m in (self.casas, self.calado):
            for q in m.l:
                hecho = {}
                for i in range(len(q[0])):
                    p, nn = q[0][i], q[1][i]
                    k = (*np.round(p, 2), *np.round(nn, 1))
                    if k not in hecho:
                        e = uni(np.cross(nn, (0, 0, 1) if abs(nn[2]) < .9 else (1, 0, 0)))
                        f = np.cross(nn, e)
                        D = H[:, :1] * e + H[:, 1:2] * f + H[:, 2:] * nn
                        o = p + nn * .012
                        s = 0.
                        for d in D:
                            if suelo and d[2] < 0 and o[2] + d[2] * lejos < 0:
                                s += .35                                    # el suelo también devuelve algo
                                continue
                            h = a.ray_cast(Vector(o), Vector(d), lejos)
                            s += 1. if h[0] is None else min(1., h[3] / lejos) * .5
                        hecho[k] = int(round(255 * min(1., .30 + .74 * (s / rayos))))
                    q[3][i, 3] = min(int(q[3][i, 3]), hecho[k])

    def guarda(self, sombra=True, **mas):
        if sombra:
            self.sombra()
        A, info = {}, {}
        for k, m in self.mallas():
            q = m.junta()
            if q is None:
                continue
            P, N, U, C, E, T = q
            V = np.concatenate([np.round(P, 4), np.round(N, 3), np.round(U, 3), C, E], 1)                    # puntos iguales, uno solo
            V, i = np.unique(V, axis=0, return_inverse=True)
            T = np.asarray(i).reshape(-1)[T]
            T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
            A.update({k + "_P": V[:, :3].astype("<f4"), k + "_N": V[:, 3:6].astype("<f4"), k + "_U": V[:, 6:8].astype("<f4"), k + "_C": V[:, 8:12].astype(np.uint8), k + "_E": V[:, 12:16].astype(np.uint8), k + "_T": T.astype("<u4")})
            info[k] = dict(tris=len(T), puntos=len(V), caja=[V[:, :3].min(0).round(2).tolist(), V[:, :3].max(0).round(2).tolist()])
        d = os.path.join(SITIOS, os.environ.get("SITIOS_SALE", "por_entregar"))            # `hechos` lo lee el mapa en cuanto se escribe: ahí solo va lo ya mirado
        os.makedirs(d, exist_ok=True)
        np.savez_compressed(os.path.join(d, self.id + ".nuevo.npz"), **A)
        os.replace(os.path.join(d, self.id + ".nuevo.npz"), os.path.join(d, self.id + ".npz"))
        lst = lambda q: [[round(float(v), 2) for v in p[:2]] for p in q]
        j = dict(id=self.id, nombre=self.f.get("nombre", self.id), sitio=self.sitio, suelo=self.suelo, sustituye=self.sustituye, quita=[lst(q) for q in self.quita],
                 choca=[dict(poligono=lst(q), alto=round(float(h), 2)) for q, h in self.choca],
                 plantas=[[v if isinstance(v, str) else round(float(v), 2) for v in q] for q in self.plantas], mallas=info, **{**self.meta, **mas})
        with open(os.path.join(d, self.id + ".json.nuevo"), "w", encoding="utf-8") as f:
            json.dump(j, f, ensure_ascii=False, indent=1)
        os.replace(os.path.join(d, self.id + ".json.nuevo"), os.path.join(d, self.id + ".json"))
        print("HECHO", self.id, " ".join("%s=%d" % (k, v["tris"]) for k, v in info.items()), "%.0f KB" % (os.path.getsize(os.path.join(d, self.id + ".npz")) / 1024), flush=True)

    # ------------------------------------------------------------ fotos de prueba
    def escena(self, cual=("casas", "calado", "suelo"), sol=(200, 46), suelo="#8d8a82", fuerza=4.2, cielo=.85, alrededor=None):
        s = bpy.context.scene
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        s.render.engine = "CYCLES"
        s.cycles.device, s.cycles.samples, s.cycles.use_denoising = "CPU", 36, True
        s.cycles.max_bounces = 3
        s.render.threads_mode, s.render.threads = "FIXED", 6
        s.view_settings.view_transform = "Standard"
        w = bpy.data.worlds.new("cielo")
        s.world = w
        w.use_nodes = True
        f = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
        f.inputs[0].default_value = (.36, .56, .92, 1)
        f.inputs[1].default_value = cielo
        l = bpy.data.lights.new("sol", "SUN")
        l.energy, l.angle, l.color = fuerza, .01, (1, .95, .87)
        o = bpy.data.objects.new("sol", l)
        a, e = math.radians(sol[0]), math.radians(sol[1])
        o.rotation_euler = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))).to_track_quat("Z", "Y").to_euler()
        s.collection.objects.link(o)
        for k, m in self.mallas():
            if k in cual and m.l:
                self._objeto(k, m.junta())
        b = Malla()                                                       # las plantas, solo para la foto: un tronco y bolas
        for x, y, alto, copa, que, *z in self.plantas:
            z0, g = (z or [0.])[0], np.random.default_rng(int(abs(x * 100)))
            b.cilindro((x, y), .13, z0, z0 + alto * .75, "#5b4a3c", LISO, 6)
            for _ in range(5 if que != "cica" else 1):
                e = g.uniform(-.28, .28, 2) * copa if que != "cica" else (0, 0)
                r = copa * (.30 if que != "cica" else .5)
                b.torno((x + e[0], y + e[1]), [(r * math.cos(t), z0 + alto - r * .8 + r * .8 * math.sin(t)) for t in np.linspace(-1.45, 1.5, 7)], {"olivo": "#6d7a52", "cica": "#8a9a4a"}.get(que, "#4f6b34"), LISO, 9, duro=None)
        if b.l:
            self._objeto("plantas", b.junta())
        if suelo:
            b = bpy.data.meshes.new("suelo")
            x, y = self.sitio
            b.from_pydata([(x - 400, y - 400, -.02), (x + 400, y - 400, -.02), (x + 400, y + 400, -.02), (x - 400, y + 400, -.02)], [], [(0, 1, 2, 3)])
            b.materials.append(self._material(("suelo", rgb(suelo)), .9, rgb(suelo)))
            s.collection.objects.link(bpy.data.objects.new("suelo", b))

    def _material(self, clave, rugoso, color=None, cristal=False, alfa=1.):
        n = str(clave)
        if n in bpy.data.materials:
            return bpy.data.materials[n]
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        t = m.node_tree
        p = next(q for q in t.nodes if q.type == "BSDF_PRINCIPLED")
        p.inputs["Roughness"].default_value = rugoso
        p.inputs["Alpha"].default_value = alfa
        if cristal:
            p.inputs["Base Color"].default_value = (.03, .035, .04, 1)
            p.inputs["Roughness"].default_value = .05
        elif color:
            p.inputs["Base Color"].default_value = [((c / 255) / 12.92 if c / 255 <= .04045 else ((c / 255 + .055) / 1.055) ** 2.4) for c in color] + [1]
        else:
            a = t.nodes.new("ShaderNodeVertexColor")
            a.layer_name = "c"
            t.links.new(a.outputs[0], p.inputs["Base Color"])
        return m

    def _objeto(self, nombre, q):
        P, N, U, C, E, T = q
        b = bpy.data.meshes.new(nombre)
        b.vertices.add(len(P))
        b.vertices.foreach_set("co", P.astype("f4").ravel())
        b.loops.add(len(T) * 3)
        b.loops.foreach_set("vertex_index", T.astype("i4").ravel())
        b.polygons.add(len(T))
        b.polygons.foreach_set("loop_start", np.arange(0, len(T) * 3, 3, dtype="i4"))
        a = b.color_attributes.new("c", "BYTE_COLOR", "POINT")
        k = np.ones((len(P), 4), "f4")
        k[:, :3] = C[:, :3] / 255.
        a.data.foreach_set("color_srgb", k.ravel())
        TAPA = {REJA: .3, CELOSIA: .6, BALAUSTRE: .55, MALLA: .75, LAMAS: .8, CHAPA_REJA: .6, ADORNO: .4}
        E = E.copy()
        if nombre == "calado":                                              # el cristal, uno por cada grado de tapado
            k_ = E[:, 0] == VIDRIO
            E[k_, 0] = 100 + E[k_, 2]
        mats = sorted({int(v) for v in E[:, 0]})
        for v in mats:
            suelto = nombre in ("suelo", "plantas")
            b.materials.append(self._material((nombre if suelto else "mat", v), .9 if suelto else {LISO: .42, CRISTAL: .05, HIERRO: .5, LETRERO: .35}.get(v, .06 if v >= 100 else .88), cristal=v == CRISTAL and not suelto, alfa=1. if nombre != "calado" else (v - 100) / 100 if v >= 100 else TAPA.get(v, 1.)))
        lut = {v: i for i, v in enumerate(mats)}
        b.polygons.foreach_set("material_index", np.array([lut[int(v)] for v in E[T[:, 0], 0]], "i4"))
        b.update(calc_edges=True)
        b.validate()
        b.normals_split_custom_set_from_vertices([tuple(v) for v in N])
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(nombre, b))

    def foto(self, sale, desde, rumbo_=None, cabeceo=0., campo=75, ojo=2.35, mira=None, tam=(1100, 620)):
        """Desde el asiento del coche (o desde donde diga). mira: punto 3D al que apuntar en vez del rumbo."""
        s = bpy.context.scene
        c = bpy.data.cameras.new("c")
        c.angle, c.clip_end = math.radians(campo), 5000
        o = bpy.data.objects.new("c", c)
        p = Vector((desde[0], desde[1], ojo if len(desde) < 3 else desde[2]))
        o.location = p
        if mira is not None:
            d = Vector(mira) - p
        else:
            a, e = math.radians(rumbo_), math.radians(cabeceo)
            d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
        o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        s.collection.objects.link(o)
        s.camera = o
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = *tam, 100
        s.render.image_settings.file_format = "JPEG"
        s.render.image_settings.quality = 92
        s.render.filepath = sale
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(o)
        print("FOTO", sale, flush=True)


def pedido():
    """Lo que va detrás de -- en la orden."""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def baja():
    """Poca prioridad: el ordenador es de otro."""
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
