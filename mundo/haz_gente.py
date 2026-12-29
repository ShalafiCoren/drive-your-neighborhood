# -*- coding: utf-8 -*-
"""La gente del barrio. La pinta drive-your-tesla/src/barrio/vecinos.ts.

    python -I gente_baja.py                       # 1. baja lo que falte (Microsoft Rocketbox, MIT)
    blender … gente.py -- personas OBRA NOMBRE…   # 2. mallas y movimientos: el mismo guion que la gente de la ciudad (drive-your-tesla/pipeline/ciudad/gente.py)
    python -I haz_gente.py cuerpos                # 3. gente.pack: personas, tocados, cosas de playa, movimientos y posturas (gente_posturas.py)
    python -I haz_gente_sitios.py                 # 4. gente_sitios.json: quien esta donde, y por donde se pasea

Espacio de cada persona: metros, mira a +Y, Z arriba, X su derecha, pies en z = 0. Las cosas del suelo (toalla, silla) van en ese mismo espacio.
"""
import io
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import numpy as np  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
J = _JUEGO + "/pipeline/"
sys.path[:0] = [AQUI, J + "ciudad", J + "lib"]
import gente as G  # noqa: E402
import gente_perros as PE  # noqa: E402
import gente_piernas as PI  # noqa: E402
import gente_posturas as Q  # noqa: E402
import pack  # noqa: E402

BARRIO, CIUDAD = os.path.dirname(AQUI) + "/bajado/gente", _JUEGO + "/registros/gente"
I, CUERPO, HUESOS = G.I, G.CUERPO, G.HUESOS

# nombre: de donde sale, edad, que tocados le hacen, y que posturas de playa se le calculan
PERSONAS = {
    "Female_Adult_01": ("b", "adulto", "sombrero", "suelo_a tumba_b"), "Female_Adult_03": ("b", "adulto", "sombrero", "suelo_b silla_playa"), "Female_Adult_08": ("b", "adulto", "", "tumba_a suelo_c"),
    "Female_Adult_12": ("b", "adulto", "gorra", "suelo_b bocabajo jarras"), "Female_Adult_13": ("b", "adulto", "sombrero", "silla_playa suelo_a"), "Female_Adult_17": ("b", "adulto", "sombrero", "tumba_b suelo_a bocabajo jarras"),
    "Sports_Female_02": ("b", "adulto", "gorra", "suelo_c jarras"), "Female_Adult_02": ("c", "mayor", "", "silla_playa"), "Female_Adult_14": ("c", "mayor", "sombrero", "silla_playa"), "Business_Female_02": ("b", "mayor", "", "silla_playa"),
    "Male_Adult_01": ("b", "adulto", "gorra sombrero", "suelo_a tumba_a jarras suelo_b"), "Male_Adult_09": ("b", "adulto", "gorra", "suelo_b tumba_b"), "Male_Adult_11": ("b", "adulto", "gorra sombrero", "silla_playa suelo_a"),
    "Male_Adult_16": ("b", "adulto", "gorra", "bocabajo suelo_c"), "Sports_Male_04": ("b", "adulto", "gorra", "tumba_b suelo_a jarras bocabajo"), "Male_Adult_08": ("c", "adulto", "gorra sombrero", "silla_playa"),
    "Male_Adult_14": ("c", "mayor", "gorra sombrero", "silla_playa jarras"), "Male_Adult_03": ("c", "mayor", "sombrero", "silla_playa"), "Male_Adult_05": ("c", "mayor", "gorra sombrero", "silla_playa"),
    "Female_Child_01": ("b", "nino", "gorra", "suelo_c"), "Female_Child_02": ("b", "nino", "", "suelo_c"), "Male_Child_01": ("b", "nino", "gorra", "suelo_c"), "Male_Child_02": ("b", "nino", "gorra", "suelo_c suelo_b"),
}
# donde se les ve la piel, ademas de cara y manos: a = brazos, e = escote, p = piernas (gente.py)
G.PIEL.update({"Female_Adult_01": "ae", "Female_Adult_03": "ae", "Female_Adult_08": "ae", "Female_Adult_12": "p", "Female_Adult_13": "ae", "Female_Adult_17": "ae", "Sports_Female_02": "ae", "Male_Adult_01": "ap", "Male_Adult_09": "a", "Male_Adult_11": "a", "Male_Adult_16": "a", "Sports_Male_04": "ap", "Male_Child_02": "ap"})
G.MOVIMIENTOS.clear()
G.MOVIMIENTOS.update({
    "quieto": {g: ("idle_neutral_03", 0, 999, 80, 120, 0) for g in "fm"},
    "mira": {g: ("idle_look_around_01", 0, 999, 60, 69, 0) for g in "fm"},
    "espera": {g: ("idle_waiting_01", 0, 999, 95, 140, .3) for g in "fm"},
    "respira": {g: ("idle_breathe_02", 0, 999, 80, 120, 0) for g in "fm"},
    "charla": {g: ("gestic_talk_neutral_01", 0, 999, 90, 130, .3) for g in "fm"},
    "charla_b": {g: ("gestic_talk_relaxed_01", 0, 999, 100, 140, .3) for g in "fm"},
    "escucha": {g: ("gestic_listen_relaxed_01", 0, 999, 100, 140, .2) for g in "fm"},
    "movil": {g: ("cell_phone_textmessage", 40, 270, 80, 120, 0) for g in "fm"},
    "agachado": {g: ("crouch_idle", 0, 999, 60, 100, 0) for g in "fm"},
    "saluda_a": {"f": ("wave_01", 0, 70, 38, 60, 1), "m": ("wave_01", 0, 999, 30, 42, 1)},
    "saluda_b": {"f": ("wave_02", 4, 100, 45, 80, 1), "m": ("wave_02", 0, 999, 50, 88, 1)},
    "banco_a": {g: ("sit_chair_idle_neutral_01", 0, 999, 80, 120, 0) for g in "fm"},
    "banco_b": {"f": ("sit_chair_idle_relaxed_01", 0, 999, 80, 120, 0), "m": ("sit_chair_idle_neutral_02", 0, 999, 80, 120, 0)},
    "banco_c": {g: ("sit_chair_idle_look_around", 0, 999, 45, 90, 0) for g in "fm"},
    "anda_a": {"f": ("walk_neutral_01", 0, 0, 0, 0, 0), "m": ("walk_cool_01", 0, 0, 0, 0, 0)},
    "anda_b": {"f": ("walk_neutral_02", 0, 0, 0, 0, 0), "m": ("walk_neutral_01", 0, 0, 0, 0, 0)},
    "anda_c": {"f": ("walk_cool_01", 0, 0, 0, 0, 0), "m": ("walk_neutral_02", 0, 0, 0, 0, 0)},
    "anda_lento": {g: ("walk_slow_01", 0, 0, 0, 0, 0) for g in "fm"},
    "anda_paseo": {g: ("walk_stroll_01", 0, 0, 0, 0, 0) for g in "fm"},
    "anda_corre": {g: ("run_slow_01", 0, 0, 0, 0, 0) for g in "fm"},
})
SENTADO = ("banco",)
# clases del sombreador (vecinos.wgsl), detras de cuerpo, cabeza y mechones
GORRA, PAJA, NEGRO, PANTALLA, TOALLA, LONA, METAL, COLOR, BLANCO, PELOTA, CESTA, PERRO = range(3, 15)
COSA = len(HUESOS)                                                            # el hueso 47: lo que lleva en la mano, o el suelo a sus pies


