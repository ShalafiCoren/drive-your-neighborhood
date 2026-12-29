# -*- coding: utf-8 -*-
"""De los datos del barrio (..\\datos, por teselas de 250 m) a las mallas que pinta el juego (mundo\\teselas\\<tx>_<ty>.pack).

    python -I haz_teselas.py [tx_ty ...]        # sin nombres: todas las que hayan cambiado

Vertice de 32 bytes: sitio f32x3 (metros del mapa) | normal oct snorm16x2 | uv f32x2 (metros) | color unorm8x4 (sRGB, y sombra propia) | material u8x4 (material, semilla, marcas, libre).
Clases: suelo (calzada, acera, lo demas), casas (paredes, huecos, azoteas, tapias, bordillos), lejos (las casas en dos trazos, para cuando estan a mas de 300 m).
"""
import hashlib
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys
import time

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
import shapely.ops  # noqa: E402
from scipy import ndimage

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS, SALE = os.environ.get("BARRIO_DATOS") or os.path.join(os.path.dirname(AQUI), "datos"), os.environ.get("BARRIO_SALE") or os.path.join(AQUI, "teselas")
sys.path[:0] = [AQUI, _JUEGO + "/pipeline/lib"]
import pack  # noqa: E402
import verdes  # noqa: E402
import types
import moldes
import playa
import vistos  # noqa: E402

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
INICIO_WEB = {"x": 392.8, "y": -458.4, "rumbo": 122.9}                                   # donde se sale en la web: la avenida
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


class Terreno:
    """Lo mismo que pisa el coche (haz_suelo.py, que va antes): asi lo que se ve y lo que se toca casan al milimetro."""

    def __init__(self):
        from haz_suelo import Pisa
        self.p = Pisa(os.path.dirname(SALE))

    def __call__(self, x, y):
        return self.p.terreno(x, y)

    def acera(self, x, y):
        return self.p.acera(x, y)


# ---------------------------------------------------------------- suelo
def trocea(geo, x0, y0, paso):
    """La superficie en triangulos de menos de `paso`, para que siga el terreno. Los bordes de dos superficies vecinas casan: se cortan por las mismas lineas."""
    if geo is None or geo.is_empty:
        return np.zeros((0, 3, 2))
    g = np.arange(0, L, paso)
    X, Y = np.meshgrid(x0 + g, y0 + g)
    c = shapely.box(X.ravel(), Y.ravel(), X.ravel() + paso, Y.ravel() + paso)
    shapely.prepare(geo)
    c = c[shapely.intersects(geo, c)]
    p = shapely.get_parts(shapely.intersection(geo, c))
    p = p[(shapely.get_type_id(p) == 3) | (shapely.get_type_id(p) == 6)]
    p = p[shapely.area(p) > 1e-4]
    if not len(p):
        return np.zeros((0, 3, 2))
    t = shapely.get_parts(shapely.constrained_delaunay_triangles(p))
    q = shapely.get_coordinates(t).reshape(-1, 4, 2)[:, :3]
    a = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])
    q[a < 0] = q[a < 0][:, ::-1]
    return q[np.abs(a) > 1e-6]


def rectas():
    """Los trozos rectos de las calles, para poner las baldosas a escuadra con su bordillo: (lineas, rumbo de cada una)."""
    if not hasattr(rectas, "l"):
        with open(os.path.join(DATOS, "red.json"), encoding="utf-8") as f:
            tr = [np.array(q["linea"], float) for q in json.load(f)["tramos"] if len(q.get("linea") or []) > 1]
        G, R = [], []
        for c in tr:
            i = 0
            while i < len(c) - 1:                                          # se alarga mientras no se desvie mas de 25 cm de la cuerda
                j = i + 1
                while j + 1 < len(c):
                    u = c[j + 1] - c[i]
                    l = np.hypot(*u) or 1.
                    if np.abs((c[i:j + 2, 0] - c[i, 0]) * u[1] - (c[i:j + 2, 1] - c[i, 1]) * u[0]).max() / l > .25:
                        break
                    j += 1
                d = c[j] - c[i]
                if np.hypot(*d) > .5:
                    G.append(LineString(c[i:j + 1]))
                    R.append(math.atan2(d[1], d[0]) % math.pi)
                i = j
        rectas.l = shapely.STRtree(G), np.array(R)
    return rectas.l


def pon_suelo(M, Z, q, sube, mat, col=(128, 128, 128), sem=0, aros=None, ex=0):
    """sube: True = a la altura de la acera; False = a la de la calzada. En las aceras, las uv van giradas con la calle: metros a lo largo y de lado."""
    if not len(q):
        return
    if aros:                                                              # u = metros a lo largo del aro mas cercano, v = lo que se aparta de el
        T, LS = shapely.STRtree(aros), np.array(aros, object)
        k = LS[T.nearest(shapely.points(q.mean(1)))]
        v = np.round(q.reshape(-1, 2), 3)
        P_ = shapely.points(v)
        k = np.repeat(k, 3)
        i, uv = np.arange(len(v)), np.c_[shapely.line_locate_point(k, P_), shapely.distance(k, P_)]
        d = uv[:, 0].reshape(-1, 3)
        uv[:, 0] = np.where(np.ptp(d, axis=1, keepdims=True) > 12, d[:, :1], d).ravel()      # el triangulo que cae donde el aro se cierra
    elif mat == ACERA and sem != 1:
        T, R = rectas()
        k = T.nearest(shapely.points(q.mean(1)))
        v, i = np.unique(np.c_[np.round(q.reshape(-1, 2), 3), np.repeat(R[k], 3)], axis=0, return_inverse=True)
        co, se = np.cos(v[:, 2]), np.sin(v[:, 2])
        v, uv = v[:, :2], np.c_[v[:, 0] * co + v[:, 1] * se, -v[:, 0] * se + v[:, 1] * co]
    else:
        v, i = np.unique(np.round(q.reshape(-1, 2), 3), axis=0, return_inverse=True)
        uv = v
    z = Z(v[:, 0], v[:, 1])
    alza = Z.acera(v[:, 0], v[:, 1]) if sube else 0.
    e = 1.
    gx, gy = (Z(v[:, 0] + e, v[:, 1]) - Z(v[:, 0] - e, v[:, 1])) / (2 * e), (Z(v[:, 0], v[:, 1] + e) - Z(v[:, 0], v[:, 1] - e)) / (2 * e)
    n = np.c_[-gx, -gy, np.ones(len(v))]
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    M.tris(np.c_[v, z + alza].tolist(), i.reshape(-1, 3).tolist(), n.tolist(), uv.tolist(), col, mat, sem, ex)


def calles_medidas(que):
    """Lo de datos\\calles\\*.json: calles medidas de punta a punta (barrio-miradas)."""
    if not hasattr(calles_medidas, "l"):
        calles_medidas.l, d = [], os.path.join(DATOS, "calles")
        for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if n.endswith(".json"):
                with open(os.path.join(d, n), encoding="utf-8") as f:
                    calles_medidas.l.append(json.load(f))
    return [q for c in calles_medidas.l if isinstance(c, dict) for q in c.get(que) or [] if isinstance(q, dict)]


def a_bandas(g, banda, hueco, sesgo):
    """Un poligono lleno de bandas: atravesadas al lado largo (paso de peatones) o al sesgo y con su borde (isleta pintada)."""
    c = np.array(shapely.oriented_envelope(g).exterior.coords)[:4]
    a, b = c[1] - c[0], c[2] - c[1]
    if np.hypot(*a) < np.hypot(*b):
        a, b = b, a
    u = a / np.hypot(*a)                                                  # a lo largo del poligono
    g0 = math.pi / 4 if sesgo else math.pi / 2
    d = np.array([u[0] * math.cos(g0) - u[1] * math.sin(g0), u[0] * math.sin(g0) + u[1] * math.cos(g0)])
    n = np.array([d[1], -d[0]])
    o = np.array([g.centroid.x, g.centroid.y])
    r = g.length
    t = [shapely.Polygon([o + n * (k * (banda + hueco)) - d * r, o + n * (k * (banda + hueco)) + d * r, o + n * (k * (banda + hueco) + banda) + d * r, o + n * (k * (banda + hueco) + banda) - d * r]) for k in range(-int(r / (banda + hueco)) - 1, int(r / (banda + hueco)) + 2)]
    dentro = unary_union(t).intersection(g)
    return unary_union([dentro, g.difference(g.buffer(-.12))]) if sesgo else dentro


def del_suelo(m):
    """El dibujo de una marca medida: raya, flecha, cebra o parche."""
    que, a = m["que"], float(m.get("ancho") or .1)
    if que == "parche" and m.get("poligono"):
        p = m["poligono"]
        return pol(p if isinstance(p[0][0], (list, tuple)) else [p])
    if que == "cebreado" and m.get("poligono"):                           # una isleta pintada: barras al sesgo y su borde
        p = m["poligono"]
        return a_bandas(pol(p if isinstance(p[0][0], (list, tuple)) else [p]).buffer(0), float(m.get("banda") or .5), float(m.get("hueco") or float(m.get("banda") or .5) * 1.6), True)
    if que == "parche" and "x" in m:
        g = math.radians(float(m.get("rumbo") or 0))
        u, v, l = np.array([math.sin(g), math.cos(g)]), np.array([math.cos(g), -math.sin(g)]), float(m["largo"]) / 2
        c = np.array([m["x"], m["y"]])
        r = Azar("%.1f %.1f" % (m["x"], m["y"]))                          # cortado a sierra, pero no a escuadra
        return Polygon([c + u * l * i * r(.88, 1.1) + v * a / 2 * j * r(.94, 1.04) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]).buffer(0)
    if not m.get("linea") or len(m["linea"]) < 2:
        return None
    ln = LineString(m["linea"])
    if que == "grieta":                                                  # la junta entre dos tiras de asfalto: casi recta, algo temblona, a ratos se cierra
        r = Azar("grieta %.0f %.0f" % tuple(m["linea"][0]))
        s_ = np.arange(0, ln.length, float(m.get("paso") or .45))
        c = np.array([ln.interpolate(k).coords[0] for k in s_])
        if len(c) < 3:
            return None
        d = np.gradient(c, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        d = np.c_[d[:, 1], -d[:, 0]]
        n = len(c)
        k = np.convolve([r(-1, 1) for _ in range(n + 4)], np.ones(5) / 5, "valid") * .075
        w = np.array([a * .5 * (r(.45, 1.5) if r() < .93 else .12) for _ in range(n)])
        return Polygon(np.r_[c + d * (k + w)[:, None], (c + d * (k - w)[:, None])[::-1]]).buffer(0)
    if que.startswith("raya"):
        if not m.get("trazo"):
            return ln.buffer(a / 2, cap_style="flat")
        s, o, tr, hu = 0., [], float(m["trazo"]), float(m.get("hueco") or m["trazo"])
        while s < ln.length:
            o.append(shapely.ops.substring(ln, s, min(ln.length, s + tr)).buffer(a / 2, cap_style="flat"))
            s += tr + hu
        return shapely.MultiPolygon([q for q in o if not q.is_empty])
    p, q = np.array(m["linea"][0], float), np.array(m["linea"][-1], float)
    W = float(np.hypot(*(q - p)))
    u = (q - p) / W
    v = np.array([u[1], -u[0]])
    en = lambda s, d: tuple(p + u * s + v * d)
    if que == "flecha_recta":
        c = W - min(1.6, W * .38)
        return Polygon([en(0, -.075), en(c, -.075), en(c, -a / 2), en(W, 0), en(c, a / 2), en(c, .075), en(0, .075)])
    if que == "flecha_dos_puntas":                                       # a izquierda o a derecha
        c, k = W * .62, a / 2
        lado = lambda s: Polygon([en(c - .55, 0), en(c, s * .10), en(c, s * (k - .55)), en(c - .28, s * (k - .55)), en(c + .10, s * k), en(c + .48, s * (k - .55)), en(c + .20, s * (k - .55)), en(c + .20, 0)]).buffer(0)
        return unary_union([Polygon([en(0, -.075), en(c, -.075), en(c, .075), en(0, .075)]), lado(1), lado(-1)])
    if que == "cebra":
        b = float(m.get("banda") or .5)
        n = max(2, int(round((a + b) / (2 * b))))
        return shapely.MultiPolygon([Polygon([en(0, d), en(W, d), en(W, d + b), en(0, d + b)]) for d in (-a / 2 + 2 * b * k for k in range(n))])
    return None


def rayas_suaves():
    """Los ejes, bordes y carriles de todo el mapa, unidos de tesela a tesela y sin los temblores de haberlos seguido en la foto aerea: [(marca, linea)]."""
    if not hasattr(rayas_suaves, "l"):
        G = {}
        for n in sorted(os.listdir(os.path.join(DATOS, "marcas"))):
            with open(os.path.join(DATOS, "marcas", n), encoding="utf-8") as f:
                for m in json.load(f):
                    if m.get("tipo") in ("eje", "borde", "carril") and len(m.get("linea") or []) > 1:
                        G.setdefault((m["tipo"], str(m.get("trazo")), m.get("color"), m.get("ancho"), m.get("gastado")), (m, []))[1].append(LineString(m["linea"]))
        rayas_suaves.l = []
        for m, l in G.values():
            for g in shapely.get_parts(shapely.line_merge(shapely.set_precision(shapely.MultiLineString(l), .02))):
                if g.length > 12:
                    n = max(4, int(g.length / 1.))
                    c = np.array([g.interpolate(k, normalized=True).coords[0] for k in np.linspace(0, 1, n + 1)])
                    e = np.array([g.interpolate(k, normalized=True).coords[0] for k in np.linspace(0, 1, n + 1)])
                    for _ in range(60):                                   # se alisa tirando de cada punto hacia sus vecinos, sin apartarse mas de 30 cm de lo medido
                        e[1:-1] += .5 * ((e[:-2] + e[2:]) / 2 - e[1:-1])
                        d = e - c
                        k = np.minimum(1, .30 / np.maximum(1e-6, np.hypot(*d.T)))[:, None]
                        e = c + d * k
                    g = LineString(e)
                rayas_suaves.l.append((m, g))
    return rayas_suaves.l


def gastado(t):
    """Los anos de una calle que no se ha medido de cerca: la junta de las dos tiras de asfalto abierta a ratos, zanjas de los servicios y remiendos. En el mismo formato que lo medido."""
    if not hasattr(gastado, "T"):
        with open(os.path.join(DATOS, "red.json"), encoding="utf-8") as f:
            R = json.load(f)["tramos"]
        gastado.T = [(i, q) for i, q in enumerate(R) if q.get("tipo") in ("residential", "living_street", "unclassified", "tertiary") and not q.get("mal") and (q.get("firme") or "asfalto") == "asfalto" and len(q["linea"]) > 1]
        gastado.A = shapely.STRtree([LineString(q["linea"]) for _, q in gastado.T])
        g = [del_suelo(m) for m in calles_medidas("suelo") if m.get("que") in ("parche", "grieta")]
        gastado.no = unary_union([k.buffer(6.) for k in g if k is not None and not k.is_empty] or [Polygon()])
    o = []
    for k in gastado.A.query(box(t[0] * L - 12, t[1] * L - 12, t[0] * L + L + 12, t[1] * L + L + 12)):
        i, q = gastado.T[k]
        ln, W, r = LineString(q["linea"]), float(q.get("ancho") or 6), Azar("gastado %d" % i)
        if ln.length < 14 or W < 4:
            continue
        lados = ([r(-.5, .5)] if r() < .7 else []) + ([(W / 2 - r(.9, 1.7)) * (1 if r() < .5 else -1)] if r() < .4 else [])
        for d in lados:
            c_ = ln.offset_curve(d)
            if c_.is_empty or c_.geom_type != "LineString":
                continue
            s = r(0, 14)
            while s < c_.length - 5:
                e = min(c_.length, s + r(9, 36))
                o.append(dict(que="grieta", linea=list(shapely.ops.substring(c_, s, e).coords), ancho=r(.03, .065), paso=.9))
                s = e + r(5, 45)
        for que, s, paso in (("zanja", r(12, 90), (70, 190)), ("remiendo", r(5, 40), (20, 70))):
            while s < ln.length - 4:
                p, p2 = np.array(ln.interpolate(s).coords[0]), np.array(ln.interpolate(s + .5).coords[0])
                u = (p2 - p) / max(1e-6, np.hypot(*(p2 - p)))
                v = np.array([u[1], -u[0]])
                if que == "zanja":                                        # de acera a acera, algo torcida
                    a, b, x = r(.24, .36), r(-.5, .5), W * .5 + .3
                    g = [p + v * x + u * (b + a), p - v * x + u * (-b + a), p - v * x + u * (-b - a), p + v * x + u * (b - a)]
                    parte = r(.74, .90)
                else:
                    a, b = r(.4, 1.7), r(.3, .85)
                    x = r(-W / 2 + 1., W / 2 - 1.)
                    g = [p + v * (x + b * j * r(.92, 1.06)) + u * a * i_ * r(.9, 1.08) for i_, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                    parte = r(.70, .93)
                if not gastado.no.contains(shapely.Point(p)):
                    o.append(dict(que="parche", poligono=[[tuple(w) for w in g]], parte=parte, tapa_la_pintura=que == "zanja"or r() < .5, asfalto=True))
                s += r(*paso)
    return o


def pinta(M, Z, q, t):
    """Las marcas viales sobre los mismos triangulos de la calzada, 4 mm por encima: no se hunden ni flotan. q = triangulos de la calzada (n, 3, 2)."""
    l, sueltas = lee("marcas", t) or [], calles_medidas("suelo") + gastado(t)
    if not (l or sueltas) or not len(q):
        return
    G = []
    cuadro = box(t[0] * L, t[1] * L, t[0] * L + L, t[1] * L + L)
    cebras = [pol(m["poligono"]) for m in l if m.get("tipo") == "paso_cebra" and m.get("poligono")]
    for m in sueltas:
        g = del_suelo(m)
        if g is None or not g.intersects(cuadro) or m["que"] == "cebra" and any(g.distance(k) < 3 for k in cebras):
            continue
        # un parche de asfalto se da como parte del asfalto de alrededor (semilla: 100 = igual); el de mortero, con su color; la grieta, semilla 1
        G += [(k, rgb(m.get("color") or "#d9d7d0"), PARCHE if m["que"] in ("parche", "grieta") else PINTURA, 1 if m["que"] == "grieta" else int(100 * float(m.get("parte") or .83)) if m.get("tapa_la_pintura") or m.get("asfalto") else 0) for k in shapely.get_parts(g)]
    tapado = [g_ for g_ in (del_suelo(m) for m in sueltas if m.get("tapa_la_pintura")) if g_ is not None]
    tapado = unary_union(tapado) if tapado else None                      # un parche nuevo encima de la raya
    if tapado is not None:
        G = [(k.difference(tapado) if mt == PINTURA else k, cl, mt, *se) for k, cl, mt, *se in G]
    calle = [LineString(m["linea"]) for m in sueltas if str(m.get("que")).startswith("raya") and len(m.get("linea") or []) > 1]
    calle = unary_union([k.buffer(7.) for k in calle]) if calle else None      # en una calle medida, solo sus rayas (las cebras valen)
    l = [m for m in l if m.get("tipo") not in ("eje", "borde", "carril")]
    for m, g in rayas_suaves():
        l += [{**m, "linea": np.array(k.coords).tolist()} for k in shapely.get_parts(g.intersection(cuadro)) if k.geom_type == "LineString" and k.length > .3]
    for m in l:
        if calle is not None and m.get("tipo") != "paso_cebra":
            k = LineString(m["linea"]) if m.get("linea") and len(m["linea"]) > 1 else pol(m["poligono"]) if m.get("poligono") else None
            if k is not None and calle.contains(k.centroid):
                continue
        col = (63, 121, 196) if "azul" in (m.get("color") or "") else (222, 178, 60) if "amarill" in (m.get("color") or "") else (226, 225, 220)
        a, tr = float(m.get("ancho") or .12), m.get("trazo")
        usada = 60 if m["tipo"] in ("eje", "borde", "carril") else 0      # cuanto se la han comido las ruedas (0 a 100)
        if m["tipo"] in ("eje", "borde", "carril"):                       # en las fotos de coche son finas y estan gastadas
            a, col = min(a, .105), tuple(int(v * .90) for v in col) if col[2] > 200 else col
        if m.get("gastado"):                                              # borrada a medias: tira al color del asfalto
            col = tuple(int(v * (1 - m["gastado"]) + w_ * m["gastado"]) for v, w_ in zip(col, (138, 133, 126)))
        if m.get("poligono") and (m["tipo"] == "cebreado" or m["tipo"] == "paso_cebra" and len(m["poligono"][0]) > 5):
            G += [(k, col) for k in shapely.get_parts(a_bandas(pol(m["poligono"]), *(tr or (.5, .5)), m["tipo"] == "cebreado"))]
        elif m.get("poligono") and m["tipo"] == "paso_cebra":             # bandas de medio metro en el sentido de la marcha: reparten el lado largo
            p = np.array(m["poligono"][0], float)[:4]
            if np.hypot(*(p[1] - p[0])) > np.hypot(*(p[2] - p[1])):
                p = np.roll(p, -1, axis=0)
            w = float(np.hypot(*(p[2] - p[1])))                           # de acera a acera
            n = max(2, int(round((w + .5) / 1.)))
            for k in range(n):
                s0, s1 = (k + .02) / (n - .5), (k + .5) / (n - .5)
                if s1 > 1.01:
                    break
                G.append((Polygon([p[1] + (p[2] - p[1]) * s0, p[1] + (p[2] - p[1]) * s1, p[0] + (p[3] - p[0]) * s1, p[0] + (p[3] - p[0]) * s0]).buffer(0), col))
        elif m.get("poligono"):
            G.append((pol(m["poligono"]), col))
        elif m.get("linea") and len(m["linea"]) > 1:
            g = LineString(m["linea"])
            if tr:
                s, paso = 0., tr[0] + tr[1]
                while s < g.length:
                    G.append((shapely.ops.substring(g, s, min(g.length, s + tr[0])).buffer(a / 2, cap_style="flat"), col, PINTURA, usada))
                    s += paso
            else:
                G.append((g.buffer(a / 2, cap_style="flat", join_style="mitre"), col, PINTURA, usada))
    T = shapely.polygons(q)
    A = shapely.STRtree(T)
    z = Z(q[:, :, 0].ravel(), q[:, :, 1].ravel()).reshape(-1, 3)
    for g, col, *mat in [(k, cl, *mt) for g_, cl, *mt in G for k in shapely.get_parts(g_)]:
        if g.is_empty or g.geom_type != "Polygon":
            continue
        for k in A.query(g, predicate="intersects"):
            i = g.intersection(T[k])
            if i.area < 1e-4:
                continue
            tr = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(i))).reshape(-1, 4, 2)[:, :3]
            if not len(tr):
                continue
            ar = (tr[:, 1, 0] - tr[:, 0, 0]) * (tr[:, 2, 1] - tr[:, 0, 1]) - (tr[:, 1, 1] - tr[:, 0, 1]) * (tr[:, 2, 0] - tr[:, 0, 0])
            tr[ar < 0] = tr[ar < 0][:, ::-1]
            v = tr.reshape(-1, 2)
            a, b, c = q[k]
            d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            w1 = ((v[:, 0] - a[0]) * (c[1] - a[1]) - (v[:, 1] - a[1]) * (c[0] - a[0])) / d
            w2 = ((b[0] - a[0]) * (v[:, 1] - a[1]) - (b[1] - a[1]) * (v[:, 0] - a[0])) / d
            h = z[k, 0] * (1 - w1 - w2) + z[k, 1] * w1 + z[k, 2] * w2 + (.002 if mat and mat[0] == PARCHE else .004)
            M.tris(np.c_[v, h].tolist(), np.arange(len(v)).reshape(-1, 3).tolist(), (0., 0., 1.), v.tolist(), col, mat[0] if mat else PINTURA, mat[1] if len(mat) > 1 else 0)


