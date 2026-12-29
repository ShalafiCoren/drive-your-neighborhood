# -*- coding: utf-8 -*-
"""Las plantas del barrio, una funcion por especie. Cada una devuelve una Planta (planta.py) de tamano corriente; el barrio la estira a la altura y el ancho de cada sitio.
Miradas en fotos de calle de la zona y en pinos, setos y naranjos de la costa de Murcia. Las medidas de hoja y de copa son las corrientes de cada especie."""
import math
import numpy as np
from planta import ABANICO, AGUJAS, AUREO, BOLA, HOJA, PLACA, PLUMA, TAU, TIRA, Planta, bola, color, en, lados, mezcla, sendero, uni

Z = np.array([0, 0, 1.])


def tono(rng, n, a, b, c=None, parte=0.):
    """Color por pieza: entre a y b, y una parte de c."""
    r = mezcla(color(a), color(b), np.clip(rng.normal(.5, .28, n), 0, 1)) * rng.normal(1, .07, (n, 1))
    if c is not None: r = np.where(rng.random((n, 1)) < parte, color(c) * rng.normal(1, .08, (n, 1)), r)
    return np.clip(r, 0, 1)


# ---------------------------------------------------------------- pino carrasco
def _mata_de_agujas(p, centros, hacia, radio, por_mata, largo=(.19, .25)):
    """Matas de brotes en la punta de las ramillas: de cada punta salen en abanico unas cuantas ramitas de medio metro con sus mechones, y mechones sueltos que cierran los huecos. Mas arriba y por fuera."""
    rng = p.rng
    for parte, talla, dentro in ((.20, None, .16), (.72, largo, 1.)):
        k = np.repeat(np.arange(len(centros)), max(2, round(por_mata * parte))); n = len(k); d = bola(rng, n); d[:, 2] = np.where(d[:, 2] < -.35, -d[:, 2] * .6, d[:, 2]); f = rng.random(n) ** .42; r = radio[k] * f * dentro
        pos = centros[k] + d * r[:, None] * [1, 1, .68]; eje = uni(d * (.95 if talla is None else .72) + Z * .92 + hacia[k] * .40 + rng.normal(0, .18, (n, 3))); fuera = uni(d * [1, 1, 1.25] + Z * .35)
        L = radio[k] * rng.uniform(.95, 1.35, n) if talla is None else rng.uniform(*talla, n)
        p.hojas(AGUJAS, pos, eje, fuera, L, .055, tono(rng, n, "5f6b45", "8c9763", "8f7a55", .015) * (.80 + .28 * (f if talla is not None else .85 + 0 * f))[:, None], tras=.25, flex=.75)


def pino(semilla, alto=9., ancho=8., desnudo=.33, ramas=20, pinar=False, borde=False):
    """El tronco se ladea siempre hacia +Y, que es a donde mira el rumbo: asi el barrio elige hacia donde cae. borde: el que da a la calle, con sitio y sol de lado: copa ancha y oscura desde dos metros y pico, y el tronco ladeado."""
    p = Planta(alto, ancho, semilla); rng, R = p.rng, ancho / 2; vuelta, lado = rng.uniform(0, TAU), TAU / 4; inclina = rng.uniform(.05, .16 if not pinar else .10) if not borde else rng.uniform(.09, .20)
    tr = sendero(rng, [0, 0, -.15], [math.cos(lado) * inclina * 2.2, math.sin(lado) * inclina * 2.2, 1], alto * .97, 14, sube=.55, tuerce=.34 if not pinar else .20); r0 = .0205 * alto + .02
    p.rama(tr, r0, .028, 0, .12, tipo=0, forma=.85); p.ramas[-1]["r"][0] *= 1.35; p.ramas[-1]["r"][1] *= 1.06; mc, mh, mr = [], [], []
    for i in range(ramas):
        t = desnudo + (.97 - desnudo) * ((i + rng.uniform(.1, .9)) / ramas) ** .92; q, dq = en(tr, t); u = (t - desnudo) / (1 - desnudo); az = vuelta + i * AUREO + rng.normal(0, .35)
        copa = (math.sin(math.pi * min(u * .82 + .26, 1)) ** .75 if not pinar and not borde else math.sin(math.pi * min(u * .66 + .34, .985)) ** .62 if borde else (1 - u) ** .5 * .75 + .32) * rng.uniform(.72 if not borde else .84, 1.12); L = max(R * copa, .5); cae = math.radians(((78 if not pinar else 66) if not borde else 101) - (52 if not borde else 76) * u + rng.normal(0, 7))
        d = np.array([math.cos(az) * math.sin(cae), math.sin(az) * math.sin(cae), math.cos(cae)]); b = sendero(rng, q, d, L, 8, sube=.42 if not borde else .06 + .4 * u, tuerce=.30); rb = min(.05 + .012 * L, r0 * (1 - t) + .02) * .72; p.rama(b, rb, .012, .10, .45, tipo=1)
        for j in range(int(4 + L * 1.5)):
            s = .34 + .64 * (j + rng.random()) / int(4 + L * 1.5); a, da = en(b, s); h = uni(np.cross(da, Z)) * (1 if j % 2 else -1); l2 = L * rng.uniform(.20, .36) * (1.25 - .6 * s) + .22; c = sendero(rng, a, uni(da * .62 + h * .75 + Z * rng.uniform(.05, .42)), l2, 4, sube=.35, tuerce=.25); p.rama(c, .013, .006, .35, .62, tipo=1)
            for v in (.45, .74, 1.):
                e, de = en(c, v); g = uni(de + rng.normal(0, .55, 3) + Z * .3) * rng.uniform(.10, .30) * (v < 1); mc.append(e + g); mh.append(uni(de + Z * .4)); mr.append(rng.uniform(.30, .46) * (1.12 if v == 1 else .9))
        e, de = en(b, 1.); mc.append(e); mh.append(de); mr.append(.42)
    for v in (.9, .95, 1.): e, de = en(tr, v); mc.append(e + rng.normal(0, .12, 3)); mh.append(Z); mr.append(.44)
    if pinar:                                                                  # ramas secas en el tronco desnudo
        for i in range(9): t = rng.uniform(.16, desnudo); q, _ = en(tr, t); az = rng.uniform(0, TAU); p.rama(sendero(rng, q, [math.cos(az), math.sin(az), rng.uniform(-.1, .5)], rng.uniform(.25, .9), 3, 0, .3), .016, .005, .05, .2, tipo=1)
    for i in rng.choice(len(mc), int(len(mc) * (.55 if not pinar else .35)), replace=False): mc.append(mc[i] + np.array([rng.normal(0, .34), rng.normal(0, .34), rng.uniform(-.42, .66)])); mh.append(mh[i]); mr.append(rng.uniform(.40, .58))      # lo que cierra el hueco entre rama y rama
    n = int(np.clip((31000 if not pinar and not borde else 48000 if borde else 18000) / len(mc), 8, 90)); _mata_de_agujas(p, np.array(mc), np.array(mh), np.array(mr) * (1.08 if not pinar else 1.0), n)
    G, V, W = [], [], []                                                       # las guias: brotes que se empinan sobre cada mata. Son los que le quitan a la copa el borde de coliflor
    for i in rng.choice(len(mc), int(len(mc) * .55), replace=False):
        d = uni(Z * 1.1 + np.asarray(mh[i]) * .45 + rng.normal(0, .16, 3)); q = np.asarray(mc[i]) + rng.normal(0, .12, 3) + Z * mr[i] * .45; s = rng.uniform(.75, 1.3)
        p.rama(np.array([q - d * .22, q + d * .14 * s, q + d * .42 * s]), .006, .002, .4, .7, tipo=1)
        for v, r in ((.10, .15), (.25, .12), (.39, .08)): G.append(q + d * v * s); V.append(d * 2.2); W.append(r)
    _mata_de_agujas(p, np.array(G), np.array(V), np.array(W), 6); return p


# ---------------------------------------------------------------- setos por modulos de 1 m: casan con el siguiente
def _ondas(rng, n=5):
    """Relieve suave que se repite cada metro en x."""
    k = [(int(rng.integers(1, 4)), rng.uniform(1.5, 7), rng.uniform(0, TAU), rng.uniform(.5, 1)) for _ in range(n)]; return lambda x, z: sum(a * np.sin(TAU * i * x + j * z + f) for i, j, f, a in k) / sum(a for *_, a in k)


def _caras(p, por_m2, relieve, metido=.05, remate=0):
    """Puntos en las dos caras y el techo de un seto recortado -> pos, normal, cuanto entra hacia dentro."""
    rng, D, H = p.rng, p.ancho / 2, p.alto; o1, o2, o3 = _ondas(rng), _ondas(rng), _ondas(rng); P, N, M = [], [], []
    for cara, area in ((1, H), (-1, H), (0, 2 * D)):
        n = int(area * por_m2); x = (np.arange(n) * .7548776662 + rng.random()) % 1 - .5; w = (np.arange(n) * .5698402910 + rng.random()) % 1; dentro = np.abs(rng.normal(0, metido, n))
        if cara: z = w * H; y = cara * (D + relieve * (o1 if cara > 0 else o2)(x, z) - dentro - .05 * np.exp(-(H - z) / .06)); P.append(np.c_[x, y, z]); N.append(np.tile([0, cara, 0.], (n, 1)))
        else: y = (w * 2 - 1) * D * .97; P.append(np.c_[x, y, H + relieve * o3(x, y * 3) - dentro - .05 * np.exp(-(D - np.abs(y)) / .06)]); N.append(np.tile(Z, (n, 1)))
        M.append(dentro)
    for cara in (1, -1)[:remate]:                                              # el testero de un seto que acaba
        n = int(H * 2 * D * por_m2); y = ((np.arange(n) * .7548776662 + rng.random()) % 1 * 2 - 1) * D * .97; z = (np.arange(n) * .5698402910 + rng.random()) % 1 * H; dentro = np.abs(rng.normal(0, metido, n)); P.append(np.c_[cara * (.5 + relieve * o3(y, z) - dentro), y, z]); N.append(np.tile([cara, 0, 0.], (n, 1))); M.append(dentro)
    return np.concatenate(P), np.concatenate(N), np.concatenate(M)