def piel_de(jpg, per, nom):
    """El color de la piel en luz, 0 a 1, para las piernas: entre el de las manos (mas claras y rosadas) y el de la cara (mas tostada), en su lamina ya hecha."""
    import io
    from PIL import Image
    a = np.asarray(Image.open(io.BytesIO(bytes(jpg))).convert("RGB"))
    q = per["uv0"][(G.zonas(per, 0, nom) == G.MANO) & (per["c0"] == 0)]
    mano = np.median(G.lineal(a[np.clip(((1 - q[:, 1]) * 1023).astype(int), 0, 1023), np.clip((q[:, 0] * 1023).astype(int), 0, 1023)]), 0)
    cara = np.median(G.lineal(a[1024 + int(.36 * 512):1024 + int(.47 * 512), int(.44 * 512):int(.56 * 512)]).reshape(-1, 3), 0)
    return (mano * .45 + cara * .55).round(4).tolist()


def lamina_perro(nom):
    """La piel y el relieve del perro, en laminas del mismo tamano que las de la gente: arriba."""
    import io
    from PIL import Image
    f = BARRIO + "/fuente/" + nom
    A, B = np.zeros((1536, 1024, 4), np.uint8), np.full((768, 512, 3), (128, 128, 255), np.uint8)
    A[:1024, :, :3], A[..., 3] = np.asarray(Image.open(f + "_piel.png").convert("RGB").resize((1024, 1024), Image.LANCZOS)), 255
    B[:512] = np.asarray(Image.open(f + "_bulto.png").convert("RGB").resize((512, 512), Image.LANCZOS))
    s = []
    for x, q in ((A, 84), (B, 88)):
        t = io.BytesIO()
        Image.fromarray(x).save(t, "WEBP", quality=q, method=5, exact=True)
        s.append(np.frombuffer(t.getvalue(), np.uint8))
    return s


BOTAS = ("Female_Adult_08", "Female_Adult_13", "Female_Adult_14")            # con botas no va nadie en pantalon corto


def tocan(nom):
    """Lo que se puede poner en la cabeza."""
    t = PERSONAS[nom][2].split()
    return t + (["pescador"] if t else []) + (["pamela"] if "sombrero" in t and "emale" in nom else [])


def donde(nom):
    return CIUDAD if PERSONAS[nom][0] == "c" else BARRIO


def clip_de(g, clip):
    a = "/obra/mov_%s_%s.npz" % (g, clip)
    return BARRIO if os.path.exists(BARRIO + a) else CIUDAD


def bucle(g, nombre):
    return G.bucle(clip_de(g, G.MOVIMIENTOS[nombre][g][0].lstrip("=")), g, nombre)


