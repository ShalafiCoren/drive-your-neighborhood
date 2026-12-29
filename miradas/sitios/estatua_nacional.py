# -*- coding: utf-8 -*-
"""La estatua de la rotonda de la entrada a San Javier: un hombre de bronce que tira de un disco enorme. Ficha sencilla."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from torre_ribera_piezas import escribe, r2

CX, CY, R = -3707.6, 172.3, 23.2
SO = math.radians(225)                                             # hacia donde sube el disco
E = [-3705.0, 176.8]


def punto(g, r=R):
    a = math.radians(g)
    return [r2(CX + r * math.cos(a)), r2(CY + r * math.sin(a))]


def alto(g):                                                       # canto de arriba del disco, sobre el suelo de la rotonda
    return r2(1.75 + 1.45 * math.cos(math.radians(g) - SO))


aro = [[*punto(g), alto(g)] for g in range(0, 360, 30)]
escribe({
    "id": "estatua_nacional", "nombre": "El hombre que tira del disco", "tipo": "monumento", "zona": "lejos", "orden": 3, "seguro": 0.8,
    "sitio": [-3707.6, 176.0], "fincas": [], "sustituye": False,
    "inconfundible": "En medio de la rotonda, un hombre de bronce oscuro, altisimo, echado hacia atras con todo su peso: tira con cables blancos de un disco de hormigon enorme, como un plato de 46 metros medio levantado del suelo.",
    "colores": {"bronce": "#434d47", "disco": "#d2c5b3", "disco_debajo": "#8d8073", "cable": "#e9e9e6", "peana": "#dcd6ca", "tierra": "#cbb49e", "mata": "#46523c", "chevron": "#2d3a49", "blanco": "#eef0f0", "poste": "#8f959a"},
    "volumenes": [
        {"que": "cilindro", "nombre": "el disco, parte baja (rellena de tierra)", "centro": [CX, CY], "radio": R, "z": [0, .6], "color": "tierra", "nota": "de verdad es UN disco inclinado: ver sueltos, disco_inclinado"},
        {"que": "prisma", "nombre": "el disco, parte levantada (al suroeste, lisa)", "poligono": [punto(g) for g in range(165, 286, 15)], "z": [1.9, 3.2], "color": "disco", "nota": "por debajo queda hueco y en sombra"},
        {"que": "prisma", "nombre": "peana", "poligono": [[r2(E[0] - 2.1), r2(E[1] - 1.6)], [r2(E[0] + 1.6), r2(E[1] - 2.1)], [r2(E[0] + 2.1), r2(E[1] + 1.6)], [r2(E[0] - 1.6), r2(E[1] + 2.1)]], "z": [.6, 1.6], "color": "peana"}],
    "caras": [],
    "sueltos": [
        {"que": "disco_inclinado", "sitio": [CX, CY], "radio": R, "canto": .75, "color": "disco", "color_debajo": "disco_debajo", "borde_xyz": aro, "nota": "plato de hormigon liso, color arena. El borde del suroeste sube a 3,2 m sobre la tierra y el del nordeste casi la toca. Solo se ve el hormigon en el trozo levantado, de una punta a otra en linea recta; lo demas esta cubierto de grava y matas"},
        {"que": "linea_del_hormigon", "linea": [punto(165), punto(285)], "nota": "raya recta entre el hormigon liso (al suroeste) y la grava"},
        {"que": "estatua", "sitio": E, "z": [1.6, 8.0], "rumbo": 225, "color": "bronce", "nota": "hombre desnudo y delgado, de 6,4 m. Mira al suroeste, con los dos brazos estirados hacia el disco; el cuerpo, recto, se echa hacia atras (al nordeste) unos 25 grados; las piernas, un poco abiertas y dobladas, con los talones clavados",
         "partes": [{"que": "piernas", "z": [1.6, 4.9]}, {"que": "tronco", "z": [4.7, 7.0]}, {"que": "cabeza", "z": [7.1, 8.0]}, {"que": "brazos", "z": [6.0, 6.7], "largo": 2.6, "hacia": 225}]},
        *[{"que": "cable", "linea": [[r2(E[0] - 1.9), r2(E[1] - 1.9)], punto(g, R - 1.5)], "z": [6.3, alto(g)], "radio": .04, "color": "cable"} for g in (190, 207, 225, 243, 260)],
        *[{"que": "panel_de_flechas", "sitio": s, "rumbo": r, "tam": [2.2, .08, .7], "z": [.75, 1.45], "color": "chevron", "nota": "flechas blancas sobre azul oscuro, dos postes grises"} for s, r in (([-3686.5, 145.0], 150), ([-3681.0, 148.5], 145), ([-3676.0, 152.6], 140), ([-3691.8, 142.2], 158))]],
    "plantas": [{"que": "mata", "sitio": s, "alto": a, "copa": c} for s, a, c in (([-3696.7, 209.4], 5.0, 9.0), ([-3693.0, 199.3], 3.2, 5.0), ([-3682.3, 200.6], 4.6, 8.0), ([-3684.6, 190.9], 4.0, 6.4), ([-3674.5, 187.9], 4.2, 6.8), ([-3673.5, 175.3], 4.6, 8.0), ([-3720.7, 144.7], 4.4, 7.0), ([-3742.6, 169.9], 3.6, 6.0))],
    "suelo": [{"que": "tierra", "poligono": [[r2(-3707 + 43 * math.cos(math.radians(g))), r2(180 + 43 * math.sin(math.radians(g)))] for g in range(0, 360, 30)], "color": "tierra", "nota": "tierra rosada con grava y matojos secos; hace loma: el centro queda unos 2 m mas alto que la carretera"}],
    "carteles": [],
    "vistas": [{"desde": [-3665.0, 141.7], "rumbo": 318, "cabeceo": -6, "campo": 75, "ojo": 2.35, "se_ve": "el hombre de lado, echado hacia atras, con los cables hacia la izquierda y el borde levantado del disco"}, {"desde": [-3754.6, 150.0], "rumbo": 57.2, "cabeceo": -8, "campo": 75, "ojo": 2.35, "se_ve": "el disco por la parte levantada, con la sombra debajo; asoman la cabeza y los brazos"}],
    "fotos": [],
    "nota": "Se modela mejor como un disco fino inclinado (borde_xyz) que con los volumenes, que solo dan el bulto.",
    "sin_dato": ["el nombre de la obra y su autor", "el alto justo de la estatua: medido desde 53 m, puede bailar medio metro", "foto libre: no hay"]
})
