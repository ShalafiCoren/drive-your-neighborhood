# -*- coding: utf-8 -*-
"""Torre 5 de La Ribera: la torre blanca del paseo, con terrazas corridas al mar. Finca 3560401XG9836B."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from torre_ribera_piezas import escribe, largo, pano, pisos, r2, recorta, terraza, ventanas

BAJO, PISO, TECHO = 3.35, 2.78, 45.05
Z = pisos(BAJO, PISO, 15)
# esquinas del Catastro, casan con el tejado de la foto aerea
A, B, C, D = [435.35, -2113.85], [443.65, -2117.98], [442.77, -2119.77], [451.83, -2124.28]           # lado norte, de tierra a mar
E, F, G, H = [445.49, -2137.01], [436.61, -2132.59], [435.71, -2134.39], [427.05, -2130.08]           # lado sur, de mar a tierra
I, J, K, Q = [429.91, -2124.34], [432.95, -2125.85], [435.11, -2121.51], [432.25, -2120.08]           # el entrante de atras
PLANTA = [A, B, C, D, E, F, G, H, I, J, K, Q]
U = [.8943, -.4473]                                                # hacia el mar
V = [-.4473, -.8943]                                               # hacia el sur


def mas(p, u=0, v=0):
    return [r2(p[0] + U[0] * u + V[0] * v), r2(p[1] + U[1] * u + V[1] * v)]


MAR = [mas(D), mas(D, 1.8), mas(E, 1.8), mas(E)]
BAL_N = [mas(B, -3.95), mas(B, -3.95, -1.2), mas(B, 1.1, -1.2), mas(B, 1.1, 2.0), mas(B, 0, 2.0), mas(B)]
BAL_S = [mas(G, -4.66), mas(G, -4.66, 1.2), mas(G, 1.1, 1.2), mas(G, 1.1, -2.0), mas(G, 0, -2.0), mas(G)]


def cara(nombre, a, b, piezas):
    L = largo(a, b)
    return {"nombre": nombre, "linea": [a, b], "piezas": recorta(piezas(L), L)}


def ment(L, z, xs, d0, d1):
    return [{"que": "cuerpo", "x": [r2(x - .13), r2(x + .13)], "d": [d0, d1], "z": [r2(z - .55), r2(z - .2)], "color": "mensula", "nota": "ménsula: triangulo, alta en la pared y en punta hacia fuera"} for x in xs]


def mar(L):                                                        # izquierda = sur; d = 0 es la barandilla, la pared esta en d = 1,8
    o = []
    for i, z in enumerate(Z):
        o += [{"que": "cuerpo", "x": [0, r2(L)], "d": [0, 1.8], "z": [r2(z - .2), z], "color": "blanco"}] + ment(L, z, (.2, 3.7, 7.1, 10.6, L - .2), .25, 1.8)
        o += [{"que": "hueco", "tipo": "puerta", "x": [x, r2(x + w)], "d": 1.8, "z": [r2(z + .05), r2(z + 2.15)], "color": "cristal", "marco": "marco"} for x, w in ((1.1, 2.1), (4.6, 1.5), (8.1, 1.5), (11.1, 2.1))]
        c = {0: (0, L), 1: (0, 7.1), 10: (4.0, 8.0), 14: (0, 9.5)}.get(i)
        if c:
            o.append({"que": "hueco", "tipo": "cristalera", "x": [r2(c[0] + .05), r2(c[1] - .05)], "d": .1, "z": [r2(z + 1.0), r2(z + 2.55)], "color": "cristalera", "marco": "marco", "marco_ancho": .07, "hojas": int((c[1] - c[0]) / .8)})
        t = {3: (7.0, L), 4: (0, 6.0), 12: (7.4, 12.0)}.get(i)
        if t:
            o.append({"que": "toldo", "x": [r2(t[0]), r2(t[1])], "d": .1, "z": [r2(z + 2.1), r2(z + 2.55)], "color": "toldo"})
        o.append({"que": "barandilla", "x": [0, r2(L)], "d": .06, "z": [z, r2(z + 1.0)], "color": "baranda"})
    o.append({"que": "cuerpo", "x": [0, r2(L)], "d": [-.05, 1.8], "z": [r2(TECHO - .2), r2(TECHO + .1)], "color": "blanco", "nota": "la losa que tapa la ultima terraza"})
    o += [{"que": "hueco", "tipo": "cristalera", "x": [.2, r2(L - .2)], "d": 1.0, "z": [.1, 2.6], "color": "cristalera", "marco": "marco", "hojas": 9, "nota": "restaurante: cristal de lado a lado con postes de madera"}, {"que": "toldo", "x": [-.6, r2(L + .6)], "d": -1.6, "z": [2.45, 2.95], "color": "blanco"}]
    return o


def brazo(x0, x1, bajo):
    return lambda L: ventanas(x0, x1, Z, .95, 1.3, marco="blanco") + [pano(0, L, 3.05, 3.2, "sombra", sale=.06)] + bajo


def lado(L):
    """El ala del lado del mar: tres filas de ventanas y un trozo liso. x desde el rincon."""
    return ventanas(1.75, 2.85, Z, .95, 1.3, marco="blanco") + ventanas(3.7, 4.75, Z, .95, 1.3, marco="blanco") + ventanas(5.55, 6.1, Z, .95, 1.3, marco="blanco")


def espejo(f):
    def g(L):
        return [dict(q, x=[r2(L - q["x"][1]), r2(L - q["x"][0])]) for q in f(L)]
    return g


def ala(cierra, toldo):
    """El ala de tierra: ventana, ventanuco y la columna de balcones, que dobla la esquina. x desde la esquina de tierra."""
    def f(L):
        o = ventanas(1.85, 3.0, Z, .95, 1.3, marco="blanco") + ventanas(4.0, 4.5, Z, .95, 1.3, marco="blanco")
        o += terraza(5.0, L + 1.1, 1.2, 0, Z, techo=TECHO, canto=.2, baranda=1.0, puerta=(5.4, 7.6), cierra=cierra, color="blanco")
        for z in Z:
            o += ment(L, z, (7.6,), -1.1, 0)
        for k in toldo:
            o.append({"que": "toldo", "x": [5.1, 9.0], "d": -1.15, "z": [r2(Z[k] + 1.0), r2(Z[k] + 2.5)], "color": "toldo_verde"})
        return o + [pano(0, L, 3.05, 3.2, "sombra", sale=.06)]
    return f


def galerias(L):
    o = []
    for i, z in enumerate(Z):
        o += [{"que": "cuerpo", "x": [0, r2(L)], "d": [-.7, 0], "z": [r2(z - .2), z], "color": "blanco"}, {"que": "cuerpo", "x": [0, r2(L)], "d": [-.7, -.6], "z": [z, r2(z + 1.0)], "color": "blanco"},
              {"que": "hueco", "tipo": "cristalera", "x": [.1, r2(L / 2 - .1)], "d": -.62, "z": [r2(z + 1.0), r2(z + 2.5)], "color": ("cristal", "persiana", "cristalera")[i % 3], "marco": "marco"},
              {"que": "hueco", "tipo": "cristalera", "x": [r2(L / 2 + .1), r2(L - .1)], "d": -.62, "z": [r2(z + 1.0), r2(z + 2.5)], "color": ("persiana", "cristal", "cristal")[i % 3], "marco": "marco"}]
    return o + [{"que": "hueco", "tipo": "puerta", "x": [r2(L - 1.6), r2(L - .7)], "d": 0, "z": [.05, 2.15], "color": "gris", "marco": "blanco"}]


bajo_s = [{"que": "hueco", "tipo": "puerta", "x": [2.15, 3.5], "d": 0, "z": [.1, 2.25], "color": "gris", "marco": "blanco", "hojas": 2}, {"que": "hueco", "tipo": "rejilla", "x": [4.25, 5.25], "d": 0, "z": [.4, 1.85], "color": "gris", "marco": "blanco"}, pano(0, 6.4, 0, .4, "piedra", sale=.08, nota="zocalo de piedras blancas irregulares")]
caras = [cara("al mar (este), terrazas corridas", MAR[2], MAR[1], mar),
         cara("norte, ala del mar", D, C, espejo(lado)),
         cara("norte, ala de tierra con los balcones", B, A, espejo(ala((0, 1, 2, 3, 5, 8, 11, 12), ()))),
         cara("sur, ala de tierra con los balcones", H, G, ala((5, 9, 14), (13,))),
         cara("sur, ala del mar", F, E, lado),
         cara("a tierra, brazo norte", A, Q, brazo(4.05, 5.3, [])),
         cara("a tierra, brazo sur", I, H, brazo(1.48, 2.6, bajo_s)),
         cara("a tierra, el fondo del entrante", K, J, galerias)]

escribe({
    "id": "torre_ribera_5", "nombre": "La torre blanca del paseo", "tipo": "torre", "grupo": "torres_ribera", "zona": "lejos", "orden": 1, "seguro": 0.9,
    "sitio": [439.0, -2125.4], "fincas": ["3560401XG9836B"], "sustituye": True,
    "inconfundible": "La torre blanca, justo enfrente del club nautico: 16 plantas, terrazas corridas al mar sostenidas por mensulas marrones en triangulo y barandilla blanca; en cada costado, una columna de balcones que dobla la esquina, y abajo un restaurante con toldos blancos.",
    "colores": {"blanco": "#f1efe9", "mensula": "#5a4634", "baranda": "#dcdedc", "cristal": "#4b555b", "cristalera": "#9db4bf", "marco": "#f1efe9", "persiana": "#e6e4dd", "toldo": "#4fb0aa", "toldo_verde": "#1f6a55", "azotea": "#a9594f", "caseton": "#a9796f", "gris": "#8d9294", "piedra": "#d9d6cd", "sombra": "#cfcdc8"},
    "volumenes": [
        {"que": "prisma", "nombre": "planta baja", "poligono": PLANTA, "z": [0, BAJO], "color": "blanco"},
        {"que": "prisma", "nombre": "los quince pisos", "poligono": PLANTA, "z": [BAJO, TECHO + .55], "color": "blanco", "techo": "azotea", "nota": "liso, enfoscado blanco. Arriba lleva una barandilla muy fina de tubo, todo alrededor"},
        {"que": "prisma", "nombre": "caseton", "poligono": [[441.7, -2131.71], [438.05, -2129.98], [439.29, -2127.48], [436.79, -2126.24], [434.7, -2126.02], [436.18, -2123.05], [440.32, -2125.11], [441.55, -2122.63], [445.29, -2124.49]], "z": [TECHO, 47.9], "color": "caseton", "techo": "azotea", "nota": "rosa ladrillo, con antenas de telefono encima"},
        {"que": "prisma", "nombre": "caseta blanca de atras", "poligono": [[433.48, -2117.61], [431.25, -2122.08], [428.39, -2120.66], [430.62, -2116.18]], "z": [0, 2.9], "color": "blanco"}],
    "bloque": {
        "pared": "#f1efe9", "material": "enfoscado", "bandas": None, "piso": PISO,
        "bajo": {"alto": BAJO, "color": "#f1efe9", "pilotis": False, "nota": "hacia el mar, restaurante de cristal con postes de madera y toldos blancos; por los lados, blanco y casi sin huecos"},
        "terrazas": {"forma": "corrida", "sitios": [{"que": "terraza corrida del mar", "losa": MAR, "borde": MAR}, {"que": "balcon del norte, dobla la esquina", "losa": BAL_N, "borde": BAL_N[:5]}, {"que": "balcon del sur, dobla la esquina", "losa": BAL_S, "borde": BAL_S[:5]}],
                     "canto": {"alto": .2, "color": "#f1efe9"}, "peto": "barandilla", "barandilla": "#dcdedc", "alto_barandilla": 1.0, "metidas": False, "panza": "#f1efe9", "cerradas": .2, "color_cierre": "#f1efe9", "color_cristal": "#9db4bf", "toldos": .1, "color_toldo": "#4fb0aa",
                     "mensulas": {"color": "#5a4634", "por_piso": 5, "ancho": .26, "alto": .35, "nota": "bajo cada losa, triangulos de hormigon pintados de marron: altos en la pared y en punta hacia fuera. Es lo que mas se reconoce de cerca"}},
        "ventanas": {"ancho": 1.1, "alto": 1.3, "alfeizar": .95, "persiana": "#e6e4dd", "recercado": None, "nota": "ventanas sueltas en filas rectas, sin marco de otro color; las pequenas son de 55 cm"},
        "ciegas": [[mas(D), mas(D, -3.9)], [mas(E), mas(E, -3.8)]], "toldos": "#4fb0aa", "remate": "#f1efe9", "azotea": "#a9594f", "caseton": {"alto": 2.85, "color": "#a9796f"}},
    "caras": caras,
    "sueltos": [
        {"que": "tubo", "sitio": [430.3, -2124.1], "radio": .28, "z": [3.0, 46.2], "color": "blanco", "nota": "salida de humos del restaurante: un tubo gordo blanco pegado al brazo sur, por el entrante, de abajo arriba"},
        {"que": "antenas", "sitio": [438.4, -2128.2], "z": [47.9, 51.5], "color": "#6d6f70", "nota": "antenas de telefono, varias juntas"},
        {"que": "murete", "linea": [[452.7, -2126.4], [456.9, -2128.4], [452.3, -2137.9], [448.1, -2136.5]], "alto": 1.0, "color": "blanco", "nota": "la terraza del restaurante en el paseo, con jardineras y mesas"}],
    "plantas": [{"que": "datilera", "sitio": [454.6, -2116.8], "alto": 11.0}, {"que": "datilera", "sitio": [458.4, -2121.4], "alto": 12.0}, {"que": "datilera", "sitio": [456.0, -2131.6], "alto": 11.5}, {"que": "datilera", "sitio": [424.6, -2134.4], "alto": 7.0, "copa": 5.5}],
    "suelo": [{"que": "patio", "poligono": [[424.8, -2107.0], [434.6, -2111.9], [426.6, -2130.6], [414.0, -2128.9]], "color": "#8fae98", "nota": "patio verde de pista, con valla de alambre de 2 m y murete blanco"}],
    "carteles": [],
    "vistas": [
        {"desde": [427.6, -2082.8], "rumbo": 159.5, "cabeceo": -23.5, "campo": 75, "ojo": 2.35, "se_ve": "la torre entera desde el noroeste: balcones del norte y los dos brazos de atras"},
        {"desde": [394.8, -2156.8], "rumbo": 47.8, "cabeceo": -16, "campo": 75, "ojo": 2.35, "se_ve": "el costado sur, con los balcones que doblan la esquina y, a la derecha, el canto de las terrazas"},
        {"desde": [409.2, -2126.9], "rumbo": 83, "cabeceo": -19, "campo": 75, "ojo": 2.35, "se_ve": "el lado de tierra de cerca: dos brazos blancos y el entrante lleno de galerias"}],
    "fotos": [{"ruta": "miradas/bajado/catastro_foto/3560401XG9836B.jpg", "de": "Catastro, 2014", "sirve_para": "la cara del mar y el costado norte: es la vista que hay que clavar"},
              {"ruta": "miradas/bajado/commons/fotos/Santiago de la Ribera.jpg", "de": "Wikimedia Commons, 2022, CC BY-SA 4.0", "sirve_para": "la torre desde la playa del sur, con el caseton rosa, entre la tostada y la de ladrillo"}],
    "sin_dato": ["el nombre del restaurante de abajo (no se lee)", "las puertas de las terrazas, una a una"]
})