def avenidas():
    """Los ejes de las avenidas del mapa, en una linea."""
    if not hasattr(avenidas, "l"):
        with open(os.path.join(DATOS, "red.json"), encoding="utf-8") as f:
            avenidas.l = shapely.MultiLineString([q["linea"] for q in json.load(f)["tramos"] if (q.get("nombre") or "").startswith("Avenida") and len(q["linea"]) > 1])
    return avenidas.l


def fondo(M, Z, x0, y0, paso=5.):
    """Un suelo basto por debajo de todo: si entre dos piezas queda una rendija, se ve tierra y no cielo."""
    g = np.arange(-1., L + 1.01, 1.)
    X, Y = np.meshgrid(x0 + g, y0 + g)
    h = ndimage.minimum_filter(Z(X.ravel(), Y.ravel()).reshape(X.shape), size=int(2 * paso) + 1, mode="nearest") - .10
    i = np.unique(np.r_[np.arange(0, len(g), int(paso)), len(g) - 1])
    V = np.stack([X[np.ix_(i, i)], Y[np.ix_(i, i)], h[np.ix_(i, i)]], -1).reshape(-1, 3)
    n = len(i)
    a = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)[None]).ravel()
    T = np.concatenate([np.c_[a, a + 1, a + n + 1], np.c_[a, a + n + 1, a + n]])
    M.tris(V.tolist(), T.tolist(), (0., 0., 1.), V[:, :2].tolist(), (128, 128, 128), RESTO)


def pintadas(t):
    """Las medianas pintadas: [(poligono, color de arriba o None, color de los bloques del bordillo, metros de cada bloque)]."""
    if not hasattr(pintadas, "l"):
        p = os.path.join(AQUI, "medianas.json")
        pintadas.l = []
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                pintadas.l = json.load(f)["medianas"]
    s = []
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for q in lee("aceras", (t[0] + i, t[1] + j)) or []:
                if q.get("tipo") not in ("mediana", "isleta"):
                    continue
                g = pol(q["poligono"])
                k = q.get("pintura") or next((m for m in pintadas.l if g.distance(shapely.Point(m["en"])) < 1.8), None)
                if k:
                    s.append((g, rgb(k["arriba"]) if k.get("arriba") else None, rgb(k["borde"]) if k.get("borde") else None, float(k.get("bloque") or 1.)))
    return s


def suelo(M, K, Z, t):
    """Calzada, bordillo, acera y lo demas (la foto aerea), sin rendijas y sin pisarse."""
    x0, y0 = t[0] * L, t[1] * L
    fondo(M, Z, x0, y0)
    cuadro = box(x0, y0, x0 + L, y0 + L)
    junta = lambda capa, f=None: unary_union([pol(q["poligono"]) for q in (lee(capa, t) or []) if f is None or f(q)] or [Polygon()]).buffer(0)
    tierra = junta("calzadas", lambda q: q.get("firme") == "tierra")
    calz = shapely.segmentize(junta("calzadas", lambda q: q.get("firme") != "tierra").difference(tierra), .8)      # puntos seguidos: el bordillo sube y baja en los vados
    acer = junta("aceras").difference(calz).difference(tierra)
    roja = junta("aceras", lambda q: "roja" in (q.get("tipo") or ""))
    verde = junta("aceras", lambda q: q.get("tipo") == "isleta")          # el centro de las rotondas: tierra y plantas, como sale en la foto
    lisa = junta("aceras", lambda q: q.get("tipo") == "mediana")          # la mediana es hormigon liso, no baldosa
    if not roja.is_empty:                                                 # la baldosa roja va pegada al bordillo; mas alla de tres metros es tierra (el pinar)
        borde = unary_union([pol(q["poligono"]) for i in (-1, 0, 1) for j in (-1, 0, 1) for q in lee("calzadas", (t[0] + i, t[1] + j)) or []]).buffer(3.2)
        verde = unary_union([verde, roja.difference(borde)])
        roja = roja.intersection(borde)
    de_linea = lambda m, mas=0.: Polygon([*map(tuple, m["linea"]), *[(x + m["hacia"][0] * (float(m.get("largo") or 2.6) + mas), y + m["hacia"][1] * (float(m.get("largo") or 2.6) + mas)) for x, y in m["linea"][::-1]]]).buffer(0)
    medido = [m for m in calles_medidas("suelo") if m.get("linea") and m.get("hacia")]
    ado = [(pol(m["poligono"] if isinstance(m["poligono"][0][0], (list, tuple)) else [m["poligono"]]), rgb(m.get("color") or "#a5674c")) for m in calles_medidas("suelo") if m.get("que") == "adoquin" and m.get("poligono")]
    ado += [(de_linea(m, .4), rgb(m.get("color") or "#a5674c")) for m in medido if m["que"] == "adoquin"]
    ado = [(g.intersection(acer).buffer(0), k) for g, k in ado if g.intersects(cuadro)]      # delante de las cocheras: adoquin pequeno
    piedra = calz.buffer(.14, join_style="mitre").difference(calz).intersection(acer.buffer(.02)).intersection(cuadro).buffer(0)
    pl = playa.suelos(DATOS, cuadro)                                       # el paseo y la arena, con su material
    if pl:
        g_ = unary_union([g.buffer(0) for g, _ in pl])
        acer = acer.buffer(0).difference(g_).buffer(0)
        piedra = piedra.buffer(0).difference(g_).buffer(0)
        pl = [(g.buffer(0).difference(calz).buffer(0).difference(tierra).buffer(0), q_) for g, q_ in pl]
    resto = cuadro.difference(unary_union([calz, tierra, acer, piedra, *[g for g, _ in pl]]))
    acer = acer.difference(piedra)
    if pl:
        playa.pinta_suelos(types.SimpleNamespace(**globals()), M, Z, t, pl)
    q = trocea(calz, x0, y0, 5.)
    pon_suelo(M, Z, q, False, CALZADA)
    pinta(M, Z, q, t)
    pon_suelo(M, Z, trocea(tierra, x0, y0, 5.), False, TIERRA)
    for g, k in ado:
        g = g.intersection(acer).buffer(0)
        pon_suelo(M, Z, trocea(g, x0, y0, 5.), True, ACERA, k, 6)
        acer = acer.difference(g).buffer(0)
    for m in calles_medidas("suelo"):                                     # pano de baldosa de otro color, alcorque de tierra, y aparcamiento de hormigon a ras
        if m.get("que") not in ("baldosa", "alcorque", "aparcamiento") or not m.get("poligono"):
            continue
        g = pol(m["poligono"] if isinstance(m["poligono"][0][0], (list, tuple)) else [m["poligono"]])
        if not g.intersects(cuadro):
            continue
        g, acer = shapely.set_precision(g.buffer(0), .002).buffer(0), shapely.set_precision(acer, .002).buffer(0)      # a una rejilla de 2 mm: dos panos que se tocan a medio pelo hacian fallar el recorte
        k = g.intersection(acer).buffer(0)
        col = rgb(m.get("color") or "#c98d7f")
        if m["que"] == "alcorque":
            pon_suelo(M, Z, trocea(k, x0, y0, 5.), True, TIERRA)
        elif m["que"] == "baldosa":
            pon_suelo(M, Z, trocea(k, x0, y0, 5.), True, ACERA, col, 7, None, 0)
        else:
            pon_suelo(M, Z, trocea(k, x0, y0, 5.), True, PARCHE, col, 0)
            k2 = g.intersection(calz).intersection(cuadro).buffer(0)      # lo que ya es calzada, un dedo por encima
            if not k2.is_empty:
                pon_suelo(M, lambda a_, b_: Z(a_, b_) + .003, trocea(k2, x0, y0, 5.), False, PARCHE, col, 0)
        acer = acer.difference(k).buffer(0)
    for m in calles_medidas("suelo"):                                     # una explanada de asfalto a ras de la acera
        if m.get("que") == "explanada" and m.get("zona"):
            g = Polygon(m["zona"]).buffer(0).intersection(cuadro).buffer(0).difference(calz).buffer(0).difference(piedra).buffer(0)
            pon_suelo(M, Z, trocea(g, x0, y0, 5.), True, PARCHE, rgb(m.get("color") or "#8f8f8b"), 0)
            acer, resto = acer.difference(g).buffer(0), resto.difference(g).buffer(0)
    f_ = (lee_de(os.path.join(os.path.dirname(SALE), "frentes"), t) or {}).get("frentes", [])
    for g in [LineString(k["linea"]).buffer(1., cap_style="flat").intersection(acer).buffer(0) for k in f_ if k.get("finca", "")[:7] in GRAVA and k.get("visto")]:      # una franja de grava entre la acera y la tapia
        pon_suelo(M, Z, trocea(g, x0, y0, 5.), True, ACERA, (150, 147, 141), 8)
        acer = acer.difference(g).buffer(0)
    pon_suelo(M, Z, trocea(acer.difference(roja).difference(verde).difference(lisa), x0, y0, 5.), True, ACERA)
    pin = pintadas(t)
    arr = unary_union([g for g, a, _, _ in pin if a]) if pin else Polygon()
    for g, a, _, _ in pin:
        if a:
            pon_suelo(M, Z, trocea(acer.intersection(g).intersection(lisa), x0, y0, 5.), True, ACERA, a, 4)      # 4: hormigon pintado
    pon_suelo(M, Z, trocea(acer.intersection(lisa).difference(roja).difference(verde).difference(arr), x0, y0, 5.), True, ACERA, (186, 178, 164), 3)              # 3: hormigon con pintura blanca a trozos
    pon_suelo(M, Z, trocea(acer.intersection(roja), x0, y0, 5.), True, ACERA, (128, 128, 128), 2)
    pon_suelo(M, Z, trocea(acer.intersection(verde).difference(roja), x0, y0, 5.), True, RESTO)
    pon_suelo(M, Z, trocea(resto, x0, y0, 10.), True, RESTO)
    aros = [k for p in shapely.get_parts(shapely.normalize(calz)) for k in ([p.exterior, *p.interiors] if not p.is_empty else [])]
    bor = [(g.buffer(.32), b, int(round(m * 20))) for g, _, b, m in pin if b]
    for m in medido:                                                      # bordillo amarillo de una cochera, o a bloques blancos y negros
        if m["que"] in ("bordillo_amarillo", "bordillo_blanco_negro") and de_linea(m).intersects(cuadro):
            bor.append((de_linea(m, .6).buffer(0), (214, 178, 46) if m["que"].endswith("amarillo") else (44, 44, 46), 9 if m["que"].endswith("amarillo") else int(round(float(m.get("bloque") or .55) * 20))))
    for g, b, k_ in bor:
        if k_ == 9:
            pon_suelo(M, Z, trocea(piedra.intersection(g), x0, y0, 5.), True, ACERA, b, 1, aros)
            piedra = piedra.difference(g).buffer(0)
            continue
        pon_suelo(M, Z, trocea(piedra.intersection(g), x0, y0, 5.), True, ACERA, b, 5, aros, k_)      # 5: bloques de color y blancos; ex = lo que mide cada uno, en veinteavos de metro
        piedra = piedra.difference(g).buffer(0)
    pon_suelo(M, Z, trocea(piedra, x0, y0, 5.), True, ACERA, (180, 170, 153), 1, aros)
    # la cara del bordillo: todo borde de calzada que no sea el corte de la tesela
    for p in shapely.get_parts(shapely.normalize(calz)):
        for j, a in enumerate([p.exterior, *p.interiors]):
            c = np.array(a.coords)
            if a.is_ccw != (j == 0):                                     # la calzada, siempre a la izquierda de quien recorre el borde
                c = c[::-1]
            z, al = Z(c[:, 0], c[:, 1]), Z.acera(c[:, 0], c[:, 1])
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
            for k in range(len(c) - 1):
                a_, b_ = c[k], c[k + 1]
                m = (a_ + b_) / 2
                if min(abs(m[0] - x0), abs(m[0] - x0 - L)) < .01 and abs(a_[0] - b_[0]) < .02 or min(abs(m[1] - y0), abs(m[1] - y0 - L)) < .01 and abs(a_[1] - b_[1]) < .02:
                    continue
                if s[k + 1] - s[k] < .01 or max(al[k], al[k + 1]) < .004:
                    continue
                # la calzada queda a la izquierda: la cara mira hacia ella
                de_, k_ = next(((b, k_) for g, b, k_ in bor if g.contains(shapely.Point(m))), (None, 9)) if bor else (None, 9)
                K.quad((b_[0], b_[1], z[k + 1] - .02), (a_[0], a_[1], z[k] - .02), (a_[0], a_[1], z[k] + al[k]), (b_[0], b_[1], z[k + 1] + al[k + 1]), [(s[k + 1], 0), (s[k], 0), (s[k], .16), (s[k + 1], .16)], de_ or (176, 166, 149), HORMIGON, 0, k_, (190, 190, 255, 255))


# ---------------------------------------------------------------- casas
def pared(M, p, q, z0, z1, huecos, col, mat, sem, zoc=None, ao0=200, ex=0):
    """Un trozo de pared de p a q (vista desde fuera, de izquierda a derecha) con sus huecos (u0, u1, v0, v1): se parte en rectangulos alrededor de ellos."""
    W = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / W, (q[1] - p[1]) / W
    en = lambda u, v: (p[0] + ux * u, p[1] + uy * u, z0 + v)
    H = z1 - z0
    U = sorted({0., W, *[h[0] for h in huecos], *[h[1] for h in huecos]})
    n = (uy, -ux, 0.)
    for a, b in zip(U[:-1], U[1:]):
        if b - a < 1e-3:
            continue
        m = (a + b) / 2
        V = sorted([(h[2], h[3]) for h in huecos if h[0] < m < h[1]])
        v = 0.
        for c, d in [*V, (H, H)]:
            if c - v > 1e-3:
                l_ = ((v, min(c, zoc[0]), zoc[1], zoc[2]), (max(v, zoc[0]), c, col, mat)) if zoc else ((v, c, col, mat),)
                if len(huecos):                                          # la sombra del pie acaba a 1,6 m en todos los trozos: si no, los de al lado de un hueco salen de otro tono
                    l_ = [t_ for e, f, k, mm in l_ for t_ in (((e, 1.6, k, mm), (1.6, f, k, mm)) if e < 1.55 and f > 1.65 else ((e, f, k, mm),))]
                for e, f, k, mm in l_:
                    if f - e > 1e-3:
                        s = lambda w: int(ao0 + (255 - ao0) * min(1., w / 1.6))
                        M.quad(en(a, e), en(b, e), en(b, f), en(a, f), [(a, e), (b, e), (b, f), (a, f)], k, mm, sem, ex if mm == mat else 0, (s(e), s(e), s(f), s(f)), n)
            v = d


