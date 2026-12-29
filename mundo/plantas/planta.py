# -*- coding: utf-8 -*-
"""Lo comun de todas las plantas del barrio. Una planta son dos listas:

    hojas   piezas pequenas (manojo de aciculas, hoja, tira, fruta, abanico de cipres, placa, pluma = hoja de muchos foliolos): sitio, eje, normal, tamano, color y luz.
            La tarjeta las convierte en triangulos (src/barrio/wgsl/verde.wgsl). Van en orden al azar: con las primeras n ya se ve la planta entera, y asi salen los niveles de detalle.
    palos   tronco y ramas: puntos con radio; dos seguidos hacen un tubo.

`hornea` calcula para cada pieza cuanto cielo ve dentro de la propia planta y cuanto sol le llega segun de donde venga (a + b · direccion): marcha por una rejilla de cuanta hoja hay en cada sitio.
Unidades: metros. X = a lo largo de la tapia (o cualquiera), Y = hacia la calle, Z = arriba, pie en el origen."""
import math
import numpy as np

TAU, AUREO = 2 * math.pi, 2.399963
# formas de una pieza (las mismas en verde.wgsl)
AGUJAS, HOJA, TIRA, BOLA, ABANICO, PLACA, PLUMA = range(7)


def uni(v):
    v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def color(h):
    """'rrggbb' (como se ve en una foto) -> 0..1"""
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255


def mezcla(a, b, t):
    t = np.asarray(t, float)[..., None]; return np.asarray(a) * (1 - t) + np.asarray(b) * t


def lados(e):
    """Dos direcciones perpendiculares a cada eje."""
    e = np.asarray(e, float); r = np.where(np.abs(e[..., 2:3]) < .9, [0., 0, 1], [1., 0, 0]); s = uni(np.cross(r, e)); return s, np.cross(e, s)


def bola(rng, n):
    return uni(rng.normal(size=(n, 3)))


def sendero(rng, p0, d0, largo, n, sube=0., tuerce=.12):
    """Rama: sale de p0 hacia d0, se dobla hacia arriba (sube > 0) o hacia abajo y serpentea."""
    p, d = [np.asarray(p0, float)], uni(d0)
    for _ in range(n):
        d = uni(d + np.array([0, 0, sube / n]) + rng.normal(0, tuerce / math.sqrt(n), 3)); p.append(p[-1] + d * largo / n)
    return np.array(p)


def en(pts, t):
    """Punto y direccion en la fraccion t de un sendero."""
    k = min(max(t, 0), .9999) * (len(pts) - 1); i = int(k); return pts[i] + (pts[i + 1] - pts[i]) * (k - i), uni(pts[i + 1] - pts[i])


class Planta:
    def __init__(s, alto, ancho, semilla, modulo=False):
        s.suelto = False; s.alto, s.ancho, s.modulo, s.rng, s.piezas, s.ramas = alto, ancho, modulo, np.random.default_rng(semilla), {}, []

    def hojas(s, forma, pos, eje, nor, largo, ancho, rgb, tras=.3, flex=.6, curva=0., fija=False):
        """ancho = parte del largo (0..1; en PLACA, 0..4). fija = nunca se quita al alejarse (va la primera)."""
        n = len(pos); lleno = lambda x: np.broadcast_to(np.asarray(x, float), (n,)).copy()
        tres = lambda x: uni(np.broadcast_to(np.asarray(x, float), (n, 3))); s.piezas.setdefault(forma, []).append(dict(pos=np.asarray(pos, float), eje=tres(eje), nor=tres(nor), largo=lleno(largo), ancho=lleno(ancho), rgb=np.broadcast_to(np.asarray(rgb, float), (n, 3)).copy(), tras=lleno(tras), flex=lleno(flex), curva=lleno(curva), fase=s.rng.random(n), fija=np.full(n, fija)))

    def rama(s, pts, r0, r1, f0=0., f1=.3, tipo=0, forma=1.):
        """Tubo a lo largo de pts, de radio r0 a r1. f = cuanto lo mueve el viento."""
        t = np.linspace(0, 1, len(pts)); s.ramas.append(dict(pts=np.asarray(pts, float), r=r1 + (r0 - r1) * (1 - t) ** forma, flex=f0 + (f1 - f0) * t, tipo=tipo)); return pts


# ---------------------------------------------------------------- luz propia
ALT = np.radians([9, 24, 42, 62, 82]); PESO = np.cos(ALT)
DIRS = np.array([[math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)] for i, e in enumerate(ALT) for a in (np.arange(8) + .5 * (i % 2)) * TAU / 8]); PESOS = np.repeat(PESO, 8); PESOS = PESOS / PESOS.sum()
_D = np.c_[np.ones(len(DIRS)), DIRS]; AJUSTE = np.linalg.solve((_D * PESOS[:, None]).T @ _D, (_D * PESOS[:, None]).T)


