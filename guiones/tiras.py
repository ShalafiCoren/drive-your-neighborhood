# -*- coding: utf-8 -*-
"""Estira cada calle: una tira con la calle en horizontal, para leer a ojo dónde está cada bordillo.

Uso: python -I tiras.py salida_carpeta x0 y0 x1 y1        saca una tira por tramo de calle entre cruces, con la línea de parcela en amarillo
La regla de la izquierda va en metros desde el eje (arriba = izquierda del sentido del tramo).
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math
import comun as c
import calles as K
import numpy as np
import cv2
cv2.setNumThreads(4)
from shapely.geometry import LineString, Point, box

T = 11.0            # metros a cada lado del eje
PASO = 0.1          # metros por píxel


class Foto:
    """La foto aérea entera, para preguntarle el color de cualquier punto."""
    def __init__(s, carpeta="pnoa500", lado=500, px=4096, encajada=True, guarda=9):
        s.guarda = guarda
        s.c, s.lado, s.k, s.im, s.campo = carpeta, lado, px / lado, {}, None
        if encajada:                                       # la foto, llevada al marco del mapa, que es el del Catastro (encaje.py)
            from encaje import Campo
            s.campo = Campo()

    def cuadro(s, e, n):
        if (e, n) not in s.im:
            while len(s.im) >= s.guarda:                   # 50 MB cada cuadro: no se guardan todos, que el PC anda justo de memoria
                s.im.pop(next(iter(s.im)))
            f = os.path.join(c.BAJADO, s.c, "%d_%d.jpg" % (e, n))
            s.im[e, n] = cv2.imdecode(np.fromfile(f, np.uint8), 1) if os.path.exists(f) else None
        return s.im[e, n]

    def color(s, X, Y):
        """X, Y matrices en metros locales -> imagen BGR."""
        if s.campo is not None and s.campo.hay:
            dx, dy = s.campo(X, Y)
            X, Y = X + dx, Y + dy
        E, N = X + c.E0, Y + c.N0
        r = np.zeros(X.shape + (3,), np.uint8)
        qe, qn = np.floor(E / s.lado).astype(int) * s.lado, np.floor(N / s.lado).astype(int) * s.lado
        for e in np.unique(qe):
            for n in np.unique(qn):
                m = (qe == e) & (qn == n)
                q = s.cuadro(int(e), int(n)) if m.any() else None
                if q is not None:
                    a = cv2.remap(q, ((E - e) * s.k - .5).astype(np.float32), ((n + s.lado - N) * s.k - .5).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
                    r[m] = a[m]
        return r


def eje(l, paso=PASO):
    """Puntos y normales (a la izquierda) a lo largo de una línea, con las esquinas suavizadas."""
    n = max(2, int(l.length / paso))
    S = np.linspace(0, l.length, n)
    P = np.array([l.interpolate(q).coords[0] for q in S])
    h = 1.5
    A = np.array([l.interpolate(max(0, q - h)).coords[0] for q in S])
    B = np.array([l.interpolate(min(l.length, q + h)).coords[0] for q in S])
    d = B - A
    d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]
    return S, P, np.stack([-d[:, 1], d[:, 0]], 1)


def tira(foto, l, t=T):
    S, P, N = eje(l)
    ts = np.arange(t, -t - 1e-9, -PASO)
    X = P[:, 0][None] + ts[:, None] * N[:, 0][None]
    Y = P[:, 1][None] + ts[:, None] * N[:, 1][None]
    return foto.color(X, Y), S, P, N, ts


def fachada(pub, P, N, t=T):
    """Hasta dónde llega el suelo público a cada lado, punto a punto."""
    r = []
    for lado in (1, -1):
        v = []
        for p, n in zip(P[::5], N[::5]):
            q = LineString([p, p + n * lado * t]).intersection(pub)
            q = next((g for g in (q.geoms if hasattr(q, "geoms") else [q]) if g.geom_type == "LineString" and g.distance(Point(p)) < .3), None)
            v.append(q.length if q else 0)
        r.append(np.repeat(v, 5)[:len(P)])
    return r


if __name__ == "__main__":
    sal = sys.argv[1]
    x0, y0, x1, y1 = [float(v) for v in sys.argv[2:6]]
    caja = box(x0, y0, x1, y1)
    s, o = K.lee()
    vias = K.vias_coche(o, caja)
    pub = K.suelo_publico(s, vias, caja.buffer(40))
    R = c.lee_json(os.path.join(c.DATOS, "red.json"))
    foto = Foto()
    os.makedirs(sal, exist_ok=True)
    # una calle entera: sus tramos seguidos, unidos; y se parte cada 148 m
    from shapely.ops import linemerge
    por = {}
    for k, t in enumerate(R["tramos"]):
        l = LineString(t["linea"])
        if t["tipo"] != "track" and l.length > 3 and l.intersects(caja):
            por.setdefault((t["nombre"] or "sin nombre", t["tipo"], t["osm"] if not t["nombre"] else 0), []).append(l)
    lista = []
    for (nombre, tipo, _), ls in sorted(por.items()):
        g = linemerge(ls) if len(ls) > 1 else ls[0]
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            a = 0
            while a < q.length - 6:
                from shapely.ops import substring
                z = substring(q, a, min(q.length, a + 148))
                if z.intersects(caja):
                    lista.append((nombre, "%s_%d" % (nombre, len(lista)), {"tipo": tipo, "osm": 0, "sentido": 0}, z))
                a += 148
    hoja, alto, n = [], 0, 0
    for nombre, k, t, l in lista:
        im, S, P, N, ts = tira(foto, l)
        fi, fd = fachada(pub, P, N)
        im = cv2.resize(im, None, fx=1, fy=2, interpolation=cv2.INTER_CUBIC)
        Y = lambda v: int(round((T - v) / PASO * 2))
        for x in range(0, im.shape[1], 1):
            for v in (fi[min(x, len(fi) - 1)], -fd[min(x, len(fd) - 1)]):
                if 0 < Y(v) < im.shape[0] and abs(v) > .1:
                    im[Y(v), x] = (0, 235, 255)
        im = im[:, :1500]
        m = np.full((im.shape[0], 1560, 3), 30, np.uint8)
        m[:, 56:56 + im.shape[1]] = im
        for v in range(-int(T), int(T) + 1):
            cv2.line(m, (44 if v % 2 else 36, Y(v)), (55, Y(v)), (255, 255, 255), 1)
            if v % 2 == 0:
                cv2.putText(m, "%d" % v, (6, Y(v) + 4), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
        for x in range(0, im.shape[1], 100):
            cv2.line(m, (56 + x, im.shape[0] - 6), (56 + x, im.shape[0]), (255, 255, 255), 1)
        cab = np.full((22, 1560, 3), 0, np.uint8)
        q0, q1 = l.coords[0], l.coords[-1]
        txt = "%s | %s | %.0f m | de (%.0f, %.0f) a (%.0f, %.0f)" % (nombre, t["tipo"], l.length, *q0, *q1)
        cv2.putText(cab, "".join(q for q in __import__("unicodedata").normalize("NFD", txt) if ord(q) < 128), (6, 16), 0, .5, (0, 255, 255), 1, cv2.LINE_AA)
        hoja.append(np.vstack([cab, m]))
        if len(hoja) == 3:
            cv2.imencode(".jpg", np.vstack(hoja), [1, 88])[1].tofile(os.path.join(sal, "t%02d.jpg" % n))
            hoja, n = [], n + 1
    if hoja:
        cv2.imencode(".jpg", np.vstack(hoja), [1, 88])[1].tofile(os.path.join(sal, "t%02d.jpg" % n))
    print(len(lista), "tramos,", n + 1, "hojas")
