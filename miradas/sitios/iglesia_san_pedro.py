import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
# -*- coding: utf-8 -*-
import json

O, U, W = (1339.87, 1799.3), (.877, .4804), (-.4804, .877)      # u: a lo largo del frente (de izquierda a derecha); w: hacia el fondo


def P(x, y=0.0):
    return [round(O[0] + U[0] * x + W[0] * y, 2), round(O[1] + U[1] * x + W[1] * y, 2)]


r = lambda x0, x1, y0, y1: [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)]
# x y z llevan ya el marco dentro, como los dibuja comprueba_sitio
def H(t, x0, x1, z0, z1, **k):
    m = k.get("marco_ancho", .13)
    return dict({"que": "hueco", "tipo": t, "x": [round(x0 - m, 2), round(x1 + m, 2)], "d": .2, "z": [round(z0 - (m if t in ("ventana", "vidriera") else 0), 2), round(z1 + (0 if k.get("arriba") else m), 2)], "color": "cristal", "marco": "blanco", "marco_ancho": .13}, **k)
T0, T1 = 11.65, 15.2

f = {
 "id": "iglesia_san_pedro", "nombre": "La iglesia de San Pedro", "tipo": "iglesia", "zona": "lejos", "orden": 1, "seguro": 0.9,
 "sitio": [1346.0, 1806.0], "fincas": ["4400601XG9940A"], "sustituye": True,
 "inconfundible": "Una iglesia de pueblo color arena, lisa, con el zocalo de marmol gris oscuro, un porton en arco con el borde blanco y, a la derecha, una torre cuadrada con reloj, campana en un arco con balconcito y tejado rojo en punta. Delante, dos palmeras gordas.",
 "colores": {"arena": "#e8cfa9", "arena_clara": "#f0dcbc", "blanco": "#f3efe6", "zocalo": "#4a4c50", "teja": "#b3492f", "borde_teja": "#d9c7ab", "cristal": "#2e3237", "porton": "#2b1d16", "madera": "#8a5530", "reja": "#26282b", "campana": "#4c4a42", "esfera": "#f4f1e8", "placa": "#3d3b38", "losa_gris": "#8d8f90", "losa_ocre": "#a58c74", "toldo": "#d9d8d2"},
 "volumenes": [
  {"que": "prisma", "nombre": "torre", "poligono": r(T0, T1, 0, 3.6), "z": [0, 17.15], "color": "arena"},
  {"que": "prisma", "nombre": "alero de la torre", "poligono": r(T0 - .25, T1 + .25, -.25, 3.85), "z": [17.15, 17.4], "color": "borde_teja", "nota": "bocas de teja en fila"},
  {"que": "piramide", "nombre": "tejado de la torre", "poligono": [P(T0 + .75, -.05), P(T1 - .75, -.05), P(T1 + .05, .75), P(T1 + .05, 2.85), P(T1 - .75, 3.65), P(T0 + .75, 3.65), P(T0 - .05, 2.85), P(T0 - .05, .75)], "cima": P(13.42, 1.8), "z": [17.4, 18.9], "color": "teja", "teja": "teja", "nota": "ocho lados, teja roja; un poco curvado, como una campana"},
  {"que": "prisma", "nombre": "cuerpo bajo de la izquierda", "poligono": r(0, 3.0, 0, 11), "z": [0, 7.5], "color": "arena", "techo": "borde_teja"},
  {"que": "prisma", "nombre": "cuerpo alto de la izquierda", "poligono": r(3.0, 5.6, 0, 13.5), "z": [0, 10.3], "color": "arena", "techo": "borde_teja"},
  {"que": "prisma", "nombre": "nave", "poligono": r(5.6, T0, 0, 14), "z": [0, 8.6], "color": "arena", "techo": "borde_teja"},
  {"que": "dos_aguas", "nombre": "tejado de la nave", "poligono": r(5.6, 12.4, .4, 14), "z": [8.6, 9.8], "cumbrera": [P(8.6, .4), P(8.6, 14)], "color": "arena", "teja": "teja"},
  {"que": "prisma", "nombre": "pasillo detras de la torre", "poligono": r(T0, 14.6, 3.6, 14), "z": [0, 6.6], "color": "arena", "techo": "teja"},
  {"que": "prisma", "nombre": "cuerpos de atras", "poligono": [[1333.89, 1808.56], [1327.69, 1817.76], [1339.39, 1828.66], [1346.91, 1816.98], [1344.7, 1815.55]], "z": [0, 9.4], "color": "arena", "techo": "teja", "nota": "tres cajas pegadas, de alturas distintas: 7,9, 9 y 9,6 m"}],
 "caras": [
  {"nombre": "fachada a la plaza", "linea": [P(0), P(T1)], "piezas": [
   {"que": "moldura", "nombre": "zocalo", "x": [0, 7.6], "d": 0, "z": [0, .85], "sale": .06, "color": "zocalo"}, {"que": "moldura", "nombre": "zocalo", "x": [10.5, T1], "d": 0, "z": [0, .85], "sale": .06, "color": "zocalo"},
   {"que": "moldura", "x": [0, 5.9], "d": 0, "z": [4.4, 4.6], "sale": .06, "color": "arena_clara"}, {"que": "moldura", "x": [T0, T1], "d": 0, "z": [4.5, 4.75], "sale": .08, "color": "arena_clara"}, {"que": "moldura", "x": [T0, T1], "d": 0, "z": [8.6, 8.8], "sale": .08, "color": "arena_clara"}, {"que": "moldura", "x": [T0, T1], "d": 0, "z": [12.75, 13.05], "sale": .1, "color": "arena_clara"},
   {"que": "cornisa", "nombre": "borde de teja", "x": [-.1, 3.0], "d": [-.15, 0], "z": [7.45, 7.75], "color": "borde_teja"}, {"que": "cornisa", "nombre": "borde de teja", "x": [2.85, 5.6], "d": [-.15, 0], "z": [10.2, 10.5], "color": "borde_teja"},
   {"que": "chapa", "nombre": "remate ondulado", "puntos": [[5.6, 8.6], [T0, 8.6], [T0, 9.0], [10.6, 9.3], [9.6, 10.0], [8.6, 10.2], [7.6, 10.0], [6.6, 9.3], [5.6, 9.2]], "d": 0, "color": "arena", "nota": "la pared sube en ondas, mas alta en el centro, con una fila de teja clara por encima"},
   H("puerta", 7.8, 10.3, 0, 2.85, color="porton", marco_ancho=.2, nota="porton de madera casi negra, metido 1 m; arriba acaba en arco muy tendido, a 3,1 m"),
   H("vidriera", 8.25, 9.75, 4.55, 6.7),
   H("puerta", 1.3, 2.3, .55, 3.0, marco_ancho=0, nota="con reja negra"), H("balcon", 1.25, 2.25, 3.4, 6.0, color="madera"), {"que": "losa", "x": [1.05, 2.45], "d": [-.5, 0], "z": [3.28, 3.4], "color": "blanco"}, {"que": "barandilla", "x": [1.05, 2.45], "d": -.5, "z": [3.4, 4.25], "color": "reja"},
   H("ventana", 4.2, 5.0, 4.7, 5.9), H("ventana", 4.2, 5.1, 1.6, 2.85, nota="con reja"), H("ventana", 4.2, 5.0, 7.95, 9.2),
   H("ventana", 13.2, 13.75, 1.95, 2.9, nota="con reja"), H("ventana", 13.2, 13.75, 6.45, 7.35),
   H("campana", 13.05, 14.2, 13.75, 15.75, arriba="arco", marco_ancho=.18, nota="abierto; dentro cuelga una campana verdosa con yugo negro"), {"que": "losa", "nombre": "balconcito", "x": [12.95, 14.3], "d": [-.45, 0], "z": [13.45, 13.7], "color": "arena_clara"}, {"que": "barandilla", "x": [12.95, 14.3], "d": -.45, "z": [13.7, 14.45], "color": "reja"},
   {"que": "placa", "nombre": "escudo de bronce", "x": [2.85, 3.6], "d": 0, "z": [2.75, 3.4], "color": "placa"}, {"que": "placa", "nombre": "escudo de bronce", "x": [14.35, 15.0], "d": 0, "z": [2.75, 3.4], "color": "placa"}]},
  {"nombre": "torre por la izquierda", "linea": [P(T0, 3.6), P(T0, 0)], "piezas": [
   {"que": "moldura", "x": [0, 3.6], "d": 0, "z": [12.75, 13.05], "sale": .1, "color": "arena_clara"}, H("campana", 1.2, 2.35, 13.75, 15.75, arriba="arco", marco_ancho=.18), {"que": "barandilla", "x": [1.1, 2.45], "d": -.45, "z": [13.7, 14.45], "color": "reja"}]},
  {"nombre": "torre por la derecha", "linea": [P(T1, 0), P(T1, 3.6)], "piezas": [
   {"que": "moldura", "x": [0, 3.6], "d": 0, "z": [12.75, 13.05], "sale": .1, "color": "arena_clara"}, H("campana", 1.2, 2.35, 13.75, 15.75, arriba="arco", marco_ancho=.18), {"que": "barandilla", "x": [1.1, 2.45], "d": -.45, "z": [13.7, 14.45], "color": "reja"}]}],
 "sueltos": [
  {"que": "reloj", "sitio": P(13.42, 0), "z": 11.0, "radio": .7, "rumbo": 151, "color": "esfera", "nota": "esfera blanca con numeros romanos negros y dos aros crema alrededor. Queda detras de la copa de la palmera"},
  {"que": "campana", "sitio": P(13.62, .5), "z": [14.4, 15.4], "ancho": .8, "largo": .8, "rumbo": 61, "color": "campana"},
  {"que": "cruz", "sitio": P(13.42, 1.8), "z": [18.9, 20.2], "ancho": .5, "rumbo": 151, "color": "reja", "nota": "de hierro fino, con una veleta"},
  {"que": "toldo de vela", "sitio": [1373.0, 1804.0], "z": [4.2, 4.35], "ancho": 13, "largo": 10, "rumbo": 330, "color": "toldo", "nota": "vela gris claro tensada entre cuatro postes negros inclinados"}, {"que": "toldo de vela", "sitio": [1366.0, 1797.0], "z": [3.6, 3.75], "ancho": 9, "largo": 11, "rumbo": 330, "color": "toldo"}],
 "plantas": [
  {"que": "palmera canaria", "sitio": [1347.9, 1798.0], "alto": 10.3, "copa": 3.8, "nota": "tronco de 60 cm con escamas, copa muy ancha. Tapa media fachada"},
  {"que": "palmera canaria", "sitio": [1353.3, 1802.1], "alto": 10.5, "copa": 3.6, "nota": "delante de la torre: tapa el reloj desde el centro de la plaza"}],
 "suelo": [{"que": "plaza", "poligono": [[1339.9, 1799.0], [1354.0, 1806.6], [1360.0, 1815.0], [1378.0, 1822.0], [1381.0, 1800.0], [1367.0, 1790.0], [1358.0, 1782.0], [1347.0, 1776.0]], "color": "losa_gris", "dibujo": "losas de piedra pulida de 60 x 30 cm, grises con otras pardas y ocres salteadas"}],
 "carteles": [],
 "vistas": [
  {"desde": [1357.2, 1780.8], "rumbo": 336, "cabeceo": -10, "campo": 60, "ojo": 1.6, "se_ve": "la fachada entera desde la plaza, con las dos palmeras y la torre a la derecha"},
  {"desde": [1324.2, 1811.8], "rumbo": 105, "cabeceo": -8, "campo": 75, "ojo": 2.35, "se_ve": "el costado liso, desde la calle de atras"},
  {"desde": [1337.5, 1835.1], "rumbo": 159, "cabeceo": -10, "campo": 75, "ojo": 2.35, "se_ve": "la parte de atras, en escalones, y la torre asomando"}],
 "fotos": [
  {"ruta": "miradas/bajado/commons/fotos/Iglesia de San Pedro Apóstol en San Pedro del Pinatar 06.jpg", "de": "Wikimedia Commons, CC BY 4.0, 2024", "sirve_para": "la fachada y el porton"},
  {"ruta": "miradas/bajado/commons/fotos/Iglesia de San Pedro Apóstol en San Pedro del Pinatar 08.jpg", "de": "Wikimedia Commons, CC BY 4.0, 2024", "sirve_para": "el reloj, las ondas del remate y el arco de la campana"}],
 "sin_dato": ["la altura exacta del reloj: 11 m, a ojo por la foto 08", "los costados y la parte de atras van en cajas sencillas"]
}
json.dump(f, open(_RAIZ + "/datos/sitios/iglesia_san_pedro.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
