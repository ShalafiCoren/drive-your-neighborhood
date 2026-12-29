# -*- coding: utf-8 -*-
"""Torre 1 de La Ribera, la del norte: cuatro brazos en cruz, repintada de color arena. Finca 3868101XG9836H."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from torre_ribera_piezas import aerea, escribe, largo, pano, pisos, recorta, terraza, ventanas

M = aerea(675, -1354, 39.47, 1.3, 11.7)          # lamina de 1500 px y 38 m; el tejado sale corrido 1,3 m al este y 11,7 al norte
P = lambda l: [M(*q) for q in l]

# planta (lo que se ve desde el aire): los cuatro brazos
NO, NE = (493, 150), (780, 77)                                  # punta del brazo norte
IN_NE = (888, 485)                                              # rincon entre el brazo norte y el este
E1, E2, E3, SE = (1222, 392), (1229, 421), (1283, 407), (1355, 701)   # punta del brazo este (con su escalon)
CH1, CH2 = (985, 795), (907, 907)                               # chaflan del rincon sureste, con su columna de balcones
S1, S2 = (1005, 1262), (703, 1339)                              # punta del brazo sur
IN_SO = (590, 975)
O1, O2 = (206, 1073), (130, 765)                                # punta del brazo oeste
OC, NC = (530, 660), (603, 572)                                 # chaflan del rincon noroeste: la escalera, con lamas
CUERPO = P([NO, NE, IN_NE, E1, E2, E3, SE, CH1, CH2, S1, S2, IN_SO, O1, O2, OC, NC])
CASETON = P([(560, 672), (598, 578), (775, 655), (955, 690), (905, 900), (690, 805), (712, 748)])

PISO, BAJO, TECHO = 2.75, 2.9, 41.4
Z = pisos(BAJO, PISO, 14)                         # suelo de cada piso: el 0 es el de piedra, los otros 13 son color arena
Z13 = Z[1:]

LOSA = {
    "brazo norte": P([(645, 85), (855, 38), (907, 290), (839, 305), (790, 318), (743, 139), (658, 160)]),
    "brazo este": P([(1345, 525), (1405, 790), (1195, 827), (1195, 741), (1182, 692), (1293, 664), (1262, 552), (1312, 540)]),
    "brazo sur": P([(962, 1115), (1055, 1095), (1095, 1295), (820, 1360), (820, 1309), (807, 1260), (943, 1225), (913, 1128)]),
    "brazo oeste": P([(163, 900), (126, 910), (178, 1160), (410, 1100), (410, 1021), (397, 972), (243, 1011), (212, 887)]),
}
BORDE = {
    "brazo norte": P([(645, 111), (645, 85), (855, 38), (907, 290), (839, 305)]),
    "brazo este": P([(1312, 540), (1345, 525), (1405, 790), (1195, 827), (1195, 741)]),
    "brazo sur": P([(962, 1115), (1055, 1095), (1095, 1295), (820, 1360), (820, 1309)]),
    "brazo oeste": P([(163, 900), (126, 910), (178, 1160), (410, 1100), (410, 1021)]),
}
RINCON = P([(985, 795), (1010, 789), (1040, 815), (955, 945), (915, 935), (907, 907)])


def cara(nombre, a, b, piezas, **mas):
    a, b = M(*a), M(*b)
    L = largo(a, b)
    base = [pano(0, L, 0, BAJO, "bajo", sale=0), pano(0, L, BAJO, Z[1], "piedra", sale=0)] if mas.pop("con_base", True) else []
    return dict({"nombre": nombre, "linea": [a, b], "piezas": recorta(base + piezas(L), L)}, **mas)


def punta(x0, x1, vuelo, puerta, cierra):
    return terraza(x0, x1, vuelo, 1.3, Z, techo=TECHO, puerta=puerta, cierra=cierra)


caras = [
    cara("brazo sur, la punta (mira al sur)", S2, S1, lambda L: punta(2.9, L + 1.8, 1.3, (3.6, L - .9), (3, 9, 12))),
    cara("brazo sur, lado del mar (mira al este)", S1, CH2, lambda L: punta(-1.3, 3.75, 1.8, (.9, 3.4), (3, 9, 12))),
    cara("brazo este, la punta (mira al mar)", SE, E3, lambda L: punta(-2.1, 4.2, .95, (.9, 3.9), (2, 4, 9, 11))),
    cara("brazo este, lado sur", CH1, SE, lambda L: punta(L - 4.0, L + .95, 2.1, (L - 3.6, L - .9), (2, 4, 9, 11))),
    cara("rincon de los balcones pequenos (mira al sureste)", CH2, CH1, lambda L: terraza(-.3, L + .3, 1.4, 0, Z, techo=TECHO, puerta=(.6, 2.2)) + [
        {"que": "cuerpo", "x": [1.65, 1.75], "d": [-1.3, 0], "z": [z, round(z + 1.6, 2)], "color": "canto", "nota": "murete que parte el balcon en dos"} for z in Z13]),
    cara("brazo norte, lado este", IN_NE, NE, lambda L: ventanas(1.2, 2.5, Z, 1.0, 1.15) + punta(L - 5.7, L + .64, 1.7, (L - 5.2, L - .9), (1, 5, 8))),
    cara("brazo norte, la punta (mira al norte)", NE, NO, lambda L: punta(-1.7, 3.6, .64, (.9, 3.3), (1, 5, 8))),
    cara("brazo norte, lado oeste (el liso, con dos filas de ventanas)", NO, NC, lambda L:
         ventanas(1.5, 3.2, Z, 1.0, 1.15) + ventanas(4.65, 6.3, Z, 1.0, 1.15) + [pano(L - 2.35, L - .5, z + .05, z + PISO - .1, "lamas", d=.15, sale=.05, nota="tendedero: lamas negras de pie; detras, un hueco oscuro") for z in Z13]),
    cara("rincon de la escalera (mira al noroeste)", NC, OC, lambda L: [pano(.35, L - .35, .3, TECHO, "lamas", sale=.1, nota="celosia negra de lamas de pie, de abajo arriba, sin cortes")]),
    cara("brazo oeste, lado norte", OC, O2, lambda L: ventanas(4.4, 5.5, Z, 1.0, 1.15) + ventanas(7.6, 8.7, Z, 1.0, 1.15)),
    cara("brazo oeste, la punta (mira al oeste)", O2, O1, lambda L: punta(3.6, L + 2.2, 1.0, (4.4, L - .6), (4, 10))),
    cara("brazo oeste, lado sur", O1, IN_SO, lambda L: punta(-1.0, 5.2, 2.2, (.9, 4.8), (4, 10)) + ventanas(7.0, 8.3, Z, 1.0, 1.15)),
    cara("brazo sur, lado oeste", IN_SO, S2, lambda L: [pano(.4, 1.9, .3, TECHO, "lamas", sale=.08), pano(1.9, 2.4, .3, TECHO, "canto", sale=.12), pano(2.4, 3.5, .3, TECHO, "lamas", sale=.08)]),
    cara("brazo este, lado norte", E1, IN_NE, lambda L: [pano(L - 3.5, L - 2.4, .3, TECHO, "lamas", sale=.08), pano(L - 2.4, L - 1.9, .3, TECHO, "canto", sale=.12), pano(L - 1.9, L - .4, .3, TECHO, "lamas", sale=.08)]),
]

terrazas = [{"que": k, "losa": LOSA[k], "borde": BORDE[k], "nota": "el borde abierto, por donde va la barandilla, de una pared a la otra"} for k in LOSA]

escribe({
    "id": "torre_ribera_1", "nombre": "La torre de los cuatro brazos (norte de La Ribera)", "tipo": "torre", "grupo": "torres_ribera", "zona": "lejos", "orden": 1, "seguro": 0.88,
    "sitio": [692.6, -1383.4], "fincas": ["3868101XG9836H"], "sustituye": True,
    "inconfundible": "Una torre de 15 plantas color arena con forma de cruz: cuatro brazos altos y estrechos, cada uno con paredes lisas y una columna de terrazas voladas de canto blanco en la esquina, que de lejos se ve como una escalera de bandejas blancas.",
    "colores": {"pared": "#e2d5c0", "canto": "#efece6", "panza": "#e9dfce", "baranda": "#3a3d3b", "piedra": "#8b8076", "bajo": "#e6e2d9", "lamas": "#2f2b2c", "persiana": "#f1efe9", "recerco": "#eee4d3",
                "marco": "#e9e9e7", "cristal": "#4d565c", "cristalera": "#a9bcc6", "azotea": "#d5d5d1", "caseton": "#ece7dc"},
    "volumenes": [
        {"que": "prisma", "nombre": "planta baja", "poligono": CUERPO, "z": [0, BAJO], "color": "bajo"},
        {"que": "prisma", "nombre": "primera planta, de piedra", "poligono": CUERPO, "z": [BAJO, Z[1]], "color": "piedra", "acabado": "aplacado", "nota": "piedra gris parda en piezas de 60 x 35 cm"},
        {"que": "prisma", "nombre": "los trece pisos", "poligono": CUERPO, "z": [Z[1], TECHO + .6], "color": "pared", "techo": "azotea", "nota": "los ultimos 60 cm son el pretil, con un filo que sale 5 cm"},
        {"que": "prisma", "nombre": "caseton de la escalera y los ascensores", "poligono": CASETON, "z": [TECHO, 44.4], "color": "caseton", "techo": "azotea"}],
    "bloque": {
        "pared": "#e2d5c0", "acabado": "liso", "bandas": None, "piso": PISO,
        "bajo": {"alto": BAJO, "color": "#e6e2d9", "pilotis": False, "nota": "planta baja blanca con locales; encima, una planta entera forrada de piedra gris parda, y desde ahi todo color arena"},
        "terrazas": {"forma": "esquina", "sitios": terrazas, "canto": {"alto": .25, "color": "#efece6"}, "panza": "#e9dfce", "peto": "barandilla", "barandilla": "#3a3d3b", "alto_barandilla": 1.0, "metidas": True, "fondo_dentro": 1.3,
                     "pilar": {"lado": .35, "color": "#e2d5c0", "nota": "uno en cada terraza, a 1 m del pico de la losa"}, "cerradas": .25, "color_cierre": "#e9e9e7", "color_cristal": "#a9bcc6", "toldos": .05, "color_toldo": "#4f9a86",
                     "nota": "una por piso y una encima de otra en la esquina de cada brazo, con forma de L: la esquina del cuerpo va comida 1,3 m y la losa vuela otros 1 a 2 m. Canto blanco de 25 cm y barrotes finos gris oscuro. Encima de la ultima, otra losa igual como visera. Una de cada cuatro esta cerrada con cristales de marco blanco. Es lo que mas se reconoce"},
        "balcones_pequenos": {"losa": RINCON, "canto": .25, "nota": "una quinta columna, en el rincon entre el brazo sur y el este: balcones de 3,5 m con las puntas cortadas, partidos en dos por un murete blanco"},
        "ventanas": {"ancho": 1.65, "alto": 1.15, "alfeizar": 1.0, "marco": "#eee4d3", "marco_ancho": .1, "persiana": "#f1efe9", "nota": "solo en el lado oeste del brazo norte (dos filas), en los dos lados del brazo oeste y en el lado este del brazo norte. Persiana blanca casi siempre bajada"},
        "tendederos": {"ancho": 1.85, "color": "#2f2b2c", "nota": "junto al rincon de la escalera, una calle de lamas negras de pie, un hueco por piso"},
        "celosia_vertical": {"linea": P([NC, OC]), "de": .3, "a": TECHO, "color": "#2f2b2c", "nota": "la escalera: lamas negras de pie de abajo arriba. En los rincones del suroeste y del nordeste hay otras dos tiras iguales con una banda clara en medio"},
        "ciegas": [P([S2, IN_SO]), P([E1, IN_NE])], "toldos": None, "remate": "#e2d5c0", "azotea": "#d5d5d1",
        "caseton": {"poligono": CASETON, "alto": 3.0, "color": "#ece7dc", "techo": "#d5d5d1", "nota": "blanco, con dos antenas finas"}},
    "caras": caras,
    "sueltos": [
        {"que": "antena", "sitio": M(740, 700), "z": [44.4, 47.0], "color": "#6d6f70"},
        {"que": "caseta", "sitio": [675.6, -1391.8], "ancho": 5.5, "fondo": 2.6, "alto": 2.4, "rumbo": 255, "color": "bajo", "nota": "caseta blanca pegada al lado oeste, con una puerta de chapa gris"}],
    "plantas": [
        {"que": "washingtonia", "sitio": [698.8, -1403.6], "alto": 11.5}, {"que": "washingtonia", "sitio": [703.2, -1401.6], "alto": 10.0}, {"que": "washingtonia", "sitio": [707.6, -1396.4], "alto": 9.0},
        {"que": "cactus", "sitio": [705.6, -1398.6], "alto": 5.0, "nota": "un cardon grande de muchos brazos, en el jardin de la esquina"},
        {"que": "pino", "sitio": [712.6, -1371.8], "alto": 17.0, "nota": "pino carrasco grande de tronco gris, delante del brazo este"},
        {"que": "seto", "linea": [[699.6, -1406.4], [715.6, -1380.6]], "alto": 1.0}],
    "suelo": [], "carteles": [],
    "vistas": [
        {"desde": [746.8, -1438.4], "rumbo": 316.5, "cabeceo": -14, "campo": 75, "ojo": 2.35, "se_ve": "la torre entera desde la calle que baja al paseo: tres columnas de bandejas blancas y, a la izquierda, asoma la cuarta"},
        {"desde": [641.2, -1436.1], "rumbo": 41.8, "cabeceo": -14, "campo": 75, "ojo": 2.35, "se_ve": "el brazo oeste de frente con sus terrazas en la esquina y, a la derecha, las tiras de lamas negras"},
        {"desde": [658.2, -1384.3], "rumbo": 87.8, "cabeceo": -24, "campo": 75, "ojo": 2.35, "se_ve": "el lado sin terrazas: dos filas de ventanas, el tendedero y la escalera de lamas negras"}],
    "fotos": [{"ruta": "miradas/bajado/catastro_foto/3868101XG9836H.jpg", "de": "Catastro, 2014", "sirve_para": "la forma, desde el nordeste. Ojo: entonces era amarilla con los cantos verdes; hoy es color arena con los cantos blancos"}],
    "nota": "Repintada hace poco: en 2014 era amarilla (#f0d68a) con cantos, pretil y banda verdes (#5b8a5a). En las vistas de calle mas nuevas ya es color arena, con una fachada aun en obras.",
    "sin_dato": ["si el filo de arriba de las viseras quedo blanco o amarillo al acabar la obra (puesto blanco)", "el portal"]
})
