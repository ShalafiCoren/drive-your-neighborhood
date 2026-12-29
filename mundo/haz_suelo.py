# -*- coding: utf-8 -*-
"""El suelo y los choques del barrio: de los datos del mapa a lo que pisa y contra lo que choca el coche. Lo lee src/barrio/suelo.ts.

    python -I haz_suelo.py                      todas las teselas de datos\\indice.json que hayan cambiado, y los muros y objetos de todo el mapa
    … haz_suelo.py --teselas 0_-1,0_0                                    solo esas teselas (muros y objetos, siempre todos)
    … haz_suelo.py --todo                                                aunque no hayan cambiado
    … haz_suelo.py --lugares                                             solo la lista de sitios a los que ir (suelo\\lugares.json)
    … haz_suelo.py --prueba                                              inventa cuatro teselas con calles, cruces y casas en mundo\\prueba_suelo y hace su suelo

Deja en <sale>\\suelo (mundo\\suelo, junto a las teselas que se ven):
    suelo.pack       muros (x0 y0 x1 y1, alto, tipo y qué hay en cada punta), objetos (x y radio alto tipo), alturas de todo el mapa cada 50 m y la lista de teselas
    <tx>_<ty>.pack   z      f32  126 × 126, cada 2 m: el terreno
                     borde  u8  1001 × 1001, cada 25 cm: 128 + centímetros hasta la línea del bordillo, más = fuera de la calzada
                     acera  u8   501 ×  501, cada 50 cm: centímetros que levanta la acera (14; menos en los vados; 0 donde no hay bordillo)
                     tipo   u8   251 ×  251, cada metro: ver TIPO
    red.json, con "mal": metros en las calles por las que no se puede pasar, e inicio.json, tal cual
y, con haz_cosas.py, en <sale>\\cosas los coches aparcados y lo que hay en las aceras
Metros, X este, Y norte; filas de sur a norte y de oeste a este. Los puntos del borde de una tesela están también en la de al lado.
"""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import re
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import argparse
import copy
import hashlib
import json
import math
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely
from rasterio import features
from rasterio.transform import Affine
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

sys.path.insert(0, _JUEGO + "/pipeline/lib")
from pack import read_pack, write_pack
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import candado
import haz_cosas

AQUI = os.path.dirname(os.path.abspath(__file__))
LOSAS = os.path.join(os.path.dirname(AQUI), "registros", "losas")
CASA = os.path.dirname(AQUI)
LADO = 250
NO_PASEA = re.compile("foot|steps|path|pedestrian|cycleway|construction|proposed|track|motorway|trunk")
PASO, N = .25, 1001                # borde
PASO2, N2 = .5, 501                # acera
N3 = 251                           # tipo
NZ = 126                           # terreno
ALTO = .14                         # bordillo corriente
VADO, FONDO = .02, 1.15            # lo que levanta un vado en la calzada, y los metros en los que la acera recupera su altura
TIPO = {"asfalto": 0, "acera": 1, "tierra": 2, "hierba": 3, "arena": 4, "agua": 5, "adoquin": 6}
FIRME = {"asfalto": 0, "tierra": 2, "hormigon": 6, "adoquin": 6}
PARCELA = {"casa": 1, "solar": 2, "jardin": 3, "cultivo": 2, "parque": 3, "agua": 5, "playa": 4, "arena": 4}
MUROS = ["muro", "valla", "fachada", "coche"]
# lo que se lleva por delante un coche: radio, alto, clase y masa
COSAS = {"farola": (.10, 6.0, "fixed", 0), "poste": (.13, 7.0, "fixed", 0), "semaforo": (.10, 4.0, "fixed", 0), "senal": (.04, 2.4, "breaks", 14), "bolardo": (.08, .80, "fixed", 0), "banco": (.55, .80, "breaks", 45), "papelera": (.22, 1.0, "breaks", 12), "contenedor": (.75, 1.5, "breaks", 160),
         "parada": (.10, 2.6, "fixed", 0), "buzon": (.25, 1.3, "breaks", 40), "seto": (.60, 1.0, "bends", 0), "mueble": (.35, 1.2, "breaks", 40), "arbol": (.16, 6.0, "fixed", 0), "palmera": (.21, 8.0, "fixed", 0), "semaforo_bajo": (.07, 3.4, "breaks", 60), "iglu": (.70, 1.6, "breaks", 120), "armario": (.45, 1.5, "breaks", 130), "marquesina": (.90, 2.5, "fixed", 0), "cargador": (.24, 2.0, "breaks", 90), "armario_carga": (.60, 2.3, "fixed", 0), "nave": (.01, 6.0, "fixed", 0)}
TRONCO = {"palmera": .21, "pino": .20, "ficus": .28, "naranjo": .09, "olivo": .20, "cipres": .14, "ciprés": .14, "jacaranda": .16, "platanero": .20, "arbusto": 0}
OTROS = {"señal": "senal", "semáforo": "semaforo", "buzón": "buzon", "cable": "poste", "torre": "poste", "arbusto": "seto"}


def lee(datos, capa, t, nada=()):
    f = os.path.join(datos, capa, "%d_%d.json" % t)
    if not os.path.exists(f):
        return nada
    with open(f, encoding="utf-8") as h:
        d = json.load(h)
    return d if isinstance(d, list) else d.get(capa, d.get("lista", nada))


def poligono(p):
    """[[anillo], [agujero]…] -> Polygon sano, o None."""
    if not p:
        return None
    if isinstance(p[0][0], (int, float)):                        # un anillo suelto
        p = [p]
    try:
        g = Polygon(p[0], [a for a in p[1:] if len(a) > 2]) if len(p[0]) > 2 else None
    except (ValueError, TypeError):
        return None
    if g is None or g.is_empty:
        return None
    if g.is_valid:
        return g
    g = shapely.make_valid(g)
    g = unary_union([q for q in getattr(g, "geoms", [g]) if q.geom_type in ("Polygon", "MultiPolygon")])
    return None if g.is_empty else g


def corta(g, marco):
    """Lo de g que cae en marco; si dos lados casi iguales se le atragantan a la librería, con los puntos redondeados al milímetro."""
    try:
        return g.intersection(marco)
    except shapely.errors.GEOSException:
        return shapely.set_precision(g, .001).buffer(0).intersection(marco)


def une(gs, pega=.02):
    """Une cerrando rendijas de hasta 2·pega metros."""
    gs = [g for g in gs if g is not None and not g.is_empty]
    if not gs:
        return Polygon()
    return unary_union(shapely.buffer(gs, pega, join_style="mitre")).buffer(-pega, join_style="mitre")


def anillos(g):
    """Todos los anillos de un polígono o de varios, con lo macizo a la izquierda."""
    for p in getattr(g, "geoms", [g]):
        if p.geom_type != "Polygon" or p.is_empty:
            continue
        q = orient(p, 1.0)
        yield np.asarray(q.exterior.coords)[:, :2]
        for h in q.interiors:
            yield np.asarray(h.coords)[:, :2]