def hueco(M, Q, p, u, n, z, h, tipo, r, casa, sem):
    """Lo que hay dentro de un hueco: jambas, marco, cristal y persiana; puerta; o porton. p = esquina de abajo a la izquierda de la pared; u, n = a lo largo y hacia fuera."""
    if tipo == "logia":
        return logia(M, Q, p, u, n, z, h, r, casa, sem)
    if tipo == "tendedero":
        return tendedero(M, Q, p, u, n, z, h, r, casa, sem)
    if tipo == "esquina":
        return peto_de_terraza(M, Q, p, u, n, z, h, casa, sem)
    u0, u1, v0, v1 = h
    fondo = .20 if tipo != "porton" else .14
    en = lambda a, b, d: (p[0] + u[0] * a - n[0] * d, p[1] + u[1] * a - n[1] * d, z + b)
    W, H = u1 - u0, v1 - v0
    c, ja = casa["pared"], (225, 225, 150, 150)
    M.quad(en(u0, v0, 0), en(u0, v0, fondo), en(u0, v1, fondo), en(u0, v1, 0), [(0, v0), (fondo, v0), (fondo, v1), (0, v1)], c, ENLUCIDO, sem, 0, (ja[0], ja[2], ja[2], ja[0]))
    M.quad(en(u1, v0, fondo), en(u1, v0, 0), en(u1, v1, 0), en(u1, v1, fondo), [(0, v0), (fondo, v0), (fondo, v1), (0, v1)], c, ENLUCIDO, sem, 0, (ja[2], ja[0], ja[0], ja[2]))
    M.quad(en(u0, v1, fondo), en(u1, v1, fondo), en(u1, v1, 0), en(u0, v1, 0), [(u0, 0), (u1, 0), (u1, fondo), (u0, fondo)], tono(c, .8), ENLUCIDO, sem, 0, (150, 150, 200, 200))
    M.quad(en(u0, v0, 0), en(u1, v0, 0), en(u1, v0, fondo), en(u0, v0, fondo), [(u0, 0), (u1, 0), (u1, fondo), (u0, fondo)], (176, 172, 163), HORMIGON, sem)
    plano = lambda a, b, d, e, prof, col, mat, ex=0: M.quad(en(a, b, prof), en(d, b, prof), en(d, e, prof), en(a, e, prof), [(a - u0, b - v0), (d - u0, b - v0), (d - u0, e - v0), (a - u0, e - v0)], col, mat, sem, ex)
    if casa.get("recerco") and tipo != "porton":                          # la franja pintada alrededor del hueco, muy de aqui
        g, rc = casa["recerco_ancho"], casa["recerco"]
        o = (p[0], p[1], z)
        b0 = v0 - g if tipo == "ventana" else v0
        for a0, a1, z0_, z1_, ca in ((u0 - g, u0, b0, v1 + g, "fl"), (u1, u1 + g, b0, v1 + g, "fr"), (u0, u1, v1, v1 + g, "ft")) + (((u0, u1, b0, v0, "f"),) if tipo == "ventana" else ()):
            prisma(M, o, u, n, a0, a1, -.02, .0, z + z0_, z + z1_, rc, ENLUCIDO, sem, ca, (245, 255))
    if tipo == "porton":
        plano(u0, v0, u1, v1, fondo, casa["porton"], PERSIANA, 1)
        return
    if tipo == "puerta":
        plano(u0, v0, u1, v1, fondo, casa["marco"], LISO)
        plano(u0 + .06, v0 + .02, u1 - .06, v1 - .06, fondo - .02, casa["puerta"], MADERA)
        return
    m = .055
    plano(u0, v0, u1, v1, fondo, casa["marco"], LISO)
    baja = casa["persianas"](r)
    corte = v1 - m - (H - 2 * m) * baja
    hojas = 2 if W > .8 else 1
    a = (W - m * (hojas + 1)) / hojas
    for k in range(hojas):
        x = u0 + m + k * (a + m)
        if corte > v0 + m + .02:
            plano(x, v0 + m, x + a, corte, fondo + .02, (30, 34, 38), CRISTAL)
    if baja > .02:
        plano(u0 + m * .5, corte, u1 - m * .5, v1 - m * .3, fondo - .03, casa["persiana"], PERSIANA)
    # el alfeizar
    if tipo == "ventana":
        c0 = en((u0 + u1) / 2, v0 - .02, -.02)
        M.caja(c0, (u[0] * (W / 2 + .06), u[1] * (W / 2 + .06), 0), (0, 0, .026), (n[0] * .075, n[1] * .075, 0), (206, 200, 190), HORMIGON, sem)
        if casa["reja"] and v0 < 2.2:                                       # rejas en la planta baja
            if casa.get("volada"):                                          # sale un palmo de la pared, con sus dos costados y sus pletinas: su sombra es lo que se ve
                s_, g_ = .15, .05
                pano(Q, (p[0], p[1], 0), u, n, u0 - g_, u1 + g_, -s_, z + v0 - .03, z + v1 + .03, casa["hierro"], REJA, sem)
                for a_ in (u0 - g_, u1 + g_):
                    k0 = en(a_, v0, 0)
                    pano(Q, (k0[0], k0[1], 0), n, (-n[1], n[0]), 0, s_, 0, z + v0 - .03, z + v1 + .03, casa["hierro"], REJA, sem)
                for y_ in (v0 - .035, v1 + .015):
                    prisma(M, (p[0], p[1], z), u, n, u0 - g_ - .012, u1 + g_ + .012, -s_ - .012, 0, z + y_, z + y_ + .02, casa["hierro"], HIERRO, sem, "fbdt")
            else:
                pano(Q, (p[0], p[1], 0), u, n, u0, u1, -.03, z + v0, z + v1, casa["hierro"], REJA, sem)      # dibujada, no a barras sueltas: de lejos no tiembla
    if tipo == "balcon":
        bl = casa.get("bloque")
        ho, la = (.55, .75) if bl else (.40, .35)                          # medio fondo y lo que sobra a cada lado
        q = en((u0 + u1) / 2, v0 - .07, -ho)
        M.caja(q, (u[0] * (W / 2 + la), u[1] * (W / 2 + la), 0), (0, 0, .07), (n[0] * ho, n[1] * ho, 0), tono(c, .97), ENLUCIDO, sem)
        w, fo = W / 2 + la - .03, 2 * ho - .03
        if bl and bl["peto"]:
            m_, cp = (u0 + u1) / 2, bl.get("color_peto") or casa["imposta"] or c
            for a0, a1, d0, d1 in ((m_ - w, m_ + w, -fo, -fo + .10), (m_ - w, m_ - w + .10, -fo + .10, 0), (m_ + w - .10, m_ + w, -fo + .10, 0)):
                prisma(M, (p[0], p[1], z), u, n, a0, a1, d0, d1, z + v0, z + v0 + .95, cp, ENLUCIDO, sem, "fbdt", (225, 255))
            return
        for (a0, d0, a1, d1) in ((-w, -fo, w, -fo), (-w, 0, -w, -fo), (w, -fo, w, 0)):
            k0, k1 = en((u0 + u1) / 2 + a0, v0 + .98, d0), en((u0 + u1) / 2 + a1, v0 + .98, d1)
            lar = math.hypot(k1[0] - k0[0], k1[1] - k0[1])
            e = ((k1[0] - k0[0]) / lar, (k1[1] - k0[1]) / lar)
            M.caja(((k0[0] + k1[0]) / 2, (k0[1] + k1[1]) / 2, k0[2]), (e[0] * lar / 2, e[1] * lar / 2, 0), (0, 0, .018), (-e[1] * .018, e[0] * .018, 0), casa["hierro"], HIERRO, sem)
            pano(Q, k0, e, (-e[1], e[0]), 0, lar, 0, k0[2] - .98, k0[2], casa["hierro"], REJA, sem, (0, 2)[sem % 2])


def peto_de_terraza(M, Q, p, u, n, z, h, casa, sem):
    """Lo de delante de una terraza: la franja blanca del forjado, el peto y el pasamanos (o la barandilla)."""
    u0, u1, v0, v1 = h
    c = casa["pared"]
    b_ = casa["bloque"]
    if b_.get("faldon"):                                                  # la franja blanca bajo cada peto, y otra encima de la ultima terraza
        for y in (v0,) + ((v1 + b_["alto_faldon"] + .06,) if h[3] > casa["bloque"].get("tope", 1e9) else ()):
            prisma(M, (p[0], p[1], z), u, n, u0 - .22 if b_.get("esquina") else u0 - .05, u1 + .05, -.05, .08, z + y - b_["alto_faldon"], z + y, b_["faldon"], ENLUCIDO, sem, "ftd", (225, 255))
    if b_["peto"]:
        al = float(b_.get("alto_peto") or min(1., (v1 - v0) * .42))
        prisma(M, (p[0], p[1], z), u, n, u0, u1, .0, .10, z + v0, z + v0 + al, b_.get("color_peto") or casa["imposta"] or c, ENLUCIDO, sem, "fbt", (225, 255))
        if b_.get("pasamanos"):
            prisma(M, (p[0], p[1], z), u, n, u0, u1, .02, .07, z + v0 + .96, z + v0 + 1.02, b_["pasamanos"], HIERRO, sem, "fbtd")
            for x in np.linspace(u0 + .05, u1 - .05, max(2, int((u1 - u0) / 1.1) + 1)):
                prisma(M, (p[0], p[1], z), u, n, x - .02, x + .02, .03, .06, z + v0 + al, z + v0 + .97, b_["pasamanos"], HIERRO, sem, "flr")
    else:
        pano(Q, (p[0], p[1], 0), u, n, u0, u1, .04, z + v0, z + v0 + 1., casa["hierro"], REJA, sem, (0, 2)[sem % 2])
        prisma(M, (p[0], p[1], z), u, n, u0, u1, .02, .06, z + v0 + .98, z + v0 + 1.02, casa["hierro"], HIERRO, sem, "fbt")


def logia(M, Q, p, u, n, z, h, r, casa, sem):
    """La terraza metida en la fachada de un bloque: suelo, techo y costados a la sombra, la puerta de cristal al fondo y el peto delante."""
    u0, u1, v0, v1 = h
    fo, c = casa["bloque"].get("fondo", 1.2), casa["pared"]
    en = lambda a, b, d: (p[0] + u[0] * a - n[0] * d, p[1] + u[1] * a - n[1] * d, z + b)
    if casa["bloque"].get("esq_ini") and u0 < .3:                         # abierta tambien por la otra cara: solo queda el pilar de la esquina
        M.caja(en(.11, (v0 + v1) / 2, .11), (u[0] * .11, u[1] * .11, 0), (n[0] * .11, n[1] * .11, 0), (0, 0, (v1 - v0) / 2), c, ENLUCIDO, sem, (4, 5))
        peto_de_terraza(M, Q, p, u, n, z, h, casa, sem)
        u0 = .02
    else:
        M.quad(en(u0, v0, 0), en(u0, v0, fo), en(u0, v1, fo), en(u0, v1, 0), [(0, v0), (fo, v0), (fo, v1), (0, v1)], c, ENLUCIDO, sem, 0, (225, 140, 130, 215))
        peto_de_terraza(M, Q, p, u, n, z, h, casa, sem)
    M.quad(en(u1, v0, fo), en(u1, v0, 0), en(u1, v1, 0), en(u1, v1, fo), [(0, v0), (fo, v0), (fo, v1), (0, v1)], c, ENLUCIDO, sem, 0, (140, 225, 215, 130))
    M.quad(en(u0, v1, fo), en(u1, v1, fo), en(u1, v1, 0), en(u0, v1, 0), [(u0, 0), (u1, 0), (u1, fo), (u0, fo)], c, ENLUCIDO, sem, 0, (120, 120, 190, 190))
    M.quad(en(u0, v0, 0), en(u1, v0, 0), en(u1, v0, fo), en(u0, v0, fo), [(u0, 0), (u1, 0), (u1, fo), (u0, fo)], (172, 140, 118), HORMIGON, sem, 0, (225, 225, 160, 160))
    M.quad(en(u0, v0, fo), en(u1, v0, fo), en(u1, v1, fo), en(u0, v1, fo), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], c, ENLUCIDO, sem, 0, (150, 150, 130, 130))
    a, b = u0 + .25, min(u1 - .25, u0 + .25 + 2.0)                         # la puerta corredera
    plano = lambda x0, y0, x1, y1, d, col, mat: M.quad(en(x0, y0, d), en(x1, y0, d), en(x1, y1, d), en(x0, y1, d), [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col, mat, sem)
    plano(a, v0 + .02, b, v0 + 2.12, fo - .02, casa["marco"], LISO)
    baja = casa["persianas"](r)
    y = v0 + 2.06 - 2.0 * baja
    if y > v0 + .15:
        for x0, x1 in ((a + .05, (a + b) / 2 - .03), ((a + b) / 2 + .03, b - .05)):
            plano(x0, v0 + .08, x1, y, fo - .035, (30, 34, 38), CRISTAL)
    if baja > .02:
        plano(a + .03, y, b - .03, v0 + 2.08, fo - .045, casa["persiana"], PERSIANA)


def huecos_de_bloque(W, plantas, h, tipo, r, casa):
    """La cara de un bloque: columnas de terrazas, ventanas y tendederos que se repiten en todos los pisos, y abajo portal y locales (o nada, si la planta baja va abierta)."""
    b, s = casa["bloque"], []
    v, te, ce = b.get("ventanas") or {}, b.get("tendederos"), b.get("celosias")
    va, vh = float(v.get("ancho") or 1.2), float(v.get("alto") or 1.2)
    ta, cada = float(b.get("ancho") or 3.), float(b.get("cada") or 6.2)
    pilar = b.get("hb")
    if W < 3.4 or tipo != "calle" and W < 7:                              # un costado: una fila de ventanas pequenas, o nada
        n = int(W // 3.4)
        return [((k + .5) * W / n - .45, (k + .5) * W / n + .45, f * h + 1.05, f * h + 2.05, "ventana") for k in range(n) for f in range(plantas) if f or tipo != "calle" and not pilar]
    n = max(1, int(round(W / cada)))
    paso = W / n
    piezas = [("logia" if b.get("metidas") else "balcon", ta if b.get("metidas") else 1.6), ("ventana", va)]
    if te:
        piezas += [("tendedero", float(te.get("ancho") or 3.)), ("ventana", va)]
    elif ce:
        piezas += [("celosia", float(ce.get("ancho") or 4.)), ("ventana", va)]
    while len(piezas) > 1 and sum(q[1] for q in piezas) + .45 * (len(piezas) + 1) > paso:
        piezas.pop()
    if sum(q[1] for q in piezas) + .5 > paso:
        piezas = [("ventana", min(va, paso - .8))]
    while sum(q[1] for q in piezas) + va + 1.3 * (len(piezas) + 2) < paso:      # sobra pared: otra ventana
        piezas.append(("ventana", va))
    esq, fo = b.get("esquina") and b.get("metidas"), b.get("fondo", 1.2)
    junto, fin = esq and b.get("esq_ini") and piezas[0][0] == "logia", esq and b.get("esq_fin")      # la terraza, en la misma esquina
    if esq and not junto and piezas[0][0] == "logia" and len(piezas) > 1:
        piezas = piezas[1:]
    W0 = W
    if fin:                                                              # el ultimo trozo es la otra cara de la terraza de al lado
        W -= fo + .35
        paso = W / n
    for k in range(n):
        libre = paso - sum(q[1] for q in piezas) - (.22 if junto else 0)
        g = libre / (len(piezas) + (0 if junto else 1))
        x, l = k * paso + (.22 if junto else g), []
        for que, w in piezas:
            l.append((que, x, x + w))
            x += w + g
        for f in range(plantas):
            y = f * h
            if f == 0 and pilar:
                continue
            if f == 0 and tipo == "calle":
                m = max(l, key=lambda q: q[2] - q[1])
                a_, b_ = min(q[1] for q in l), max(q[2] for q in l)
                if k == n // 2:
                    s.append(((m[1] + m[2]) / 2 - .8, (m[1] + m[2]) / 2 + .8, .02, 2.5, "puerta"))
                else:
                    s.append((a_, min(b_, a_ + 4.5), .25, min(h - .35, 2.75), "ventana"))
                continue
            for que, x0, x1 in l:
                if que == "logia" and f > 0:
                    s.append((x0, x1, y + .04, y + min(2.45, h - .28), "logia"))
                elif que == "balcon" and f > 0:
                    s.append((x0, x1, y + .06, y + 2.16, "balcon"))
                elif que == "tendedero":
                    t_ = float(te.get("alto_panel") or 1.) + float(te.get("alto_celosia") or 1.4)
                    s.append((x0, x1, y + .12, y + min(h - .2, .12 + t_), "tendedero"))
                elif que == "celosia":
                    s.append((x0, x1, y + 1., y + 1. + float(ce.get("alto") or 1.2), "tendedero"))
                else:
                    m = (x0 + x1) / 2
                    w = min(x1 - x0, va) / 2
                    s.append((m - w, m + w, y + 1., y + 1. + vh, "ventana"))
    if fin:
        s += [(W0 - .22 - fo, W0 - .22, f * h + .04, f * h + min(2.45, h - .28), "esquina") for f in range(1, plantas)]
    return [q for q in s if q[3] < plantas * h - .1]


def tendedero(M, Q, p, u, n, z, h, r, casa, sem):
    """El tendedero de cada piso: un hueco a la sombra tapado con su panel liso arriba y su celosia de cuadritos debajo."""
    u0, u1, v0, v1 = h
    t = casa["bloque"].get("tendederos") or {}
    ce = casa["bloque"].get("celosias") or {}
    en = lambda a, b, d: (p[0] + u[0] * a - n[0] * d, p[1] + u[1] * a - n[1] * d, z + b)
    fo, osc = .45, tono(casa["pared"], .62)
    M.quad(en(u0, v0, fo), en(u1, v0, fo), en(u1, v1, fo), en(u0, v1, fo), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], osc, ENLUCIDO, sem, 0, (110, 110, 90, 90))
    for a, k in ((u0, 1), (u1, -1)):
        e = [en(a, v0, 0), en(a, v0, fo), en(a, v1, fo), en(a, v1, 0)]
        M.quad(*(e if k > 0 else [e[1], e[0], e[3], e[2]]), [(0, v0), (fo, v0), (fo, v1), (0, v1)], casa["pared"], ENLUCIDO, sem, 0, (200, 130, 130, 200))
    M.quad(en(u0, v1, fo), en(u1, v1, fo), en(u1, v1, 0), en(u0, v1, 0), [(u0, 0), (u1, 0), (u1, fo), (u0, fo)], casa["pared"], ENLUCIDO, sem, 0, (110, 110, 190, 190))
    M.quad(en(u0, v0, 0), en(u1, v0, 0), en(u1, v0, fo), en(u0, v0, fo), [(u0, 0), (u1, 0), (u1, fo), (u0, fo)], casa["pared"], ENLUCIDO, sem, 0, (225, 225, 150, 150))
    corte = v1 - (float(t.get("alto_panel") or 1.) if t else 0.)
    if t:
        prisma(M, (p[0], p[1], z), u, n, u0, u1, -.03, .05, z + corte, z + v1, rgb(t.get("panel") or "#efece4"), ENLUCIDO, sem, "fbdlr", (225, 255))
    col = rgb((t or ce).get("celosia") or ce.get("color") or "#d9d5cb")
    pano(Q, (p[0], p[1], 0), u, n, u0, u1, .03, z + v0, z + corte, col, CELOSIA, sem)


def bajo_abierto(M, F, g, hb, zs, zt, casa, sem):
    """Los bajos de un bloque sin cerrar: pilares en el borde, el techo visto desde la calle y, metido hacia dentro, el portal."""
    b = casa["bloque"].get("bajo") or {}
    col = rgb(b.get("color") or "#b99b78")
    techo_ = shapely.get_parts(shapely.constrained_delaunay_triangles(g))
    q = shapely.get_coordinates(techo_).reshape(-1, 4, 2)[:, :3]
    a = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])
    q[a > 0] = q[a > 0][:, ::-1]                                          # mira hacia abajo
    v, i = np.unique(q.reshape(-1, 2), axis=0, return_inverse=True)
    M.tris(np.c_[v, np.full(len(v), zs + hb)].tolist(), i.reshape(-1, 3).tolist(), (0., 0., -1.), v.tolist(), (232, 228, 218), ENLUCIDO, sem, 0, 150)
    for d in shapely.get_parts(g.buffer(-2.4, join_style="mitre").buffer(0)):
        if d.geom_type != "Polygon" or d.area < 6:
            continue
        c = np.array(shapely.orient_polygons(d).exterior.coords)
        for k in range(len(c) - 1):
            W = math.hypot(*(c[k + 1] - c[k]))
            if W > .1:
                u = (c[k + 1] - c[k]) / W
                n = (u[1], -u[0])
                hu = [(W / 2 - .9, W / 2 + .9, .02, 2.4)] if W > 5 else []
                pared(M, c[k], c[k + 1], zt - .3, zs + hb, [(x[0], x[1], x[2] + zs - zt + .3, x[3] + zs - zt + .3) for x in hu], col, casa["obra"] if casa["obra"] == LADRILLO else ENLUCIDO, sem, None, 150)
                for x in hu:                                             # el portal: cristal oscuro con su marco
                    e = lambda s_, y_, d_: (c[k][0] + u[0] * s_ - n[0] * d_, c[k][1] + u[1] * s_ - n[1] * d_, zs + y_)
                    M.quad(e(x[0], x[2], .1), e(x[1], x[2], .1), e(x[1], x[3], .1), e(x[0], x[3], .1), [(0, 0), (1.8, 0), (1.8, 2.4), (0, 2.4)], (60, 58, 54), LISO, sem)
                    for a_, b_ in ((x[0] + .07, (x[0] + x[1]) / 2 - .03), ((x[0] + x[1]) / 2 + .03, x[1] - .07)):
                        M.quad(e(a_, .1, .07), e(b_, .1, .07), e(b_, x[3] - .07, .07), e(a_, x[3] - .07, .07), [(0, 0), (.8, 0), (.8, 2.2), (0, 2.2)], (30, 34, 38), CRISTAL, sem)
    dentro = g.buffer(-.30, join_style="mitre")
    for d in shapely.get_parts(dentro):
        if d.geom_type != "Polygon":
            continue
        c = np.array(shapely.orient_polygons(d).exterior.coords)
        for k in range(len(c) - 1):
            W = math.hypot(*(c[k + 1] - c[k]))
            u = (c[k + 1] - c[k]) / max(W, 1e-6)
            m = max(1, int(round(W / 4.6)))
            for x in range(m):
                y = c[k] + u * (W * x / m)
                M.caja((y[0], y[1], (zt - .3 + zs + hb) / 2), (u[0] * .22, u[1] * .22, 0), (u[1] * .22, -u[0] * .22, 0), (0, 0, (zs + hb - zt + .3) / 2), col, casa["obra"] if casa["obra"] == LADRILLO else ENLUCIDO, sem, (4, 5))


