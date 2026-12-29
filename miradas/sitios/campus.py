import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
# -*- coding: utf-8 -*-
import json
R = _RAIZ
C = {"pared": "#e6d8cd", "gris_azul": "#9a9cad", "lavanda": "#b6b7cd", "chapa": "#aab6ae", "vidrio": "#6f7f84", "perfil": "#e9ebea", "cupula": "#c9cdcb", "rojo": "#c8392f", "rojo_panel": "#a63a35", "ocre": "#d9a64a",
     "azul_claro": "#a9bdd6", "azul_oscuro": "#3a4a78", "cristal": "#5b7086", "marco": "#eceeed", "letra_gris": "#4d5552", "blanco": "#f0f0ee", "hormigon": "#c4ab95", "valla": "#eceeed", "marron": "#6b4038", "acera_rosa": "#d79a90",
     "carril_bici": "#8c4a45", "marquesina": "#6f6154"}


def tiras(x0, x1, z, paso, ancho, colores, color="cristal"):
    """Una fila de ventanas apaisadas con un cuadro de color entre cada dos."""
    p, x, i = [], x0, 0
    while x + ancho <= x1 + .05:
        p.append({"que": "hueco", "tipo": "ventana", "x": [round(x, 2), round(x + ancho, 2)], "d": 0, "z": z, "color": color, "marco": "marco", "marco_ancho": .07, "hojas": 3})
        if colores and x + paso + ancho <= x1 + .05:
            p.append({"que": "cuerpo", "x": [round(x + ancho + .04, 2), round(x + paso - .04, 2)], "d": [-.01, 0], "z": z, "color": colores[i % len(colores)]})
        x, i = x + paso, i + 1
    return p


