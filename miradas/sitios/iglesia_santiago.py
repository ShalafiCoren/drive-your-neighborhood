# -*- coding: utf-8 -*-
"""Iglesia de Santiago Apostol, La Ribera (1975). Finca 3457302XG9835G. Ficha sencilla."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from torre_ribera_piezas import escribe, largo, pano, r2, recorta

T1, T2, T3, T4 = [282.18, -2417.58], [284.9, -2419.06], [282.42, -2423.62], [279.7, -2422.14]              # la torre: tabla de 5,2 x 3,1 m
ALTO = 20.8


def cara(nombre, a, b, piezas):
    L = largo(a, b)
    return {"nombre": nombre, "linea": [a, b], "piezas": recorta(piezas(L), L)}


def h(x0, x1, z0, z1, color, tipo="ventana", marco="blanco", **mas):
    return dict({"que": "hueco", "tipo": tipo, "x": [r2(x0), r2(x1)], "d": -.02, "z": [z0, z1], "color": color, "marco": marco, "marco_ancho": .08}, **mas)


reja = "calado blanco: rayas y figuras blancas sobre fondo negro, como un dibujo"
portico = lambda L: [pano(0, L, 6.75, 7.9, "piedra", sale=.05, nota="dintel liso de piedra crema")] + [pano(x, x + .55, 0, 6.75, "piedra", sale=.05, nota="pilar plano, algo mas ancho arriba") for x in (0, 2.4, 5.2, L - .55)] + [
    {"que": "hueco", "tipo": "mosaico", "x": [1.0, 2.0], "d": 1.3, "z": [2.7, 6.6], "color": "mosaico", "marco": "piedra", "nota": "panel alto con la figura de Santiago y su cruz roja"},
    {"que": "hueco", "tipo": "puerta", "x": [.9, 2.1], "d": 1.3, "z": [.1, 2.6], "color": "madera", "marco": "madera"}, {"que": "hueco", "tipo": "puerta", "x": [5.9, 7.1], "d": 1.3, "z": [.1, 2.6], "color": "madera", "marco": "madera"},
    {"que": "barandilla", "x": [.55, 2.4], "d": .1, "z": [.1, 2.1], "color": "negro", "nota": "verja negra de dos hojas"}, {"que": "barandilla", "x": [5.75, 7.6], "d": .1, "z": [.1, 2.1], "color": "negro", "nota": "verja negra de dos hojas"}]
caras = [
    cara("a la avenida, ala este", [285.98, -2414.23], [279.25, -2410.82], lambda L: [pano(0, L, 6.55, 6.75, "gris", sale=.08), h(1.3, 6.6, 4.35, 5.75, "calado", "celosia", nota=reja), pano(0, L, 0, .6, "zocalo")]),
    cara("a la avenida, portico", [279.42, -2409.44], [271.35, -2407.99], portico),
    cara("a la avenida, ala oeste", [271.27, -2409.3], [264.51, -2410.34], lambda L: [pano(0, L, 6.55, 6.75, "gris", sale=.08), h(1.25, 5.6, 4.35, 5.6, "calado", "celosia", nota=reja), pano(0, L, 0, .6, "zocalo")]),
    cara("oeste", [264.51, -2410.34], [263.46, -2416.0], lambda L: [pano(0, L, 6.55, 6.75, "gris", sale=.08), h(1.1, 4.3, 4.5, 5.6, "lamas", "rejilla"), pano(0, L, 0, .7, "zocalo")]),
    cara("torre, cara ancha del reloj (mira al noroeste)", T1, T4, lambda L: [{"que": "circulo", "x": 2.3, "d": -.05, "z": 15.3, "radio": .55, "color": "reloj", "nota": "reloj blanco de numeros negros"}, h(.6, L - .3, 17.4, 20.1, "hueco_campanas", "hueco", nota="hueco de lado a lado: dos campanas negras en un marco de hierro y una cruz"),
         {"que": "cuerpo", "x": [.1, r2(L + .2)], "d": [-.75, 0], "z": [17.1, 17.4], "color": "blanco", "nota": "balcon volado"}, {"que": "barandilla", "x": [.1, r2(L + .2)], "d": -.7, "z": [17.4, 18.3], "color": "negro"}]),
    cara("torre, cara estrecha de las lamas (mira a la avenida)", T2, T1, lambda L: [h(.95, 2.1, z, z + 2.6, "lamas", "rejilla", nota="lamas blancas tumbadas") for z in (6.9, 9.7, 12.5)] + [h(.7, 2.4, 17.4, 20.1, "hueco_campanas", "hueco"), {"que": "cuerpo", "x": [.4, 2.7], "d": [-.75, 0], "z": [17.1, 17.4], "color": "blanco"}]),
    cara("casa parroquial, al paseo de peatones", [262.15, -2423.1], [258.82, -2441.07], lambda L: [h(a, b, .9, 2.4, "cristal", "ventana", "negro", nota="con reja negra") for a, b in ((1.4, 3.1), (4.0, 5.7), (8.6, 12.0), (13.0, 14.1))] + [h(6.8, 7.7, .1, 2.2, "madera", "puerta"), h(16.0, 17.2, .1, 2.2, "madera", "puerta")]
         + [h(a, b, 4.6, 5.8, "cristal", "ventana", nota="con toldo naranja pequeno") for a, b in ((4.6, 5.8), (9.0, 11.0), (13.2, 15.0))] + [pano(0, L, 0, .5, "zocalo"), pano(0, L, 3.4, 3.55, "gris", sale=.06)])]
escribe({
    "id": "iglesia_santiago", "nombre": "La iglesia de La Ribera (Santiago Apóstol)", "tipo": "iglesia", "zona": "lejos", "orden": 1, "seguro": 0.8,
    "sitio": [273.0, -2424.0], "fincas": ["3457302XG9835G"], "sustituye": True,
    "inconfundible": "Una iglesia blanca y moderna con portico alto de pilares de piedra crema y, encima, dos grandes cruces de Santiago rojas en lo alto de un poste; a su lado, una torre blanca y delgada, como una tabla de pie, con reloj, campanas y una tira de lamas.",
    "colores": {"blanco": "#f1efe9", "piedra": "#e6dcc8", "cruz": "#a8323a", "negro": "#2a2a2c", "gris": "#cfcac2", "zocalo": "#a89a8b", "calado": "#6e7072", "lamas": "#c9c5bd", "hueco_campanas": "#7f9cc0", "reloj": "#f4f3ef", "mosaico": "#7f8684", "madera": "#7a4a30", "cristal": "#59636a", "azotea": "#9b8a80", "poste": "#c9cdd2"},
    "volumenes": [
        {"que": "prisma", "nombre": "nave en abanico", "poligono": [[264.51, -2410.34], [271.27, -2409.3], [279.25, -2410.82], [285.98, -2414.23], [284.21, -2424.15], [281.04, -2422.33], [276.96, -2429.82], [266.3, -2427.8], [264.7, -2419.8], [263.46, -2416.0]], "z": [0, 6.75], "color": "blanco", "techo": "azotea"},
        {"que": "prisma", "nombre": "techo del portico", "poligono": [[271.27, -2409.6], [271.35, -2407.99], [279.42, -2409.44], [279.25, -2411.1]], "z": [6.75, 7.9], "color": "piedra", "nota": "debajo esta abierto: cuatro pilares planos y la pared del fondo a 1,3 m"},
        {"que": "prisma", "nombre": "cuerpo alto de detras", "poligono": [[268.01, -2432.79], [266.37, -2432.48], [267.18, -2427.95], [276.96, -2429.82], [276.17, -2434.39]], "z": [0, 9.2], "color": "blanco", "techo": "gris"},
        {"que": "prisma", "nombre": "capilla de detras", "poligono": [[276.17, -2434.39], [276.96, -2429.82], [281.04, -2422.33], [284.21, -2424.15], [282.18, -2435.57]], "z": [0, 7.8], "color": "blanco", "techo": "gris"},
        {"que": "prisma", "nombre": "torre", "poligono": [T1, T2, T3, T4], "z": [0, ALTO], "color": "blanco", "techo": "gris"},
        {"que": "prisma", "nombre": "casa parroquial, dos plantas", "poligono": [[262.15, -2423.1], [265.3, -2423.6], [267.18, -2427.95], [266.96, -2438.47], [266.21, -2442.5], [258.82, -2441.07]], "z": [0, 7.0], "color": "blanco", "techo": "gris"}],
    "caras": caras,
    "sueltos": [
        {"que": "poste", "sitio": [275.2, -2409.6], "z": [7.9, 12.0], "radio": .16, "color": "poste"},
        {"que": "cruz_de_santiago", "sitio": [274.1, -2409.4], "z": [9.0, 13.0], "tam": [2.0, .25, 4.0], "rumbo": 325, "color": "cruz", "nota": "cruz roja en forma de espada: tres brazos acabados en flor de lis y el de abajo en punta"},
        {"que": "cruz_de_santiago", "sitio": [276.3, -2409.7], "z": [9.0, 13.0], "tam": [2.0, .25, 4.0], "rumbo": 45, "color": "cruz", "nota": "la segunda, girada respecto a la primera; las dos se tocan por el poste"},
        {"que": "verja", "linea": [[286.3, -2411.6], [279.6, -2408.6]], "alto": 1.0, "color": "negro"}, {"que": "verja", "linea": [[271.2, -2407.4], [264.2, -2408.4]], "alto": 1.0, "color": "negro"}],
    "plantas": [{"que": "arbusto", "sitio": [283.6, -2411.4], "alto": 2.6}, {"que": "adelfa", "sitio": [285.4, -2412.2], "alto": 2.8, "flor": "blanca"}, {"que": "hibisco", "sitio": [267.4, -2408.9], "alto": 2.4, "flor": "roja"}, {"que": "arbol", "sitio": [259.4, -2404.2], "alto": 4.2, "copa": 3.6, "nota": "ficus recortado en bola"}],
    "suelo": [{"que": "acera", "poligono": [[262.0, -2408.0], [287.0, -2411.6], [288.2, -2405.4], [262.4, -2401.6]], "color": "#c98272", "nota": "losas rojizas con rayas blancas"}], "carteles": [],
    "vistas": [{"desde": [292.8, -2404.0], "rumbo": 224, "cabeceo": -8, "campo": 75, "ojo": 2.35, "se_ve": "ala este con el calado blanco, portico, cruces rojas y la torre detras"}, {"desde": [259.8, -2398.6], "rumbo": 150.8, "cabeceo": -8, "campo": 75, "ojo": 2.35, "se_ve": "ala oeste, portico de lado y la torre con el reloj"}],
    "fotos": [{"ruta": "miradas/bajado/commons/fotos/Buena4.jpg", "de": "Wikimedia Commons", "sirve_para": "la avenida, con el portico y las cruces rojas al fondo, a la derecha"}],
    "sin_dato": ["la parte de atras (capilla y patio): solo por el Catastro y la foto aerea", "el alto de la torre sale de dos vistas: entre 19,9 y 22 m"]
})