def reparte_huecos(W, plantas, h, tipo, r, casa):
    """Donde van ventanas, puertas y balcones en una pared de W metros. (u0, u1, v0, v1, que)."""
    s = []
    if tipo == "medianera" or W < 1.6:
        return s
    if casa.get("bloque") and plantas > 2:
        return huecos_de_bloque(W, plantas, h, tipo, r, casa)
    calle = tipo == "calle"
    nb = max(1, int(round(W / (3.1 if calle else 4.6))))
    paso = W / nb
    puerta = r.r.integers(nb) if calle else -1
    porton = -1
    if calle and nb >= 2 and paso > 2.7 and r() < casa["garaje"]:
        porton = (puerta + 1) % nb
    for f in range(plantas):
        b = f * h
        for k in range(nb):
            c = (k + .5) * paso
            if f == 0 and k == puerta:
                s.append((c - .48, c + .48, .02, 2.16, "puerta"))
            elif f == 0 and k == porton:
                a = min(1.35, paso / 2 - .2)
                s.append((c - a, c + a, .02, 2.35, "porton"))
            elif f > 0 and calle and casa["balcones"] and (k % 2 == casa["par"] or nb == 1):
                s.append((c - .62, c + .62, b + .06, b + 2.16, "balcon"))
            else:
                a, alto = (min(.65, paso / 2 - .3), 1.2) if calle else (min(.45, paso / 2 - .3), .95)
                if a > .22 and (calle or r() < .75):
                    s.append((c - a, c + a, b + 1.0, b + 1.0 + alto, "ventana"))
    return [q for q in s if q[3] < plantas * h - .12]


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


def teja_de(m, r):
    """La teja de zona.json que mas se parece a lo que se ve en la foto aerea, y un poco de la foto."""
    l = [rgb(q["color"]) for q in zona().get("tejas") or [] if q.get("color")]
    x = np.array(m, float)
    v = x.mean() + (x - x.mean()) * 1.7
    if not l:
        return tuple(int(max(0, min(255, q * .86))) for q in v)
    c = np.array(l, float)
    f = lambda q: np.stack([(q[..., 0] - q[..., 1]) / q.sum(-1), (q[..., 1] - q[..., 2]) / q.sum(-1), q.sum(-1) / 9000], -1)
    k = c[int(np.argmin(((f(c) - f(v)) ** 2).sum(-1)))]
    o = k * .8 + v * (k.mean() / max(1., v.mean())) * .2
    return tuple(int(max(0, min(255, q * r(.94, 1.06)))) for q in o)


RECERCOS = [("#d8a64c", 3.), ("#cf9a62", 1.6), ("#b5654a", 1.3), ("#e6cf9f", 1.6), ("#8fa9bd", .5), ("#f1efe9", 1.2)]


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


def relieve(M, p, u, n, W, z, z1, pretil, hu, casa, clave, tipo, plantas, h, teja, sem):
    """Lo que le quita a una pared la cara de caja: el remate que vuela, la banda entre pisos, el zocalo con su grueso, la bajante y el cable de la luz. Todo da sombra."""
    r, o, c = Azar("relieve " + clave), (p[0], p[1], z), casa["pared"]
    if not teja and pretil > 0:                                           # el remate del pretil sale seis centimetros
        prisma(M, o, u, n, -.055, W + .055, -.06, .20, z1 + pretil, z1 + pretil + .06, casa["petos"], HORMIGON, sem, "fbdt", (225, 255))
    if casa["vista"]:
        return                                                            # en las casas vistas, lo demas lo dice la foto
    g = casa["recerco_ancho"] if casa.get("recerco") else 0.
    if plantas > 1 and casa["imposta"] is not None:
        for f in range(1, plantas):
            y = f * h - .09
            for a, b in libres(0., W, [x for x in hu if x[2] - .12 < y + .17 and x[3] + g > y - .02], .02 + g):
                prisma(M, o, u, n, a, b, -.04, 0, z + y, z + y + .17, casa["imposta"], ENLUCIDO, sem, "ftd", (235, 255))
    if casa["zocalo"]:
        zh, col, mat = casa["zocalo"]
        for a, b in libres(0., W, [x for x in hu if x[2] < zh + .04], g):
            prisma(M, o, u, n, a, b, -.028, 0, z - .35, z + zh, col, mat, sem, "ftd", (205, 245))
    if W > 3.2 and tipo in ("calle", "patio") and r() < (.62 if teja or plantas > 2 else .38):
        x = .20 if r() < .5 else W - .20
        if not any(q[0] - .16 - g < x < q[1] + .16 + g for q in hu):
            prisma(M, o, u, n, x - .042, x + .042, -.105, -.022, z + .12, z1 - .04, rgb(casa["bajante"]), LISO, sem, "fd")
            for y in np.arange(z + .7, z1 - .3, 1.9):                     # las abrazaderas
                prisma(M, o, u, n, x - .055, x + .055, -.115, 0, float(y), float(y) + .035, tono(rgb(casa["bajante"]), .8), LISO, sem, "fdt")
    if tipo == "calle" and W > 2.5 and casa["cable"]:
        y = (h if plantas > 1 else z1 - z) - .30
        for a, b in libres(-.02, W + .02, [q for q in hu if q[2] - .02 < y + .03 and q[3] + g > y - .02], .03):
            prisma(M, o, u, n, a, b, -.045, -.018, z + y, z + y + .028, (34, 34, 36), LISO, sem, "ft")


def casa_de(e, ficha):
    r = Azar(e["id"])
    f = ficha or {}
    p = rgb(f.get("color_pared") or e.get("color_pared")) if f.get("color_pared") or e.get("color_pared") else segun(r, "paredes", PAREDES)
    baja = r(.1, .9)
    cu = f.get("cubierta") or {}
    q = Azar(e["id"] + "recerco")
    rec = None
    if f.get("recerco") or not f and q() < .34:
        t_ = q() * sum(w for _, w in RECERCOS)
        for h_, w in RECERCOS:
            t_ -= w
            if t_ <= 0:
                break
        rec = rgb(f.get("recerco") or h_)
        if max(abs(a - b) for a, b in zip(rec, p)) < 26:                  # del mismo color que la pared no se ve
            rec = None
    tapa = rec if rec and q() < .75 else None                             # y a menudo del mismo color van los cantos del tejado
    if f.get("pared_verde"):
        p = rgb(f["pared_verde"].get("color") or "#6f5f50")
    q2 = Azar(e["id"] + "relieve")                                        # aparte, para no cambiar lo que ya habia tocado en suerte
    pisos = max([int(k.get("plantas") or 1) for k in e["partes"]] or [1])
    imposta = None
    if not f and (pisos > 2 or q2() < .5):                                # la banda entre pisos, del color del recerco o algo mas clara que la pared
        imposta = rec if rec and q2() < .7 else tono(p, 1.07 if sum(p) < 660 else .93)
    b = f.get("bloque") or {}
    bloque = dict(toldo=q2.uno([("#2f6f52", None), ("#c9973f", "#f1efe9"), ("#2f6f52", "#f1efe9"), ("#3b66a6", "#f1efe9"), ("#d8cdb8", None)]), peto=q2() < .5, metidas=q2() < .5, parte=.42) if not f and pisos > 2 else None
    if b:                                                                 # un bloque visto (barrio-miradas)
        te, to = b.get("terrazas") or {}, b.get("toldos") or {}
        p = rgb(b.get("pared") or f.get("color_pared") or "#efe8da")
        imposta = rgb(b["bandas"]) if b.get("bandas") else None
        bloque = dict(toldo=(to.get("color") or "#2f6f52", to.get("color2")), parte=float(to.get("parte") or 0), peto=te.get("peto") != "barandilla", color_peto=rgb(te["peto"]) if str(te.get("peto", "")).startswith("#") else None, metidas=bool(te.get("metidas")), cada=te.get("cada"), ancho=te.get("ancho"), fondo=float(te.get("fondo") or 1.2), ventanas=b.get("ventanas"), bajo=b.get("bajo"), remate=b.get("remate"), tendederos=b.get("tendederos"), celosias=b.get("celosias"), esquina=te.get("esquina"), alto_peto=te.get("alto_peto"),
                      faldon=rgb(te["faldon"]) if te.get("faldon") else None, alto_faldon=float(te.get("alto_faldon") or .5), pasamanos=rgb(te["barandilla"]) if str(te.get("barandilla", "")).startswith("#") else None, hb=float(b["bajo"].get("alto") or 3.) if (b.get("bajo") or {}).get("pilotis") else None)
    s_ = dict(pinon=rgb(f["pinon"]["color"]) if f.get("pinon") else None, obra=HOJA if f.get("pared_verde") else de_obra(f)[0] if f.get("acabado") == "losa" else ENLUCIDO, dibujo=de_obra(f)[1] if f.get("acabado") == "losa" else 0, recerco=rec, recerco_ancho=q(.10, .17), toldo=not f and q() < .30, aire=not f and q() < .55, vista=bool(f), altos=[], imposta=imposta, bajante=q.uno(["#e8e6e0", "#d8d3c8", "#b9b4aa", "#8a5a3c", "#e8e6e0"]), cable=q() < .42, volada=q() < .60, bloque=bloque, petos=rgb(f["petos"]) if f.get("petos") else tapa or (241, 239, 233), cumbrera=rgb(cu["remate"]) if cu.get("remate") else (tapa or (238, 234, 226)) if r() < .72 else None, pared=p, marco=rgb(f.get("carpinteria") or r.uno(CARPINTERIA)), puerta=rgb(r.uno(PUERTAS)), porton=rgb(r.uno(["#e9e7e1", "#8a8d8f", "#6b4a32", "#d9d2c2"])), persiana=segun(r, "persianas", ["#f0efea", "#e8e2d4", "#d8cdb8", "#7a5639", "#f0efea"]), hierro=rgb(r.uno(["#2b2d2f", "#e8e8e6", "#2b2d2f", "#4d3a2c"])),
                   reja=r() < .7, balcones=r() < .45 or bloque is not None, par=int(r.r.integers(2)), garaje=.45, persianas=lambda q: 0. if q() < .40 else min(1., max(0., baja + q(-.45, .35))), zocalo=(r(.45, 1.05), rgb(r.uno(ZOCALOS)), PIEDRA) if r() < .62 else None)
    if b:
        if b.get("material") == "ladrillo":
            s_["obra"] = LADRILLO
        if str((b.get("terrazas") or {}).get("color_barandilla", "")).startswith("#"):
            s_["hierro"] = rgb(b["terrazas"]["color_barandilla"])
        if b.get("bajo") and not b["bajo"].get("pilotis"):
            s_["zocalo"] = (float(b["bajo"].get("alto") or 3.), rgb(b["bajo"].get("color") or "#d8cdb8"), ENLUCIDO)
        if b.get("remate"):
            s_["petos"] = rgb(b["remate"])
        for a_, k in (("marco", "marco"), ("persiana", "persiana")):
            if (b.get("ventanas") or {}).get(k):
                s_[a_] = rgb(b["ventanas"][k])
    return r, s_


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


HUECOS = {"ventana": "ventana", "puerta": "puerta", "puerta_balcon": "balcon", "balcon": "balcon", "porton": "porton", "cochera": "porton", "garaje": "porton", "ventanal": "ventana", "puerta_cristal": "ventana", "buhardilla": "ventana"}


def huecos_vistos(ficha, p, q, techo):
    """Los huecos medidos en la foto que caen en la pared p-q. None = de esta pared no se sabe nada (se inventan); [] = se vio y no tiene."""
    fc = (ficha or {}).get("fachada_calle") or {}
    l = fc.get("huecos") or []
    if not l:
        return None
    W = math.hypot(*(q - p))
    u = (q - p) / W
    n = np.array([u[1], -u[0]])
    s = []
    for h in l:
        if not h.get("sitio"):
            continue
        d = np.array(h["sitio"], float) - p
        x, w = float(d @ u), float(h.get("ancho") or 1.) / 2
        if abs(float(d @ n)) > 1.3 or x < w * .4 or x > W - w * .4:
            continue
        a, b = max(.08, x - w), min(W - .08, x + w)
        z0 = max(.02, float(h.get("z") or (0 if h.get("que") in ("puerta", "porton", "cochera") else 1.)))
        if h.get("que") in ("puerta", "porton", "cochera") and z0 < 1.2:
            z0 = .02
        z1 = min(techo - .1, z0 + float(h.get("alto") or 1.2))
        if b - a > .25 and z1 - z0 > .3 and not any(a < k[1] + .06 and b > k[0] - .06 and z0 < k[3] + .06 and z1 > k[2] - .06 for k in s):
            s.append((a, b, z0, z1, HUECOS.get(h.get("tipo") or h.get("que"), "ventana"), h))
    if s:
        return s
    ln = fc.get("linea")
    if ln and len(l) > 1:                                                 # la misma fachada, y en este trozo no hay nada
        g = LineString(ln)
        if g.distance(shapely.Point(*((p + q) / 2))) < .6 and abs(float(u @ ((np.array(ln[-1]) - ln[0]) / g.length))) > .95:
            return []
    return None


