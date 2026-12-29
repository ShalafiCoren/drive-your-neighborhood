# -*- coding: utf-8 -*-
"""Escribe datos/sitios/centro_comercial.json. Planta del Catastro y la aerea de 2025, alturas del laser de 2016, letreros de tres vistas de calle, la foto libre de 2023 y la del Catastro."""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import json
import math


def en(a, b, s, fuera=0.0):
    l = math.dist(a, b)
    u = ((b[0] - a[0]) / l, (b[1] - a[1]) / l)
    return [round(a[0] + u[0] * s + u[1] * fuera, 2), round(a[1] + u[1] * s - u[0] * fuera, 2)]


C = {"tabla": "#a5644a", "tabla_oscura": "#7c4a3a", "pilar": "#c07f3c", "crema": "#dcc79a", "alero": "#b9bdbf", "techo": "#8f8e86", "techo_gris": "#6b7a86", "gris_cine": "#59636b", "cristal": "#1c3a5c", "marco": "#c3c8cc",
     "muro": "#d5d6d6", "amarillo": "#e3a52c", "azul": "#2767b0", "azul_claro": "#8fb0c4", "arena": "#d8c49c", "blanco": "#f1efe9", "losa": "#d98f69", "acero": "#c7ccd0", "chapa": "#8a8c8b", "asfalto": "#74757a", "cipres": "#3f4d38"}

# el borde de la avenida, de noreste a suroeste: tres rectas
A, B, D, F = [-474.91, 197.31], [-564.25, 131.11], [-609.03, 89.82], [-632.66, 69.67]
M0, M1 = [-444.84, 192.05], [-620.98, 46.95]                   # el muro largo que lo parte en dos
W, N, E, S = [-607.5, 41.0], [-577.0, 64.6], [-546.7, 29.0], [-575.5, 3.6]   # los cines
L1 = math.dist(A, B)
muro = lambda s, f=0.0: en(M0, M1, s, f)


def cartel(x0, x1, z0, z1, texto, nota, color="blanco"):
    return [{"que": "cartel", "x": [x0, x1], "z": [z0, z1], "d": [-0.2, 0], "color": color, "texto": texto, "nota": nota}]


larga = [
    {"que": "cuerpo", "x": [2.0, 22.0], "z": [0, 12.2], "d": [0, 0.4], "color": "tabla", "nota": "tablas anchas tendidas (30 cm), de color teja, con sombra en cada junta; el metro y medio de abajo, más oscuro"},
    {"que": "cuerpo", "x": [27.0, 86.0], "z": [0, 13.6], "d": [0, 0.4], "color": "tabla"},
    {"que": "cuerpo", "x": [86.0, L1], "z": [3.9, 13.6], "d": [0, 0.4], "color": "crema", "nota": "placas lisas crema de 1,5 x 3 m"},
    {"que": "cuerpo", "x": [86.0, L1], "z": [0, 3.9], "d": [0, 0.4], "color": "tabla"},
    {"que": "cuerpo", "x": [22.0, 27.0], "z": [0, 12.0], "d": [6.0, 6.4], "color": "tabla_oscura", "nota": "patio metido 6 m, con palmeras dentro; encima el alero sigue, en celosía"}]
