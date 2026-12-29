# -*- coding: utf-8 -*-
"""La puerta de la Academia General del Aire. Solo lo que se ve desde la calle, de dos fotos libres. Ficha sencilla."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from torre_ribera_piezas import escribe, pano, r2

X, Y = 45.0, -2970.0                                               # sitio de la lista; el rumbo de la puerta no se sabe


def q(x, y):
    return [r2(X + x), r2(Y + y)]


def caja(x0, x1, y0, y1):
    return [q(x0, y0), q(x1, y0), q(x1, y1), q(x0, y1)]


monolito = [pano(0, 5.2, 0, 1.0, "piedra", sale=.12, nota="zocalo de sillares de piedra gris"), pano(.55, 4.65, 3.05, 3.65, "cartela", sale=.05, nota="tira de losa gris con letras de metal oscuro"),
            {"que": "rotulo", "x": [.75, 4.45], "d": -.08, "z": [3.2, 3.52], "texto": "TODO POR LA PATRIA", "color": "letra"},
            {"que": "hueco", "tipo": "hornacina", "x": [1.85, 3.35], "d": .1, "z": [.9, 2.9], "color": "sombra", "marco": "blanco", "nota": "arriba acaba en medio punto; dentro, la estatua blanca"},
            {"que": "hueco", "tipo": "emblema", "x": [2.2, 3.0], "d": -.05, "z": [3.75, 4.45], "color": "letra", "marco": "blanco", "nota": "placa oscura con el aguila de la academia"}]
letrero = [pano(0, 7.2, 0, .95, "piedra", sale=.1), pano(.3, 6.9, 1.35, 2.75, "cartela", sale=.03, nota="losas grises verticales"),
           {"que": "rotulo", "x": [.55, 5.2], "d": -.06, "z": [2.1, 2.55], "texto": "ACADEMIA GENERAL", "color": "letra"}, {"que": "rotulo", "x": [1.9, 4.1], "d": -.06, "z": [1.5, 1.95], "texto": "DEL AIRE", "color": "letra"},
           {"que": "hueco", "tipo": "emblema", "x": [5.55, 6.6], "d": -.05, "z": [1.5, 2.65], "color": "letra", "marco": "cartela", "nota": "aguila con corona, de metal oscuro"},
           {"que": "cuerpo", "x": [.2, 7.0], "d": [-.55, 0], "z": [.42, .52], "color": "banco", "nota": "banco corrido de piedra sobre patas cuadradas"}, pano(0, 7.2, 3.05, 3.3, "teja", sale=.2, nota="una fila de teja curva roja, como un alero")]
escribe({
    "id": "academia", "nombre": "La puerta de la Academia del Aire", "tipo": "puerta", "zona": "lejos", "orden": 1, "seguro": 0.45,
    "sitio": [X, Y], "fincas": [], "sustituye": False,
    "inconfundible": "En medio de la entrada, un muro blanco con dos bolas de piedra arriba, el letrero TODO POR LA PATRIA y una estatua blanca de un joven en una hornacina; a los lados, barreras rojas y blancas, y detras edificios blancos con teja roja. Al lado, un muro blanco con teja y letras grandes: ACADEMIA GENERAL DEL AIRE.",
    "colores": {"blanco": "#f1eeea", "piedra": "#9c9186", "cartela": "#b9b4ab", "letra": "#3d4644", "sombra": "#dcd8d2", "teja": "#b9634a", "banco": "#b3a894", "remate": "#a59b8e", "barrera_roja": "#c8402f", "seto": "#3f5a33", "cristal": "#5c666b", "bordillo": "#b7a79a"},
    "volumenes": [
        {"que": "prisma", "nombre": "muro de la entrada", "poligono": caja(-2.6, 2.6, 0, .9), "z": [0, 3.7], "color": "blanco"},
        {"que": "prisma", "nombre": "remate en curva del medio", "poligono": caja(-1.2, 1.2, 0, .9), "z": [3.7, 4.6], "color": "blanco", "nota": "sube en curva suave a los dos lados, con una cornisa gris de 12 cm"},
        {"que": "prisma", "nombre": "pilar izquierdo", "poligono": caja(-2.75, -2.0, -.05, .95), "z": [0, 3.95], "color": "blanco"}, {"que": "prisma", "nombre": "pilar derecho", "poligono": caja(2.0, 2.75, -.05, .95), "z": [0, 3.95], "color": "blanco"},
        {"que": "cilindro", "nombre": "bola izquierda (esfera de 55 cm)", "centro": q(-2.38, .45), "radio": .28, "z": [4.05, 4.6], "color": "remate"}, {"que": "cilindro", "nombre": "bola derecha (esfera de 55 cm)", "centro": q(2.38, .45), "radio": .28, "z": [4.05, 4.6], "color": "remate"},
        {"que": "prisma", "nombre": "muro del letrero", "poligono": caja(-16.0, -8.8, 0, .4), "z": [0, 3.1], "color": "blanco", "nota": "en la foto hace una curva suave hacia dentro; va al lado de la entrada, el sitio exacto no se sabe"}],
    "caras": [{"nombre": "muro de la entrada", "linea": [q(-2.6, 0), q(2.6, 0)], "piezas": monolito}, {"nombre": "muro del letrero", "linea": [q(-16.0, 0), q(-8.8, 0)], "piezas": letrero}],
    "sueltos": [
        {"que": "estatua", "sitio": q(0, -.15), "z": [.5, 2.75], "color": "blanco", "nota": "joven de pie, de marmol blanco, con un brazo doblado sobre la cabeza, sobre un pedestal blanco pequeno"},
        {"que": "barrera", "linea": [q(-2.8, .5), q(-6.6, .5)], "z": [.95, 1.05], "color": "blanco", "nota": "a rayas rojas y blancas, con poste naranja"}, {"que": "barrera", "linea": [q(2.8, .5), q(6.6, .5)], "z": [.95, 1.05], "color": "blanco", "nota": "a rayas rojas y blancas, con poste naranja"},
        {"que": "senal", "sitio": q(1.2, -2.2), "tipo": "alto", "alto": 1.7, "nota": "disco blanco de borde rojo con una barra negra"},
        {"que": "marquesina", "sitio": q(4.6, 1.0), "tam": [3.2, 2.4, .15], "z": [2.7, 2.85], "color": "blanco", "nota": "techo fino sobre postes, donde paran los coches"}],
    "plantas": [{"que": "macizo", "sitio": q(-2.2, -1.8), "alto": .9, "copa": 3.6, "nota": "agapantos verdes"}, {"que": "cactus", "sitio": q(-1.9, -.6), "alto": 1.7}, {"que": "cactus", "sitio": q(1.6, -.7), "alto": 1.9, "nota": "de brazos, como un candelabro"}],
    "suelo": [{"que": "isleta", "poligono": [q(-5.2, -2.4), q(-3.4, -3.6), q(2.4, -3.4), q(3.4, -1.8), q(2.9, .4), q(-3.0, .4)], "color": "bordillo", "nota": "jardin con bordillo de piedra delante del muro; alrededor, asfalto con rayas blancas"}],
    "carteles": [{"texto": "TODO POR LA PATRIA"}, {"texto": "ACADEMIA GENERAL DEL AIRE"}],
    "vistas": [{"desde": q(3.2, -11.0), "rumbo": 344, "cabeceo": 2, "campo": 50, "ojo": 1.6, "se_ve": "el muro con la estatua y, detras, los edificios blancos de teja roja", "foto": "miradas/bajado/commons/fotos/Academia General del Aire.JPG"}],
    "fotos": [{"ruta": "miradas/bajado/commons/fotos/Academia General del Aire.JPG", "de": "Wikimedia Commons", "sirve_para": "el muro de la entrada, entero"}, {"ruta": "miradas/bajado/commons/fotos/Inscripción AGA.JPG", "de": "Wikimedia Commons", "sirve_para": "el muro del letrero, con el banco de piedra"}],
    "nota": "Los tamanos salen de las fotos, comparando con la altura de una puerta y de una barrera: son aproximados. Detras, solo un fondo: pabellones blancos de dos plantas con teja roja.",
    "sin_dato": ["el sitio exacto y el rumbo de la puerta: aqui la foto aerea oficial esta borrosa a proposito y no hay vista de calle", "los aviones expuestos: no hay foto libre que los ensene", "donde cae el muro del letrero respecto a la entrada"]
})