def edificios(M, F, Q, Z, t):
    nc, foto = 0, Foto(t)
    for e in lee("edificios", t) or []:
        ruta = os.path.join(DATOS, "fichas", str(e["id"]) + ".json")
        ficha = json.load(open(ruta, encoding="utf-8")) if os.path.isfile(ruta) else None
        r, casa = casa_de(e, ficha)
        sem = int(r(0, 255))
        lados = {(q.get("parte", 0), q.get("lado")): q.get("tipo", "patio") for q in e.get("fachadas") or []}
        tapa = None
        if ficha and ficha.get("viviendas"):                              # casas hechas con su molde: lo del Catastro que caiga ahi sobra
            tapa = moldes.tapado(ficha, DATOS)
            moldes.levanta(types.SimpleNamespace(**globals()), M, F, Q, ficha, DATOS, lambda x, y: float(Z(np.array([x]), np.array([y]))[0] + Z.acera(np.array([x]), np.array([y]))[0]), e["id"], [pol(pa["poligono"]).difference(tapa.buffer(.05)) if tapa is not None else pol(pa["poligono"]) for pa in e["partes"]])
            de_verdad = moldes.alturas(ficha, DATOS)
            if de_verdad:
                e = {**e, "partes": [{**pa, "alto": de_verdad.get(round(float(pa.get("alto") or 0), 2), pa.get("alto"))} for pa in e["partes"]]}
        for i, pa in enumerate(e["partes"]):
            g = pol(pa["poligono"])
            if tapa is not None:
                g = g.difference(tapa.buffer(.05))
            if g.is_empty or g.area < (1.5 if tapa is None else 6):
                continue
            alto, plantas = float(pa.get("alto") or 0), int(pa.get("plantas") or 0)
            if plantas <= 0 and alto <= 0:
                continue
            plantas = max(1, plantas)
            alto = alto or 3.1 * plantas
            h = alto / plantas
            for g1 in shapely.get_parts(g):
                anillos = [np.array(shapely.get_coordinates(shapely.orient_polygons(g1).exterior))] + [np.array(q.coords) for q in shapely.orient_polygons(g1).interiors]
                suelo_z = float(Z(np.array([g1.centroid.x]), np.array([g1.centroid.y]))[0]) + BORDILLO
                z0, z1 = suelo_z - .35, suelo_z + alto
                tj = que_tejado(e, pa, i, g1, plantas, foto, ficha, r, lados, (na_ := shapely.orient_polygons(g1)))
                if tj and tj.get("planos"):                                # la pared recta llega al punto mas bajo del alero
                    z1 = max(suelo_z + 1.9, min(min(a_ * x_ + b_ * y_ + c_ for a_, b_, c_ in tj["planos"]) for x_, y_ in anillos[0]) - .01)
                    h = max(2.2, (z1 - suelo_z) / plantas)
                pretil = 0. if tj else (casa["pretil"] if "pretil" in casa else r(.35, .95))
                hb = casa["bloque"].get("hb") if casa["bloque"] and plantas > 2 and g1.area > 60 else None
                if hb:
                    zt = float(min(Z(np.array([x_ for x_, _ in anillos[0]]), np.array([y_ for _, y_ in anillos[0]]))))
                    bajo_abierto(M, F, g1, hb, suelo_z, zt, casa, sem)
                esquinas = {}
                if casa["bloque"] and casa["bloque"].get("esquina") and plantas > 2:      # en que esquinas hay terraza: una si y otra no, y solo donde la esquina sale hacia fuera
                    c = anillos[0]
                    d_ = np.diff(c, axis=0)
                    w_ = np.hypot(*d_.T)
                    for k in range(len(d_)):
                        a_, b_ = d_[k - 1], d_[k]
                        esquinas[0, k] = bool(k % 2 == 0 and w_[k] >= 5 and w_[k - 1] >= casa["bloque"]["fondo"] + 1.2 and a_[0] * b_[1] - a_[1] * b_[0] > .5 * w_[k] * w_[k - 1])
                nl = 0
                for na, c in enumerate(anillos):
                    for k in range(len(c) - 1):
                        p, q = c[k], c[k + 1]
                        W = math.hypot(*(q - p))
                        if W < .05:
                            continue
                        tipo = lados.get((i, nl), "patio") if na == 0 else "patio"
                        nl += 1
                        u = (q - p) / W
                        n = (u[1], -u[0])
                        if casa["bloque"]:
                            casa["bloque"]["tope"] = (plantas - 1) * h
                            casa["bloque"]["esq_ini"], casa["bloque"]["esq_fin"] = esquinas.get((na, k), False), esquinas.get((na, (k + 1) % (len(c) - 1)), False)
                        hu = huecos_vistos(ficha, p, q, z1 - suelo_z)
                        if hu is None:
                            hu = [] if ficha and ficha.get("viviendas") and moldes.callada(ficha, DATOS, p, q) else reparte_huecos(W, plantas, h, tipo, r, casa)
                        pared(M, p, q, suelo_z, z1 + pretil, [x[:4] for x in hu] + ([(0., W, 0., hb)] if hb else []), casa["pared"], casa["obra"], sem, casa["zocalo"] if tipo != "medianera" and not hb else None, ex=casa["dibujo"])
                        if tipo != "medianera" or not tj:
                            relieve(M, p, u, n, W, suelo_z, z1, pretil, hu, casa, "%s %d %d" % (e["id"], i, nl), tipo, plantas, h, bool(tj), sem)
                        z_ = Z(np.array([p[0], (p[0] + q[0]) / 2, q[0]]) + n[0] * .4, np.array([p[1], (p[1] + q[1]) / 2, q[1]]) + n[1] * .4)
                        zb = min(z0, float(z_.min()) - .15)
                        if not hb: M.quad((p[0], p[1], zb), (q[0], q[1], zb), (q[0], q[1], suelo_z), (p[0], p[1], suelo_z), [(0, 0), (W, 0), (W, suelo_z - zb), (0, suelo_z - zb)], casa["zocalo"][1] if casa["zocalo"] else casa["pared"], ENLUCIDO, sem, 0, (170, 170, 200, 200))
                        for x in hu:
                            v = x[5] if len(x) > 5 else {}
                            if x[4] == "puerta" and x[2] < .4 and tipo != "medianera":
                                um = (x[0] + x[1]) / 2
                                zt = float(Z(np.array([p[0] + u[0] * um + n[0] * .7]), np.array([p[1] + u[1] * um + n[1] * .7]))[0])
                                alza = suelo_z + x[2] - zt
                                if .14 < alza < 2.4:                      # escalones de obra hasta el umbral
                                    m_ = max(1, int(math.ceil(alza / .18)))
                                    for j_ in range(m_):
                                        prisma(M, (p[0], p[1], zt), u, n, x[0] - .18, x[1] + .18, -.30 * (m_ - j_), .02, zt - .2, zt + alza * (j_ + 1) / m_, (188, 182, 172), HORMIGON, sem, "fdt")
                            hueco(M, Q, p, u, n, suelo_z, x[:4], x[4], r, {**casa, **{a: rgb(v[b]) for a, b in (("marco", "color_marco"), ("persiana", "color_persiana"), ("puerta", "color"), ("porton", "color"), ("recerco", "recerco")) if v.get(b)}, **({"reja": bool(v["reja"])} if "reja" in v else {}), **({"persianas": (lambda q, b_=float(v["persiana_bajada"]): b_)} if v.get("persiana_bajada") is not None else {})}, sem)
                        cj = (casa["bloque"] or {}).get("ventanas") or {}
                        cj = cj.get("cajon") if plantas > 2 else None
                        if cj and hu:                                     # los cajones de ladrillo bajo las ventanas, que suben como costillas y asoman por arriba
                            vu, ac = float(cj.get("vuelo") or .35), float(cj.get("alto") or .95)
                            for x in hu:
                                if x[4] == "ventana" and x[2] > 2:
                                    prisma(M, (p[0], p[1], suelo_z), u, n, x[0] - .14, x[1] + .14, -vu, 0, suelo_z + x[2] - .05 - ac, suelo_z + x[2] - .05, casa["pared"], casa["obra"], sem, "ftd", (225, 255))
                                    prisma(M, (p[0], p[1], suelo_z), u, n, x[0] - .14, x[1] + .14, -vu, 0, suelo_z + x[2] - .06 - ac, suelo_z + x[2] - .05 - ac, tono(casa["pared"], .55), casa["obra"], sem, "f", (150, 150))
                                    if x[2] > (plantas - 1) * h:
                                        prisma(M, (p[0], p[1], suelo_z), u, n, x[0] - .14, x[1] + .14, -vu, .10, z1 + pretil - .45, z1 + pretil + .60, casa["pared"], casa["obra"], sem, "fbtd", (235, 255))
                        if casa["bloque"] and hu:                         # un bloque: toldos todos iguales, unos echados y otros no, y aparatos de aire bajo las ventanas
                            k_ = Azar("%s bloque %d %d" % (e["id"], i, nl))
                            t0, t1 = casa["bloque"]["toldo"]
                            for x in hu:
                                if x[4] in ("balcon", "logia") and x[2] > 2 and k_() < casa["bloque"]["parte"]:
                                    g_ = 0. if x[4] == "logia" else .55
                                    toldo(M, p, u, n, x[0] - g_, x[1] - x[0] + 2 * g_, suelo_z + min(x[3] + (.02 if g_ == 0 else .30), alto - .1), rgb(t0), rgb(t1) if t1 else None, sem, k_(.7, 1.15) * (.7 if g_ == 0 else 1))
                                elif x[4] == "ventana" and x[2] > 2 and k_() < .16:
                                    aire(M, p, u, n, (x[0] + x[1]) / 2, suelo_z + x[2] - .62, sem)
                        if casa["toldo"] and tipo == "calle" and hu:      # uno, sobre el hueco mas ancho
                            x = max((x for x in hu if x[4] != "porton"), key=lambda x: x[1] - x[0], default=None)
                            if x:
                                k_ = Azar(e["id"] + "toldo")
                                c0 = rgb(k_.uno(["#2f6f52", "#3b66a6", "#c9973f", "#b5654a", "#e2d3b0", "#2f6f52"]))
                                toldo(M, p, u, n, x[0] - .35, x[1] - x[0] + .7, suelo_z + x[3] + .32, c0, (241, 239, 233) if k_() < .5 else None, sem)
                                casa["toldo"] = False
                        if casa["aire"] and tipo in ("calle", "patio") and W > 3.2:
                            libre = [a for a in np.arange(.6, W - .6, .3) if all(a + .55 < x[0] or a - .55 > x[1] or x[3] < 1.9 for x in hu)]
                            if libre:
                                k_ = Azar(e["id"] + "aire")
                                aire(M, p, u, n, float(k_.uno(libre)), suelo_z + min(plantas * h - .55, k_(2.35, 2.75)), sem)
                                casa["aire"] = False
                        F.quad((p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1 + pretil), (p[0], p[1], z1 + pretil), [(0, 0), (W, 0), (W, alto), (0, alto)], casa["pared"], ENLUCIDO, sem, 0 if tipo == "medianera" else plantas)
                if tj:
                    tejado(M, F, g1, z1, tj, casa, r, sem, [lados.get((i, k), "patio") for k in range(len(anillos[0]) - 1)], anillos[0])
                else:
                    techo(M, F, g1, z1, pretil, pa, e, casa, r, sem)
        if ficha and e["partes"]:
            k = pol(e["partes"][0]["poligono"]).centroid
            arriba(M, casa, ficha, float(Z(np.array([k.x]), np.array([k.y]))[0]) + BORDILLO, r, sem)
        nc += 1
    return nc


def que_tejado(e, pa, i, g, plantas, foto, ficha, r, lados, _):
    """None = azotea. Si no, dict(tipo, eje de la cumbrera, pendiente, color). Manda lo medido; luego la ficha; si no, la foto aerea: lo que tira a rojo es teja."""
    f = ficha or {}
    if f.get("tejado") == "plano" and f.get("de") == "calle":             # visto desde la calle: cubos sin tejado
        return None
    m, rojo = foto.color(g)
    tipo = pa.get("tejado") or "plano"
    medido = pa.get("cumbrera") is not None or tipo != "plano"
    if pa.get("laser") and pa.get("tejado") == "plano":                   # medido desde el avion: azotea
        return None
    if not medido:
        if f.get("tejado") == "plano" or plantas > 3 or g.area < 7 or g.area > 900 or (f.get("tejado") not in ("teja", "mixto") and rojo < .17):
            return None
        tipo = "dos_aguas" if g.area > 26 else "un_agua"
    elif tipo == "plano":
        return None
    c = np.array(shapely.orient_polygons(g).exterior.coords)
    d = np.diff(c, axis=0)
    w = np.hypot(*d.T)
    k = [j for j in range(len(d)) if lados.get((i, j)) == "calle"] or list(range(len(d)))
    j = max(k, key=lambda q: w[q])                                       # la cumbrera va paralela a la calle
    eje = d[j] / max(1e-6, w[j])
    sube = np.array([-eje[1], eje[0]])                                   # de la calle hacia dentro
    if pa.get("caida") is not None:
        a = math.radians(float(pa["caida"]))
        v = np.array([math.sin(a), math.cos(a)])
        eje, sube = (np.array([-v[1], v[0]]), -v) if tipo == "un_agua" else (v, np.array([-v[1], v[0]]))
    b = c @ sube
    ancho = b.max() - b.min()
    pend = .30
    if pa.get("cumbrera") is not None and ancho > .5:
        pend = min(.9, max(.05, (float(pa["cumbrera"]) - float(pa.get("alto") or 3 * plantas)) / (ancho if tipo == "un_agua" else ancho / 2)))
    elif tipo == "un_agua":
        pend = .20
    cu = f.get("cubierta") or {}
    if m is None or f.get("color_tejado") or cu.get("color"):
        col = tuple(int(q * r(.95, 1.05)) for q in rgb(cu.get("color") or f.get("color_tejado") or "#8a6a52"))
    else:                                                                # la foto aerea va lavada: algo mas de color
        col = teja_de(m, r)
    if cu.get("aguas") == "cuatro" and not medido and g.area > 26:
        tipo = "cuatro_aguas"
    if pa.get("planos"):                                                  # los faldones de verdad, en metros del mapa: altura = a x + b y + c, y manda el mas bajo
        return dict(tipo=tipo, eje=eje, sube=sube, pend=pend, col=col, franja=rgb(cu["franja"]) if cu.get("franja") else None, planos=[tuple(map(float, q)) for q in pa["planos"]])
    return dict(tipo=tipo, eje=eje, sube=sube, pend=pend, col=col, franja=rgb(cu["franja"]) if cu.get("franja") else None)


def tejado(M, F, g, muro, tj, casa, r, sem, lados, borde):
    """muro = hasta donde sube la pared recta. Faldones de teja con su alero, las paredes que suben hasta ellos, cumbrera, remates blancos en las medianeras, chimenea y antena."""
    eje, sube, tipo, col = tj["eje"], tj["sube"], tj["tipo"], tj["col"]
    A, B = borde @ eje, borde @ sube
    a0, a1, b0, b1 = A.min(), A.max(), B.min(), B.max()
    if tj.get("planos"):                                                  # cada faldon: (direccion cuesta arriba, resta, pendiente); altura = pend * (p . dir + resta), absoluta
        planos = []
        for a_, b_, c_ in tj["planos"]:
            w_ = max(.004, math.hypot(a_, b_))
            planos.append((np.array([a_, b_]) / w_ if math.hypot(a_, b_) > .004 else sube, c_ / w_, w_))
        base = 0.
    else:
        P_ = {"un_agua": [(sube, -b0)], "dos_aguas": [(sube, -b0), (-sube, b1)]}.get(tipo, [(sube, -b0), (-sube, b1), (eje, -a0), (-eje, a1)])
        planos, base = [(d, k, tj["pend"]) for d, k in P_], muro
    alt = lambda p: base + min(w * (float(p[0] * d[0] + p[1] * d[1]) + k) for d, k, w in planos)
    alero = .30
    # el alero sale solo por los lados libres
    tiras = []
    for k in range(len(borde) - 1):
        p, q = borde[k], borde[k + 1]
        W = math.hypot(*(q - p))
        if W < .3 or lados[k] == "medianera":
            continue
        u = (q - p) / W
        n = np.array([u[1], -u[0]])
        o = alero if abs(n @ sube) > .7 or len(planos) == 4 else .12
        tiras.append(Polygon([p - u * .02, p + n * o - u * .02, q + n * o + u * .02, q + u * .02]))
    G = unary_union([g, *[q.buffer(0) for q in tiras]]).buffer(.03, join_style="mitre").buffer(-.03, join_style="mitre")
    R_ = 200.
    x, y = g.centroid.x, g.centroid.y
    grande = box(x - R_, y - R_, x + R_, y + R_)
    for i, (d, k, pend) in enumerate(planos):
        zona, z = grande, base
        for j, (d2, k2, w2) in enumerate(planos):
            if j == i:
                continue
            # donde este plano es el mas bajo: p.(d2 w2 - d w) + k2 w2 - k w >= 0
            v, w = d2 * w2 - d * pend, k2 * w2 - k * pend
            l = np.hypot(*v)
            if l < 1e-6:
                continue
            v, w = v / l, w / l
            c0 = np.array([x, y]) - v * (float(np.array([x, y]) @ v) + w)      # junto a la casa: puesto en el origen del mapa, a mas de 500 m no llegaba y la casa se quedaba sin tejado
            t_ = np.array([-v[1], v[0]])
            zona = zona.intersection(Polygon([c0 - t_ * 500, c0 + t_ * 500, c0 + t_ * 500 + v * 900, c0 - t_ * 500 + v * 900]))
        f = G.intersection(zona)
        lar = np.array([d[1], -d[0]])
        cs = math.sqrt(1 + pend * pend)
        nn = (-pend * d[0] / cs, -pend * d[1] / cs, 1 / cs)
        for q in shapely.get_parts(f):
            if q.geom_type != "Polygon" or q.area < .02:
                continue
            tr = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(q))).reshape(-1, 4, 2)[:, :3]
            if not len(tr):
                continue
            ar = (tr[:, 1, 0] - tr[:, 0, 0]) * (tr[:, 2, 1] - tr[:, 0, 1]) - (tr[:, 1, 1] - tr[:, 0, 1]) * (tr[:, 2, 0] - tr[:, 0, 0])
            tr[ar < 0] = tr[ar < 0][:, ::-1]
            v, ix = np.unique(np.round(tr.reshape(-1, 2), 3), axis=0, return_inverse=True)
            h = v @ d + k
            P = np.c_[v, z + pend * h + .05]
            T = ix.reshape(-1, 3)
            uv = np.c_[v @ lar, h * cs]
            if tj.get("franja") and i == 0:                              # las hiladas de abajo, de teja nueva de otro color
                for zona_, co in ((h.min() + .85, tj["franja"]), (None, col)):
                    w_ = q.intersection(Polygon([-d * (k - (-9)) + lar * float(np.array([x, y]) @ lar) + s_ * lar * 500 + d * t_ for s_, t_ in ((-1, 0), (1, 0), (1, 9 + zona_), (-1, 9 + zona_))])) if zona_ is not None else q.difference(Polygon([-d * (k - (-9)) + s_ * lar * 500 + d * t_ for s_, t_ in ((-1, 0), (1, 0), (1, 9 + h.min() + .85), (-1, 9 + h.min() + .85))]))
                    for x_ in shapely.get_parts(w_):
                        if x_.geom_type != "Polygon" or x_.area < .02:
                            continue
                        t2 = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(x_))).reshape(-1, 4, 2)[:, :3]
                        a2 = (t2[:, 1, 0] - t2[:, 0, 0]) * (t2[:, 2, 1] - t2[:, 0, 1]) - (t2[:, 1, 1] - t2[:, 0, 1]) * (t2[:, 2, 0] - t2[:, 0, 0])
                        t2[a2 < 0] = t2[a2 < 0][:, ::-1]
                        v2 = t2.reshape(-1, 2)
                        h2 = v2 @ d + k
                        M.tris(np.c_[v2, z + pend * h2 + .05].tolist(), np.arange(len(v2)).reshape(-1, 3).tolist(), nn, np.c_[v2 @ lar, h2 * cs].tolist(), co, TEJA, sem)
            else:
                M.tris(P.tolist(), T.tolist(), nn, uv.tolist(), col, TEJA, sem)
            F.tris(P.tolist(), T.tolist(), nn, uv.tolist(), tono(col, .9), TEJA, sem)
            # el canto de teja y el alero por debajo
            a = np.array(shapely.orient_polygons(q).exterior.coords)
            for m in range(len(a) - 1):
                p0, p1 = a[m], a[m + 1]
                W = math.hypot(*(p1 - p0))
                if W < .05 or G.exterior.distance(shapely.Point((p0 + p1) / 2)) > .02 if G.geom_type == "Polygon" else W < .05:
                    continue
                y0, y1 = z + pend * (p0 @ d + k) + .05, z + pend * (p1 @ d + k) + .05
                # el borde de la teja, fino y sin dibujo (el dibujo de las hiladas, puesto de canto, salia a rayas negras), y debajo el alero encalado
                M.quad((*p0, y0 - .055), (*p1, y1 - .055), (*p1, y1), (*p0, y0), [(0, 0), (W, 0), (W, .05), (0, .05)], tono(col, .78), LISO, sem)
                M.quad((*p0, y0 - .15), (*p1, y1 - .15), (*p1, y1 - .055), (*p0, y0 - .055), [(0, 0), (W, 0), (W, .1), (0, .1)], casa["petos"], ENLUCIDO, sem)
            bajo = q.difference(g)
            for w in shapely.get_parts(bajo):
                if w.geom_type != "Polygon" or w.area < .02:
                    continue
                tr = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(w))).reshape(-1, 4, 2)[:, :3]
                if not len(tr):
                    continue
                ar = (tr[:, 1, 0] - tr[:, 0, 0]) * (tr[:, 2, 1] - tr[:, 0, 1]) - (tr[:, 1, 1] - tr[:, 0, 1]) * (tr[:, 2, 0] - tr[:, 0, 0])
                tr[ar > 0] = tr[ar > 0][:, ::-1]
                v = tr.reshape(-1, 2)
                M.tris(np.c_[v, z + pend * (v @ d + k) - .08].tolist(), np.arange(len(v)).reshape(-1, 3).tolist(), (-nn[0], -nn[1], -nn[2]), v.tolist(), (236, 230, 220), ENLUCIDO, sem, 0, 170)
    # las paredes suben hasta el faldon
    for k in range(len(borde) - 1):
        p, q = borde[k], borde[k + 1]
        W = math.hypot(*(q - p))
        if W < .05:
            continue
        cor = {0., 1.}
        for i in range(len(planos)):
            for j in range(i):
                (d, e, w), (d2, e2, w2) = planos[i], planos[j]
                f0, f1 = p @ (d * w - d2 * w2) + e * w - e2 * w2, q @ (d * w - d2 * w2) + e * w - e2 * w2
                if f0 * f1 < 0:
                    cor.add(float(f0 / (f0 - f1)))
        cor = sorted(cor)
        for s0, s1 in zip(cor[:-1], cor[1:]):
            a, b = p + (q - p) * s0, p + (q - p) * s1
            za, zb = alt(a), alt(b)
            if max(za, zb) > muro + .02:
                za, zb = max(za, muro), max(zb, muro)
                h = muro - 3
                pi_ = casa.get("pinon") if abs((q - p)[1] / W * sube[0] - (q - p)[0] / W * sube[1]) < .5 else None      # un pinon pintado de otro color
                for m in (M, F):
                    m.quad((*a, muro), (*b, muro), (*b, zb), (*a, za), [(W * s0, muro - h), (W * s1, muro - h), (W * s1, zb - h), (W * s0, za - h)], pi_ or casa["pared"], casa["obra"], sem, n=((q - p)[1] / W, -(q - p)[0] / W, 0.))
        if lados[k] == "medianera" and W > 2 and casa.get("remate", True):      # el remate blanco entre casas pegadas
            for s0, s1 in zip(cor[:-1], cor[1:]):
                a, b = p + (q - p) * s0, p + (q - p) * s1
                u = (q - p) / W
                n = np.array([u[1], -u[0]])
                za, zb = alt(a) + .02, alt(b) + .02
                e = [(a + n * .0, za), (b + n * .0, zb), (b - n * .13, zb), (a - n * .13, za)]
                up = [(float(v[0]), float(v[1]), h + .17) for v, h in e]
                dn = [(float(v[0]), float(v[1]), h - .1) for v, h in e]
                M.quad(up[0], up[1], up[2], up[3], [(0, 0), (1, 0), (1, .2), (0, .2)], casa["petos"], ENLUCIDO, sem)
                M.quad(dn[0], dn[1], up[1], up[0], [(0, 0), (1, 0), (1, .2), (0, .2)], casa["petos"], ENLUCIDO, sem)
                M.quad(dn[2], dn[3], up[3], up[2], [(0, 0), (1, 0), (1, .2), (0, .2)], casa["petos"], ENLUCIDO, sem)
    for i in range(len(planos)):                                          # cumbrera y limatesas: donde se juntan dos faldones y ningun otro es mas bajo
        for j in range(i):
            (d, k, w), (d2, k2, w2) = planos[i], planos[j]
            v, r_ = d * w - d2 * w2, k * w - k2 * w2
            l = float(np.hypot(*v))
            if l < .02:
                continue
            v, r_ = v / l, r_ / l
            t_ = np.array([-v[1], v[0]])
            c0 = np.array([x, y]) - v * (float(np.array([x, y]) @ v) + r_)
            ln = LineString([c0 - t_ * 200, c0 + t_ * 200]).intersection(g)
            for q in shapely.get_parts(ln):
                if q.geom_type != "LineString" or q.length < 1:
                    continue
                p, e = np.array(q.coords[0]), np.array(q.coords[-1])
                N_ = 14                                                    # solo el trozo en que manda este par
                bien = [m for m in np.linspace(0, 1, N_ + 1) if abs(alt(p + (e - p) * m) - (base + w * (float((p + (e - p) * m) @ d) + k))) < .03]
                if len(bien) < 3:
                    continue
                p, e = p + (e - p) * bien[0], p + (e - p) * bien[-1]
                L_ = math.hypot(*(e - p))
                if L_ < .8:
                    continue
                u_ = (e - p) / L_
                za, zb = alt(p), alt(e)
                m = (p + e) / 2
                M.caja((m[0], m[1], (za + zb) / 2 + .08), (u_[0] * L_ / 2, u_[1] * L_ / 2, (zb - za) / 2), (-u_[1] * .11, u_[0] * .11, 0), (0, 0, .055), casa.get("cumbrera") or tono(col, .85), LISO if casa.get("cumbrera") is None else ENLUCIDO, sem)
    if g.area > 30:
        en = lambda i, j: eje * (a0 + (a1 - a0) * i) + sube * (b0 + (b1 - b0) * j)
        casa["altos"].append((g, alt, eje, sube))
        if casa["vista"]:                                                 # con ficha, chimeneas y antenas van donde se ven (sube_cosas)
            return
        if r() < .55:
            p = en(r(.15, .85), r(.35, .75))
            if g.contains(shapely.Point(p)):
                h, cz = r(.7, 1.2), alt(p)
                chi = (240, 236, 228) if r() < .75 else casa["pared"]
                M.caja((p[0], p[1], cz + h / 2 - .15), (eje[0] * .26, eje[1] * .26, 0), (sube[0] * .26, sube[1] * .26, 0), (0, 0, h / 2 + .15), chi, ENLUCIDO, sem, (5,))
                M.caja((p[0], p[1], cz + h + .14), (eje[0] * .17, eje[1] * .17, 0), (sube[0] * .17, sube[1] * .17, 0), (0, 0, .14), (70, 62, 56), HORMIGON, sem, (5,))
                M.caja((p[0], p[1], cz + h + .31), (eje[0] * .33, eje[1] * .33, 0), (sube[0] * .33, sube[1] * .33, 0), (0, 0, .035), chi, HORMIGON, sem)
        if r() < .7:
            p = en(r(.1, .9), r(.4, .6))
            if g.contains(shapely.Point(p)):
                antena(M, p, alt(p), r, sem)


