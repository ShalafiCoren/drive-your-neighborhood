# -*- coding: utf-8 -*-
"""Torre 2 de La Ribera: el bloque largo de terrazas corridas. Son dos portales pegados (fincas 3666902 y 3666903) que se ven como un solo edificio."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from torre_ribera_piezas import escribe, largo, pano, pisos, recorta, ventanas

BAJO, PISO, TECHO = 3.3, 2.79, 45.15
Z = pisos(BAJO, PISO, 15)
FONDO = 3.0                                                        # lo que entra la terraza, de la barandilla al cristal
F_S = ([519.87, -1580.04], [531.05, -1561.42])                     # frente de las terrazas, mitad sur (de izquierda a derecha desde fuera)
F_N = ([529.31, -1560.36], [540.61, -1541.30])                     # mitad norte: va 2 m mas atras
U, N = (.5148, .8573), (.8573, -.5148)
atras = lambda q, m: [round(q[0] - N[0] * m, 2), round(q[1] - N[1] * m, 2)]
S_CUERPO = [atras(F_S[0], FONDO), atras(F_S[1], FONDO), [521.84, -1555.78], [515.77, -1565.95], [512.81, -1564.03], [510.82, -1567.5], [513.56, -1569.51], [510.53, -1574.55]]
N_CUERPO = [atras(F_N[0], FONDO), atras(F_N[1], FONDO), [531.96, -1535.99], [529.13, -1540.25], [526.21, -1538.57], [523.81, -1542.64], [526.68, -1544.15], [520.25, -1554.8]]


def cara(nombre, a, b, piezas, **mas):
    L = largo(a, b)
    return dict({"nombre": nombre, "linea": [a, b], "piezas": recorta(piezas(L), L)}, **mas)


CERRADAS = {0: {(3, 1), (4, 0), (4, 1), (6, 2), (7, 1), (9, 1), (10, 1), (11, 1), (12, 1), (13, 0), (13, 1), (13, 2)}, 1: {(1, 2), (2, 0), (2, 1), (5, 1), (6, 1), (7, 0), (8, 1), (10, 0), (12, 1), (13, 1), (13, 2)}}
TOLDOS = {0: {(1, 2): "toldo_amarillo", (3, 0): "toldo", (7, 2): "toldo", (8, 0): "toldo_marron"}, 1: {(0, 0): "toldo", (3, 0): "toldo", (8, 0): "toldo", (9, 1): "toldo_amarillo"}}


def terrazas(mitad):
    def f(L):
        w = L / 3
        o = [pano(0, L, 0, BAJO - .25, "bajo", d=.9, sale=0)]
        for i in range(3):
            o += [{"que": "hueco", "tipo": "ventana", "x": [round(i * w + 1.0, 2), round(i * w + 3.6, 2)], "d": .9, "z": [.9, 2.6], "color": "cristal", "marco": "marco", "marco_ancho": .08},
                  {"que": "hueco", "tipo": "puerta", "x": [round(i * w + 4.6, 2), round(i * w + 6.0, 2)], "d": .9, "z": [.1, 2.6], "color": "persiana", "marco": "marco"}]
        for k, z in enumerate(Z):
            o.append({"que": "cuerpo", "x": [0, round(L, 2)], "d": [0, FONDO], "z": [round(z - .25, 2), z], "color": "panza"})
            for i in range(3):
                x0, x1 = round(i * w, 2), round((i + 1) * w, 2)
                o += [{"que": "hueco", "tipo": "puerta", "x": [round(x0 + 1.0, 2), round(x0 + 3.4, 2)], "d": FONDO, "z": [round(z + .05, 2), round(z + 2.2, 2)], "color": "cristal", "marco": "marco"},
                      {"que": "hueco", "tipo": "puerta", "x": [round(x0 + 4.4, 2), round(x0 + 6.2, 2)], "d": FONDO, "z": [round(z + .05, 2), round(z + 2.2, 2)], "color": "persiana", "marco": "marco"}]
                if (k, i) in CERRADAS[mitad]:
                    o.append({"que": "hueco", "tipo": "cristalera", "x": [round(x0 + .1, 2), round(x1 - .1, 2)], "d": .2, "z": [round(z + .7, 2), round(z + 2.5, 2)], "color": "cristalera", "marco": "marco", "marco_ancho": .07, "hojas": 8})
                if (k, i) in TOLDOS[mitad]:
                    o.append({"que": "toldo", "x": [round(x0 + .2, 2), round(x1 - .2, 2)], "d": .05, "z": [round(z + 1.75, 2), round(z + 2.5, 2)], "color": TOLDOS[mitad][(k, i)]})
                if i:
                    o.append({"que": "cuerpo", "x": [round(x0 - .06, 2), round(x0 + .06, 2)], "d": [.15, FONDO], "z": [z, round(z + 2.54, 2)], "color": "separador"})
            o.append({"que": "cuerpo", "x": [0, round(L, 2)], "d": [0, .14], "z": [round(z - .25, 2), round(z + .7, 2)], "color": "pared"})
            o.append({"que": "barandilla", "x": [0, round(L, 2)], "d": .07, "z": [round(z + .7, 2), round(z + 1.15, 2)], "color": "baranda", "dibujo": "horizontal", "nota": "tres tubos tumbados"})
        o.append({"que": "cuerpo", "x": [0, round(L, 2)], "d": [0, FONDO], "z": [TECHO - .25, TECHO + .7], "color": "pared"})
        o.append({"que": "barandilla", "x": [0, round(L, 2)], "d": .1, "z": [TECHO + .7, TECHO + 1.3], "color": "baranda", "dibujo": "horizontal"})
        return o
    return f


def costado(L, izq):
    """Los dos costados son iguales y en espejo: junto al borde de la terraza, la pared lisa; una fila de ventanucos en una calle mas clara; una fila de ventanas grandes. `izq`: el mar queda a la izquierda."""
    m = lambda a, b: (a, b) if izq else (L - b, L - a)
    o = [pano(*m(6.55, 7.35), BAJO, TECHO, "calle", sale=0)]
    o += ventanas(*m(6.62, 7.28), Z, .95, .95, color="cristal", marco="marco", ancho_marco=.06)
    o += ventanas(*m(8.5, 10.35), Z, .75, 1.4)
    for z in Z:
        o += [{"que": "cuerpo", "x": [round(v, 2) for v in m(-.05, FONDO)], "d": [-.02, .12], "z": [round(z - .25, 2), round(z + .7, 2)], "color": "pared"},
              {"que": "barandilla", "x": [round(v, 2) for v in m(-.05, FONDO)], "d": .05, "z": [round(z + .7, 2), round(z + 1.15, 2)], "color": "baranda", "dibujo": "horizontal"}]
    return o


def trasera(L):
    o = [pano(0, 7.7, 0, BAJO, "bajo", sale=0)]
    for z in Z:
        o += [pano(0, 7.7, z + .95, z + 2.54, "ladrillo", d=.12, sale=0), pano(0, 7.7, z - .25, z + .95, "crema", sale=.1)]
        for a, b in ((.3, 2.3), (3.4, 5.4), (6.4, 7.2)):
            o.append({"que": "hueco", "tipo": "ventana", "x": [a, b], "d": .1, "z": [round(z + .95, 2), round(z + 2.4, 2)], "color": "persiana", "marco": "marco"})
        o.append({"que": "hueco", "tipo": "ventana", "x": [9.4, min(11.0, round(L - .3, 2))], "d": 0, "z": [round(z + 1.9, 2), round(z + 2.6, 2)], "color": "cristal", "marco": "marco"})
    o.append(pano(7.9, 9.0, .3, TECHO, "celosia", sale=.08, nota="celosia parda de piezas pequenas, de abajo arriba, sin cortes"))
    return o


caras = [
    cara("terrazas, mitad sur (mira al mar)", *F_S, terrazas(0)),
    cara("terrazas, mitad norte (mira al mar), 2 m mas atras", *F_N, terrazas(1)),
    cara("costado sur", [510.53, -1574.55], F_S[0], lambda L: costado(L, False)),
    cara("costado norte", F_N[1], [531.96, -1535.99], lambda L: costado(L, True)),
    cara("trasera, mitad sur (mira a tierra)", [521.84, -1555.78], [515.77, -1565.95], trasera),
    cara("trasera, mitad norte (mira a tierra)", [526.68, -1544.15], [520.25, -1554.8], trasera),
    cara("trasera, el cuerpo que sale (mitad sur; en la norte hay otro igual)", [512.81, -1564.03], [510.82, -1567.5], lambda L: [q for z in Z for q in (pano(.3, L - .3, z + .95, z + 2.54, "ladrillo", d=.1, sale=0), pano(.3, L - .3, z - .25, z + .95, "verde", sale=.05),
         {"que": "hueco", "tipo": "ventana", "x": [1.1, round(L - 1.1, 2)], "d": .08, "z": [round(z + .95, 2), round(z + 2.4, 2)], "color": "persiana", "marco": "marco"})]),
]

escribe({
    "id": "torre_ribera_2", "nombre": "El bloque largo de las bandas crema", "tipo": "torre", "grupo": "torres_ribera", "zona": "lejos", "orden": 1, "seguro": 0.87,
    "sitio": [525.6, -1558.0], "fincas": ["3666903XG9836F", "3666902XG9836F"], "sustituye": True,
    "inconfundible": "Una pared crema enorme de 16 plantas y 44 metros de largo: por el lado del mar son todo bandas tumbadas, una terraza corrida encima de otra, partida en dos por un escalon de arriba abajo; por los costados, lisa y estrecha, con una sola fila de ventanas.",
    "colores": {"pared": "#eedcb8", "crema": "#e8d8b4", "salmon": "#ebcca6", "verde": "#b9c1aa", "calle": "#e9deb0", "panza": "#efe6d0", "bajo": "#f0ede6", "separador": "#f1efe9", "baranda": "#7d8488", "ladrillo": "#9a7f68", "celosia": "#7c6954",
                "persiana": "#f1efe9", "marco": "#eceae5", "recerco": "#a9977c", "cristal": "#56606a", "cristalera": "#c3ccd0", "toldo": "#eda83f", "toldo_amarillo": "#dfd486", "toldo_marron": "#8e5a34", "azotea": "#a9564b"},
    "volumenes": [
        {"que": "prisma", "nombre": "mitad sur", "poligono": S_CUERPO, "z": [0, TECHO], "color": "pared", "techo": "azotea"},
        {"que": "prisma", "nombre": "mitad norte", "poligono": N_CUERPO, "z": [0, TECHO], "color": "pared", "techo": "azotea"},
        {"que": "prisma", "nombre": "pretil sur", "poligono": S_CUERPO, "z": [TECHO, TECHO + .7], "color": "pared", "techo": "azotea"},
        {"que": "prisma", "nombre": "pretil norte", "poligono": N_CUERPO, "z": [TECHO, TECHO + .7], "color": "pared", "techo": "azotea"},
        {"que": "prisma", "nombre": "caseta blanca de la azotea", "poligono": [[514.2, -1575.6], [517.6, -1577.6], [519.2, -1574.9], [515.8, -1572.9]], "z": [TECHO, TECHO + 2.6], "color": "bajo"}],
    "bloque": {
        "pared": "#eedcb8", "acabado": "liso", "piso": PISO,
        "bandas": {"alto": .95, "color": "#eedcb8", "nota": "el frente de cada terraza es una banda lisa de casi un metro (losa y peto juntos), de lado a lado; encima, tres tubos grises tumbados de 45 cm; el resto del piso es sombra. Vistas de lejos son 16 rayas crema"},
        "bajo": {"alto": BAJO, "color": "#f0ede6", "pilotis": False, "nota": "planta baja blanca, metida un metro, con ventanas y pilares blancos; por delante la tapa un seto alto"},
        "terrazas": {"forma": "corrida", "sitios": [{"que": "mitad sur", "linea": list(F_S), "fondo": FONDO}, {"que": "mitad norte", "linea": list(F_N), "fondo": FONDO}], "por_piso": 3, "separador": "#f1efe9", "peto": "#eedcb8", "alto_peto": .7, "barandilla": "#7d8488", "alto_barandilla": .45,
                     "metidas": True, "panza": "#efe6d0", "cerradas": .35, "color_cierre": "#eceae5", "color_cristal": "#c3ccd0", "toldos": .12, "color_toldo": "#eda83f",
                     "nota": "tres terrazas por piso en cada mitad, separadas por un murete blanco. La linea es el borde de la barandilla; el cristal va 3 m por detras. Una de cada tres esta cerrada con ventanas correderas blancas y hay unos pocos toldos naranjas y amarillos: rompen las rayas y hacen que parezca de verdad"},
        "ventanas": {"ancho": 1.85, "alto": 1.4, "alfeizar": .75, "persiana": "#f1efe9", "nota": "en los costados, una fila de ventanas grandes con la persiana blanca bajada y, al lado, una calle algo mas amarilla con ventanucos de 65 cm"},
        "trasera": {"nota": "por detras (mira a tierra) tambien va a rayas: banda crema de 1,2 m y, entre banda y banda, ventanas con persiana blanca y trozos de ladrillo pardo. Dos celosias pardas estrechas suben de abajo arriba. Hay cuerpos que salen dos metros, unos color salmon (#ebcca6) y otros con el peto verde palido (#b9c1aa)"},
        "toldos": None, "remate": "#eedcb8", "azotea": "#a9564b",
        "caseton": {"poligono": [[514.2, -1575.6], [517.6, -1577.6], [519.2, -1574.9], [515.8, -1572.9]], "alto": 2.6, "color": "#f0ede6"},
        "nota_remate": "arriba, una barandilla gris fina de lado a lado y grupos de antenas de telefono blancas en las dos esquinas del sur y en el centro"},
    "caras": caras,
    "sueltos": [
        {"que": "antenas", "sitio": [518.4, -1578.6], "z": [TECHO + .7, TECHO + 3.6], "color": "#e4e4e2", "nota": "grupo de antenas de telefono blancas con dos platos redondos"},
        {"que": "antenas", "sitio": [512.2, -1573.2], "z": [TECHO + .7, TECHO + 3.4], "color": "#e4e4e2"},
        {"que": "antenas", "sitio": [527.6, -1563.4], "z": [TECHO + .7, TECHO + 3.2], "color": "#e4e4e2"}],
    "plantas": [
        {"que": "seto", "linea": [[535.6, -1592.4], [552.4, -1564.6]], "alto": 2.0, "nota": "ficus o cipres recortado a escuadra, verde oscuro, a lo largo de la calle"},
        {"que": "arbol", "sitio": [532.5, -1577.6], "alto": 5.5, "copa": 7.0, "nota": "ficus recortado como un cojin, verde oscuro"}, {"que": "arbol", "sitio": [524.6, -1580.2], "alto": 5.0, "copa": 6.0, "nota": "igual"},
        {"que": "cesped", "poligono": [[531.05, -1561.42], [519.87, -1580.04], [535.5, -1592.0], [552.4, -1564.4], [540.9, -1541.5], [529.8, -1560.6]]}],
    "suelo": [], "carteles": [],
    "vistas": [
        {"desde": [541.9, -1593.8], "rumbo": 315, "cabeceo": -20, "campo": 75, "ojo": 2.35, "se_ve": "las bandas crema desde abajo, con el seto delante y el escalon entre las dos mitades"},
        {"desde": [554.4, -1516.0], "rumbo": 212.5, "cabeceo": -14, "campo": 75, "ojo": 2.35, "se_ve": "el costado norte, liso, por encima de unas cocheras blancas; a la izquierda, la torre de ladrillo"},
        {"desde": [490.6, -1579.5], "rumbo": 70.5, "cabeceo": -24, "campo": 75, "ojo": 2.35, "se_ve": "el costado sur y la trasera, con las terrazas asomando de perfil a la derecha"}],
    "fotos": [{"ruta": "miradas/bajado/catastro_foto/3666903XG9836F.jpg", "de": "Catastro, 2014", "sirve_para": "el edificio entero desde el sureste: es la foto que hay que clavar"}],
    "sin_dato": ["las ventanas de la planta baja, una a una (las tapa el seto)", "que terrazas estan cerradas hoy: el reparto es de una vista de calle, por encima"]
})