larga += [{"que": "cuerpo", "x": [x, x + 0.7], "z": [0, 12.6], "d": [-0.35, 0], "color": "pilar", "nota": "pilar de madera anaranjada"} for x in (2.0, 11.8, 21.3, 27.0, 40.5, 53.9, 65.8, 77.0, 86.0, 94.2, 102.0, 110.4)]
larga += [{"que": "moldura", "x": [0, L1], "z": [12.9, 14.2], "d": [-1.6, 0.4], "color": "alero", "nota": "alero de chapa gris clara, de canto redondo como el ala de un avión, corrido de punta a punta"}]
larga += cartel(17.5, 21.0, 6.5, 10.5, "M", "panel verde oscuro con la M amarilla", "#2f5a45")
larga += cartel(36.0, 51.5, 6.0, 10.9, "Carrefour", "blanco: la palabra en azul y, a la derecha, el dibujo de dos flechas, roja a la izquierda y azul a la derecha")
larga += cartel(56.7, 60.4, 6.1, 10.6, "Sprinter", "blanco con la palabra en negro")
larga += cartel(64.6, 68.3, 6.1, 10.6, "", "blanco con una hoja negra de línea dentro de un círculo")
larga += cartel(72.8, 76.1, 6.1, 10.6, "SPRINGFIELD", "blanco con la palabra pequeña en negro")
larga += cartel(80.5, 83.9, 6.1, 10.6, "", "blanco; no se lee")
larga += cartel(96.7, 100.2, 6.1, 10.4, "BOWLING", "blanco con una bola azul marino y la palabra")
larga += cartel(104.6, 108.0, 6.1, 10.4, "BURGER KING", "blanco con el dibujo de la marca: dos medias lunas naranjas y las letras rojas en medio")

caras = [
    {"nombre": "fachada larga, a la avenida", "linea": [A, B], "piezas": larga},
    {"nombre": "terraza de los restaurantes", "linea": [B, D], "piezas": [
        {"que": "cuerpo", "x": [0, 60.9], "z": [0, 3.9], "d": [0, 0.4], "color": "tabla"},
        {"que": "cuerpo", "x": [0, 60.9], "z": [3.9, 6.0], "d": [-0.2, 0.3], "color": "crema"},
        {"que": "barandilla", "x": [0, 60.9], "z": [6.0, 7.0], "d": 0, "color": "marco", "nota": "baranda de cristal"},
        {"que": "hueco", "tipo": "ventana", "x": [0.2, 60.7], "z": [6.1, 12.0], "marco": "marco", "cristal": "cristal", "d": 5.0, "nota": "ventanal azul oscuro de punta a punta, 5 m metido: delante, la terraza de arriba"},
        {"que": "moldura", "x": [0, 60.9], "z": [12.6, 13.6], "d": [-1.6, 6.0], "color": "alero", "nota": "el mismo techo, aquí de vigas a la vista, sobre pies de acero blanco que se abren arriba en cuatro brazos, uno cada 8 m"},
        {"que": "rotulo", "texto": "POPEYES", "x": [0.5, 5.0], "z": [7.4, 8.6], "d": -0.1, "color": "blanco"}]},
    {"nombre": "punta del suroeste, junto a la avenida", "linea": [D, F], "piezas": [
        {"que": "cuerpo", "x": [0, 31.0], "z": [0, 3.9], "d": [0, 0.4], "color": "tabla"},
        {"que": "hueco", "tipo": "ventana", "x": [0.2, 30.8], "z": [4.0, 11.5], "marco": "marco", "cristal": "cristal", "d": 0.1},
        {"que": "moldura", "x": [0, 31.0], "z": [12.0, 13.0], "d": [-2.0, 0.4], "color": "alero"}]},
    {"nombre": "entrada del noreste", "linea": [[-449.35, 188.42], [-469.47, 204.24]], "piezas": [
        {"que": "cuerpo", "x": [0, 15.5], "z": [0, 1.5], "d": [0, 0.3], "color": "azul"},
        {"que": "cuerpo", "x": [0, 15.5], "z": [1.5, 4.4], "d": [0, 0.3], "color": "arena", "nota": "el borde de arriba es una ola blanca pintada"},
        {"que": "cuerpo", "x": [0, 15.5], "z": [4.4, 11.8], "d": [0, 0.3], "color": "azul_claro", "nota": "placas en dos tonos de azul gris"},
        {"que": "cartel", "x": [1.5, 14.5], "z": [5.0, 10.4], "d": [-0.15, 0], "color": "#b5442e", "nota": "lona de publicidad en tres franjas: mostaza, granate y verde; cambia con el tiempo. Cinco focos encima"},
        {"que": "rotulo", "texto": "Dos Mares", "x": [4.5, 13.0], "z": [2.9, 4.1], "d": -0.15, "color": "azul"},
        {"que": "hueco", "tipo": "ventana", "x": [15.6, 25.5], "z": [0.1, 10.9], "marco": "marco", "cristal": "cristal", "d": 0, "nota": "el cubo de cristal; abajo, en medio, las puertas automaticas de 2,5 m"},
        {"que": "moldura", "x": [15.6, 27.0], "z": [3.1, 3.5], "d": [-1.8, 0], "color": "alero", "nota": "marquesina recta sobre las puertas de cristal"}]},
    {"nombre": "cines, al suroeste", "linea": [W, S], "piezas": [
        {"que": "cuerpo", "x": [0, 49.2], "z": [0, 18.0], "d": [0, 0.3], "color": "gris_cine", "nota": "chapa lisa gris oscuro azulado con una junta de pie cada 6,3 m; sin una sola ventana"},
        {"que": "rotulo", "texto": "Dos Mares", "x": [28.6, 46.2], "z": [13.6, 16.8], "d": -0.2, "color": "blanco"},
        {"que": "rotulo", "texto": "CENTRO COMERCIAL", "x": [28.7, 46.0], "z": [11.9, 13.0], "d": -0.2, "color": "blanco"}]}]