def arriba(M, casa, ficha, suelo_z, r, sem):
    """Lo que la ficha dice que hay en el tejado, en su sitio: chimeneas, antenas y parabolicas; y los toldos de la fachada."""
    def tejado_en(x, y):
        g = shapely.Point(x, y)
        l = sorted(((q[0].distance(g), k) for k, q in enumerate(casa["altos"])))
        if not l or l[0][0] > 1.2:
            return None
        return casa["altos"][l[0][1]]
    for q in ficha.get("chimeneas") or []:
        x, y = q.get("sitio") or (None, None)
        k = tejado_en(x, y) if x is not None else None
        if not k:
            continue
        _, alt, eje, sube = k
        w, col, z0 = max(.12, float(q.get("ancho") or .5)) / 2, rgb(q.get("color") or "#f1efe9"), alt((x, y))
        z1 = max(z0 + .5, min(z0 + 2.2, suelo_z + float(q.get("z") or 5)))
        if q.get("forma") == "tubo" or w < .1:
            torneado(M, (x, y, z0 - .1), [(w, 0), (w, z1 - z0), (w * 1.7, z1 - z0 + .02), (w * 1.7, z1 - z0 + .10), (.002, z1 - z0 + .16)], col, HIERRO, sem, 8)
            continue
        M.caja((x, y, (z0 + z1) / 2 - .1), (eje[0] * w, eje[1] * w, 0), (sube[0] * w, sube[1] * w, 0), (0, 0, (z1 - z0) / 2 + .1), col, ENLUCIDO, sem, (5,))
        M.caja((x, y, z1 + .11), (eje[0] * w * .65, eje[1] * w * .65, 0), (sube[0] * w * .65, sube[1] * w * .65, 0), (0, 0, .11), (70, 62, 56), HORMIGON, sem, (5,))
        M.caja((x, y, z1 + .25), (eje[0] * w * 1.25, eje[1] * w * 1.25, 0), (sube[0] * w * 1.25, sube[1] * w * 1.25, 0), (0, 0, .03), col, HORMIGON, sem)
    for q in ficha.get("antenas") or []:
        x, y = q.get("sitio") or (None, None)
        k = tejado_en(x, y) if x is not None else None
        if k:
            z0 = k[1]((x, y))
            antena(M, (x, y), z0, r, sem, max(1.1, min(4.2, suelo_z + float(q.get("z") or 6) - z0)))
    for q in ficha.get("parabolicas") or []:
        x, y = q.get("sitio") or (None, None)
        k = tejado_en(x, y) if x is not None else None
        if k:
            z0 = k[1]((x, y))
            h = max(.4, min(2.5, suelo_z + float(q.get("z") or 5) - z0))
            M.caja((x, y, z0 + h / 2), (.02, 0, 0), (0, .02, 0), (0, 0, h / 2), (150, 154, 156), HIERRO, sem, (5,))
            v = np.array([math.sin(math.radians(155)) * .82, math.cos(math.radians(155)) * .82, .57])      # todas miran al satelite: sureste y arriba
            a_ = np.array([math.cos(math.radians(155)), -math.sin(math.radians(155)), 0.])
            b_ = np.cross(v, a_)
            ce, R_ = np.array([x, y, z0 + h]) + v * .06, .36
            A = [2 * math.pi * i / 14 for i in range(15)]
            for i in range(14):
                q0, q1 = ce + R_ * (a_ * math.cos(A[i]) + b_ * math.sin(A[i])) + v * .07, ce + R_ * (a_ * math.cos(A[i + 1]) + b_ * math.sin(A[i + 1])) + v * .07
                for T in ([ce, q0, q1], [ce, q1, q0]):
                    nn = np.cross(T[1] - T[0], T[2] - T[0])
                    if nn @ v < 0:
                        M.tris([tuple(w_) for w_ in T], [(0, 1, 2)], tuple(-v), [(0, 0), (.1, 0), (.1, .1)], (206, 206, 202), LISO, sem)
                    else:
                        M.tris([tuple(w_) for w_ in T], [(0, 1, 2)], tuple(v), [(0, 0), (.1, 0), (.1, .1)], (232, 232, 228), LISO, sem)
    ln = (ficha.get("fachada_calle") or {}).get("linea")
    if ln:
        p, q_ = np.array(ln[0], float), np.array(ln[1], float)
        W = math.hypot(*(q_ - p)) or 1.
        u = (q_ - p) / W
        n = np.array([u[1], -u[0]])
        for q in ficha.get("toldos") or []:
            x = float(q.get("desde") if q.get("desde") is not None else float(q.get("x") or 0) * W)
            w, c0, c1 = float(q.get("ancho") or 2.), rgb(q.get("color") or "#3b66a6"), rgb(q["rayas"]) if q.get("rayas") else None
            z1, sale = suelo_z + float(q.get("z") or 2.5) + .12, 1.35
            toldo(M, p, u, n, x, w, z1, c0, c1, sem, sale)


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


def techo(M, F, g, z, pretil, pa, e, casa, r, sem):
    col = rgb(e.get("color_techo") or r.uno(["#c9b8a2", "#b88a6a", "#d2cdc3", "#a9a49b", "#c4a284"]))
    t = shapely.get_parts(shapely.constrained_delaunay_triangles(g))
    q = shapely.get_coordinates(t).reshape(-1, 4, 2)[:, :3]
    a = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])
    q[a < 0] = q[a < 0][:, ::-1]
    v, i = np.unique(q.reshape(-1, 2), axis=0, return_inverse=True)
    for m in (M, F):
        m.tris(np.c_[v, np.full(len(v), z)].tolist(), i.reshape(-1, 3).tolist(), (0., 0., 1.), v.tolist(), col, AZOTEA, sem)
    if pretil <= 0:
        return
    # el pretil por dentro y su remate
    dentro = g.buffer(-.16, join_style="mitre")
    if dentro.is_empty:
        return
    for p in shapely.get_parts(dentro):
        p = shapely.orient_polygons(p)
        for c in [np.array(p.exterior.coords), *[np.array(k.coords) for k in p.interiors]]:
            for k in range(len(c) - 1):
                a, b = c[k], c[k + 1]
                W = math.hypot(*(b - a))
                if W > .03:
                    M.quad((b[0], b[1], z), (a[0], a[1], z), (a[0], a[1], z + pretil), (b[0], b[1], z + pretil), [(W, 0), (0, 0), (0, pretil), (W, pretil)], casa["pared"], ENLUCIDO, sem, 0, (180, 180, 255, 255))
    aro = g.difference(dentro)
    t = shapely.get_parts(shapely.constrained_delaunay_triangles(aro))
    if len(t):
        q = shapely.get_coordinates(t).reshape(-1, 4, 2)[:, :3]
        a = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])
        q[a < 0] = q[a < 0][:, ::-1]
        v, i = np.unique(q.reshape(-1, 2), axis=0, return_inverse=True)
        M.tris(np.c_[v, np.full(len(v), z + pretil)].tolist(), i.reshape(-1, 3).tolist(), (0., 0., 1.), v.tolist(), tono(casa["pared"], .96), ENLUCIDO, sem)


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


GRUESO = .18


def nombres_de_chapas():
    if not hasattr(nombres_de_chapas, "n"):
        with open(os.path.join(os.path.dirname(SALE), "letreros", "nombres.json"), encoding="utf-8") as f:
            nombres_de_chapas.n = json.load(f)["nombres"]
    return nombres_de_chapas.n


