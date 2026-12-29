# -*- coding: utf-8 -*-
"""El aparcamiento de las tiendas y el supercargador, plaza a plaza: escribe datos\\calles\\aparcamiento_tiendas.json, que leen haz_teselas.py (las rayas) y haz_cosas.py (postes de carga, casetas y coches).

    python -I haz_aparcamiento.py [plano.png]

Las filas están medidas sobre la foto aérea de junio de 2025, girada para que queden en horizontal: u = a lo largo de la fila, v = hacia el nordeste, en metros, con el origen en el poste de carga del medio.
Los coches salen donde la foto tiene uno, con su color aproximado; se deja la mitad larga. Ninguno a menos de 1,9 m del camino de la guía ni donde se llega.
Los postes de carga son los nueve que se ven en la foto (el mapa libre dice doce).
"""
import json, math, os, sys
import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(os.path.dirname(AQUI), "datos")
O, U = np.array([-228.51, 463.65]), np.array([.75, -.661])
U = U / np.linalg.norm(U)
V = np.array([-U[1], U[0]])
MUNDO = lambda u, v: O + U * u + V * v
P = lambda u, v: [round(float(q), 2) for q in MUNDO(u, v)]
RUMBO_V, RUMBO_U = math.degrees(math.atan2(V[0], V[1])), math.degrees(math.atan2(U[0], U[1]))      # de +v y de +u, en grados desde el norte
BLANCO, SETO, AZUL = "#d3d2cb", "#4d5a35", "#56758f"
HONDO, MEDIO = 5.0, .22                                             # de una plaza; media anchura del seto
# seto en v, hacia qué lado se abren, u de principio a fin, plazas
FILAS = [(1.36, 1, 15.4, 37.4, 8), (1.36, -1, 15.9, 37.7, 8), (-14.86, 1, -8.7, 37.7, 17), (-14.86, -1, -11.3, 40.3, 20),
         (1.4, 1, 54.5, 85.3, 11), (1.4, -1, 51.2, 93.2, 15), (-14.7, 1, 54.5, 93.2, 14), (-14.7, -1, 51.1, 93.3, 15),
         (32.9, 1, 51.1, 93.3, 15), (32.9, -1, 59.7, 93.3, 12), (52.4, 1, 51.1, 93.3, 15), (52.4, -1, 51.1, 93.3, 15), (68.3, 1, 51.3, 93.0, 15), (68.3, -1, 51.3, 93.0, 15),
         (84.25, 1, 65.25, 93.0, 10), (84.25, -1, 59.6, 93.0, 12), (101.4, 1, 64.8, 93.0, 10), (101.4, -1, 62.1, 93.0, 11), (116.4, -1, 76.2, 93.0, 6)]
AZULES = [(1.36, 1, 37.4, 41.4), (1.36, -1, 37.7, 41.4), (-14.86, 1, 37.7, 41.4), (1.4, 1, 51.0, 54.5), (-14.7, 1, 51.4, 54.5), (32.9, -1, 51.4, 55.5), (32.9, -1, 55.5, 59.7)]
SETOS = [(1.36, 15.6, 37.4), (-14.86, -11.3, 37.6), (1.4, 50.2, 92.9), (-14.7, 54.5, 93.0), (32.9, 49.6, 93.2), (52.4, 50.5, 93.2), (68.3, 49.4, 93.0), (84.25, 65.0, 93.0), (101.4, 61.5, 93.0)]
ESCALERAS = [((-10.4, -21.1), (92.5, -21.1), 1.8), ((50.1, 78.5), (50.1, -27.0), 1.7), ((51.4, 39.6), (92.5, 39.6), 1.7)]      # los caminos de a pie: dos hileras de rayitas
CARGA = [-6.1, -3.05, 0.0, 3.05, 6.1]                               # u de cada poste de la fila de abajo (la de arriba no lleva el último)