f = {
 "id": "centro_comercial", "nombre": "El centro comercial", "tipo": "centro comercial", "zona": "cerca", "orden": 1, "seguro": 0.8, "sitio": [-528.0, 104.0],
 "fincas": ["2583001XG9828D"], "sustituye": True,
 "inconfundible": "Una nave larguísima en curva, de tablas color teja con pilares anaranjados, bajo un alero gris redondo como el ala de un avión; en la fachada, carteles blancos cuadrados (el de Carrefour el más grande) y, asomando por detrás, las letras blancas «Dos Mares» de pie sobre un muro.",
 "nota": "Mide 220 m de punta a punta. Desde la avenida se ve entre cipreses altos y palmeras. z = 0 es el asfalto del aparcamiento.",
 "colores": C,
 "volumenes": [
  {"que": "prisma", "nombre": "la nave larga", "poligono": [A, B, D, F, [-629.94, 62.68], M1, M0, [-449.35, 188.42], [-461.53, 198.0], [-466.97, 191.07]], "z": [0, 12.0], "color": "tabla", "techo": "techo"},
  {"que": "prisma", "nombre": "el cubo de cristal de la entrada", "poligono": [[-461.53, 198.0], [-469.47, 204.24], A, [-466.97, 191.07]], "z": [0, 11.0], "color": "cristal", "techo": "alero", "nota": "cristal azul oscuro, con junta blanca tendida cada 1,5 m, en la esquina de la entrada"},
  {"que": "prisma", "nombre": "el techo que vuela", "poligono": [[-455.8, 205.4], [-474.2, 191.0], [-498.2, 178.8], [-539.6, 153.6], [-564.6, 132.6], [-611.0, 91.2], [-635.8, 57.9], [-621.0, 47.5], [-452.0, 186.8]], "z": [12.4, 13.9], "color": "alero", "techo": "techo",
   "nota": "acaba en punta por los dos lados: al noreste la punta vuela 12 m sobre la plaza de la entrada. Es más alto en medio (14,3 m) que en las puntas (12) y baja hacia el muro, donde queda a 10,5; ahí va una tira de cristal azul de 2 m a todo lo largo"},
  {"que": "prisma", "nombre": "el muro largo", "poligono": [muro(-33.0, 0.6), muro(228.2, 0.6), muro(228.2, -0.6), muro(-33.0, -0.6)], "z": [0, 13.4], "color": "muro", "nota": "de placas blancas y grises. Sale 33 m al aparcamiento por el noreste, con dos huecos de paso de 6 x 5,5 m (a 4 y a 18 m del edificio), con el canto de dentro anaranjado. Por el suroeste acaba en un canto amarillo mostaza, y sigue un marco amarillo de 6 m de alto y 13 de largo"},
  {"que": "prisma", "nombre": "los cines", "poligono": [W, N, E, S], "z": [0, 18.0], "color": "gris_cine", "techo": "techo_gris", "nota": "lo más alto de todo: 17 m junto al muro y 18,7 en la otra punta"},
  {"que": "prisma", "nombre": "el hipermercado, norte", "poligono": [[-510.35, 136.58], M0, [-424.26, 166.47], [-433.59, 158.84], [-429.64, 154.01], [-470.22, 120.16], [-477.05, 114.46], [-484.17, 122.84], [-493.12, 115.52]], "z": [0, 11.6], "color": "muro", "techo": "techo"},
  {"que": "prisma", "nombre": "el hipermercado, sur", "poligono": [[-510.35, 136.58], [-493.12, 115.52], [-484.17, 122.84], [-477.05, 114.46], [-470.22, 120.16], [-456.95, 104.26], [-463.64, 98.68], [-457.38, 91.18], [-462.4, 86.99], [-522.35, 38.66], [-519.47, 35.09], [-548.31, 11.91], [-546.7, 29.0], [-577.0, 64.6], [-593.82, 68.31]], "z": [0, 8.0], "color": "muro", "techo": "techo"},
  {"que": "cilindro", "nombre": "depósito de agua", "centro": [-427.0, 138.0], "radio": 5.0, "z": [0, 6.0], "color": "blanco", "nota": "por detrás; la altura es a ojo"}],
 "caras": caras,
 "sueltos": [
  {"que": "poste del tótem", "sitio": [-443.2, 284.1], "alto": 11.0, "ancho": 0.9, "color": "blanco", "nota": "al otro lado del aparcamiento, cerca de la avenida y de las hamburgueserías"},
  {"que": "tótem de la nacional", "sitio": [-443.2, 284.1], "z": [11.0, 14.6], "ancho": 14.5, "fondo": 1.2, "rumbo": 46, "color": "blanco", "nota": "panel muy apaisado, blanco, con «Carrefour» en azul y las dos flechas a la derecha. Medido desde la rotonda del norte, a 370 m, y en la aérea; las alturas pueden fallar un metro"},
  {"que": "letras de pie sobre el muro", "de": muro(173.6), "a": muro(218.0), "z": [13.6, 17.4], "color": "blanco", "texto": "Dos Mares CENTRO COMERCIAL", "nota": "sueltas, blancas, con remates. Se leen desde la avenida. «Dos Mares» de 3,4 m y 21 m de largo; detrás, más bajo, «CENTRO COMERCIAL»"},
  {"que": "marco amarillo", "sitio": muro(234.7), "z": [0, 6.0], "ancho": 13.0, "fondo": 1.0, "rumbo": 230.5 - 90, "color": "amarillo", "nota": "un pórtico abierto: solo el marco, de 1 m de grueso"},
  {"que": "marquesina de coches", "sitios": [[-515, 206], [-497, 213], [-539, 190], [-526, 206], [-566, 172], [-588, 172], [-606, 152], [-590, 134], [-614, 130], [-634, 114], [-650, 108]], "ancho": 13.0, "fondo": 9.0, "alto": 2.9, "color": "chapa", "nota": "techo de chapa ondulado como una ola, sobre pies de acero gris curvados. Debajo, plazas en batería. Las filas van de noroeste a sureste, alternando con filas de árboles"},
  {"que": "farola del aparcamiento", "cada": 25, "alto": 9.0, "color": "acero", "nota": "poste gris con una o dos luminarias planas"},
  {"que": "poste de plaza", "alto": 3.2, "color": "amarillo", "nota": "pilar cuadrado blanco y amarillo (en otras zonas, blanco y rojo) con la letra de la zona arriba; uno en la cabeza de cada fila"},
  {"que": "guardarraíl", "linea": [[-480.0, 292.0], [-528.0, 252.5], [-561.0, 225.0], [-597.0, 196.0]], "alto": 0.75, "color": "acero", "nota": "entre la avenida y el aparcamiento; se corta en los pasos de peatones"}],
 "plantas": [
  {"que": "ciprés", "linea": [[-490.0, 280.0], [-600.0, 189.0]], "cada": 6, "alto": 9.5, "nota": "altos y estrechos, en grupos de dos o tres con huecos entre medias; entre ellos, algún olivo y matas de lavanda. Tapan media fachada desde la avenida"},
  {"que": "palmera washingtonia", "sitios": [[-480.5, 197.0], [-482.0, 195.8], [-483.8, 194.6]], "alto": 11.0, "nota": "tres juntas y altas en la esquina de la entrada, con el tronco fino"},
  {"que": "palmera washingtonia", "linea": [[-470.0, 215.0], [-640.0, 79.0]], "cada": 14, "alto": 8.5, "nota": "una fila por la acera del aparcamiento, delante de la fachada, y otras sueltas entre los coches"},
  {"que": "árbol en bola", "nota": "ficus de copa recortada y redonda, 4,5 m, tronco claro, en filas entre los coches"}],
 "suelo": [
  {"que": "plaza de la entrada", "poligono": [[-464.4, 214.7], [-450.1, 197.7], [-456.4, 190.5], [-469.5, 204.2], [-474.9, 197.3], [-491.5, 185.0], [-496.0, 190.5]], "color": "losa", "nota": "baldosa grande de barro anaranjada, que sigue como acera de 6 m por toda la fachada; en el borde, pilones de acero de 90 cm cada 3 m y jardineras de madera con naranjos"},
  {"que": "aparcamiento", "nota": "asfalto gris con rayas blancas; delante de la fachada, un carril con pasos de peatones azules y blancos de adoquín"}],
 "carteles": [
  {"texto": "Dos Mares", "que": "letra blanca con remates, de libro; en la entrada, la misma en azul", "donde": "de pie sobre el muro largo, en lo alto de los cines y en la entrada del noreste"},
  {"texto": "Carrefour", "que": "azul sobre blanco, con las dos flechas roja y azul a la derecha", "medida": [15.5, 4.9], "donde": "fachada larga, a 36 m de la entrada"},
  {"texto": "Sprinter · Springfield · Bowling · Burger King · M", "que": "carteles casi cuadrados, blancos, de 3,5 x 4,4 m, a la misma altura", "donde": "fachada larga"}],
 "vistas": [
  {"desde": [-601.3, 200.6], "rumbo": 142.6, "cabeceo": -4, "campo": 75, "ojo": 2.35, "se_ve": "desde la avenida: cipreses en primer plano, la fachada crema con dos carteles, la terraza de cristal bajo el techo gris y «Dos Mares» encima"},
  {"desde": [-544.9, 248.2], "rumbo": 171, "cabeceo": -3, "campo": 75, "ojo": 2.35, "se_ve": "la fachada de tablas con el cartel de Carrefour y los blancos en fila, entre cipreses y palmeras"},
  {"desde": [-470.8, 214.7], "rumbo": 206.5, "cabeceo": -2, "campo": 75, "ojo": 2.35, "se_ve": "la esquina de la entrada: el cubo de cristal, las tres palmeras y la fachada larga en curva"}],
 "fotos": [
  {"ruta": "miradas/bajado/commons/fotos/Dos Mares Shopping.jpg", "de": "Wikimedia Commons, CC0, julio de 2023", "sirve_para": "la entrada del noreste: la pared pintada, el cubo de cristal, el techo en punta y la fachada de tablas"},
  {"ruta": "miradas/bajado/catastro_foto/2583001XG9828D.jpg", "de": "Catastro, hacia 2014", "sirve_para": "la punta del suroeste: los cines grises con el rótulo, el canto amarillo del muro y las letras de pie. Los dos anuncios de la calle no se copian"}],
 "sin_dato": ["cómo es de cerca el tótem de la nacional: solo se ha visto a 370 m", "toda la parte de atrás (sureste): muelles de carga, con una marquesina rojiza", "el sitio exacto de cada marquesina de coches: hay unas veinte", "si el cartel de la quinta tienda dice algo"]
}
json.dump(f, open(_RAIZ + "/datos/sitios/centro_comercial.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