def _canto(p, P, N, onda=.06, brotes=9, largo=(.07, .19)):
    """Un seto recortado a mano no acaba en regla: el canto de arriba sube y baja unos centimetros, y asoman brotes nuevos. En las juntas de los modulos la onda es cero, para que casen.
    Mueve P y devuelve los brotes: sitio y eje de cada ramita, a lo largo de varas cortas."""
    rng = p.rng; k = [(i, rng.uniform(0, TAU), rng.uniform(.4, 1)) for i in (1, 2, 3, 5)]; s = sum(a for *_, a in k) * .62
    alta = lambda x: onda * sum(a * np.sin(TAU * i * x + f) for i, f, a in k) / s * np.cos(math.pi * np.clip(x, -.5, .5)) ** .6
    P[:, 2] += alta(P[:, 0]) * np.where(N[:, 2] > .5, 1, np.clip(P[:, 2] / p.alto, 0, 1) ** 5); Q, E = [], []
    for _ in range(brotes):
        x, y = rng.uniform(-.48, .48), rng.uniform(-.92, .92) * p.ancho / 2; L = rng.uniform(*largo); d = uni([rng.normal(0, .22), rng.normal(0, .22) + y * .5, 1]); m = int(4 + L * 42); t = (np.arange(m) + .3) / m; a = np.arange(m) * AUREO + rng.uniform(0, TAU); u, w = lados(d)
        Q.append(np.array([x, y, p.alto + alta(np.array([x]))[0] - .03]) + d * (t * L)[:, None]); E.append(uni(d * .95 + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) * (.85 - .45 * t)[:, None]))
    return np.concatenate(Q), np.concatenate(E)


def _nucleo(p, h, tinta, z0=.02, remate=0):
    """Lo oscuro de dentro, para que no se vea a traves."""
    rng, D, H = p.rng, p.ancho / 2 - h, p.alto - h * .9; P, E, N, L = [], [], [], []
    for cara in (1, -1):
        for x in (-.25, .25):
            for j in range(3): dz = (H - z0) / 3; P.append([x, cara * D, z0 + dz * (j + .5)]); E.append(Z); N.append([0, cara, .12]); L.append((dz, .5))
    for x in (-.25, .25): P.append([x, 0, H]); E.append([0, 1, 0]); N.append(Z); L.append((2 * D, .5))
    for cara in (1, -1)[:remate]:
        for j in range(3): dz = (H - z0) / 3; P.append([cara * (.5 - h), 0, z0 + dz * (j + .5)]); E.append(Z); N.append([cara, 0, .12]); L.append((dz, 2 * D))
    p.suelto = remate > 0; L = np.array(L); p.hojas(PLACA, P, E, N, L[:, 0], L[:, 1] / L[:, 0] / 4, color(tinta) * rng.uniform(.85, 1.15, (len(P), 1)), tras=0, flex=0, fija=True)


def seto_cipres(semilla, remate=0, alto=2.2, ancho=.8):
    p = Planta(alto, ancho, semilla, modulo=True); rng = p.rng; P, N, M = _caras(p, 1150, .030, remate=remate); n = len(P); B, F = _canto(p, P, N); arriba = np.abs(N[:, 2:3]); azar = rng.normal(0, 1, (n, 3))
    eje = uni(N * .42 + Z * 1.25 + azar * .24); nor = uni(N + azar[:, ::-1] * .26 + Z * .15); _nucleo(p, .10, "525e42", remate=remate)
    rgb = tono(rng, n, "4b583c", "616e4a", "76825a", .10) * (1 - np.clip(M / .12, 0, 1) * .45)[:, None]; seca = rng.random(n) < .02; rgb[seca] = color("6a5a42")
    p.hojas(ABANICO, P - eje * .045, eje, nor, rng.uniform(.075, .125, n) * (1 + .10 * arriba[:, 0]), .22, rgb, tras=.12, flex=.10)
    m = len(B); p.hojas(ABANICO, B, F, uni(np.cross(F, rng.normal(0, 1, (m, 3))) + Z * .3), rng.uniform(.045, .075, m), .24, tono(rng, m, "5b6b47", "87955f"), tras=.20, flex=.35); return p


def seto_hoja(semilla, remate=0, alto=1.6, ancho=.8):
    p = Planta(alto, ancho, semilla, modulo=True); rng = p.rng; P, N, M = _caras(p, 1250, .045, .050, remate); n = len(P); B, F = _canto(p, P, N, .05, 8, (.06, .16)); _nucleo(p, .12, "56673c", remate=remate)
    eje = uni(N * .45 + Z * .55 + rng.normal(0, .55, (n, 3))); nor = uni(N * .9 + Z * .35 + rng.normal(0, .42, (n, 3))); rgb = tono(rng, n, "44562f", "6c7f47", "94a362", .14) * (1 - np.clip(M / .16, 0, 1) * .40)[:, None]
    p.hojas(HOJA, P - eje * .03, eje, nor, rng.uniform(.055, .092, n), .50, rgb, tras=.20, flex=.16, curva=.3)
    m = len(B); p.hojas(HOJA, B, F, uni(Z * .8 - F * .3 + rng.normal(0, .3, (m, 3))), rng.uniform(.040, .070, m), .48, tono(rng, m, "6c7f47", "9caa66"), tras=.28, flex=.4, curva=.35); return p


def hiedra(semilla, remate=0, alto=1.2, ancho=.5, tintas=("38482b", "5b6d3e", "8b9a5c"), talla=(.070, .115), nucleo="4b5b34", por=880):
    """Tapa una valla: hojas anchas que miran a la calle, borde de abajo a jirones."""
    p = Planta(alto, ancho, semilla, modulo=True); rng = p.rng; P, N, M = _caras(p, por, .075, .06, remate); o = _ondas(rng); baja = np.abs(N[:, 2]) < .5; P[:, 2] = np.where(baja, P[:, 2] - .22 * (1 - P[:, 2] / alto) * (1.1 + o(P[:, 0], P[:, 1] * 3)), P[:, 2]); n = len(P); _nucleo(p, .15, nucleo, .10, remate)
    eje = uni(-Z * .75 + N * .30 + rng.normal(0, .42, (n, 3)) + N[:, 2:3] * [0, 1.2, 1.]); nor = uni(N * 1.0 + Z * .28 + rng.normal(0, .30, (n, 3))); rgb = tono(rng, n, *tintas, .10) * (1 - np.clip(M / .16, 0, 1) * .40)[:, None]
    p.hojas(HOJA, P - eje * .04, eje, nor, rng.uniform(*talla, n), .86, rgb, tras=.16, flex=.22, curva=.35); return p


