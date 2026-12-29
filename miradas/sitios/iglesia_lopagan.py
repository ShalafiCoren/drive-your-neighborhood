import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
# -*- coding: utf-8 -*-
import json
import math

TORRE = [[1624.25, -401.4], [1626.68, -404.55], [1623.1, -407.3], [1620.68, -404.15]]
OCTO = [[1624.41, -403.03], [1625.11, -403.94], [1624.97, -405.08], [1624.06, -405.79], [1622.92, -405.65], [1622.21, -404.74], [1622.36, -403.59], [1623.27, -402.89]]
AGUJA, TAMBOR = [1623.67, -404.34], [1605.3, -409.6]
PORTICO = [[1625.09, -400.76], [1619.38, -393.33], [1617.59, -394.71], [1623.3, -402.13]]
NAVE = [[1600.01, -407.92], [1607.45, -402.4], [1616.6, -395.5], [1618.4, -397.2], [1621.1, -400.2], [1621.2, -403.6], [1620.68, -404.15], [1622.69, -406.77], [1607.69, -418.14]]
ALTO = [[1603.2, -407.6], [1616.6, -397.4], [1618.5, -397.3], [1621.0, -400.1], [1620.9, -403.3], [1621.2, -406.0], [1608.6, -416.0], [1605.2, -414.6]]


def crece(p, d):
    cx, cy = sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p)
    return [[round(a + d * (a - cx) / math.dist((a, b), (cx, cy)), 2), round(b + d * (b - cy) / math.dist((a, b), (cx, cy)), 2)] for a, b in p]


V = lambda x0, x1, z0, z1, **k: dict({"que": "hueco", "tipo": "vidriera", "x": [x0, x1], "d": .15, "z": [z0, z1], "color": "vidrio", "marco": "reja", "marco_ancho": .05}, **k)

