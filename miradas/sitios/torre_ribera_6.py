# -*- coding: utf-8 -*-
"""Torre 6 de La Ribera: la torre tostada, en abanico hacia el mar, con la torre de la escalera detras. Finca 3459501XG9835G."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from torre_ribera_piezas import escribe, largo, pano, pisos, r2, recorta, ventanas

BAJO, PISO, N_PISOS = 7.35, 2.79, 14
Z = pisos(BAJO, PISO, N_PISOS)
TECHO = r2(BAJO + PISO * N_PISOS)                                  # 46,4
# pared (Catastro; casa con el tejado de la aerea), de noroeste a sur, y borde de las terrazas (sacado con dos vistas de calle y la aerea)
A0, A1, A2, A3, A4, A5 = [377.42, -2215.32], [381.38, -2215.01], [388.96, -2218.56], [394.36, -2226.84], [394.94, -2235.88], [393.22, -2239.12]
B0, B1, B2, B3, B4 = [377.1, -2211.66], [386.93, -2214.02], [394.44, -2220.99], [397.7, -2230.53], [395.89, -2240.48]
W1, W2, W3 = [377.89, -2223.1], [381.41, -2224.63], [381.55, -2226.44]                                    # ala norte, por detras
E1, E2, E3 = [376.57, -2229.39], [378.88, -2233.3], [383.86, -2230.35]                                    # torre de la escalera
S1, S2 = [385.58, -2231.14], [385.35, -2235.47]                                                           # ala sur, por detras
CUERPO = [A0, A1, A2, A3, A4, A5, S2, S1, E3, W3, W2, W1]
LOSA = [B0, B1, B2, B3, B4, A5, A4, A3, A2, A1, A0]


def muro(p, q, g=.32):
    """Muro del canto de las terrazas: de p a q, hacia dentro."""
    L = largo(p, q); nx, ny = (q[1] - p[1]) / L * g, -(q[0] - p[0]) / L * g
    return [p, q, [r2(q[0] + nx), r2(q[1] + ny)], [r2(p[0] + nx), r2(p[1] + ny)]]


def cara(nombre, a, b, piezas):
    L = largo(a, b)
    return {"nombre": nombre, "linea": [a, b], "piezas": recorta(piezas(L), L)}


def mar(puertas, fondo, cierra=(), estor=()):
    """Un pano de terrazas; d = 0 es la barandilla."""
    def f(L):
        o = []
        for i, z in enumerate(Z):
            o += [{"que": "cuerpo", "x": [0, r2(L)], "d": [0, fondo], "z": [r2(z - .2), z], "color": "panza"},
                  {"que": "cuerpo", "x": [0, r2(L)], "d": [r2(fondo - .1), fondo], "z": [r2(z + 2.2), r2(z + 2.59)], "color": "viga", "nota": "dintel marron oscuro, por encima de las puertas; como la pared no va paralela a la barandilla, desde abajo se ve en diagonal"}]
            o += [{"que": "hueco", "tipo": "puerta", "x": [a, b], "d": fondo, "z": [r2(z + .05), r2(z + 2.2)], "color": "persiana" if (i + int(a)) % 3 == 0 else "cristal", "marco": "blanco"} for a, b in puertas]
            if i in cierra:
                o.append({"que": "hueco", "tipo": "cristalera", "x": [.05, r2(L - .05)], "d": .12, "z": [r2(z + 1.0), r2(z + 2.55)], "color": "cristalera", "marco": "marco", "hojas": int(L / 1.0)})
            if i in estor:
                o.append({"que": "toldo", "x": [.1, r2(L - .1)], "d": .12, "z": [r2(z + 1.0), r2(z + 2.5)], "color": "estor"})
            o.append({"que": "barandilla", "x": [0, r2(L)], "d": .06, "z": [z, r2(z + 1.0)], "color": "baranda", "nota": "cinco barras tumbadas y un poste cada 1,2 m, negra"})
        return o + [{"que": "cuerpo", "x": [0, r2(L)], "d": [0, fondo], "z": [r2(TECHO - .2), r2(TECHO + .15)], "color": "panza"}]
    return f


def canto(L):
    return [pano(0, L, BAJO - .3, TECHO, "pared", sale=0)] + [pano(0, L, z - .22, z + .03, "ocre", sale=.02) for z in Z]


def rejas(cols):
    zs = pisos(4.0, PISO, 16)
    return lambda L: [{"que": "hueco", "tipo": "celosia", "x": [a, b], "d": .12, "z": [z, r2(z + 1.9)], "color": "vidrio", "marco": "blanco", "marco_ancho": .08, "hojas": 5, "filas": 4, "nota": "cuadricula de hormigon blanco, 5 x 4"} for z in zs for a, b in cols]


def trasera(x0, x1, corto, c0, c1, largo_c):
    """El pano de ventanucos junto a la celosia. En unos pisos la celosia entra mas (largo_c) y la ventana se acorta (corto)."""
    def f(L):
        o = []
        for i, z in enumerate(Z):
            k = i in (0, 5, 12, 13)
            a, b = corto if k else (x0, x1)
            o.append({"que": "hueco", "tipo": "ventana", "x": [a, b], "d": .05, "z": [r2(z + 1.1), r2(z + 1.9)], "color": "vidrio", "marco": "blanco", "marco_ancho": .06, "hojas": 3 if k else 5})
            a, b = largo_c if k else (c0, c1)
            o.append(pano(a, b, z - (.0 if k else .2), z + PISO - .2, "celosia", sale=.04))
        return o
    return f


def bajo(ventana, reja):
    """Las dos plantas de abajo: pilares blancos y cristaleras arriba; marco gris y persianas blancas abajo."""
    def f(L):
        o = [pano(0, L, 0, 4.6, "marco_gris", sale=0), pano(0, L, 4.6, BAJO - .2, "blanco", sale=0)]
        o += [{"que": "hueco", "tipo": "cristalera", "x": [r2(a), r2(b)], "d": -.03, "z": [5.0, 7.0], "color": "vidrio", "marco": "blanco", "hojas": max(2, int((b - a) / .8)), "filas": 3} for a, b in ventana]
        return o + [{"que": "hueco", "tipo": "persiana", "x": [r2(a), r2(b)], "d": -.03, "z": [.1, 4.15], "color": "persiana", "marco": "marco_gris"} for a, b in reja]
    return f


caras = [
    cara("al mar, primer pano (el del sur)", B4, B3, mar(((.6, 3.0), (3.6, 5.4), (6.2, 8.6)), 2.4, (13,), (11,))),
    cara("al mar, segundo pano", B3, B2, mar(((.8, 3.0), (4.0, 6.6), (7.4, 9.4)), 2.4, (13, 3), (11, 6))),
    cara("al mar, tercer pano", B2, B1, mar(((.8, 2.8), (3.6, 6.2), (7.2, 9.4)), 2.4, (13, 4), (11,))),
    cara("norte, cuarto pano", B1, B0, mar(((1.4, 3.8), (4.6, 6.4), (7.0, 9.4)), 2.8, (13,), (11, 9))),
    cara("canto de las terrazas, lado norte", B0, A0, canto),
    cara("a tierra, ala norte (lisa)", A0, W1, lambda L: [pano(0, .12, 0, TECHO, "ocre", sale=.04, nota="bajante fina en la junta")]),
    cara("a tierra, ala norte, ventanucos", W1, W2, trasera(.1, 2.75, (.1, 1.75), 2.95, 3.84, (2.0, 3.84))),
    cara("celosia norte", W2, W3, lambda L: [pano(0, L, BAJO - 3, TECHO - 1.6, "celosia")]),
    cara("torre de la escalera, norte", W3, E1, rejas(((3.6, 5.55),))),
    cara("torre de la escalera, a tierra (lisa)", E1, E2, lambda L: []),
    cara("torre de la escalera, sur", E2, E3, rejas(((.45, 2.3), (2.75, 5.0)))),
    cara("celosia sur", E3, S1, lambda L: [pano(0, L, BAJO - 3, TECHO - 1.6, "celosia")]),
    cara("a tierra, ala sur, ventanucos", S1, S2, trasera(1.45, 4.2, (2.45, 4.15), 0, 1.2, (0, 2.2))),
    cara("sur (pared lisa, sin una ventana)", S2, A5, lambda L: []),
    cara("canto de las terrazas, lado sur", A5, B4, canto),
    cara("dos plantas de abajo, 1", A5, A4, bajo(((.5, 3.2),), ((.5, 3.2),))),
    cara("dos plantas de abajo, 2", A4, A3, bajo(((.6, 4.2), (5.0, 8.4)), ((.6, 4.2), (5.0, 8.4)))),
    cara("dos plantas de abajo, 3", A3, A2, bajo(((.6, 4.4), (5.4, 9.2)), ((.6, 4.4), (5.4, 9.2)))),
    cara("dos plantas de abajo, 4", A2, A1, bajo(((.6, 3.8), (4.6, 7.8)), ((.6, 3.8), (4.6, 7.8)))),
    cara("dos plantas de abajo, 5", A1, A0, bajo(((.2, 3.5),), ((.2, 3.4),))),
]

escribe({
    "id": "torre_ribera_6", "nombre": "La torre tostada en abanico", "tipo": "torre", "grupo": "torres_ribera", "zona": "lejos", "orden": 1, "seguro": 0.92,
    "sitio": [385.0, -2226.0], "fincas": ["3459501XG9835G"], "sustituye": True,
    "inconfundible": "La torre tostada del paseo, la mas alta de La Ribera: al mar se abre en abanico, en cuatro panos de terrazas con barandilla negra de barras tumbadas; desde la playa del sur se ve una pared enorme sin una ventana y, a su lado, la torre de la escalera con dos filas de rejas blancas.",
    "colores": {"pared": "#e2be9b", "ocre": "#dcb06c", "panza": "#e8dcc2", "viga": "#6b4a38", "baranda": "#2b2b2d", "celosia": "#66503a", "blanco": "#efece6", "marco_gris": "#77726c", "persiana": "#e9e8e4", "cristal": "#4d5a63", "cristalera": "#a9c0c9", "vidrio": "#6d7a80", "marco": "#d9dcdc", "estor": "#5d6d78",
                "azotea": "#dbcbae", "azotea_roja": "#a95a4b", "losa": "#8d9293", "vidrio_humo": "#a58a7c", "valla": "#4a4038", "piedra": "#a88468"},
    "volumenes": [
        {"que": "prisma", "nombre": "las dos plantas de abajo", "poligono": CUERPO, "z": [0, BAJO], "color": "pared"},
        {"que": "prisma", "nombre": "los catorce pisos", "poligono": CUERPO, "z": [BAJO, TECHO + .5], "color": "pared", "techo": "azotea", "nota": "enfoscado con grano. En la azotea, un trozo rojo en medio y pretil claro"},
        {"que": "prisma", "nombre": "losa que tapa la ultima terraza", "poligono": LOSA, "z": [r2(TECHO - .2), r2(TECHO + .15)], "color": "panza", "techo": "losa"},
        {"que": "prisma", "nombre": "muro del canto, norte", "poligono": muro(B0, A0), "z": [BAJO - .3, TECHO], "color": "pared"},
        {"que": "prisma", "nombre": "muro del canto, sur", "poligono": muro(A5, B4), "z": [BAJO - .3, TECHO], "color": "pared"},
        {"que": "prisma", "nombre": "torre de la escalera", "poligono": [W3, E1, E2, E3], "z": [0, 49.4], "color": "pared", "techo": "azotea_roja"},
        {"que": "prisma", "nombre": "portal", "poligono": [[378.22, -2234.92], E2, E3, S1, S2, A5, [391.83, -2241.75], [387.13, -2239.39]], "z": [0, 4.2], "color": "pared", "techo": "losa", "nota": "de una planta; encima, terraza con barandilla de cristal ahumado. La puerta, de cristal, bajo una marquesina blanca, mira al paseo"}],
    "bloque": {
        "pared": "#e2be9b", "material": "enfoscado", "bandas": {"alto": .25, "color": "#dcb06c", "nota": "rayas ocres finas, una por piso, solo en los dos muros del canto de las terrazas"}, "piso": PISO,
        "bajo": {"alto": BAJO, "color": "#77726c", "pilotis": False, "nota": "dos plantas: abajo, marcos de piedra gris y persianas blancas; arriba, pilares blancos y cristaleras de cuadros"},
        "terrazas": {"forma": "abanico", "sitios": [{"que": "terraza corrida, cuatro panos", "losa": LOSA, "borde": [B0, B1, B2, B3, B4]}], "canto": {"alto": .2, "color": "#e8dcc2"}, "panza": "#e8dcc2", "peto": "barandilla", "barandilla": "#2b2b2d", "alto_barandilla": 1.0,
                     "barrotes": "tumbados, 5", "metidas": False, "cerradas": .12, "color_cierre": "#d9dcdc", "color_cristal": "#a9c0c9", "toldos": .12, "color_toldo": "#5d6d78",
                     "nota": "una terraza por piso que da la vuelta de un muro al otro, con tres esquinas en pico. La pared de detras no va paralela: la terraza hace 2,3 m en unos sitios y casi 4 en otros. Encima de las puertas, un dintel marron oscuro que desde abajo se ve en diagonal"},
        "ventanas": {"ancho": 2.65, "alto": .8, "alfeizar": 1.1, "persiana": "#e9e8e4", "nota": "solo por detras: una rendija tumbada por piso junto a la celosia, en las dos alas"},
        "ciegas": [[A0, W1], [S2, A5], [E1, E2]], "toldos": None, "remate": "#efe6d2", "azotea": "#dbcbae",
        "celosias": {"color": "#66503a", "nota": "dos calles de ladrillo calado marron, de arriba abajo, una a cada lado de la torre de la escalera"},
        "caseton": {"poligono": [W3, E1, E2, E3], "alto": 3.0, "color": "#e2be9b", "nota": "es la torre de la escalera, que sube 3 m mas que el resto; con antenas"}},
    "caras": caras,
    "sueltos": [
        {"que": "antenas", "sitio": [380.6, -2229.6], "z": [49.4, 53.5], "color": "#6d6f70"},
        {"que": "marquesina", "sitio": [390.6, -2241.6], "tam": [4.2, 1.6, .5], "z": [3.3, 3.8], "rumbo": 117, "color": "blanco"},
        {"que": "barandilla", "linea": [[391.83, -2241.75], [387.13, -2239.39], [378.22, -2234.92]], "z": [4.2, 5.4], "color": "vidrio_humo", "nota": "cristal ahumado"},
        {"que": "valla", "linea": [[364.0, -2227.8], [374.0, -2207.9], [384.0, -2212.9]], "alto": 1.9, "color": "valla", "nota": "lamas marron oscuro sobre un murete de piedra de 60 cm"}],
    "plantas": [{"que": "datilera", "sitio": s, "alto": h} for s, h in (([405.6, -2243.4], 9.0), ([403.6, -2248.6], 13.0), ([410.4, -2232.4], 11.0), ([412.0, -2222.8], 12.0))],
    "suelo": [], "carteles": [],
    "vistas": [
        {"desde": [417.0, -2251.5], "rumbo": 306, "cabeceo": -17, "campo": 60, "ojo": 1.7, "se_ve": "el abanico de terrazas desde el paseo, con las dos plantas de abajo y, a la izquierda, la torre de la escalera", "foto": "miradas/bajado/catastro_foto/3459501XG9835G.jpg"},
        {"desde": [386.0, -2175.2], "rumbo": 177.8, "cabeceo": -20, "campo": 75, "ojo": 2.35, "se_ve": "el frente de terrazas desde el norte, entero"},
        {"desde": [365.2, -2197.3], "rumbo": 139.7, "cabeceo": -24.5, "campo": 75, "ojo": 2.35, "se_ve": "el canto con las rayas ocres, la pared lisa y las rejas de la escalera"},
        {"desde": [346.3, -2250.0], "rumbo": 59.5, "cabeceo": -16, "campo": 75, "ojo": 2.35, "se_ve": "la parte de atras: torre de la escalera entre dos calles de celosia marron"}],
    "fotos": [{"ruta": "miradas/bajado/commons/fotos/Santiago de la Ribera.jpg", "de": "Wikimedia Commons, 2022, CC BY-SA 4.0", "sirve_para": "la torre desde la playa del sur: pared ciega, torre de la escalera y color de hoy; al lado, la blanca y la de ladrillo"},
              {"ruta": "miradas/bajado/catastro_foto/3459501XG9835G.jpg", "de": "Catastro, 2014", "sirve_para": "el abanico de terrazas y las dos plantas de abajo (entonces era crema; hoy es tostada)"}],
    "sin_dato": ["las puertas de las terrazas, una a una", "el nombre del local de abajo (lo tapa un arbol)", "la caseta baja de la esquina del oeste (364,-2228): solo sale en el Catastro"]
})