def buganvilla(semilla, flor="b13a86", flor2="cf6bab", alto=1.5, ancho=1.4, cuanta=.6, hoja=("5b6634", "808c4a", "a09a62"), denso=1., seca=False, ramos=0):
    """La z = 0 es la coronacion de la tapia. Varas que suben por detras, se arquean y cuelgan hacia la calle (+Y). ramos: la flor, solo en la punta de esas varas."""
    p = Planta(alto, ancho, semilla, modulo=True); rng = p.rng; H = []; E = []; T = []; J = []
    for k in range(30):
        x = ((k + rng.random()) / 30 - .5); q = np.array([x, rng.uniform(-.55, -.05), rng.uniform(-.25, .05)]); d = uni([rng.normal(0, .35), rng.uniform(.10, .95), rng.uniform(.55, 1.25)]); L = rng.uniform(1.0, 2.3) * alto / 1.5; b = sendero(rng, q, d, L, 9, sube=-rng.uniform(1.0, 2.3), tuerce=.35); p.rama(b, .012 if not seca else .020, .003 if not seca else .010, .1, .75 if not seca else .35, tipo=1)
        if seca:                                                             # las varillas, que es lo que queda
            for v in rng.uniform(.25, .98, 7): e, de = en(b, v); p.rama(sendero(rng, e, uni(de + rng.normal(0, .8, 3)), rng.uniform(.18, .5), 4, -.6, .5), .010, .006, .2, .5, tipo=1)
        m = int(L * 150 * denso); s = rng.random(m) ** .72; i = np.minimum((s * 9).astype(int), 8); H.append(b[i] + (b[i + 1] - b[i]) * (s * 9 - i)[:, None]); E.append(uni(b[i + 1] - b[i])); T.append(s); J.append(np.full(m, k))
    P, E, T = np.concatenate(H), np.concatenate(E), np.concatenate(T); n = len(P); ab = bola(rng, n); P = P + ab * rng.uniform(.01, .17 if not seca else .05, n)[:, None]; eje = uni(ab * .7 + E * .5 - Z * .15); nor = uni(ab * .5 + Z * .75 + [0, .35, 0] + rng.normal(0, .35, (n, 3))); es = rng.random(n) < cuanta * np.clip((T - .18) * 1.9, 0, 1) if not ramos else np.isin(np.concatenate(J), (np.arange(ramos) * 30 // ramos + rng.integers(0, 30 // ramos, ramos))) & (T > .52) & (rng.random(n) < cuanta)
    h = ~es; k = int(h.sum()); p.hojas(HOJA, P[h], eje[h], nor[h], rng.uniform(.040, .068, k) * (.72 if seca else 1), .60, tono(rng, k, hoja[0], hoja[1], hoja[2], .12), tras=.22, flex=.45, curva=.5)
    f = np.repeat(np.where(es)[0], 3); k = len(f); a = bola(rng, k); p.hojas(HOJA, P[f] + a * .014, uni(ab[f] * .5 + a * .85), uni(a[:, ::-1] + ab[f] * .6 + Z * .3), rng.uniform(.030, .044, k), .80, tono(rng, k, flor, flor2), tras=.36, flex=.5, curva=.7)
    if seca: return p
    k = int(130 * min(1, denso * 1.2)); q = np.c_[rng.uniform(-.5, .5, k), rng.uniform(-.55, .10, k), rng.uniform(-.12, .40, k) * alto / 1.5]; p.hojas(HOJA, q, bola(rng, k), uni(bola(rng, k) + Z), rng.uniform(.11, .19, k), .8, color(hoja[0]) * .72, tras=.05, flex=.1, fija=True); return p


# ---------------------------------------------------------------- copas redondas
def _copa(rng, n, centro, radios, hueco=.70, lobulos=.15, abajo=.45):
    """Puntos en la cascara de una copa con lobulos -> pos, hacia fuera, 0..1 lo fuera que esta."""
    d = bola(rng, n * 2); d = d[d[:, 2] > -abajo - .25 * rng.random(len(d))][:n]; az, el = np.arctan2(d[:, 1], d[:, 0]), np.arcsin(d[:, 2]); f = rng.uniform(0, TAU, 4); L = np.sin(3 * az + f[0] + 1.5 * el) * np.cos(2.2 * el + f[1]) + .7 * np.sin(5 * az + f[2] - 3 * el) * np.cos(4 * el + f[3])
    r = hueco + (1 - hueco) * rng.random(len(d)) ** .55; return np.asarray(centro) + d * radios * ((1 + lobulos * L) * r)[:, None], uni(d / np.asarray(radios)), (r - hueco) / (1 - hueco)


def _dentro(p, centro, radios, tinta, n=240, talla=.30, capa=0.):
    """Lo oscuro del centro de una copa cerrada: hojas grandes sueltas, que nunca se quitan. capa: pegadas a una bola de ese radio (0..1), para copas recortadas."""
    rng = p.rng; d = bola(rng, n)
    if capa:
        s, m = lados(d); a = rng.uniform(0, TAU, n); e = uni(np.cos(a)[:, None] * s + np.sin(a)[:, None] * m + d * rng.normal(0, .06, n)[:, None]); L = talla * float(np.mean(radios)) * rng.uniform(.8, 1.2, n); q = np.asarray(centro, float) + d * np.asarray(radios, float) * (capa * rng.uniform(.94, 1, n))[:, None]
        p.hojas(HOJA, q - e * L[:, None] * .5, e, uni(d + rng.normal(0, .12, (n, 3))), L, .85, color(tinta) * rng.uniform(.8, 1.2, (n, 1)), tras=0, flex=.05, fija=True); return
    d = bola(rng, n); q = np.asarray(centro, float) + d * np.asarray(radios, float) * (.70 * rng.random(n) ** .40)[:, None]; e = bola(rng, n); L = talla * float(np.mean(radios)) * rng.uniform(.8, 1.3, n)
    p.hojas(HOJA, q - e * L[:, None] * .5, e, uni(d + rng.normal(0, .4, (n, 3))), L, .85, color(tinta) * rng.uniform(.8, 1.2, (n, 1)), tras=.05, flex=.05, fija=True)


def citrico(semilla, alto=3.2, ancho=3., fruta=0, tinta="d98a26", talla=(.066, .080), abierta=False):
    p = Planta(alto, ancho, semilla); rng, R = p.rng, ancho / 2; h0 = alto * .24; tr = sendero(rng, [0, 0, -.05], [rng.normal(0, .08), rng.normal(0, .08), 1], h0 + .15, 3, 0, .10); p.rama(tr, .085, .065, 0, .05, tipo=3); c = np.array([0, 0, alto * .60]); rad = np.array([R, R, alto * .41])
    for i in range(6): az = i * AUREO + rng.normal(0, .3); b = sendero(rng, tr[-1], [math.cos(az) * .75, math.sin(az) * .75, .85], alto * rng.uniform(.34, .50), 5, .25, .3); p.rama(b, .038, .010, .05, .4, tipo=3); [p.rama(sendero(rng, en(b, s)[0], uni(en(b, s)[1] + rng.normal(0, .7, 3)), alto * .16, 3, .2, .3), .012, .004, .3, .5, tipo=1) for s in (.4, .65, .9)]
    n = 23000 if not abierta else 18500; _dentro(p, c, rad * [.86, .86, .86], "303c24", 190, .24); P, N, F = _copa(rng, n, c, rad, .56, .13 if not abierta else .22, .62); n = len(P); eje = uni(N * .5 - Z * .12 + rng.normal(0, .55, (n, 3))); nor = uni(N * .95 + Z * .55 + rng.normal(0, .24, (n, 3)))
    p.hojas(HOJA, P - eje * .03, eje, nor, rng.uniform(.054, .084, n), .52, tono(rng, n, "46572f", "5f703e", "82904f", .07) * (.74 + .30 * F)[:, None], tras=.20, flex=.32, curva=.4)
    if fruta: q = rng.choice(np.where((F > .60) & (P[:, 2] > c[2] - rad[2] * .66))[0], fruta, replace=False); P, N, k = P[q] - N[q] * .012 - Z * .045, N[q], fruta; p.hojas(BOLA, P, Z, N, rng.uniform(*talla, k), 1, color(tinta) * rng.uniform(.85, 1.08, (k, 1)), tras=0, flex=.3)
    return p


def _matas(rng, n, centro, radios, cuantas=26, talla=.42, abajo=.62):
    """Copa hecha de matas: bolas repartidas por la copa y hojas solo por donde asoman -> pos, hacia fuera, 0..1 lo fuera que esta."""
    i = np.arange(cuantas); z = 1 - (1 + abajo) * (i + .5) / cuantas; q = np.sqrt(1 - z * z); az = i * AUREO + rng.normal(0, .25, cuantas); D = np.c_[np.cos(az) * q, np.sin(az) * q, z]; r = talla * rng.uniform(.78, 1.25, cuantas); C = D * (1 - r * rng.uniform(.62, .92, cuantas))[:, None]
    m = int(n * 2.6); k = rng.integers(0, cuantas, m); d = bola(rng, m); f = rng.random(m) ** .5; P = C[k] + d * (r[k] * (.74 + .28 * f))[:, None]; fuera = np.ones(m, bool)
    for j in range(cuantas): fuera &= (k == j) | (((P - C[j]) ** 2).sum(1) > (r[j] * .84) ** 2)
    fuera &= (d * D[k]).sum(1) > -.30; v = np.where(fuera)[0][:n]; hondo = np.clip(((P[v] * P[v]).sum(1) ** .5 - .62) / .42, 0, 1); return np.asarray(centro) + P[v] * radios, uni((d[v] * .75 + D[k[v]] * .45) / np.asarray(radios)), .55 * hondo + .45 * f[v]


def _tambor(rng, n, centro, R, H, hueco=.84, forma=4.5):
    """Copa podada en tambor: plana por arriba y por abajo, con los cantos redondos. R = radio, H = medio alto -> pos, hacia fuera, 0..1 lo fuera que esta."""
    lado = rng.random(n) < 2 * H / (2 * H + R); az = rng.uniform(0, TAU, n); r = np.where(lado, 1, np.sqrt(rng.random(n))); z = np.where(lado, rng.uniform(-1, 1, n), np.where(rng.random(n) < .56, 1., -1.)); k = (r ** forma + np.abs(z) ** forma) ** (-1 / forma); r, z = r * k, z * k
    nor = uni(np.c_[np.cos(az) * r ** (forma - 1) / R, np.sin(az) * r ** (forma - 1) / R, np.sign(z) * np.abs(z) ** (forma - 1) / H]); f = rng.uniform(0, TAU, 3); bulto = 1 + .028 * (np.sin(5 * az + f[0]) * np.cos(4 * z + f[1]) + .7 * np.sin(9 * az + f[2] + 5 * r))      # la tijera no la deja lisa del todo
    q = hueco + (1 - hueco) * rng.random(n) ** .6; return np.asarray(centro) + np.c_[np.cos(az) * r * R, np.sin(az) * r * R, z * H] * (bulto * q)[:, None], nor, (q - hueco) / (1 - hueco)


def _crecida(rng, n, c, R, H, bollo=.26, forma=3.):
    """Copa que se podo hace meses y ha vuelto a crecer: el bulto del tambor, hecho de matas que asoman unas mas que otras, mas ancha por abajo y con el borde de abajo desigual -> pos, hacia fuera, 0..1 lo fuera que esta, centros y direcciones de las matas."""
    b = bollo * max(1, R) ** .4; m = int((TAU * R * R + 2 * TAU * R * H) / (b * b * 1.5)); i = np.arange(m) + .5; z = 1 - 2 * i / m; q = np.sqrt(1 - z * z); az = i * AUREO; D = np.c_[np.cos(az) * q, np.sin(az) * q, z] + rng.normal(0, .05, (m, 3)); q = np.hypot(D[:, 0], D[:, 1]); az = np.arctan2(D[:, 1], D[:, 0]); s = (q ** forma + np.abs(D[:, 2]) ** forma) ** (-1 / forma); q, z = q * s, D[:, 2] * s
    f = rng.uniform(0, TAU, 5); ola = .55 * np.sin(2 * az + f[0]) + .45 * np.sin(3 * az + f[1] + 2 * z) + .35 * np.sin(5 * az + f[2] - 3 * z); q = q * (1 + .07 * ola - .10 * z); z = z + np.where(z < 0, -.16 * (.6 + .5 * np.sin(3 * az + f[3]) + .4 * np.sin(7 * az + f[4])) * q ** 3, .07 * ola)
    r = b * rng.uniform(.75, 1.30, m); N = uni(np.c_[np.cos(az) * q ** (forma - 1) / R, np.sin(az) * q ** (forma - 1) / R, np.sign(z) * np.abs(z) ** (forma - 1) / H]); C = np.c_[np.cos(az) * q * R, np.sin(az) * q * R, z * H] - N * (r * rng.uniform(.55, .95, m))[:, None]
    M = int(n * 7); k = rng.integers(0, m, M); d = bola(rng, M); g = rng.random(M) ** .5; P = C[k] + d * (r[k] * (.72 + .30 * g))[:, None]; fuera = (d * N[k]).sum(1) > -.30
    for a in range(0, M, 4000): e = ((P[a:a + 4000, None] - C[None]) ** 2).sum(-1) < (r * .82) ** 2; e[np.arange(len(e)), k[a:a + 4000]] = False; fuera[a:a + 4000] &= ~e.any(1)
    v = np.where(fuera)[0][:n]; assert len(v) == n, len(v); k, d, g = k[v], d[v], g[v]; return np.asarray(c) + P[v], uni(d * .75 + N[k] * .45), np.clip(.30 * g + .70 * (.35 + .75 * (d * N[k]).sum(1)), 0, 1), np.asarray(c) + C + N * (r * .8)[:, None], N


def ficus(semilla, alto=3., ancho=2., copa=1.3, crece=1.):
    """Ficus de acera: tronco casi blanco y copa cerrada, que podan en tambor (medido en la calle: 2 m de ancho, 1,3 de alto, 1,7 hasta la copa) y vuelve a crecer a matas, con brotes que se salen. Recien podado, con las caras planas, parecia de juguete."""
    p = Planta(alto, ancho, semilla); rng, R, H = p.rng, ancho / 2, copa / 2; h0 = alto - copa; c = np.array([0, 0, h0 + H]); g = .062 + .026 * (R - 1); tr = sendero(rng, [0, 0, -.05], [rng.normal(0, .03), rng.normal(0, .03), 1], h0 + .25, 6, 0, .07); p.rama(tr, g * 1.2, g, 0, .05, tipo=3); p.ramas[-1]["r"][0] *= 1.35
    for i in range(7): az = i * AUREO; p.rama(sendero(rng, tr[-2], [math.cos(az) * .9, math.sin(az) * .9, .55 + .2 * (i % 2)], R * .86, 4, .1, .2), g * .55, .012, .05, .3, tipo=3)
    cara = TAU * R * R + 2 * TAU * R * H; m = int(46 * cara / max(1, R * .8)); P, N, _ = _tambor(rng, m, c, R * .74, H * .66, .96, 3.); s, u = lados(N); a = rng.uniform(0, TAU, m); e = uni(np.cos(a)[:, None] * s + np.sin(a)[:, None] * u); L = rng.uniform(.26, .38, m) * max(1, R * .8) ** .5
    p.hojas(HOJA, P - e * L[:, None] * .5, e, uni(N + rng.normal(0, .12, (m, 3))), L, .85, color("2a3621") * rng.uniform(.8, 1.2, (m, 1)), tras=.08, flex=.05, fija=True)
    n = int(min(620 * cara, 27000)); P, N, F, C, D = _crecida(rng, n, c, R, H); b = .26 * max(1, R) ** .4; k = np.repeat(np.arange(len(C)), 10 if R < 1.3 else 16); m = len(k); e = bola(rng, m); s, u = lados(e); a = rng.uniform(0, TAU, m); v = uni(np.cos(a)[:, None] * s + np.sin(a)[:, None] * u); L = rng.uniform(.13, .23, m) * max(1, R) ** .3
    p.hojas(HOJA, C[k] - D[k] * (b * .82) + e * (b * .62 * rng.random(m) ** .4)[:, None] - v * L[:, None] * .5, v, uni(e * .6 + D[k]), L, .80, color("2f3d25") * rng.uniform(.75, 1.25, (m, 1)), tras=.06, flex=.08)      # lo hondo de cada mata: sin esto, en los anchos se veia una cascara de hojas con una bola oscura dentro
    n = len(P); eje = uni(N * .55 - Z * .10 + rng.normal(0, .45, (n, 3))); nor = uni(N + Z * .30 + rng.normal(0, .30, (n, 3)))
    p.hojas(HOJA, P - eje * .03, eje, nor, rng.uniform(.070, .105, n) * (1 + .10 * (R - 1)), .52, tono(rng, n, "38482a", "5a6c3e", "8b9a58", .10) * (.48 + .62 * F)[:, None], tras=.14, flex=.18, curva=.35)
    k = rng.choice(len(C), min(len(C), int(9 * cara * crece)), replace=False); B, E, V = [], [], []                                                              # los brotes: varas tiernas que se salen, hacia arriba por arriba y colgando por el borde
    for i in k:
        L = rng.uniform(.10, .30) * (1 if D[i, 2] > -.2 else .8); d = uni(D[i] * .75 + Z * (.75 if D[i, 2] > -.2 else -.55) + rng.normal(0, .30, 3)); q = int(3 + L * 32); t = (np.arange(q) + .5) / q; a = np.arange(q) * AUREO + rng.uniform(0, TAU); s, u = lados(d); lado = np.cos(a)[:, None] * s + np.sin(a)[:, None] * u
        B.append(C[i] + d * (t * L)[:, None]); E.append(uni(lado * .85 + d * .65 - Z * .15)); V.append(uni(d * .8 + Z * .5 - lado * .3))
    B, E, V = map(np.concatenate, (B, E, V)); q = len(B); p.hojas(HOJA, B, E, V, rng.uniform(.060, .095, q), .50, tono(rng, q, "44562f", "62763f", "83934f", .12), tras=.20, flex=.35, curva=.35); return p


def ficus_grande(semilla, alto=9.5, ancho=11.):
    """Ficus viejo: tronco liso y claro, ramas gordas abiertas y copa ancha y cerrada de hoja menuda, oscura."""
    p = Planta(alto, ancho, semilla); rng, R = p.rng, ancho / 2; h0 = alto * .25; tr = sendero(rng, [0, 0, -.1], [rng.normal(0, .06), rng.normal(0, .06), 1], h0 + .2, 6, 0, .12); p.rama(tr, .42, .34, 0, .02, tipo=3, forma=.7); p.ramas[-1]["r"][0] *= 1.45; p.ramas[-1]["r"][1] *= 1.12; mc, mh, mr = [], [], []
    for i in range(9):
        az = i * AUREO + rng.normal(0, .25); el = rng.uniform(.35, 1.25); L = R * rng.uniform(.80, 1.02) / max(.75, math.cos(el) + .28); b = sendero(rng, tr[-1] - [0, 0, .10 * (i % 3)], [math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)], min(L, alto * .74), 8, .35, .42); p.rama(b, .17 * rng.uniform(.75, 1.1), .022, .02, .25, tipo=3)
        for s in np.linspace(.30, 1, 10):
            a, da = en(b, s); q = sendero(rng, a, uni(da * .5 + rng.normal(0, .75, 3) + Z * .30), R * rng.uniform(.16, .34), 5, .2, .35); p.rama(q, .034, .007, .08, .4, tipo=3); [(mc.append(en(q, v)[0]), mh.append(en(q, v)[1]), mr.append(rng.uniform(.62, .96) * R / 5.5)) for v in (.45, .78, 1.)]
    mc, mh, mr = np.array(mc), np.array(mh), np.array(mr); por = 176; k = np.repeat(np.arange(len(mc)), por); n = len(k); d = bola(rng, n); d[:, 2] = np.where(d[:, 2] < -.3, -d[:, 2] * .5, d[:, 2]); f = .34 + .66 * rng.random(n) ** .62; P = mc[k] + d * (mr[k] * f)[:, None] * [1.12, 1.12, .80]
    eje = uni(d * .55 + mh[k] * .35 + rng.normal(0, .5, (n, 3)) - Z * .12); nor = uni(d * .6 + Z * .65 + rng.normal(0, .42, (n, 3))); m = 2600; q = rng.integers(0, len(mc), m); e = bola(rng, m); s, u = lados(e); a = rng.uniform(0, TAU, m); v = uni(np.cos(a)[:, None] * s + np.sin(a)[:, None] * u); L = rng.uniform(.16, .27, m); p.hojas(HOJA, mc[q] + e * (mr[q] * rng.uniform(.08, .50, m))[:, None] - v * L[:, None] * .5, v, uni(e + Z * .3), L, .85, color("2f3a24") * rng.uniform(.8, 1.2, (m, 1)), tras=.03, flex=.05, fija=True)      # lo hondo de cada mata, hasta donde empiezan las hojas menudas: sin esto la copa era una cascara con una bola oscura dentro
    p.hojas(HOJA, P, eje, nor, rng.uniform(.070, .108, n), .56, tono(rng, n, "2f3d26", "4d5d38", "7f8d52", .10) * (.70 + .34 * f)[:, None], tras=.12, flex=.25, curva=.35); return p


def arbusto_bola(semilla, alto=1.2, ancho=1.1):
    p = Planta(alto, ancho, semilla); rng = p.rng; c, rad = np.array([0, 0, alto * .51]), np.array([ancho / 2, ancho / 2, alto * .50]); _dentro(p, c, rad, "33402a", 340, .30, .80); P, N, F = _copa(rng, 6400, c, rad, .86, .03, .95); n = len(P); eje = uni(N * .6 + Z * .3 + rng.normal(0, .5, (n, 3))); nor = uni(N + rng.normal(0, .4, (n, 3)))
    p.hojas(HOJA, P - eje * .015, eje, nor, rng.uniform(.034, .054, n), .55, tono(rng, n, "3f4f2d", "647446", "8f9c60", .10) * (.76 + .28 * F)[:, None], tras=.16, flex=.12, curva=.3); return p


def olivo(semilla, alto=4.2, ancho=4.2):
    p = Planta(alto, ancho, semilla); rng, R = p.rng, ancho / 2; tr = sendero(rng, [0, 0, -.05], [rng.normal(0, .25), rng.normal(0, .25), 1], alto * .30, 6, 0, .55); p.rama(tr, .20, .13, 0, .03, tipo=4, forma=.7); p.ramas[-1]["r"][0] *= 1.4; mc, mh, mr = [], [], []
    for i in range(7):
        az = i * AUREO + rng.normal(0, .3); b = sendero(rng, tr[-1] - [0, 0, .1 * (i % 3)], [math.cos(az) * .8, math.sin(az) * .8, rng.uniform(.6, 1.3)], alto * rng.uniform(.44, .62), 7, .15, .55); p.rama(b, .075, .015, .03, .4, tipo=4)
        for s in np.linspace(.35, 1, 9): a, da = en(b, s); q = sendero(rng, a, uni(da * .4 + rng.normal(0, .8, 3) + Z * .25), alto * rng.uniform(.12, .22), 3, -.2, .35); p.rama(q, .011, .004, .3, .6, tipo=1); [(mc.append(en(q, v)[0]), mh.append(en(q, v)[1]), mr.append(rng.uniform(.26, .44))) for v in (.5, 1.)]
    mc, mh, mr = np.array(mc), np.array(mh), np.array(mr); k = np.repeat(np.arange(len(mc)), 46); n = len(k); d = bola(rng, n); P = mc[k] + d * (mr[k] * rng.random(n) ** .45)[:, None] * [1, 1, .9]; eje = uni(d * .6 + mh[k] * .5 + rng.normal(0, .5, (n, 3))); nor = uni(d * .5 + Z * .5 + rng.normal(0, .6, (n, 3)))
    p.hojas(AGUJAS, P, eje, nor, rng.uniform(.14, .20, n), .105, tono(rng, n, "6a745c", "939b82", "b0b69e", .15), tras=.16, flex=.5); return p


def pimentero(semilla, alto=7., ancho=7.):
    """Copa de paraguas y ramillas finas que cuelgan."""
    p = Planta(alto, ancho, semilla); rng, R = p.rng, ancho / 2; tr = sendero(rng, [0, 0, -.1], [rng.normal(0, .18), rng.normal(0, .18), 1], alto * .32, 6, 0, .45); p.rama(tr, .24, .17, 0, .03, tipo=4, forma=.7); p.ramas[-1]["r"][0] *= 1.35; H, E = [], []
    for i in range(9):
        az = i * AUREO + rng.normal(0, .25); L = alto * rng.uniform(.46, .66); b = sendero(rng, tr[-1] - [0, 0, .12 * (i % 3)], [math.cos(az) * .75, math.sin(az) * .75, rng.uniform(.7, 1.5)], L, 8, -.55, .35); p.rama(b, .070, .012, .03, .35, tipo=4)
        for s in np.linspace(.26, 1, 16):
            a, da = en(b, s); q = sendero(rng, a, uni(da * .35 + rng.normal(0, .75, 3) + Z * .55), alto * rng.uniform(.10, .22), 4, -.9, .35); p.rama(q, .014, .005, .3, .6, tipo=1)
            for v in (.08, .17, .26, .35, .44, .53, .62, .71, .80, .90, 1.): e, de = en(q, v); L2 = min(rng.uniform(.8, 2.5) * alto / 7, max(e[2] - rng.uniform(.14, .27) * alto, .25)); m = int(L2 * 12) + 1; w = sendero(rng, e, uni(de * .8 - Z * .1 + rng.normal(0, .35, 3)), L2, 6, -4.2, .30); u = np.linspace(.04, 1, m); j = np.minimum((u * 6).astype(int), 5); H.append(w[j] + (w[j + 1] - w[j]) * (u * 6 - j)[:, None]); E.append(uni(w[j + 1] - w[j]))
    P, E = np.concatenate(H), np.concatenate(E); n = len(P); s, m = lados(E); a = np.arange(n) * 2.4 + rng.normal(0, .5, n); r = np.cos(a)[:, None] * s + np.sin(a)[:, None] * m
    p.hojas(PLUMA, P, uni(E * .95 + r * .42 - Z * .25), uni(r * .6 + Z * .45 + rng.normal(0, .3, (n, 3))), rng.uniform(.15, .25, n), .044, tono(rng, n, "6b7355", "8d9576", "a4aa8c", .10), tras=.22, flex=.85, curva=.25); return p


def cipres(semilla, alto=8., ancho=1.4):
    p = Planta(alto, ancho, semilla); rng, R = p.rng, ancho / 2; p.rama(np.array([[0, 0, -.1], [0, 0, alto * .3], [0, 0, alto * .9]]), .11, .02, 0, .3, tipo=1); n = 8600; z = rng.random(n) ** .92; perfil = lambda z: np.clip(np.minimum((z / .10) ** .55, 1) * (1 - z ** 2.6) ** .62, .02, 1); az = rng.uniform(0, TAU, n); f = rng.uniform(0, TAU, 3); w = 1 + .11 * np.sin(3 * az + f[0] + 5 * z) + .08 * np.sin(5 * az + f[1] - 9 * z); hondo = rng.random(n) ** 1.6 * .28
    r = R * perfil(z) * w * (1 - hondo); N = np.c_[np.cos(az), np.sin(az), np.full(n, .18)]; P = np.c_[np.cos(az) * r, np.sin(az) * r, .12 + z * (alto - .15)]; eje = uni(N * .30 + Z + rng.normal(0, .16, (n, 3))); p.hojas(ABANICO, P, eje, uni(N + rng.normal(0, .25, (n, 3))), rng.uniform(.11, .19, n), .26, tono(rng, n, "343f2b", "505c3f", "67724e", .08) * (1 - hondo * 1.5)[:, None], tras=.10, flex=.18)
    q = np.array([[0, 0, alto * h] for h in (.17, .42, .66)]); [p.hojas(PLACA, q, Z, D, alto * .27, np.array([R * 1.1, R * 1.2, R * .85]) / (alto * .27) / 4, color("1f281a"), tras=0, flex=0, fija=True) for D in ([1., 0, 0], [0, 1., 0])]; return p


def adelfa(semilla, flor="cf7d97", flor2="e2a9b8", alto=2.2, ancho=2.2):
    p = Planta(alto, ancho, semilla); rng, R = p.rng, ancho / 2; P, E, U, V = [], [], [], []
    for i in range(26):
        az = i * AUREO; ab = rng.random() ** .6; b = sendero(rng, [math.cos(az) * .12, math.sin(az) * .12, 0], [math.cos(az) * ab * .75, math.sin(az) * ab * .75, 1], alto * rng.uniform(.78, 1.0), 6, -.10, .22); p.rama(b, .016, .006, .02, .5, tipo=1); s = np.linspace(.22, 1, 92); j = np.minimum((s * 6).astype(int), 5); P.append(b[j] + (b[j + 1] - b[j]) * (s * 6 - j)[:, None]); E.append(uni(b[j + 1] - b[j])); U.append(s); V.append(b[-1])
    P, E = np.concatenate(P), np.concatenate(E); n = len(P); s, m = lados(E); a = np.arange(n) * 2.1 + rng.normal(0, .3, n); r = np.cos(a)[:, None] * s + np.sin(a)[:, None] * m; P = P + r * rng.uniform(0, .16, n)[:, None]; p.hojas(HOJA, P, uni(E * .7 + r * .75), uni(Z * .8 + r * .3 + rng.normal(0, .3, (n, 3))), rng.uniform(.10, .155, n), .19, tono(rng, n, "4a5b38", "738455", "98a474", .10), tras=.18, flex=.45, curva=.35)
    V = np.array(V); k = np.repeat(np.arange(len(V)), 34); f = len(k); d = bola(rng, f); d[:, 2] = np.abs(d[:, 2]) * .8; p.hojas(HOJA, V[k] + d * rng.uniform(.03, .13, f)[:, None], uni(d + rng.normal(0, .4, (f, 3))), uni(d + Z * .5), rng.uniform(.035, .055, f), .85, tono(rng, f, flor, flor2), tras=.35, flex=.55, curva=.2); return p


# ---------------------------------------------------------------- palmeras
def _palma(p, base, az, cae, arquea, largo, pares, lf, grueso, a, b, uve=.45, raquis=.022, pende=.22, salida=.14, parte=None):
    """Hoja de palmera: cae = angulo con la vertical al salir, arquea = lo que se dobla hasta la punta."""
    arquea += .45 * max(0, .85 - cae); rng = p.rng; m = 9; t = np.linspace(0, 1, m + 1); g = cae + arquea * t ** 1.35      # las que salen empinadas se vencen mas: si no, una suelta hacia de aguja de campanario
    h = np.array([math.cos(az), math.sin(az), 0]); d = np.sin(g)[:, None] * h + np.cos(g)[:, None] * Z; q = np.asarray(base) + np.r_[[np.zeros(3)], np.cumsum((d[:-1] + d[1:]) * .5 * largo / m, 0)]; p.rama(q, raquis, .004, .10, .85, tipo=1)
    s = np.repeat(np.linspace(salida, .985, pares), 2) + rng.normal(0, .15 / pares, pares * 2); z = np.tile([1., -1], pares)[:, None]; k = np.clip(s, 0, .999) * m; i = k.astype(int); T = uni(q[i + 1] - q[i]); P = q[i] + (q[i + 1] - q[i]) * (k - i)[:, None]; S = np.tile([-h[1], h[0], 0], (len(s), 1)); U = np.cross(T, S); U *= np.where(U[:, 2:3] < 0, -1, 1) if cae < 1.6 else 1
    L = lf * np.clip(np.sin(math.pi * np.clip(s * .84 + .13, 0, 1)), .05, 1) ** .55 * rng.uniform(.9, 1.1, len(s)); eje = uni(T * (.55 + .5 * s[:, None]) + S * z * .80 + U * uve + rng.normal(0, .07, (len(s), 3))); p.hojas(TIRA, P, eje, uni(U - S * z * uve * .8), L, np.clip(grueso / L, 0, 1), tono(rng, len(s), a, b) * (parte if parte is not None else 1), tras=.24, flex=np.clip(.25 + .6 * s, 0, 1), curva=pende)


def _botas(p, tr, desde, hasta, fila, hueco, largo, ancho, abre, a, b, pina=0.):
    """Los tocones de las hojas cortadas, en espiral por todo el tronco: de cerca salen, y entre ellos queda el rombo oscuro. fila: metros de una vuelta a la siguiente. hueco: metros entre dos vecinos. pina: metros de arriba en que son mas largos y se abren."""
    rng = p.rng; r = p.ramas[0]; q, R = r["pts"], r["r"]; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); H = [desde]
    while H[-1] < hasta: H.append(H[-1] + fila * hueco / (TAU * np.interp(H[-1], s, R)))
    H = np.array(H[:-1]); n = len(H); az = np.arange(n) * AUREO + rng.normal(0, .10, n); H = H + rng.normal(0, fila * .10, n); rad = np.c_[np.cos(az), np.sin(az), 0 * az]; c = np.stack([np.interp(H, s, q[:, k]) for k in range(3)], 1); arriba = np.clip((H - (hasta - pina)) / max(pina, 1e-6), 0, 1) if pina else 0 * H
    an = abre * rng.uniform(.65, 1.35, n) + .30 * arriba; e = Z * np.cos(an)[:, None] + rad * np.sin(an)[:, None] + np.c_[-np.sin(az), np.cos(az), 0 * az] * rng.normal(0, .10, n)[:, None]; L = largo * rng.uniform(.72, 1.22, n) * (1 + .9 * arriba)
    p.hojas(HOJA, c + rad * (np.interp(H, s, R) - .012)[:, None], e, uni(rad + Z * .25), L, np.clip(ancho / largo * rng.uniform(.85, 1.15, n) / (1 + .5 * arriba), 0, 1), tono(rng, n, a, b) * rng.uniform(.80, 1.12, (n, 1)), tras=0, flex=0, curva=-.12)


