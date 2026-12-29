# -*- coding: utf-8 -*-
"""Sitios públicos a los que apetece ir -> datos\\lugares.json. Solo sitios públicos, con su nombre corriente; ninguna casa.
El coche para en la calzada, en el carril de la derecha, junto a la entrada: del punto del sitio al tramo de calle más cercano que esté unido al resto del mapa.
Uso: python -I lugares.py"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

# nombre, tipo, dónde está (m del mapa), de dónde sale, seguridad, y si hace falta, a qué punto de la calle hay que arrimarse
SITIOS = [
    ("El supercargador", "supercargador", (-227, 462), "OpenStreetMap y foto aérea", .95, None),
    ("El avión de la rotonda", "monumento", (-406, 362), "OpenStreetMap", .95, None),
    ("El centro comercial", "tiendas", (-460, 175), "OpenStreetMap", .9, None),
    ("La hamburguesería", "comida", (-200, 469), "OpenStreetMap", .9, None),
    ("La otra hamburguesería", "comida", (-489, 379), "OpenStreetMap", .85, None),
    ("La juguetería", "tienda", (-216, 398), "OpenStreetMap", .85, None),
    ("La tienda de mascotas", "tienda", (-210, 391), "OpenStreetMap", .85, None),
    ("La tienda de bricolaje", "tienda", (-149, 381), "OpenStreetMap", .9, None),
    ("La gasolinera", "gasolinera", (-176, 491), "OpenStreetMap", .9, None),
    ("El colegio", "colegio", (803, -649), "OpenStreetMap y Catastro", .95, None),
    ("La iglesia", "iglesia", (835, -650), "OpenStreetMap", .95, None),
    ("El campo de fútbol", "deporte", (829, -692), "OpenStreetMap", .85, None),
    ("El parque redondo", "parque", (613, -268), "OpenStreetMap y foto aérea", .9, None),
    ("El parque de los árboles", "parque", (927, -337), "OpenStreetMap y foto aérea", .8, None),
    ("El parque pequeño", "parque", (825, -133), "OpenStreetMap", .8, None),
    ("El parque de abajo", "parque", (263, -619), "OpenStreetMap", .8, None),
    ("El pinar", "pinar", (141, -258), "foto aérea y láser", 1, None),
    ("La parada del autobús", "parada", (196, -244), "OpenStreetMap y foto de calle", 1, None),
    ("La otra parada del autobús", "parada", (255, -262), "OpenStreetMap", .9, None),
    ("El kiosko", "parada", (311, -958), "OpenStreetMap", .8, None),
    ("La farmacia", "farmacia", (286, -882), "OpenStreetMap", .9, None),
    ("La cafetería", "comida", (868, -988), "OpenStreetMap", .7, None),
    ("El campus", "campus", (70, -939), "OpenStreetMap", .85, None),
    ("El punto limpio", "servicio", (165, -810), "OpenStreetMap", .85, None),
    ("El paseo junto al mar", "mar", (962, -950), "foto aérea", .95, None),
    ("Los barcos", "mar", (1035, -858), "foto aérea", .95, None),
    ("Los columpios del paseo", "parque", (986, -895), "foto aérea", .95, None),
    ("La escuela de vela", "mar", (1127, -820), "OpenStreetMap y foto aérea", .95, (1108, -765)),
    ("La playa", "mar", (1222, -664), "foto aérea", .95, None),
    ("El final de la playa", "mar", (1470, -545), "foto aérea", .95, None),
    ("El edificio redondo de la plaza", "monumento", (806, -1165), "OpenStreetMap y foto aérea", .85, None),
]
# donde el coche se queda mirando a algo: x, y, rumbo
A_MANO = [("El mirador del mar", "mar", (1131.4, -763.9), 114.0, (1200, -790), "foto aérea: la rampa de hormigón que baja a la arena", .95)]

if __name__ == "__main__":
    R = c.lee_json(os.path.join(c.DATOS, "red.json"))
    vale = {"residential", "unclassified", "primary", "secondary", "tertiary", "living_street", "service"}
    T = [t for t in R["tramos"] if t["tipo"] in vale and t.get("firme") != "tierra"]
    hechas = set(c.teselas(-2, -5, 5, 1))
    dentro = lambda l: all(c.tesela(x, y) in hechas and x < 1495 and y > -1245 for x, y in l)
    T = [t for t in T if dentro(t["linea"])]
    calz = unary_union([Polygon(p["poligono"][0], p["poligono"][1:]).buffer(.02) for i, j in c.teselas(-2, -5, 5, 1) if os.path.exists(os.path.join(c.DATOS, "calzadas", c.nombre(i, j) + ".json")) for p in c.lee_json(os.path.join(c.DATOS, "calzadas", c.nombre(i, j) + ".json"))])
    # solo a donde se llega conduciendo: el trozo de calzada más grande, seguido
    calz = max(getattr(calz, "geoms", [calz]), key=lambda g: g.area)
    shapely.prepare(calz)
    print(len(T), "tramos; calzada seguida: %.0f m2" % calz.area)
    L = [LineString(t["linea"]) for t in T]
    # una calle de verdad antes que un aparcamiento: el aparcamiento cuenta como 25 m más lejos
    pena = np.array([25. if t["tipo"] == "service" else 0. for t in T])
    s = []
    for nombre, tipo, (x, y), de, seguro, arrima in SITIOS:
        p = Point(*(arrima or (x, y)))
        d = shapely.distance(np.array(L, dtype=object), p) + pena
        for k in np.argsort(d)[:12]:
            l, t = L[k], T[k]
            m = min(max(l.project(p), min(4, l.length / 2)), l.length - min(4, l.length / 2))
            q, q2 = l.interpolate(m), l.interpolate(min(l.length, m + .5))
            u = np.array([q2.x - q.x, q2.y - q.y])
            if not np.hypot(*u):
                continue
            u /= np.hypot(*u)
            # el sitio, a la derecha del coche, si la calle es de doble sentido
            if t["sentido"] == 0 and np.dot([x - q.x, y - q.y], [u[1], -u[0]]) < 0:
                u = -u
            elif t["sentido"] < 0:
                u = -u
            n = np.array([u[1], -u[0]])
            fin = None
            for o in (min(t["ancho"] / 4, 2.2), .8, 0, -.8):
                a = np.array([q.x, q.y]) + n * o
                if calz.contains(Point(*a).buffer(1.15)):
                    fin = a
                    break
            if fin is not None:
                rumbo = math.degrees(math.atan2(u[0], u[1])) % 360
                s.append({"nombre": nombre, "tipo": tipo, "x": round(float(fin[0]), 2), "y": round(float(fin[1]), 2), "rumbo": round(rumbo, 1), "calle": t["nombre"], "seguro": seguro, "sitio": [x, y], "de": de})
                print("%-28s para a %3.0f m, en %s (%.0f, %.0f) rumbo %.0f" % (nombre, math.hypot(fin[0] - x, fin[1] - y), t["nombre"] or t["tipo"], *fin, rumbo))
                break
        else:
            print("%-28s SIN SITIO donde parar" % nombre)
    for nombre, tipo, (x, y), rumbo, sitio, de, seguro in A_MANO:
        print("%-28s a mano (%.0f, %.0f) rumbo %.0f; en la calzada seguida: %s" % (nombre, x, y, rumbo, calz.contains(Point(x, y).buffer(1.15))))
        s.append({"nombre": nombre, "tipo": tipo, "x": x, "y": y, "rumbo": rumbo, "calle": None, "seguro": seguro, "sitio": list(sitio), "de": de, "mira_al_agua": True})
    c.guarda_json(os.path.join(c.DATOS, "lugares.json"), s, indent=1)
    print(len(s), "lugares")
