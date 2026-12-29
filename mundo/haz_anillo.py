# -*- coding: utf-8 -*-
"""Las teselas lejanas (de 1,2 a 4 km): de los datos por coronas (..\\datos\\corona, y si no ..\\datos) a lo que pinta y a lo que pisa el coche fuera del barrio.

    python -I haz_anillo.py [tx_ty ...] [--corona 1] [--corona 2] [--hilos 4] [--prueba CARPETA]
        --prueba CARPETA    lo deja en mundo\\CARPETA en vez de en mundo (vale con teselas de cerca, para comparar)
Al acabar escribe indice_lejos.json: el juego solo carga las que estan en esa lista.

Salen, por tesela, dos ficheros que lee el juego (src/barrio/anillo_nucleo.ts los abre). Las tablas de u16 van en planos y como diferencia con la fila de antes (filas16), las de u8 igual (filas).
  anillo\\<tx>_<ty>.pack          lo que se ve
    p_xy   u16 x 2  puntos de las aceras y medianas: metros * 128, desde 128 m antes de la esquina; la altura la pone el juego con z
    p_m    u8       de que es cada punto: PLANO
    p_i    u16 x 3  triangulos: cuantos puntos nuevos se llevan vistos menos el punto (0 = uno nuevo)
    b_xy   u16 x 2  bordillos: lineas con la calzada a la derecha; b_n, cuantos puntos lleva cada una
    r_xy   u16 x 4  rayas pintadas, de punto a punto; r_q  u16 x 3: metros desde que empezo la raya * 100, ancho en cm, y pinta | salta << 8 en cuartos de metro (0 = continua)
    m_p    u16 x 4  paredes, de p a q con la calle a la derecha: salto desde el q de antes hasta p, y de p a q (sin diferencia de filas). Metros * 128, desde 128 m antes de la esquina
    m_z    u16 x 6  de cada una: alto en p sobre su base, alto en q sobre el de p, lo que baja de la base (clase 2 y 3: lo que mide de alto), base = donde vale cero la v, color 565, y lo de su clase: 0, donde empieza la u; 1, lo que mide el pretil. Metros * 128, la base sobre zb
    m_b    u8 x 7   material, semilla, largo de la pared entera en cuartos de metro (0: el suyo), plantas + fachada << 4, alto de una planta en cm / 2, luz, clase
                    clase: 0 pared; 1 pared con pretil (lleva su canto y su cara de dentro); 2 tapia de dos caras que sigue al suelo; 3 canto de tejado
    t_c    u16 x 4  caras de arriba: altura de su primera esquina, lo que sube por metro hacia el este y hacia el norte (i16 / 8192), color
    t_b    u8 x 4   de cada una: material, semilla, esquinas, triangulos; t_v, u16 x 2, las esquinas; t_i, u8 x 3, los triangulos
    v      u8 x 8   plantas: x, y (u16, metros * 256), alto y copa en decimetros, especie (plantas\\especies.json), tono
    foto   webp de 512, norte arriba; debajo de casas, calles y aceras va borrada
    meta.huertos    arboles en filas: p, contorno; e, especie; r, rumbo de la fila; f y a, metros entre filas y entre arboles; h y c, alto y copa; l, parte que no falta; o, un punto con arbol
  anillo_suelo\\<tx>_<ty>.pack    lo que pisa. La vista usa tambien z y a_*: la calzada se pinta sobre la malla, con su borde
    z      malla de alturas de 126 x 126 cada 2 m: u16, zb + z / 128 (diferencias())
    a_xy   u16 x 2  anillos de la calzada con firme, con cuatro metros de mas por cada lado; a_n, puntos de cada uno (sin repetir el primero); a_h, u8, cm que levanta la acera en el lado que empieza en ese punto
    u      u8       251 x 251, cada metro: que hay, numero de fila de u_t (la calzada con firme no esta aqui: la dice a_xy)
    u_t    u8 x 4   uso (USOS), rumbo de las filas (256 = media vuelta), metros entre filas * 10, tono
    w_xy   u16 x 2  muros con los que se choca, en cadenas con lo libre a la derecha; w_n, puntos de cada una; w_k, u8 x 2, clase (haz_suelo.MUROS) y alto en decimetros del lado que empieza en ese punto
    o_xy   u16 x 2  palmeras, farolas...; o_k, u8 x 3: radio en cm, alto en decimetros, tipo (meta.tipos)
    puentes f32 x 8 x0 y0 z0 x1 y1 z1 medio lados
"""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
AQUI = os.path.dirname(os.path.abspath(__file__))
CASA = os.path.dirname(AQUI)
sys.path[:0] = [AQUI, os.path.join(CASA, "guiones"), _JUEGO + "/pipeline/lib"]
import comun as c  # noqa: E402  (de paso baja la prioridad)
import haz_suelo as hs  # noqa: E402
import sitios  # noqa: E402
import hashlib
import io
import json
import math
import time

import numpy as np
import shapely
from PIL import Image
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

import pack  # noqa: E402

L, NZ, BORDILLO, E = 250., 126, .14, 128                     # E: puntos por metro
PLANO = {"asfalto": 0, "tierra": 1, "hormigon": 2, "adoquin": 3, "baldosa_gris": 10, "baldosa_roja": 11, "mediana": 12, "isleta": 13}
ENLUCIDO, TEJA, AZOTEA, TAPIA, SETO, METAL, BREZO, BLOQUE, CHAPA, PLASTICO, HORMIGON, LAMAS, CANTO, TABLERO, PINTURA, BIONDA, ALAMBRE = range(17)      # materiales de la obra (anillo.wgsl)
LISA, CHALET, PATIO, PISOS, TIENDA, NAVE, OFICINA = range(7)                          # clases de fachada
PAREDES = [("#f1ead9", 60), ("#f4ecda", 12), ("#ebe0c8", 9), ("#ead3b2", 5), ("#e3e5e3", 4), ("#dcb878", 3), ("#d8c6bd", 3), ("#e9c9a4", 3), ("#cdbba6", 2), ("#c9a08a", 1)]
TEJAS = [("#9b7f69", 60), ("#946f59", 24), ("#b38361", 10), ("#a45a4c", 6)]


def rgb(h):
    h = str(h).lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) if len(h) == 6 else (200, 195, 188)


def tono(q, k):
    return tuple(max(0, min(255, int(v * k))) for v in q)


class Azar:
    """Siempre el mismo para la misma clave."""

    def __init__(self, clave):
        self.r = np.random.default_rng(int(hashlib.md5(str(clave).encode()).hexdigest()[:12], 16))

    def __call__(self, a=0., b=1.):
        return a + (b - a) * float(self.r.random())

    def uno(self, l):
        return l[int(self.r.integers(len(l)))]

    def peso(self, l):
        q = self() * sum(w for _, w in l)
        for v, w in l:
            q -= w
            if q <= 0:
                return v
        return l[0][0]


class Datos:
    """Las capas de una tesela: las de datos\\corona y, si no estan, las del centro."""

    def __init__(self):
        self.g, self.fincas, self.foto, self.puentes, self.red, self.valla, self.bajos, self.ejes, self.vial = {}, None, None, None, None, None, None, None, Polygon()

    def ruta(self, capa, t, fin=".json"):
        for r in (os.path.join(c.DATOS, "corona"), c.DATOS):
            f = os.path.join(r, capa, "%d_%d%s" % (*t, fin))
            if os.path.isfile(f):
                return f

    def capa(self, capa, t):
        k = (capa, t)
        if k not in self.g:
            if len(self.g) > 200:
                self.g.clear()
            f = self.ruta(capa, t)
            d = c.lee_json(f) if f else None
            self.g[k] = d.get(capa) or d.get("lista") or [] if isinstance(d, dict) else d
        return self.g[k]

    def cerca(self, capa, t):
        for j in (-1, 0, 1):
            for i in (-1, 0, 1):
                yield from self.capa(capa, (t[0] + i, t[1] + j)) or ()


def sobra(e):
    """Un edificio que no se levanta: lo hace un sitio modelado (sitios.py), o cae dentro de la base (datos\\corona\\base.json), donde no hay nada."""
    if not hasattr(sobra, "base"):
        f = os.path.join(c.DATOS, "corona", "base.json")
        sobra.base = unary_union([pol(a) for a in c.lee_json(f)["valla"]]) if os.path.isfile(f) else Polygon()
        shapely.prepare(sobra.base)
    return sitios.sobra(e["id"]) or any(sobra.base.intersects(g) and g.intersection(sobra.base).area > .15 * g.area for g in (pol(p["poligono"]) for p in e["partes"]))


def pol(a):
    if not a:
        return Polygon()
    if isinstance(a[0][0], (int, float)):
        a = [a]
    g = Polygon(a[0], [h for h in a[1:] if len(h) > 2]) if len(a[0]) > 2 else Polygon()
    if g.is_valid:
        return g
    g = shapely.make_valid(g)
    return unary_union([q for q in getattr(g, "geoms", [g]) if q.geom_type in ("Polygon", "MultiPolygon")])


def partes(g):
    return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 1e-3]


# ---------------------------------------------------------------- terreno
class Terreno:
    """La altura del suelo en cualquier punto: la malla de 2 m de cada tesela. Si una tesela aun no la tiene, sale del terreno de 1 m, alisado."""

    def __init__(self, D):
        self.D, self.m, self.c, self.tif = D, {}, {}, None

    def cruda(self, t):
        if t not in self.c:
            if len(self.c) > 60:
                self.c.clear()
            f = self.D.ruta("terreno", t, ".bin")
            z = np.fromfile(f, "<f4") if f else None
            self.c[t] = z.reshape(NZ, NZ).astype("f8") if z is not None and z.size == NZ * NZ else self.basta(t)
        return self.c[t]

    def malla(self, t):
        if t not in self.m:
            if len(self.m) > 60:
                self.m.clear()
            self.m[t] = self.sin_terraplen(t, self.sin_puentes(t, self.cruda(t)))
        return self.m[t]

    def sin_puentes(self, t, z):
        """Lo que el laser vio del tablero no es suelo: ahi va lo de debajo."""
        x0, y0 = t[0] * L, t[1] * L
        for q in puentes(self.D):
            v = q["p"]
            if v[:, 0].max() < x0 - 9 or v[:, 0].min() > x0 + L + 9 or v[:, 1].max() < y0 - 9 or v[:, 1].min() > y0 + L + 9:
                continue
            X, Y = np.meshgrid(x0 + np.arange(NZ) * 2., y0 + np.arange(NZ) * 2.)
            P = shapely.points(X, Y)
            g = LineString(v)
            s_, d = shapely.line_locate_point(g, P), shapely.distance(g, P)
            m = (d < q["w"] + 1.2) & (s_ > .8) & (s_ < g.length - .8)
            if m.any():
                z = z.copy()
                z[m] = np.minimum(z[m], np.interp(s_[m], q["s"], q["suelo"]))
        return z

    def sin_terraplen(self, t, z):
        """La calle que pasa por debajo de un puente corta el terraplen: su perfil de punta a punta, y a los lados un talud."""
        x0, y0 = t[0] * L, t[1] * L
        for g, w, s_, h in bajos(self.D, self):
            a, b, c_, d = g.bounds
            if a > x0 + L + 16 or c_ < x0 - 16 or b > y0 + L + 16 or d < y0 - 16:
                continue
            X, Y = np.meshgrid(x0 + np.arange(NZ) * 2., y0 + np.arange(NZ) * 2.)
            P = shapely.points(X, Y)
            u, d = shapely.line_locate_point(g, P), shapely.distance(g, P)
            m = d < w + 14
            if not m.any():
                continue
            p, k, f = np.interp(u, s_, h), np.clip(np.minimum(u, g.length - u) / 6, 0, 1), np.maximum(0, d - w)
            n = np.minimum(z, p + f * .7)
            n = np.where(d < w + 3, np.maximum(n, p - f * .7), n)
            for q in puentes(self.D):                                     # la calle de arriba, fuera de su tablero, sigue sobre su terraplen
                v = q["p"]
                if np.hypot(*(v[0] - (x0 + 125, y0 + 125))) > 330:
                    continue
                for e, o in ((v[0], v[0] - v[1]), (v[-1], v[-1] - v[-2])):
                    o = o / np.hypot(*o)
                    a_, b_ = (X - e[0]) * o[0] + (Y - e[1]) * o[1], np.abs((X - e[0]) * o[1] - (Y - e[1]) * o[0])
                    m &= ~((a_ > -.6) & (a_ < 22) & (b_ < q["w"] + 1.6) & (d > w))
            z = np.where(m, z + (n - z) * k, z)
        return z

    def basta(self, t):
        import rasterio
        from rasterio.windows import Window
        from scipy.ndimage import gaussian_filter
        if self.tif is None:
            self.tif = rasterio.open(os.path.join(c.BAJADO, "lidar", "listo", "terreno_1m_9x9km.tif"))
        X0, Y1, M = c.R3[0] - c.E0, c.R3[3] - c.N0, 12
        a = self.tif.read(1, window=Window(int(t[0] * L - X0 - M), int(Y1 - (t[1] + 1) * L - M), 250 + 2 * M, 250 + 2 * M), boundless=True, fill_value=-99).astype("f4")
        w = gaussian_filter((a > -50).astype("f4"), 1.8)
        a = np.where(w > .02, gaussian_filter(np.where(a > -50, a, 0), 1.8) / np.maximum(w, 1e-3), .3)[::-1]
        u = np.arange(NZ) * 2 + M - .5                                    # los puntos del tif estan en medio de su metro
        i = u.astype(int)
        k = u - i
        b = a[:, i] * (1 - k) + a[:, i + 1] * k
        return (b[i] * (1 - k)[:, None] + b[i + 1] * k[:, None]).astype("f8")

    def __call__(self, x, y, malla=None):
        x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
        z, a, b = np.zeros(len(x)), np.floor(x / L).astype(int), np.floor(y / L).astype(int)
        for t in set(zip(a.tolist(), b.tolist())):
            m = (a == t[0]) & (b == t[1])
            Z, u, v = (malla or self.malla)(t), (x[m] - t[0] * L) / 2, (y[m] - t[1] * L) / 2
            i, j = np.minimum(u.astype(int), NZ - 2), np.minimum(v.astype(int), NZ - 2)
            u, v = u - i, v - j
            z[m] = (Z[j, i] * (1 - u) + Z[j, i + 1] * u) * (1 - v) + (Z[j + 1, i] * (1 - u) + Z[j + 1, i + 1] * u) * v
        return z

    def uno(self, x, y):
        return float(self(x, y)[0])


