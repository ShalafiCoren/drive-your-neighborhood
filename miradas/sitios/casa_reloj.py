import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
# -*- coding: utf-8 -*-
import json

U, W = (.602, .798), (-.798, .602)                 # u: a lo largo del frente, hacia el noreste; w: hacia el fondo, al noroeste
O = (1737.71 + .602 * .76, 2650.73 + .798 * .76)   # esquina izquierda del cuerpo central


def P(x, y=0.0):
    """x: metros a lo largo del frente; y: hacia el fondo."""
    return [round(O[0] + U[0] * x + W[0] * y, 2), round(O[1] + U[1] * x + W[1] * y, 2)]


r = lambda x0, x1, y0, y1: [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)]
# x y z llevan ya el marco dentro, como los dibuja comprueba_sitio
H = lambda t, x0, x1, z0, z1, **k: dict({"que": "hueco", "tipo": t, "x": [round(x0 - .25, 2), round(x1 + .25, 2)], "d": .2, "z": [z0, round(z1 + (0 if k.get("arriba") else .3), 2)], "color": "cristal", "marco": "ladrillo", "marco_ancho": .25}, **k)


def ala(x):
    """Ventanas de un ala vista de frente: dos juntas arriba y dos abajo."""
    return [H("ventana", x + 1.55, x + 2.7, 4.3, 6.7), H("ventana", x + 3.2, x + 4.35, 4.3, 6.7), H("ventana", x + 1.55, x + 2.7, .9, 2.7), H("ventana", x + 3.2, x + 4.35, .9, 2.7),
            {"que": "barandilla", "x": [x + 1.5, x + 2.75], "d": -.05, "z": [4.3, 5.2], "color": "reja"}, {"que": "barandilla", "x": [x + 3.15, x + 4.4], "d": -.05, "z": [4.3, 5.2], "color": "reja"},
            {"que": "cornisa", "x": [x - .3, x + 7.2], "d": [-.12, 0], "z": [7.85, 9.3], "color": "madera", "nota": "banda de madera oscura con ménsulas curvas cada metro y, entre ellas, azulejos cuadrados de 40 cm"},
            {"que": "pilar", "nombre": "esquina de ladrillo", "x": [x, x + .8], "d": [-.05, 0], "z": [0, 7.85], "color": "ladrillo", "nota": "dentada, como las piezas de un rompecabezas"}, {"que": "pilar", "nombre": "esquina de ladrillo", "x": [x + 6.1, x + 6.9], "d": [-.05, 0], "z": [0, 7.85], "color": "ladrillo"}]