def tramos(anillo, largo):
    """Parte un anillo en segmentos de `largo` metros como mucho."""
    a, b = anillo[:-1], anillo[1:]
    l = np.hypot(*(b - a).T)
    n = np.maximum(1, np.ceil(l / largo)).astype(int)
    k = np.repeat(np.arange(len(a)), n)
    i = np.concatenate([np.arange(q) for q in n]) if len(n) else np.zeros(0)
    d = (b - a)[k]
    return a[k] + d * (i / n[k])[:, None], a[k] + d * ((i + 1) / n[k])[:, None]


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Mapa:
    def __init__(self, datos):
        self.datos = datos
        self.guarda = {}
        capa = lambda c: sorted(tuple(int(v) for v in n.split(".")[0].split("_")) for n in (os.listdir(os.path.join(datos, c)) if os.path.isdir(os.path.join(datos, c)) else ()) if n[:1] in "-0123456789")
        self.teselas = capa("terreno") or capa("calzadas")       # las que hay en el disco: indice.json puede ir por delante o por detrás
        self.lejanas = []                                         # las del anillo que ya están hechas (haz_anillo.py): ahí el mapa sigue
        f = os.path.join(AQUI, "indice_lejos.json")
        if os.path.exists(f) and os.path.normcase(os.path.abspath(datos)) == os.path.normcase(os.path.join(os.path.dirname(AQUI), "datos")):
            with open(f, encoding="utf-8") as h:
                self.lejanas = sorted({tuple(t) for t in json.load(h)["teselas"]} - set(self.teselas))
        self.propias = set(self.teselas)

    def anillo(self):
        """El mismo mapa, para trabajar en las teselas lejanas en vez de en las de cerca."""
        o = copy.copy(self)
        o.teselas, o.lejanas = self.lejanas, []
        return o

    def capa(self, capa, t):
        k = (capa, t)
        if k not in self.guarda:
            if len(self.guarda) > 400:
                self.guarda.clear()
            self.guarda[k] = lee(self.datos if t in self.propias else os.path.join(self.datos, "corona"), capa, t)      # las de fuera, del anillo: así una calle no se acaba en la raya de su tesela
        return self.guarda[k]

    def cerca(self, capa, t):
        for j in (-1, 0, 1):
            for i in (-1, 0, 1):
                yield from self.capa(capa, (t[0] + i, t[1] + j))

    def poligonos(self, capa, t, marco):
        for q in self.cerca(capa, t):
            g = poligono(q.get("poligono"))
            if g is not None and g.intersects(marco):
                yield q, g

    def arena(self):
        """Toda la arena que hay medida, junta (datos\\calles\\playa.json)."""
        if not hasattr(self, "arena_"):
            f, g = os.path.join(self.datos, "calles", "playa.json"), []
            for q in json.load(open(f, encoding="utf-8")).get("suelos", ()) if os.path.exists(f) else ():
                z = q.get("zona") or ()
                if q.get("que") == "arena" and len(z) > 2:
                    g.append(Polygon(z if not isinstance(z[0][0], (list, tuple)) else z[0], [h for h in q.get("huecos") or [] if len(h) > 2]).buffer(0))
            self.arena_ = unary_union(g) if g else Polygon()
        return self.arena_

    def terreno(self, t):
        f = os.path.join(self.datos, "terreno", "%d_%d.bin" % t)
        if not os.path.exists(f):
            f = os.path.join(self.datos, "corona", "terreno", "%d_%d.bin" % t)
        if not os.path.exists(f):
            return np.zeros((NZ, NZ), "<f4")
        z = np.fromfile(f, "<f4")
        if z.size != NZ * NZ:
            raise SystemExit("terreno %s: %d alturas y tenían que ser %d" % (f, z.size, NZ * NZ))
        z = z.reshape(NZ, NZ)
        malo = ~np.isfinite(z)
        if malo.any():
            print("   terreno %d_%d: %d alturas sin dato, se rellenan con las de al lado" % (*t, malo.sum()))
            i = ndimage.distance_transform_edt(malo, return_distances=False, return_indices=True)
            z = z[tuple(i)] if not malo.all() else np.zeros_like(z)
        return z.astype("<f4")


def tesela(m, t):
    x0, y0 = t[0] * LADO, t[1] * LADO
    marco, mas = box(x0, y0, x0 + LADO, y0 + LADO), box(x0, y0, x0 + LADO, y0 + LADO).buffer(4, join_style="mitre")
    calles = [(q, corta(g, mas)) for q, g in m.poligonos("calzadas", t, mas)]
    aceras = une([corta(g, mas) for _, g in m.poligonos("aceras", t, mas)])
    casas = une([poligono(p["poligono"]) for e in m.cerca("edificios", t) for p in e.get("partes", [])], .05).intersection(mas)
    calzada = une([g for _, g in calles]).simplify(.012).difference(casas.buffer(.15, join_style="mitre"))      # si el mapa pone una casa encima de la calle, la calzada acaba en la casa
    hay_aceras = not aceras.is_empty
    lomas = [q for q in haz_cosas.de_sitios(m.datos, "loma") if Point(q["centro"]).buffer(q["radio"] + 3).intersects(mas)]
    for q in lomas:                                               # una isleta con montículo: el bordillo va a 25 cm de su pie, y el adoquín de alrededor se pisa
        c = Point(q["centro"])
        calzada = calzada.union(c.buffer(q["radio"] + 2.4, 48).intersection(mas)).difference(c.buffer(q["radio"] + .25, 48))
    # ---- distancia al borde de la calzada, con su signo
    pon = Affine(PASO, 0, x0 - PASO / 2, 0, PASO, y0 - PASO / 2)
    dentro = features.rasterize([(calzada, 1)], out_shape=(N, N), transform=pon, dtype="uint8") if not calzada.is_empty else np.zeros((N, N), "uint8")
    dist = np.full((N, N), 9.0, "f4")
    alto = np.zeros((N, N), "f4")
    A, B = [], []
    for a in anillos(calzada) if not calzada.is_empty else ():
        p, q = tramos(a, 1.0)
        A.append(p), B.append(q)
    if A:
        A, B = np.concatenate(A), np.concatenate(B)
        l = np.hypot(*(B - A).T)
        ok = l > 1e-4
        A, B, l = A[ok], B[ok], l[ok]
        medio, d = (A + B) / 2, (B - A) / l[:, None]
        fuera = np.stack([d[:, 1], -d[:, 0]], 1)                 # la calzada queda a la izquierda
        # ---- lo que levanta el bordillo en cada trozo
        if hay_aceras:
            shapely.prepare(aceras)
            h = np.where(shapely.contains_xy(aceras, *(medio + fuera * .30).T), ALTO, 0.0)
        else:                                                     # sin datos de aceras: la hay donde hay casas cerca
            h = np.where(shapely.distance(shapely.points(medio), casas) < 14, ALTO, 0.0) if not casas.is_empty else np.zeros(len(medio))
        lineas = [(q, LineString(q["linea"])) for q in m.cerca("bordillos", t) if len(q.get("linea", ())) > 1]
        lineas = [(q, g) for q, g in lineas if g.intersects(mas)]
        if lineas:
            arbol = shapely.STRtree([g for _, g in lineas])
            pts = shapely.points(medio)
            i, k = arbol.query_nearest(pts, max_distance=.6, all_matches=False)
            s = shapely.line_locate_point(np.array([lineas[j][1] for j in k], dtype=object), pts[i]) if len(i) else []
            for a, b, c in zip(i, k, s):
                q = lineas[b][0]
                h[a] = q.get("alto", ALTO)
                for s0, s1 in q.get("rebajado") or ():
                    if s0 - .1 <= c <= s1 + .1:
                        h[a] = min(h[a], VADO)
        # ---- cada trozo cuenta en las casillas que tiene a menos de 1,3 m
        r = 1.32
        lo = np.floor((np.minimum(A, B) - r - (x0, y0)) / PASO).astype(int) + 1
        hi = np.floor((np.maximum(A, B) + r - (x0, y0)) / PASO).astype(int) + 1
        lo, hi = np.clip(lo, 0, N), np.clip(hi, 0, N)
        ejes = np.arange(N) * PASO
        for k in np.flatnonzero((hi > lo).all(1)):
            i0, j0, i1, j1 = *lo[k], *hi[k]
            px, py = ejes[i0:i1][None, :] + x0 - A[k, 0], ejes[j0:j1][:, None] + y0 - A[k, 1]
            u = np.clip(px * d[k, 0] + py * d[k, 1], 0, l[k])
            q = np.hypot(px - u * d[k, 0], py - u * d[k, 1])
            D = dist[j0:j1, i0:i1]
            w = q < D
            D[w] = q[w]
            alto[j0:j1, i0:i1][w] = h[k]
    signo = np.where(dentro == 1, -dist, dist)
    borde = np.clip(np.round(128 + signo * 100), 1, 255).astype("uint8")
    # ---- cuánto levanta la acera: la del bordillo más cercano; en un vado sube hasta los 14 cm hacia dentro
    d2, a2 = signo[::2, ::2], alto[::2, ::2]
    cerca = np.abs(d2) < 1.27
    if cerca.any():
        i = ndimage.distance_transform_edt(~cerca, return_distances=False, return_indices=True)
        base = a2[tuple(i)]
        lleno = np.where(base > 0, ALTO, 0.0)
        exacto = np.where(base > 0, base + (np.maximum(lleno, base) - base) * suave(0, FONDO, np.maximum(d2, 0)), 0)
        w = suave(.75, 1.25, np.where(cerca, d2, np.where(d2 > 0, 9, 0)))
        acera = exacto * (1 - w) + ndimage.gaussian_filter(lleno, 3) * w
    else:
        acera = np.zeros((N2, N2))
    acera = np.clip(np.round(acera * 100), 0, 40).astype("uint8")
    for q in lomas:                                               # z = base + (alto − base) · (1 + cos(π·r/radio)) / 2, en metros sobre el terreno
        X, Y = np.meshgrid(np.arange(N2) * PASO * 2 + x0 - q["centro"][0], np.arange(N2) * PASO * 2 + y0 - q["centro"][1])
        r = np.hypot(X, Y)
        w = r < q["radio"] + 1.2
        acera[w] = np.round(100 * (q["base"] + (q["alto"] - q["base"]) * (1 + np.cos(np.pi * np.minimum(r[w] / q["radio"], 1))) / 2)).astype("uint8")
    arena = m.arena().intersection(mas).difference(calzada)       # la arena de la playa se pinta a ras del terreno, sin lo que levanta la acera (playa.py la sube 2 cm)
    if not arena.is_empty:
        k = np.arange(N2) * PASO * 2
        acera[shapely.contains_xy(arena, *np.meshgrid(k + x0, k + y0))] = 2
    # ---- de qué es el suelo
    pon3 = Affine(1, 0, x0 - .5, 0, 1, y0 - .5)
    formas = [(marco.buffer(2), TIPO["tierra"])]
    if not casas.is_empty:
        formas.append((casas.buffer(9), TIPO["acera"]))
    formas += [(g, PARCELA.get(q.get("tipo"), TIPO["tierra"])) for q, g in m.poligonos("parcelas", t, marco)]
    formas += [(g, TIPO["agua"]) for q, g in m.poligonos("agua", t, marco)] if m.capa("agua", t) else []
    if hay_aceras:
        formas.append((aceras.buffer(.6), TIPO["acera"]))
    formas += [(g, FIRME.get(q.get("firme"), 0)) for q, g in calles if not g.is_empty]
    tipo = features.rasterize(formas, out_shape=(N3, N3), transform=pon3, dtype="uint8", fill=TIPO["tierra"])
    return dict(z=m.terreno(t), borde=borde, acera=acera, tipo=tipo), calzada.intersection(marco)