f = {
 "id": "iglesia_lopagan", "nombre": "La iglesia de Lo Pagán", "tipo": "iglesia", "zona": "lejos", "orden": 1, "seguro": 0.92,
 "sitio": [1613.0, -405.0], "fincas": ["4777102XG9847F"], "sustituye": True,
 "inconfundible": "Una torre cuadrada de piedra beige, muy lisa, con un reloj blanco redondo y acabada en una punta de ocho lados con una cruz negra enorme; a su lado, la fachada crema con tres arcos (el del centro, más alto) y un mosaico dentro.",
 "colores": {"crema": "#e8d9c6", "piedra": "#d0c1ae", "banda": "#b9ab9c", "aguja": "#dccfbe", "teja": "#b79577", "puerta": "#4a2a22", "reja": "#2d3134", "vidrio": "#3c4a52", "hierro": "#23262a", "esfera": "#f3f3ee", "escalon": "#d9c39e", "fondo_portico": "#cdbba6",
             "losa_gris": "#9fb0ba", "losa_azul": "#6f828c", "losa_naranja": "#cfa588", "mosaico_cielo": "#c9ccc0", "mosaico_tierra": "#6b5138", "sombra": "#6d6258"},
 "volumenes": [
  {"que": "prisma", "nombre": "torre", "poligono": TORRE, "z": [0, 16.9], "color": "piedra", "acabado": "chapada de losas de arenisca de 1,2 x 0,5 m, en hiladas, con la junta fina y mas oscura"},
  {"que": "prisma", "nombre": "zocalo de la torre", "poligono": crece(TORRE, .12), "z": [0, .95], "color": "piedra"},
  {"que": "prisma", "nombre": "campanario", "poligono": OCTO, "z": [16.9, 20.95], "color": "aguja", "nota": "ocho lados; en cada uno, un hueco negro alto. Va centrado sobre la torre y deja un borde de medio metro alrededor"},
  {"que": "piramide", "nombre": "punta", "poligono": crece(OCTO, .06), "cima": AGUJA, "z": [20.95, 25.0], "color": "aguja", "nota": "ocho lados, lisa, del mismo crema"},
  {"que": "prisma", "nombre": "nave", "poligono": NAVE, "z": [0, 12.6], "color": "crema", "techo": "banda"},
  {"que": "prisma", "nombre": "nave, cuerpo de arriba", "poligono": ALTO, "z": [12.6, 14.1], "color": "crema", "nota": "por delante asoma detras del portico como una pared baja en tres paños, con dos rayas de moldura bajo la teja"},
  {"que": "cuatro_aguas", "nombre": "tejado de la nave", "poligono": ALTO, "z": [14.1, 15.3], "cumbrera": [[1606.5, -410.3], [1615.8, -403.0]], "color": "crema", "teja": "teja", "alero": .3, "nota": "teja curva; las bocas asoman en fila por el borde"},
  {"que": "prisma", "nombre": "mirador de las vidrieras", "poligono": [[1607.45, -402.4], [1607.76, -400.83], [1615.04, -395.24], [1616.67, -395.41]], "z": [5.4, 12.6], "color": "crema", "nota": "cuerpo que vuela 1,2 m sobre el costado del noroeste, desde el primer piso, con las dos puntas en chaflan"},
  {"que": "cilindro", "nombre": "tambor", "centro": TAMBOR, "radio": 2.2, "z": [12.7, 16.8], "color": "crema"},
  {"que": "cono", "nombre": "tejado del tambor", "centro": TAMBOR, "radio": 2.45, "radio_arriba": .15, "z": [16.75, 17.8], "color": "teja", "teja": "teja", "nota": "muy tendido, con las bocas de las tejas asomando en redondo"},
  {"que": "prisma", "nombre": "frente del portico, por encima de los arcos", "poligono": PORTICO, "z": [7.75, 9.9], "color": "crema", "techo": "teja"},
  {"que": "dos_aguas", "nombre": "tejadillo del portico", "poligono": crece(PORTICO, .25), "z": [9.9, 10.9], "cumbrera": [[1623.3, -402.13], [1617.59, -394.71]], "color": "crema", "teja": "teja", "alero": .3, "nota": "una sola agua, cae hacia la plaza. Bajo la teja, una moldura crema de 25 cm"},
  {"que": "prisma", "nombre": "suelo del portico", "poligono": [[1625.4, -401.1], [1619.7, -393.7], [1617.59, -394.71], [1623.3, -402.13]], "z": [0, 1.05], "color": "escalon"}],
 "caras": [
  {"nombre": "portico", "linea": [[1625.09, -400.76], [1619.38, -393.33]], "piezas": [
   {"que": "cuerpo", "nombre": "pilar", "x": [0, .8], "d": [0, .6], "z": [1.0, 7.75], "color": "crema"},
   {"que": "cuerpo", "nombre": "pilar", "x": [2.7, 3.25], "d": [0, .6], "z": [1.0, 7.75], "color": "crema"},
   {"que": "cuerpo", "nombre": "pilar", "x": [6.2, 6.8], "d": [0, .6], "z": [1.0, 7.75], "color": "crema"},
   {"que": "cuerpo", "nombre": "pilar", "x": [8.6, 9.37], "d": [0, .6], "z": [1.0, 7.75], "color": "crema"},
   {"que": "cuerpo", "nombre": "relleno sobre el arco pequeño", "x": [.8, 2.7], "d": [0, .6], "z": [6.55, 7.75], "color": "crema"},
   {"que": "cuerpo", "nombre": "relleno sobre el arco pequeño", "x": [6.8, 8.6], "d": [0, .6], "z": [6.55, 7.75], "color": "crema"},
   {"que": "arco", "x": [.8, 2.7], "d": .6, "z": [1.05, 5.65], "arriba": "arco", "color": "fondo_portico", "nota": "abierto: medio punto que arranca a 5,65 m; se ve el fondo, a 2,3 m"},
   {"que": "arco", "x": [3.25, 6.2], "d": .6, "z": [1.05, 5.95], "arriba": "arco", "color": "fondo_portico", "nota": "el alto: medio punto, clave a 7,5 m. Dentro se ve el mosaico"},
   {"que": "arco", "x": [6.8, 8.6], "d": .6, "z": [1.05, 5.65], "arriba": "arco", "color": "fondo_portico"},
   {"que": "moldura", "nombre": "capitel", "x": [-.05, .85], "d": 0, "z": [5.45, 5.85], "sale": .06, "color": "banda", "nota": "en los cuatro pilares: una faja de piedra gris de 40 cm, que rodea el pilar"},
   {"que": "moldura", "nombre": "capitel", "x": [2.65, 3.3], "d": 0, "z": [5.45, 5.85], "sale": .06, "color": "banda"},
   {"que": "moldura", "nombre": "capitel", "x": [6.15, 6.85], "d": 0, "z": [5.45, 5.85], "sale": .06, "color": "banda"},
   {"que": "moldura", "nombre": "capitel", "x": [8.55, 9.42], "d": 0, "z": [5.45, 5.85], "sale": .06, "color": "banda"}]},
  {"nombre": "fondo del portico", "linea": [[1623.3, -402.13], [1617.59, -394.71]], "piezas": [
   {"que": "hueco", "tipo": "puerta", "x": [3.35, 6.2], "d": 0, "z": [1.05, 4.5], "color": "puerta", "marco": "banda", "marco_ancho": .25, "nota": "dos hojas de madera oscura con cuarterones"},
   {"que": "hueco", "tipo": "puerta", "x": [1.0, 2.35], "d": 0, "z": [1.05, 3.6], "color": "puerta", "marco": "banda", "marco_ancho": .2},
   {"que": "hueco", "tipo": "puerta", "x": [7.0, 8.35], "d": 0, "z": [1.05, 3.55], "color": "puerta", "marco": "banda", "marco_ancho": .2},
   {"que": "mosaico", "x": [2.65, 6.8], "d": 0, "z": [5.6, 8.4], "color": "mosaico_cielo", "marco": "banda", "marco_ancho": .1, "nota": "panel de azulejos: cielo claro arriba, rocas y barcas pardas abajo, y en el centro la Virgen del Carmen sobre el mar, en ocres y marrones"}]},
  {"nombre": "torre de frente", "linea": [[1626.68, -404.55], [1624.25, -401.4]], "piezas": [
   {"que": "hueco", "tipo": "campana", "x": [1.5, 2.45], "d": .3, "z": [14.3, 15.1], "color": "hierro", "nota": "ventana apaisada con lamas negras"},
   {"que": "hueco", "tipo": "saetera", "x": [1.75, 2.1], "d": .2, "z": [9.3, 11.35], "color": "hierro"},
   {"que": "hueco", "tipo": "saetera", "x": [1.75, 2.1], "d": .2, "z": [6.25, 8.4], "color": "hierro"},
   {"que": "hueco", "tipo": "saetera", "x": [1.75, 2.1], "d": .2, "z": [3.25, 5.35], "color": "hierro", "nota": "tres rajas verticales en fila, bajo el reloj"}]},
  {"nombre": "torre por el costado sureste", "linea": [[1623.1, -407.3], [1626.68, -404.55]], "piezas": [
   {"que": "hueco", "tipo": "campana", "x": [1.75, 2.7], "d": .3, "z": [14.3, 15.1], "color": "hierro"},
   {"que": "hueco", "tipo": "saetera", "x": [2.05, 2.4], "d": .2, "z": [9.3, 11.35], "color": "hierro"},
   {"que": "hueco", "tipo": "saetera", "x": [2.05, 2.4], "d": .2, "z": [6.25, 8.4], "color": "hierro"},
   {"que": "hueco", "tipo": "saetera", "x": [2.05, 2.4], "d": .2, "z": [3.25, 5.35], "color": "hierro", "nota": "igual que el frente, con otro reloj"}]},
  {"nombre": "costado noroeste, el mirador", "linea": [[1615.04, -395.24], [1607.76, -400.83]], "piezas": [
   V(.35, 1.15, 6.5, 10.4, arriba="arco"), V(2.0, 2.85, 6.5, 10.4, arriba="arco"), V(4.0, 4.9, 6.5, 10.4, arriba="arco"), V(5.95, 6.9, 6.5, 10.4, arriba="arco"),
   {"que": "moldura", "x": [0, 9.18], "d": 0, "z": [10.75, 11.0], "sale": .05, "color": "banda"},
   {"que": "moldura", "x": [0, 9.18], "d": 0, "z": [5.4, 6.0], "sale": .06, "color": "banda"}]},
  {"nombre": "costado noroeste, el bajo", "linea": [[1617.59, -394.71], [1607.45, -402.4]], "piezas": [
   V(6.6, 7.35, 1.7, 3.8), V(8.4, 9.15, 1.7, 3.8), V(10.4, 11.05, 1.7, 3.8)]},
  {"nombre": "costado noroeste, la parte de atras", "linea": [[1607.45, -402.4], [1600.01, -407.92]], "piezas": [
   V(1.6, 1.95, 5.75, 9.6),
   {"que": "hueco", "tipo": "ventana", "x": [5.0, 5.95], "d": .2, "z": [8.75, 10.6], "arriba": "arco", "color": "vidrio", "marco": "reja", "marco_ancho": .06},
   {"que": "hueco", "tipo": "ventana", "x": [8.05, 8.95], "d": .2, "z": [8.75, 10.6], "arriba": "arco", "color": "vidrio", "marco": "reja", "marco_ancho": .06},
   {"que": "hueco", "tipo": "ventana", "x": [5.1, 5.95], "d": .2, "z": [5.8, 7.8], "color": "vidrio", "marco": "reja", "marco_ancho": .06},
   {"que": "hueco", "tipo": "ventana", "x": [8.05, 9.0], "d": .2, "z": [5.75, 7.7], "color": "vidrio", "marco": "reja", "marco_ancho": .06},
   {"que": "moldura", "x": [0, 9.26], "d": 0, "z": [10.7, 10.95], "sale": .05, "color": "banda"},
   {"que": "moldura", "x": [0, 9.26], "d": 0, "z": [5.2, 5.75], "sale": .05, "color": "banda"},
   {"que": "barandilla", "x": [0, 9.26], "d": .1, "z": [12.7, 13.3], "color": "reja", "nota": "dos tubos finos sobre el peto, de punta a punta"}]}],
 "sueltos": [
  {"que": "reloj", "sitio": [1625.47, -402.97], "z": 13.0, "radio": .62, "rumbo": 52, "color": "esfera", "nota": "esfera blanca con numeros negros y aro negro de 6 cm; marca cualquier hora"},
  {"que": "reloj", "sitio": [1624.9, -405.92], "z": 13.0, "radio": .62, "rumbo": 142, "color": "esfera", "nota": "el mismo reloj, en el costado"},
  {"que": "cruz", "sitio": AGUJA, "z": [25.4, 29.0], "ancho": 1.4, "rumbo": 52, "color": "hierro", "nota": "de hierro negro, con los brazos abiertos en la punta; debajo, dos bolas y una veleta fina con las letras de los vientos"},
  {"que": "cruz", "sitio": TAMBOR, "z": [17.8, 18.8], "ancho": .5, "rumbo": 52, "color": "hierro"}] + [
  {"que": "hueco", "sitio": [round(AGUJA[0] + 1.42 * math.sin(math.radians(a)), 2), round(AGUJA[1] + 1.42 * math.cos(math.radians(a)), 2)], "z": [19.2, 20.7], "ancho": .5, "rumbo": a, "color": "hierro", "nota": "hueco del campanario, abierto"} for a in range(7, 367, 45)] + [
  {"que": "ventana", "sitio": [round(TAMBOR[0] + 2.2 * math.sin(math.radians(a)), 2), round(TAMBOR[1] + 2.2 * math.cos(math.radians(a)), 2)], "z": [16.05, 16.5], "ancho": .4, "rumbo": a, "color": "vidrio", "nota": "cuadradita, justo bajo la teja del tambor"} for a in range(0, 360, 24)] + [
  {"que": "reja", "linea": [[1627.4, -401.3], [1620.7, -393.6]], "alto": 2.2, "color": "reja", "nota": "verja negra de barrotes acabados en punta; en el centro, puerta de dos hojas con el borde de arriba en arco, hasta 2,7 m"},
  {"que": "farola", "sitio": [1631.4, -405.4], "alto": 3.6, "color": "reja", "nota": "negra, de hierro fundido, con un farol de cuatro caras. Hay varias alrededor"},
  {"que": "jardinera", "sitio": [1629.9, -407.0], "z": [0, .8], "ancho": 1.5, "largo": 1.5, "rumbo": 52, "color": "puerta", "nota": "cajon de tablas marrones con un arbol pequeño"}],
 "plantas": [
  {"que": "palmera washingtonia", "sitio": [1623.8, -392.0], "alto": 13, "nota": "alta, tronco gris con restos de hojas; la copa pasa de la altura del portico"},
  {"que": "palmera washingtonia", "sitio": [1613.4, -391.2], "alto": 9.5}, {"que": "palmera washingtonia", "sitio": [1610.6, -393.0], "alto": 9.5}, {"que": "palmera washingtonia", "sitio": [1607.6, -394.8], "alto": 10.5},
  {"que": "arbol podado", "sitio": [1600.6, -399.0], "alto": 6, "nota": "morera de sombra, podada a muñones: tronco grueso y brazos que acaban en bola, sin hojas en invierno"},
  {"que": "arbol podado", "sitio": [1594.4, -401.2], "alto": 6.5}],
 "suelo": [
  {"que": "plaza", "poligono": [[1620.0, -391.0], [1629.0, -387.0], [1634.0, -396.0], [1633.0, -408.0], [1628.0, -412.5], [1623.0, -407.5], [1626.8, -404.5], [1624.5, -401.0]], "color": "losa_gris", "dibujo": "losas de 40 x 20 cm revueltas: gris claro la mitad, gris azulado un tercio y el resto anaranjadas (losa_azul, losa_naranja)"},
  {"que": "escalinata", "linea": [[1626.9, -401.4], [1620.6, -393.4]], "peldaños": 6, "alto": 1.05, "fondo": 1.9, "color": "escalon", "nota": "de punta a punta del portico, dentro de la verja"}],
 "carteles": [],
 "vistas": [
  {"desde": [1636.0, -393.6], "rumbo": 242, "cabeceo": -12, "campo": 75, "ojo": 2.35, "se_ve": "la fachada entera: la torre a la izquierda y los tres arcos"},
  {"desde": [1657.2, -389.2], "rumbo": 254, "cabeceo": -12, "campo": 75, "ojo": 2.35, "se_ve": "la torre entera, con el reloj y la cruz, al fondo de la calle"},
  {"desde": [1584.0, -392.1], "rumbo": 115, "cabeceo": -8, "campo": 75, "ojo": 2.35, "se_ve": "el costado: las vidrieras altas, las palmeras, el tambor redondo y la punta de la torre"}],
 "fotos": [],
 "sin_dato": ["el costado del sureste, el de la calle peatonal: se ve de refilon, con tres pisos de ventanas en arco", "no hay foto libre de esta iglesia", "cuantas ventanitas tiene el tambor: se ven siete por un lado"]
}
json.dump(f, open(_RAIZ + "/datos/sitios/iglesia_lopagan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