f = {
 "id": "casa_reloj", "nombre": "La Casa del Reloj", "tipo": "mansion", "zona": "lejos", "orden": 1, "seguro": 0.8,
 "sitio": [1733.0, 2660.0], "fincas": ["CH2100100XG99A"], "sustituye": True,
 "inconfundible": "Una mansion antigua entre palmeras: paredes crema con esquinas de ladrillo y, en el centro, un tejado rojo altisimo en punta con unas vigas de madera oscura en arco por delante, como una casa de cuento.",
 "colores": {"crema": "#f2cfa6", "ladrillo": "#c98f62", "madera": "#4b3527", "teja_roja": "#b9563f", "teja": "#ad8567", "verde_madera": "#5d6240", "cristal": "#2f3236", "reja": "#75504a", "azulejo": "#b9b79a", "rotulo": "#b46a5a", "tapia": "#dcc39c", "suelo": "#b5ab9b", "terraza": "#b3705a", "palma": "#5d7440", "esfera": "#efe9dc"},
 "volumenes": [
  {"que": "prisma", "nombre": "cuerpo central", "poligono": r(0, 6.5, 0, 14.5), "z": [0, 9.7], "color": "crema"},
  {"que": "dos_aguas", "nombre": "tejado alto", "poligono": r(-1.0, 7.5, 0, 15.0), "z": [9.7, 16.7], "cumbrera": [P(3.25, 0), P(3.25, 15.0)], "color": "crema", "teja": "teja_roja", "nota": "muy empinado, de teja plana roja. El tejado vuela 1 m mas por delante de la pared, abierto por debajo: ahi van las vigas. En la punta, un pincho de hierro en filigrana de 1,5 m"},
  {"que": "prisma", "nombre": "ala izquierda", "poligono": r(-6.9, 0, 3.0, 12.0), "z": [0, 9.3], "color": "crema"},
  {"que": "prisma", "nombre": "ala derecha", "poligono": r(6.5, 13.4, 3.0, 12.0), "z": [0, 9.3], "color": "crema"},
  {"que": "cuatro_aguas", "nombre": "tejado del ala izquierda", "poligono": r(-8.0, 0, 1.9, 13.1), "z": [9.3, 12.6], "cumbrera": [P(-3.6, 6.6), P(0, 6.6)], "color": "madera", "teja": "teja", "alero": 1.1},
  {"que": "cuatro_aguas", "nombre": "tejado del ala derecha", "poligono": r(6.5, 14.5, 1.9, 13.1), "z": [9.3, 12.6], "cumbrera": [P(6.5, 6.6), P(10.1, 6.6)], "color": "madera", "teja": "teja", "alero": 1.1},
  {"que": "prisma", "nombre": "buhardilla izquierda", "poligono": r(-3.0, -1.7, 2.6, 5.5), "z": [9.4, 11.1], "color": "verde_madera"}, {"que": "dos_aguas", "nombre": "tejadillo de la buhardilla", "poligono": r(-3.4, -1.3, 2.2, 6.2), "z": [11.0, 12.4], "cumbrera": [P(-2.35, 2.2), P(-2.35, 6.2)], "color": "verde_madera", "teja": "teja"},
  {"que": "prisma", "nombre": "buhardilla derecha", "poligono": r(8.2, 9.5, 2.6, 5.5), "z": [9.4, 11.1], "color": "verde_madera"}, {"que": "dos_aguas", "nombre": "tejadillo de la buhardilla", "poligono": r(7.8, 9.9, 2.2, 6.2), "z": [11.0, 12.4], "cumbrera": [P(8.85, 2.2), P(8.85, 6.2)], "color": "verde_madera", "teja": "teja"},
  {"que": "prisma", "nombre": "comedor de una planta, detras", "poligono": [[1717.1, 2654.4], [1697.0, 2670.7], [1714.2, 2692.9], [1734.6, 2677.2]], "z": [0, 4.4], "color": "crema", "techo": "terraza", "nota": "terraza de suelo rojo con baranda"},
  {"que": "dos_aguas", "nombre": "caseta del aparcamiento", "poligono": [[1713.0, 2699.6], [1720.5, 2708.6], [1725.1, 2704.8], [1717.6, 2695.8]], "z": [3.4, 4.9], "cumbrera": [[1715.3, 2697.7], [1722.8, 2706.7]], "color": "crema", "teja": "teja_roja"},
  {"que": "prisma", "nombre": "paredes de la caseta", "poligono": [[1713.0, 2699.6], [1720.5, 2708.6], [1725.1, 2704.8], [1717.6, 2695.8]], "z": [0, 3.4], "color": "crema"}],
 "caras": [
  {"nombre": "frente, cuerpo central", "linea": [P(0), P(6.5)], "piezas": [
   {"que": "pilar", "nombre": "esquina de ladrillo", "x": [0, .8], "d": [-.05, 0], "z": [0, 9.7], "color": "ladrillo"}, {"que": "pilar", "nombre": "esquina de ladrillo", "x": [5.7, 6.5], "d": [-.05, 0], "z": [0, 9.7], "color": "ladrillo"},
   {"que": "hueco", "tipo": "puerta", "x": [2.3, 4.2], "d": .2, "z": [.3, 2.65], "color": "cristal", "marco": "ladrillo", "marco_ancho": .35},
   {"que": "moldura", "nombre": "franja de azulejos", "x": [0, 6.5], "d": 0, "z": [3.55, 3.9], "sale": .04, "color": "azulejo"},
   H("balcon", 1.67, 2.97, 4.35, 6.55, arriba="arco"), H("balcon", 3.5, 4.8, 4.35, 6.55, arriba="arco"),
   {"que": "losa", "nombre": "balcon", "x": [.9, 5.55], "d": [-1.1, 0], "z": [4.2, 4.35], "color": "reja"}, {"que": "barandilla", "x": [.9, 5.55], "d": -1.1, "z": [4.35, 5.4], "color": "reja"},
   {"que": "cornisa", "x": [.9, 5.6], "d": [-.25, 0], "z": [8.1, 8.35], "color": "ladrillo"},
   {"que": "rotulo", "texto": "SAN SEBASTIAN", "x": [1.35, 5.1], "d": 0, "z": [8.45, 9.05], "color": "rotulo", "nota": "de barro rojizo, con una concha a cada lado"},
   {"que": "chapa", "nombre": "triangulo del tejado", "puntos": [[-.2, 9.7], [6.7, 9.7], [3.25, 16.0]], "d": 0, "color": "crema"},
   H("balcon", 2.55, 3.95, 9.55, 11.9), {"que": "losa", "nombre": "balconcito", "x": [1.9, 4.6], "d": [-.7, 0], "z": [9.3, 9.5], "color": "ladrillo"}, {"que": "barandilla", "x": [1.9, 4.6], "d": -.7, "z": [9.5, 10.45], "color": "reja"}]},
  {"nombre": "frente, ala izquierda", "linea": [P(-6.9, 3.0), P(0, 3.0)], "piezas": ala(0)},
  {"nombre": "frente, ala derecha", "linea": [P(6.5, 3.0), P(13.4, 3.0)], "piezas": ala(0)},
  {"nombre": "costado del suroeste", "linea": [P(-6.9, 12.0), P(-6.9, 3.0)], "piezas": [
   H("ventana", 1.2, 2.2, 4.3, 6.9), H("ventana", 3.2, 3.8, 5.1, 6.9), H("ventana", 5.0, 6.2, 4.3, 7.1), H("ventana", 1.2, 2.2, .6, 2.6), H("ventana", 5.0, 6.2, .9, 2.7),
   {"que": "cornisa", "x": [-.3, 9.3], "d": [-.12, 0], "z": [7.85, 9.3], "color": "madera"}, {"que": "pilar", "nombre": "esquina de ladrillo", "x": [8.2, 9.0], "d": [-.05, 0], "z": [0, 7.85], "color": "ladrillo"}, {"que": "pilar", "nombre": "esquina de ladrillo", "x": [0, .8], "d": [-.05, 0], "z": [0, 7.85], "color": "ladrillo"}]}],
 "sueltos": [
  {"que": "viga del tejado", "de": [*P(-1.0, -1.0), 9.9], "a": [*P(3.25, -1.0), 16.8], "grueso": .28, "color": "madera", "nota": "borde del tejado"}, {"que": "viga del tejado", "de": [*P(7.5, -1.0), 9.9], "a": [*P(3.25, -1.0), 16.8], "grueso": .28, "color": "madera"},
  {"que": "viga en arco", "de": [*P(.6, -.95), 9.9], "a": [*P(1.2, -.95), 12.3], "grueso": .16, "color": "madera", "nota": "dos arcos de madera, uno dentro de otro, de alero a alero, como una herradura puntiaguda; cada uno en cuatro tramos rectos"}, {"que": "viga en arco", "de": [*P(1.2, -.95), 12.3], "a": [*P(3.25, -.95), 14.6], "grueso": .16, "color": "madera"},
  {"que": "viga en arco", "de": [*P(5.9, -.95), 9.9], "a": [*P(5.3, -.95), 12.3], "grueso": .16, "color": "madera"}, {"que": "viga en arco", "de": [*P(5.3, -.95), 12.3], "a": [*P(3.25, -.95), 14.6], "grueso": .16, "color": "madera"},
  {"que": "viga", "de": [*P(3.25, -.95), 13.6], "a": [*P(3.25, -.95), 16.6], "grueso": .14, "color": "madera"}, {"que": "viga", "de": [*P(-.9, -.95), 9.9], "a": [*P(1.0, -.95), 9.9], "grueso": .16, "color": "madera"}, {"que": "viga", "de": [*P(5.5, -.95), 9.9], "a": [*P(7.4, -.95), 9.9], "grueso": .16, "color": "madera"},
  {"que": "pincho de hierro", "de": [*P(3.25, -.8), 16.7], "a": [*P(3.25, -.8), 18.3], "grueso": .06, "color": "madera"}, {"que": "pincho de hierro", "de": [*P(-3.6, 6.6), 12.6], "a": [*P(-3.6, 6.6), 14.3], "grueso": .06, "color": "madera"}, {"que": "pincho de hierro", "de": [*P(10.1, 6.6), 12.6], "a": [*P(10.1, 6.6), 14.3], "grueso": .06, "color": "madera"},
  {"que": "reloj", "sitio": P(3.25, 15.05), "z": 12.6, "radio": .75, "rumbo": 307, "color": "esfera", "nota": "redondo, en el triangulo de atras: es el que se ve desde la avenida"},
  {"que": "reja", "linea": [P(-10.2, 3.0), P(-10.2, -5.5), P(16.5, -5.5), P(16.5, 6.0)], "alto": 1.9, "color": "reja", "nota": "de hierro granate, con aros arriba, sobre un murete crema de 60 cm"},
  {"que": "tapia", "linea": [[1664.0, 2700.0], [1672.0, 2664.0], [1694.0, 2631.0], [1726.0, 2612.0], [1765.0, 2590.0]], "alto": .9, "color": "tapia", "nota": "murete rugoso con reja de alambre encima, hasta 2,3 m, y postes granates en punta"},
  {"que": "pilar de la entrada", "sitio": [1728.6, 2611.2], "z": [0, 2.6], "ancho": .8, "largo": .8, "color": "tapia", "nota": "con caperuza de teja roja y una bola"}, {"que": "pilar de la entrada", "sitio": [1725.0, 2613.0], "z": [0, 2.6], "ancho": .8, "largo": .8, "color": "tapia"}],
 "plantas": [{"que": "palmera datilera", "sitio": s, "alto": h, "copa": 3.0} for s, h in (([1727.5, 2637.0], 11), ([1733.0, 2633.0], 12), ([1739.0, 2631.0], 10), ([1746.0, 2634.0], 11), ([1753.0, 2636.0], 9), ([1722.0, 2641.0], 12), ([1716.0, 2646.0], 10), ([1758.0, 2652.0], 9), ([1761.0, 2660.0], 9), ([1766.0, 2629.0], 9), ([1774.0, 2624.0], 8), ([1712.0, 2634.0], 11), ([1719.0, 2628.0], 12), ([1726.0, 2622.0], 10))] + [
  {"que": "pino", "sitio": s, "alto": h, "copa": 5} for s, h in (([1705.0, 2648.0], 12), ([1711.0, 2636.0], 11), ([1696.0, 2656.0], 9), ([1722.0, 2720.0], 11))] + [{"que": "arbol eucalipto", "sitio": s, "alto": h, "copa": 5} for s, h in (([1677.0, 2712.0], 14), ([1682.0, 2728.0], 14), ([1671.0, 2694.0], 13))],
 "suelo": [{"que": "terraza", "poligono": r(-10.2, 16.5, -5.5, 3.0), "color": "suelo"}],
 "carteles": [],
 "vistas": [
  {"desde": [1753.3, 2644.6], "rumbo": 306, "cabeceo": -22, "campo": 69, "ojo": 1.6, "se_ve": "el frente entero, desde el jardin"},
  {"desde": [1729.8, 2602.5], "rumbo": 354, "cabeceo": -6, "campo": 75, "ojo": 2.35, "se_ve": "desde la calle: la tapia, muchas palmeras altas y el tejado rojo en punta detras"},
  {"desde": [1664.0, 2691.1], "rumbo": 113, "cabeceo": -6, "campo": 75, "ojo": 2.35, "se_ve": "desde la avenida: eucaliptos y, entre ellos, el triangulo del tejado con el reloj redondo"}],
 "fotos": [
  {"ruta": "miradas/bajado/commons/fotos/Casa del Reloj Mansión Servet fachada principal.jpg", "de": "Wikimedia Commons, CC BY-SA 4.0, 2017", "sirve_para": "el frente"},
  {"ruta": "miradas/bajado/commons/fotos/Casa del Reloj Mansión Servet vista lateral.jpg", "de": "Wikimedia Commons, CC BY-SA 4.0, 2018", "sirve_para": "el costado y los tejados"},
  {"ruta": "miradas/bajado/commons/fotos/Casa del reloj 01.jpg", "de": "Wikimedia Commons, CC BY 3.0, 2009", "sirve_para": "la casa entre las palmeras, desde lejos"}],
 "sin_dato": ["la cara de atras solo se ha visto entre arboles, con el reloj", "las palmeras y los pinos: grupos a ojo por la foto aerea", "medida con una foto y el laser: puede bailar medio metro"]
}
json.dump(f, open(_RAIZ + "/datos/sitios/casa_reloj.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