def levanta(M, Q, F, V, Z, f):
    """Un frente entero, tramo a tramo (haz_frentes.py)."""
    p, q = np.array(f["linea"][0], float), np.array(f["linea"][-1], float)
    W = math.hypot(*(q - p))
    u = (q - p) / W
    n = np.array([u[1], -u[0]])
    r = Azar(f["finca"] + "tapia")
    sem = int(r(0, 255))
    est = 1 if f.get("visto") else int(r.uno([1, 1, 1, 1, 1, 1, 4, 4, 5, 0]))      # aqui casi todas acaban en punta de lanza
    con_adorno = not f.get("visto") and r() < .4                           # las volutas del centro: mas de la mitad de las de la calle medida
    zs = lambda s: float(Z(np.array([p[0] + u[0] * s]), np.array([p[1] + u[1] * s]))[0] + Z.acera(np.array([p[0] + u[0] * s + n[0] * .4]), np.array([p[1] + u[1] * s + n[1] * .4]))[0])
    verdes.frente(V, f, zs, r)
    s = 0.
    for t in f["tramos"]:
        w, que = float(t["ancho"]), t["que"]
        a, b = s, s + w
        s = b
        z = zs((a + b) / 2)
        o = (p[0], p[1], z)
        ba = t.get("base") or {}
        if que == "hueco" or w < .03:
            continue
        if que == "pilar":
            col, mat, h = rgb(ba.get("color") or t.get("color") or "#f0ece2"), de_obra(ba)[0], float(t.get("alto") or 2.)
            g = min(.5, max(w, GRUESO + .06))
            re, m, ex = t.get("remate"), (a + b) / 2, de_obra(ba)[1]
            if re == "redondo" and mat in (ENLUCIDO, VISTO):
                pilar_blando(M, o, u, n, a, b, -.03, g - .03, z, h, col, mat, sem, ex)
                F.quad((*(p + u * a), z - .3), (*(p + u * b), z - .3), (*(p + u * b), z + h), (*(p + u * a), z + h), [(a, 0), (b, 0), (b, h), (a, h)], col, ENLUCIDO, sem)
                continue
            prisma(M, o, u, n, a, b, -.03, g - .03, z - .3, z + h, col, mat, sem, "fbd", ex=ex)
            claro = tono(col, 1.04)
            if re == "redondo":
                lomo(M, o, u, n, a, b, g - .03, z + h, col, sem, -.03, True)
            elif re == "teja":
                tejadillo(M, o, u, n, a - .08, b + .08, -.12, g + .06, z + h, sem, r)
            else:
                prisma(M, o, u, n, a - .03, b + .03, -.06, g, z + h, z + h + .05, claro, HORMIGON, sem, "fbdt", (255, 255))
                c = (p[0] + u[0] * m - n[0] * (g / 2 - .03), p[1] + u[1] * m - n[1] * (g / 2 - .03), z + h + .05)
                if re == "piramide":
                    e = w / 2 + .01
                    k = [(c[0] + u[0] * i * e - n[0] * j * g / 2, c[1] + u[1] * i * e - n[1] * j * g / 2, c[2]) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                    for i in range(4):
                        A, B, C = k[i], k[(i + 1) % 4], (c[0], c[1], c[2] + .13)
                        nn = np.cross(np.subtract(B, A), np.subtract(C, A))
                        nn = nn / np.linalg.norm(nn)
                        M.tris([A, B, C], [(0, 1, 2)], tuple(nn), [(0, 0), (w, 0), (w / 2, .2)], claro, HORMIGON, sem)
                elif re == "bola":
                    torneado(M, c, [(.05, 0), (.045, .03)] + [(.10 * math.sin(k * math.pi / 8), .13 - .10 * math.cos(k * math.pi / 8)) for k in range(1, 9)], claro, HORMIGON, sem, 10)
                elif re == "pina":
                    torneado(M, c, [(.09, 0), (.09, .03), (.05, .05), (.06, .08), (.095, .13), (.10, .19), (.075, .27), (.035, .35), (.002, .40)], claro, HORMIGON, sem, 10)
            F.quad((*(p + u * a), z - .3), (*(p + u * b), z - .3), (*(p + u * b), z + h), (*(p + u * a), z + h), [(a, 0), (b, 0), (b, h), (a, h)], col, ENLUCIDO, sem)
            continue
        if que in ("muro", "seto"):
            h = float(ba.get("alto") or (t.get("alto") if not t.get("encima") else .8) or .8)
            col, mat = rgb(ba.get("color") or t.get("color") or "#f0ece2"), de_obra(ba)[0]
            prisma(M, o, u, n, a, b, 0, GRUESO, z - .3, z + h, col, mat, sem, "fbd", ex=de_obra(ba)[1])
            zo, pa = t.get("zocalo"), t.get("panel")
            if zo:                                                        # la franja de abajo, de otro color
                prisma(M, o, u, n, a, b, -.018, GRUESO, z - .3, z + float(zo.get("alto") or .25), rgb(zo.get("color") or "#9b9b98"), OBRA.get(zo.get("acabado", "liso"), ENLUCIDO), sem, "ftd")
            if pa and b - a > .3:                                         # un recuadro pintado
                prisma(M, o, u, n, a + .09, b - .09, -.008, .02, z + float(pa.get("z0") or .5), z + min(h - .04, float(pa.get("z1") or h)), rgb(pa.get("color") or "#ebc596"), OBRA.get(pa.get("acabado", "liso"), ENLUCIDO), sem, "f")
            if t.get("remate") == "redondo":                              # encalada, con el canto redondo
                lomo(M, o, u, n, a, b, GRUESO, z + h, col, sem, mat=mat if mat in (ENLUCIDO, VISTO) else ENLUCIDO, ex=de_obra(ba)[1])
                z1 = y = z + h + .06
            else:
                prisma(M, o, u, n, a, b, -.025, GRUESO + .025, z + h, z + h + .045, rgb(t["albardilla"]) if t.get("albardilla") else tono(col, 1.05) if mat == ENLUCIDO else (222, 214, 200), HORMIGON, sem, "fbdt", (255, 255))
                z1, y = z + h + .045, z + h + .045
            F.quad((*(p + u * a), z - .3), (*(p + u * b), z - .3), (*(p + u * b), z + h), (*(p + u * a), z + h), [(a, 0), (b, 0), (b, h), (a, h)], col, ENLUCIDO, sem)
            e = t.get("encima")
            while e:
                y = z1
                z1 = y + max(.1, float(e.get("alto") or .8))
                c, k = rgb(e.get("color") or "#1f2224"), "lona" if e.get("visto") == "lona" else e["que"]
                if k in ("reja", "malla"):
                    pano(Q, o, u, n, a, b, GRUESO / 2, y, z1, c, REJA if k == "reja" else MALLA, sem, DIBUJOS.get(e.get("dibujo"), est) if k == "reja" else 0)
                    if k == "reja" and b - a > .55 and z1 - y > .45 and (e.get("adorno") or con_adorno):
                        for i in range(max(1, int((b - a) / 2.2))):
                            adorno(Q, o, u, n, a + (b - a) * (i + .5) / max(1, int((b - a) / 2.2)), (y + z1) / 2 - .02, GRUESO / 2 - .012, c, sem)
                    if k == "reja" and b - a > 1.7:                        # montantes gordos cada metro y medio
                        N_ = int(round((b - a) / 1.45))
                        for i in range(1, N_):
                            prisma(M, o, u, n, a + (b - a) * i / N_ - .02, a + (b - a) * i / N_ + .02, GRUESO / 2 - .02, GRUESO / 2 + .02, y, z1 - .07, c, HIERRO, sem, "fbd")
                    if e.get("forro_delante"):                            # seto artificial cosido por fuera
                        prisma(M, o, u, n, a, b, GRUESO / 2 - .05, GRUESO / 2 - .012, y, z1 - .02, rgb(e.get("color_detras") or e.get("forro") or "#4a6b35"), HOJA, sem, "ftd", (225, 255))
                    elif e.get("detras") == "malla":
                        pano(Q, o, u, n, a, b, GRUESO / 2 + .03, y, z1 - .08, rgb(e.get("color_detras") or "#2f6f52"), MALLA, sem, 1)
                    if k == "malla":
                        for m in np.arange(a, b + .01, max(1., (b - a) / max(1, round((b - a) / 2.4)))):
                            prisma(M, o, u, n, m - .02, m + .02, GRUESO / 2 - .02, GRUESO / 2 + .02, y, z1 + .04, (120, 126, 124), HIERRO, sem, "fbd")
                elif k == "celosia":
                    pano(Q, o, u, n, a, b, .045, y, z1, c, CELOSIA, sem, int(e.get("dibujo") == "aspas"))
                    pano(Q, o, u, n, a, b, .135, y, z1, tono(c, .86), CELOSIA, sem, int(e.get("dibujo") == "aspas"))
                    prisma(M, o, u, n, a, b, .022, .158, z1, z1 + .065, tono(c, 1.03), HORMIGON, sem, "fbdt", (255, 255))      # el liston, que vuela dos centimetros
                    z1 += .065
                elif k == "balaustrada":
                    pano(Q, o, u, n, a, b, .09, y, z1, c, BALAUSTRE, sem)
                    prisma(M, o, u, n, a, b, .0, .18, z1, z1 + .07, tono(c, 1.03), HORMIGON, sem, "fbdt", (255, 255))
                    z1 += .07
                elif k == "lona":                                         # tela opaca y tensa, cosida a los postes
                    prisma(M, o, u, n, a, b, GRUESO / 2 - .012, GRUESO / 2 + .012, y, z1, c, TELA, sem, "fbdt")
                    for m in np.arange(a, b + .01, max(1., (b - a) / max(1, round((b - a) / 2.2)))):
                        prisma(M, o, u, n, m - .02, m + .02, GRUESO / 2 + .012, GRUESO / 2 + .05, y, z1 + .04, (120, 126, 124), HIERRO, sem, "bdt")
                elif k in ("canizo", "lamas") and t.get("arco") and b - a > .8:      # el canto sube hacia el centro
                    f_, m_ = float(t.get("flecha") or .18), 12
                    for i in range(m_):
                        x0_, x1_ = i / m_, (i + 1) / m_
                        pano(Q, o, u, n, a + (b - a) * x0_, a + (b - a) * x1_, GRUESO / 2, y, z1 - f_ * (2 * (x0_ + x1_) / 2 - 1) ** 2, c, CANIZO if k == "canizo" else LAMAS, sem)
                elif k in ("canizo", "lamas"):
                    pano(Q, o, u, n, a, b, GRUESO / 2, y, z1, c, CANIZO if k == "canizo" else LAMAS, sem)
                elif k == "cristal":                                      # vidrio mate entre perfiles
                    prisma(M, o, u, n, a + .02, b - .02, GRUESO / 2 - .006, GRUESO / 2 + .006, y + .03, z1, tono(c, 1.12), LISO, sem, "fbd")
                    N_ = max(1, int(round((b - a) / 1.6)))                # un poste de acero cada metro y medio
                    for i in range(N_ + 1):
                        m0 = a + (b - a - .035) * i / N_
                        prisma(M, o, u, n, m0, m0 + .035, GRUESO / 2 - .02, GRUESO / 2 + .02, y, z1 + .02, (150, 152, 154), HIERRO, sem, "fbdt")
                e = e.get("luego")
            continue
        cancela(M, Q, F, o, u, n, a, b, z, t, sem, est, r, con_adorno)
        if t.get("portada"):
            portada(M, o, u, n, a, b, z, t["portada"], sem, r)
        F.quad((*(p + u * a), z), (*(p + u * b), z), (*(p + u * b), z + float(t.get("alto") or 2.)), (*(p + u * a), z + float(t.get("alto") or 2.)), [(a, 0), (b, 0), (b, 2), (a, 2)], rgb(t.get("color") or "#1f2224"), HIERRO, sem)
    for k in f.get("cosas") or []:                                        # contadores y buzones empotrados
        x, w, h0, h1 = float(k.get("x") or 0), float(k.get("ancho") or .35), float(k.get("z") or 0) + .03, float(k.get("z") or 0) + .03 + float(k.get("alto") or .3)
        z = zs(x + w / 2)
        if k.get("que") == "escalon":                                    # el peldano de una puerta, hacia la acera
            prisma(M, (p[0], p[1], z), u, n, x, x + w, -float(k.get("fondo") or .30), .04, z - .1, z + float(k.get("alto") or .15), rgb(k.get("color") or "#b9b2a6"), HORMIGON, sem, "ftd")
            continue
        prisma(M, (p[0], p[1], z), u, n, x, x + w, -.022, .05, z + h0, z + h1, rgb(k.get("color") or "#9b9b98"), HIERRO, sem, "ftd")
        s_ = nombres_de_chapas().get("rotulo|%s|%s" % (k.get("texto"), k.get("color"))) if k.get("que") == "rotulo" else None
        if s_:                                                            # el nombre, en azulejo
            pg, co, fi = s_
            U0, U1, V0, V1 = co / 4 + .004, (co + 1) / 4 - .004, (fi * 256 + 10) / 2048, (fi * 256 + 246) / 2048
            e = lambda a, y: (p[0] + u[0] * a + n[0] * .025, p[1] + u[1] * a + n[1] * .025, y)
            M.quad(e(x, z + h0), e(x + w, z + h0), e(x + w, z + h1), e(x, z + h1), [(U0, V1), (U1, V1), (U1, V0), (U0, V0)], (255, 255, 255), LETRERO, 0, pg)


def portada(M, o, u, n, a, b, z, po, sem, r):
    """El marco de obra de una puerta de la calle: dos jambas y un dintel recto o en arco, y a veces su tejadillo."""
    H, W, col, g0, g1 = float(po.get("alto") or 2.2), b - a, rgb(po.get("color") or "#f1efe9"), -.035, GRUESO + .035
    j, d = min(.24, float(po.get("jamba") or .20)), .26
    if po.get("forma") == "arco":
        f = min(W * .5, .55)                                              # la flecha del arco
        curva = lambda x0, x1, y, k: [((x0 + x1) / 2 - (x1 - x0) / 2 * math.cos(math.pi * i / 16), y + k * math.sin(math.pi * i / 16)) for i in range(17)]
        hueco_ = Polygon([(a, 0), *curva(a, b, H - f, f), (b, 0)])
        fuera = Polygon([(a - j, 0), *curva(a - j, b + j, H - f, f + d), (b + j, 0)])
    else:
        hueco_, fuera = box(a, 0, b, H), box(a - j, 0, b + j, H + d)
    g = fuera.difference(hueco_)
    en = lambda s, d_, y: (o[0] + u[0] * s - n[0] * d_, o[1] + u[1] * s - n[1] * d_, z + y)
    T = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(g))).reshape(-1, 4, 2)[:, :3]
    ar = (T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 1, 1] - T[:, 0, 1]) * (T[:, 2, 0] - T[:, 0, 0])
    T[ar < 0] = T[ar < 0][:, ::-1]
    for d_, k, nn in ((g0, 1, (n[0], n[1], 0.)), (g1, -1, (-n[0], -n[1], 0.))):
        v = T[:, ::k].reshape(-1, 2)
        M.tris([en(q[0], d_, q[1]) for q in v], np.arange(len(v)).reshape(-1, 3).tolist(), nn, v.tolist(), col, ENLUCIDO, sem)
    c_ = np.array(shapely.orient_polygons(g).exterior.coords)             # el canto, por dentro y por fuera
    for (x0, y0), (x1, y1) in zip(c_[:-1], c_[1:]):
        if y0 < .001 and y1 < .001:
            continue
        L_ = math.hypot(x1 - x0, y1 - y0)
        M.quad(en(x0, g1, y0), en(x1, g1, y1), en(x1, g0, y1), en(x0, g0, y0), [(0, y0), (L_, y1), (L_, y1 + g1 - g0), (0, y0 + g1 - g0)], col, ENLUCIDO, sem)
    if po.get("tejadillo"):
        tejadillo(M, o, u, n, a - j - .08, b + j + .08, -.16, GRUESO + .16, z + H + d, sem, r, rgb(po["tejadillo"]) if isinstance(po["tejadillo"], str) else (176, 112, 80))


def cancela(M, Q, F, o, u, n, a, b, z, t, sem, est, r, con_adorno=False):
    """Puerta o cochera de hierro: una, dos o tres hojas de montantes gordos; chapa por abajo (metros), barrotes por arriba con la punta por encima del larguero, tela por detras y, muchas, con el larguero de arriba en arco."""
    que, h, col = t["que"], float(t.get("alto") or 2.), rgb(t.get("color") or "#1f2224")
    es, W = t.get("estilo") or "chapa_barrotes", b - a
    hojas = int(t.get("hojas") or (1 if que == "puerta" else 2))
    di = DIBUJOS.get(t.get("dibujo"), est)
    sale = .11 if es in ("barrotes", "chapa_barrotes") and di != 0 else 0.                     # lo que asoman las puntas
    flecha = (.25 if que == "cochera" else .13) * min(1., W / 2.4 if que == "cochera" else 1.) if t.get("arco") else 0.
    alto = lambda x: h - sale - flecha * ((x - (a + b) / 2) / (W / 2)) ** 2
    e = lambda x, d, y: (o[0] + u[0] * x - n[0] * d, o[1] + u[1] * x - n[1] * d, z + y)
    vidrio = t.get("hoja") == "cristal"                                   # vidrio mate con perfil de acero
    if vidrio:
        es, col = "chapa", (150, 152, 154)
    chapa = h if es in ("chapa", "lamas") else float(t.get("chapa") or 0) if es == "chapa_barrotes" else 0.
    if es == "chapa_barrotes" and not chapa:
        chapa = .5
    d, forro, hasta = .083, t.get("forro"), float(t.get("forro_hasta") or 9.)
    for k in range(hojas):
        x0, x1 = a + W * k / hojas, a + W * (k + 1) / hojas
        for m0, m1 in ((x0, x0 + .05), (x1 - .05, x1)):                  # los montantes
            prisma(M, o, u, n, m0, m1, .06, .11, z + .03, z + alto((m0 + m1) / 2), col, HIERRO, sem, "fbd")
        y1 = .10
        prisma(M, o, u, n, x0 + .05, x1 - .05, .06, .105, z + .05, z + .10, col, HIERRO, sem, "fbt")
        if chapa:
            y1 = min(chapa, h - sale - flecha - .06) if es == "chapa_barrotes" else h - sale - flecha - .05
            if vidrio:
                prisma(M, o, u, n, x0 + .05, x1 - .05, d - .006, d + .006, z + .10, z + y1, tono(rgb(t.get("color") or "#c3d2d2"), 1.08), LISO, sem, "fb")
            else:
                pano(Q, o, u, n, x0 + .05, x1 - .05, d, z + .10, z + y1, rgb(t.get("color_chapa") or t.get("color") or "#1f2224"), LAMAS if es == "lamas" else CHAPA, sem, 0 if es == "lamas" else 2 * int(est % 2 and not t.get("hoja")))
                if es == "lamas" and t.get("vertical"):                  # tablas de pie
                    Q.U[-4:] = [(v_, u_) for u_, v_ in Q.U[-4:]]
            if es == "chapa_barrotes":
                prisma(M, o, u, n, x0 + .05, x1 - .05, .06, .105, z + y1, z + y1 + .035, col, HIERRO, sem, "fbt")
                y1 += .035
        N = max(3, int(round((x1 - x0 - .10) / .20))) if flecha else 1    # con arco, por tramos que suben con el
        for i in range(N):
            c0, c1 = x0 + .05 + (x1 - x0 - .10) * i / N, x0 + .05 + (x1 - x0 - .10) * (i + 1) / N
            t0, t1 = alto(c0) - .04, alto(c1) - .04
            if es == "lamas" and not flecha or min(t0, t1) < y1 + .05:
                continue
            for d_, co, ma, dj in ((d, col, REJA if es in ("barrotes", "chapa_barrotes") else CHAPA, di if es != "chapa" else 0), (d + .03, rgb(forro) if forro and es != "chapa" else None, MALLA, 1)):
                if co is None or es == "chapa" and not flecha:
                    continue
                a0, a1 = (min(t0, hasta), min(t1, hasta)) if ma == MALLA else (t0, t1)
                if min(a0, a1) < y1 + .05:
                    continue
                Q.quad(e(c0, d_, y1), e(c1, d_, y1), e(c1, d_, a1), e(c0, d_, a0), [(c0 - x0, 0), (c1 - x0, 0), (c1 - x0, a1 - y1), (c0 - x0, a0 - y1)], co, ma, sem, dj, (235,) * 4)
                Q.E[-4:] = [(ma, sem, dj, 255)] * 4                       # sin larguero propio: lo pone el de abajo
        N = max(2, int(round((x1 - x0) / .16))) if flecha else 1          # el larguero de arriba, recto o curvo, y las puntas que asoman
        for i in range(N):
            c0, c1 = x0 + (x1 - x0) * i / N, x0 + (x1 - x0) * (i + 1) / N
            t0, t1 = alto(c0), alto(c1)
            for d0, si in ((.06, 1), (.105, 0)):
                q = [e(c0, d0, t0 - .045), e(c1, d0, t1 - .045), e(c1, d0, t1), e(c0, d0, t0)]
                M.quad(*(q if si else [q[1], q[0], q[3], q[2]]), [(c0, 0), (c1, 0), (c1, .05), (c0, .05)], col, HIERRO, sem)
            M.quad(e(c0, .06, t0), e(c1, .06, t1), e(c1, .105, t1), e(c0, .105, t0), [(c0, 0), (c1, 0), (c1, .05), (c0, .05)], col, HIERRO, sem)
            if sale:
                Q.quad(e(c0, d, t0), e(c1, d, t1), e(c1, d, t1 + sale), e(c0, d, t0 + sale), [(c0 - x0 - .05, 0), (c1 - x0 - .05, 0), (c1 - x0 - .05, sale), (c0 - x0 - .05, sale)], col, REJA, sem, 7, (235,) * 4)
                Q.E[-4:] = [(REJA, sem, 7, int(round(sale * 50)))] * 4
        if es in ("barrotes", "chapa_barrotes"):
            m, cima = (x0 + x1) / 2, alto((x0 + x1) / 2)
            y = y1 + (cima - y1) * .47
            if t.get("dibujo") == "doble" or que == "cochera" and flecha:
                for dy in (-.07, .07) if t.get("dibujo") == "doble" else (0.,):
                    prisma(M, o, u, n, x0 + .05, x1 - .05, .068, .098, z + y + dy - .014, z + y + dy + .014, col, HIERRO, sem, "fbt")
            if (t.get("adorno") or con_adorno) and x1 - x0 > .55 and cima - y1 > .6:
                adorno(Q, o, u, n, m, z + y + .02, .055, col, sem)
    prisma(M, o, u, n, a, b, -.02, GRUESO, z - .3, z + .025, (186, 180, 170), HORMIGON, sem, "ft")
    if t.get("tejadillo"):                                               # un tejadillo encima, sobre los dos pilares
        prisma(M, o, u, n, a - .3, b + .3, -.02, .26, z + h + .02, z + h + .16, (236, 230, 218), ENLUCIDO, sem, "fbd")
        tejadillo(M, o, u, n, a - .38, b + .38, -.24, .48, z + h + .17, sem, r, rgb(t["tejadillo"]))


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


def tapias(M, Q, F, V, Z, t):
    j = lee_de(os.path.join(os.path.dirname(SALE), "frentes"), t) or {}
    for f in j.get("frentes") or []:
        levanta(M, Q, F, V, Z, f)
    for w in j.get("vecinos") or []:
        c, col = np.array(w["linea"], float), rgb(w.get("color") or "#efe8da")
        sem = int(abs(c[0, 0] * 7 + c[0, 1] * 3)) % 255
        s = 0.
        for a, b in zip(c[:-1], c[1:]):
            W = math.hypot(*(b - a))
            if W < .05:
                continue
            u = (b - a) / W
            n = np.array([u[1], -u[0]])
            for k in range(max(1, int(W / 6))):                              # a escalones, como se hacen en cuesta
                m = max(1, int(W / 6))
                x0, x1 = W * k / m, W * (k + 1) / m
                g = a + u * (x0 + x1) / 2
                z = float(Z(g[:1], g[1:])[0]) + BORDILLO
                prisma(M, (a[0], a[1], z), u, n, x0, x1, -.07, .07, z - .4, z + w["alto"], col, ENLUCIDO, sem, "fbdt")
                F.quad((*(a + u * x0), z - .4), (*(a + u * x1), z - .4), (*(a + u * x1), z + w["alto"]), (*(a + u * x0), z + w["alto"]), [(x0, 0), (x1, 0), (x1, 2), (x0, 2)], col, ENLUCIDO, sem)


