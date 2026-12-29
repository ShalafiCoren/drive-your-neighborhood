# -*- coding: utf-8 -*-
"""Chalet Barnuevo, La Ribera (hacia 1900). Finca 3457301XG9835G. Ficha sencilla: la fachada, la tapia con balaustres y los arboles."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from torre_ribera_piezas import escribe, largo, pano, r2, recorta

NE, NO, SO, SE = [311.31, -2432.06], [301.08, -2424.7], [292.22, -2437.02], [302.44, -2444.38]
ALTO = 9.0


def cara(nombre, a, b, piezas):
    L = largo(a, b)
    return {"nombre": nombre, "linea": [a, b], "piezas": recorta(piezas(L), L)}


def h(x0, x1, z0, z1, color, tipo="ventana", **mas):
    return dict({"que": "hueco", "tipo": tipo, "x": [r2(x0), r2(x1)], "d": -.03, "z": [z0, z1], "color": color, "marco": "blanco", "marco_ancho": .28}, **mas)


REC = "recerco blanco en relieve que arriba hace volutas"
comun = lambda L: [pano(0, L, 0, .7, "zocalo", sale=.04), pano(0, L, 4.15, 4.45, "blanco", sale=.06), pano(0, L, 8.2, ALTO, "blanco", sale=.25, nota="cornisa ancha de molduras"), pano(0, .35, .7, 8.2, "blanco", sale=.05), pano(L - .35, L, .7, 8.2, "blanco", sale=.05)]


def fachada(L):
    o = comun(L) + [h(1.4, 2.85, .75, 3.35, "madera", "contraventana", nota=REC + "; contraventanas de lamas cerradas"), h(5.6, 7.1, .1, 3.3, "madera", "puerta", nota=REC), h(10.0, 11.5, .75, 3.35, "madera", "contraventana", nota=REC),
                    h(1.65, 2.95, 4.5, 7.1, "cristal", nota=REC + "; con balconcillo de hierro negro"), h(9.95, 11.35, 4.5, 7.1, "cristal", nota=REC + "; con balconcillo de hierro negro")]
    m = lambda x0, x1, z0, z1, c, **k: dict({"que": "cuerpo", "x": [x0, x1], "d": [-2.75, -2.65], "z": [z0, z1], "color": c}, **k)
    o += [{"que": "cuerpo", "x": [4.36, 8.26], "d": [-2.75, 0], "z": [4.2, 4.6], "color": "madera_clara", "nota": "suelo del mirador, con puntilla de madera colgando por debajo"}, m(4.7, 7.9, 7.1, 8.9, "madera_clara", nota="faldon de tablas caladas, con arquitos y colgantes"),
          m(4.7, 7.9, 4.6, 7.1, "hondo", nota="hueco abierto: se ve la puerta de dentro"), {"que": "cuerpo", "x": [4.3, 8.3], "d": [-2.95, 0], "z": [8.9, 9.25], "color": "madera_clara", "nota": "tejadillo plano con alero"},
          {"que": "barandilla", "x": [4.7, 7.9], "d": -2.8, "z": [4.6, 5.65], "color": "hierro_claro", "nota": "hierro forjado"}] + [dict(m(x, x + .12, 4.6, 7.1, "madera_clara", nota="poste torneado"), d=[-2.85, -2.75]) for x in (4.7, 5.75, 6.75, 7.78)]
    return o + [{"que": "cuerpo", "x": [x, x + .12], "d": [-2.7, -2.58], "z": [0, 4.2], "color": "madera_clara", "nota": "columna fina de hierro"} for x in (4.8, 7.7)]


lado = lambda L: comun(L) + [h(x, x + 1.35, 4.5, 7.1, "cristal", nota=REC + "; persiana de lamas abierta") for x in (2.4, 6.9, 11.2)] + [h(x, x + 1.35, .75, 3.35, "madera", "contraventana", nota=REC) for x in (2.4, 6.9, 11.2)]
escribe({
    "id": "chalet_barnuevo", "nombre": "El chalé Barnuevo", "tipo": "casa", "zona": "lejos", "orden": 1, "seguro": 0.78,
    "sitio": [302.0, -2434.0], "fincas": ["3457301XG9835G"], "sustituye": True,
    "inconfundible": "Una casona antigua color crema con adornos blancos y, en medio de la fachada, un mirador de madera marrón calada como un encaje, sobre dos columnas finas; escondida entre palmeras muy altas, detras de una tapia con balaustres y jarrones.",
    "colores": {"crema": "#ead2aa", "blanco": "#f1ede4", "madera": "#7b4627", "madera_clara": "#8f5a3c", "hondo": "#3a2a22", "hierro_claro": "#8a9a96", "hierro": "#232326", "cristal": "#7f929c", "zocalo": "#b3a58f", "tapia": "#8f8a82", "balaustre": "#e3cda2", "pilar": "#dcb56a", "teja": "#c59a76", "plomo": "#6f7d80", "azulejo": "#e6d977", "tapia_alta": "#c9b9a4"},
    "volumenes": [
        {"que": "prisma", "nombre": "la casa, dos plantas altas", "poligono": [NE, NO, SO, SE], "z": [0, ALTO], "color": "crema"},
        {"que": "cuatro_aguas", "nombre": "tejado bajo de teja", "poligono": [NE, NO, SO, SE], "z": [ALTO, 10.2], "color": "teja"},
        {"que": "prisma", "nombre": "linterna de cristal del tejado", "poligono": [[304.6, -2433.6], [302.3, -2431.95], [300.65, -2434.25], [302.95, -2435.9]], "z": [9.8, 11.6], "color": "plomo", "nota": "caseta de cristal y plomo gris, con cristales alrededor"},
        {"que": "piramide", "nombre": "tejadillo de la linterna", "poligono": [[304.8, -2433.65], [302.25, -2431.75], [300.45, -2434.2], [303.0, -2436.1]], "z": [11.6, 12.5], "color": "plomo"},
        {"que": "prisma", "nombre": "casa baja de la calle de atras", "poligono": [[302.91, -2455.58], [297.27, -2457.93], [289.56, -2452.2], [280.13, -2445.2], [266.21, -2442.5], [266.96, -2438.47], [269.06, -2438.78], [281.35, -2439.02]], "z": [0, 3.9], "color": "tapia_alta", "nota": "de una planta y vieja: desconchada, con recercos blancos y rejas"}],
    "caras": [cara("fachada (mira al paseo, al nordeste)", NE, NO, fachada), cara("lado noroeste (a la iglesia)", NO, SO, lado), cara("lado sureste", SE, NE, lado)],
    "sueltos": [
        {"que": "tapia_con_balaustres", "linea": [[286.6, -2410.8], [301.0, -2413.3]], "alto": 1.35, "color": "tapia", "encima": {"que": "balaustrada", "alto": .75, "color": "balaustre", "nota": "balaustres gordos; cada 6 m, un pilar bajo con jarron"}},
        {"que": "tapia_con_balaustres", "linea": [[303.1, -2413.7], [311.96, -2415.29], [313.4, -2416.4]], "alto": 1.35, "color": "tapia", "encima": {"que": "balaustrada", "alto": .75, "color": "balaustre"}},
        {"que": "tapia_con_balaustres", "linea": [[316.0, -2418.5], [328.58, -2443.19]], "alto": 1.35, "color": "tapia", "encima": {"que": "balaustrada", "alto": .75, "color": "balaustre"}},
        {"que": "tapia", "linea": [[328.58, -2443.19], [302.91, -2455.58]], "alto": 2.7, "color": "tapia_alta", "nota": "alta, de mortero rugoso, con una hilera de ladrillo arriba"},
        {"que": "puerta_de_verja", "sitio": [302.05, -2413.5], "rumbo": 10, "ancho": 1.9, "alto": 2.9, "color": "hierro", "pilares": {"alto": 3.0, "ancho": .75, "color": "pilar", "nota": "pilar ocre con recuadro blanco y jarron encima"}},
        {"que": "puerta_de_verja", "sitio": [314.7, -2417.4], "rumbo": 40, "ancho": 2.6, "alto": 2.9, "color": "hierro", "pilares": {"alto": 3.4, "ancho": .7, "color": "balaustre", "nota": "de piedra, con jarron"}, "nota": "la principal, en la esquina, con cuatro escalones"},
        {"que": "fuente_redonda", "sitio": [310.0, -2422.0], "radio": 1.6, "z": [0, .5], "color": "azulejo", "nota": "dos anillos de azulejo amarillo y azul, sin agua, con piedra blanca alrededor"}],
    "plantas": [
        {"que": "arbol", "sitio": [290.6, -2425.4], "alto": 11.0, "copa": 13.5, "nota": "enorme, muy denso y oscuro: ficus o magnolio"}, {"que": "arbol", "sitio": [315.0, -2439.8], "alto": 11.5, "copa": 15.0, "nota": "igual de grande y oscuro"},
        {"que": "datilera", "sitio": [292.5, -2414.6], "alto": 13.0}, {"que": "datilera", "sitio": [297.8, -2416.0], "alto": 14.5}, {"que": "datilera", "sitio": [303.8, -2420.5], "alto": 13.5}, {"que": "canaria", "sitio": [311.8, -2430.4], "alto": 7.5}, {"que": "canaria", "sitio": [306.4, -2441.0], "alto": 9.0}, {"que": "canaria", "sitio": [298.6, -2446.0], "alto": 9.5},
        {"que": "datilera", "sitio": [318.8, -2441.6], "alto": 11.0}, {"que": "yuca", "sitio": [311.0, -2448.0], "alto": 6.5, "nota": "asoma por encima de la tapia alta"}, {"que": "seto", "linea": [[288.0, -2412.6], [300.0, -2414.6]], "alto": 2.4, "nota": "adelfas y arbustos sueltos detras de los balaustres"}],
    "suelo": [{"que": "jardin", "poligono": [[286.6, -2411.4], [312.0, -2416.0], [328.0, -2443.0], [303.2, -2454.8], [284.0, -2437.0]], "color": "#a89c86", "nota": "tierra con hojas y losas de piedra irregular delante de la casa"}], "carteles": [],
    "vistas": [{"desde": [306.3, -2406.7], "rumbo": 233, "cabeceo": -10, "campo": 75, "ojo": 2.35, "se_ve": "la tapia con balaustres, la verja entre pilares ocres, las palmeras y la torre de la iglesia detras"}, {"desde": [313.6, -2417.8], "rumbo": 216, "cabeceo": -6, "campo": 60, "ojo": 1.6, "se_ve": "la fachada con el mirador, y la fuente delante", "foto": "miradas/bajado/commons/fotos/Fachada principal y fuente del Chalet Barnuevo.jpg"}],
    "fotos": [{"ruta": "miradas/bajado/commons/fotos/" + n, "de": d, "sirve_para": q} for n, d, q in (("Fachada del Chalet Barnuevo.jpg", "Wikimedia Commons, 2024, CC BY 4.0", "la fachada entera, de frente: es la que hay que clavar"), ("Fachada principal y fuente del Chalet Barnuevo.jpg", "Wikimedia Commons, 2024, CC BY 4.0", "el mirador de madera y la fuente"),
                ("Chalet Barnuevo desde la calle 01.jpg", "Wikimedia Commons, 2024, CC BY 4.0", "la esquina y los balaustres"), ("Chalet Barnuevo, San Javier (DSC 1708).jpg", "Wikimedia Commons, 2016, CC BY-SA 4.0", "el costado, la cornisa y la linterna gris del tejado (con luz de tarde: los colores no valen)"), ("Buena4.jpg", "Wikimedia Commons, 2015, CC BY-SA 4.0", "la puerta de la esquina con sus escalones"))],
    "sin_dato": ["la cara de atras", "las ventanas de los costados, una a una (puestas como las de la fachada)", "el sitio exacto de cada palmera"]
})
