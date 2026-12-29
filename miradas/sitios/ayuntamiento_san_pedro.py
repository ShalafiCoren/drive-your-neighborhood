import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
# -*- coding: utf-8 -*-
import json

H = lambda t, x0, x1, z0, z1, **k: dict({"que": "hueco", "tipo": t, "x": [x0, x1], "d": .25, "z": [z0, z1], "color": "cristal"}, **k)


def ventanitas(L):
    """Bloque de hormigon: ventanas cuadradas pequeñas, en filas de dos en dos."""
    o, n = [], int((L - 1.2) / 1.75) + 1
    for z in (1.6, 5.0, 6.4, 9.2, 10.5, 13.3, 14.6, 17.0, 18.2):
        o += [H("ventana", round(.75 + 1.75 * i, 2), round(1.5 + 1.75 * i, 2), z, z + .75) for i in range(n)]
    return o + [{"que": "moldura", "nombre": "junta", "x": [0, L], "d": 0, "z": [z, z + .08], "sale": .01, "color": "junta"} for z in (4.3, 8.3, 12.3, 16.3)]


A, B = [1325.92, 1921.93], [1341.11, 1933.39]      # frente al parque
f = {
 "id": "ayuntamiento_san_pedro", "nombre": "El ayuntamiento de San Pedro", "tipo": "ayuntamiento", "zona": "lejos", "orden": 1, "seguro": 0.75,
 "sitio": [1322.0, 1942.0], "fincas": ["4401601XG9940A"], "sustituye": True,
 "inconfundible": "Dos cuerpos muy distintos pegados: uno blanco, bajo y liso, con un reloj redondo sobre la entrada, y detras un bloque alto de hormigon gris lleno de ventanitas cuadradas. Delante, una plaza de cuadros rojos y blancos como un tablero, con un ancla negra.",
 "colores": {"blanco": "#ebe4d8", "hormigon": "#aba092", "junta": "#8d8477", "cristal": "#2c3540", "cristal_verde": "#8fa9a2", "paves": "#38424c", "metal": "#b9c1c6", "letras": "#6d737a", "esfera": "#f3f2ec", "marmol": "#cdbfb2", "cuadro_rojo": "#b06a63", "cuadro_blanco": "#dcd8cc", "ladrillo_suelo": "#b98a6c", "barandilla": "#a9adb0", "ancla": "#202326", "piedra": "#a06f50", "asta": "#dcdedf", "tejado": "#a9765a"},
 "volumenes": [
  {"que": "prisma", "nombre": "bloque de hormigon", "poligono": [[1303.01, 1947.53], [1320.66, 1960.87], [1327.93, 1951.2], [1310.3, 1937.8]], "z": [0, 20.1], "color": "hormigon", "nota": "hormigon visto con la marca de las tablas"},
  {"que": "prisma", "nombre": "cuerpo de enmedio", "poligono": [[1310.71, 1938.6], [1327.9, 1951.2], [1331.62, 1946.3], [1315.94, 1930.17]], "z": [0, 15.7], "color": "blanco"},
  {"que": "prisma", "nombre": "cuerpo blanco", "poligono": [[1321.69, 1922.47], [1315.94, 1930.17], [1335.98, 1945.26], [1341.7, 1937.6]], "z": [0, 14.2], "color": "blanco", "techo": "tejado"},
  {"que": "prisma", "nombre": "caja del frente, en alto", "poligono": [A, [1324.13, 1924.3], [1339.33, 1935.75], B], "z": [4.4, 12.2], "color": "blanco", "nota": "vuela sobre un porche de cristal, con pilares redondos debajo"},
  {"que": "prisma", "nombre": "torrecilla del reloj", "poligono": [[1334.81, 1928.64], [1336.1, 1926.93], [1333.51, 1924.98], [1332.22, 1926.68]], "z": [4.4, 10.0], "color": "blanco"},
  {"que": "prisma", "nombre": "marquesina de la torrecilla", "poligono": [[1334.95, 1928.75], [1337.05, 1925.95], [1334.2, 1923.8], [1332.1, 1926.6]], "z": [4.3, 5.4], "color": "blanco"},
  {"que": "prisma", "nombre": "zocalo", "poligono": [[1325.3, 1921.0], [1322.6, 1924.6], [1338.9, 1936.9], [1341.9, 1932.9]], "z": [0, 1.2], "color": "blanco"}],
 "caras": [
  {"nombre": "frente al parque", "linea": [A, B], "piezas": [
   H("escaparate", .4, 7.6, 1.2, 4.2, d=1.8, color="cristal_verde"), H("escaparate", 11.4, 18.6, 1.2, 4.2, d=1.8, color="cristal_verde"), H("puerta", 8.2, 10.8, 1.2, 4.1, d=1.8),
   {"que": "pilar", "x": [3.6, 4.0], "d": [.2, .6], "z": [1.2, 4.4], "color": "hormigon"}, {"que": "pilar", "x": [12.6, 13.0], "d": [.2, .6], "z": [1.2, 4.4], "color": "hormigon"}, {"que": "pilar", "x": [15.6, 16.0], "d": [.2, .6], "z": [1.2, 4.4], "color": "hormigon"}, {"que": "pilar", "x": [18.4, 18.8], "d": [.2, .6], "z": [1.2, 4.4], "color": "hormigon"},
   H("rendija", 12.6, 18.2, 9.7, 10.7, d=1.2, nota="hueco apaisado y profundo; por el se ve el cielo"), H("ventana", 8.5, 10.6, 10.5, 11.1), {"que": "escudo", "x": [9.2, 9.9], "d": 0, "z": [11.3, 12.0], "color": "piedra"}]},
  {"nombre": "torrecilla del reloj", "linea": [[1333.51, 1924.98], [1336.1, 1926.93]], "piezas": [H("paves", .55, 2.7, 5.9, 8.0, color="paves", nota="cuadricula de 6 x 5 bloques de vidrio, con las juntas negras")]},
  {"nombre": "rotulo de la marquesina", "linea": [[1334.2, 1923.8], [1337.05, 1925.95]], "piezas": [{"que": "rotulo", "texto": "EXCMO.", "x": [1.25, 2.35], "d": 0, "z": [5.0, 5.25], "color": "letras"}, {"que": "rotulo", "texto": "AYUNTAMIENTO", "x": [.4, 3.2], "d": 0, "z": [4.5, 4.9], "color": "letras"}]},
  {"nombre": "costado de la entrada, al suroeste", "linea": [[1303.01, 1947.53], [1321.69, 1922.47]], "piezas": ventanitas(9.0) + [
   {"que": "pilar", "nombre": "pilar de hormigon", "x": [10.8, 11.7], "d": [-1.2, -.2], "z": [0, 15.0], "color": "hormigon"}, {"que": "pilar", "nombre": "pilar de hormigon", "x": [18.0, 18.9], "d": [-1.2, -.2], "z": [0, 15.0], "color": "hormigon"}, {"que": "losa", "nombre": "viga de lado a lado", "x": [10.8, 18.9], "d": [-1.2, -.2], "z": [15.0, 16.2], "color": "hormigon"},
   H("paves", 9.4, 10.6, 5.5, 14.5, color="paves"), H("paves", 12.6, 14.2, 6.2, 14.5, color="paves"), H("paves", 15.4, 17.0, 6.2, 14.5, color="paves"), H("paves", 19.3, 21.0, 5.5, 14.5, color="paves"),
   {"que": "losa", "nombre": "marquesina", "x": [11.5, 18.2], "d": [-2.4, 0], "z": [4.0, 4.3], "color": "marmol"}, {"que": "losa", "nombre": "banda del rotulo", "x": [11.6, 18.1], "d": [-2.2, -2.0], "z": [4.3, 5.7], "color": "metal"},
   {"que": "rotulo", "texto": "Ayuntamiento", "x": [13.2, 16.2], "d": -2.25, "z": [5.05, 5.45], "color": "letras"}, {"que": "rotulo", "texto": "San Pedro del Pinatar", "x": [12.4, 17.2], "d": -2.25, "z": [4.5, 4.9], "color": "letras"},
   {"que": "escudo", "x": [14.3, 15.4], "d": -2.25, "z": [5.7, 6.9], "color": "marmol", "nota": "placa cuadrada de piedra con el escudo del pueblo"},
   H("puerta", 12.6, 14.3, 1.4, 3.7), H("puerta", 15.1, 16.8, 1.4, 3.7),
   {"que": "losa", "nombre": "escalinata", "x": [11.8, 17.9], "d": [-3.0, -.2], "z": [0, 1.4], "color": "marmol", "nota": "siete peldaños de marmol gris, con barandilla de tubo en el centro"}]},
  {"nombre": "bloque de hormigon, noroeste", "linea": [[1320.66, 1960.87], [1303.01, 1947.53]], "piezas": ventanitas(22.1)}],
 "sueltos": [
  {"que": "reloj", "sitio": [1334.8, 1925.95], "z": 9.1, "radio": .6, "rumbo": 143, "color": "esfera", "nota": "esfera blanca con numeros negros"},
  {"que": "pilar redondo", "sitio": [1334.6, 1924.5], "z": [0, 4.3], "ancho": .45, "largo": .45, "color": "hormigon"}, {"que": "pilar redondo", "sitio": [1336.6, 1926.0], "z": [0, 4.3], "ancho": .45, "largo": .45, "color": "hormigon"},
  {"que": "mastil con bandera", "sitio": [1337.5, 1915.5], "alto": 9, "color": "asta", "nota": "bandera de España"}, {"que": "mastil con bandera", "sitio": [1341.5, 1918.4], "alto": 9, "color": "asta", "nota": "bandera azul de Europa"}, {"que": "mastil con bandera", "sitio": [1333.6, 1912.6], "alto": 9, "color": "asta", "nota": "bandera roja de la Region"},
  {"que": "ancla", "sitio": [1346.5, 1922.5], "z": [0, 3.4], "ancho": 2.6, "largo": .4, "rumbo": 143, "color": "ancla", "nota": "ancla de barco de verdad, negra, apoyada de pie en el cesped"},
  {"que": "piedra con placa", "sitio": [1337.6, 1918.8], "z": [0, 1.7], "ancho": 1.7, "largo": .9, "rumbo": 143, "color": "piedra"},
  {"que": "barandilla de la rampa", "linea": [[1338.0, 1927.0], [1343.0, 1930.8]], "alto": 2.2, "color": "barandilla"}, {"que": "barandilla de la rampa", "linea": [[1326.0, 1918.4], [1332.0, 1922.8]], "alto": 2.2, "color": "barandilla"},
  {"que": "antena", "sitio": [1322.0, 1946.0], "z": [20.1, 25.5], "ancho": .3, "largo": .3, "color": "asta"}],
 "plantas": [
  {"que": "pino", "sitio": [1326.8, 1914.6], "alto": 16, "copa": 6, "nota": "tronco torcido, copa ancha y oscura: tapa la esquina"}, {"que": "arbol", "sitio": [1331.0, 1918.0], "alto": 8, "copa": 3.4, "nota": "ficus de copa redonda"}, {"que": "arbol araucaria", "sitio": [1335.0, 1908.0], "alto": 14, "copa": 3, "nota": "de ramas en pisos, como un arbol de Navidad"},
  {"que": "palmera canaria", "sitio": [1345.0, 1928.6], "alto": 11, "copa": 3.6}, {"que": "palmera canaria", "sitio": [1348.6, 1925.6], "alto": 9, "copa": 3.4}],
 "suelo": [
  {"que": "plaza de cuadros", "poligono": [[1333.8, 1922.6], [1338.4, 1926.0], [1352.0, 1920.0], [1347.0, 1910.0], [1340.0, 1909.0]], "color": "cuadro_blanco", "dibujo": "tablero de cuadros de 1,2 m, rojo teja y blanco"},
  {"que": "acera de la entrada", "poligono": [[1300.0, 1946.0], [1303.5, 1948.0], [1322.0, 1923.0], [1318.5, 1920.4]], "color": "ladrillo_suelo", "dibujo": "adoquin rojo y ocre"}],
 "carteles": [],
 "vistas": [
  {"desde": [1304.4, 1931.1], "rumbo": 57, "cabeceo": -10, "campo": 75, "ojo": 2.35, "se_ve": "la entrada del suroeste, entre los dos pilares de hormigon"},
  {"desde": [1327.0, 1899.8], "rumbo": 2, "cabeceo": -8, "campo": 75, "ojo": 2.35, "se_ve": "los cuerpos blancos detras del pino y la araucaria, y a la izquierda el bloque de ventanitas"},
  {"desde": [1351.0, 1903.0], "rumbo": 323, "cabeceo": -6, "campo": 67, "ojo": 1.6, "se_ve": "la plaza de cuadros y el frente con el reloj"}],
 "fotos": [
  {"ruta": "miradas/bajado/commons/fotos/Ayuntamiento de San Pedro del Pinatar 02.jpg", "de": "Wikimedia Commons, CC BY 4.0, 2024", "sirve_para": "el frente con el reloj y la plaza de cuadros"},
  {"ruta": "miradas/bajado/commons/fotos/Ayuntamiento de San Pedro del Pinatar 03.jpg", "de": "Wikimedia Commons, CC BY 4.0, 2024", "sirve_para": "la torrecilla del reloj, de cerca"},
  {"ruta": "miradas/bajado/commons/fotos/Ayuntamiento de San Pedro del Pinatar 07.jpg", "de": "Wikimedia Commons, CC BY 4.0, 2024", "sirve_para": "la entrada del suroeste"},
  {"ruta": "miradas/bajado/commons/fotos/Ayuntamiento de San Pedro del Pinatar 08.jpg", "de": "Wikimedia Commons, CC BY 4.0, 2024", "sirve_para": "las ventanitas del bloque de hormigon"}],
 "sin_dato": ["el costado del noreste", "las filas de ventanitas: van de dos en dos, contadas a ojo", "el frente al parque esta medido a ojo con el laser y una foto: puede bailar medio metro"]
}
json.dump(f, open(_RAIZ + "/datos/sitios/ayuntamiento_san_pedro.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