def hornea(P, area, Q, celda, periodo=0.):
    """P = donde hay hoja y cuantos m2; Q = donde se pregunta. -> cielo que ve (0..1), ajuste (a, bx, by, bz) del sol que llega. periodo: la planta se repite cada tantos metros en X (setos)."""
    lo, hi = np.minimum(P.min(0), Q.min(0)) - celda * 2, np.maximum(P.max(0), Q.max(0)) + celda * 2; c = np.array([celda] * 3)
    if periodo: nx = max(4, round(periodo / celda)); c[0] = periodo / nx; lo[0] = -periodo / 2
    n = np.ceil((hi - lo) / c).astype(int)
    if periodo: n[0] = nx
    def sitio(X):
        i = np.floor((X - lo) / c).astype(int)
        if periodo: i[:, 0] %= n[0]
        return i
    i = np.clip(sitio(P), 0, n - 1); G = np.bincount(np.ravel_multi_index(i.T, n), area, int(n.prod())).reshape(n) / c.prod()
    for eje in range(3):                                                       # un poco borroso: la rejilla no se nota
        if eje == 0 and periodo: a, b = np.roll(G, 1, 0), np.roll(G, -1, 0)
        else: a, b = np.zeros_like(G), np.zeros_like(G); t = [slice(None)] * 3; u = [slice(None)] * 3; t[eje] = slice(1, None); u[eje] = slice(None, -1); a[tuple(t)], b[tuple(u)] = G[tuple(u)], G[tuple(t)]
        G = G * .5 + a * .25 + b * .25
    G = np.pad(G, 1); T = np.empty((len(Q), len(DIRS))); paso = celda; alto = hi[2]
    for k, d in enumerate(DIRS):
        tau = np.zeros(len(Q)); s = paso * .9; lejos = min(np.linalg.norm(hi - lo), (alto - Q[:, 2].min()) / d[2])
        while s < lejos:
            i = sitio(Q + d * s); ok = ((i >= 0) & (i < n)).all(1); i = np.where(ok[:, None], i + 1, 0); tau += G[i[:, 0], i[:, 1], i[:, 2]] * (.5 * paso); s += paso
        T[:, k] = np.exp(-tau)
    return T @ PESOS, T @ AJUSTE.T


# ---------------------------------------------------------------- a numeros para la tarjeta
def _oct(n):
    n = n / (np.abs(n).sum(1, keepdims=True) + 1e-20); s = np.where(n[:, :2] >= 0, 1., -1.); o = np.where(n[:, 2:3] < 0, (1 - np.abs(n[:, 1::-1])) * s, n[:, :2]); return np.round(np.clip(o, -1, 1) * 32767).astype(np.int16).view(np.uint16).astype(np.uint32)


def _u8(x, lo=0., hi=1.): return np.round(np.clip((np.asarray(x, float) - lo) / (hi - lo), 0, 1) * 255).astype(np.uint32)
def _i8(x): return np.round(np.clip(np.asarray(x, float), -1, 1) * 127).astype(np.int8).view(np.uint8).astype(np.uint32)
def _u16(x): return np.round(np.clip(np.asarray(x, float), 0, 1) * 65535).astype(np.uint32)


# m2 de una pieza vista de lado, segun su forma (para la rejilla)
AREA = {AGUJAS: lambda l, a: l * l * a * 1.9, HOJA: lambda l, a: l * l * a * .5, TIRA: lambda l, a: l * l * a * .7, BOLA: lambda l, a: l * l * .8, ABANICO: lambda l, a: l * l * a * 1.1, PLACA: lambda l, a: l * l * a * 4, PLUMA: lambda l, a: l * l * a * 1.7}