def puentes(D):
    """Los puentes de datos\\corona\\puentes.json: p, el eje; s, metros a lo largo; z, cota del tablero; suelo, la de debajo; w, medio ancho."""
    if D.puentes is None:
        f, D.puentes = os.path.join(c.DATOS, "corona", "puentes.json"), []
        for q in c.lee_json(f)["puentes"] if os.path.isfile(f) else ():
            p = np.array(q["linea"], float)
            D.puentes.append(dict(p=p, s=np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))], z=np.array(q["z"], float), suelo=np.array(q["suelo"], float), w=float(q["ancho"]) / 2 + (.9 if q["tipo"] in ("motorway", "trunk") else .5), tipo=q["tipo"], uno=bool(q.get("sentido_unico"))))
    return D.puentes


def bajos(D, Z):
    """Las calles que pasan por debajo de un puente: [(linea, medio ancho, metros, cotas)]. Van de una punta a otra del terraplen, por donde vio el laser el suelo bajo cada tablero."""
    if D.bajos is not None:
        return D.bajos
    D.bajos = []
    T = c.lee_json(os.path.join(c.DATOS, "red.json"))["tramos"]
    G, sale = [LineString(q["linea"]) for q in T], {}
    for i, q in enumerate(T):
        sale.setdefault(q["a"], []).append(i), sale.setdefault(q["b"], []).append(i)
    arbol, B = shapely.STRtree(G), puentes(D)
    ejes = [LineString(b["p"]) for b in B]

    def cruce(g, e):
        """Donde cruza una calle un puente: (metros por la calle, metros por el puente, seno); nada si van a la par o solo se tocan en la punta."""
        x = [p for p in shapely.get_parts(g.intersection(e)) if p.geom_type == "Point"]
        if not x:
            return None
        u, v = g.project(x[0]), e.project(x[0])
        a, b = [np.subtract(*[q.interpolate(k).coords[0] for k in (min(q.length, r + 1), max(0, r - 1))]) for q, r in ((g, u), (e, v))]
        n = abs(a[0] * b[1] - a[1] * b[0]) / (np.hypot(*a) * np.hypot(*b) + 1e-9)
        return (u, v, n) if n > .3 and .5 < v < e.length - .5 else None

    def sigue(v, i, nodo, falta):
        """Alarga la calle por donde sigue mas recta."""
        while falta > 0:
            d, m = np.subtract(v[-1], v[-2]), (.3, None)
            for j in sale.get(nodo, ()):
                if j == i:
                    continue
                l = T[j]["linea"] if T[j]["a"] == nodo else T[j]["linea"][::-1]
                e = np.subtract(l[1], l[0])
                k = float(d @ e) / (np.hypot(*d) * np.hypot(*e) + 1e-9)
                if k > m[0]:
                    m = (k, j, l)
            if m[1] is None:
                break
            i, l = m[1], m[2]
            nodo = T[i]["b"] if T[i]["a"] == nodo else T[i]["a"]
            v += l[1:]
            falta -= G[i].length
        return v
    hechos = []                                                          # los cruces que ya tienen perfil: una autovia pasa por debajo de varios
    for e in ejes:
        for i in arbol.query(e, predicate="intersects"):
            k = cruce(G[i], e)
            if not k or any(math.dist(G[i].interpolate(k[0]).coords[0], q) < 3 for q in hechos):
                continue
            v = sigue(list(map(list, T[i]["linea"])), i, T[i]["b"], 90)
            v = sigue(v[::-1], i, T[i]["a"], 90)
            g = LineString(v)
            x = []
            for b, e2 in zip(B, ejes):
                k = cruce(g, e2)
                if k:
                    x.append((k[0], float(np.interp(k[1], b["s"], b["suelo"])), b["w"] / k[2]))
            u0 = g.project(G[i].intersection(e).centroid)
            x = sorted(q for q in x if abs(q[0] - u0) < 60)
            hechos += [g.interpolate(q[0]).coords[0] for q in x]
            a, z = x[0][0] - x[0][2], x[-1][0] + x[-1][2]
            punta = []
            for u, s_, h in ((a, -1, x[0][1]), (z, 1, x[-1][1])):         # donde el terreno vuelve a la cota de la calle
                k = np.arange(8, 46.)
                w = np.clip(u + s_ * k, 0, g.length)
                q = shapely.get_coordinates(shapely.line_interpolate_point(g, w))
                q = Z(q[:, 0], q[:, 1], Z.cruda)
                m = int(np.argmin(np.abs(q - h) + .04 * k))
                punta.append((float(w[m]), float(q[m])))
            p = [punta[0], *[(q[0], q[1]) for q in x], punta[1]]
            p = [q for n, q in enumerate(p) if not n or q[0] > p[n - 1][0] + .5]
            if len(p) < 2:
                continue
            u = np.arange(p[0][0], p[-1][0] + .01, 1.)
            h = np.interp(u, *zip(*p))
            k = np.ones(9) / 9
            h[4:-4] = np.convolve(h, k, "valid") if len(h) > 9 else h[4:-4]      # sin esquinas en el perfil
            D.bajos.append((shapely.ops.substring(g, u[0], u[-1]) if hasattr(shapely, "ops") else __import__("shapely.ops").ops.substring(g, u[0], u[-1]), max(float(T[i]["ancho"]), 3.) / 2 + 1., u - u[0], h))
    return D.bajos


def quitamiedos(O, D, Z, t, calzada, marco):
    """La bionda de las autovias, a los dos lados de cada calzada; se corta donde entra un ramal."""
    if D.red is None:
        D.red = [(LineString(q["linea"]), float(q["ancho"])) for q in c.lee_json(os.path.join(c.DATOS, "red.json"))["tramos"] if q["tipo"] in ("motorway", "motorway_link", "trunk") and len(q["linea"]) > 1]
    r = []
    fuera = unary_union([calzada.buffer(.45), *[LineString(q["p"]).buffer(q["w"] + 2) for q in puentes(D) if abs(q["p"][0, 0] - marco.centroid.x) < 400 and abs(q["p"][0, 1] - marco.centroid.y) < 400]])      # sobre un tablero ya hay pretil
    alrededor = marco.buffer(30)
    for g, w in D.red:
        if not g.intersects(alrededor):
            continue
        for lado in (1, -1):
            o = g.offset_curve(lado * (w / 2 + .75)).difference(fuera).intersection(marco).simplify(.05)
            for p in shapely.get_parts(o):
                if p.geom_type != "LineString" or p.length < 9:
                    continue
                v = np.array(p.segmentize(8.).coords)
                z = Z(v[:, 0], v[:, 1])
                s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(v, axis=0).T))]
                for a, b, za, zb, u in zip(v[:-1], v[1:], z[:-1], z[1:], s_):
                    O.muro(a, b, za + .75, zb + .75, .80, za, 2, BIONDA, int(u / 4 % 1 * 255), (166, 170, 172))
                r.append((p, .75, 1))
    return r


def valla(O, D, Z, marco):
    """La valla de la base: alambre de dos metros y medio, sin puerta. Dentro solo hay llanura y pista (datos\\corona\\base.json)."""
    if D.valla is None:
        f = os.path.join(c.DATOS, "corona", "base.json")
        T = [(LineString(q["linea"]), float(q["ancho"])) for q in c.lee_json(os.path.join(c.DATOS, "red.json"))["tramos"] if len(q["linea"]) > 1]
        D.valla = []
        for a in c.lee_json(f)["valla"] if os.path.isfile(f) else ():
            g = pol(a)
            g = g.difference(unary_union([q.buffer(w / 2 + .9) for q, w in T if q.intersects(g)] or [Polygon()]))      # la calle que va pegada por fuera se queda fuera; la valla la rodea y sigue cerrada
            D.valla.append(LineString(max(partes(g), key=lambda q: q.area).simplify(.05).exterior.coords))
    r = []
    for g in D.valla:
        for p in shapely.get_parts(g.intersection(marco)):
            if p.geom_type != "LineString" or p.length < .05:
                continue
            v = np.array(p.segmentize(9.).coords)
            z = Z(v[:, 0], v[:, 1])
            for a, b, za, zb in zip(v[:-1], v[1:], z[:-1], z[1:]):
                O.muro(a, b, za + 2.6, zb + 2.6, 2.75, za, 2, ALAMBRE, 0, (150, 153, 152))
            r.append((p, 2.6, 0, True))
    return r