PISOS = [[5.8, 6.7], [9.85, 10.8], [13.8, 14.75]]
FILAS = [["azul_claro", "azul_oscuro", "rojo_panel", "ocre"], ["azul_claro", "ocre", "azul_oscuro", "azul_claro", "rojo_panel"], ["rojo_panel", "rojo_panel", "azul_claro", "azul_oscuro", "ocre"]]
f = {
 "id": "campus", "nombre": "El campus", "tipo": "edificio publico", "zona": "cerca", "orden": 2, "seguro": 0.9, "sitio": [45.0, -954.0], "fincas": ["3172303XG9837C"], "sustituye": True,
 "inconfundible": "Una universidad grande y clara, partida en brazos que salen de un tambor de cristal con cúpula; filas de ventanas con cuadros rojos, amarillos y azules entre medias, y una nave de chapa verdosa con un rótulo rojo.",
 "colores": C,
 "volumenes": [
  {"que": "prisma", "nombre": "bloque del norte", "poligono": [[71.9, -925.7], [69.67, -933.9], [49.35, -931.48], [51.38, -924.04], [52.1, -922.8], [53.52, -921.71], [54.9, -921.34], [56.33, -921.47]], "z": [0, 13.9], "color": "pared", "nota": "cubo casi ciego; la esquina del noroeste es redonda. Hacia abajo, en esa esquina, la pared se abre en curva"},
  {"que": "prisma", "nombre": "ala, plantas de abajo", "poligono": [[65.57, -932.79], [64.19, -937.85], [56.2, -967.29], [41.72, -963.35], [49.72, -933.92]], "z": [0, 8.6], "color": "gris_azul", "nota": "metida dos metros por los dos lados, debajo de la planta de arriba"},
  {"que": "prisma", "nombre": "ala, planta de arriba", "poligono": [[67.4, -933.3], [66.12, -938.38], [58.13, -967.81], [39.79, -962.82], [47.79, -933.39]], "z": [8.6, 13.0], "color": "pared", "nota": "vuela sobre pilares redondos por los dos lados"},
  {"que": "prisma", "nombre": "enlace", "poligono": [[40.86, -973.01], [39.21, -972.56], [41.72, -963.35], [56.2, -967.29], [53.69, -976.5], [52.06, -976.05]], "z": [0, 16.9], "color": "lavanda", "nota": "un cubo de color lavanda, una planta más alto que el ala; dos ventanas pequeñas cuadradas por planta"},
  {"que": "cilindro", "nombre": "tambor de cristal", "centro": [45.24, -979.01], "radio": 7.44, "lados": 16, "z": [0, 16.6], "color": "vidrio", "nota": "16 caras. Muro cortina: cristales de 1 x 0,9 m con perfiles blancos; una faja blanca de 40 cm en cada piso (a 4,2; 8,4 y 12,5 m) y otra arriba, bajo el tejado"},
  {"que": "cono", "nombre": "tejado del tambor", "centro": [45.24, -979.01], "radio": 7.8, "radio_arriba": 1.2, "lados": 16, "z": [16.6, 19.2], "color": "cupula", "nota": "gajos planos de chapa clara, casi una cúpula rebajada"},
  {"que": "prisma", "nombre": "brazo del sureste", "poligono": [[51.9, -982.32], [70.9, -996.73], [67.05, -1001.72], [64.8, -999.98], [62.24, -1003.3], [45.15, -990.33], [45.89, -986.42]], "z": [0, 17.0], "color": "pared"},
  {"que": "prisma", "nombre": "nave de chapa", "poligono": [[41.78, -985.59], [41.2, -988.33], [17.91, -993.85], [17.1, -991.65], [16.33, -988.52], [15.98, -985.32], [15.98, -983.17], [16.33, -979.96], [17.1, -976.83], [17.72, -975.12], [37.98, -980.62]], "z": [0, 10.1], "color": "chapa", "acabado": "chapa grecada de pie, onda de 7 cm", "nota": "en abanico: la cara del oeste es curva. Canto de chapa blanca arriba"},
  {"que": "prisma", "nombre": "caseta blanca", "poligono": [[72.53, -915.36], [65.94, -913.55], [68.64, -904.66], [74.58, -906.47]], "z": [0, 2.9], "color": "blanco"},
  {"que": "prisma", "nombre": "caseta de instalaciones", "poligono": [[69.84, -925.14], [63.24, -923.35], [65.94, -913.55], [72.53, -915.36]], "z": [0, 2.7], "color": "blanco"},
  {"que": "prisma", "nombre": "transformador", "poligono": [[27.66, -998.65], [28.41, -995.79], [34.39, -997.35], [33.65, -1000.18]], "z": [0, 2.6], "color": "#e3d9cc", "nota": "tres puertas marrones de chapa con rejilla abajo, por la calle; canto rojizo arriba"},
  {"que": "prisma", "nombre": "marquesina de los coches", "poligono": [[94.2, -896.2], [99.0, -897.4], [78.8, -980.6], [73.6, -979.2]], "z": [2.45, 2.75], "color": "marquesina", "nota": "un tejado largo de chapa parda que se apoya en brazos anchos y curvos, casi negros, uno cada 5 m, todos en el lado de la calle"}],
 "caras": [
  {"nombre": "brazo del sureste, por la calle del sur", "linea": [[45.15, -990.33], [62.24, -1003.3]], "piezas": [q for z, c in zip(PISOS, FILAS) for q in tiras(.14, 21.0, z, 3.05, 2.27, c)]},
  {"nombre": "brazo del sureste, por el aparcamiento", "linea": [[70.9, -996.73], [51.9, -982.32]],
   "piezas": [q for z, c in zip(PISOS, FILAS) for q in tiras(4.7, 23.6, z, 3.05, 2.27, c[::-1])] + [{"que": "cuerpo", "x": [4.7, 20.4], "d": [-.06, 0], "z": [11.9, 12.9], "color": "blanco", "nota": "pancarta: a la izquierda, un cuadro rojo con el escudo; el resto, letras oscuras"}]},
  {"nombre": "ala, planta de arriba, por el este", "linea": [[58.13, -967.81], [67.4, -933.3]], "piezas": tiras(1.2, 33.0, [10.2, 11.2], 6.7, 4.3, None)},
  {"nombre": "ala, abajo, por el este", "linea": [[56.2, -967.29], [65.57, -932.79]],
   "piezas": [{"que": "hueco", "tipo": "ventana", "x": [x, x + w], "d": 0, "z": [4.9, 5.9], "color": "cristal", "marco": "marco"} for x, w in ((2, 1.3), (5, 2.6), (9.5, 1.3), (12.5, 1.3), (15.5, 2.6), (20, 1.3), (23, 1.3), (26, 2.6), (31, 1.3))]},
  {"nombre": "ala, planta de arriba, por el oeste", "linea": [[47.79, -933.39], [39.79, -962.82]], "piezas": tiras(1.0, 29.0, [10.2, 11.2], 6.7, 4.3, None)},
  {"nombre": "bloque del norte, por el norte", "linea": [[71.9, -925.7], [56.33, -921.47]],
   "piezas": [{"que": "hueco", "tipo": "ventana", "x": x, "d": 0, "z": z, "color": "cristal", "marco": "marco"} for z in ([5.6, 6.8], [9.8, 11.0]) for x in ([3.4, 4.9], [6.2, 11.0])]},
  {"nombre": "nave de chapa, por la calle", "linea": [[17.91, -993.85], [41.2, -988.33]],
   "piezas": [{"que": "cuerpo", "x": [5.78, 18.58], "d": [-.05, 0], "z": [8.75, 10.0], "color": "rojo"}, {"que": "cuerpo", "x": [18.9, 22.8], "d": [-.05, 0], "z": [8.75, 10.0], "color": "rojo"},
              {"que": "cuerpo", "x": [5.78, 8.5], "d": [-.05, 0], "z": [4.9, 7.95], "color": "#b9dfe0", "nota": "cartel de los cursos, azul agua"}]}],
 "sueltos": [
  {"que": "pilares redondos", "linea": [[65.7, -938.6], [58.4, -965.6]], "cada": 5.6, "radio": 0.24, "z": [0, 8.6], "color": "pared"},
  {"que": "pilares redondos", "linea": [[47.4, -934.4], [40.2, -961.0]], "cada": 5.6, "radio": 0.24, "z": [0, 8.6], "color": "pared"},
  {"que": "marquesina de la entrada", "sitio": [47.0, -987.4], "ancho": 5.0, "vuelo": 2.2, "z": [3.4, 3.65], "color": "letra_gris", "nota": "losa plana oscura sobre la puerta, al pie del tambor, entre la nave de chapa y el brazo"},
  {"que": "murete", "linea": [[100.2, -899.2], [79.4, -985.0], [72.0, -1003.5], [40.0, -1001.5]], "alto": 0.95, "ancho": 0.25, "color": "hormigon", "nota": "hormigón visto rosado con chorretones; un tubo de desagüe cada 4 m"},
  {"que": "valla", "linea": [[100.2, -899.2], [79.4, -985.0], [72.0, -1003.5], [40.0, -1001.5]], "sobre": 0.95, "alto": 1.5, "color": "valla", "nota": "malla electrosoldada blanca con tres pliegues y postes blancos cada 2,6 m"},
  {"que": "farola de jardin", "sitios": [[70.0, -921.0], [62.0, -955.0], [58.5, -1003.0]], "alto": 3.8, "color": "#2c3230", "nota": "poste negro con farol de campana"},
  {"que": "banderas", "sitio": [57.5, -981.0], "alto": 6.0, "nota": "tres mástiles juntos"}],
 "plantas": [
  {"que": "cipres", "sitios": [[54.0, -1000.0], [49.5, -996.6], [66.5, -962.0], [64.8, -956.0], [68.0, -950.0]], "alto": 6.0, "nota": "muy finos, como lápices"},
  {"que": "pino carrasco", "linea": [[10.0, -960.0], [8.0, -978.0], [6.0, -996.0], [18.0, -998.5]], "cada": 5.0, "alto": 6.5, "nota": "fila de pinos jóvenes, de copa redonda verde vivo, por el lado del campo de fútbol y delante de la nave"}],
 "suelo": [
  {"que": "acera", "nota": "losa roja rosada por las tres calles", "color": "acera_rosa", "linea": [[101.6, -899.5], [80.8, -985.6], [73.0, -1005.0], [-40.0, -989.0]], "ancho": 1.9},
  {"que": "carril bici", "color": "carril_bici", "linea": [[72.0, -1008.4], [22.0, -1000.2], [-45.0, -991.6]], "ancho": 2.3, "nota": "rojo oscuro muy gastado, con raya blanca doble por fuera y bicis pintadas; pegado a la acera del campus"},
  {"que": "pista", "poligono": [[26.7, -912.2], [48.0, -918.4], [36.0, -960.0], [14.7, -954.0]], "color": "#a8504a", "nota": "pista polideportiva roja con círculos grises"},
  {"que": "aparcamiento", "poligono": [[72.0, -925.0], [94.0, -897.5], [73.5, -978.5], [60.0, -967.0]], "color": "#8f9291", "nota": "rayas blancas en batería"}],
 "carteles": [
  {"texto": "FACULTAD DE CIENCIAS DEL DEPORTE", "en": "nave de chapa, por la calle", "x": [6.4, 18.2], "z": [9.05, 9.75], "color": "blanco", "fondo": "rojo", "letra": "gruesa y estrecha, sin remates"},
  {"texto": "UNIVERSIDAD DE MURCIA", "en": "nave de chapa, por la calle", "x": [19.2, 21.6], "z": [8.95, 9.8], "color": "blanco", "fondo": "rojo", "letra": "fina, en dos líneas; a la derecha, el escudo redondo"},
  {"texto": "CAMPUS UNIVERSITARIO DE SAN JAVIER", "en": "nave de chapa, por la calle", "x": [8.13, 19.8], "z": [7.2, 7.9], "color": "letra_gris", "letra": "gruesa y estrecha, sueltas sobre la chapa"}],
 "vistas": [
  {"desde": [23.7, -1011.2], "rumbo": 20, "cabeceo": 0, "campo": 75, "ojo": 2.35, "se_ve": "la nave de chapa con el rótulo rojo, el tambor de cristal detrás y el brazo claro a la derecha"},
  {"desde": [106.0, -905.2], "rumbo": 228, "cabeceo": 0, "campo": 75, "ojo": 2.35, "se_ve": "el edificio entero por el lado del aparcamiento, con la valla blanca y la marquesina de los coches"},
  {"desde": [-47.5, -990.8], "rumbo": 68, "cabeceo": 0, "campo": 75, "ojo": 2.35, "se_ve": "la cúpula de cristal sobre la nave y los pinos, y el carril bici rojo"}],
 "fotos": [], "sin_dato": ["la cara del oeste del brazo del sureste", "cuántos cuadros de cada color hay: el orden está puesto a ojo salvo los dos primeros de cada fila"]
}
json.dump(f, open(R + r"\datos\sitios\campus.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