class Foto:
    def __init__(self):
        self.t = {}

    def __call__(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        r = np.zeros(x.shape + (3,))
        for i in range(int(x.min() // 250), int(x.max() // 250) + 1):
            for j in range(int(y.min() // 250), int(y.max() // 250) + 1):
                if (i, j) not in self.t:
                    f = os.path.join(DATOS, "orto", "%d_%d.jpg" % (i, j))
                    self.t[i, j] = np.asarray(Image.open(f).convert("RGB"), float) if os.path.exists(f) else None
                a, m = self.t[i, j], (x // 250 == i) & (y // 250 == j)
                if a is not None and m.any():
                    k = a.shape[0] / 250
                    for c in range(3):
                        r[m, c] = ndimage.map_coordinates(a[..., c], [((j + 1) * 250 - y[m]) * k - .5, (x[m] - i * 250) * k - .5], order=1, mode="nearest")
        return r


def color_de(c):
    """El color de un coche visto desde arriba, entre los ocho que hay: blanco gris negro azul rojo plata granate verde."""
    b = c.reshape(-1, 3)
    luz = b.mean(1)
    chapa = b[(luz > np.percentile(luz, 45)) & (luz < np.percentile(luz, 92))].mean(0)
    r, g, a = chapa
    l = chapa.mean()
    if r - g > 26 and r - a > 18:
        return 4 if l > 88 else 6
    if a - r > 14:
        return 3
    return 0 if l > 178 else 5 if l > 148 else 1 if l > 92 else 2


def main():
    foto, r = Foto(), np.random.default_rng(1207)
    red = json.load(open(os.path.join(DATOS, "red.json"), encoding="utf-8"))["tramos"]
    camino = shapely.unary_union([shapely.LineString(t["linea"]) for t in red if min(math.dist(p, O) for p in t["linea"]) < 170])
    llegada = [shapely.Point(q["x"], q["y"]) for q in json.load(open(os.path.join(DATOS, "lugares.json"), encoding="utf-8")) if math.dist((q["x"], q["y"]), O) < 170]
    edificios = [shapely.Polygon(p["poligono"][0]) for t in ((-1, 1), (-2, 1), (0, 1), (-1, 0)) for f in [os.path.join(DATOS, "edificios", "%d_%d.json" % t)] if os.path.exists(f) for q in json.load(open(f, encoding="utf-8")) for p in q["partes"]]
    edificios = shapely.unary_union(edificios)
    calzada = shapely.unary_union([shapely.Polygon(q["poligono"][0], q["poligono"][1:]).buffer(0) for t in ((-1, 1), (-2, 1)) for f in [os.path.join(DATOS, "calzadas", "%d_%d.json" % t)] if os.path.exists(f) for q in json.load(open(f, encoding="utf-8"))])
    suelo, cosas, plazas = [], [], []                              # plazas: (centro u, v, rumbo hacia fuera, ancho, entera)
    raya = lambda a, b, ancho=.11, **k: suelo.append(dict(que="raya_aparcar", linea=[P(*a), P(*b)], ancho=ancho, color=BLANCO, **k))
    mancha = lambda e, color, **k: suelo.append(dict(que="parche", poligono=[P(*q) for q in e], color=color, **k))
    for v, s, u0, u1, n in FILAS:
        paso = (u1 - u0) / n
        for k in range(n + 1):
            raya((u0 + paso * k, v + s * MEDIO), (u0 + paso * k, v + s * HONDO))
        plazas += [(u0 + paso * (k + .5), v + s * (HONDO / 2 + .15), RUMBO_V + (0 if s > 0 else 180), paso) for k in range(n)]
    for v, s, u0, u1 in AZULES:
        mancha([(u0 + .06, v + s * MEDIO), (u1 - .06, v + s * MEDIO), (u1 - .06, v + s * HONDO), (u0 + .06, v + s * HONDO)], AZUL)
        for a, b in (((u0, v + s * MEDIO), (u0, v + s * HONDO)), ((u1, v + s * MEDIO), (u1, v + s * HONDO)), ((u0, v + s * HONDO), (u1, v + s * HONDO))):
            raya(a, b)
    for v, u0, u1 in SETOS:
        mancha([(u0, v - MEDIO), (u1, v - MEDIO), (u1, v + MEDIO), (u0, v + MEDIO)], SETO)
    for a, b, ancho in ESCALERAS:                                    # dos hileras de rayitas atravesadas
        d = np.array(b, float) - a
        d /= np.linalg.norm(d)
        w = np.array([-d[1], d[0]]) * (ancho / 2 - .33)
        for lado in (1, -1):
            raya(np.array(a) + w * lado, np.array(b) + w * lado, .62, trazo=.32, hueco=.38)
    # la fila de la acera de la carretera: va un poco girada
    borde = lambda v: -15.1 + (v - 37.7) * .146
    for k in range(-2, 20):
        v = 31.6 - 2.64 * k + 1.32
        raya((borde(v), v), (borde(v) + 5.0, v))
        if k < 19:
            plazas.append((borde(v - 1.32) + 2.6, v - 1.32, RUMBO_U, 2.64))
    # ---- el supercargador: rayas dobles, el poste a un lado de cada plaza (donde queda la toma con el coche marcha atrás), los armarios y la caseta
    for s, v0, us in ((-1, .10, [-9.15] + CARGA), (1, 2.05, CARGA)):
        for u in us:
            for d in (-.13, .13):
                raya((u + d, v0), (u + d, v0 + s * 4.9), .09)
    for us, v, rumbo, con in ((CARGA, .55, RUMBO_V + 180, (-3.05,)), (CARGA[:-1], 1.62, RUMBO_V, (-3.05, 3.05))):       # con = los que tienen un coche cargando
        for u in us:
            cosas.append(dict(que="cargador", x=P(u, v)[0], y=P(u, v)[1], rumbo=round(rumbo, 1), alto=1.85, ancho=.5, fondo=.26, color="#f1f1ee", **(dict(enchufe=[-.60, -1.25, .97]) if u in con else {})))
    for v in (2.35, 3.72, 5.09):
        cosas.append(dict(que="armario_carga", x=P(7.15, v)[0], y=P(7.15, v)[1], rumbo=round(RUMBO_U + 180, 1), alto=2.05, ancho=1.25, fondo=1.05, color="#eeeeeb"))
    zona = lambda u0, u1, v0, v1: [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)]
    caseta = lambda z, **k: cosas.append(dict(que="nave", x=z[0][0], y=z[0][1], zona=z, **k))
    mancha([(6.5, -3.5), (15.5, -3.5), (15.5, 1.55), (6.5, 1.55)], "#6d7048")
    caseta(zona(8.05, 9.95, -2.75, -.25), alto=1.75, color="#e6e0c4", techo="#ece7d0")
    caseta(zona(12.15, 15.35, -2.55, 3.3), alto=2.6, color="#a39c8c", techo="#77706a", puerta=True)
    caseta(zona(55.4, 93.1, 11.9, 22.3), alto=3.2, cumbrera=4.1, color="#e9e8e3", techo="#f0efeb", vano=4.71)      # la nave blanca de lona de enfrente de las tiendas
    for e in ([(-9.4, 1.9), (-6.5, 1.9), (-6.5, 6.6)], [(-11.2, -14.5), (-8.8, -14.5), (-8.8, -10.0)]):
        suelo.append(dict(que="cebreado", poligono=[P(*q) for q in e], banda=.4, hueco=.55, color=BLANCO))
    for a, b in (((-7.5, -6.9), (-3.2, -6.9)), ((58.4, -6.6), (62.0, -6.6)), ((58.2, 25.4), (61.8, 25.4)), ((57.5, 60.3), (61.2, 60.3)), ((57.6, 76.3), (61.3, 76.3))):
        suelo.append(dict(que="flecha_recta", linea=[P(*a), P(*b)], ancho=.75, color=BLANCO))
    # ---- coches
    k = np.stack(np.meshgrid(np.linspace(-.65, .65, 14), np.linspace(-1.75, 1.75, 34)), -1).reshape(-1, 2)
    casa, cuantos, mira = {}, 0, []
    for u, v, rumbo, ancho in plazas:
        g = math.radians(rumbo)
        f, d = np.array([math.sin(g), math.cos(g)]), np.array([math.cos(g), -math.sin(g)])
        c = MUNDO(u, v)
        q = c + k[:, :1] * d + k[:, 1:] * f
        z = foto(q[:, 0], q[:, 1])
        luz = z.mean(1)
        lleno = luz.std() > 21 or abs(float(np.median(luz)) - 130) > 34
        caja = shapely.Polygon([c + d * a * .95 + f * b * 2.35 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        estorba = caja.distance(camino) < 1.9 or min(caja.distance(p) for p in llegada) < 5 or caja.distance(edificios) < .5 or u > 88 or not calzada.contains(caja.centroid)
        pone = lleno and not estorba and r.random() < .72
        mira.append((caja, lleno, pone))
        cuantos += lleno
        if pone:
            fuera = r.random() < .28                               # los más, de morro al seto
            cosas.append(dict(que="coche", x=round(float(c[0] - f[0] * .05), 2), y=round(float(c[1] - f[1] * .05), 2), rumbo=round((rumbo + (0 if fuera else 180) + float(r.normal(0, 1.1))) % 360, 1), tinte=color_de(z), alto=1.5))
    for u, v, s, modelo, tinte in ((-4.57, -2.45, -1, "y", 2), (-1.52, 4.62, 1, "tres", 0), (4.57, 4.62, 1, "tres", 3)):        # tres cargando, marcha atrás contra su poste, como en la foto; donde se llega, plazas libres
        cosas.append(dict(que="coche", x=P(u, v)[0], y=P(u, v)[1], rumbo=round(RUMBO_V + (0 if s > 0 else 180), 1), modelo=modelo, tinte=tinte, cargando=True))
    j = dict(calle="Aparcamiento de las tiendas", trozo="un trozo: las filas de plazas", de="foto aérea de junio de 2025", por="haz_aparcamiento.py", seguro=.85,
             nota="Rayas, setos y postes de carga, medidos sobre la foto. Los coches, donde la foto tiene uno, pero no todos.", cosas=cosas, suelo=suelo)
    f = os.path.join(DATOS, "calles", "aparcamiento_tiendas.json")
    texto = json.dumps(j, ensure_ascii=False, separators=(",", ":"))
    if not os.path.exists(f) or open(f, encoding="utf-8").read() != texto:      # si no cambia, no se toca: haz_teselas.py rehace lo que ve más nuevo
        with open(f + ".nuevo", "w", encoding="utf-8", newline="") as h:
            h.write(texto)
        os.replace(f + ".nuevo", f)
    print("plazas %d, con coche en la foto %d, puestos %d; %d rayas y manchas" % (len(plazas), cuantos, sum(p for *_, p in mira), len(suelo)))
    if len(sys.argv) > 1:                                            # el plano, para mirarlo
        x0, y0, x1, y1, e = -290., 380., -60., 500., 8.
        W, H = int((x1 - x0) * e), int((y1 - y0) * e)
        X, Y = np.meshgrid(x0 + (np.arange(W) + .5) / e, y1 - (np.arange(H) + .5) / e)
        I = Image.fromarray(np.clip(foto(X, Y) * .75, 0, 255).astype("u1"))
        d = ImageDraw.Draw(I)
        en = lambda q: ((q[0] - x0) * e, (y1 - q[1]) * e)
        for q in suelo:
            d.line([en(p) for p in q.get("linea", []) or q["poligono"] + q["poligono"][:1]], fill=(255, 255, 255) if q["que"] != "parche" else (90, 255, 90), width=1)
        for c, lleno, pone in mira:
            d.line([en(p) for p in c.exterior.coords], fill=(255, 60, 60) if pone else (255, 220, 0) if lleno else (60, 160, 255), width=2)
        for q in cosas:
            if q["que"] != "coche":
                z = [en(p) for p in q.get("zona", [])] or [en((q["x"] + a, q["y"] + b)) for a, b in ((-.3, -.3), (.3, -.3), (.3, .3), (-.3, .3))]
                d.line(z + z[:1], fill=(255, 0, 255), width=2)
            elif q.get("cargando"):
                d.ellipse([en((q["x"] - .6, q["y"] + .6)), en((q["x"] + .6, q["y"] - .6))], outline=(255, 0, 255), width=2)
        I.save(sys.argv[1])


main()
