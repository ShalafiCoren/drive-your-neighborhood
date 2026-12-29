# -*- coding: utf-8 -*-
"""Torre 3 de La Ribera: las dos torres gemelas de ladrillo con rayas negras, una a cada punta del mismo jardin. Finca 3666701XG9836F."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from torre_ribera_piezas import escribe, largo, pano, pisos, r2, recorta, terraza, ventanas

BAJO = 3.6                                                         # suelo del primer piso
PISO = 2.95


class Torre:
    """Coordenadas propias: s, metros hacia el mar (sureste) desde el rincon de los balcones; t, metros hacia el suroeste."""

    def __init__(self, nombre, r0, e, n_pisos, muesca, caseton, rincon=None):
        self.nombre, self.r0, self.e, self.n = nombre, r0, e, n_pisos
        self.Z = pisos(BAJO, PISO, n_pisos)
        self.techo = r2(BAJO + PISO * n_pisos)
        self.muesca, self.alto_caseton, self.esquina = muesca, caseton, rincon

    def m(self, s, t):
        x, y = self.e
        return [r2(self.r0[0] + s * x + t * y), r2(self.r0[1] + s * y - t * x)]

    def p(self, l):
        return [self.m(*q) for q in l]

    def cara(self, nombre, a, b, piezas):
        a, b = self.m(*a), self.m(*b)
        L = largo(a, b)
        rayas = [pano(0, L, z - .28, z, "raya", sale=.03) for z in self.Z + [self.techo]]
        return {"nombre": "%s: %s" % (self.nombre, nombre), "linea": [a, b], "piezas": recorta(piezas(L) + rayas, L)}

    def volumenes(self):
        k, T = self.muesca, self.techo
        oeste = [(-7.6, -2.5), (0, -2.5), (0, 7.2), (-7.6, 7.2)]
        este = [(0, 0), (10.1, 0), (10.1, 13.4), (k, 13.4), (k, 7.2), (0, 7.2)]
        o = [{"que": "prisma", "nombre": self.nombre + ", cuerpo de tierra", "poligono": self.p(oeste), "z": [0, T], "color": "ladrillo", "techo": "azotea"},
             {"que": "prisma", "nombre": self.nombre + ", cuerpo del mar", "poligono": self.p(este), "z": [BAJO - .28, T], "color": "ladrillo", "techo": "azotea", "nota": "la planta baja de este cuerpo esta abierta: pilares blancos y se ve a traves"},
             {"que": "prisma", "nombre": self.nombre + ", porteria", "poligono": self.p([(0, .4), (4.6, .4), (4.6, 7.2), (0, 7.2)]), "z": [0, BAJO - .28], "color": "bajo"}]
        for a in (oeste, este):
            o.append({"que": "prisma", "nombre": self.nombre + ", pretil", "poligono": self.p(a), "z": [T, r2(T + 1.0)], "color": "ladrillo", "techo": "azotea"})
        o.append({"que": "prisma", "nombre": self.nombre + ", caseton", "poligono": self.p([(-1.6, -2.4), (4.6, -2.4), (4.6, 2.6), (-1.6, 2.6)]), "z": [T, r2(T + self.alto_caseton)], "color": "caseton", "techo": "azotea"})
        for s, t in ((9.6, .5), (9.6, 4.6), (9.6, 8.8), (9.6, 12.9), (6.4, 12.9), (k + .5, 12.9), (6.4, .5)):
            o.append({"que": "prisma", "nombre": "pilar", "poligono": self.p([(s - .3, t - .25), (s + .3, t - .25), (s + .3, t + .25), (s - .3, t + .25)]), "z": [0, BAJO - .28], "color": "blanco"})
        o.append({"que": "prisma", "nombre": self.nombre + ", el pilar fino de los balcones", "poligono": self.p([(4.55, -2.95), (4.9, -2.95), (4.9, -2.6), (4.55, -2.6)]), "z": [0, T], "color": "blanco"})
        return o

    def terrazas(self):
        o = [{"que": self.nombre + ", terraza corrida del mar", "losa": self.p([(10.1, -.1), (12.2, -.1), (12.2, 13.5), (10.1, 13.5)]), "borde": self.p([(10.1, -.1), (12.2, -.1), (12.2, 13.5), (10.1, 13.5)])},
             {"que": self.nombre + ", balcon del rincon", "losa": self.p([(0, 0), (0, -2.9), (4.9, -2.9), (4.9, 0)]), "borde": self.p([(0, -2.9), (4.9, -2.9), (4.9, 0)])}]
        if self.esquina:
            o.append({"que": self.nombre + ", balcon de la esquina suroeste", "losa": self.p(self.esquina), "borde": self.p(self.esquina[:4])})
        return o

    def caras(self):
        Z, T, k = self.Z, self.techo, self.muesca
        cie = (0, 1, 2, 5, 6, 7, 9)

        def mar(L):                                                # de izquierda (suroeste) a derecha (nordeste); d = 0 es la barandilla
            o = []
            for i, z in enumerate(Z):
                o += [{"que": "cuerpo", "x": [0, r2(L)], "d": [0, 2.1], "z": [r2(z - .28), z], "color": "raya"}, {"que": "cuerpo", "x": [.1, r2(L - .1)], "d": [.15, 2.1], "z": [r2(z - .3), r2(z - .28)], "color": "blanco", "nota": "la panza de la losa, blanca"},
                      {"que": "hueco", "tipo": "puerta", "x": [1.6, 3.4], "d": 2.1, "z": [r2(z + .05), r2(z + 2.2)], "color": "persiana", "marco": "marco"}, {"que": "hueco", "tipo": "puerta", "x": [4.7, 6.4], "d": 2.1, "z": [r2(z + .05), r2(z + 2.2)], "color": "persiana", "marco": "marco"},
                      {"que": "hueco", "tipo": "puerta", "x": [7.8, 12.6], "d": 3.4, "z": [r2(z + .05), r2(z + 2.35)], "color": "cristal", "marco": "marco", "nota": "este trozo va metido otro 1,3 m, con cristalera de lado a lado"}]
                if i in (2, 7):
                    o.append({"que": "hueco", "tipo": "cristalera", "x": [7.6, 13.2], "d": .1, "z": [r2(z + 1.0), r2(z + 2.6)], "color": "cristalera", "marco": "raya"})
                o.append({"que": "barandilla", "x": [0, r2(L)], "d": .06, "z": [z, r2(z + 1.0)], "color": "baranda", "nota": "marco negro y barrotes blancos"})
            o.append({"que": "cuerpo", "x": [0, r2(L)], "d": [0, 2.1], "z": [r2(T - .28), T], "color": "raya"})
            return o

        c = [self.cara("al mar (sureste), terrazas corridas", (12.2, 13.5), (12.2, -.1), mar),
             self.cara("nordeste, cuerpo del mar", (10.1, 0), (4.9, 0), lambda L: ventanas(L - 1.2, L - .7, Z, 1.0, 1.0, color="cristal", marco="ladrillo") + terraza(-2.1, 0, 0, .1, Z, color="raya")),
             self.cara("nordeste, los balcones del rincon", (4.9, -2.9), (0, -2.9), lambda L: terraza(0, L, 0, 2.9, Z, techo=T, canto=.28, puerta=(.8, 3.6), cierra=cie, color="raya")),
             self.cara("nordeste, cuerpo de tierra", (0, -2.5), (-7.6, -2.5), lambda L: ventanas(1.4, 2.6, Z, .5, 1.8) + ventanas(4.85, 6.0, Z, .5, 1.8)),
             self.cara("noroeste (a tierra)", (-7.6, -2.5), (-7.6, 7.2), lambda L: ventanas(4.35, 5.3, Z, 1.7, .5, color="cristal") + ventanas(6.2, 7.45, Z, .5, 1.75)),
             self.cara("suroeste, cuerpo de tierra", (-7.6, 7.2), (k, 7.2), lambda L: ventanas(2.0, 3.2, Z, .5, 1.75) + ventanas(L - 2.6, L - 1.5, Z, .5, 1.75)),
             self.cara("noroeste, el trozo que sale", (k, 7.2), (k, 13.4), lambda L: ventanas(.3, 1.2, Z, .5, 1.6) + ventanas(1.9, 2.9, Z, 1.7, .45, color="cristal")),
             self.cara("suroeste, cuerpo del mar (lisa)", (k, 13.4), (10.1, 13.4), lambda L: terraza(L, L + 2.1, 0, .1, Z, color="raya"))]
        return c


norte = Torre("torre norte", (589.12, -1551.69), (.852, -.523), 10, 3.9, 4.2)
sur = Torre("torre sur", (554.01, -1608.37), (.836, -.549), 11, 1.6, 3.3, rincon=[(-.8, 11.6), (-.8, 14.9), (1.9, 14.9), (1.9, 13.4), (1.6, 13.4), (1.6, 11.6)])

escribe({
    "id": "torre_ribera_3", "nombre": "Las dos torres gemelas de ladrillo", "tipo": "torre", "grupo": "torres_ribera", "zona": "lejos", "orden": 1, "seguro": 0.88,
    "sitio": [572.0, -1585.5], "fincas": ["3666701XG9836F"], "sustituye": True,
    "inconfundible": "Dos torres iguales de ladrillo color miel, de 11 y 12 plantas, con una raya negra en cada piso que da la vuelta entera, como un cuaderno; hacia el mar, terrazas corridas de canto oscuro, y un jardin con seto entre las dos.",
    "colores": {"ladrillo": "#dcb78a", "raya": "#383537", "blanco": "#efece6", "bajo": "#ead9b0", "baranda": "#2c2c2d", "persiana": "#f1efe9", "marco": "#e8e6e1", "recerco": "#cfa678", "cristal": "#4c5358", "cristalera": "#a3b4bd", "caseton": "#e2cc92", "azotea": "#a9564b"},
    "volumenes": norte.volumenes() + sur.volumenes(),
    "bloque": {
        "pared": "#dcb78a", "material": "ladrillo", "piso": PISO,
        "bandas": {"alto": .28, "color": "#383537", "nota": "una raya negra lisa por piso, al ras de la pared, que da la vuelta a toda la torre: es lo que mas se reconoce"},
        "bajo": {"alto": BAJO, "color": "#efece6", "pilotis": True, "nota": "el cuerpo del mar va levantado sobre pilares blancos y se ve a traves; el de tierra llega al suelo en ladrillo"},
        "terrazas": {"forma": "corrida", "sitios": norte.terrazas() + sur.terrazas(), "canto": {"alto": .28, "color": "#383537"}, "panza": "#efece6", "peto": "barandilla", "barandilla": "#2c2c2d", "color_barrotes": "#e9e7e2", "alto_barandilla": 1.0, "metidas": False,
                     "cerradas": .5, "color_cierre": "#e8e6e1", "color_cristal": "#a3b4bd", "toldos": .04, "color_toldo": "#dcae3e",
                     "nota": "hacia el mar, una terraza por piso de punta a punta, que vuela 2,1 m. En el rincon entre los dos cuerpos, una columna de balcones de 4,9 x 2,9 m con un pilar blanco fino en la esquina, de abajo arriba: la mitad estan cerrados con cristal"},
        "ventanas": {"ancho": 1.2, "alto": 1.8, "alfeizar": .5, "persiana": "#f1efe9", "recercado": "un sardinel de ladrillo de pie encima de cada una", "nota": "dos filas en la cara nordeste del cuerpo de tierra; en la que mira a tierra, una fila de ventanas y otra de rendijas tumbadas de 95 x 50 cm"},
        "ciegas": [norte.p([(3.9, 13.4), (10.1, 13.4)]), sur.p([(1.6, 13.4), (10.1, 13.4)])], "toldos": None, "remate": "#dcb78a", "azotea": "#a9564b",
        "caseton": {"alto": 4.2, "color": "#e2cc92", "nota": "caja amarilla sobre el rincon de los balcones, con antenas altas y finas"}},
    "caras": norte.caras() + sur.caras(),
    "sueltos": [{"que": "antena", "sitio": norte.m(1.0, .5), "z": [37.3, 42.0], "color": "#6d6f70"}, {"que": "antena", "sitio": norte.m(3.8, -1.0), "z": [37.3, 40.6], "color": "#6d6f70"}, {"que": "antena", "sitio": sur.m(1.0, .5), "z": [39.4, 42.6], "color": "#6d6f70"},
                {"que": "tubos", "sitio": sur.m(7.6, -.05), "z": [3.6, 36.0], "color": "blanco", "nota": "solo en la torre sur, en la pared lisa del nordeste: cuatro tubos blancos finos juntos, de arriba abajo (foto de 2014)"}],
    "plantas": [
        {"que": "seto", "linea": [[535.8, -1616.7], [555.6, -1628.9], [569.2, -1620.2], [588.8, -1591.9], [608.0, -1564.6], [607.4, -1560.5], [584.5, -1543.1], [580.2, -1544.0], [551.0, -1592.1], [535.8, -1616.7]], "alto": 2.0, "nota": "cipres recortado, verde muy oscuro, sobre un murete de piedra de 50 cm con pilares encalados cada 6 m"},
        {"que": "buganvilla", "linea": [[547.0, -1623.8], [558.2, -1630.0]], "alto": 2.2, "flor": "fucsia", "nota": "mezclada con adelfas rosas, en la esquina del sur"},
        {"que": "arbol", "sitio": [603.6, -1560.4], "alto": 5.0, "copa": 4.0, "nota": "ficus recortado en bola"}, {"que": "arbol", "sitio": [600.2, -1566.2], "alto": 5.0, "copa": 4.5},
        {"que": "datilera", "sitio": [580.6, -1566.8], "alto": 8.5}, {"que": "washingtonia", "sitio": [543.4, -1619.0], "alto": 7.0}, {"que": "washingtonia", "sitio": [541.4, -1615.6], "alto": 6.0}],
    "suelo": [{"que": "jardin", "poligono": [[553.4, -1590.6], [570.2, -1562.6], [592.6, -1575.4], [574.4, -1604.8]], "color": "#cdbda4", "nota": "tierra clara, con mesas de ping pong y una pista verde estrecha al lado del mar"}],
    "carteles": [],
    "vistas": [
        {"desde": [593.7, -1514.8], "rumbo": 183.0, "cabeceo": -22, "campo": 75, "ojo": 2.35, "se_ve": "la torre norte de esquina, con la columna de balcones acristalados; detras, a la derecha, la torre sur"},
        {"desde": [625.0, -1564.4], "rumbo": 277.5, "cabeceo": -22, "campo": 75, "ojo": 2.35, "se_ve": "las terrazas corridas de la torre norte y, a la derecha, el pilar blanco fino de los balcones"},
        {"desde": [552.4, -1632.0], "rumbo": 2, "cabeceo": -24, "campo": 75, "ojo": 2.35, "se_ve": "la torre sur desde abajo, con sus balcones de esquina y la buganvilla"}],
    "fotos": [{"ruta": "miradas/bajado/catastro_foto/3666701XG9836F.jpg", "de": "Catastro, 2014", "sirve_para": "la torre sur desde el norte, entera: rayas, balcones del rincon y las dos filas de ventanas"}],
    "sin_dato": ["la cara suroeste del cuerpo de tierra de la torre norte (puesta como la de la sur)"]
})