def datilera(semilla, alto=10., ancho=6.5):
    p = Planta(alto, ancho, semilla); rng = p.rng; h = alto - ancho * .33; tr = sendero(rng, [0, 0, -.1], [rng.normal(0, .03), rng.normal(0, .03), 1], h, 12, .1, .05); p.rama(tr, .215, .185, 0, .10, tipo=2, forma=.4); p.ramas[-1]["r"][0] *= 1.25; p.ramas[-1]["r"][-2:] *= 1.30; _botas(p, tr, .10, h + .02, .105, .135, .20, .135, .34, "8d7355", "b89d7b", pina=1.1); c = tr[-1]; L = ancho * .56
    for i in range(50): u = (i + .5) / 50; _palma(p, c + [0, 0, .12 - u * .45], i * AUREO + rng.normal(0, .18), max(.18, .16 + 1.50 * u ** .85 + rng.normal(0, .12) * min(1, .3 + 2 * u)), max(.50, .62 + .38 * u + rng.normal(0, .12)), L * rng.uniform(.80, 1.06) * (.56 + .44 * min(u * 2.5, 1)), 54, .50, .030, "66705a" if u < .85 else "7f7c5e", "8d967c" if u < .85 else "a09a74")
    for i in range(9): _palma(p, c - [0, 0, .5], i * AUREO * 1.7, 2.35 + rng.normal(0, .12), .35, L * .55, 18, .28, .022, "8a7450", "a89068", raquis=.016)
    return p