# ------------------------------------------------------------------ gorras y sombreros, a la medida de cada cabeza
def craneo(per, liso=False):
    """Lo que ocupan cabeza y pelo vistos desde dentro: radio en cada direccion (vueltas x alturas). Ejes de la cabeza: X arriba, Y delante, Z a su izquierda."""
    h = I["Head"]
    A, o = per["R0"][h], per["P0"][h]
    p = (per["p0"][(per["c0"] == 1) | (per["c0"] == 2)] - o) @ A
    ojo = ((per["P0"][I["LEye"]] + per["P0"][I["REye"]]) / 2 - o) @ A
    s = p[(p[:, 0] > ojo[0] + .02) & (p[:, 0] < ojo[0] + .08)]
    C = np.array([ojo[0] + .015, (s[:, 1].min() + s[:, 1].max()) / 2, 0])
    v = p[p[:, 0] > ojo[0] - .07] - C
    l = np.linalg.norm(v, axis=1)
    T, F = np.arange(48) * 2 * math.pi / 48, np.radians(np.linspace(-20, 90, 23))
    r = np.zeros((48, 23))
    for i, t in enumerate(T):
        for j, f in enumerate(F):
            d = np.array([math.sin(f), math.cos(f) * math.cos(t), math.cos(f) * math.sin(t)])
            k = v @ d
            e = k > l * math.cos(math.radians(15))
            r[i, j] = k[e].max() if e.any() else .09
    for _ in range(3):                                                        # liso, y sin meterse nunca en la cabeza
        q = sum(np.roll(r, k, 0) for k in (-2, -1, 0, 1, 2)) / 5
        q = np.concatenate([q[:, :1], (q[:, :-2] + q[:, 1:-1] * 2 + q[:, 2:]) / 4, q[:, -1:]], 1)
        r = np.maximum(q, r * .3 + q * .7)
    if liso:                                                                  # un sombrero no sigue el mono ni la coleta: la mitad de alante manda, y lo de atras no abulta mas de un dedo
        alante = np.median(r[[i for i in range(48) if math.cos(T[i]) > -.2]], 0)
        r = np.minimum(r, alante + .022)
        for _ in range(4):
            r = (np.roll(r, 1, 0) + 2 * r + np.roll(r, -1, 0)) / 4
        r = np.maximum(r, alante - .004)
    r[:, -1] = r[:, -1].mean()

    def radio(t, f):
        a, b = (t / (2 * math.pi) * 48) % 48, np.clip((math.degrees(f) + 20) / 5, 0, 21.999)
        i, j = int(a), int(b)
        x, y = a - i, b - j
        k = (i + 1) % 48
        return (r[i, j] * (1 - x) + r[k, j] * x) * (1 - y) + (r[i, j + 1] * (1 - x) + r[k, j + 1] * x) * y
    return A, o, C, radio


def normales(P, F):
    P = np.asarray(P, float)
    n = np.zeros_like(P)
    for a, b, c in F:
        m = np.cross(P[b] - P[a], P[c] - P[a])
        n[a] += m
        n[b] += m
        n[c] += m
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def tocado(per, que, nivel):
    """gorra · sombrero (de paja, copa plana) · pamela (ala ancha y caida) · pescador (de tela, ala corta y hacia abajo)"""
    A, o, C, radio = craneo(per, que != "gorra")
    M = G.Malla()
    nt, nf = ((28, 6), (12, 3))[nivel]
    clase = {"gorra": GORRA, "pescador": GORRA}.get(que, PAJA)
    ala, cae, copa_ = {"sombrero": (.075, .012, .014), "pamela": (.125, .050, .008), "pescador": (.058, .046, .010)}.get(que, (0, 0, 0))
    f0 = lambda t: math.radians({"gorra": 6, "pescador": 9}.get(que, 3) + {"gorra": 13, "pescador": 9}.get(que, 7) * math.cos(t))  # noqa: E731
    dentro = lambda q: o + A @ (C + q)  # noqa: E731
    dir_ = lambda t, f: np.array([math.sin(f), math.cos(f) * math.cos(t), math.cos(f) * math.sin(t)])  # noqa: E731

    def copa(t, s):
        f = f0(t) + (math.pi / 2 - f0(t)) * s
        x = radio(t, f) + (.008 if que == "gorra" else .011 + copa_ * math.sin(math.pi * min(s * 1.25, 1)) ** 2)
        return dir_(t, f) * x
    P, U = [], []
    for j in range(nf + 1):
        for i in range(nt + 1):
            P.append(copa(2 * math.pi * i / nt, j / nf))
            U.append((i / nt, j / nf))
    F = []
    for j in range(nf):
        for i in range(nt):
            a = j * (nt + 1) + i
            F += [(a, a + 1, a + nt + 2), (a, a + nt + 2, a + nt + 1)] if j < nf - 1 else [(a, a + 1, a + nt + 1)]
    P = np.array(P)
    n = normales(P, F)
    n[(n * P).sum(1) < 0] *= -1
    for j in range(nf + 1):                                                   # la costura de atras, sin marca
        a, b = j * (nt + 1), j * (nt + 1) + nt
        n[a] = n[b] = Q.u(n[a] + n[b])
    M.pon([dentro(q) for q in P], [A @ q for q in n], U, clase, 1., F)
    # visera, o ala
    if que == "gorra":
        nu, nv = ((12, 3), (5, 1))[nivel]
        S = lambda u, v: copa(u * 1.02, 0) + np.array([-.002 - .015 * v - .014 * u * u * v, .080 * v * math.sqrt(max(1 - (.90 * u) ** 2, 0)), .012 * u * v])  # noqa: E731
        a, b, vu = -1., 1., lambda i, j: (-1 + 2 * i / nu, j / nv)
    else:
        nu, nv = ((28, 2), (12, 1))[nivel]
        # el ala nace por dentro de la copa, un dedo mas arriba: asi no queda rendija
        S = lambda u, v: copa(u, 0) + dir_(u, 0) * (ala * v - .007 * (v <= 0)) + np.array([.010 * (v <= 0) - cae * v * v * (.62 - .38 * math.cos(u)) - .010 * v * math.cos(u) + .010 * v * math.cos(2 * u), 0, 0])  # noqa: E731
        vu = lambda i, j: (2 * math.pi * i / nu, j / nv)  # noqa: E731
    P, U = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            q = vu(i, j)
            P.append(S(*q))
            U.append((i / nu, 1 + .9 * q[1]) if que != "gorra" else (.5 + .5 * q[0], q[1]))
    F = [t for j in range(nv) for i in range(nu) for k in (j * (nu + 1) + i,) for t in ((k, k + 1, k + nu + 2), (k, k + nu + 2, k + nu + 1))]
    P = np.array(P)
    n = normales(P, F)
    n[n[:, 0] < 0] *= -1
    M.pon([dentro(q) for q in P], [A @ q for q in n], [(u, min(v, 1.)) for u, v in U], clase, .4, F)
    return M