def compila(p: Planta, celda, suelo=.25):
    """-> dict con u32 `hojas` (n, 8) y `palos` (m, 4) y los datos de la variante. suelo = cuanto se oscurece junto al suelo."""
    F = sorted(p.piezas); J = {f: {k: np.concatenate([q[k] for q in p.piezas[f]]) for k in p.piezas[f][0]} for f in F}; rng = p.rng
    for f in F:                                                                # orden: las fijas primero, el resto al azar
        o = np.argsort(np.where(J[f]["fija"], -1, rng.random(len(J[f]["pos"])))); J[f] = {k: v[o] for k, v in J[f].items()}
    P = np.concatenate([J[f]["pos"] + J[f]["eje"] * J[f]["largo"][:, None] * (.45 if f != PLACA else 0) for f in F]); area = np.concatenate([AREA[f](J[f]["largo"], J[f]["ancho"]) for f in F])
    if PLACA in F:                                                             # una placa es grande: se reparte por su cara, y tapa del todo
        q = J[PLACA]; s = uni(np.cross(q["eje"], q["nor"])); u, v = [x.ravel() for x in np.meshgrid(np.linspace(-.45, .45, 9), np.linspace(-.45, .45, 9))]
        X = (q["pos"][:, None] + q["eje"][:, None] * (q["largo"][:, None] * u)[..., None] + s[:, None] * ((q["largo"] * q["ancho"] * 4 / 4)[:, None] * v * 4)[..., None]).reshape(-1, 3); P = np.concatenate([P, X]); area = np.concatenate([area, np.repeat(q["largo"] ** 2 * q["ancho"] * 4 * 3 / 81, 81)])
    nodos = np.concatenate([r["pts"] for r in p.ramas]) if p.ramas else np.zeros((0, 3))
    if len(nodos):                                                             # el tronco tambien tapa
        for r in p.ramas:
            if r["r"][0] < .03: continue
            a, b = r["pts"][:-1], r["pts"][1:]; P = np.concatenate([P, (a + b) / 2]); area = np.concatenate([area, np.linalg.norm(b - a, axis=1) * (r["r"][:-1] + r["r"][1:])])
    Q = np.concatenate([J[f]["pos"] + J[f]["eje"] * (J[f]["largo"] * (.55 if f != PLACA else 0))[:, None] + J[f]["nor"] * (.02 if f != PLACA else .13) for f in F] + [nodos]); cielo, sol = hornea(P, area, Q, celda, 1. if p.modulo and not p.suelto else 0.); cielo = cielo * (1 - suelo * np.exp(-np.maximum(Q[:, 2], 0) / .35))
    puntas = np.concatenate([J[f]["pos"] + J[f]["eje"] * (J[f]["largo"] * (.92 if f not in (PLACA, BOLA) else .5))[:, None] - (np.array([0, 0, .8]) * (J[f]["largo"] * J[f]["curva"])[:, None] if f == TIRA else 0) for f in F] + [nodos]); todo = np.concatenate([J[f]["pos"] for f in F] + [nodos]); lo, hi = todo.min(0) - 1e-3, todo.max(0) + 1e-3; size = hi - lo; H, at, grupos = [], 0, []
    for f in F:
        q = J[f]; n = len(q["pos"]); x = _u16((q["pos"] - lo) / size); c, s = cielo[at:at + n], sol[at:at + n]; at += n; w = np.zeros((n, 8), np.uint32)
        w[:, 0] = x[:, 0] | x[:, 1] << 16; w[:, 1] = x[:, 2] | _u16(q["largo"] / 8) << 16; e, m = _oct(q["eje"]), _oct(q["nor"]); w[:, 2] = e[:, 0] | e[:, 1] << 16; w[:, 3] = m[:, 0] | m[:, 1] << 16
        r = _u8(q["rgb"]); w[:, 4] = r[:, 0] | r[:, 1] << 8 | r[:, 2] << 16 | _u8(q["ancho"]) << 24; w[:, 5] = _u8(c) | _u8(q["tras"]) << 8 | _u8(q["flex"]) << 16 | _u8(q["fase"]) << 24
        w[:, 6] = _i8(s[:, 0]) | _i8(s[:, 1]) << 8 | _i8(s[:, 2]) << 16 | _i8(s[:, 3]) << 24; orden = np.where(q["fija"], 0, np.arange(n) / n); w[:, 7] = _u8(q["curva"], -1, 1) | _u8(orden) << 8
        grupos.append(dict(forma=int(f), first=sum(len(h) for h in H), count=n, fijas=int(q["fija"].sum()), lado=float(np.median(q["largo"])))); H.append(w)
    K, cortes = [], []
    if p.ramas:
        ini = np.cumsum([0] + [len(r["pts"]) for r in p.ramas]); orden = sorted(range(len(p.ramas)), key=lambda k: -p.ramas[k]["r"][0]); radio = []
        for k in orden:
            r = p.ramas[k]; m = len(r["pts"]); b = at + ini[k]; x = _u16((r["pts"] - lo) / size); w = np.zeros((m, 4), np.uint32); largo = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r["pts"], axis=0), axis=1))]
            w[:, 0] = x[:, 0] | x[:, 1] << 16; w[:, 1] = x[:, 2] | np.minimum(np.round(r["r"] / .00025), 4095).astype(np.uint32) << 16 | (r["tipo"] & 7) << 28; w[0, 1] |= 1 << 31; s = sol[b:b + m]; w[:, 2] = _u8(r["flex"]) | _u8(cielo[b:b + m]) << 8 | _u16(largo / 32) << 16; w[:, 3] = _i8(s[:, 0]) | _i8(s[:, 1]) << 8 | _i8(s[:, 2]) << 16 | _i8(s[:, 3]) << 24; K.append(w); radio += [r["r"][0]] * m
        radio = np.array(radio); cortes = [int(max((radio >= g).sum(), len(K[0]))) for g in (0, .012, .03, .06)]
    return dict(hojas=np.concatenate(H), palos=np.concatenate(K) if K else np.zeros((0, 4), np.uint32), meta=dict(alto=p.alto, ancho=p.ancho, modulo=int(p.modulo), lo=lo.round(5).tolist(), size=size.round(5).tolist(), radio=float(max(np.hypot(todo[:, 0], todo[:, 1]).max(), np.hypot(puntas[:, 0], puntas[:, 1]).max()) + .03), techo=float(max(hi[2], puntas[:, 2].max())), suelo=float(min(lo[2], puntas[:, 2].min())), grupos=grupos, cortes=cortes))