def canaria(semilla, alto=8., ancho=8.):
    p = Planta(alto, ancho, semilla); rng = p.rng; h = alto - ancho * .30; tr = sendero(rng, [0, 0, -.1], [0, 0, 1], h, 10, .1, .02); p.rama(tr, .40, .36, 0, .06, tipo=2, forma=.4); p.ramas[-1]["r"][0] *= 1.2; p.ramas[-1]["r"][-3:] *= [1.20, 1.45, 1.15]; _botas(p, tr, .10, h + .02, .105, .20, .19, .185, .22, "86694a", "b2926c", pina=1.0); c = tr[-1]; L = ancho * .57
    for i in range(72): u = (i + .5) / 72; _palma(p, c + [0, 0, .20 - u * .70], i * AUREO + rng.normal(0, .16), max(.16, .12 + 1.56 * u ** .85 + rng.normal(0, .11) * min(1, .3 + 2 * u)), max(.60, .74 + .26 * u + rng.normal(0, .11)), L * rng.uniform(.82, 1.06) * (.50 + .50 * min(u * 2.5, 1)), 60, .58, .034, "46552f", "74844e", uve=.34, raquis=.026, pende=.50)
    return p


def washingtonia(semilla, alto=11., ancho=3.6, falda=30, cae=1.):
    """Palmera de abanico: tronco fino con los tocones de las hojas viejas en rombos, copa pequena y abierta. La baja (la excelsa) tiene el tronco peludo y no los lleva. falda: cuantas hojas secas lleva colgando en collar bajo la copa, a lo largo de `cae` metros."""
    p = Planta(alto, ancho, semilla); rng = p.rng; h = alto - ancho * .40; tr = sendero(rng, [0, 0, -.1], [rng.normal(0, .02), rng.normal(0, .02), 1], h, 12, .1, .04); p.rama(tr, .165, .115, 0, .16, tipo=2, forma=.8); p.ramas[-1]["r"][0] *= 1.5; p.ramas[-1]["r"][-1] *= 1.25; c = tr[-1]; pelo = alto < 6
    if not pelo: _botas(p, tr, .06, h - .05, .100, .115, .175, .125, .30, "86654b", "bd9d7c")
    def abanico(az, cae, tallo, r, a, b, base, pende, m=26, abre=1.45):
        hd = np.array([math.cos(az), math.sin(az), 0]); d = math.sin(cae) * hd + math.cos(cae) * Z; q = base + d * tallo; p.rama(np.array([base, base + d * tallo * .5, q]), .014, .008, .2, .6, tipo=1); S = np.array([-hd[1], hd[0], 0]); U = np.cross(S, d); g = np.linspace(-abre, abre, m); eje = np.cos(g)[:, None] * d + np.sin(g)[:, None] * S + rng.normal(0, .04, (m, 3)) + U * .12; p.hojas(TIRA, np.tile(q, (m, 1)), eje, np.tile(U, (m, 1)), r * (1 - .20 * np.abs(g) / abre) * rng.uniform(.9, 1.05, m), .070, tono(rng, m, a, b), tras=.24, flex=.75, curva=pende)
    for i in range(23): u = (i + .5) / 23; abanico(i * AUREO, .12 + 1.62 * u ** .85, ancho * .27, ancho * .23, "56673a", "82925a", c + [0, 0, .12 - .25 * u], .20 + .30 * u)
    for i in range(falda): u = (i + .5) / falda; abanico(i * AUREO, 2.62 + rng.normal(0, .10), ancho * .05, .40 + .10 * rng.random(), "8b7756", "ab9670", c - [0, 0, .12 + u * max(cae - .45, .05)], .20, 14, .9)
    return p