# ------------------------------------------------------------------ cosas del suelo
def caja(M, c, t, clase, e=1., giro=None, redondo=0.):
    """Caja de centro c y medidas enteras t."""
    c, t = np.asarray(c, float), np.asarray(t, float) / 2
    R = np.eye(3) if giro is None else giro
    for k in range(3):
        for s in (-1, 1):
            a, b = [q for q in range(3) if q != k]
            q = []
            for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                v = np.zeros(3)
                v[k], v[a], v[b] = s * t[k], x * t[a], y * t[b]
                q.append(c + R @ v)
            n = np.zeros(3)
            n[k] = s
            nn = [Q.u(R @ (n + redondo * (v_ - 0))) for v_ in ([np.array([0., 0, 0])] * 4 if not redondo else [Q.u(np.linalg.inv(R) @ (w - c)) for w in q])]
            M.pon(q, nn, [(0, 0), (1, 0), (1, 1), (0, 1)], clase, e, [(0, 1, 2), (0, 2, 3)])


def torno(M, perfil, lados, clase, centro=(0, 0, 0), e=1.):
    """Lo que sale de girar un perfil [(radio, alto) …]."""
    P, U, F = [], [], []
    m = len(perfil)
    for j, (r, z) in enumerate(perfil):
        for i in range(lados + 1):
            t = 2 * math.pi * i / lados
            P.append((centro[0] + r * math.cos(t), centro[1] + r * math.sin(t), centro[2] + z))
            U.append((i / lados, j / (m - 1)))
    for j in range(m - 1):
        for i in range(lados):
            a = j * (lados + 1) + i
            F += [(a, a + 1, a + lados + 2), (a, a + lados + 2, a + lados + 1)]
    n = normales(P, F)
    for j in range(m):
        a, b = j * (lados + 1), j * (lados + 1) + lados
        n[a] = n[b] = Q.u(n[a] + n[b])
    M.pon(P, n, U, clase, e, F)