def tableros(O, D, Z, t):
    """Los tableros que empiezan en la tesela: lo que se ve va a O y vuelve lo que se pisa, 8 numeros por trozo (anillo_suelo.ts, puentes)."""
    r = []

    def otro(q, x, y, z, mas=0.):
        """Ese punto cae en otro tablero, o a menos de `mas` metros por delante de el: ahi no hay pretil."""
        for b in puentes(D):
            if b is q or np.hypot(b["p"][0, 0] - x, b["p"][0, 1] - y) > 200:
                continue
            for a, e, h in zip(b["p"][:-1], b["p"][1:], b["z"]):
                l = float(np.hypot(*(e - a)))
                u, n = float((x, y) @ (e - a) - a @ (e - a)) / l, abs((x - a[0]) * (e - a)[1] - (y - a[1]) * (e - a)[0]) / l
                if -mas - (2.6 if mas == 0 else 0) < u < l + mas + (2.6 if mas == 0 else 0) and n < b["w"] and abs(z - h) < 2:
                    return True
        return False
    for q in puentes(D):
        p, w = q["p"], q["w"]
        if (math.floor(p[0, 0] / L), math.floor(p[0, 1] / L)) != tuple(t):
            continue
        u0, u1 = (p[0] - p[1]) / np.hypot(*(p[1] - p[0])), (p[-1] - p[-2]) / np.hypot(*(p[-1] - p[-2]))
        e0, e1, s_, T = p[0] + u0 * 2.6, p[-1] + u1 * 2.6, q["s"], q["s"][-1]
        z0, z1 = Z.uno(*e0), Z.uno(*e1)
        baja = min(14., T / 2)
        z = q["z"] + (z0 - q["z"][0]) * np.clip(1 - s_ / baja, 0, 1) + (z1 - q["z"][-1]) * np.clip(1 - (T - s_) / baja, 0, 1)      # en las puntas, a la altura del terreno
        P, h = np.r_[[e0], p, [e1]], np.r_[z0, z, z1]
        n_ = []
        for i in range(len(P)):                                           # el lado, a escuadra con el eje en cada punto
            a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
            d = (b - a) / np.hypot(*(b - a))
            n_.append(np.array([d[1], -d[0]]))
        for i in range(len(P) - 1):
            a, b, na, nb = P[i], P[i + 1], n_[i], n_[i + 1]
            l = float(np.hypot(*(b - a)))
            u, k = (b - a) / l, (h[i + 1] - h[i]) / l
            alto = lambda x, y, m=0., a=a, u=u, k=k, z_=h[i]: z_ + k * ((x - a[0]) * u[0] + (y - a[1]) * u[1]) + m
            tira = lambda d0, d1, m, mat, col: O.cara(np.array([[a + na * d0, b + nb * d0, b + nb * d1], [a + na * d0, b + nb * d1, a + na * d1]])[:, ::-1], lambda x, y: alto(x, y, m), k * u[0], k * u[1], mat, 0, col)
            tira(-w, w, .012, TABLERO, (150, 147, 140))
            tira(-w, w, -.85, HORMIGON, (168, 163, 152))
            for d0 in ((-w + .75, w - .85) if q["tipo"] not in ("unclassified", "residential") else ()):
                tira(d0, d0 + .12, .03, PINTURA, (240, 239, 234))
            if not q["uno"] and l > 2.2 and q["tipo"] == "secondary":
                tira(-.05, .05, .03, PINTURA, (240, 239, 234))
            elif q["uno"] and i % 3 == 1 and q["tipo"] in ("motorway", "trunk"):
                tira(-.05, .05, .03, PINTURA, (240, 239, 234))
            for lado in (1, -1):
                A, B = a + na * w * lado, b + nb * w * lado
                if otro(q, *((A + B) / 2), h[i]):
                    continue
                for C, m_, s1 in ((A, na, -1), (B, nb, 1)):               # en las puntas se abre hacia fuera y hacia atras, como lo pisa el coche (suelo.ts, pretiles)
                    if i == (0 if s1 < 0 else len(P) - 2):
                        z_ = max(h[i], h[i + 1])
                        F_ = C + (m_ * lado + u * s1) * 3.5
                        if not any(otro(q, *v, z_, 9.) for v in (C, F_, (C + F_) / 2)):
                            baja_ = z_ + .95 - min(Z.uno(*F_), Z.uno(*C)) + .4
                            O.muro(C, F_, z_ + .95, z_ + .95, min(8., max(1.4, baja_)), z_, 2, HORMIGON, 0, (186, 181, 170))
                A, B, za, zb = (A, B, h[i], h[i + 1]) if lado > 0 else (B, A, h[i + 1], h[i])
                O.muro(A, B, za + .05, zb + .05, .95, za, 3, HORMIGON, 0, (178, 172, 160))
                O.muro(A, B, za + .95, zb + .95, .95, za, 2, HORMIGON, 0, (186, 181, 170))
            r.append([*a, h[i], *b, h[i + 1], w - .1, 3])
        if T > 30:                                                        # las pilas
            for f in ((.5,) if T < 50 else (.33, .67)):
                x, y = [float(np.interp(f * T, s_, p[:, k])) for k in (0, 1)]
                zt, zs = float(np.interp(f * T, s_, z)), float(np.interp(f * T, s_, q["suelo"]))
                i = int(np.searchsorted(s_, f * T))
                d = p[min(i, len(p) - 1)] - p[max(i - 1, 0)]
                O.caja(x, y, .45, w * .62, math.atan2(d[1], d[0]), zs - .6, zt - .84, HORMIGON, 0, (172, 166, 154))
    return r


def en_planos(a):
    """u16 -> todos los bytes bajos y luego todos los altos: asi gzip los aprieta."""
    b = np.ascontiguousarray(a, "<u2").view("u1").reshape(-1, 2)
    return np.concatenate([b[:, 0], b[:, 1]])


def diferencias(q):
    """Malla u16 como diferencia con lo que dicen la izquierda, abajo y el cruce."""
    q = q.astype("i4")
    d = q.copy()
    d[:, 1:] -= q[:, :-1]
    d[1:] -= q[:-1]
    d[1:, 1:] += q[:-1, :-1]
    d = d.astype("i2").astype("i4")
    return en_planos(((d << 1) ^ (d >> 31)).astype("u2"))                # el signo, abajo


def filas(a):
    """Filas de n numeros u16 u8: cada columna como diferencia con la fila de antes, y por planos."""
    a = np.ascontiguousarray(a)
    if not len(a):
        return np.zeros(0, "u1")
    b = a.view("u1").reshape(len(a), -1) if a.dtype != np.uint8 else a.reshape(len(a), -1)
    d = b.copy()
    d[1:] = b[1:] - b[:-1]
    return d.T.ravel()


def filas16(a):
    """Filas de n numeros u16: diferencia de 16 bits con la fila de antes, signo abajo, y por planos."""
    a = np.asarray(a, "i4")
    if not len(a):
        return np.zeros(0, "u1")
    a = a.reshape(len(a), -1)
    d = a.copy()
    d[1:] -= a[:-1]
    d = d.astype("i2").astype("i4")
    return en_planos((((d << 1) ^ (d >> 31)) & 0xffff).astype("u2").T.ravel())


def sueltos16(a):
    """Filas de numeros de 16 bits tal cual: signo abajo y por planos."""
    a = np.asarray(a, "i4").astype("i2").astype("i4")
    return en_planos((((a << 1) ^ (a >> 31)) & 0xffff).astype("u2").T.ravel()) if len(a) else np.zeros(0, "u1")


# ---------------------------------------------------------------- plano: calzadas y aceras
def casillas(Z, x0, y0, paso, falla):
    """Cuadros de `paso` metros, partidos en cuatro donde el suelo se separa mas de `falla` de lo recto; hasta tres metros."""
    n = int(round(L / paso))
    X, Y = [q.ravel() for q in np.meshgrid(x0 + np.arange(n) * paso, y0 + np.arange(n) * paso)]
    r, e = [], np.linspace(0, 1, 7)
    U, V = [q.ravel() for q in np.meshgrid(e, e)]
    while len(X):
        z = Z((X[:, None] + U * paso * .9999).ravel(), (Y[:, None] + V * paso * .9999).ravel()).reshape(len(X), 7, 7)
        a, b, c_, d = z[:, 0, 0], z[:, 0, 6], z[:, 6, 0], z[:, 6, 6]
        u, v = U.reshape(7, 7), V.reshape(7, 7)
        recto = a[:, None, None] * (1 - u) * (1 - v) + b[:, None, None] * u * (1 - v) + c_[:, None, None] * (1 - u) * v + d[:, None, None] * u * v
        parte = (np.abs(z - recto).max((1, 2)) > falla) & (paso > 4)
        r.append(shapely.box(X[~parte], Y[~parte], X[~parte] + paso, Y[~parte] + paso))
        paso /= 2
        X, Y = [np.concatenate([q[parte] + k * paso for k in ks]) for q, ks in ((X, (0, 1, 0, 1)), (Y, (0, 0, 1, 1)))]
    return np.concatenate(r)


def trocea(g, q):
    """En triangulos, cortado por las casillas `q`, para que sigan el terreno."""
    if g.is_empty:
        return np.zeros((0, 3, 2))
    shapely.prepare(g)
    q = q[shapely.intersects(g, q)]
    p = shapely.get_parts(shapely.intersection(g, q))
    p = p[(shapely.get_type_id(p) == 3) & (shapely.area(p) > 2e-3)]
    if not len(p):
        return np.zeros((0, 3, 2))
    q = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(p))).reshape(-1, 4, 2)[:, :3]
    a = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])
    q[a < 0] = q[a < 0][:, ::-1]
    return q[np.abs(a) > 1e-4]


def de_tierra(q, g):
    """Los centros de rotonda y las medianas anchas son tierra con su hierba, no hormigon."""
    return q.get("tipo") == "isleta" and g.area > 14 or q.get("tipo") in ("mediana", "isleta") and g.length > 0 and 2 * g.area / g.length > 1.5


def planas(D, t, marco):
    """Las superficies de la tesela por material: {material: geometria}."""
    G = {}
    for q in D.capa("calzadas", t) or ():
        G.setdefault(PLANO.get(q.get("firme"), 0), []).append(pol(q["poligono"]))
    for q in D.capa("aceras", t) or ():
        g = pol(q["poligono"])
        if not de_tierra(q, g):
            G.setdefault(PLANO.get(q.get("tipo"), 10), []).append(g)
    r = {}
    for k, l in G.items():
        g = unary_union(l)
        g = g.simplify(.03 if k < 10 else .05)
        g = g if g.is_valid else g.buffer(0)
        r[k] = g.intersection(marco)
    return r