def pindo(semilla, alto=7., ancho=4.6):
    """Pindo: tronco liso y gris con su capitel verde, y hojas largas y plumosas que se vencen."""
    p = Planta(alto, ancho, semilla); rng = p.rng; h = alto - ancho * .40; tr = sendero(rng, [0, 0, -.1], [rng.normal(0, .02), rng.normal(0, .02), 1], h, 10, .1, .03); p.rama(tr, .16, .115, 0, .12, tipo=3); c = tr[-1]; p.rama(np.array([c, c + [0, 0, .35], c + [0, 0, .75]]), .115, .05, .12, .2, tipo=1); L = ancho * .60
    for i in range(17): u = (i + .5) / 17; _palma(p, c + [0, 0, .62 - u * .42], i * AUREO, .20 + 1.12 * u + rng.normal(0, .07), 1.20 + .40 * u + rng.normal(0, .08), L * rng.uniform(.9, 1.08), 66, .44, .021, "4a5c36", "7b8e54", uve=.16, raquis=.016, pende=.62)
    return p


def cardon(semilla, alto=3.2, ancho=1.2):
    """Cactus de columnas."""
    p = Planta(alto, ancho, semilla); rng = p.rng; Q, N = [], []
    for i in range(8):
        az = i * AUREO + rng.normal(0, .3); r = ancho * rng.uniform(.06, .34) * (i > 0); h = alto * (1 if i == 0 else rng.uniform(.45, .92)); q = sendero(rng, [math.cos(az) * r * .5, math.sin(az) * r * .5, -.05], [math.cos(az) * .22 * (i > 0), math.sin(az) * .22 * (i > 0), 1], h, 8, .8, .05); p.rama(q, .080, .066, 0, .02, tipo=3); p.ramas[-1]["r"][-1] = .018
        for k in range(5):
            a = k / 5 * TAU; d = np.array([math.cos(a), math.sin(a), 0]); s = rng.random(26) * .97; j = np.minimum((s * 8).astype(int), 7); Q.append(q[j] + (q[j + 1] - q[j]) * (s * 8 - j)[:, None] + d * .070); N.append(np.tile(d, (26, 1)))
    Q, N = np.concatenate(Q), np.concatenate(N); n = len(Q); p.hojas(HOJA, Q, uni(N * .8 + rng.normal(0, .6, (n, 3))), uni(rng.normal(0, 1, (n, 3)) + N), rng.uniform(.022, .038, n), .28, tono(rng, n, "b9ab86", "d9cfae"), tras=.2, flex=.02); return p


def cheflera(semilla, alto=3.8, ancho=2.8):
    """Cheflera: varios troncos finos y manojos de hojas grandes en sombrilla."""
    p = Planta(alto, ancho, semilla); rng, R = p.rng, ancho / 2; c = np.array([0, 0, alto * .62]); rad = np.array([R, R, alto * .38])
    for i in range(4): az = i * AUREO; p.rama(sendero(rng, [math.cos(az) * .08, math.sin(az) * .08, -.05], [math.cos(az) * .30, math.sin(az) * .30, 1], alto * rng.uniform(.62, .85), 7, .3, .12), .050, .020, 0, .2, tipo=3)
    P, N, F = _copa(rng, 640, c, rad, .52, .14, .75); n = len(P); m = 9; g = np.tile(np.arange(m) / m * TAU, n) + np.repeat(rng.uniform(0, TAU, n), m); s, t = lados(uni(N * .55 + Z * .8)); s, t = np.repeat(s, m, 0), np.repeat(t, m, 0); U = np.repeat(uni(N * .55 + Z * .8), m, 0); eje = uni(np.cos(g)[:, None] * s + np.sin(g)[:, None] * t - U * .42); q = np.repeat(P, m, 0) + eje * .03; k = len(q)
    _dentro(p, c, rad * .8, "26351c", 160, .34); p.hojas(HOJA, q, eje, uni(U + eje * .35), rng.uniform(.15, .23, k), .36, tono(rng, k, "35502a", "5f7d40", "8fa65e", .08) * (.70 + .34 * np.repeat(F, m))[:, None], tras=.20, flex=.35, curva=.45); return p


def cica(semilla, alto=1.3, ancho=2.):
    p = Planta(alto, ancho, semilla); rng = p.rng; h = alto * .34; p.rama(np.array([[0, 0, -.03], [0, 0, h * .5], [0, 0, h]]), .14, .13, 0, 0, tipo=2)
    for i in range(46): u = (i + .5) / 46; _palma(p, [0, 0, h + .03 - .08 * u], i * AUREO, .30 + 1.05 * u + rng.normal(0, .04), .75 + .35 * u, ancho * .58 * rng.uniform(.9, 1.05), 44, .135, .0085, "36482a", "5a6d40", uve=.30, raquis=.007, pende=.08, salida=.10)
    return p


def yuca(semilla, alto=1.6, ancho=2.4):
    """Penacho de hojas duras y largas que salen del suelo, sin tronco."""
    p = Planta(alto, ancho, semilla); rng = p.rng
    for x, y, z, L, n in ((0, 0, .10, 1., 62), (ancho * .13, .10, .22, .92, 46), (-ancho * .12, -.08, .18, .88, 42)):
        i = np.arange(n); u = (i + .5) / n; az = i * AUREO + rng.normal(0, .12, n); cae = .10 + 1.38 * u ** .9 + rng.normal(0, .05, n); d = np.c_[np.cos(az) * np.sin(cae), np.sin(az) * np.sin(cae), np.cos(cae)]; l = L * alto * rng.uniform(.62, .80, n) * (1 - .18 * u)
        p.hojas(TIRA, np.array([x, y, z]) + d * .05, d, uni(np.c_[-np.cos(az) * np.cos(cae), -np.sin(az) * np.cos(cae), np.sin(cae)]), l, .062 / l, tono(rng, n, "5b6a47", "8c9a70", "a9a273", .12) * (1 - .25 * u)[:, None], tras=.10, flex=.12, curva=.07)
    return p


def morera(semilla, alto=5., ancho=4.7):
    """Morera de acera en invierno: tronco corto y claro, cruz a dos metros y ramas finas sin hoja."""
    p = Planta(alto, ancho, semilla); rng, R = p.rng, ancho / 2; h0 = alto * .42; tr = sendero(rng, [0, 0, -.05], [rng.normal(0, .05), rng.normal(0, .05), 1], h0 + .1, 5, 0, .08); p.rama(tr, .115, .10, 0, .03, tipo=3); Q = []
    for i in range(7):
        az = i * AUREO + rng.normal(0, .3); b = sendero(rng, tr[-1], [math.cos(az) * .85, math.sin(az) * .85, rng.uniform(.7, 1.4)], R * rng.uniform(1.0, 1.25), 7, .55, .22); p.rama(b, .046, .013, .03, .3, tipo=3)
        for j in range(9):
            s = .22 + .78 * (j + rng.random()) / 9; a, da = en(b, s); q = sendero(rng, a, uni(da * .8 + rng.normal(0, .55, 3) + Z * .5), R * rng.uniform(.35, .75) * (1.2 - .5 * s), 5, .5, .2); p.rama(q, .013, .005, .1, .5, tipo=1); Q.append(q[-1])
            for v in (.35, .6, .85): e, de = en(q, v); w = sendero(rng, e, uni(de + rng.normal(0, .55, 3)), R * rng.uniform(.12, .32), 3, .4, .2); p.rama(w, .006, .003, .2, .7, tipo=1); Q.append(w[-1])
    Q = np.array(Q); k = np.repeat(np.arange(len(Q)), 2); n = len(k); d = bola(rng, n); p.hojas(HOJA, Q[k] + d * .04, uni(d - Z * .8), uni(d[:, ::-1] + Z * .3), rng.uniform(.03, .07, n), .7, tono(rng, n, "7d6a46", "a08c58"), tras=.25, flex=.6, curva=.5); return p


