# -*- coding: utf-8 -*-
"""Torre 4 de La Ribera, la de dos caras: crema hacia el mar, ladrillo hacia tierra. Finca 3663102XG9836D."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from torre_ribera_piezas import aerea, escribe, largo, pano, pisos, r2, recorta, ventanas

M = aerea(487, -1873, 33.333, 1.0, 7.7)                            # lamina de 1600 px y 48 m; el tejado sale corrido 1,0 m al este y 7,7 al norte
P = lambda l: [M(*q) for q in l]
BAJO, PISO, TECHO = 3.6, 2.733, 44.6
Z = pisos(BAJO, PISO, 15)

# el frente del mar, de norte a sur: cuatro modulos; cada uno sale un metro mas que el anterior
MAR = [((945, 190), (990, 415)), ((1040, 425), (1105, 715)), ((1130, 715), (1185, 1000)), ((1210, 1010), (1265, 1312))]
CUERPO = P([(470, 65), (903, 179), (948, 404), (1040, 425), (1064, 532), (1004, 545), (1045, 728), (1130, 715), (1151, 823), (1090, 835), (1124, 1012), (1210, 1010), (1230, 1118), (1169, 1129), (1204, 1318),
            (810, 1325), (805, 1172), (762, 1172), (758, 1090), (722, 1085), (715, 900), (668, 900), (664, 826), (620, 826), (612, 608), (574, 605), (568, 525), (528, 520), (522, 338), (488, 335), (484, 285), (405, 262)])
TERRAZAS = {"modulo 1 (norte)": [(903, 179), (945, 190), (990, 415), (948, 404)], "modulo 2": [(1064, 532), (1105, 715), (1045, 728), (1004, 545)],
            "modulo 3": [(1151, 823), (1185, 1000), (1124, 1012), (1090, 835)], "modulo 4 (sur)": [(1230, 1118), (1265, 1312), (1204, 1318), (1169, 1129)]}
CAJA_N, CAJA_S = P([(530, 335), (735, 335), (735, 515), (530, 515)]), P([(715, 910), (930, 910), (930, 1075), (715, 1075)])


def cara(nombre, a, b, piezas, base=True):
    a, b = M(*a), M(*b)
    L = largo(a, b)
    f = [pano(0, L, 0, 3.0, "piedra", sale=0), pano(0, L, 3.0, 3.6, "crema", sale=.03)] if base else []
    return {"nombre": nombre, "linea": [a, b], "piezas": recorta(f + piezas(L), L)}


def balcones(x0, x1, cierra=(), toldo=()):
    """Terraza metida entre dos pilastras: canto crema, tira parda y barrotes gris claro."""
    o = []
    for k, z in enumerate(Z):
        o += [{"que": "hueco", "tipo": "puerta", "x": [r2(x0 + .6), r2(x1 - .6)], "d": 1.85, "z": [z, r2(z + 2.2)], "color": "cristal", "marco": "marco"},
              {"que": "cuerpo", "x": [r2(x0), r2(x1)], "d": [0, 1.85], "z": [r2(z - .33), z], "color": "crema"},
              {"que": "cuerpo", "x": [r2(x0), r2(x1)], "d": [.02, .14], "z": [z, r2(z + .2)], "color": "tira"},
              {"que": "barandilla", "x": [r2(x0), r2(x1)], "d": .08, "z": [r2(z + .2), r2(z + 1.05)], "color": "baranda"}]
        if k in cierra:
            o.append({"que": "hueco", "tipo": "cristalera", "x": [r2(x0 + .05), r2(x1 - .05)], "d": .1, "z": [r2(z + 1.05), r2(z + 2.4)], "color": "cristalera", "marco": "marco", "marco_ancho": .07, "hojas": 6})
        if k in toldo:
            o.append({"que": "toldo", "x": [r2(x0 + .1), r2(x1 - .1)], "d": .1, "z": [r2(z + 1.95), r2(z + 2.4)], "color": "toldo"})
    return o


def modulo(cierra, toldo):
    """De izquierda (sur) a derecha (norte), mirando desde el mar: la terraza y, a su derecha, el pano de ventanas con la pilastra."""
    def f(L):
        o = [pano(0, L, BAJO, TECHO + .5, "crema", d=1.9, sale=0)] + balcones(0, L - 3.3, cierra, toldo) + [pano(L - 3.3, L, BAJO, TECHO + .5, "crema", sale=.05), pano(0, L, TECHO - .33, TECHO + .5, "crema", sale=.02)]
        return o + [dict(q, d=-.05) for q in ventanas(L - 3.05, L - .45, Z, .75, 1.45, marco="junta", ancho_marco=.06, hojas=2)]
    return f


def escalera(L):
    o = []
    for a, b, c, n in ((.25, 1.6, "celosia", "celosia de ladrillo pardo"), (4.0, L - .2, "celosia", "celosia de ladrillo pardo")):
        o += [pano(a, b, z + .05, z + PISO - .35, c, d=.2, sale=0, nota=n) for z in Z] + [pano(a, b, z - .3, z, "crema", d=.1, sale=0) for z in Z]
    return o + [pano(2.2, 3.4, BAJO, 47.0, "escalera", d=.15, sale=0, nota="tira gris de arriba abajo: la escalera, con lamas y cristal"), pano(1.6, 2.2, BAJO, TECHO + .3, "ladrillo", sale=.25), pano(3.4, 4.0, BAJO, TECHO + .3, "ladrillo", sale=.25)]


caras = [
    cara("al mar, modulo 1 (el del norte)", MAR[0][1], MAR[0][0], lambda L: [pano(0, L, BAJO, TECHO + .5, "crema", d=1.9, sale=0)] + balcones(0, L, (11,), (2, 5)) + [pano(0, L, TECHO - .33, TECHO + .5, "crema", sale=.02)]),
    cara("al mar, modulo 2", MAR[1][1], MAR[1][0], modulo((1, 12), (0, 3, 4))),
    cara("al mar, modulo 3", MAR[2][1], MAR[2][0], modulo((0, 6, 9), (2, 10))),
    cara("al mar, modulo 4 (el del sur)", MAR[3][1], MAR[3][0], modulo((2, 8, 11, 12), (1,))),
    cara("norte", (945, 190), (470, 65), lambda L: balcones(0, 1.8, (), ()) + [pano(1.8, 3.15, z, z + PISO - .33, "pizarra", d=.05, sale=0) for z in Z] + [pano(1.8, 3.15, z - .33, z, "crema") for z in Z] + [pano(3.15, 6.9, BAJO, TECHO, "crema")]
         + [dict(q, d=-.04) for q in ventanas(4.2, 5.9, Z, .8, 1.4, marco="junta", ancho_marco=.06)] + ventanas(8.0, 9.1, Z, .9, 1.35) + ventanas(10.1, 11.15, Z, .9, 1.35) + ventanas(12.4, 13.4, Z, .9, 1.35)),
    cara("sur", (810, 1325), (1265, 1312), lambda L: ventanas(1.6, 2.6, Z, .9, 1.35) + ventanas(4.0, 5.0, Z, .9, 1.35) + [pano(7.0, 7.7, BAJO, TECHO, "crema", sale=.15)] + [pano(7.7, 11.0, z, z + PISO - .33, "pizarra", d=.05, sale=0) for z in Z]
         + [pano(7.7, 11.0, z - .33, z, "crema") for z in Z] + [pano(11.0, 11.6, BAJO, TECHO, "crema", sale=.05)] + balcones(11.6, L, (), ())),
    cara("a tierra, punta norte", (470, 65), (405, 262), lambda L: ventanas(1.1, 2.2, Z, .9, 1.35) + ventanas(3.9, 5.0, Z, .9, 1.35)),
    cara("a tierra, escalera norte", (522, 338), (528, 520), escalera),
    cara("a tierra, entre las dos escaleras", (612, 608), (620, 826), lambda L: ventanas(1.0, 1.5, Z, 1.3, .6, color="cristal") + ventanas(3.6, 4.7, Z, .9, 1.35)),
    cara("a tierra, escalera sur", (715, 900), (722, 1085), escalera),
    cara("a tierra, punta sur", (805, 1172), (810, 1325), lambda L: ventanas(.8, 1.3, Z, 1.3, .6, color="cristal")),
]

escribe({
    "id": "torre_ribera_4", "nombre": "La torre de las dos caras: crema al mar, ladrillo a tierra", "tipo": "torre", "grupo": "torres_ribera", "zona": "lejos", "orden": 1, "seguro": 0.86,
    "sitio": [510.5, -1900.5], "fincas": ["3663102XG9836D"], "sustituye": True,
    "inconfundible": "Una torre ancha de 16 plantas con dos caras: hacia el mar, crema, en cuatro cuerpos que van saliendo como un biombo, con terrazas metidas y una columna de persianas blancas en cada uno; por los lados y por detras, ladrillo rojizo a costillas.",
    "colores": {"crema": "#ece4d6", "ladrillo": "#b5805f", "pizarra": "#66757f", "piedra": "#9aa0a6", "tira": "#5a463c", "baranda": "#b9bcbd", "persiana": "#f1efe9", "junta": "#cfc4b1", "marco": "#dfdedb", "recerco": "#a3714f", "celosia": "#7a5139", "escalera": "#8f979c",
                "cristal": "#434b52", "cristalera": "#8fa6b4", "toldo": "#e3c04a", "azotea": "#b28378", "panza": "#ded6c8"},
    "volumenes": [
        {"que": "prisma", "nombre": "planta baja", "poligono": CUERPO, "z": [0, 3.0], "color": "piedra", "acabado": "aplacado", "nota": "losas de piedra gris azulada de 40 x 20 cm"},
        {"que": "prisma", "nombre": "franja crema", "poligono": CUERPO, "z": [3.0, BAJO], "color": "crema"},
        {"que": "prisma", "nombre": "los quince pisos", "poligono": CUERPO, "z": [BAJO, TECHO + .5], "color": "ladrillo", "techo": "azotea", "nota": "por el lado del mar no es ladrillo: es crema (ver las caras)"},
        {"que": "prisma", "nombre": "caja de la escalera norte", "poligono": CAJA_N, "z": [TECHO, 47.9], "color": "ladrillo", "techo": "azotea"},
        {"que": "prisma", "nombre": "caja de la escalera sur", "poligono": CAJA_S, "z": [TECHO, 47.9], "color": "ladrillo", "techo": "azotea"}],
    "bloque": {
        "pared": "#ece4d6", "pared_tierra": "#b5805f", "material_tierra": "ladrillo", "bandas": None, "piso": PISO,
        "bajo": {"alto": BAJO, "color": "#9aa0a6", "pilotis": False, "nota": "piedra gris azulada y, encima, una franja crema de 60 cm. Hacia el mar es de piedra tostada, con puertas de cristal"},
        "terrazas": {"forma": "metida", "sitios": [{"que": k, "losa": P(v), "borde": P(v[1:3]) if k == "modulo 1 (norte)" else P(v[:2])} for k, v in TERRAZAS.items()], "canto": {"alto": .33, "color": "#ece4d6"}, "tira": {"alto": .2, "color": "#5a463c"},
                     "peto": "barandilla", "barandilla": "#b9bcbd", "alto_barandilla": 1.05, "metidas": True, "fondo_dentro": 1.85, "panza": "#ded6c8", "cerradas": .15, "color_cierre": "#dfdedb", "color_cristal": "#8fa6b4", "toldos": .2, "color_toldo": "#e3c04a",
                     "nota": "cuatro columnas. De abajo arriba: canto crema de 33 cm, tira parda de 20 cm y barrotes gris claro. Dentro queda oscuro: de lejos son cuatro rayas verticales oscuras. Las de las dos puntas doblan la esquina y, por el costado, se cierran con un pano de pizarra gris azulada"},
        "ventanas": {"ancho": 2.6, "alto": 1.45, "persiana": "#f1efe9", "marco": "#cfc4b1", "nota": "hacia el mar, una por piso en cada cuerpo, casi de lado a lado, con la persiana blanca bajada: hacen una columna blanca. En el ladrillo son mas pequenas, 1,05 x 1,35: tres filas en el costado norte y dos en el sur"},
        "costillas": {"nota": "por detras el ladrillo hace costillas de arriba abajo; entre ellas, dos escaleras de tira gris y cuatro celosias de ladrillo pardo con una raya crema en cada piso"},
        "ciegas": [], "toldos": None, "remate": "#ece4d6", "azotea": "#b28378",
        "caseton": {"poligono": CAJA_S, "otro": CAJA_N, "alto": 3.3, "color": "#b5805f"}},
    "caras": caras,
    "sueltos": [{"que": "antenas", "sitio": M(640, 420), "z": [47.9, 50.4], "color": "#d9dadb", "nota": "tres antenas de telefono blancas"}, {"que": "antenas", "sitio": M(820, 990), "z": [47.9, 50.0], "color": "#d9dadb"}],
    "plantas": [
        {"que": "datilera", "sitio": s, "alto": h, "nota": "palmera datilera fina, con el pie del tronco pintado de blanco"} for s, h in (([531.2, -1893.4], 11.5), ([528.6, -1901.2], 12.5), ([526.4, -1908.6], 12.0), ([524.8, -1913.8], 9.0), ([533.4, -1887.4], 10.5))] + [
        {"que": "datilera", "sitio": [499.4, -1917.6], "alto": 9.0}, {"que": "datilera", "sitio": [496.2, -1914.4], "alto": 8.5}, {"que": "seto", "linea": [[534.0, -1890.0], [523.0, -1922.0]], "alto": 1.2, "nota": "seto verde brillante sobre un bordillo de piedra, hacia el paseo"}],
    "suelo": [], "carteles": [],
    "vistas": [
        {"desde": [541.0, -1872.0], "rumbo": 232, "cabeceo": -20, "campo": 65, "ojo": 1.7, "se_ve": "la cara del mar en biombo y, a la derecha, el costado de ladrillo, por encima de una casita blanca", "foto": "miradas/bajado/catastro_foto/3663102XG9836D.jpg"},
        {"desde": [505.4, -1853.7], "rumbo": 170.2, "cabeceo": -19.4, "campo": 75, "ojo": 2.35, "se_ve": "el costado norte: terrazas, pizarra, tira crema y ladrillo con tres filas de ventanas"},
        {"desde": [476.2, -1936.8], "rumbo": 44.2, "cabeceo": -18, "campo": 75, "ojo": 2.35, "se_ve": "la parte de atras, a costillas de ladrillo"}],
    "fotos": [{"ruta": "miradas/bajado/catastro_foto/3663102XG9836D.jpg", "de": "Catastro, 2014", "sirve_para": "la cara del mar entera, desde el paseo: es la que hay que clavar"}],
    "sin_dato": ["la parte de atras, metro a metro: esta sacada de una vista de lejos y de la foto aerea", "la planta baja por el lado del mar, detras del seto"]
})