def puntas(M):
    """Qué hay en cada punta de cada muro, con la misma cuenta que src/physics/walls.ts: 1 = suelta, 2 = pico con el siguiente, 0 = nada."""
    n = len(M)
    de, a, sigue = np.ones(n, "uint8"), np.ones(n, "uint8"), np.full(n, -1, "int32")
    if not n:
        return de, a, sigue
    dx, dy = M[:, 2] - M[:, 0], M[:, 3] - M[:, 1]
    l = np.maximum(np.hypot(dx, dy), 1e-9)
    ux, uy = dx / l, dy / l
    arbol = cKDTree(M[:, :2])
    q, k = arbol.query(M[:, 2:4], k=min(3, n), distance_upper_bound=.30)
    q, k = np.atleast_2d(q.T).T, np.atleast_2d(k.T).T
    for c in range(k.shape[1] - 1, -1, -1):                      # el más cercano que no sea él mismo
        vale = np.isfinite(q[:, c]) & (k[:, c] != np.arange(n))
        sigue[vale] = k[vale, c]
    hay = np.flatnonzero(sigue >= 0)
    b = sigue[hay]
    gira = ux[hay] * uy[b] - uy[hay] * ux[b]
    a[hay] = np.where(gira > .003, 2, 0)
    de[b] = 0
    return de, a, sigue


def frente(q):
    """El cierre de una finca que da a la calle (haz_frentes.py): los trozos macizos, de 18 cm hacia dentro, y el alto de lo que no deja ver."""
    (x0, y0), (x1, y1) = q["linea"][0], q["linea"][-1]
    l = math.hypot(x1 - x0, y1 - y0)
    if l < .05:
        return [], 0
    ux, uy, s, de, trozos, peso, alto = (x1 - x0) / l, (y1 - y0) / l, 0.0, None, [], 0.0, 0.0
    pon = lambda a, b: trozos.append(Polygon([(x0 + ux * a, y0 + uy * a), (x0 + ux * b, y0 + uy * b), (x0 + ux * b - uy * .18, y0 + uy * b + ux * .18), (x0 + ux * a - uy * .18, y0 + uy * a + ux * .18)]))
    for t in q.get("tramos", ()):
        w = t.get("ancho", 0)
        if t.get("que") == "hueco":
            if de is not None:
                pon(de, s)
            de = None
        else:
            de = s if de is None else de
            peso, alto = peso + w, alto + w * ((t.get("base") or {}).get("alto") or t.get("alto") or 1.0)
        s += w
    if de is not None:
        pon(de, min(s, l) if s < l + .3 else l)
    return [p for p in trozos if p.area > .005], alto / max(peso, 1e-6)


def escribe(f, meta, arrays):
    """De golpe: quien lo esté leyendo ve el viejo entero o el nuevo entero."""
    write_pack(f + ".nuevo", meta, arrays, gz=True)
    haz_cosas.pon(f + ".nuevo", f)