def platanera(semilla, alto=2.6, ancho=2.6):
    p = Planta(alto, ancho, semilla); rng = p.rng; h = alto * .42; p.rama(np.array([[0, 0, -.03], [0, 0, h * .5], [0, 0, h]]), .10, .06, 0, .05, tipo=3)
    for i in range(11):
        u = (i + .5) / 11; az = i * AUREO + rng.normal(0, .2); cae = .20 + 1.15 * u; d = np.array([math.cos(az) * math.sin(cae), math.sin(az) * math.sin(cae), math.cos(cae)]); b = sendero(rng, [0, 0, h], d, ancho * .56, 6, -1.1, .05); p.rama(b, .022, .006, .1, .6, tipo=1)
        t = uni(b[1:] - b[:-1]); s = np.repeat(np.linspace(.08, .97, 15), 2); z = np.tile([1., -1.], 15)[:, None]; k = np.clip(s, 0, .999) * 6; j = k.astype(int); S = np.array([-math.sin(az), math.cos(az), 0.]); P = b[j] + (b[j + 1] - b[j]) * (k - j)[:, None]; L = ancho * .13 * np.sin(math.pi * np.clip(s * .9 + .08, 0, 1)) ** .5 + .02
        p.hojas(TIRA, P, uni(S * z + t[j] * .30 - Z * .12), uni(np.cross(t[j], S) * np.sign(np.cross(t[j], S)[:, 2:3] + 1e-9)), L, .62, tono(rng, 30, "6f8c38", "93b04e"), tras=.35, flex=.6, curva=.12)
    return p


# ---------------------------------------------------------------- lo que crece solo
def matojo(semilla, alto=.6, ancho=.9):
    p = Planta(alto, ancho, semilla); rng = p.rng; n = 170; az = rng.uniform(0, TAU, n); ab = rng.random(n) ** .7; d = np.c_[np.cos(az) * ab, np.sin(az) * ab, np.full(n, .55)]; r = rng.random(n) ** .5 * ancho * .22; L = rng.uniform(.55, 1.05, n) * alto; p.hojas(TIRA, np.c_[np.cos(az) * r, np.sin(az) * r, np.zeros(n)], d, uni(np.c_[np.cos(az), np.sin(az), np.full(n, .6)]), L, .022, tono(rng, n, "8f845f", "b5a67c", "77805a", .22), tras=.25, flex=.5, curva=.10)
    k = 230; i = rng.integers(0, n, k); u = rng.uniform(.35, 1, k); P = np.c_[np.cos(az) * r, np.sin(az) * r, np.zeros(n)][i] + uni(d)[i] * (L[i] * u)[:, None]; q = bola(rng, k); p.hojas(HOJA, P, uni(q + Z * .5), uni(q[:, ::-1] + Z * .5), rng.uniform(.018, .040, k), .40, tono(rng, k, "84805a", "aca47c", "6f7b52", .3), tras=.25, flex=.5); return p


def hierba(semilla, alto=.35, ancho=.6):
    p = Planta(alto, ancho, semilla); rng = p.rng; n = 120; az = rng.uniform(0, TAU, n); ab = rng.random(n); r = rng.random(n) ** .6 * ancho * .36; P = np.c_[np.cos(az) * r, np.sin(az) * r, np.full(n, -.01)]; p.hojas(TIRA, P, np.c_[np.cos(az) * ab * .7, np.sin(az) * ab * .7, np.ones(n)], np.c_[np.cos(az), np.sin(az), np.full(n, .7)], rng.uniform(.45, 1.05, n) * alto, .034, tono(rng, n, "7f8455", "a7a271", "bdb083", .25), tras=.30, flex=.6, curva=.28); return p


def brote(semilla, tipo, alto, ancho):
    """Hierba de un palmo, de la junta del bordillo y del pie de las tapias: tres o cuatro laminas dibujadas (mechones.py), abiertas hacia fuera; ocho triangulos. tipo: 0 graminea seca, 1 graminea a medio secar, 2 malva, 3 cardo.
    La lamina va en `curva`, de cuatro en cuatro: es el numero que lee verde.wgsl."""
    p = Planta(alto, ancho, semilla); rng = p.rng; uno = [20, 22, 24, 26][tipo]; techo = [None, None, 28, 29][tipo]; n = 3 if techo else 4; tinta = color(["b5a56f", "6c7844", "5f7038", "71805a"][tipo]); az = rng.uniform(0, TAU) + np.arange(n) * math.pi / n + rng.normal(0, .14, n); vence = rng.uniform(.10, .26, n) * np.where(np.arange(n) % 2, 1, -1)
    s = np.c_[np.cos(az), np.sin(az), 0 * az]; l = np.c_[-np.sin(az), np.cos(az), 0 * az]; e = l * np.sin(vence)[:, None] + Z * np.cos(vence)[:, None]; capa = uno + (np.arange(n) + semilla) % 2; L = alto * rng.uniform(.90, 1.08, n)
    p.hojas(HOJA, l * (np.sin(vence) * alto * .22)[:, None] - Z * .004, e, np.cross(s, e), L, ancho / alto / 2, np.tile(tinta, (n, 1)) * rng.uniform(.90, 1.10, (n, 1)), tras=.30, flex=.25, curva=capa * 4 / 127.5 - 1, fija=True)
    if techo: a = rng.uniform(0, TAU); d = np.array([[math.cos(a), math.sin(a), 0.]]); p.hojas(HOJA, -d * ancho * .47 + Z * alto * .16, d + Z * .06, Z - d * .06, ancho * .94, .5, tinta[None], tras=.25, flex=.1, curva=techo * 4 / 127.5 - 1, fija=True)
    return p