def letreros(M, F, Z, t):
    """Poste cuadrado galvanizado y chapa con el nombre, por los dos lados (haz_letreros.py)."""
    d = os.path.join(os.path.dirname(SALE), "letreros")
    l = lee_de(d, t)
    if not l:
        return
    with open(os.path.join(d, "nombres.json"), encoding="utf-8") as f:
        N = json.load(f)["nombres"]
    for x, y, rumbo, nombre, *alto in l:
        if nombre not in N:
            continue
        p, co, fi = N[nombre]
        a = math.radians(rumbo)
        u, n = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
        z = float(Z(np.array([x]), np.array([y]))[0] + Z.acera(np.array([x]), np.array([y]))[0])
        h_ = alto[0] if alto else 2.55
        M.caja((x, y, z + h_ / 2 - .05), (u[0] * .04, u[1] * .04, 0), (n[0] * .04, n[1] * .04, 0), (0, 0, h_ / 2 + .05), (141, 146, 146), HIERRO, 0, (5,))
        w, z0, z1 = .31, z + h_ - .32, z + h_ - .03
        U0, U1, V0, V1 = co / 4 + .004, (co + 1) / 4 - .004, (fi * 256 + 10) / 2048, (fi * 256 + 246) / 2048
        for s in (1, -1):                                                # una chapa por cada lado del poste, para que el nombre se lea entero venga de donde venga
            M.caja((x + n[0] * .049 * s, y + n[1] * .049 * s, (z0 + z1) / 2), (u[0] * w, u[1] * w, 0), (n[0] * .008, n[1] * .008, 0), (0, 0, (z1 - z0) / 2), (150, 154, 156), LISO)
            g = .0655
            A, B = (x - u[0] * w * s + n[0] * g * s, y - u[1] * w * s + n[1] * g * s), (x + u[0] * w * s + n[0] * g * s, y + u[1] * w * s + n[1] * g * s)
            M.quad((*A, z0), (*B, z0), (*B, z1), (*A, z1), [(U0, V1), (U1, V1), (U1, V0), (U0, V0)], (255, 255, 255), LETRERO, 0, p, n=(n[0] * s, n[1] * s, 0.))
        F.quad((x - u[0] * w, y - u[1] * w, z0), (x + u[0] * w, y + u[1] * w, z0), (x + u[0] * w, y + u[1] * w, z1), (x - u[0] * w, y - u[1] * w, z1), [(0, 0)] * 4, (90, 98, 108), LISO)


def lee_de(carpeta, t):
    p = os.path.join(carpeta, "%d_%d.json" % t)
    if not os.path.isfile(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- una tesela
def guarda(f, meta, A):
    b = pack.write_pack(f + ".nuevo", meta, A)
    for i in range(40):                                                  # quien la este leyendo la suelta enseguida
        try:
            os.replace(f + ".nuevo", f)
            return b
        except PermissionError:
            if i == 39:
                raise
            time.sleep(.25)


def anuncios(M, F, Z, t):
    """Las vallas de anuncios de las calles vistas: postes, marco y su anuncio, que es inventado (haz_letreros.py, «anuncio|...»). La repisa de hormigon del pie de una tapia va con el suelo."""
    d = os.path.join(DATOS, "calles")
    for nf in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not nf.endswith(".json"):
            continue
        with open(os.path.join(d, nf), encoding="utf-8") as f:
            j = json.load(f)
        if not isinstance(j, dict):
            continue
        for k in j.get("cosas") or []:
            if k.get("que") != "valla_anuncio" or (math.floor(k["x"] / L), math.floor(k["y"] / L)) != tuple(t):
                continue
            a = math.radians(float(k.get("rumbo") or 0))
            n = (math.sin(a), math.cos(a))
            u = (-n[1], n[0])
            w, h, x, y = float(k["ancho"]), float(k["alto"]), float(k["x"]), float(k["y"])
            zs = float(Z(np.array([x]), np.array([y]))[0])
            z0 = zs + float(k.get("bajo") or 2.)
            o = (x - u[0] * w / 2, y - u[1] * w / 2, zs)
            poste, marco = rgb(k.get("color_poste") or "#5a5e5c"), rgb(k.get("marco") or "#c9c5bd")
            np_ = max(2, int(k.get("postes") or 2))
            for q in range(np_):
                s_ = w * (q + .5) / np_
                prisma(M, o, u, n, s_ - .11, s_ + .11, .16, .40, zs - .3, z0 + h * .86, poste, HIERRO, 0, "fblr")
            for y0 in (z0 + h * .2, z0 + h * .75):                        # los travesanos de detras
                prisma(M, o, u, n, .1, w - .1, .08, .16, y0 - .06, y0 + .06, poste, HIERRO, 0, "bt")
            prisma(M, o, u, n, 0., w, .0, .08, z0, z0 + h, marco, LISO, 0, "bltdr")
            for s0, s1, b0, b1 in ((0., w, 0., .12), (0., w, h - .12, h), (0., .12, .12, h - .12), (w - .12, w, .12, h - .12)):
                prisma(M, o, u, n, s0, s1, -.04, .02, z0 + b0, z0 + b1, marco, LISO, 0, "ftdlr")
            e = lambda s_, v_: (o[0] + u[0] * s_, o[1] + u[1] * s_, z0 + v_)
            c_ = [e(.12, .12), e(w - .12, .12), e(w - .12, h - .12), e(.12, h - .12)]
            N = nombres_de_chapas().get("anuncio|%s|%s|%s" % (k.get("dibujo"), k.get("fondo"), k.get("franja")))
            if N:
                p, co, fi = N
                U0, U1, V0, V1 = co / 4 + .003, (co + 1) / 4 - .003, (fi * 256 + 12) / 2048, (fi * 256 + 244) / 2048
                uv = [(U0, V1), (U1, V1), (U1, V0), (U0, V0)] if w >= h else [(U1, V1), (U1, V0), (U0, V0), (U0, V1)]      # los que van de pie estan tumbados en la lamina
                M.quad(*c_, uv, (255, 255, 255), LETRERO, 0, p, n=(n[0], n[1], 0.))
            else:
                M.quad(*c_, [(0, 0), (w, 0), (w, h), (0, h)], rgb(k.get("fondo") or "#e9eef2"), LISO)
            F.quad(e(0, 0), e(w, 0), e(w, h), e(0, h), [(0, 0)] * 4, rgb(k.get("fondo") or "#e9eef2"), LISO)
            F.quad(e(w, 0), e(0, 0), e(0, h), e(w, h), [(0, 0)] * 4, marco, LISO)


def en_obras(M, F, Q, Z, t):
    """Un solar en obras (datos\\calles): la valla de paneles sobre sus pies de hormigon, las casetas de chapa y los montones."""
    en_t = lambda x, y: t[0] * L <= x < t[0] * L + L and t[1] * L <= y < t[1] * L + L
    alto_ = lambda x, y: float(Z(np.array([x]), np.array([y]))[0])
    for m in calles_medidas("suelo"):
        if m.get("que") != "valla_obra":
            continue
        a, b = np.array(m["linea"][0], float), np.array(m["linea"][-1], float)
        W, H = float(np.hypot(*(b - a))), float(m.get("alto") or 2.)
        u = (b - a) / W
        n = np.array([u[1], -u[0]])
        N = max(1, int(round(W / float(m.get("panel") or 3.5))))
        co, pie, r = rgb(m.get("color") or "#9aa0a3"), rgb(m.get("pie") or "#cfcdc6"), Azar("valla %.0f %.0f" % tuple(a))
        for i in range(N + 1):
            s_ = W * i / N
            p = a + u * s_
            if not en_t(*p):
                continue
            z = alto_(*p)
            for q in (M, F):
                prisma(q, (p[0], p[1], z), u, n, -.11, .11, -.31, .31, z - .02, z + .13, pie, HORMIGON, 0, "fbdt", (210, 245))
            if i == N:
                continue
            d = r(-.05, .05)                                              # cada panel, puesto a ojo
            o = (p[0], p[1], z)
            w = W / N
            pano(Q, (p[0], p[1], 0), u, n, .04, w - .04, d, z + .16, z + H, co, MALLA, 0, 0)
            for x0, x1, y0, y1 in ((.02, .06, .08, H), (w - .06, w - .02, .08, H), (.06, w - .06, .14, .18), (.06, w - .06, H - .04, H)):
                prisma(M, o, u, n, x0, x1, d - .02, d + .02, z + y0, z + y1, co, HIERRO, 0, "fbdt")
    for m in calles_medidas("cosas"):
        if m.get("que") not in ("caseta", "monton") or not en_t(m["x"], m["y"]) or not m.get("largo"):
            continue
        g, LA, AN, AL, col = math.radians(float(m.get("rumbo") or 0)), float(m["largo"]) / 2, float(m["ancho"]) / 2, float(m["alto"]), rgb(m.get("color") or "#c9bdae")
        u, c0, r = np.array([math.sin(g), math.cos(g)]), np.array([m["x"], m["y"]], float), Azar("obra %.1f %.1f" % (m["x"], m["y"]))
        n = np.array([u[1], -u[0]])
        z = alto_(*c0)
        if m["que"] == "caseta":
            for k, (e, f, w, x) in enumerate(((u, n, LA, AN), (n, -u, AN, LA), (-u, -n, LA, AN), (-n, u, AN, LA))):
                p = c0 + f * x - e * w
                o = (p[0], p[1], z)
                for q in (M, F):
                    prisma(q, o, e, f, 0, 2 * w, 0, .02, z - .1, z + AL, col, LISO, 0, "f", (200, 250))
                for s_ in np.arange(.14, 2 * w - .1, .28):                # la chapa, a ondas
                    prisma(M, o, e, f, s_, s_ + .13, -.03, 0, z + .12, z + AL - .12, col, LISO, 0, "fd", (205, 250))
                for y0, y1 in ((0, .12), (AL - .12, AL)):
                    prisma(M, o, e, f, -.02, 2 * w + .02, -.045, 0, z + y0, z + y1, tono(col, .9), HIERRO, 0, "fdt")
                if k == 0:                                                # puerta y ventana
                    prisma(M, o, e, f, .5, 1.35, -.05, 0, z + .14, z + 2.1, tono(col, .84), LISO, 0, "fdt")
                    prisma(M, o, e, f, 2 * w - 1.9, 2 * w - .9, -.05, 0, z + 1.1, z + 1.9, (34, 38, 42), CRISTAL, 0, "fdt")
            e4 = [c0 + u * i * (LA + .03) + n * j * (AN + .03) for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
            for q in (M, F):
                pts = [(*p, z + AL + .01) for p in e4]
                if np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))[2] < 0:
                    pts = pts[::-1]
                q.quad(*pts, [(0, 0), (1, 0), (1, 1), (0, 1)], tono(col, .95), LISO, 0)
        elif "pal" in str(m.get("nota")):                                 # palés: bloques y sacos apilados
            s_ = -LA + .6
            while s_ < LA - .5:
                h_, b_ = AL * r(.45, 1.05), r(.45, .6)
                p = c0 + u * s_ + n * r(-.4, .4)
                M.caja((p[0], p[1], z + .07), (u[0] * .6, u[1] * .6, 0), (n[0] * b_, n[1] * b_, 0), (0, 0, .07), (150, 118, 82), MADERA, 0)
                M.caja((p[0], p[1], z + .14 + h_ / 2), (u[0] * .56, u[1] * .56, 0), (n[0] * (b_ - .04), n[1] * (b_ - .04), 0), (0, 0, h_ / 2), tuple(int(v * r(.88, 1.1)) if v * 1.1 < 255 else v for v in col), HORMIGON, 0)
                s_ += r(1.25, 1.7)
        else:                                                             # un monton: loma con bultos
            I, J = 15, 9
            P, U_, T_ = [], [], []
            for i in range(I):
                for j in range(J):
                    a, b = i / (I - 1) * 2 - 1, j / (J - 1) * 2 - 1
                    k = max(0., 1 - (abs(a) ** 2.4 + abs(b) ** 2.2))
                    h_ = AL * k ** .62 * r(.62, 1.06) if k > 0 else -.06
                    p = c0 + u * a * LA * r(.96, 1.04) + n * b * AN * r(.95, 1.05)
                    P.append((p[0], p[1], z + h_))
                    U_.append((a * LA, b * AN))
            for i in range(I - 1):
                for j in range(J - 1):
                    k = i * J + j
                    T_ += [(k, k + J, k + J + 1), (k, k + J + 1, k + 1)]
            for f in T_:
                q = [P[k] for k in f]
                nn = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))
                uv = [U_[k] for k in f]
                if nn[2] < 0:
                    q, uv, nn = q[::-1], uv[::-1], -nn
                nn = nn / max(1e-9, np.linalg.norm(nn))
                M.tris(q, [(0, 1, 2)], tuple(nn), uv, tuple(min(255, int(v * r(.84, 1.08))) for v in col), HORMIGON, 0)


def tapias_de(t):
    """Las tapias de la calle, tramo a tramo: (principios, finales), de izquierda a derecha vistas desde la calle."""
    a, b = [], []
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for q in (lee_de(os.path.join(os.path.dirname(SALE), "frentes"), (t[0] + i, t[1] + j)) or {}).get("frentes", []):
                c = np.array(q["linea"], float)[:, :2]
                a += c[:-1].tolist()
                b += c[1:].tolist()
    return np.array(a).reshape(-1, 2), np.array(b).reshape(-1, 2)


def linderos(t):
    """Las tapias entre vecinos, con lo que necesita un tronco: los pinos inclinados las atravesaban."""
    l = []
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for q in (lee_de(os.path.join(os.path.dirname(SALE), "frentes"), (t[0] + i, t[1] + j)) or {}).get("vecinos", []):
                c = q.get("linea") if isinstance(q, dict) else q
                if c and len(c) > 1:
                    l.append(LineString([p[:2] for p in c]))
    return unary_union(l or [Polygon()]).buffer(.45)


def una(t, Z):
    t0 = time.time()
    G, M, F, Q, V = Malla(), Malla(), Malla(), Malla(), []
    suelo(G, M, Z, t)
    nc = edificios(M, F, Q, Z, t)
    tapias(M, Q, F, V, Z, t)
    letreros(M, F, Z, t)
    anuncios(M, F, Z, t)
    en_obras(M, F, Q, Z, t)
    playa.todo(types.SimpleNamespace(**globals()), M, F, Z, DATOS, t)
    casas = [pol(p["poligono"]) for i in (-1, 0, 1) for j in (-1, 0, 1) for e in lee("edificios", (t[0] + i, t[1] + j)) or [] for p in e["partes"]]
    vistas = [LineString(f["linea"]) for i in (-1, 0, 1) for j in (-1, 0, 1) for f in (lee_de(os.path.join(os.path.dirname(SALE), "frentes"), (t[0] + i, t[1] + j)) or {}).get("frentes", []) if f.get("visto")]
    verdes.arboles(V, Z, t, Foto(t), DATOS, unary_union([unary_union(casas).buffer(.3) if casas else Polygon(), unary_union([pol(q["poligono"]) for q in lee("calzadas", t) or []] or [Polygon()]).buffer(.5),
                                                      unary_union([LineString(f["linea"]) for i in (-1, 0, 1) for j in (-1, 0, 1) for f in (lee_de(os.path.join(os.path.dirname(SALE), "frentes"), (t[0] + i, t[1] + j)) or {}).get("frentes", [])] or [Polygon()]).buffer(.8), unary_union(vistas or [Polygon()]).buffer(7.5), linderos(t), playa.sin_plantas(DATOS, box(t[0] * L - 9, t[1] * L - 9, t[0] * L + L + 9, t[1] * L + L + 9)).buffer(0)]), Azar("verde %d %d" % t),
                   unary_union(vistas or [Polygon()]).buffer(28), unary_union([pol(q["poligono"]) for q in lee("aceras", t) or []] or [Polygon()]).buffer(.4),
                   tapias_de(t), unary_union(casas).buffer(.4) if casas else None, unary_union(vistas).buffer(7.5) if vistas else None)
    if V:                                                                 # ninguna planta en medio de la calle, venga del dato que venga
        w = np.array(V, float).reshape(-1, 8)
        V = w[Z.p.borde(w[:, 0], w[:, 1]) > -.3].ravel().tolist()
    # dos ficheros: lo que se ve de lejos (suelo, cajas con las ventanas pintadas, plantas) y, aparte, lo de cerca, que pesa cuatro veces mas y solo hace falta a menos de 400 m
    A, meta, C, detalle = {}, dict(tesela=list(t), lado=L, clases={}, verde=len(V) // 8), {}, dict(tesela=list(t), clases={})
    if V:
        A["verde"] = np.array(V, "<f4")
    for k, m in (("suelo", G), ("casas", M), ("lejos", F), ("calado", Q)):
        q = m.empaqueta()
        if q is None:
            continue
        p = np.array(m.P, float)
        cerca = k in ("casas", "calado")
        (C if cerca else A)[k + "_vb"], (C if cerca else A)[k + "_ib"] = q
        (detalle if cerca else meta)["clases"][k] = dict(lo=p.min(0).round(2).tolist(), hi=p.max(0).round(2).tolist(), tris=len(m.T))
    if not A:
        return
    os.makedirs(SALE, exist_ok=True)
    meta["cerca"] = bool(C)
    b = guarda(os.path.join(SALE, "%d_%d_c.pack" % t), detalle, C) if C else 0
    b += guarda(os.path.join(SALE, "%d_%d.pack" % t), meta, A)
    print("%d_%d: %d casas, %s triangulos, %.1f MB, %.1f s" % (*t, nc, " + ".join("%d" % len(m.T) for m in (G, M, F, Q)) + " + %d plantas" % (len(V) // 8), b / 1e6, time.time() - t0), flush=True)


def baja():
    """Los hilos, con poca prioridad: el ordenador es de otro."""
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    sys.stdout.reconfigure(encoding="utf-8")


Z_ = None


def en_hilo(t):
    global Z_
    Z_ = Z_ or Terreno()
    try:
        una(t, Z_)
    except Exception as e:                                               # una tesela mala no deja sin las demas
        import traceback
        print("MAL %d_%d: %r" % (*t, e), traceback.format_exc()[-600:], flush=True)
        return t
    return None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    pide = [tuple(map(int, a.rsplit("_", 1) if a.count("_") == 1 else a.split("_"))) for a in sys.argv[1:]]
    if not pide:
        hay = set()
        for c in ("calzadas", "edificios"):
            d = os.path.join(DATOS, c)
            hay |= {tuple(map(int, f[:-5].split("_"))) for f in (os.listdir(d) if os.path.isdir(d) else []) if f.endswith(".json")}
        yo = os.path.getmtime(os.path.abspath(__file__))

        def vieja(t):
            f = os.path.join(SALE, "%d_%d.pack" % t)
            if not os.path.isfile(f):
                return True
            m = os.path.getmtime(f)
            return yo > m or any(os.path.isfile(p) and os.path.getmtime(p) > m for p in [os.path.join(DATOS, c, "%d_%d.%s" % (*t, "bin" if c == "terreno" else "json")) for c in ("calzadas", "aceras", "edificios", "terreno", "marcas")] + [os.path.join(os.path.dirname(SALE), "frentes", "%d_%d.json" % t), os.path.join(os.path.dirname(SALE), "letreros", "%d_%d.json" % t), os.path.join(DATOS, "arboles", "%d_%d.json" % t), os.path.join(AQUI, "verdes.py")])
        pide = sorted((t for t in hay if vieja(t)), key=lambda t: (t[0] * L + 125 - 125) ** 2 + (t[1] * L + 125 + 125) ** 2)
    if len(pide) > 2:
        from multiprocessing import Pool
        with Pool(4, baja) as P:
            mal = [t for t in P.imap_unordered(en_hilo, pide) if t]
    else:
        mal = [t for t in map(en_hilo, pide) if t]
    if mal:
        print("SIN HACER:", mal)
    lista = sorted(tuple(map(int, f[:-5].split("_"))) for f in os.listdir(SALE) if f.endswith(".pack") and not f.endswith("_c.pack"))
    p = os.path.join(os.path.dirname(SALE), "indice.json")
    with open(p + ".nuevo", "w", encoding="utf-8") as f:
        json.dump(dict(lado=L, inicio_web=INICIO_WEB, teselas=lista, hechas=time.strftime("%Y-%m-%d %H:%M:%S")), f)
    os.replace(p + ".nuevo", p)
    print("teselas:", len(lista))


if __name__ == "__main__":
    main()