def choques(m, calzadas, cuenta, sale, calle_=None):
    """Muros y objetos de todo el mapa."""
    casas, tapias, vallas, cierres, altos = [], [], [], [], []
    for t in m.teselas:
        f = os.path.join(os.path.dirname(sale), "frentes", "%d_%d.json" % t)
        if os.path.exists(f):
            with open(f, encoding="utf-8") as h:
                d = json.load(h)
            for q in d.get("frentes", ()):
                g, alto = frente(q)
                tapias += g
                cierres.append(LineString(q["linea"]))
                altos.append(alto)
            for q in d.get("vecinos", ()):
                if len(q.get("linea", ())) > 1 and LineString(q["linea"]).length > .05:
                    g = LineString(q["linea"])
                    tapias.append(g.buffer(.09, cap_style="flat", join_style="mitre"))
                    cierres.append(g)
                    altos.append(q.get("alto") or 1.8)
        for e in m.capa("edificios", t):
            for p in e.get("partes", []):
                if (p.get("alto") or 3) < 1.2:
                    continue
                g = poligono(p["poligono"])
                if g is not None and g.area > .5:
                    casas.append(g)
        for q in () if os.path.exists(f) else m.capa("tapias", t):
            if len(q.get("linea", ())) < 2 or (q.get("alto") or 1) < .25:
                continue
            g = LineString(q["linea"])
            cierres.append(g)
            altos.append(q.get("alto") or 1.4)
            g = g.buffer(.09, cap_style="flat", join_style="mitre")
            (tapias if q.get("tipo", "muro").startswith("muro") else vallas).append(g)
    bloques = []
    for g, alto in haz_cosas.bloques(m.datos):                    # lo macizo medido con su contorno (la estación de bombeo de la avenida, las casetas del aparcamiento): choca aunque esté sobre el asfalto
        if any((math.floor(g.centroid.x / LADO), math.floor(g.centroid.y / LADO)) == tuple(t) for t in [*m.teselas, *m.lejanas]):
            bloques.append(g)
            cierres.append(LineString(g.exterior.coords))
            altos.append(alto)
    casa = une(casas, .04)
    calle = une(calzadas)
    tapia = une(tapias, .01)
    encima = tapia.intersection(calle).area
    if encima > .05:                                              # una tapia no cruza una calle: es un fallo del mapa, y ahí no se choca
        cuenta["ojo_tapias_que_cruzan_la_calzada_m"] = round(encima / .18, 1)
        tapia = tapia.difference(calle.buffer(.05, join_style="mitre"))
    duro = unary_union([casa, tapia, *bloques])
    encima = casa.intersection(calle).area
    if encima > .5:
        cuenta["ojo_casas_sobre_la_calzada_m2"] = round(encima, 1)
    blando = une(vallas, .01).difference(duro.buffer(.02)).difference(calle.buffer(.10, join_style="mitre")) if vallas else Polygon()
    filas, alto_z = [], Alturas(m)
    arbol = shapely.STRtree(cierres) if cierres else None
    if not casa.is_empty:
        shapely.prepare(casa)
    for g, clase in ((duro, None), (blando, 1)):
        for r in anillos(g.simplify(.03)) if not g.is_empty else ():
            a, b = r[:-1], r[1:]
            ok = np.hypot(*(b - a).T) > .02
            a, b = a[ok], b[ok]
            if len(a) < 3:
                continue
            c = (a + b) / 2
            k = np.full(len(a), clase) if clase is not None else np.where(shapely.dwithin(casa, shapely.points(c), .06), 2, 0) if not casa.is_empty else np.zeros(len(a))
            h = np.where(k == 2, 6.0, 1.6)                        # alto sobre el suelo: de las casas, el que tape la vista; de las tapias, lo macizo
            if cierres and (k != 2).any():
                w = np.flatnonzero(k != 2)
                h[w] = np.asarray(altos)[arbol.nearest(shapely.points(c[w]))]
            filas.append(np.column_stack([a, b, h, k]))
    # el fin del mapa: una valla blanda en el borde de cada tesela que no tiene vecina
    hay = {*m.teselas, *m.lejanas}
    fin = []
    for tx, ty in sorted(hay):
        x0, y0, x1, y1 = tx * LADO + .5, ty * LADO + .5, (tx + 1) * LADO - .5, (ty + 1) * LADO - .5
        for (i, j), s in (((0, 1), (x0, y1, x1, y1)), ((1, 0), (x1, y1, x1, y0)), ((0, -1), (x1, y0, x0, y0)), ((-1, 0), (x0, y0, x0, y1))):
            if (tx + i, ty + j) not in hay:                      # el lado libre, a la derecha de quien va del primer punto al segundo: hacia dentro del mapa
                p, q = np.array(s[:2]), np.array(s[2:])
                e = (q - p) / LADO * .5
                fin.append([*(p - e), *(q + e), 1.2, 1])
    # los coches aparcados: cuatro paredes cada uno, los últimos de la lista y en el orden de haz_cosas.py
    C = (calle_ or {}).get("coches", np.zeros((0, 8)))
    coches = np.zeros((0, 6))
    if len(C):
        medida = np.array([(q["largo"] / 2, q["ancho"] / 2, q["centro"]) for q in haz_cosas.MODELOS])[calle_["modelo"]]
        sn, cs = np.sin(C[:, 3]), np.cos(C[:, 3])
        cx, cy = C[:, 0] + sn * medida[:, 2], C[:, 1] + cs * medida[:, 2]
        e = [np.column_stack([cx + a * medida[:, 1] * cs + b * medida[:, 0] * sn, cy - a * medida[:, 1] * sn + b * medida[:, 0] * cs]) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        coches = np.stack([np.column_stack([e[k], e[(k + 1) % 4], np.full(len(C), 1.30), np.full(len(C), 3)]) for k in range(4)], 1).reshape(-1, 6)
    M = np.concatenate(filas + [np.array(fin, float).reshape(-1, 6), coches]) if filas or fin or len(coches) else np.zeros((0, 6))
    if len(M):
        M[:, 4] += alto_z((M[:, 0] + M[:, 2]) / 2, (M[:, 1] + M[:, 3]) / 2) + ALTO
    de, a, sigue = puntas(M)
    # ---- objetos
    nombres, S, fuera = list(COSAS), [], 0
    K, tipo = (calle_ or {}).get("cosas", np.zeros((0, 8))), (calle_ or {}).get("tipo", np.zeros(0, int))
    como = {"farola_alta": "farola", "ceda": "senal", "stop": "senal", "redonda": "senal", "cuadrada": "senal", "placa": "senal", "cartel": "senal", "triangulo": "senal", "curva": "senal", "flecha": "senal", "semaforo_brazo": "semaforo", "semaforo_poste": "semaforo_bajo", "bombeo": "parada", "barandilla_acera": "parada", "tubo": "parada", "tablon": "parada"}
    def de_nombre(q):
        q = como.get(q, q)
        if q not in nombres:
            print("OJO: cosa sin choque propio, va como poste:", q, file=sys.stderr)
            q = "poste"
        return nombres.index(q)
    de_calle = [[q[0], q[1], haz_cosas.CLASES[k][1], haz_cosas.CLASES[k][2], de_nombre(haz_cosas.CLASES[k][0].split("#")[0])] for q, k in zip(K, tipo)]        # los primeros, y en su orden
    if not calle.is_empty:
        shapely.prepare(calle)
    pintadas = os.path.isdir(os.path.join(os.path.dirname(sale), "teselas"))      # los troncos salen de los árboles que se pintan (haz_troncos.py, después de haz_teselas.py). Los del mapa, solo en el barrio inventado
    for t in m.teselas:
        for q in m.capa("arboles", t) if not pintadas else ():
            x, y, h, copa, esp = (list(q) + [5, 3, "arbol"])[:5] if isinstance(q, (list, tuple)) else (q["x"], q["y"], q.get("alto", 5), q.get("copa", 3), q.get("especie", "arbol"))
            esp = (esp or "arbol").lower()
            r = next((v for k, v in TRONCO.items() if esp.startswith(k)), .16)
            clase = "seto" if r == 0 else "palmera" if esp.startswith("palmera") else "arbol"
            S.append([x, y, COSAS["seto"][0] if r == 0 else r * min(1.4, max(.6, (h or 5) / 7)), min(h or 5, 9), nombres.index(clase)])
        for q in m.capa("mobiliario", t):
            if calle_ is not None and str(q[3] if isinstance(q, (list, tuple)) else q["tipo"]).lower().split(":")[0] in haz_cosas.MIAS:
                continue                                          # ya van con las de la calle
            x, y, rumbo, que = q[:4] if isinstance(q, (list, tuple)) else (q["x"], q["y"], q.get("rumbo", 0), q["tipo"])
            que = str(que).lower().split(":")[0]
            que = OTROS.get(que, que)
            que = que if que in COSAS else next((k for k in COSAS if que.startswith(k)), "mueble")
            S.append([x, y, COSAS[que][0], COSAS[que][1], nombres.index(que)])
    S = np.array(S, float).reshape(-1, 5)
    if len(S) and not calle.is_empty:                            # nada plantado en medio de la calzada: es un error del mapa
        dentro = shapely.contains_xy(calle, S[:, 0], S[:, 1]) & (shapely.distance(calle.boundary, shapely.points(S[:, :2])) > .25)
        fuera = int(dentro.sum())
        S = S[~dentro]
    S = np.concatenate([np.array(de_calle, float).reshape(-1, 5), S])
    if len(S):
        S[:, 3] += alto_z(S[:, 0], S[:, 1])
    cuenta.update(coches=len(C), cosas=len(K), muros=len(M), fachada=int((M[:, 5] == 2).sum()), tapia=int((M[:, 5] == 0).sum()), valla=int((M[:, 5] == 1).sum()), objetos=len(S), objetos_en_la_calzada_quitados=fuera)
    return M, de, a, sigue, S, nombres


class Alturas:
    """Altura del terreno en cualquier punto."""
    def __init__(self, m):
        self.m, self.z = m, {}

    def __call__(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        o = np.zeros(len(x))
        tx, ty = np.floor(x / LADO).astype(int), np.floor(y / LADO).astype(int)
        for t in {(int(a), int(b)) for a, b in zip(tx, ty)}:
            if t not in self.z:
                self.z[t] = self.m.terreno(t) if t in self.m.teselas or t in self.m.lejanas else None
            z, w = self.z[t], (tx == t[0]) & (ty == t[1])
            if z is not None:
                o[w] = ndimage.map_coordinates(z, [(y[w] - t[1] * LADO) / 2, (x[w] - t[0] * LADO) / 2], order=1, mode="nearest")
        return o


class Pisa:
    """Lo que pisa el coche, con la misma cuenta que src/barrio/suelo.ts: quien hace las mallas puede poner lo que se ve a esa altura.

        from haz_suelo import Pisa
        P = Pisa(r"mundo")
        P.terreno(x, y)     altura de la calzada
        P.acera(x, y)       lo que levanta lo que no es calzada, junto a ese punto: .14, menos en los vados, 0 donde no hay bordillo
        P(x, y)             altura que pisa la rueda
    """
    def __init__(self, sale):
        self.sale, self.t = os.path.join(sale, "suelo"), {}

    def _mira(self, cual, x, y, paso, falta=0.0):
        x, y = np.asarray(x, float), np.asarray(y, float)
        forma, x, y = x.shape, x.ravel(), y.ravel()
        o, k = np.full(len(x), falta), np.floor(x / LADO).astype(np.int64) * 65536 + np.floor(y / LADO).astype(np.int64)
        if len(k) == 0:
            return o.reshape(forma)
        if (k == k[0]).all():
            trozos = [np.arange(len(k))]
        else:                                                     # los puntos, juntos por teselas: con el mapa entero son millones, y mirarlos todos por cada tesela no acaba
            q = np.argsort(k, kind="stable")
            trozos = np.split(q, np.flatnonzero(np.diff(k[q])) + 1)
        for w in trozos:
            t = (math.floor(x[w[0]] / LADO), math.floor(y[w[0]] / LADO))
            if t not in self.t:
                f = os.path.join(self.sale, "%d_%d.pack" % t)
                f = f if os.path.exists(f) else os.path.join(LOSAS, "%d_%d.pack" % t)
                if len(self.t) >= 260:                            # la que hace más que no se mira deja su sitio: con cuatro kilómetros no caben todas
                    del self.t[next(iter(self.t))]
                self.t[t] = {k: v for k, v in read_pack(f)[1].items() if k in ("z", "borde", "acera")} if os.path.exists(f) else None
            else:
                self.t[t] = self.t.pop(t)
            if self.t[t] is not None:
                Z = self.t[t][cual]
                u, v = np.clip((x[w] - t[0] * LADO) / paso, 0, Z.shape[1] - 1), np.clip((y[w] - t[1] * LADO) / paso, 0, Z.shape[0] - 1)
                i, j = np.minimum(u.astype(int), Z.shape[1] - 2), np.minimum(v.astype(int), Z.shape[0] - 2)
                a, b = u - i, v - j
                o[w] = (Z[j, i] * (1 - a) + Z[j, i + 1] * a) * (1 - b) + (Z[j + 1, i] * (1 - a) + Z[j + 1, i + 1] * a) * b
        return o.reshape(forma)

    def terreno(self, x, y):
        return self._mira("z", x, y, 2.0)

    def acera(self, x, y):
        return self._mira("acera", x, y, PASO2) / 100

    def borde(self, x, y):
        return (self._mira("borde", x, y, PASO, 255.0) - 128) / 100

    def __call__(self, x, y):
        return self.terreno(x, y) + self.acera(x, y) * suave(-.06, .06, self.borde(x, y))


def pinta_de(m, red):
    """Dónde cae la pintura en cada calle: tramo["pinta"] = [[s, izquierda, centro, derecha]…] cada 4 m, en metros a la derecha de su eje; null donde no hay raya. Por ahí se guían el robot y la ayuda del volante."""
    puntos = {"eje": [], "borde": []}
    for t in m.teselas:
        for w in m.capa("marcas", t):
            if w.get("tipo") in puntos and len(w.get("linea") or ()) > 1:
                L = np.array(w["linea"], float)[:, :2]
                d = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]
                if d[-1] > 3:
                    s = np.arange(0, d[-1], .8)
                    p = np.column_stack([np.interp(s, d, L[:, 0]), np.interp(s, d, L[:, 1])])
                    g = np.gradient(p, axis=0)
                    puntos[w["tipo"]].append(np.column_stack([p, g / np.maximum(np.hypot(*g.T), 1e-9)[:, None]]))
    puntos = {k: np.concatenate(v) if v else np.zeros((0, 4)) for k, v in puntos.items()}
    arbol = {k: cKDTree(v[:, :2]) for k, v in puntos.items() if len(v)}
    n = 0
    for t in red.get("tramos", ()):
        L = np.array(t["linea"], float)[:, :2]
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]
        t.pop("pinta", None)
        if d[-1] < 6 or not arbol:
            continue
        k = np.arange(2, d[-1] - 1, 4.0)
        if all(np.isinf(a.query(np.column_stack([np.interp(k, d, L[:, 0]), np.interp(k, d, L[:, 1])]), distance_upper_bound=9.5)[0]).all() for a in arbol.values()):      # las más: sin una raya cerca
            continue
        en, sale = lambda s: np.array([np.interp(s, d, L[:, 0]), np.interp(s, d, L[:, 1])]), []
        for s in np.arange(2, d[-1] - 1, 4.0):
            p, g = en(s), en(min(s + 2, d[-1])) - en(max(s - 2, 0))
            g = g / max(np.hypot(*g), 1e-9)
            lat = {}
            for k, a in arbol.items():
                q = puntos[k][a.query_ball_point(p, 9.5)]
                r = q[:, :2] - p
                q, r = q[ok := (np.abs(r @ g) < .7) & (np.abs(q[:, 2:] @ g) > .94)], r[ok]
                lat[k] = np.sort(r @ np.array([g[1], -g[0]]))
            c, b = lat.get("eje", np.zeros(0)), lat.get("borde", np.zeros(0))
            c = c[np.abs(c) < 5]
            c = None if t.get("sentido") or not len(c) else float(c[np.abs(c).argmin()])
            izq, der = b[b < (c or 0) - (2.3 if c is not None else 1.1)], b[b > (c or 0) + (2.3 if c is not None else 1.1)]
            v = [izq.max() if len(izq) else None, c, der.min() if len(der) else None]
            if c is not None or v[0] is not None and v[2] is not None:
                sale.append([round(float(s), 1), *(None if q is None else round(float(q), 2) for q in v)])
        if sale:
            t["pinta"] = sale
            n += 1
    return n