# ---------------------------------------------------------------- lista: numero, variantes, tintes por tono (0 y 1), corteza, viento, desde donde pasa a ser un dibujo
CORTEZA_PINO = ("6f6157", "877f77")                                          # al pie, pardo rojizo; arriba, gris ceniza
LISTA = {
    0: dict(hace=[lambda: pino(11), lambda: pino(12, 8.6, 8.4, .28, 19), lambda: pino(13, 9.6, 7.4, .38, 21)], celda=.24, tinte=((1.12, 1.08, .92), (.80, .88, .86)), corteza=CORTEZA_PINO, viento=1., dibujo=105),
    1: dict(hace=[lambda: pino(21, 10., 6.0, .56, 15, True), lambda: pino(22, 10.4, 5.6, .60, 14, True), lambda: pino(23, 9.4, 6.4, .52, 16, True), lambda: pino(24, 10., 5.4, .62, 13, True)], celda=.24, tinte=((1.10, 1.07, .92), (.78, .86, .85)), corteza=CORTEZA_PINO, viento=1., dibujo=95),
    25: dict(hace=[lambda: pino(251, 10.5, 8.2, .22, 28, borde=True), lambda: pino(252, 11., 8.6, .21, 29, borde=True), lambda: pino(253, 9.6, 7.4, .28, 26, borde=True), lambda: pino(254, 10., 7.8, .25, 27, borde=True)], celda=.24, tinte=((1.10, 1.10, 1.0), (.84, .90, .90)), corteza=("6e635a", "857d75"), viento=1., dibujo=110),
    2: dict(hace=[lambda: seto_cipres(31), lambda: seto_cipres(32), lambda: seto_cipres(33), lambda: seto_cipres(34, 1), lambda: seto_cipres(35, 2)], remate=[0, 0, 0, 1, 2], celda=.07, tinte=((1.16, 1.12, 1.0), (.80, .88, .86)), corteza=("6b5a48", "6b5a48"), viento=.25, dibujo=0),
    3: dict(hace=[lambda: seto_hoja(41), lambda: seto_hoja(42), lambda: seto_hoja(43), lambda: seto_hoja(44, 1), lambda: seto_hoja(45, 2)], remate=[0, 0, 0, 1, 2], celda=.07, tinte=((1.14, 1.12, .95), (.82, .90, .86)), corteza=("6b5a48", "6b5a48"), viento=.4, dibujo=0),
    4: dict(hace=[lambda: hiedra(51), lambda: hiedra(52), lambda: hiedra(53), lambda: hiedra(54, 1), lambda: hiedra(55, 2)], remate=[0, 0, 0, 1, 2], celda=.07, tinte=((1.14, 1.12, .95), (.82, .90, .86)), corteza=("6b5a48", "6b5a48"), viento=.5, dibujo=0),
    5: dict(hace=[lambda: buganvilla(61, "a93a80", "c768a8", cuanta=.30, denso=1.35), lambda: buganvilla(62, "a93a80", "c768a8", cuanta=.38, denso=1.35), lambda: buganvilla(63, "84428c", "a970b0", cuanta=.28, denso=1.35), lambda: buganvilla(64, "84428c", "a970b0", cuanta=.36, denso=1.35), lambda: buganvilla(65, "a03c48", "bd6a64", cuanta=.30, denso=1.35)], celda=.09, tinte=((1., 1., 1.), (1., 1., 1.)), corteza=("7a6a55", "7a6a55"), viento=1., dibujo=0, fino=2.6, tonos=[(0, .55)] * 2 + [(.55, .92)] * 2 + [(.92, 1.01)]),
    6: dict(hace=[lambda: citrico(71), lambda: citrico(72, fruta=70), lambda: citrico(73, fruta=60), lambda: citrico(74, fruta=190)], celda=.12, tinte=((1.56, 1.30, 1.0), (1.38, 1.17, .93)), corteza=("7d7466", "7d7466"), viento=.8, dibujo=60, fino=1.7, tonos=[(0, .15), (.15, .65), (.15, .65), (.65, 1.01)]),      # el tinte, del verde medido en la calle: mas amarillo y mas claro
    7: dict(hace=[lambda: citrico(76, 3.2, 3.2, 0, abierta=True), lambda: citrico(77, 3.2, 3.2, 60, "dcc43c", (.060, .078), True), lambda: citrico(78, 3.2, 3.2, 150, "dcc43c", (.060, .078), True)], celda=.12, tinte=((1.70, 1.42, 1.06), (1.54, 1.30, .98)), corteza=("7d7466", "7d7466"), viento=.8, dibujo=60, fino=1.7, tonos=[(0, .15), (.15, .65), (.65, 1.01)]),
    8: dict(hace=[lambda: datilera(81), lambda: datilera(82)], celda=.24, tinte=((.92, .96, 1.0), (1.02, 1.08, .90)), corteza=("54473b", "5f5144"), viento=1., dibujo=105),
    9: dict(hace=[lambda: canaria(91), lambda: canaria(92)], celda=.24, tinte=((1.10, 1.08, .92), (.86, .92, .86)), corteza=("54473b", "5f5144"), viento=.8, dibujo=110),
    10: dict(hace=[lambda: cica(101), lambda: cica(102)], celda=.08, tinte=((1.12, 1.10, .95), (.88, .94, .88)), corteza=("6e5f4c", "6e5f4c"), viento=.3, dibujo=45),
    11: dict(hace=[lambda: pimentero(111), lambda: pimentero(112)], celda=.22, tinte=((1.10, 1.08, .92), (.84, .92, .84)), corteza=("776959", "7f705e"), viento=1.2, dibujo=95),
    12: dict(hace=[lambda: olivo(121), lambda: olivo(122)], celda=.15, tinte=((1.05, 1.04, 1.04), (.92, 1.02, .82)), corteza=("827a6e", "8a8274"), viento=.9, dibujo=70),
    13: dict(hace=[lambda: ficus(131), lambda: ficus(132, 3.2, 2.2, 1.4), lambda: ficus(133, 3.7, 3.4, 1.7), lambda: ficus(134, 3.8, 5.4, 1.8)], celda=.13, tinte=((1.12, 1.10, .92), (.84, .92, .88)), corteza=("d2cbbd", "c8c1b3"), viento=.5, dibujo=70),
    14: dict(hace=[lambda: cipres(141), lambda: cipres(142)], celda=.12, tinte=((1.12, 1.10, .98), (.86, .92, .88)), corteza=("6b5a48", "6b5a48"), viento=.7, dibujo=90),
    15: dict(hace=[lambda: adelfa(151), lambda: adelfa(152), lambda: adelfa(153, "e4ded2", "f2efe8"), lambda: adelfa(154, "e4ded2", "f2efe8")], celda=.10, tinte=((1., 1., 1.), (1., 1., 1.)), corteza=("7a705c", "7a705c"), viento=1., dibujo=48, tonos=[(0, .5), (0, .5), (.5, 1.01), (.5, 1.01)]),
    16: dict(hace=[lambda: matojo(161), lambda: matojo(162), lambda: matojo(163)], celda=.07, tinte=((1.06, 1.0, .92), (.82, .94, .78)), corteza=("8a7a5e", "8a7a5e"), viento=.8, dibujo=0, lejos=75),
    17: dict(hace=[lambda: hierba(171), lambda: hierba(172), lambda: hierba(173)], celda=.06, tinte=((1.10, 1.02, .90), (.70, .88, .60)), corteza=("8a7a5e", "8a7a5e"), viento=.8, dibujo=0, lejos=45),
    18: dict(hace=[lambda: arbusto_bola(181), lambda: arbusto_bola(182)], celda=.07, tinte=((1.14, 1.12, .95), (.82, .90, .86)), corteza=("6b5a48", "6b5a48"), viento=.25, dibujo=42),
    19: dict(hace=[lambda: washingtonia(193, falda=26, cae=.9), lambda: washingtonia(194, 11.5, 3.3, falda=30, cae=1.1), lambda: washingtonia(191, falda=34, cae=1.2), lambda: washingtonia(192, 11., 3.8, falda=70, cae=2.6)], tonos=[(0, .38), (.38, .70), (.70, .86), (.86, 1.01)], celda=.20, tinte=((1.08, 1.06, .92), (.86, .92, .86)), corteza=("54473b", "5f5144"), viento=1.1, dibujo=95),
    # la buganvilla como esta media parte del ano: poca flor y hoja parda; y la que se ha quedado en ramas
    20: dict(hace=[lambda: buganvilla(201, "a93a80", "c768a8", cuanta=.5, denso=1.6, ramos=4), lambda: buganvilla(202, "a93a80", "c768a8", cuanta=.4, denso=1.6, ramos=3), lambda: buganvilla(203, "84428c", "a970b0", cuanta=.5, denso=1.6, ramos=4), lambda: buganvilla(204, "a03c48", "bd6a64", cuanta=.5, denso=1.6, ramos=4)], celda=.09, tinte=((1., 1., 1.), (1., 1., 1.)), corteza=("7a6a55", "7a6a55"), viento=1., dibujo=0, fino=2.6, tonos=[(0, .55), (0, .55), (.55, .92), (.92, 1.01)]),
    21: dict(hace=[lambda: buganvilla(211, "a93a80", "c768a8", cuanta=0, hoja=("5f4f3b", "8a7459", "a4906f"), denso=.05, seca=True), lambda: buganvilla(212, "a93a80", "c768a8", cuanta=0, hoja=("5f4f3b", "8a7459", "a4906f"), denso=.03, seca=True)], celda=.09, tinte=((1., 1., 1.), (1., 1., 1.)), corteza=("7a6a55", "7a6a55"), viento=1., dibujo=0, fino=2.6),
    # las dos enredaderas medidas: la parda de encima de la reja y la verde amarilla que llega al suelo, las dos de hoja menuda
    26: dict(hace=[lambda: hiedra(261, tintas=("463f2a", "655b3c", "857a52"), talla=(.030, .050), nucleo="4a4330", por=2100), lambda: hiedra(262, tintas=("463f2a", "655b3c", "857a52"), talla=(.030, .050), nucleo="4a4330", por=2100), lambda: hiedra(263, 1, tintas=("463f2a", "655b3c", "857a52"), talla=(.030, .050), nucleo="4a4330", por=2100), lambda: hiedra(264, 2, tintas=("463f2a", "655b3c", "857a52"), talla=(.030, .050), nucleo="4a4330", por=2100)], remate=[0, 0, 1, 2], celda=.06, tinte=((1.06, 1.04, 1.), (.92, .94, .94)), corteza=("6b5a48", "6b5a48"), viento=.5, dibujo=0),
    27: dict(hace=[lambda: hiedra(271, tintas=("6f7a35", "9aa04a", "b5b765"), talla=(.032, .056), nucleo="5f6832", por=1900), lambda: hiedra(272, tintas=("6f7a35", "9aa04a", "b5b765"), talla=(.032, .056), nucleo="5f6832", por=1900), lambda: hiedra(273, 1, tintas=("6f7a35", "9aa04a", "b5b765"), talla=(.032, .056), nucleo="5f6832", por=1900), lambda: hiedra(274, 2, tintas=("6f7a35", "9aa04a", "b5b765"), talla=(.032, .056), nucleo="5f6832", por=1900)], remate=[0, 0, 1, 2], celda=.06, tinte=((1.06, 1.05, .98), (.92, .95, .92)), corteza=("6b5a48", "6b5a48"), viento=.5, dibujo=0),
    28: dict(hace=[lambda: morera(281), lambda: morera(282)], celda=.15, tinte=((1., 1., 1.), (1., 1., 1.)), corteza=("a89f92", "968b7d"), viento=.7, dibujo=70),
    29: dict(hace=[lambda: pindo(291), lambda: pindo(292, 7.5, 4.8)], celda=.20, tinte=((1.08, 1.06, .94), (.90, .95, .90)), corteza=("a09a90", "aaa49a"), viento=1.2, dibujo=95),
    30: dict(hace=[lambda: cardon(301), lambda: cardon(302, 2.8, 1.3)], celda=.10, tinte=((1., 1., 1.), (1., 1., 1.)), corteza=("7d8f70", "8b9d7e"), viento=.05, dibujo=45),
    31: dict(hace=[lambda: cheflera(311), lambda: cheflera(312)], celda=.18, tinte=((1.10, 1.08, .94), (.90, .95, .90)), corteza=("9a9080", "a39a8a"), viento=.7, dibujo=70),
    32: dict(hace=[lambda: washingtonia(321, 4., 2.6, falda=14, cae=.6), lambda: washingtonia(322, 4.4, 2.5, falda=16, cae=.6)], celda=.16, tinte=((1.02, 1.02, .94), (.86, .92, .86)), corteza=("5a4a3a", "6a5846"), viento=.8, dibujo=70),
    22: dict(hace=[lambda: yuca(221), lambda: yuca(222, 1.7, 2.3)], celda=.08, tinte=((1.1, 1.08, .95), (.9, .95, .9)), corteza=("6e5f4c", "6e5f4c"), viento=.15, dibujo=45),
    23: dict(hace=[lambda: platanera(231)], celda=.09, tinte=((1.05, 1.05, .95), (.92, .96, .9)), corteza=("7f8a5a", "7f8a5a"), viento=1., dibujo=45),
    24: dict(hace=[lambda: ficus_grande(241), lambda: ficus_grande(242, 9., 10.)], celda=.26, tinte=((1.08, 1.06, .94), (.90, .95, .90)), corteza=("aaa598", "b3afa4"), viento=.6, dibujo=110, fino=1.5),
    # El tono elige la hierba: 0 a .40 graminea seca, .40 a .65 a medio secar, .65 a .87 malva, .87 a 1 cardo. `brote` = cuanto mide de alto respecto a lo que se pide (una malva es mas baja que una graminea); el ancho sale solo
    33: dict(hace=[lambda: brote(331, 0, .16, .16), lambda: brote(332, 0, .15, .17), lambda: brote(333, 1, .13, .16), lambda: brote(334, 1, .12, .16), lambda: brote(335, 2, .08, .18), lambda: brote(336, 2, .075, .19), lambda: brote(337, 3, .12, .20), lambda: brote(338, 3, .11, .19)], tonos=[(0, .40), (0, .40), (.40, .65), (.40, .65), (.65, .87), (.65, .87), (.87, 1.01), (.87, 1.01)], brote=[1, 1, .85, .85, .5, .5, .75, .75],
             celda=.03, tinte=((1.06, 1.02, .94), (.94, .98, .98)), corteza=("8a7a5e", "8a7a5e"), viento=.35, dibujo=0, lejos=42, fino=6),
}