def toalla(nivel):
    M = G.Malla()
    nx, ny = ((6, 12), (1, 1))[nivel]
    r = np.random.default_rng(3)
    a = [r.uniform(0, 6.28, 6), r.uniform(-1, 1, (6, 2)) * [9, 5]]
    z = lambda x, y: .010 + .004 * sum(math.sin(a[0][k] + a[1][k] @ (x, y)) for k in range(6)) / 2 * (nivel == 0)  # noqa: E731
    P = [((i / nx - .5) * .94 + .012 * math.sin(7 * j / ny), .06 + (j / ny - .5) * 1.92 + .014 * math.sin(5 * i / nx), max(z(i / nx, j / ny * 2), .004)) for j in range(ny + 1) for i in range(nx + 1)]
    F = [t for j in range(ny) for i in range(nx) for k in (j * (nx + 1) + i,) for t in ((k, k + 1, k + nx + 2), (k, k + nx + 2, k + nx + 1))]
    n = normales(P, F)
    M.pon(P, n, [(i / nx, j / ny) for j in range(ny + 1) for i in range(nx + 1)], TOALLA, 1., F)
    # el canto baja hasta meterse en la arena: donde el suelo cede, no se ve aire por debajo
    k = [i for i in range(nx + 1)] + [j * (nx + 1) + nx for j in range(1, ny + 1)] + [ny * (nx + 1) + i for i in range(nx - 1, -1, -1)] + [j * (nx + 1) for j in range(ny - 1, 0, -1)]
    c = np.mean(P, 0)
    e = [np.array(P[i]) for i in k]
    b = [q + [*(.008 * Q.u(q[:2] - c[:2])), -.060] for q in e]
    N = [Q.u(np.array([*(q[:2] - c[:2]), 0])) for q in e]
    m = len(k)
    M.pon(e + b, N + N, [((i % (nx + 1)) / nx, (i // (nx + 1)) / ny) for i in k] * 2, TOALLA, .55, [t for i in range(m) for t in ((i, i + m, (i + 1) % m), ((i + 1) % m, i + m, (i + 1) % m + m))])
    return M


def silla(nivel):
    """Silla baja de playa: asiento a 0,27 m, respaldo caido 27 grados, brazos a 0,49."""
    M = G.Malla()
    # lona: del borde de delante, por el asiento, hasta arriba del respaldo
    linea = [(.33, .305), (.12, .275), (-.10, .262), (-.17, .30), (-.27, .52), (-.40, .80), (-.44, .885)] if nivel == 0 else [(.33, .305), (-.12, .262), (-.44, .885)]
    a = .245
    P, U = [], []
    s = np.r_[0, np.cumsum([math.dist(p, q) for p, q in zip(linea, linea[1:])])]
    for (y, z), k in zip(linea, s):
        for x in (-1, 0, 1):
            P.append((x * a, y, z - (.012 if x == 0 else 0)))
            U.append(((x + 1) / 2, k / s[-1]))
    F = [t for j in range(len(linea) - 1) for i in range(2) for k in (j * 3 + i,) for t in ((k, k + 1, k + 4), (k, k + 4, k + 3))]
    n = normales(P, F)
    n[n[:, 2] < 0] *= -1
    M.pon(P, n, U, LONA, 1., F)
    L = 7 if nivel == 0 else 3
    r = .0115
    for e in (-1, 1):
        x = e * .262
        M.tubo([(x, .34, .30), (x, -.12, .255)], (r, r), L, METAL, 1.)
        M.tubo([(x, -.10, .25), (x, -.45, .90)], (r, r), L, METAL, 1.)
        M.tubo([(x, .30, .012), (x, .22, .29), (x, .20, .475)], (r, r, r), L, METAL, 1.)
        M.tubo([(x, -.34, .012), (x, -.05, .26)], (r, r), L, METAL, 1.)
        caja(M, (e * .275, .02, .487), (.045, .42, .022), BLANCO)
        if nivel == 0:
            M.tubo([(x, -.23, .487), (x, -.232, .49)], (r, r), L, METAL, 1.)
    if nivel == 0:
        for q in ((.34, .30), (-.45, .90), (.30, .012), (-.34, .012)):
            M.tubo([(-.262, *q), (.262, *q)], (r, r), L, METAL, 1.)
    return M


def nevera(nivel):
    M = G.Malla()
    caja(M, (0, 0, .125), (.37, .24, .25), COLOR, redondo=.25)
    caja(M, (0, 0, .275), (.39, .26, .055), BLANCO, redondo=.35)
    if nivel == 0:
        M.tubo([(-.20, 0, .20), (-.20, 0, .33), (.20, 0, .33), (.20, 0, .20)], (.011,) * 4, 6, BLANCO, 1.)
    return M


def cubo(nivel):
    M = G.Malla()
    n = 14 if nivel == 0 else 6
    torno(M, [(.062, 0), (.086, .15), (.090, .152), (.080, .150), (.060, .04)], n, COLOR)
    torno(M, [(.058, .035), (.001, .035)], n, PAJA, e=.4)
    if nivel == 0:
        t = np.linspace(0, math.pi, 9)
        M.tubo([(.088 * math.cos(q), .02 + .06 * math.sin(q), .148 + .05 * math.sin(q)) for q in t], (.0035,) * 9, 5, BLANCO, 1.)
        M.tubo([(.16, .05, .012), (.26, .10, .016)], (.008, .009), 6, COLOR, 1.)
        caja(M, (.315, .128, .012), (.075, .060, .008), COLOR, giro=Q.rot((0, 0, 1), 26))
    return M


def pelota(nivel):
    M = G.Malla()
    n = (16, 5)[nivel]
    torno(M, [(.16 * math.sin(t), .16 - .16 * math.cos(t)) for t in np.linspace(0.001, math.pi - .001, 11 if nivel == 0 else 5)], n, PELOTA)
    return M


def cesta(nivel):
    """Bolsa de playa, de esparto y tela."""
    M = G.Malla()
    n = 14 if nivel == 0 else 6
    P, U, F = [], [], []
    for j, (a, b, z) in enumerate(((.15, .075, 0.), (.185, .095, .10), (.20, .10, .22), (.21, .085, .29))):
        for i in range(n + 1):
            t = 2 * math.pi * i / n
            P.append((a * math.copysign(abs(math.cos(t)) ** .7, math.cos(t)), b * math.copysign(abs(math.sin(t)) ** .7, math.sin(t)), z + .012 * math.sin(2 * t) * (j == 3)))
            U.append((i / n, j / 3))
    for j in range(3):
        for i in range(n):
            k = j * (n + 1) + i
            F += [(k, k + 1, k + n + 2), (k, k + n + 2, k + n + 1)]
    M.pon(P, normales(P, F), U, CESTA, 1., F)
    if nivel == 0:
        for s in (-1, 1):
            t = np.linspace(0, math.pi, 8)
            M.tubo([(.09 * math.cos(q), s * (.08 + .05 * math.sin(q)), .27 + .13 * math.sin(q)) for q in t], (.007,) * 8, 5, CESTA, 1.)
    return M


def carro(nivel):
    """Carro de la compra: bolsa de tela en su armazon, dos ruedas y el mango."""
    M = G.Malla()
    g = Q.rot((1, 0, 0), 0)
    caja(M, (0, 0, .40), (.33, .24, .54), COLOR, giro=g, redondo=.22)
    caja(M, (0, .015, .685), (.35, .27, .05), COLOR, giro=g, redondo=.3)
    n = 7 if nivel == 0 else 3
    for e in (-1, 1):
        M.tubo([(e * .13, -.14, .08), (e * .13, -.14, .98)], (.009, .009), n, METAL, 1.)
        t = np.linspace(0, 2 * math.pi, 13 if nivel == 0 else 7)
        P = [(e * (.175 + w), -.12 + r_ * math.cos(q), .085 + r_ * math.sin(q)) for w in (0, .025) for r_ in (.085,) for q in t] + [(e * (.175 + w), -.12, .085) for w in (0, .025)]
        m = len(t)
        F = [q for i in range(m - 1) for q in ((i, i + 1, m + i + 1), (i, m + i + 1, m + i), (2 * m, i, i + 1), (2 * m + 1, m + i, m + i + 1))]
        M.pon(P, normales(P, F), [(0, 0)] * len(P), NEGRO, 1., F)
    M.tubo([(-.13, -.14, .98), (-.13, -.17, 1.02), (.13, -.17, 1.02), (.13, -.14, .98)], (.012,) * 4, n, NEGRO, 1.)
    caja(M, (0, .06, .06), (.10, .03, .12), METAL)
    return M


COSAS = {"movil": lambda k: G.movil(), "toalla": toalla, "silla": silla, "nevera": nevera, "cubo": cubo, "pelota": pelota, "cesta": cesta, "carro": carro}


# ------------------------------------------------------------------ el paquete
def cuerpos():
    vb, ib, modelos, reposo, blobs, nv, ni = [], [], [], [], {}, 0, 0
    piernas = PI.Piernas(BARRIO)

    def mete(p, n, uv, h, w, a, z, c, tri):
        nonlocal nv, ni
        b = np.zeros((len(p), 32), np.uint8)
        b[:, 0:12] = np.asarray(p, "<f4").view(np.uint8).reshape(-1, 12)
        b[:, 12:16] = pack.snorm(pack.oct_encode(n), 16).view(np.uint8).reshape(-1, 4)
        b[:, 16:20] = pack.unorm(uv, 16).view(np.uint8).reshape(-1, 4)
        b[:, 20:24] = h
        q = np.floor(w * 255 + .5).astype(int)
        q[:, 0] += 255 - q.sum(1)
        b[:, 24:28] = np.clip(q, 0, 255)
        b[:, 28] = np.clip(np.round(np.clip(a, 0, 1) * 255), 0, 255)
        b[:, 29], b[:, 30] = z, c
        vb.append(b)
        tri = np.asarray(tri, np.uint16)
        k = np.asarray(c)[tri[:, 0]] == 2                                     # primero lo macizo y luego los mechones
        ib.append(np.concatenate([tri[~k], tri[k]]).ravel())
        r = [ni, int((~k).sum() * 3), int(k.sum() * 3), nv]
        nv += len(p)
        ni += tri.size
        return r

    def otra(base, c, tri):
        """Otra lista de triangulos sobre los puntos que ya estan."""
        nonlocal ni
        tri = np.asarray(tri, np.uint16)
        k = np.asarray(c)[tri[:, 0]] == 2
        ib.append(np.concatenate([tri[~k], tri[k]]).ravel())
        r = [ni, int((~k).sum() * 3), int(k.sum() * 3), base]
        ni += tri.size
        return r

    def mete_malla(M, hueso):
        n = len(M.p)
        return mete(np.array(M.p, "f4"), np.array(M.n, float), np.array(M.uv, float), np.array([[hueso, 0, 0, 0]] * n), np.array([[1., 0, 0, 0]] * n), np.array(M.e, float), np.full(n, 9), np.array(M.c), np.array(M.f))

    pers, noms = {}, list(PERSONAS)
    for nom in noms:
        d = donde(nom)
        per = pers[nom] = G.lee_persona(d, nom)
        niv, playa, corto, sexo_ = [], [], [], "f" if "emale" in nom else "m"
        alto = float(per["p0"][:, 2].max())
        corta = PI.bajo(per, nom, d) or alto * (.262 if PERSONAS[nom][1] == "mayor" else (.335, .30, .355)[len(modelos) % 3])
        for i in range(len(G.NIVELES)):
            p, n, uv, h, w, a, c, tri = (per[k + str(i)] for k in ("p", "n", "uv", "h", "w", "a", "c", "f"))
            uv = np.stack([np.clip(uv[:, 0], 0, 1), 1 - np.clip(uv[:, 1], 0, 1)], 1)
            z = G.zonas(per, i, nom)
            ojo = (c == 1) & np.isin(h[:, 0], [I[q] for q in G.CARA if "Eye" in q and "Blink" not in q]) & (w[:, 0] > .5)
            boca = (c == 1) & ~ojo & (uv[:, 1] > .615) & (uv[:, 0] < .205)
            z[ojo], z[boca] = 10, 11
            if i:                                                             # al aligerar la cabeza, los parpados se comen el globo del ojo: de lejos parecian cerrados
                p = p.copy()
                p[ojo, 1] += (0, .0022, .0040, .0050)[i]
            a = np.where(boca, np.maximum(a, .55), np.where(ojo, np.maximum(a, .5), a))
            uv = np.where(c[:, None] == 0, uv * [1, 2 / 3], np.where(c[:, None] == 1, uv * [.5, 1 / 3] + [0, 2 / 3], uv * [.5, 1 / 3] + [.5, 2 / 3]))
            if i < 3 and nom not in PI.NO:                                    # y el mismo, en pantalon corto y descalzo
                x, t, t2 = PI.de_playa(piernas, per, sexo_, i, dict(p=p.astype(float), n=n.astype(float), uv=uv, h=h.astype(int), w=w.astype(float), a=a.astype(float), z=z.astype(int), c=c.astype(int)), tri.astype(int), corta)
                niv.append(mete(*(x[k] for k in ("p", "n", "uv", "h", "w", "a", "z", "c")), tri))
                playa.append(otra(niv[-1][3], x["c"], t))
                if nom not in BOTAS and "p" not in G.PIEL.get(nom, ""):         # y en pantalon corto con sus zapatos, para la calle
                    corto.append(otra(niv[-1][3], x["c"], t2))
            else:
                niv.append(mete(p, n, uv, h, w, a, z, c, tri))
        (blobs["c_" + nom], blobs["n_" + nom]), medias = G.laminas(d + "/fuente", nom, per)
        q0 = G.cuat(per["R0"])
        reposo.append(np.concatenate([q0, per["P0"], np.zeros((len(HUESOS), 1)), per["off"], np.zeros((len(HUESOS), 1))], 1))
        toc = {q: [mete_malla(tocado(per, q, k), I["Head"]) for k in (0, 1)] for q in tocan(nom)}
        modelos.append(dict(nombre=nom, sexo="f" if "emale" in nom else "m", edad=PERSONAS[nom][1], alto=float(per["p0"][:, 2].max()), niveles=niv, **(dict(playa=playa, corte=round(corta, 3)) if playa else {}), **(dict(corto=corto) if corto else {}), tocados=toc, piel=piel_de(blobs["c_" + nom], per, nom), **medias))
        print("  ", nom, [q[1] // 3 + q[2] // 3 for q in niv], "lamina %d KB" % (len(blobs["c_" + nom]) // 1024), medias, flush=True)
    for s in "fm":
        blobs["c_piernas_" + s], blobs["n_piernas_" + s] = PI.lamina(s, BARRIO)
    # ---- los perros: un modelo mas, con sus huesos. Sus posturas no son 40 giros y la cadera, sino 32 giros y 32 sitios: dos filas de 41 por postura
    perros = {nom: PE.Perro(nom) for nom in PE.PASO}
    for nom, q in perros.items():
        niv = []
        for i in range(3):
            p, n, uv, h, w, tri = (q.m[k + str(i)] for k in ("p", "n", "uv", "h", "w", "f"))
            alto = p[:, 2] / q.m["p0"][:, 2].max()
            niv.append(mete(p, n, np.stack([np.clip(uv[:, 0], 0, 1), (1 - np.clip(uv[:, 1], 0, 1)) * 2 / 3], 1), h, w.astype(float), np.clip(.55 + .25 * n[:, 2] + .35 * alto, .35, 1), np.zeros(len(p)), np.full(len(p), PERRO), tri))
        blobs["c_" + nom], blobs["n_" + nom] = lamina_perro(nom)
        r = np.zeros((len(HUESOS), 12))
        r[:, 3], r[:32, 4:7] = 1, q.P
        reposo.append(r)
        modelos.append(dict(nombre=nom, sexo="m", edad="perro", alto=float(q.m["p0"][:, 2].max()), niveles=niv + niv[-1:], tocados={}, arriba=[0, 0, 0], abajo=[0, 0, 0], pelo=[0, 0, 0]))
        print("  ", nom, [x[1] // 3 for x in niv], "lamina %d KB" % (len(blobs["c_" + nom]) // 1024), flush=True)
    cosas = {k: [mete_malla(f(n), COSA) for n in (0, 1)] for k, f in COSAS.items()}
    print("  ", {k: [q[1] // 3 for q in v] for k, v in cosas.items()})
    # ---- movimientos: 40 giros y la cadera por postura, en enteros de 16 bits. Primero los de cada sexo; detras, las posturas hechas a la medida de cada uno
    K = len(G.MOVIMIENTOS)
    T = [(g, m) for g in "fm" for m in G.MOVIMIENTOS] + [(nom, q) for nom in noms for q in PERSONAS[nom][3].split()]
    cual, info, Q_, n = {}, [], [], 0
    TP = [(nom, a, b) for nom in perros for a, b in (("anda_a", "anda"), ("mira", "espera"))]
    suelo, anda = np.zeros((len(noms) + len(perros), len(T) + len(TP)), "f4"), np.zeros((len(noms) + len(perros), K), "f4")
    sexo = {nom: "f" if "emale" in nom else "m" for nom in noms}
    base = {g: np.load(CIUDAD + "/obra/mov_%s_idle_neutral_03.npz" % g)["R"][0].astype(float) for g in "fm"}
    for j, (g, nombre) in enumerate(T):
        if j < 2 * K:
            q, p = bucle(g, nombre)
            R, m = G.matriz(q), j % K
            if nombre.startswith("anda"):
                e = [(i, G.avance(pers[nom], R, p)) for i, nom in enumerate(noms) if sexo[nom] == g]
                p[:, :2] += np.mean([x[1] for _, x in e], 0)
                for i, x in e:
                    anda[i, m] = x[0]
                print("      avanza de %.2f a %.2f m por ciclo (%.2f m/s)" % (min(x[0] for _, x in e), max(x[0] for _, x in e), np.mean([x[0] for _, x in e]) / len(p) * 30))
            if nombre.startswith("anda") and not nombre.endswith("corre"):    # andando siempre hay un pie en el suelo: lo que la suela sube o se hunde en cada momento, se le quita a la cadera
                z = []
                for i, nom in enumerate(noms):
                    if sexo[nom] == g and PERSONAS[nom][1] != "nino":
                        per = pers[nom]
                        cu = np.nonzero(np.isin(per["h1"][:, 0], [I["L Foot"], I["R Foot"]]) & (per["w1"][:, 0] > .5))[0]
                        x = np.array([G.piel(per, 1, *G.coloca(per, R[t], p[t]), cu)[0][:, 2].min() for t in range(len(q))])
                        z.append(x - np.median(x))
                z = np.median(z, 0)
                z = .25 * np.roll(z, 1) + .5 * z + .25 * np.roll(z, -1)
                p[:, 2] -= z
                print("      la suela se movia de %.1f a %.1f cm" % (z.min() * 100, z.max() * 100))
            for i, nom in enumerate(noms):
                if sexo[nom] != g or nombre.startswith(SENTADO):
                    continue
                per = pers[nom]
                cu = np.nonzero(np.isin(per["h1"][:, 0], [I["L Foot"], I["R Foot"]]) & (per["w1"][:, 0] > .5))[0]
                z = [G.piel(per, 1, *G.coloca(per, R[t], p[t]), cu)[0][:, 2].min() for t in range(0, len(q), max(1, len(q) // 12))]
                suelo[i, j] = -(np.median(z) if not nombre.endswith("corre") else min(z))
        else:
            R, p = Q.postura(pers[g], base[sexo[g]], nombre, noms.index(g))
            q = G.cuat(R)
            for t in range(1, len(q)):
                s = np.sign((q[t] * q[t - 1]).sum(-1, keepdims=True))
                q[t] *= np.where(s == 0, 1, s)
        cual["%s %s" % (g, nombre)] = j
        Q_.append(np.concatenate([q, np.concatenate([p / 2, np.zeros((len(p), 1))], 1)[:, None]], 1))
        info.append([n, len(q)])
        n += len(q)
    for i, (nom, nombre, que) in enumerate(TP):
        R, X, metros, _ = perros[nom].clip(que)
        q = G.cuat(R)
        for t in range(1, len(q)):
            s = np.sign((q[t] * q[t - 1]).sum(-1, keepdims=True))
            q[t] *= np.where(s == 0, 1, s)
        x = (X - np.einsum("tbij,bj->tbi", R, perros[nom].P)) / 2
        f = np.zeros((len(q), 82, 4))
        f[:, :32], f[:, 41:73, :3] = q, x
        cual["%s %s" % (nom, nombre)] = len(T) + i
        if metros:
            anda[len(noms) + list(perros).index(nom)] = metros
        Q_.append(f.reshape(-1, 41, 4))
        info.append([n, len(q)])
        n += 2 * len(q)
    arr = dict(vb=np.concatenate(vb), ib=np.concatenate(ib), reposo=np.array(reposo, "f4"), clips=np.round(np.clip(np.concatenate(Q_), -1, 1) * 32767).astype(np.int16), suelo=suelo, anda=anda, **blobs)
    meta = dict(modelos=modelos, piernas=["piernas_f", "piernas_m"], cosas=cosas, movimientos=cual, andares=list(G.MOVIMIENTOS), clips=info, porSegundo=15, huesos=HUESOS, padres=[-1 if h not in G.PADRE else I[G.PADRE[h]] for h in HUESOS], lamina=[1024, 1536])
    t = pack.write_pack(AQUI + "/gente.pack", meta, arr, gz=True)
    print("gente.pack %.1f MB: puntos %d, triangulos %d, posturas %d (%.1f MB)" % (t / 1e6, nv, ni // 3, n, arr["clips"].nbytes / 1e6))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"cuerpos": cuerpos}[sys.argv[1]]()