def cortadas(P, red, hay):
    """Calles por las que el mapa no deja pasar: donde el eje se queda sin calzada, o no hay 2,2 m libres junto a él, tres metros seguidos o más. {tramo: metros}."""
    q = np.arange(-6, 6.01, .25)
    n_, x_, y_, h_ = [], [], [], []
    for n, t in enumerate(red.get("tramos", ())):
        if NO_PASEA.search(t["tipo"]) or t.get("puente"):
            continue
        L = np.array(t["linea"], float)
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]
        if d[-1] < 1:
            continue
        s = np.arange(.5, d[-1], 1.0)
        x, y = np.interp(s, d, L[:, 0]), np.interp(s, d, L[:, 1])
        k = np.clip(np.searchsorted(d, s, "right") - 1, 0, len(L) - 2)
        h = np.arctan2(L[k + 1, 0] - L[k, 0], L[k + 1, 1] - L[k, 1])
        ok = np.array([(int(a), int(b)) in hay for a, b in zip(np.floor(x / LADO), np.floor(y / LADO))])
        n_.append(np.full(ok.sum(), n)), x_.append(x[ok]), y_.append(y[ok]), h_.append(h[ok])
    if not n_ or not sum(map(len, n_)):
        return {}
    n_, x, y, h = map(np.concatenate, (n_, x_, y_, h_))
    dentro = np.zeros((len(x), len(q)), bool)
    orden = np.lexsort((np.floor(y / LADO), np.floor(x / LADO)))
    for w in np.array_split(orden, len(orden) // 30000 + 1):      # a trozos y por teselas: entero son varios gigas
        dentro[w] = P.borde(x[w, None] + np.cos(h)[w, None] * q, y[w, None] - np.sin(h)[w, None] * q) < -.02
    c = np.argmin(np.where(dentro, np.abs(q), 99.0), 1)            # el trozo de calzada más cercano al eje, y lo que mide de lado a lado
    i = np.arange(len(n_))
    r = np.cumsum(~dentro, 1)
    ancho = (dentro & (r == r[i, c][:, None])).sum(1) * .25
    malo = ~dentro[i, c] | (np.abs(q[c]) > 3.5) | (ancho < 2.2)
    o, j = {}, 0
    while j < len(malo):
        if malo[j]:
            k = j
            while k + 1 < len(malo) and malo[k + 1] and n_[k + 1] == n_[j]:
                k += 1
            if k - j >= 2:
                o[int(n_[j])] = max(o.get(int(n_[j]), 0), k - j + 1)
            j = k
        j += 1
    # y los callejones que doblan en ángulo recto entre dos paredes: un coche de 4,7 m no gira ahí sin maniobrar
    for j in range(3, len(n_) - 3):
        n = int(n_[j])
        if n_[j - 3] == n and n_[j + 3] == n and red["tramos"][n]["tipo"] == "service" and ancho[j - 3:j + 4].min() < 5.2 and abs(math.remainder(h[j + 3] - h[j - 3], 2 * math.pi)) > 1.2:
            o[n] = max(o.get(n, 0), 1)
    return o


def huella(datos, t):
    """Fecha y tamaño de lo que entra en una tesela, y la parte de este guion que la hace: de los `import` a `puntas`."""
    yo = open(os.path.abspath(__file__), "rb").read()
    h = hashlib.sha256(yo[yo.index(b"import numpy"):yo.index(b"def puntas(")])
    for c in ("calzadas", "aceras", "bordillos", "parcelas", "agua", "edificios"):
        for j in (-1, 0, 1):
            for i in (-1, 0, 1):
                f = os.path.join(datos, c, "%d_%d.json" % (t[0] + i, t[1] + j))
                if not os.path.exists(f):
                    f = os.path.join(datos, "corona", c, "%d_%d.json" % (t[0] + i, t[1] + j))
                if os.path.exists(f):
                    s = os.stat(f)
                    h.update(("%s %d %d" % (f, s.st_size, s.st_mtime_ns)).encode())
    f = os.path.join(datos, "terreno", "%d_%d.bin" % t)
    f = f if os.path.exists(f) else os.path.join(datos, "corona", "terreno", "%d_%d.bin" % t)
    if os.path.exists(f):
        s = os.stat(f)
        h.update(("%d %d" % (s.st_size, s.st_mtime_ns)).encode())
    for q in haz_cosas.de_sitios(datos, "loma"):
        if math.hypot(q["centro"][0] - (t[0] + .5) * LADO, q["centro"][1] - (t[1] + .5) * LADO) < LADO:
            h.update(json.dumps(q, sort_keys=True).encode())
    return h.hexdigest()[:16]


def al_dia(f, h):
    try:
        return read_pack(f)[0].get("huella") == h
    except Exception:
        return False


def losa(arg):
    """Una losa del anillo, con la misma cuenta que las de cerca. No va al juego (allí la rehace anillo_suelo.ts): la necesita quien pone cosas en esas aceras."""
    datos, t, h = arg
    m = losa.m = getattr(losa, "m", None) or Mapa(datos)
    escribe(os.path.join(LOSAS, "%d_%d.pack" % t), dict(tx=t[0], ty=t[1], huella=h), tesela(m, t)[0])


def losas(m):
    os.makedirs(LOSAS, exist_ok=True)
    faltan = [(m.datos, t, h) for t in m.lejanas for h in [huella(m.datos, t)] if not al_dia(os.path.join(LOSAS, "%d_%d.pack" % t), h)]
    if len(faltan) > 6:
        with ProcessPoolExecutor(4) as pool:
            list(pool.map(losa, faltan, chunksize=2))
    else:
        for q in faltan:
            losa(q)
    return len(faltan)


def haz(datos, sale, solo=None, todo=False):
    t0 = time.time()
    m = Mapa(datos)
    if not m.teselas:
        raise SystemExit("en %s no hay ninguna tesela con terreno" % datos)
    sale = os.path.join(sale, "suelo")
    candado.coge(sale)
    calzadas, hechas = [], 0
    for t in m.teselas:
        f = os.path.join(sale, "%d_%d.pack" % t)
        h = huella(datos, t)
        vieja = None
        if os.path.exists(f) and not todo:
            try:
                vieja = read_pack(f)[0].get("huella")
            except Exception:
                vieja = None
        if (solo is None or t in solo) and vieja != h:
            a, calle = tesela(m, t)
            escribe(f, dict(tx=t[0], ty=t[1], huella=h), a)
            hechas += 1
            print("   %d_%d  %.0f KB  %.1f s" % (*t, os.path.getsize(f) / 1024, time.time() - t0), flush=True)
        else:
            marco = box(t[0] * LADO, t[1] * LADO, (t[0] + 1) * LADO, (t[1] + 1) * LADO)
            calle = une([g for _, g in m.poligonos("calzadas", t, marco)]).intersection(marco)
        calzadas.append(calle)
    cuenta = dict(teselas=len(m.teselas), hechas=hechas)
    mundo = os.path.dirname(sale)
    red, ini = ({}, None)
    for f in ("red.json", "inicio.json"):
        if os.path.exists(os.path.join(datos, f)):
            with open(os.path.join(datos, f), encoding="utf-8") as h:
                red, ini = (json.load(h), ini) if f == "red.json" else (red, json.load(h))
    f = os.path.join(datos, "corona", "puentes.json")             # las calles que van por un puente: su tablero lo trae la tesela (haz_anillo.py), y aquí debajo está la calle de abajo
    if os.path.exists(f):
        with open(f, encoding="utf-8") as h:
            sobre = {n for q in json.load(h)["puentes"] for n in q["osm"]}
        for q in red.get("tramos", ()):
            if q.get("osm") in sobre:
                q["puente"] = 1
        cuenta["puentes"] = sum("puente" in q for q in red.get("tramos", ()))
    cuenta["losas_del_anillo"] = losas(m)
    print("   losas  %.1f s" % (time.time() - t0), flush=True)
    calle = haz_cosas.haz(m, Pisa(mundo), red, mundo, ini)
    print("   cosas  %.1f s" % (time.time() - t0), flush=True)
    M, de, a, sigue, S, nombres = choques(m, calzadas, cuenta, sale, calle)
    tx, ty = np.array([*m.teselas, *m.lejanas]).T
    x0, y0, w, h = int(tx.min()), int(ty.min()), int(tx.max() - tx.min() + 1), int(ty.max() - ty.min() + 1)
    z50 = np.full((h * 5 + 1, w * 5 + 1), np.nan, "f4")
    for t in [*m.lejanas, *m.teselas]:
        z50[(t[1] - y0) * 5:(t[1] - y0) * 5 + 6, (t[0] - x0) * 5:(t[0] - x0) * 5 + 6] = m.terreno(t)[::25, ::25]
    malo = np.isnan(z50)
    z50 = z50[tuple(ndimage.distance_transform_edt(malo, return_distances=False, return_indices=True))]
    meta = dict(lado=LADO, teselas=[list(t) for t in m.teselas], z50=dict(x0=x0 * LADO, y0=y0 * LADO, paso=50), muros=MUROS, cosas=[dict(name=k, kind=COSAS[k][2], mass=COSAS[k][3]) for k in nombres], coches=dict(n=len(calle["coches"]), muro0=len(M) - 4 * len(calle["coches"])))
    escribe(os.path.join(sale, "suelo.pack"), meta, dict(muros=M[:, :5].astype("f4"), clase=M[:, 5].astype("u1"), de=de, a=a, sigue=sigue, objetos=S.astype("f4"), z50=z50))
    dobladas = 0
    for q in red.get("tramos", ()):                               # un eje no vuelve sobre sí mismo: fuera el punto donde gira más de 105 grados
        L, i = q["linea"], 1
        while i < len(L) - 1:
            (ax, ay), (bx, by), (cx, cy) = L[i - 1], L[i], L[i + 1]
            if abs(math.remainder(math.atan2(cx - bx, cy - by) - math.atan2(bx - ax, by - ay), 2 * math.pi)) > 1.83 and min(math.hypot(bx - ax, by - ay), math.hypot(cx - bx, cy - by)) < 12:
                del L[i]
                dobladas += 1
                i = max(i - 1, 1)
            else:
                i += 1
    cuenta["ejes_doblados"] = dobladas
    if ini and "x" in ini:                                        # el coche sale con las cuatro ruedas en la calzada, a 30 cm del bordillo o más: si no, se corre de lado lo justo
        P, h = Pisa(mundo), math.radians(ini.get("rumbo", 0))
        rueda = np.array([(-.85, 1.5), (.85, 1.5), (-.85, -1.45), (.85, -1.45)])
        for d in sorted(np.arange(-4, 4.01, .1), key=abs):
            x, y = ini["x"] + math.cos(h) * d, ini["y"] - math.sin(h) * d
            if P.borde(x + rueda[:, 0] * math.cos(h) + rueda[:, 1] * math.sin(h), y - rueda[:, 0] * math.sin(h) + rueda[:, 1] * math.cos(h)).max() < -.3:
                ini["x"], ini["y"] = round(x, 2), round(y, 2)
                cuenta["salida_corrida_m"] = round(float(d), 1)
                break
    malas = cortadas(Pisa(mundo), red, {*m.teselas, *m.lejanas})
    for n, l in malas.items():
        red["tramos"][n]["mal"] = l
    cuenta["calles_cortadas"] = len(malas)
    cuenta["calles_pintadas"] = pinta_de(m, red)
    for f in ("red.json", "inicio.json"):
        dato = red if f == "red.json" else ini
        if dato:
            with open(os.path.join(sale, f + ".nuevo"), "w", encoding="utf-8") as h:
                json.dump(dato, h, ensure_ascii=False, separators=(",", ":"))
            haz_cosas.pon(os.path.join(sale, f + ".nuevo"), os.path.join(sale, f))
        elif os.path.exists(os.path.join(datos, f)):
            shutil.copyfile(os.path.join(datos, f), os.path.join(sale, f + ".nuevo"))
            haz_cosas.pon(os.path.join(sale, f + ".nuevo"), os.path.join(sale, f))
        elif f == "inicio.json":                                  # sin punto de salida: el sitio de calzada más cercano al centro, mirando por donde la calle es más larga
            hueco = une(calzadas).buffer(-1.8)
            if not hueco.is_empty:
                p = shapely.shortest_line(hueco, Point(0, 0)).coords[0]
                largo = lambda r: LineString([p, (p[0] + 200 * math.sin(math.radians(r)), p[1] + 200 * math.cos(math.radians(r)))]).difference(hueco.buffer(.5).boundary.buffer(.01))
                rumbo = max(range(0, 360, 5), key=lambda r: getattr(largo(r), "geoms", [largo(r)])[0].length)
                json.dump(dict(x=round(p[0], 2), y=round(p[1], 2), rumbo=rumbo), open(os.path.join(sale, f), "w"))
    cuenta["lugares"] = lugares(datos, sale, [*m.teselas, *m.lejanas])
    cuenta["lejanas"] = len(m.lejanas)
    cuenta["segundos"] = round(time.time() - t0, 1)
    print("suelo:", json.dumps(cuenta, ensure_ascii=False))
    return cuenta


def lugares(datos, sale, teselas):
    """Los sitios a los que se puede ir (src/barrio/destinos.ts): datos\\lugares.json con un id para cada uno. x, y = donde se para el coche. Fuera los que quedan sin mapa y los que no son seguros."""
    f, S, hay = os.path.join(datos, "lugares.json"), [], {tuple(t) for t in teselas}
    if not os.path.exists(f):
        return 0
    with open(f, encoding="utf-8") as h:
        L = json.load(h)
    f, llano, solo = os.path.join(AQUI, "a_mano.json"), lambda q: haz_cosas.sin_acentos(q).lower().strip(), None
    if os.path.exists(f):                                         # "destinos": los únicos que se ofrecen, porque al llegar hay algo que ver. El cargador, aunque no se ofrezca, sigue cargando
        with open(f, encoding="utf-8") as h:
            solo = {llano(q) for q in json.load(h).get("destinos", ())} or None
    for q in L if isinstance(L, list) else L["lugares"]:
        callado = solo is not None and llano(q["nombre"]) not in solo
        if callado and "carga" not in q["tipo"]:
            continue
        if (math.floor(q["x"] / LADO), math.floor(q["y"] / LADO)) not in hay or float(q.get("seguro", 1)) < .6:
            continue
        i = "-".join(re.findall(r"[a-z0-9]+", haz_cosas.sin_acentos(q["nombre"]).lower()))
        S.append(dict(id=i if i not in {k["id"] for k in S} else i + "-%d" % len(S), nombre=q["nombre"], tipo=q["tipo"], calle=q.get("calle") or "", x=q["x"], y=q["y"], rumbo=q.get("rumbo", 0), **({"sitio": q["sitio"]} if q.get("sitio") else {}), **({"callado": 1} if callado else {})))
    with open(os.path.join(sale, "lugares.json.nuevo"), "w", encoding="utf-8") as h:
        json.dump(S, h, ensure_ascii=False, separators=(",", ":"))
    haz_cosas.pon(os.path.join(sale, "lugares.json.nuevo"), os.path.join(sale, "lugares.json"))
    return len(S)


# ---------------------------------------------------------------- un barrio inventado para probar
def inventa(datos):
    """Cuatro teselas alrededor del 0,0 con manzanas de casas. Mismo formato que los datos de verdad."""
    r = np.random.default_rng(7)
    X, Y = [-215, -120, -30, 62, 150, 220], [-218, -140, -64, 22, 108, 214]
    ancho = lambda i, v: 9.0 if i == 2 else 6.0 if i in (1, 4) else 7.0
    lineas, nodos, tramos_ = [], [[x, y] for y in Y for x in X], []
    n = lambda i, j: j * len(X) + i
    for j, y in enumerate(Y):
        lineas.append((LineString([(X[0], y), (X[-1], y)]), ancho(j, y)))
        for i in range(len(X) - 1):
            tramos_.append(dict(a=n(i, j), b=n(i + 1, j), linea=[[X[i], y], [X[i + 1], y]], ancho=ancho(j, y), carriles=1 if j == 1 else 2, sentido=1 if j == 1 else 0, nombre="Calle de la Fila %d" % j, limite=30 if ancho(j, y) < 9 else 50, tipo="residencial"))
    for i, x in enumerate(X):
        lineas.append((LineString([(x, Y[0]), (x, Y[-1])]), ancho(i, x)))
        for j in range(len(Y) - 1):
            tramos_.append(dict(a=n(i, j), b=n(i, j + 1), linea=[[x, Y[j]], [x, Y[j + 1]]], ancho=ancho(i, x), carriles=1 if i == 4 else 2, sentido=1 if i == 4 else 0, nombre="Calle de la Columna %d" % i, limite=30 if ancho(i, x) < 9 else 50, tipo="residencial"))
    calle = unary_union([g.buffer(a / 2, cap_style="square") for g, a in lineas])
    calle = calle.buffer(5.5).buffer(-5.5)                       # esquinas redondas
    acera = calle.buffer(1.8, join_style="round").difference(calle)
    z = lambda x, y: 3 + .012 * x + .006 * y + .25 * np.sin(x / 70) * np.cos(y / 55)
    edif, tapia, arbol, mueble = [], [], [], []
    for i in range(len(X) - 1):
        for j in range(len(Y) - 1):
            a, b = X[i] + ancho(i, 0) / 2 + 1.8, X[i + 1] - ancho(i + 1, 0) / 2 - 1.8
            c, d = Y[j] + ancho(j, 0) / 2 + 1.8, Y[j + 1] - ancho(j + 1, 0) / 2 - 1.8
            m = max(1, round((b - a) / 14))
            for k in range(m):
                x0, x1 = a + (b - a) * k / m, a + (b - a) * (k + 1) / m
                for lado in (0, 1):
                    y0, y1 = (c, (c + d) / 2) if lado == 0 else ((c + d) / 2, d)
                    f = 0 if (i + j) % 3 == 0 else 3.5           # unas manzanas a pie de acera, otras con jardín delante
                    q = [[x0, y0 + f], [x1, y0 + f], [x1, y0 + f + 10], [x0, y0 + f + 10]] if lado == 0 else [[x0, y1 - f - 10], [x1, y1 - f - 10], [x1, y1 - f], [x0, y1 - f]]
                    alto = float(r.choice([3.2, 6.4, 6.4, 9.6]))
                    cx, cy = (x0 + x1) / 2, (q[0][1] + q[2][1]) / 2
                    edif.append(((cx, cy), dict(id="P%d%d%d%d" % (i, j, k, lado), uso="vivienda", ano=1990, suelo=round(float(z(cx, cy)), 2), partes=[dict(poligono=[q], plantas=int(alto // 3), alto=alto, cumbrera=None, tejado="plano")], color_pared=None, color_techo=None, fachadas=[])))
                    if f:
                        yy = y0 + .1 if lado == 0 else y1 - .1
                        hueco = 3.0
                        tapia.append(((cx, yy), dict(linea=[[x0, yy], [x1 - hueco, yy]], alto=1.4, tipo="muro", color=None)))
            for x in np.arange(a + 6, b - 4, 18):
                arbol.append(((x, c - 1.3), [round(float(x), 2), round(c - 1.3, 2), 5.5, 3.5, "naranjo"]))
                mueble.append(((x + 8, d + 1.3), [round(float(x + 8), 2), round(d + 1.3, 2), 180, "farola"]))
    dibuja = lambda g: [[[round(float(x), 2), round(float(y), 2)] for x, y in a[:-1]] for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > .01 for a in [None] if False] or [
        [[[round(float(x), 2), round(float(y), 2)] for x, y in np.asarray(h.coords)[:-1, :2]] for h in [orient(p, 1.0).exterior, *orient(p, 1.0).interiors]] for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > .01]
    guarda = lambda capa, t, d: (os.makedirs(os.path.join(datos, capa), exist_ok=True), open(os.path.join(datos, capa, "%d_%d.json" % t), "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False)))
    ts = [(-1, -1), (0, -1), (-1, 0), (0, 0)]
    for t in ts:
        b = box(t[0] * LADO, t[1] * LADO, (t[0] + 1) * LADO, (t[1] + 1) * LADO)
        guarda("calzadas", t, [dict(poligono=p, firme="asfalto", nombre="") for p in dibuja(calle.intersection(b))])
        guarda("aceras", t, [dict(poligono=p, tipo="baldosa") for p in dibuja(acera.intersection(b))])
        en = lambda L: [d for (x, y), d in L if math.floor(x / LADO) == t[0] and math.floor(y / LADO) == t[1]]
        for capa, L in (("edificios", edif), ("tapias", tapia), ("arboles", arbol), ("mobiliario", mueble)):
            guarda(capa, t, en(L))
        vados, borde = [], calle.boundary
        for g in getattr(borde, "geoms", [borde]):
            c = np.asarray(g.coords)[::-1, :2]                   # la calzada, a la derecha
            l = LineString(c)
            if l.intersects(b):
                s = np.arange(9, l.length - 6, 31.0)
                vados.append(dict(linea=[[round(float(x), 2), round(float(y), 2)] for x, y in c], alto=.14, rebajado=[[round(float(q), 1), round(float(q) + 3, 1)] for q in s]))
        guarda("bordillos", t, vados)
        os.makedirs(os.path.join(datos, "terreno"), exist_ok=True)
        e = np.arange(NZ) * 2.0
        z(e[None, :] + t[0] * LADO, e[:, None] + t[1] * LADO).astype("<f4").tofile(os.path.join(datos, "terreno", "%d_%d.bin" % t))
    json.dump(dict(teselas={"%d_%d" % t: dict(anillo=1) for t in ts}), open(os.path.join(datos, "indice.json"), "w"))
    json.dump(dict(nodos=nodos, tramos=tramos_), open(os.path.join(datos, "red.json"), "w"))
    json.dump(dict(x=-30 + 2.25, y=-40, rumbo=0), open(os.path.join(datos, "inicio.json"), "w"))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--datos", default=os.path.join(CASA, "datos"))
    p.add_argument("--sale", default=AQUI)
    p.add_argument("--teselas")
    p.add_argument("--todo", action="store_true")
    p.add_argument("--prueba", action="store_true")
    p.add_argument("--lugares", action="store_true")
    o = p.parse_args()
    if o.lugares:
        print("lugares:", lugares(o.datos, os.path.join(o.sale, "suelo"), Mapa(o.datos).teselas))
        raise SystemExit
    if o.prueba:
        o.datos, o.sale = os.path.join(AQUI, "prueba_suelo", "datos"), os.path.join(AQUI, "prueba_suelo")
        inventa(o.datos)
    haz(o.datos, o.sale, {tuple(int(v) for v in q.split("_")) for q in o.teselas.split(",")} if o.teselas else None, o.todo)
