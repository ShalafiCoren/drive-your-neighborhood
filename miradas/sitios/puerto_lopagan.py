import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
# -*- coding: utf-8 -*-
import json
import math

A, U, N = (1953.9, -210.84), (.0870, -.9962), (-.9962, -.0870)      # fachada oeste del club: s hacia el sur, `f` hacia la plaza


def P(s, f=0.0):
    return [round(A[0] + U[0] * s + N[0] * f, 2), round(A[1] + U[1] * s + N[1] * f, 2)]


def ojo(s, z, d, f=0.0):
    return {"que": "ojo de buey", "sitio": P(s, f), "z": z, "radio": round(d / 2, 2), "rumbo": 265, "color": "cristal", "nota": "cristal en burbuja, aro gris de 10 cm"}


def fila(a, b, lados, n, largo):
    return {"que": "fila de barcos", "linea": [a, b], "cuantos": n, "largo": largo, "ancho": 2.7, "alto": 2.2, "color": "barco", "nota": "amarrados " + lados + ", muy juntos, con la proa hacia fuera; blancos, alguno con la raya azul o la lona azul. Uno de cada seis lleva mastil de 9 m"}


f = {
 "id": "puerto_lopagan", "nombre": "El puerto y el parque del mar", "tipo": "puerto", "zona": "lejos", "orden": 1, "seguro": 0.85,
 "sitio": [1960.0, -222.0], "fincas": ["5281101XG9858A", "5178105XG9857E"], "sustituye": True,
 "inconfundible": "El club nautico: un edificio alargado forrado de listones verticales marron claro, con ventanas redondas de barco y las letras blancas CLUB NAUTICO LO PAGAN; delante, la plaza de losa rosa con palmeras, y detras, los barcos.",
 "colores": {"liston": "#a18f7d", "liston_sol": "#d1c0a8", "crema": "#ead2bc", "cristal": "#8fa0ac", "travesaño": "#e6ded2", "letras": "#f4f4f0", "piedra": "#b5b0a8", "farola": "#2b2f33", "losa_roja": "#c99a95", "losa_crema": "#ddcbbb",
             "cesped": "#5f7a45", "roca": "#a88e79", "barco": "#f2f2ee", "muelle": "#c9bfae", "pantalan": "#8d949b", "agua": "#3c5a66", "nave": "#e8e6df", "nave_azul": "#5d8fb5", "teja": "#b0634a", "toldo": "#efe6d2", "asta": "#d8dadb", "bandera_roja": "#a3243b"},
 "volumenes": [
  {"que": "prisma", "nombre": "club, cuerpo alto", "poligono": [P(0), P(18), [1965.7, -227.1], [1964.3, -209.9]], "z": [0, 9.05], "color": "liston", "acabado": "tubos verticales de 6 cm, uno cada 13 cm, sobre 12 travesaños claros, uno cada 72 cm. Arriba los tubos pasan 50 cm del ultimo travesaño, como un peine"},
  {"que": "prisma", "nombre": "club, cuerpo redondeado", "poligono": [P(18, -1), P(26.3, -1), P(27.2, -1.25), P(27.95, -1.8), P(28.3, -2.8), P(28.3, -8.5), P(27.6, -10.2), P(26.3, -10.8), P(18, -10.8)], "z": [0, 9.05], "color": "liston_sol", "acabado": "los mismos listones, pero detras se ve la pared crema"},
  {"que": "prisma", "nombre": "club, ala baja de la entrada", "poligono": [P(1.25, .4), P(-11.7, .4), [1959.0, -200.4], [1960.3, -209.9]], "z": [0, 5.25], "color": "liston"},
  {"que": "prisma", "nombre": "club, terraza del este", "poligono": [[1968.4, -226.9], [1965.7, -227.1], [1964.3, -209.9], [1973.3, -209.1], [1974.8, -226.3]], "z": [0, 4.7], "color": "crema", "techo": "barco"},
  {"que": "prisma", "nombre": "jardinera de la entrada", "poligono": [P(2.6), P(2.6, 3), P(.55, 3), P(.55)], "z": [0, .25], "color": "piedra"},
  {"que": "prisma", "nombre": "jardinera de la entrada", "poligono": [P(-2.4), P(-2.4, 3), P(-11.7, 3), P(-11.7)], "z": [0, .25], "color": "piedra"},
  {"que": "prisma", "nombre": "lonja de pescado", "poligono": [[2016.0, -235.0], [2029.4, -236.6], [2033.3, -282.1], [2018.3, -283.4], [2017.5, -263.9]], "z": [0, 7.4], "color": "nave", "techo": "nave_azul", "nota": "nave larga y sencilla con placas solares en el tejado; letras azules LONJA DE PESCADO sobre el borde del oeste"},
  {"que": "prisma", "nombre": "casetas de la lonja", "poligono": [[1995.9, -229.3], [2024.6, -226.3], [2025.2, -232.0], [1996.2, -234.5]], "z": [0, 3.9], "color": "crema", "techo": "teja"}],
 "caras": [
  {"nombre": "fachada del club a la plaza", "linea": [P(-11.7), P(28.3)], "piezas": [
   {"que": "cuerpo", "nombre": "pico en diagonal", "puntos": [[9.6, 5.25], [12.95, 5.25], [12.95, 9.05], [11.8, 9.05]], "d": -.4, "color": "liston", "nota": "el borde del cuerpo alto baja en cuesta hasta el ala baja, con los listones cortados en escalera"},
   {"que": "cuerpo", "nombre": "pico en diagonal del otro lado", "puntos": [[29.7, 3.7], [30.6, 3.7], [29.7, 9.05]], "d": 0, "color": "liston"},
   {"que": "hueco", "tipo": "puerta", "x": [9.55, 12.0], "d": -.4, "z": [.87, 1.9], "arriba": "arco", "color": "cristal", "marco": "farola", "marco_ancho": .1, "nota": "puerta de cristal redonda por arriba, con dos hojas negras en medio"},
   {"que": "cuerpo", "nombre": "porton de listones con el rotulo", "x": [29.7, 35.9], "d": [-.05, .1], "z": [0, 3.7], "color": "liston"},
   {"que": "rotulo", "texto": "CLUB", "x": [30.45, 32.85], "d": -.1, "z": [2.65, 3.4], "color": "letras"},
   {"que": "rotulo", "texto": "NAUTICO", "x": [30.45, 34.9], "d": -.1, "z": [1.75, 2.5], "color": "letras"},
   {"que": "rotulo", "texto": "LO PAGAN", "x": [30.45, 35.55], "d": -.1, "z": [.85, 1.6], "color": "letras"}]}],
 "sueltos": [ojo(1.75, 6.05, .8), ojo(5.5, 5.72, 1.25), ojo(9.28, 5.7, 1.55), ojo(16.0, 6.1, .88), ojo(4.18, 2.42, .85), ojo(8.3, 2.77, .8), ojo(10.78, 2.5, 1.2), ojo(13.45, 2.72, .82),
  ojo(-3.5, 3.0, .5, .4), ojo(-5.55, 2.65, .95, .4), ojo(-7.4, 2.85, .6, .4), ojo(25.2, 5.7, 1.35, -1), ojo(19.5, 5.85, .6, -1), ojo(20.55, 5.85, .6, -1), ojo(21.6, 5.85, .6, -1),
  {"que": "escalera", "sitio": P(-.9, 1.9), "z": [0, .85], "ancho": 2.95, "largo": 3.0, "rumbo": 265, "color": "piedra", "nota": "cinco peldaños grises, con barandilla negra a los dos lados"},
  {"que": "valla de listones", "linea": [[1952.4, -200.6], [1945.0, -198.3], [1938.5, -197.2]], "alto": 3.5, "color": "liston", "nota": "baja en cuesta: 5,8 m junto al edificio y 2 m al final. Se ven los barcos a traves"},
  {"que": "farola", "sitio": P(13.4, 6.3), "alto": 6.2, "color": "farola", "nota": "fernandina negra con un brazo curvo y campana. Hay una cada 20 m por la plaza y la avenida"},
  {"que": "mastil con bandera", "sitio": [1941.6, -224.6], "alto": 12, "color": "asta", "nota": "bandera roja de la Region de Murcia"}, {"que": "mastil con bandera", "sitio": [1940.2, -226.6], "alto": 12, "color": "asta", "nota": "bandera de España"}, {"que": "mastil con bandera", "sitio": [1938.4, -227.4], "alto": 12, "color": "asta", "nota": "bandera azul de Europa"},
  {"que": "roca", "sitio": [1942.2, -222.6], "z": [0, 2.8], "ancho": 1.8, "largo": 1.5, "color": "roca"}, {"que": "roca", "sitio": [1937.4, -217.4], "z": [0, 1.2], "ancho": 1.7, "largo": 1.2, "color": "roca"}, {"que": "roca", "sitio": [1937.6, -225.6], "z": [0, 2.6], "ancho": 2.2, "largo": 1.6, "color": "roca"},
  fila([1951.0, -84.2], [1961.3, -189.5], "a los dos lados", 52, 6.5), fila([1980.7, -74.3], [1992.4, -193.0], "a los dos lados", 64, 7), fila([2012.9, -89.3], [2022.8, -190.0], "a los dos lados", 54, 7), fila([2052.4, -107.4], [2060.6, -189.0], "a los dos lados", 40, 7.5),
  fila([1964.0, -34.0], [2076.0, -86.0], "por el lado del puerto", 34, 9), fila([2100.5, -110.0], [2110.0, -224.0], "por el lado del puerto", 34, 9), fila([2115.0, -232.0], [2127.0, -366.0], "por el lado del puerto", 24, 11), fila([2068.0, -229.0], [2081.0, -395.0], "a los dos lados", 84, 6)],
 "plantas": [
  {"que": "palmera washingtonia", "sitio": P(1.2, 1.35), "alto": 7.9}, {"que": "palmera washingtonia", "sitio": P(-3.8, 2), "alto": 7.2}, {"que": "palmera washingtonia", "sitio": P(-6.45, 2), "alto": 7.0},
  {"que": "palmera canaria", "sitio": [1939.6, -220.6], "alto": 8.5, "copa": 4, "nota": "en el centro del redondel de cesped"},
  {"que": "arbusto", "sitio": P(-2.9, 1.4), "alto": 2.2}, {"que": "arbusto", "sitio": P(1.9, 1.2), "alto": 2.4}, {"que": "arbusto", "sitio": P(-5.2, 1.5), "alto": 1.2}] + [
  {"que": "palmera washingtonia", "sitio": s, "alto": h} for s, h in (([1880.5, -186.0], 7), ([1885.0, -232.0], 9), ([1890.0, -236.5], 10), ([1897.0, -238.0], 8), ([1917.0, -239.5], 12), ([1919.5, -238.0], 13), ([1884.0, -146.0], 8), ([1931.0, -160.0], 8), ([1929.0, -120.0], 8), ([1933.0, -90.0], 8), ([1888.0, -110.0], 8))],
 "suelo": [
  {"que": "plaza", "poligono": [[1876.0, -190.0], [1945.0, -198.3], [1954.0, -201.0], [1957.0, -238.0], [1880.0, -245.0]], "color": "losa_roja", "dibujo": "baldosa rosa con recuadros de losa crema de 7,5 x 4,5 m, raya de 60 cm, en filas; entre recuadro y recuadro, 1,5 m rosa"},
  {"que": "redondel de cesped", "poligono": [[round(1937.4 + 6.2 * math.cos(t * math.pi / 8), 2), round(-221.6 + 6.2 * math.sin(t * math.pi / 8), 2)] for t in range(16)], "color": "cesped", "dibujo": "monticulo de 60 cm con bordillo de piedra gris"},
  {"que": "darsena", "poligono": [[1938.0, -60.0], [1962.0, -30.0], [2090.0, -88.0], [2101.0, -110.0], [2117.0, -345.0], [2045.0, -345.0], [2035.0, -240.0], [2030.0, -196.0], [1938.0, -190.0], [1934.0, -130.0]], "color": "agua", "dibujo": "agua a 1,2 m por debajo de la plaza"},
  {"que": "pantalan", "poligono": [[1949.5, -84.3], [1952.5, -84.0], [1962.8, -189.3], [1959.8, -189.6]], "color": "pantalan"}, {"que": "pantalan", "poligono": [[1979.3, -74.4], [1982.2, -74.1], [1993.9, -192.9], [1990.9, -193.2]], "color": "pantalan"},
  {"que": "pantalan", "poligono": [[2011.5, -89.5], [2014.4, -89.2], [2024.3, -189.9], [2021.4, -190.0]], "color": "pantalan"}, {"que": "pantalan", "poligono": [[2050.9, -107.5], [2053.8, -107.2], [2063.0, -201.0], [2060.0, -201.3]], "color": "pantalan"},
  {"que": "espigon", "poligono": [[1951.0, -22.0], [2105.0, -91.0], [2107.0, -92.0], [2116.0, -226.0], [2123.0, -227.0], [2134.0, -372.0], [2127.0, -373.0], [2117.0, -236.0], [2110.0, -235.0], [2101.0, -108.0], [2088.0, -108.0], [2088.0, -92.0], [1961.0, -32.0]], "color": "muelle", "dibujo": "hormigon claro. Se anda por encima"},
  {"que": "muelle", "poligono": [[2031.0, -229.0], [2069.0, -226.0], [2072.0, -229.0], [2085.0, -395.0], [2079.0, -395.0], [2066.0, -233.0], [2031.0, -235.0]], "color": "muelle"}],
 "carteles": [{"texto": "PARQUE DEL MAR REYES DE ESPAÑA", "que": "letras de bulto, blancas, gruesas y sin adornos, sobre un talud de cesped artificial", "alto": 1.15, "grueso": .25, "linea": [[1889.0, -295.3], [1891.7, -324.0]], "color": "letras", "nota": "se leen desde la avenida, mirando al este: la P al norte. Detras, un murete blanco en zigzag, palmeras altas y toldos crema sobre postes blancos"},
              {"texto": "LONJA DE PESCADO", "que": "letras azules sueltas sobre el borde del tejado", "alto": .9, "sitio": [2016.5, -258.0], "z": 7.5, "rumbo": 265}],
 "vistas": [
  {"desde": [1926.2, -210.8], "rumbo": 105.5, "cabeceo": -8, "campo": 64, "ojo": 1.6, "se_ve": "la fachada entera del club desde la plaza, con el redondel de cesped a la derecha"},
  {"desde": [1873.8, -253.6], "rumbo": 90, "cabeceo": -1, "campo": 75, "ojo": 2.35, "se_ve": "desde la avenida: la plaza, las palmeras y el club al fondo"},
  {"desde": [1875.4, -314.2], "rumbo": 64, "cabeceo": -1, "campo": 75, "ojo": 2.35, "se_ve": "las letras del parque del mar"}],
 "fotos": [
  {"ruta": "miradas/bajado/commons/fotos/Edificio del Club Náutico de Lo Pagán 04.jpg", "de": "Wikimedia Commons, CC BY 4.0, 2024", "sirve_para": "la fachada entera"},
  {"ruta": "miradas/bajado/commons/fotos/Edificio del Club Náutico de Lo Pagán 01.jpg", "de": "Wikimedia Commons, CC BY 4.0, 2024", "sirve_para": "el rotulo, el corte entre los dos cuerpos y la esquina redonda"},
  {"ruta": "miradas/bajado/commons/fotos/Edificio del Club Náutico de Lo Pagán 02.jpg", "de": "Wikimedia Commons, CC BY 4.0, 2024", "sirve_para": "la entrada y la cuesta de los listones"},
  {"ruta": "miradas/bajado/commons/fotos/Vista aérea del puerto deportivo de Lo Pagán 01.jpg", "de": "Wikimedia Commons, CC BY 4.0, 2023", "sirve_para": "el puerto lleno de barcos, desde la playa"}],
 "sin_dato": ["las caras norte, sur y este del club: se suponen con los mismos listones", "la lonja solo se ha visto de lejos", "los barcos van por filas, contados a ojo en la foto aerea", "en la calle de Apple sale el club viejo, de chapa curva: vale el de las fotos de 2024"]
}
json.dump(f, open(_RAIZ + "/datos/sitios/puerto_lopagan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
