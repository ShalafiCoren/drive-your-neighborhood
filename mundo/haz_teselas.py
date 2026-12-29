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
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys
import time

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
import shapely.ops  # noqa: E402
from scipy import ndimage
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), _JUEGO + "/pipeline/lib"]
import pack  # noqa: E402
import types
import playa  # noqa: E402
import patios  # noqa: E402
try:                                                                     # los sitios que todos reconocen, hechos a mano (barrio-sitios)
    import sitios  # noqa: E402
except ImportError:
    sitios = None
import verdes  # noqa: E402
from piezas import *  # noqa: E402,F401,F403                          # lo comun, las casas y las tapias son de barrio-casas
from piezas import AQUI, DATOS, SALE  # noqa: E402,F401
from casas import *  # noqa: E402,F401,F403
from tapias import *  # noqa: E402,F401,F403
INICIO_WEB = {"x": 392.8, "y": -458.4, "rumbo": 122.9}                                   # donde se sale en la web: la avenida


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


TESELA = [None]                                                           # la que se esta haciendo


def calles_medidas(que):
    """Lo de datos\\calles\\*.json: calles medidas de punta a punta (barrio-miradas). Y lo de datos\\calles_supuestas\\<tesela>.json: las demas, vestidas con tramos de las medidas; de esas, solo las de la tesela que se hace y sus vecinas."""
    if not hasattr(calles_medidas, "l"):
        calles_medidas.l, d = [], os.path.join(DATOS, "calles")
        for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if n.endswith(".json"):
                with open(os.path.join(d, n), encoding="utf-8") as f:
                    calles_medidas.l.append(json.load(f))
        calles_medidas.t, calles_medidas.s = None, []
    if calles_medidas.t != TESELA[0]:
        calles_medidas.t, calles_medidas.s = TESELA[0], []
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                f_ = os.path.join(DATOS, "calles_supuestas", "%d_%d.json" % (TESELA[0][0] + i, TESELA[0][1] + j)) if TESELA[0] else ""
                if os.path.isfile(f_):
                    with open(f_, encoding="utf-8") as f:
                        calles_medidas.s += json.load(f)
    return [q for c in calles_medidas.l + calles_medidas.s if isinstance(c, dict) for q in c.get(que) or [] if isinstance(q, dict)]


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


def culebra(k):
    """Cuanto serpentea una raya: los grados que gira de mas respecto a un giro seguido."""
    n = max(3, int(k.length / 1.5))
    p = np.array([k.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)])
    d = np.diff(np.unwrap(np.arctan2(*np.diff(p, axis=0).T[::-1])))
    d = np.where(np.abs(d) < .006, 0, d)
    return math.degrees(np.abs(d).sum() - abs(d.sum()))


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
                if g.length > 4 and culebra(g) > 4.:                      # mal seguida en la foto aerea: mejor sin raya
                    continue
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
    pat = patios.de(t, resto, lee)                                        # detras de las tapias, baldosa, hormigon o grava
    if pat:
        resto = shapely.set_precision(resto, .002).buffer(0).difference(unary_union([g for g, *_ in pat])).buffer(0)
    for g, k, sem, ex in pat:
        pon_suelo(M, Z, trocea(g, x0, y0, 10.), True, ACERA, k, sem, None, ex)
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


def una(t, Z):
    t0 = time.time()
    TESELA[0] = tuple(t)
    G, M, F, Q, V = Malla(), Malla(), Malla(), Malla(), []
    suelo(G, M, Z, t)
    nc = edificios(M, F, Q, Z, t)
    tapias(M, Q, F, V, Z, t)
    letreros(M, F, Z, t)
    anuncios(M, F, Z, t)
    en_obras(M, F, Q, Z, t)
    if sitios:
        sitios.pon(M, F, Q, Z, t, G)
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
    verdes.rotondas(V, Z, t, unary_union([pol(q["poligono"]) for i in (-1, 0, 1) for j in (-1, 0, 1) for q in lee("aceras", (t[0] + i, t[1] + j)) or [] if q.get("tipo") == "isleta"] or [Polygon()]).buffer(.05), Azar("rotonda %d %d" % t), sitios.dentro if sitios else None)
    if sitios:                                                            # fuera las que caen en un sitio hecho a mano; dentro, las suyas
        sitios.siembra(V, Z, t)
    verdes.brotes(V, Z, t, unary_union([pol(q["poligono"]) for q in lee("calzadas", t) or [] if q.get("firme") != "tierra"] or [Polygon()]), unary_union([pol(q["poligono"]) for q in lee("aceras", t) or [] if q.get("tipo") not in ("mediana", "isleta")] or [Polygon()]),
                  (lee_de(os.path.join(os.path.dirname(SALE), "frentes"), t) or {}).get("frentes", []), Azar("brote %d %d" % t))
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
        yo = max(os.path.getmtime(os.path.join(AQUI, q)) for q in ("haz_teselas.py", "piezas.py", "casas.py", "tapias.py", "moldes.py", "patios.py", "fachadas.py", "torres.py", "../casas/vistazo.json"))

        def vieja(t):
            f = os.path.join(SALE, "%d_%d.pack" % t)
            if not os.path.isfile(f):
                return True
            m = os.path.getmtime(f)
            return yo > m or any(os.path.isfile(p) and os.path.getmtime(p) > m for p in [os.path.join(DATOS, c, "%d_%d.%s" % (*t, "bin" if c == "terreno" else "json")) for c in ("calzadas", "aceras", "edificios", "terreno", "marcas")] + [os.path.join(os.path.dirname(SALE), "frentes", "%d_%d.json" % t), os.path.join(os.path.dirname(SALE), "letreros", "%d_%d.json" % t), os.path.join(DATOS, "arboles", "%d_%d.json" % t), os.path.join(DATOS, "calles_supuestas", "%d_%d.json" % t), os.path.join(AQUI, "verdes.py")]) or bool(sitios and sitios.fecha(t) > m)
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