def por_uso(v, i):
    """Los puntos en el orden en que se usan, y los triangulos como distancia al ultimo punto nuevo: casi todo son numeros pequenos."""
    i = i[np.lexsort((v[i].sum(1)[:, 0] // 400, v[i].sum(1)[:, 1] // 4800))] if len(i) else i
    nuevo, orden, r = np.full(len(v), -1), [], []
    for q in i.ravel():
        if nuevo[q] < 0:
            nuevo[q] = len(orden)
            orden.append(q)
            r.append(0)
        else:
            r.append(len(orden) - nuevo[q])
    return v[orden], np.array(r, "i4").reshape(-1, 3), np.array(orden, int)


def hace_plano(G, Z, x0, y0):
    P, M, I, basto = [], [], [], None
    for k in sorted(G):
        if k < 10 or G[k].is_empty:
            continue
        basto = casillas(Z, x0, y0, 25., .04) if basto is None else basto
        q = trocea(G[k], basto)
        if not len(q):
            continue
        v, i = np.unique(np.round((q.reshape(-1, 2) - (x0 - 128, y0 - 128)) * E).astype("i4"), axis=0, return_inverse=True)
        i = i.reshape(-1, 3)
        i = i[(i[:, 0] != i[:, 1]) & (i[:, 1] != i[:, 2]) & (i[:, 0] != i[:, 2])]
        v, i, _ = por_uso(v, i)
        P.append(v), M.append(np.full(len(v), k, "u1")), I.append(i)
    if not P:
        return np.zeros((0, 2), "i4"), np.zeros(0, "u1"), np.zeros((0, 3), "i4")
    return np.concatenate(P), np.concatenate(M), np.concatenate(I)


# ---------------------------------------------------------------- rayas pintadas
def bandas(g, banda, hueco, giro):
    """Segmentos que rellenan un poligono: atravesados a su lado largo, o al sesgo."""
    e = np.array(shapely.oriented_envelope(g).exterior.coords)[:4]
    a, b = e[1] - e[0], e[2] - e[1]
    if np.hypot(*a) < np.hypot(*b):
        a, b = b, a
    u = a / max(np.hypot(*a), 1e-6)
    d = np.array([u[0] * math.cos(giro) - u[1] * math.sin(giro), u[0] * math.sin(giro) + u[1] * math.cos(giro)])
    n = np.array([d[1], -d[0]])
    o, r, s = np.array([g.centroid.x, g.centroid.y]), g.length, []
    m = (np.array(g.exterior.coords) @ n)
    k0, k1, p = m.min(), m.max(), banda + hueco
    N = max(1, int(round((k1 - k0 + hueco) / p)))
    e0 = (k0 + k1) / 2 - (N - 1) * p / 2
    for k in range(N):
        w = o + n * (e0 + k * p - o @ n)
        for q in shapely.get_parts(LineString([w - d * r, w + d * r]).intersection(g)):
            if q.geom_type == "LineString" and q.length > .25:
                s.append((*q.coords[0], *q.coords[-1], 0., banda, 0, 0))
    return s


def rayas(D, t, marco):
    """[(x0, y0, x1, y1, s, ancho, pinta, salta)]"""
    S = []

    def linea(g, ancho, trazo):
        for p in shapely.get_parts(g.intersection(marco)):
            if p.geom_type != "LineString" or p.length < .2:
                continue
            v, s = np.array(p.simplify(.02).coords), 0.
            for a, b in zip(v[:-1], v[1:]):
                l = float(np.hypot(*(b - a)))
                S.append((*a, *b, s, ancho, *(trazo or (0, 0))))
                s += l
    for q in D.capa("marcas", t) or ():
        k = q["tipo"]
        if q.get("linea") and len(q["linea"]) > 1:
            linea(LineString(q["linea"]), float(q.get("ancho") or .1), q.get("trazo"))
        elif q.get("poligono"):
            g = pol(q["poligono"]).intersection(marco)
            for p in partes(g):
                b = float(q.get("ancho") or .5)
                S.extend(bandas(p, b, float((q.get("trazo") or [b, b])[1]) if k == "paso_cebra" else b * 1.6, math.pi / 2 if k == "paso_cebra" else math.pi / 4))
    return S


# ---------------------------------------------------------------- obra: casas y tapias
class Obra:
    """Paredes como registros que el juego levanta, y caras de arriba como planos con su contorno."""

    def __init__(self, x0, y0, zb):
        self.o, self.M, self.B, self.C, self.V, self.I, self.u = (x0 - 128., y0 - 128., zb), [], [], [], [], [], (0, 0)

    def q(self, v, i):
        """Las paredes, a 1,5 cm en planta y a 3 en alto: asi pesan un tercio menos."""
        k = 4 if i == 2 else 2
        return max(0, min(65535, int(round((v - self.o[i]) * 128 / k)) * k))

    def muro(self, p, q, za, zb, z0, base, clase, mat, sem, col, extra=0., W=0., fachada=0, h=0., luz=255):
        """Una pared, cortada en lo que cabe en 16 bits (de 127 m antes de la esquina a 383 detras) y en trozos de menos de 200 m. Una finca larga se sale: el numero daba la vuelta y pintaba un triangulo de medio kilometro."""
        dx, dy, t0, t1 = float(q[0] - p[0]), float(q[1] - p[1]), 0., 1.
        for v, d, o in ((float(p[0]), dx, self.o[0]), (float(p[1]), dy, self.o[1])):
            if abs(d) < 1e-9:
                if not o + 1 <= v <= o + 511:
                    return
                continue
            a, b = (o + 1 - v) / d, (o + 511 - v) / d
            t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
        if t0 >= t1:
            return
        l = math.hypot(dx, dy)
        n = max(1, math.ceil(l * (t1 - t0) / 200))
        if n == 1 and t0 == 0 and t1 == 1:
            return self.pared(p, q, za, zb, z0, base, clase, mat, sem, col, extra, W, fachada, h, luz)
        for k in range(n):
            a, b = t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n
            self.pared((p[0] + dx * a, p[1] + dy * a), (p[0] + dx * b, p[1] + dy * b), za + (zb - za) * a, za + (zb - za) * b, z0, base, clase, mat, sem, col, extra + l * a if clase == 0 else extra, W, fachada, h, luz)

    def pared(self, p, q, za, zb, z0, base, clase, mat, sem, col, extra=0., W=0., fachada=0, h=0., luz=255):
        """z0: abajo, o lo que mide si la clase es 2 o 3. extra: donde empieza la u (clase 0) o lo que mide el pretil (clase 1)."""
        x0, y0, x1, y1 = self.q(p[0], 0), self.q(p[1], 1), self.q(q[0], 0), self.q(q[1], 1)
        if x0 == x1 and y0 == y1:
            return
        self.M.append((x0 - self.u[0], y0 - self.u[1], x1 - x0, y1 - y0, self.q(za, 2) - self.q(base, 2), self.q(zb, 2) - self.q(za, 2), int(round(z0 * 128)) if clase >= 2 else self.q(base, 2) - self.q(z0, 2), self.q(base, 2), (int(col[0]) >> 3) << 11 | (int(col[1]) >> 2) << 5 | int(col[2]) >> 3, int(round(extra * 128))))
        self.B.append((mat, sem & 255, min(255, int(W * 4 + .5)), fachada & 255, max(0, min(255, int(h * 50 + .5))), luz, clase))
        self.u = (x1, y1)

    def cara(self, tr, z, a, b, mat, sem, col):
        """Triangulos (n, 3, 2) sobre el plano z(x, y) que sube a por metro hacia el este y b hacia el norte."""
        if not len(tr):
            return
        v, i = np.unique(np.round((tr.reshape(-1, 2) - self.o[:2]) * 64).clip(0, 32767).astype("i4") * 2, axis=0, return_inverse=True)
        if len(v) > 250:
            self.cara(tr[:len(tr) // 2], z, a, b, mat, sem, col), self.cara(tr[len(tr) // 2:], z, a, b, mat, sem, col)
            return
        i = i.reshape(-1, 3)
        i = i[(i[:, 0] != i[:, 1]) & (i[:, 1] != i[:, 2]) & (i[:, 0] != i[:, 2])]
        for k in range(0, len(i), 250):
            z0 = z(v[0, 0] / 128 + self.o[0], v[0, 1] / 128 + self.o[1])
            self.C.append((self.q(z0, 2), int(round(a * 8192)) & 65535, int(round(b * 8192)) & 65535, (int(col[0]) >> 3) << 11 | (int(col[1]) >> 2) << 5 | int(col[2]) >> 3, mat, sem & 255, len(v), len(i[k:k + 250])))
            self.V.append(v), self.I.append(i[k:k + 250])

    def caja(self, x, y, a, b, giro, z0, z1, mat, sem, col, tapa=None):
        """Caja de pie: medios lados a y b."""
        u, v = np.array([math.cos(giro), math.sin(giro)]), np.array([-math.sin(giro), math.cos(giro)])
        e = [np.array([x, y]) + u * i * a + v * j * b for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for k in range(4):
            self.muro(e[k], e[(k + 1) % 4], z1, z1, z0, z0, 0, mat, sem, col)
        self.cara(np.array([[e[0], e[1], e[2]], [e[0], e[2], e[3]]]), lambda x, y: z1, 0., 0., mat, sem, tapa or col)

    def tablas(self):
        m, b, t = np.array(self.M, "i4").reshape(-1, 10), np.array(self.B, "u1").reshape(-1, 7), np.array(self.C, "i4").reshape(-1, 8)
        s = m[:, :4].astype("i2").astype("i4")
        n = lambda l, k: np.concatenate(l) if l else np.zeros((0, k), "i4")
        return dict(m_p=sueltos16(s), m_z=filas16(m[:, 4:] & 0xffff), m_b=filas(b), t_c=filas16(t[:, :4]), t_b=filas(t[:, 4:].astype("u1")), t_v=filas16(n(self.V, 2)), t_i=n(self.I, 3).astype("u1").T.ravel())


def fachada_de(e, tipo, plantas, area):
    uso = e.get("uso") or ""
    if tipo == "medianera":
        return LISA
    if uso in ("industrial", "agriculture") or uso.startswith("commerce") and area > 700:
        return NAVE
    if uso.startswith("commerce"):
        return TIENDA
    if uso in ("office", "publicServices"):
        return OFICINA
    if plantas >= 3:
        return PISOS
    return CHALET if tipo == "calle" else PATIO


def aguas(g, tipo, eje, sube, pend, planos, base):
    """Los faldones de un tejado: [(direccion cuesta arriba, resta, pendiente)] y su base; la altura es base + el menor de pend * (p . d + resta)."""
    if planos:
        r = []
        for a, b, d in planos:
            w = max(.004, math.hypot(a, b))
            r.append((np.array([a, b]) / w if math.hypot(a, b) > .004 else sube, d / w, w))
        return r, 0.
    B = np.array(g.exterior.coords)
    a, b = B @ eje, B @ sube
    q = {"un_agua": [(sube, -b.min())], "dos_aguas": [(sube, -b.min()), (-sube, b.max())]}.get(tipo, [(sube, -b.min()), (-sube, b.max()), (eje, -a.min()), (-eje, a.max())])
    return [(d, k, pend) for d, k in q], base


def tejado(O, g, F, base, col, sem, lados, borde):
    """Faldones con su alero de 30 cm por los lados libres, y el canto."""
    tiras = []
    for (p, q), tipo in zip(zip(borde[:-1], borde[1:]), lados):
        W = math.hypot(*(q - p))
        if W < .3 or tipo == "medianera":
            continue
        u = (q - p) / W
        n = np.array([u[1], -u[0]])
        tiras.append(Polygon([p - u * .02, p + n * .3 - u * .02, q + n * .3 + u * .02, q + u * .02]))
    G = unary_union([g, *[q.buffer(0) for q in tiras]]).buffer(.03, join_style="mitre").buffer(-.03, join_style="mitre")
    x, y = g.centroid.x, g.centroid.y
    juntas = unary_union([LineString([p, q]) for (p, q), tipo in zip(zip(borde[:-1], borde[1:]), lados) if tipo == "medianera" and np.hypot(*(q - p)) > .05] or [Polygon()])
    alt = lambda p: base + min(w * (float(p[0] * d[0] + p[1] * d[1]) + k) for d, k, w in F)
    for i, (d, k, w) in enumerate(F):
        zona = G
        for j, (d2, k2, w2) in enumerate(F):
            if j == i:
                continue
            v, m = d2 * w2 - d * w, k2 * w2 - k * w
            l = np.hypot(*v)
            if l < 1e-6:
                continue
            v, m = v / l, m / l
            c0 = np.array([x, y]) - v * (float(np.array([x, y]) @ v) + m)
            s = np.array([-v[1], v[0]])
            zona = zona.intersection(Polygon([c0 - s * 500, c0 + s * 500, c0 + s * 500 + v * 900, c0 - s * 500 + v * 900]))
        for q in partes(zona):
            if q.area < .05:
                continue
            tr = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(q))).reshape(-1, 4, 2)[:, :3]
            a = (tr[:, 1, 0] - tr[:, 0, 0]) * (tr[:, 2, 1] - tr[:, 0, 1]) - (tr[:, 1, 1] - tr[:, 0, 1]) * (tr[:, 2, 0] - tr[:, 0, 0])
            tr[a < 0] = tr[a < 0][:, ::-1]
            O.cara(tr, lambda x_, y_: base + w * (x_ * d[0] + y_ * d[1] + k) + .05, w * d[0], w * d[1], TEJA, sem, col)
    for q in partes(G):                                                    # el canto: doce centimetros de teja y mortero
        e = np.array(shapely.orient_polygons(q).exterior.simplify(.02).coords)
        for a, b in zip(e[:-1], e[1:]):
            if math.hypot(*(b - a)) > .1 and (juntas.is_empty or juntas.distance(shapely.Point((a + b) / 2)) > .06):
                O.muro(a, b, alt(a) + .06, alt(b) + .06, .14, base, 3, CANTO, sem, tono(col, .82))
    return alt


def quiebros(p, q, F):
    """Donde cambia de faldon el tejado a lo largo de una pared: partes por uno, de 0 a 1."""
    s = {0., 1.}
    f = [(w * (float(p @ d) + k), w * float((q - p) @ d)) for d, k, w in F]
    for i in range(len(f)):
        for j in range(i):
            m = f[i][1] - f[j][1]
            if abs(m) > 1e-9:
                t = (f[j][0] - f[i][0]) / m
                if .02 < t < .98 and f[i][0] + f[i][1] * t <= min(a + b * t for a, b in f) + 1e-3:
                    s.add(t)
    return sorted(s)


def casas(O, D, Z, foto, t):
    """Las casas cuyo centro cae en la tesela."""
    n = 0
    for e in D.capa("edificios", t) or ():
        if sobra(e):
            continue
        r = Azar(e["id"])
        sem = int(r(0, 255))
        pared = rgb(e["color_pared"]) if e.get("color_pared") else rgb(r.peso(PAREDES))
        tipos = {}
        for q in e.get("fachadas") or ():
            tipos[q.get("parte", 0), q.get("lado")] = (q.get("tipo", "patio"), q.get("tapado"))
        area = sum(pol(p["poligono"]).area for p in e["partes"])
        pretil_ = r(.45, 1.0)
        suya = unary_union([pol(p["poligono"]) for p in e["partes"]]) if len(e["partes"]) > 1 else None
        if suya is not None:
            shapely.prepare(suya)
        color_teja = rgb(r.peso(TEJAS))
        for i, pa in enumerate(e["partes"]):
            alto, plantas = float(pa.get("alto") or 0), int(pa.get("plantas") or 0)
            if plantas <= 0 and alto <= 0:
                continue
            plantas = max(1, plantas)
            alto = alto or 3.1 * plantas
            g = pol(pa["poligono"])
            c0 = np.array(shapely.orient_polygons(partes(g)[0]).exterior.coords) if partes(g) else None
            if c0 is None:
                continue
            medios, L_ = (c0[:-1] + c0[1:]) / 2, [tipos.get((i, k), ("patio", None)) for k in range(len(c0) - 1)]
            for g1 in partes(corta(g, D.vial).simplify(.1)):
                if g1.area < 3:
                    continue
                g1 = shapely.orient_polygons(g1)
                borde = np.array(g1.exterior.coords)
                if len(borde) < 4:
                    continue
                zs = Z(borde[:, 0], borde[:, 1])
                suelo = float(np.median(zs)) + BORDILLO
                z0, z1 = float(zs.min()) - .3, suelo + alto
                que = []
                for a, b in zip(borde[:-1], borde[1:]):
                    k = int(np.argmin(np.hypot(*(medios - (a + b) / 2).T)))
                    que.append(L_[k])
                tj = pa.get("tejado")
                planos = pa.get("planos") if tj not in (None, "plano") else None
                rojo = foto.teja(g1) if tj is None else False
                if tj is None and rojo and plantas <= 3 and 9 < g1.area < 700:
                    tj = "dos_aguas" if g1.area > 26 else "un_agua"
                F = None
                if tj not in (None, "plano"):
                    dd = np.diff(borde, axis=0)
                    w = np.hypot(*dd.T)
                    k = [j for j in range(len(dd)) if que[j][0] == "calle"] or list(range(len(dd)))
                    j = max(k, key=lambda q: w[q])
                    eje = dd[j] / max(w[j], 1e-6)
                    sube = np.array([-eje[1], eje[0]])
                    if pa.get("caida") is not None:
                        a = math.radians(float(pa["caida"]))
                        v = np.array([math.sin(a), math.cos(a)])
                        eje, sube = (np.array([-v[1], v[0]]), -v) if tj == "un_agua" else (v, np.array([-v[1], v[0]]))
                    b = borde @ sube
                    ancho = b.max() - b.min()
                    pend = .30 if tj != "un_agua" else .20
                    if pa.get("cumbrera") is not None and ancho > .5:
                        pend = min(.9, max(.05, (float(pa["cumbrera"]) - alto) / (ancho if tj == "un_agua" else ancho / 2)))
                    F, base = aguas(g1, tj, eje, sube, pend, planos, z1)
                    col = rgb(e["color_techo"]) if e.get("color_techo") else foto.color_teja(g1) or color_teja
                    alt = tejado(O, g1, F, base, tono(col, r(.95, 1.05)), sem, [q[0] for q in que], borde)
                pretil = 0. if F else pretil_ if plantas < 3 else 1.05
                h = alto / plantas
                for (a, b), (tipo, tapa) in zip(zip(borde[:-1], borde[1:]), que):
                    W = math.hypot(*(b - a))
                    if W < .05:
                        continue
                    if tipo == "medianera" and tapa is not None and float(tapa) >= alto - .35 and not F:
                        continue                                          # al otro lado hay otro trozo igual de alto: ni pared ni peto
                    f = fachada_de(e, tipo, plantas, area)
                    if f == LISA and suya is not None and W > 2.2 and tapa is not None and alto - float(tapa) > 2.3:
                        m = (a + b) / 2 + np.array([b[1] - a[1], a[0] - b[0]]) / W * .4
                        if suya.contains(shapely.Point(m)):
                            f = PATIO
                    zz = z0 if tapa is None or tipo != "medianera" else max(z0, suelo + float(tapa) - .1)
                    p0, luz = f << 4 | min(15, plantas), 255 if tipo == "calle" else 215
                    if F:
                        s = quiebros(a, b, F)
                        for s0, s1 in zip(s[:-1], s[1:]):
                            p, q = a + (b - a) * s0, a + (b - a) * s1
                            za, zb = alt(p), alt(q)
                            if max(za, zb) > zz + .05:
                                O.muro(p, q, za, zb, min(zz, za, zb), suelo, 0, ENLUCIDO, sem, pared, W * s0, W if len(s) > 2 else 0., p0, h, luz)
                    elif z1 + pretil > zz + .05:
                        O.muro(a, b, z1 + pretil, z1 + pretil, zz, suelo, 1, ENLUCIDO, sem, pared, pretil, 0., p0, h, luz)
                if not F:
                    tr = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(g1))).reshape(-1, 4, 2)[:, :3]
                    ar = (tr[:, 1, 0] - tr[:, 0, 0]) * (tr[:, 2, 1] - tr[:, 0, 1]) - (tr[:, 1, 1] - tr[:, 0, 1]) * (tr[:, 2, 0] - tr[:, 0, 0])
                    tr[ar < 0] = tr[ar < 0][:, ::-1]
                    O.cara(tr, lambda x_, y_: z1, 0., 0., AZOTEA, sem, rgb(e["color_techo"]) if e.get("color_techo") else foto.color(g1) or (201, 190, 172))
                elif g1.area > 45 and r() < .55:                            # la chimenea, blanca y de obra
                    x, y = g1.representative_point().coords[0]
                    O.caja(x, y, .3, .3, math.atan2(eje[1], eje[0]), alt((x, y)) - .2, alt((x, y)) + r(1.1, 1.7), TAPIA, sem, (238, 235, 228), (60, 56, 52))
        n += 1
    return n


TAPIAS = [("ciega", 28), ("reja", 26), ("seto", 18), ("brezo", 10), ("bloque", 10), ("lamas", 8)]


def tapias(O, D, Z, t, casa, TA, calzada):
    """El cierre de cada finca con casa que da a la calle, con su puerta y su cochera; y los de entre vecinos."""
    vistos = set()
    paso = [pol(e["poligono"]) for e in D.cerca("aceras", t) if toca(e["poligono"], (t[0] * L - 20, t[1] * L - 20, t[0] * L + L + 20, t[1] * L + L + 20))]
    paso = unary_union([unary_union(paso).buffer(-.9) if paso else Polygon(), D.vial])      # ni en medio de la acera ni en la calzada
    for q in D.capa("parcelas", t) or ():
        if q.get("tipo") not in ("casa", "solar"):
            continue
        a = q["poligono"]
        v = np.array(a[0] if isinstance(a[0][0], (list, tuple)) else a, float)
        if len(v) < 3:
            continue
        r = Azar(q.get("id") or v[0])
        clase, sem = r.peso(TAPIAS) if q["tipo"] == "casa" else "solar", int(r(0, 255))
        cerrado = r() < .3                                                # un solar, o entero o nada
        blanco, alto, bajo = rgb(r.peso(PAREDES)), r(1.75, 2.1), r(.7, 1.05)
        color = {"reja": (48, 52, 50), "seto": (70, 88, 42), "brezo": (134, 104, 70), "bloque": (232, 228, 218), "lamas": (66, 70, 76)}.get(clase)
        lados = {k["lado"]: k["tipo"] for k in q.get("lados") or ()}
        if shapely.is_ccw(shapely.LinearRing(v)) is False:
            v, lados = v[::-1], {(len(v) - 2 - k) % len(v): s for k, s in lados.items()}
        largos = [math.hypot(*(v[(k + 1) % len(v)] - v[k])) if lados.get(k) == "calle" else 0. for k in range(len(v))]
        puerta = int(np.argmax(largos)) if q["tipo"] == "casa" else -1
        frente = [LineString([v[k], v[(k + 1) % len(v)]]) for k in range(len(v)) if largos[k] > 0]
        frente = unary_union(frente).buffer(9.) if frente else Polygon()
        for k in range(len(v)):
            tipo, p, w = lados.get(k, "vecino"), v[k], v[(k + 1) % len(v)]
            l = math.hypot(*(w - p))
            if l < .3:
                continue
            if tipo != "calle":
                if q["tipo"] != "casa":
                    continue
                m = tuple(np.round((p + w) / 2, 0))
                if m in vistos:
                    continue
                vistos.add(m)
            elif clase == "solar" and not cerrado:
                continue
            raya = LineString([p, w]).difference(casa).difference(paso)
            for s in shapely.get_parts(raya if tipo == "calle" else raya.intersection(frente)):
                if s.geom_type != "LineString" or s.length < .5:
                    continue
                e = np.array([s.coords[0], s.coords[-1]])
                u = (e[1] - e[0]) / s.length
                huecos = []
                if tipo == "calle" and k == puerta and s.length > 7:       # la cochera y la puerta de la calle
                    x = r(1., s.length - 5.6)
                    huecos = [(x, x + 2.9, "porton"), (x + 3.5, x + 4.5, "puerta")]
                cortes = sorted({0., s.length, *[h for q_ in huecos for h in q_[:2]]})
                for s0, s1 in zip(cortes[:-1], cortes[1:]):
                    m = next((h[2] for h in huecos if h[0] <= (s0 + s1) / 2 <= h[1]), None)
                    a_, b_ = e[0] + u * s0, e[0] + u * s1
                    za, zb = Z([a_[0], b_[0]], [a_[1], b_[1]]) + BORDILLO
                    panos = [(0, 2., METAL, tono(rgb(r.uno(["#f1efe9", "#1f2022", "#6a2a30", "#785843", "#cbcac6"])), 1.))] if m else [(0, alto if clase in ("ciega", "solar") else bajo, TAPIA, blanco)] if tipo == "calle" else [(0, 1.8, TAPIA, tono(blanco, .94))]
                    if tipo == "calle" and not m and color and clase not in ("ciega", "solar"):
                        panos.append((bajo, alto, {"seto": SETO, "brezo": BREZO, "bloque": BLOQUE, "lamas": LAMAS, "reja": LAMAS}[clase], color))
                    for h0, h1, mat, col in panos:
                        O.muro(a_, b_, za + h1, zb + h1, h1 - h0 + (.35 if h0 == 0 else 0.), za, 2, mat, sem, col)
                TA.append((LineString([e[0], e[1]]), alto if tipo == "calle" else 1.8))


# ---------------------------------------------------------------- la foto
class Aerea:
    """La foto de la tesela: 512 puntos norte arriba, y el color de los tejados."""

    def __init__(self, t):
        self.t = t
        x0, y0 = t[0] * L, t[1] * L
        f = os.path.join(c.DATOS, "orto", "%d_%d.jpg" % t)
        if os.path.isfile(f):
            with Image.open(f) as k:
                self.a = np.asarray(k.convert("RGB").resize((1024, 1024), Image.BOX))
        else:
            from tiras import Foto
            if not hasattr(Aerea, "foto"):
                Aerea.foto = Foto("pnoa1000", 1000, 4096)
            q = (np.arange(1024) + .5) * L / 1024
            X, Y = np.meshgrid(x0 + q, y0 + L - q)
            self.a = Aerea.foto.color(X, Y)[..., ::-1]
        self.x0, self.y1, self.k = x0, y0 + L, 1024 / L

    def dentro(self, g):
        b = g.buffer(-.5)
        b = g if b.is_empty else b
        x0, y0, x1, y1 = b.bounds
        X, Y = np.meshgrid(np.arange(x0 + .25, x1, .5), np.arange(y0 + .25, y1, .5))
        if not X.size:
            return None
        m = shapely.contains_xy(b, X, Y)
        i, j = ((self.y1 - Y[m]) * self.k).astype(int), ((X[m] - self.x0) * self.k).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < 1024) & (j < 1024)
        q = self.a[i[ok], j[ok]].astype(float)
        if len(q) < 6:
            return None
        l = q.sum(1)
        return q[np.argsort(l)[len(l) // 4:]]                             # sin la cuarta parte mas oscura: sombras

    def color(self, g):
        q = self.dentro(g)
        return None if q is None else tuple(np.median(q, 0))

    def teja(self, g):
        """Lo que tira a rojo es teja."""
        q = self.dentro(g)
        return q is not None and float(np.mean((q[:, 0] - q[:, 2] > 26) & (q[:, 0] > q[:, 1] * 1.06))) > .35

    def color_teja(self, g):
        q = self.dentro(g)
        if q is None:
            return None
        m = np.median(q, 0)
        l = m.mean()
        k = m + (m - l) * .45                                             # la foto aerea va lavada: algo mas de color
        return tuple(np.clip(k * (118 / max(l, 40)) ** .6, 0, 255))

    def webp(self, tapado):
        """tapado: lo que lleva encima casas, calzadas o aceras. Ahi se rellena con el color de al lado, liso: no se ve y no pesa."""
        a = np.asarray(Image.fromarray(self.a).resize((512, 512), Image.BOX)).astype("f4")
        q = (np.arange(512) + .5) * L / 512
        X, Y = np.meshgrid(self.x0 + q, self.y1 - q)
        g = tapado.buffer(-.7)
        shapely.prepare(g)
        w = 1. - shapely.contains_xy(g, X, Y).astype("f4")
        niveles = [(a * w[..., None], w)]
        while len(niveles[-1][1]) > 1:                                    # de grande a chico, y de vuelta
            p, k = niveles[-1]
            n = len(k) // 2
            niveles.append((p.reshape(n, 2, n, 2, 3).mean((1, 3)), k.reshape(n, 2, n, 2).mean((1, 3))))
        r = niveles[-1][0] / max(1e-3, float(niveles[-1][1][0, 0]))
        for p, k in niveles[-2::-1]:
            n = len(k)
            r = np.asarray(Image.fromarray(np.clip(r, 0, 255).astype("u1")).resize((n, n), Image.BILINEAR)).astype("f4") if n > 2 else np.repeat(np.repeat(r, 2, 0), 2, 1)
            r = p + r * (1 - np.minimum(k, 1))[..., None]
        b = io.BytesIO()
        Image.fromarray(np.clip(r, 0, 255).astype("u1")).save(b, "WEBP", quality=36 if tapado.area > .42 * L * L else 44, method=6)
        return np.frombuffer(b.getvalue(), "u1")


# ---------------------------------------------------------------- lo que pisa el coche
USOS = ["urbano", "barbecho", "cultivo", "arbolado", "matorral", "solar", "salina", "balsa", "arena", "hierba", "pinar", "camino", "acera", "pista", "industrial", "deporte", "tierra"]      # el mismo orden que en anillo.wgsl y en anillo_nucleo.ts
DE_USO = {"cultivo_arbolado": "arbolado", "playa": "arena", "parque": "hierba", "golf": "hierba", "base_aerea": "solar", "deportivo": "deporte", "camping": "urbano", "cementerio": "acera", "invernadero": "tierra"}
DE_DETALLE = {("urbano", "aparcamiento"): "industrial", ("tierra", "camino"): "camino", ("parque", "juegos"): "arena", ("parque", "plaza"): "acera", ("deportivo", "recinto"): "urbano", ("deportivo", "soccer"): "hierba", ("solar", "con arbolado"): "matorral"}
TIPOS = list(hs.COSAS)


class Fincas:
    """Las fincas del Catastro enteras. El rumbo de las filas y de los invernaderos sale de la finca, no del trozo que cae en la tesela: asi no gira en la raya."""

    def __init__(self):
        import pickle                                                     # lo escribe barrio-datos en esta maquina, no viene de fuera
        with open(os.path.join(c.BAJADO, "limpio", "catastro.pkl"), "rb") as f:
            p = [q for q in pickle.load(f)["parcelas"].values() if q["area"] > 900]
        self.g, self.ref, self.r = [q["g"] for q in p], [q["ref"] for q in p], {}
        self.arbol = shapely.STRtree(self.g)

    @staticmethod
    def rumbo(g):
        """El de su lado largo, en radianes de 0 a pi."""
        e = np.array(shapely.oriented_envelope(g).exterior.coords)[:3]
        a, b = e[1] - e[0], e[2] - e[1]
        a = a if np.hypot(*a) >= np.hypot(*b) else b
        return math.atan2(a[0], a[1]) % math.pi

    def de(self, g):
        """(rumbo, clave) de la finca de un poligono."""
        k = self.arbol.query(g.representative_point(), predicate="within")
        if not len(k):
            return self.rumbo(g), "suelta"
        i = int(k[0])
        if i not in self.r:
            self.r[i] = self.rumbo(self.g[i])
        return self.r[i], self.ref[i]


def uso_de(q):
    u = DE_DETALLE.get((q["uso"], q.get("detalle"))) or DE_USO.get(q["uso"], q["uso"])
    return USOS.index(u if u in USOS else "tierra")


def suelos(D, t, x0, y0, casa):
    """Que hay en cada metro: (lamina, filas de la tabla)."""
    from rasterio import features
    from rasterio.transform import Affine
    T, formas = [(USOS.index("tierra"), 0, 0, 128)], []

    def fila(*f):
        if f not in T and len(T) < 250:
            T.append(f)
        return T.index(f) if f in T else next(i for i, q in enumerate(T) if q[0] == f[0]) if any(q[0] == f[0] for q in T) else 0
    marco = (x0, y0, x0 + L, y0 + L)
    for q in D.capa("suelos", t) or ():
        g, u = pol(q["poligono"]), uso_de(q)
        if g.is_empty:
            continue
        if USOS[u] in ("barbecho", "cultivo", "arbolado"):
            r, ref = D.fincas.de(g)
            a = Azar("campo " + ref)
            formas.append((g, fila(u, int(r / math.pi * 256) & 255, int({"barbecho": a(6.5, 9.5), "cultivo": a(15, 19), "arbolado": 60}[USOS[u]]), int(a(0, 255)))))
        else:
            formas.append((g, fila(u, 0, 0, 128)))
    if not casa.is_empty:
        formas.append((casa.buffer(4), fila(0, 0, 0, 128)))
    formas += [(pol(q["poligono"]), fila(USOS.index("camino"), 0, 0, 128)) for q in D.cerca("calzadas", t) if q.get("firme") == "tierra" and toca(q["poligono"], marco)]
    for q in D.cerca("aceras", t):
        if toca(q["poligono"], marco):
            g = pol(q["poligono"])
            formas.append((g, fila(USOS.index("solar"), 0, 0, 128)) if de_tierra(q, g) else (g.buffer(.6), fila(USOS.index("acera"), 0, 0, 128)))
    formas = [(g, k) for g, k in formas if not g.is_empty]
    return features.rasterize(formas, out_shape=(251, 251), transform=Affine(1, 0, x0 - .5, 0, 1, y0 - .5), dtype="uint8", fill=0) if formas else np.zeros((251, 251), "u1"), np.array(T, "u1")


def huertos(D, t, x0, y0):
    import verdes
    r = []
    for q in D.capa("plantaciones", t) or ():
        e = verdes.especie(q["especie"]) or verdes.especie("naranjo")
        g = pol(q["poligono"])
        g = (g.difference(D.vial.buffer(1.)) if D.vial.intersects(g) else g).simplify(.8)
        for p in partes(g):
            r.append(dict(p=[round(float(v), 1) for v in (np.array(p.exterior.coords)[:-1] - (x0, y0)).ravel()], e=e["n"], r=round(math.radians(q["rumbo"]), 4), f=q["entre_filas"], a=q["entre_arboles"], h=round(min(e["max"], max(e["min"], q["alto"])), 1), c=q["copa"], l=q.get("llena", 1), o=[round(q["origen"][0] - x0, 1), round(q["origen"][1] - y0, 1)]))
    return r


def invernaderos(O, D, Z, t, x0, y0):
    """De los de tunel: naves de ocho metros en fila, con la cumbrera a cinco y medio; uno de cada tres, plano (parral). El rumbo y donde empieza cada nave salen de la finca, para que casen en la raya de la tesela."""
    n = 0
    for q in D.capa("suelos", t) or ():
        if q["uso"] != "invernadero":
            continue
        for g in partes(corta(pol(q["poligono"]), D.vial).simplify(.4)):
            if g.area < 60:
                continue
            r, ref = D.fincas.de(g)
            a = Azar("invernadero " + ref)
            sem, plano, W = int(a(0, 255)), a() < .33, 8.
            u, v = np.array([math.sin(r), math.cos(r)]), np.array([math.cos(r), -math.sin(r)])      # a lo largo de la nave, y de nave a nave
            g = shapely.orient_polygons(g)
            e = np.array(g.exterior.coords)
            zs = Z(e[:, 0], e[:, 1])
            suelo = float(np.median(zs))
            alero, sube = suelo + (3.4 if plano else 3.7), .35 if plano else 1.8
            alt = lambda p: alero + sube * (1 - abs((float(p[0] * v[0] + p[1] * v[1]) / W) % 1 * 2 - 1))
            col = D.foto.color(g) or (222, 224, 220)
            col = tuple(np.clip(np.array(col) * .55 + np.array((228, 230, 226)) * .5, 0, 255))
            m = e @ v
            for k in range(int(math.floor(m.min() / W)), int(math.floor(m.max() / W)) + 1):
                for lado in (0, 1):
                    s0 = (k + lado / 2) * W
                    c0 = v * s0
                    tira = g.intersection(Polygon([c0 - u * 9000, c0 + v * W / 2 - u * 9000, c0 + v * W / 2 + u * 9000, c0 + u * 9000]))
                    p = sube / (W / 2) * (1 if lado == 0 else -1)
                    for z in partes(tira):
                        if z.area > .5:
                            tr = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(z))).reshape(-1, 4, 2)[:, :3]
                            O.cara(tr, lambda x, y: alt((x + v[0] * (.01 if lado == 0 else -.01) * 0, y)), p * v[0], p * v[1], PLASTICO, sem, col)
            for p, w in zip(e[:-1], e[1:]):
                en = ((abs(p[0] - w[0]) < .02 and min(abs(p[0] - x0), abs(p[0] - x0 - L)) < .02) or (abs(p[1] - w[1]) < .02 and min(abs(p[1] - y0), abs(p[1] - y0 - L)) < .02))      # en la raya de la tesela sigue: no hay pared
                l = math.hypot(*(w - p))
                if en or l < .3:
                    continue
                a0, a1 = float(p @ v) / (W / 2), float(w @ v) / (W / 2)
                cortes = [0., 1.] + [(k - a0) / (a1 - a0) for k in range(math.ceil(min(a0, a1) + 1e-6), math.floor(max(a0, a1) - 1e-6) + 1)] if abs(a1 - a0) > 1e-6 else [0., 1.]
                cortes = sorted(cortes)
                for s0, s1 in zip(cortes[:-1], cortes[1:]):
                    b0, b1 = p + (w - p) * s0, p + (w - p) * s1
                    if (s1 - s0) * l > .02:
                        O.muro(b0, b1, alt(b0), alt(b1), float(zs.min()) - .3, suelo, 0, PLASTICO, sem, tuple(np.array(col) * .93), l * s0)
            n += 1
    return n


def modelados(Z, t, zb, x0, y0):
    """Los sitios modelados de la tesela (sitios.py), en su version de lejos: triangulos ya como vertices del juego (anillo_nucleo.ts, `pon`)."""
    r = []
    for i, s in sitios.todos().items():
        if sitios.tesela_de(s) != tuple(t):
            continue
        q = sitios.carga(i, sitios.altura(Z, s)).get("lejos")
        if q is None:
            continue
        P, N, U, C, E, T = q
        k = T.astype(int).ravel()
        v = np.zeros(len(k), dtype=[("p", "<u2", 3), ("m", "u1", 2), ("n", "i1", 2), ("c", "<u2"), ("u", "<i2", 2), ("w", "u1", 4)])
        v["p"] = np.round((P[k] - (x0 - 128, y0 - 128, zb)) * 128).clip(0, 65535)
        n = np.repeat(N[T.astype(int)].mean(1), 3, 0).astype(float)       # una normal por cara
        n /= np.maximum(np.abs(n).sum(1), 1e-6)[:, None]
        o = np.where(n[:, 2:] < 0, (1 - np.abs(n[:, 1::-1])) * np.where(n[:, :2] < 0, -1, 1), n[:, :2])
        v["n"] = np.round(o * 127)
        c_ = C[k].astype(int)
        v["c"] = (c_[:, 0] >> 3) << 11 | (c_[:, 1] >> 2) << 5 | c_[:, 2] >> 3
        v["m"][:, 0] = TAPIA
        v["u"] = np.round(U[k] * 64).clip(-32000, 32000)
        v["u"][:, 1] = np.maximum(v["u"][:, 1], 64)                       # sin el churrete de abajo
        v["w"][:, 3] = 255
        r.append(v.tobytes())
    return np.frombuffer(b"".join(r), "u1")


def cadena(l):
    """Lineas en una tabla: los puntos y cuantos lleva cada una."""
    return (np.concatenate(l) if l else np.zeros((0, 2), "i4")), np.array([len(q) for q in l], "<u2")


def con_firme(D, t, marco):
    """La calzada con firme (la de tierra es la foto), tambien la de las teselas de al lado que asoma en `marco`."""
    return unary_union([pol(q["poligono"]).intersection(marco) for q in D.cerca("calzadas", t) if q.get("firme") != "tierra" and toca(q["poligono"], marco.bounds)] or [Polygon()]).buffer(0).simplify(.03)


def vial_de(D, t, marco):
    """Por donde pasa un coche: todas las calzadas, tambien las de tierra, y 1,6 m a cada lado del eje de cada calle; con 30 cm de mas. Ahi no hay muro, casa ni arbol."""
    if D.ejes is None:
        r = [(LineString(q["linea"]), min(float(q["ancho"]) / 2, max(1.6, float(q["ancho"]) / 2 - .75))) for q in c.lee_json(os.path.join(c.DATOS, "red.json"))["tramos"] if len(q["linea"]) > 1]
        D.ejes = ([g for g, _ in r], [w for _, w in r])
        D.ejes = (*D.ejes, shapely.STRtree(D.ejes[0]))
    l = [pol(q["poligono"]).intersection(marco) for q in D.cerca("calzadas", t) if toca(q["poligono"], marco.bounds)]
    l += [D.ejes[0][i].intersection(marco).buffer(D.ejes[1][i]) for i in D.ejes[2].query(marco)]
    g = unary_union([q for q in l if not q.is_empty] or [Polygon()]).buffer(.3).simplify(.03)
    shapely.prepare(g)
    return g


def corta(g, vial):
    """Lo que una calle deja de una planta: sin lo que pisa y sin las virutas de menos de metro y medio."""
    if g.is_empty or not vial.intersects(g):
        return g
    return unary_union([q for q in partes(g.difference(vial)) if not q.buffer(-.75).is_empty] or [Polygon()])


def toca(p, b):
    v = np.array(p[0] if isinstance(p[0][0], (list, tuple)) else p)
    return v[:, 0].max() > b[0] and v[:, 0].min() < b[2] and v[:, 1].max() > b[1] and v[:, 1].min() < b[3]


def bordes(D, t, x0, y0, calzada):
    """Los anillos de la calzada y lo que levanta la acera en cada lado: lo que diga su bordillo; si no hay, lo que tenga al lado."""
    mas = box(x0 - 4, y0 - 4, x0 + L + 4, y0 + L + 4)
    aceras = unary_union([pol(q["poligono"]) for q in D.cerca("aceras", t) if toca(q["poligono"], mas.bounds)] or [Polygon()])
    shapely.prepare(aceras)
    lineas = [(q, LineString(q["linea"])) for q in D.cerca("bordillos", t) if len(q.get("linea") or ()) > 1]
    lineas = [q for q in lineas if q[1].intersects(mas)]
    arbol = shapely.STRtree([g for _, g in lineas]) if lineas else None
    XY, H = [], []
    for a in hs.anillos(calzada) if not calzada.is_empty else ():
        p, q = hs.tramos(a, 1.)
        d = q - p
        l = np.hypot(*d.T)
        p, q, d = p[l > 1e-4], q[l > 1e-4], d[l > 1e-4] / l[l > 1e-4][:, None]
        m = (p + q) / 2
        h = np.where(shapely.contains_xy(aceras, *(m + np.c_[d[:, 1], -d[:, 0]] * .3).T), hs.ALTO, 0.)
        if arbol is not None and len(m):
            pts = shapely.points(m)
            i, k = arbol.query_nearest(pts, max_distance=.6, all_matches=False)
            for a_, b_ in zip(i, k):
                b, g = lineas[b_]
                h[a_] = b.get("alto", hs.ALTO)
                if b.get("rebajado"):
                    s_ = g.project(pts[a_])
                    if any(u - .1 <= s_ <= v + .1 for u, v in b["rebajado"]):
                        h[a_] = min(h[a_], hs.VADO)
        h = np.round(h * 100).astype(int)
        if len(p) < 3:
            continue
        gira = np.abs(d[:, 0] * np.roll(d, 1, 0)[:, 1] - d[:, 1] * np.roll(d, 1, 0)[:, 0]) > 1e-3
        ok = gira | (h != np.roll(h, 1))                                  # solo las esquinas y donde cambia el alto
        if ok.sum() < 3:
            ok[:] = True
        XY.append(np.round((p[ok] - (x0 - 128, y0 - 128)) * E).astype("i4")), H.append(h[ok])
    return XY, np.concatenate(H).astype("u1") if H else np.zeros(0, "u1")


def pisa(D, Z, t, sale, zb, zq, calzada, casa, tapia, puestas, tablero):
    """El paquete de lo que pisa: el suelo, su borde y los choques. tapia: [(linea, alto[, clase])]; puestas: [(x, y, radio, alto, tipo)]."""
    x0, y0 = t[0] * L, t[1] * L
    marco = box(x0, y0, x0 + L, y0 + L)
    XY, H = bordes(D, t, x0, y0, calzada)
    axy, an = cadena(XY)
    uso, filas_ = suelos(D, t, x0, y0, casa)
    # ---- muros: solo la cara que se alcanza desde la calle
    ancha = lambda l: unary_union([q[0].buffer(.09, cap_style="square", join_style="mitre") for q in l] or [Polygon()])
    fino = ancha([q for q in tapia if len(q) < 4]).difference(calzada.buffer(.05, join_style="mitre"))
    bajo = unary_union([LineString(q["p"]).buffer(q["w"] + 4) for q in puentes(D) if abs(q["p"][0, 0] - x0 - 125) < 400 and abs(q["p"][0, 1] - y0 - 125) < 400] or [Polygon()])
    duro = unary_union([casa.simplify(.1).difference(D.vial), fino.difference(D.vial.buffer(-.25) if bajo.is_empty else D.vial.buffer(-.25).difference(bajo)), ancha([q for q in tapia if len(q) > 3])]).intersection(marco)      # la valla de la base no se abre por nada
    W, K = [], []
    if not duro.is_empty:
        libre = marco.difference(duro.buffer(.004, join_style="mitre"))
        shapely.prepare(calzada)
        campo = unary_union([pol(q["poligono"]) for q in D.capa("calzadas", t) or ()] or [Polygon()])
        arbol = shapely.STRtree([q[0] for q in tapia]) if tapia else None
        shapely.prepare(casa)
        for g in partes(libre):
            if g.area < 2 or not (g.intersects(campo) or g.area > 1500):
                continue
            for a in hs.anillos(g.simplify(.04)):
                a = a[::-1]                                              # lo libre, a la derecha
                c_ = (a[:-1] + a[1:]) / 2
                raya = (np.abs(c_ - (x0 + L / 2, y0 + L / 2)) > L / 2 - .02).any(1) & (np.abs(np.diff(a, axis=0)) < .02).any(1)      # el marco de la tesela no es un muro
                k = np.where(shapely.dwithin(casa, shapely.points(c_), .12), 2, 0)
                h = np.where(k == 2, 60, 18)
                if arbol is not None and (k == 0).any():
                    w = np.flatnonzero(k == 0)
                    i = arbol.nearest(shapely.points(c_[w]))
                    h[w] = np.round(np.array([q[1] for q in tapia])[i] * 10)
                    k[w] = np.array([q[2] if len(q) > 2 else 0 for q in tapia])[i]
                n = len(c_)
                if raya.any():                                           # se empieza por un corte, para no partir una cadena en dos
                    r = int(np.flatnonzero(raya)[0]) + 1
                    v, raya, k, h = np.roll(a[:-1], -r, 0), np.roll(raya, -r), np.roll(k, -r), np.roll(h, -r)
                else:
                    v = a[:-1]
                v = np.r_[v, v[:1]]
                de = 0
                while de < n:
                    if raya[de]:
                        de += 1
                        continue
                    a_ = de
                    while a_ < n and not raya[a_]:
                        a_ += 1
                    W.append(np.round((v[de:a_ + 1] - (x0 - 128, y0 - 128)) * E).astype("i4"))
                    K.append(np.c_[np.r_[k[de:a_], 0], np.r_[h[de:a_], 0]].clip(0, 255).astype("u1"))
                    de = a_
    wxy, wn = cadena(W)
    o = np.array(puestas, float).reshape(-1, 5)
    if len(o):
        o = o[~shapely.contains_xy(D.vial, o[:, 0], o[:, 1])]
    A = dict(z=diferencias(zq), a_xy=filas16(axy), a_n=an, a_h=H, u=uso.ravel(), u_t=filas_.ravel(), w_xy=filas16(wxy), w_n=wn, w_k=filas(np.concatenate(K) if K else np.zeros((0, 2), "u1")),
             o_xy=filas16(np.round((o[:, :2] - (x0 - 128, y0 - 128)) * E).astype("i4")), o_k=filas(np.c_[(o[:, 2] * 100).round(), (o[:, 3] * 10).round(), o[:, 4]].clip(0, 255).astype("u1")))
    if tablero:
        A["puentes"] = np.array(tablero, "<f4").ravel()
    b = escribe(os.path.join(sale, "anillo_suelo", "%d_%d.pack" % t), dict(lejana=1, tesela=list(t), zb=zb, tipos=TIPOS, n=dict(muros=int(len(wxy) - len(wn)), objetos=len(o))), A)
    return b, dict(muros=int(len(wxy) - len(wn)), objetos=len(o)), A


# ---------------------------------------------------------------- una tesela
def una(D, Z, t, sale):
    t0 = time.time()
    x0, y0 = t[0] * L, t[1] * L
    marco = box(x0, y0, x0 + L, y0 + L)
    z = Z.malla(t)
    zb = math.floor(z.min()) - 8
    zq = np.round((z - zb) * 128).clip(0, 65535).astype("i4")
    foto = D.foto = Aerea(t)
    D.fincas = D.fincas or Fincas()
    G = planas(D, t, marco)
    P, M, I = hace_plano(G, Z, x0, y0)
    B, N = [], []
    for q in D.capa("bordillos", t) or ():
        if len(q.get("linea") or ()) > 1:
            g = LineString(q["linea"]).simplify(.03).segmentize(9.)
            v = np.round((np.array(g.coords) - (x0 - 128, y0 - 128)) * E).astype("i4")
            B.append(v), N.append(len(v))
    B = np.concatenate(B) if B else np.zeros((0, 2), "i4")
    R = rayas(D, t, marco)
    r_xy = ((np.array([q[:4] for q in R]).reshape(-1, 4) - (x0 - 128, y0 - 128) * 2) * E).round().astype("i4")
    r_q = np.array([[q[4] * 100, q[5] * 100, int(round(q[6] * 4)) | int(round(q[7] * 4)) << 8] for q in R]).reshape(-1, 3).round().clip(0, 65535).astype("i4")
    O, TA = Obra(x0, y0, zb), []
    calzada = con_firme(D, t, box(x0 - 4, y0 - 4, x0 + L + 4, y0 + L + 4))
    D.vial = vial_de(D, t, box(x0 - 30, y0 - 30, x0 + L + 30, y0 + L + 30))
    nc = casas(O, D, Z, foto, t)
    ni = invernaderos(O, D, Z, t, x0, y0)
    TB = tableros(O, D, Z, t)
    TA += quitamiedos(O, D, Z, t, calzada, marco)
    nm = len(O.M)
    casa = unary_union([corta(pol(p["poligono"]), D.vial) for e in D.cerca("edificios", t) if not sobra(e) for p in e["partes"] if abs(p["poligono"][0][0][0] - x0 - 125) < 260 and abs(p["poligono"][0][0][1] - y0 - 125) < 260]).buffer(.35)
    tapias(O, D, Z, t, casa, TA, calzada)
    TA += valla(O, D, Z, marco)
    import verdes
    V = []
    for q in D.capa("arboles", t) or ():
        e = verdes.especie(q[4])
        if e and q[2] > 1.5 and not shapely.contains_xy(D.vial, q[0], q[1]):
            a = Azar("%.1f %.1f" % (q[0], q[1]))
            V.append((int((q[0] - x0) * 256) & 65535, int((q[1] - y0) * 256) & 65535, min(255, int(min(e["max"], max(e["min"], q[2])) * 10)), min(255, int(min(q[3], q[2] * (1.35 if str(q[4]).startswith("pino") else 1.05)) * 10)), e["n"], int(a(0, 255))))
    V = np.array(V, "i4").reshape(-1, 6)
    v8 = np.zeros((len(V), 8), "u1")
    if len(V):
        v8[:, :4] = V[:, :2].astype("<u2").view("u1").reshape(-1, 4)
        v8[:, 4:] = V[:, 2:]
    SI = modelados(Z, t, zb, x0, y0)
    quita = [Polygon(q) for s in sitios.todos().values() for q in s.get("quita") or ()]
    if len(V) and quita:
        V = V[~shapely.contains_xy(unary_union(quita), x0 + V[:, 0] / 256, y0 + V[:, 1] / 256)]
        v8 = v8[:len(V)]
        v8[:, :4] = V[:, :2].astype("<u2").view("u1").reshape(-1, 4)
        v8[:, 4:] = V[:, 2:]
    T = O.tablas()
    tapado = unary_union([calzada, *[g for k, g in G.items() if k >= 10], casa.buffer(-.35)])
    A = dict(p_xy=filas16(P), p_m=M, p_i=sueltos16(I), b_xy=filas16(B), b_n=np.array(N, "<u2"), r_xy=filas16(r_xy), r_q=filas16(r_q), **T, v=filas(v8), foto=foto.webp(tapado), **(dict(sitios=SI) if len(SI) else {}))
    casa = unary_union([casa, *[corta(pol(q["poligono"]), D.vial).buffer(.35) for q in D.capa("suelos", t) or () if q["uso"] == "invernadero"], *[Polygon(p).buffer(.35) for p, _ in sitios.choques() if abs(p[0][0] - x0 - 125) < 200 and abs(p[0][1] - y0 - 125) < 200]])
    troncos = [(q[0], q[1], max(.05, next((r for k, r in hs.TRONCO.items() if str(q[4]).startswith(k)), .16)) * min(1.4, max(.6, q[2] / 7)), min(q[2], 9), TIPOS.index("palmera" if str(q[4]).startswith("palmera") else "arbol")) for q in D.capa("arboles", t) or () if q[2] > 1.5]
    bs, ns, As = pisa(D, Z, t, sale, zb, zq, calzada, casa.buffer(-.35, join_style="mitre"), TA, troncos, TB)
    m = np.array(O.M, "i4").reshape(-1, 10)
    e = np.cumsum(m[:, :4].reshape(-1, 2), 0) if len(m) else np.zeros((1, 2)) + 128 * 128      # todas las esquinas
    alto = max(float(z.max()), zb + float((m[:, 4] + m[:, 7]).max()) / 128 + 1 if len(m) else -99, zb + max([q[0] for q in O.C] or [0]) / 128 + 4)
    caja = [min(x0, x0 - 128 + e[:, 0].min() / 128 - .4), min(y0, y0 - 128 + e[:, 1].min() / 128 - .4), float(z.min()) - .5, max(x0 + L, x0 - 128 + e[:, 0].max() / 128 + .4), max(y0 + L, y0 - 128 + e[:, 1].max() / 128 + .4), alto]
    meta = dict(lejana=1, tesela=list(t), lado=L, zb=zb, caja=[round(float(q), 2) for q in caja], n=dict(p=len(P), pi=len(I), b=len(B), r=len(R), m=len(O.M), casas=nm, t=len(O.C), v=len(V)), huertos=huertos(D, t, x0, y0))
    b = escribe(os.path.join(sale, "anillo", "%d_%d.pack" % t), meta, A)
    return dict(casas=nc, kb=b / 1024, suelo=bs / 1024, ns=ns, ps={k: len(__import__("gzip").compress(np.ascontiguousarray(a).tobytes(), 6)) for k, a in As.items()}, partes={k: len(__import__("gzip").compress(np.ascontiguousarray(a).tobytes(), 6)) for k, a in A.items()}, meta=meta["n"], seg=time.time() - t0)


def escribe(f, meta, A):
    """De golpe: quien lo lea ve el viejo entero o el nuevo entero."""
    b = pack.write_pack(f + ".nuevo", meta, A, gz=True)
    for i in range(40):
        try:
            os.replace(f + ".nuevo", f)
            return b
        except PermissionError:
            if i == 39:
                raise
            time.sleep(.25)


def una_suelta(q):
    t, sale = q
    if not hasattr(una_suelta, "D"):
        una_suelta.D = Datos()
        una_suelta.Z = Terreno(una_suelta.D)
    try:
        return t, una(una_suelta.D, una_suelta.Z, t, sale)
    except Exception:                                                     # una mala no para las demas
        import traceback
        return t, traceback.format_exc()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a, sale, hilos, l = sys.argv[1:], AQUI, 1, []
    for k, n in (("--prueba", 1), ("--hilos", 1), ("--corona", 1)):
        while k in a:
            i = a.index(k)
            q = a[i + 1]
            del a[i:i + 2]
            if k == "--prueba":
                sale = os.path.join(AQUI, q)
            elif k == "--hilos":
                hilos = int(q)
            else:
                import coronas
                l += [tuple(t) for t in coronas.teselas(int(q))]
    for k, dentro in (("--pega", True), ("--no-pega", False)):             # las que tocan una tesela de cerca, o todas menos esas
        if k in a:
            a.remove(k)
            cerca = {tuple(t) for t in c.lee_json(os.path.join(AQUI, "indice.json"))["teselas"]}
            l = [t for t in l if dentro == any((t[0] + i, t[1] + j) in cerca for i in (-1, 0, 1) for j in (-1, 0, 1))]
    l += [tuple(map(int, q.split("_"))) for q in a]
    os.makedirs(os.path.join(sale, "anillo"), exist_ok=True), os.makedirs(os.path.join(sale, "anillo_suelo"), exist_ok=True)
    l = sorted(dict.fromkeys(l), key=lambda t: (t[0] * L + 125) ** 2 + (t[1] * L + 625) ** 2)      # primero lo que pega con el centro
    t0, R, mal = time.time(), {}, []
    if hilos > 1 and len(l) > 1:
        import multiprocessing
        bolsa = multiprocessing.get_context("spawn").Pool(hilos, maxtasksperchild=40)
        vienen = bolsa.imap_unordered(una_suelta, [(t, sale) for t in l], chunksize=2)
    else:
        vienen = map(una_suelta, [(t, sale) for t in l])
    for t, r in vienen:
        if isinstance(r, str):
            mal.append("%d_%d" % t)
            print("%d_%d: NO SALE\n%s" % (*t, r), flush=True)
            continue
        R["%d_%d" % t] = dict(anillo=round(r["kb"], 1), suelo=round(r["suelo"], 1), casas=r["casas"], **r["ns"])
        print("%d_%d: %d casas, %.0f + %.0f KB en %.1f s" % (*t, r["casas"], r["kb"], r["suelo"], r["seg"]) + ("" if len(l) > 8 else " | %s | %s | %s %s" % (" ".join("%s %.1f" % (k, v / 1024) for k, v in r["partes"].items()), " ".join("%s %.1f" % (k, v / 1024) for k, v in r["ps"].items()), r["meta"], r["ns"])), flush=True)
    hechas = sorted(tuple(map(int, q[:-5].split("_"))) for q in os.listdir(os.path.join(sale, "anillo")) if q.endswith(".pack") and os.path.isfile(os.path.join(sale, "anillo_suelo", q)))
    c.guarda_json(os.path.join(sale, "indice_lejos.json"), {"lado": 250, "teselas": [list(t) for t in hechas]})
    if R:
        v = np.array([[q["anillo"], q["suelo"]] for q in R.values()])
        gordas = sorted(R, key=lambda k: -R[k]["anillo"])[:5]
        print("hechas %d en %.0f s; %.1f + %.1f MB; media %.0f + %.0f KB; las mas pesadas: %s" % (len(R), time.time() - t0, *(v.sum(0) / 1024), *v.mean(0), ", ".join("%s %.0f" % (k, R[k]["anillo"]) for k in gordas)))
    print("lejanas en la lista: %d%s" % (len(hechas), "; NO SALEN: " + " ".join(mal) if mal else ""))


if __name__ == "__main__":
    main()
