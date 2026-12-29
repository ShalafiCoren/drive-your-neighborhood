# -*- coding: utf-8 -*-
"""Iglesia de San Francisco Javier, San Javier. Finca 0767101XG9806F. Ficha sencilla: la fachada de la plaza, la torre, las cupulas y la trasera."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from torre_ribera_piezas import escribe, largo, pano, r2, recorta

ND = [-2380.29, -1493.1]                                           # esquina de la derecha de la fachada (la de la torre)
A, D = (-.5626, -.8267), (-.8267, .5626)                           # a lo largo de la fachada (hacia el suroeste) y hacia dentro


def p(a, d):
    return [r2(ND[0] + A[0] * a + D[0] * d), r2(ND[1] + A[1] * a + D[1] * d)]


def caja(a0, a1, d0, d1):
    return [p(a0, d0), p(a1, d0), p(a1, d1), p(a0, d1)]


def octo(a, d, r):
    import math
    return [p(a + r * math.cos(math.radians(22.5 + 45 * k)), d + r * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]


def cara(nombre, a, b, piezas):
    L = largo(a, b)
    return {"nombre": nombre, "linea": [a, b], "piezas": recorta(piezas(L), L)}


def h(x0, x1, z0, z1, color, tipo="ventana", marco="moldura", **mas):
    return dict({"que": "hueco", "tipo": tipo, "x": [r2(x0), r2(x1)], "d": -.03, "z": [z0, z1], "color": color, "marco": marco, "marco_ancho": .18}, **mas)


def fachada(L):                                                    # izquierda = suroeste; la torre, a la derecha
    o = [pano(0, L, 0, .7, "zocalo", sale=.05)] + [pano(x, x + .55, .7, z, "moldura", sale=.12, nota="pilastra") for x, z in ((0, 12.0), (5.4, 13.4), (12.9, 13.4), (L - .55, 12.0))]
    o += [pano(0, L, 6.3, 6.6, "moldura", sale=.15, nota="cornisa con arquitos por debajo"), pano(0, 5.4, 11.7, 12.0, "moldura", sale=.2, nota="encima, una crestería de piquitos"), pano(5.4, 13.45, 13.1, 13.4, "moldura", sale=.2), pano(13.45, L, 11.7, 12.0, "moldura", sale=.2)]
    o += [h(8.05, 10.75, .1, 3.8, "puerta", "puerta", nota="puerta de madera de dos hojas, muy alta, con clavos"), {"que": "triangulo", "x": [7.5, 11.3], "d": -.2, "z": [3.95, 5.3], "color": "moldura", "nota": "fronton en punta con adornos"},
          {"que": "circulo", "x": 9.4, "d": -.12, "z": 8.6, "radio": 2.1, "color": "moldura", "nota": "gran aro de moldura con cuatro adornos"}, {"que": "circulo", "x": 9.4, "d": -.14, "z": 8.6, "radio": 1.55, "color": "pared"}, h(8.95, 9.85, 7.6, 9.6, "cristal", "hornacina", nota="hueco de medio punto con la imagen del santo"),
          h(2.65, 3.65, 9.0, 10.5, "escudo_rojo", "escudo"), h(14.8, 15.9, 8.6, 10.1, "escudo_gris", "escudo"), h(15.0, 15.5, 6.9, 7.4, "sombra"), {"que": "circulo", "x": 15.4, "d": -.1, "z": 13.6, "radio": .75, "color": "moldura"}, {"que": "circulo", "x": 15.4, "d": -.14, "z": 13.6, "radio": .55, "color": "reloj", "nota": "reloj gris oscuro"},
          h(15.1, 15.7, 12.2, 12.8, "sombra"), pano(13.0, L, 16.2, 16.5, "moldura", sale=.25), h(14.75, 16.15, 17.4, 20.2, "sombra", "arco", nota="arco de medio punto con la campana y barandilla"), pano(13.0, 13.5, 16.5, 21.0, "moldura", sale=.1), pano(L - .5, L, 16.5, 21.0, "moldura", sale=.1), pano(12.8, L + .2, 21.0, 21.6, "moldura", sale=.45, nota="cornisa volada")]
    return o


ladr = lambda L, z: [pano(0, .9, 0, z, "ladrillo", sale=.03, nota="esquina de ladrillo dentada"), pano(L - .9, L, 0, z, "ladrillo", sale=.03, nota="esquina de ladrillo dentada"), pano(0, L, 0, .7, "ladrillo", sale=.03)]
escribe({
    "id": "iglesia_san_javier", "nombre": "La iglesia de San Javier", "tipo": "iglesia", "zona": "lejos", "orden": 1, "seguro": 0.76,
    "sitio": [-2403.0, -1488.0], "fincas": ["0767101XG9806F"], "sustituye": True,
    "inconfundible": "La iglesia de la plaza: fachada ancha color crema con molduras color melocotón, un aro grande con el santo sobre la puerta, dos escudos, una cruz arriba y, a la derecha, una torre de campanas de 23 metros; detras asoman dos cúpulas de teja roja.",
    "colores": {"pared": "#e9dfc6", "moldura": "#e3b994", "zocalo": "#d3bfa0", "puerta": "#925f40", "teja": "#c9653f", "teja_vieja": "#b99a78", "ladrillo": "#b09583", "crema": "#efe7d8", "sombra": "#4a4540", "cristal": "#7d8a92", "reloj": "#4d5358", "escudo_rojo": "#8f4a35", "escudo_gris": "#8a7c62", "hierro": "#2d2c2c", "madera": "#8a6a48"},
    "volumenes": [
        {"que": "prisma", "nombre": "cuerpo de la fachada", "poligono": caja(5.0, 18.06, 0, 1.0), "z": [0, 12.0], "color": "pared"},
        {"que": "prisma", "nombre": "remate del medio", "poligono": caja(4.6, 12.7, 0, .8), "z": [12.0, 13.4], "color": "pared", "nota": "a los lados baja en escalon, con una bola"},
        {"que": "prisma", "nombre": "torre, primer cuerpo", "poligono": caja(0, 5.1, 0, 5.0), "z": [0, 16.5], "color": "pared"},
        {"que": "prisma", "nombre": "torre, campanas", "poligono": caja(.35, 4.75, .35, 4.65), "z": [16.5, 21.5], "color": "pared", "nota": "un arco en cada cara"},
        {"que": "piramide", "nombre": "tejado de la torre", "poligono": caja(-.2, 5.3, -.2, 5.2), "z": [21.5, 22.6], "color": "teja", "nota": "bajo, de teja; encima, un pinaculo de 1,2 m y una veleta"},
        {"que": "dos_aguas", "nombre": "nave", "poligono": caja(4.4, 13.6, 1.0, 26.5), "z": [10.4, 12.0], "cumbrera": [p(9, 1.0), p(9, 26.5)], "color": "teja_vieja"},
        {"que": "prisma", "nombre": "paredes de la nave", "poligono": caja(4.4, 13.6, 1.0, 26.5), "z": [0, 10.4], "color": "crema"},
        {"que": "prisma", "nombre": "capillas de los lados", "poligono": caja(0, 18.06, 5.0, 26.5), "z": [0, 7.6], "color": "crema", "techo": "teja_vieja"},
        {"que": "dos_aguas", "nombre": "crucero", "poligono": caja(0, 18.06, 26.5, 35.5), "z": [11.2, 12.6], "cumbrera": [p(0, 31), p(18.06, 31)], "color": "teja_vieja"},
        {"que": "prisma", "nombre": "paredes del crucero", "poligono": caja(0, 18.06, 26.5, 35.5), "z": [0, 11.2], "color": "crema"},
        {"que": "prisma", "nombre": "tambor de la cupula grande", "poligono": octo(9.2, 30.6, 6.0), "z": [11.2, 13.9], "color": "crema"},
        {"que": "cupula", "nombre": "cupula grande, de teja roja", "centro": p(9.2, 30.6), "radio": 5.9, "z": [13.9, 17.0], "color": "teja", "nota": "ocho gajos rebajados; encima, una linterna crema de 1,8 m y una cruz de hierro"},
        {"que": "cilindro", "nombre": "linterna de la cupula", "centro": p(9.2, 30.6), "radio": .45, "z": [17.0, 18.8], "color": "crema"},
        {"que": "prisma", "nombre": "cuerpo de detras", "poligono": caja(5.6, 12.6, 35.5, 43.2), "z": [0, 8.2], "color": "crema", "techo": "teja_vieja"},
        {"que": "prisma", "nombre": "camarin de ocho caras", "poligono": octo(9.1, 40.2, 2.9), "z": [8.2, 10.6], "color": "crema", "nota": "una ventanita de arco en cada cara"},
        {"que": "cupula", "nombre": "cupula pequena de teja roja", "centro": p(9.1, 40.2), "radio": 2.8, "z": [10.6, 12.2], "color": "teja"},
        {"que": "prisma", "nombre": "ala baja de detras, suroeste", "poligono": caja(12.6, 18.06, 35.5, 43.2), "z": [0, 5.6], "color": "crema", "techo": "teja_vieja"},
        {"que": "prisma", "nombre": "ala baja de detras, nordeste", "poligono": caja(1.5, 5.6, 35.5, 43.2), "z": [0, 5.0], "color": "crema", "techo": "teja_vieja"}],
    "caras": [cara("fachada (mira a la plaza, al sureste)", p(18.06, 0), p(0, 0), fachada),
              cara("detras, el cuerpo del medio", p(5.6, 43.2), p(12.6, 43.2), lambda L: ladr(L, 7.9) + [pano(.9, L - .9, z, z + .12, "ladrillo", sale=.02) for z in (2.0, 3.6, 5.2, 6.8)] + [h(3.1, 3.9, 4.2, 5.4, "cristal", "ovalo", "ladrillo"), h(2.9, 3.9, 1.4, 2.6, "cristal", "ventana", "ladrillo", nota="con reja")]),
              cara("detras, ala baja del suroeste", p(12.6, 43.2), p(18.06, 43.2), lambda L: [pano(0, L, 0, .7, "ladrillo", sale=.03), h(.2, 1.1, .1, 2.3, "madera", "puerta", "crema"), h(2.4, 3.1, 2.2, 3.3, "cristal", "ventana", "crema"), pano(0, L, 5.3, 5.6, "teja_vieja", sale=.4, nota="alero de teja")]),
              cara("costado suroeste, el brazo del crucero", p(18.06, 35.5), p(18.06, 26.5), lambda L: ladr(L, 11.0) + [h(3.9, 5.1, 7.6, 10.0, "cristal", "arco", "ladrillo", nota="vidriera de medio punto metida en un recuadro de ladrillo")])],
    "sueltos": [
        {"que": "cruz", "sitio": p(8.65, .4), "z": [13.4, 15.4], "color": "moldura", "nota": "cruz de piedra con puntas de trebol"}, {"que": "pinaculo", "sitio": p(2.55, 2.5), "z": [22.6, 23.8], "color": "moldura"}, {"que": "veleta", "sitio": p(2.55, 2.5), "z": [23.8, 24.8], "color": "hierro"},
        {"que": "cruz", "sitio": p(9.2, 30.6), "z": [18.8, 20.0], "color": "hierro"},
        {"que": "jardinera", "poligono": [p(16.5, -2.0), p(12.4, -2.0), p(12.4, -8.5), p(16.5, -8.5)], "alto": .5, "color": "crema"}, {"que": "jardinera", "poligono": [p(5.4, -2.0), p(1.0, -2.0), p(1.0, -8.5), p(5.4, -8.5)], "alto": .5, "color": "crema"}],
    "plantas": [{"que": "palmera_baja", "sitio": p(15.2, -3.6), "alto": 6.0}, {"que": "palmera_baja", "sitio": p(13.6, -5.0), "alto": 4.2}, {"que": "palmera_baja", "sitio": p(3.6, -3.6), "alto": 4.6}, {"que": "palmera_baja", "sitio": p(1.4, -4.6), "alto": 6.0}],
    "suelo": [{"que": "plaza", "poligono": [p(20, 0), p(-2, 0), p(-2, -26), p(20, -26)], "color": "#b9aea2", "nota": "losa de piedra gris y rosada, con dos tiras color miel que van a la puerta"}], "carteles": [],
    "vistas": [{"desde": p(9.6, -27.0), "rumbo": 304, "cabeceo": -10, "campo": 60, "ojo": 1.6, "se_ve": "la fachada entera, de frente", "foto": "miradas/bajado/commons/fotos/Iglesia San Francisco Javier.jpg"}, {"desde": [-2440.1, -1474.1], "rumbo": 101.8, "cabeceo": -8, "campo": 75, "ojo": 2.35, "se_ve": "la trasera: esquinas de ladrillo y las dos cupulas rojas"}],
    "fotos": [{"ruta": "miradas/bajado/commons/fotos/Iglesia San Francisco Javier.jpg", "de": "Wikimedia Commons, 2016", "sirve_para": "la fachada y la torre: es la que hay que clavar"}],
    "nota": "Los altos de la fachada salen de la foto, con la anchura del Catastro (18,06 m) por regla; los de detras, de una vista de calle.",
    "sin_dato": ["los dos costados largos: solo se han visto a trozos", "el reparto de las capillas del lado suroeste (tres tejados sueltos en la foto aerea)"]
})
