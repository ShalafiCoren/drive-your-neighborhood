import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
# -*- coding: utf-8 -*-
import json
R = _RAIZ
C = {"cal": "#f0eee8", "canto": "#e3e0d8", "granito": "#6b5b58", "ladrillo": "#a9553f", "cristal": "#6f8583", "aluminio": "#dfe2e2", "reja": "#23282a", "pizarra": "#8c7f6d", "brezo": "#6e4a3a", "verde": "#2f5a46", "chapa": "#b9ab8c",
     "agua": "#4d9bc4", "baldosa_rosa": "#c98f8a", "baldosa_gris": "#c2bbae", "amarillo": "#e0c14a", "viga": "#4c4844", "hierro_blanco": "#e6e4de", "teja": "#a8503f", "pista": "#6f8a63"}


def vent(x0, x1, z0, z1, n, color="cristal"):
    a = (x1 - x0) / n
    return [{"que": "hueco", "tipo": "ventana", "x": [round(x0 + i * a, 2), round(x0 + i * a + a * .78, 2)], "d": 0, "z": [z0, z1], "color": color, "marco": "aluminio", "marco_ancho": .07} for i in range(n)]


f = {
 "id": "club_militar", "nombre": "El club y el polideportivo", "tipo": "edificio público", "zona": "cerca", "orden": 3, "seguro": 0.85, "sitio": [860.0, -992.0], "fincas": ["3971902XG9837B", "3971903XG9837B"], "sustituye": True,
 "inconfundible": "Casas blancas, bajas y largas, de techo plano, en la esquina de la avenida con el mar: ventanales de aluminio, una acera ajedrezada en rosa y gris con el bordillo amarillo, y una piscina grande con un avión pintado en el fondo.",
 "colores": C,
 "volumenes": [
  {"que": "prisma", "nombre": "la esquina", "poligono": [[869.0, -938.6], [888.6, -960.2], [881.6, -964.0], [860.6, -955.6]], "z": [0, 6.0], "color": "cal", "techo": "#8d7a70", "acabado": "revoco blanco de gota gorda; el costado de la avenida, más liso", "nota": "la acera sube por la calle: desde dentro se ve más bajo. Techo plano con un canto blanco de 25 cm que vuela 10"},
  {"que": "prisma", "nombre": "cuerpo de la entrada", "poligono": [[861.0, -956.0], [881.0, -963.6], [876.5, -974.5], [860.2, -985.4], [849.0, -977.2]], "z": [0, 4.4], "color": "cal", "techo": "#8d7a70"},
  {"que": "prisma", "nombre": "salón de la piscina", "poligono": [[866.5, -979.5], [869.5, -971.5], [879.0, -974.5], [882.3, -978.5], [881.0, -983.6], [877.0, -986.0]], "z": [0, 7.4], "color": "cal", "techo": "teja", "nota": "la punta que mira al mar es redonda y toda de cristal; tejado rojo casi plano"},
  {"que": "prisma", "nombre": "torre de la entrada", "poligono": [[858.0, -985.6], [866.4, -979.6], [869.8, -986.0], [865.5, -996.0], [857.6, -993.0]], "z": [0, 5.9], "color": "cal"},
  {"que": "prisma", "nombre": "pabellón largo", "poligono": [[850.1, -987.0], [857.0, -990.5], [846.1, -1020.0], [837.1, -1016.6]], "z": [0, 4.1], "color": "cal", "techo": "#8d7a70"},
  {"que": "prisma", "nombre": "pabellón largo, el piso de arriba", "poligono": [[848.0, -991.7], [854.0, -994.4], [851.0, -1001.0], [845.0, -998.4]], "z": [4.1, 7.8], "color": "cal", "nota": "un cubo blanco ciego, con un ojo de buey en la cara de la calle"},
  {"que": "prisma", "nombre": "gimnasio", "poligono": [[830.3, -1016.8], [842.4, -1024.0], [838.3, -1031.0], [824.1, -1027.3]], "z": [0, 7.4], "color": "cal", "techo": "#8f8378"},
  {"que": "prisma", "nombre": "vestuarios", "poligono": [[824.1, -1027.3], [838.3, -1031.0], [832.4, -1041.1], [835.7, -1043.0], [831.2, -1050.1], [814.9, -1039.0]], "z": [0, 4.1], "color": "cal"},
  {"que": "dos_aguas", "nombre": "porche del frontón", "poligono": [[814.9, -1039.0], [822.0, -1027.0], [828.5, -1015.8], [825.5, -1014.0], [806.8, -1043.3], [811.4, -1046.3]], "z": [3.0, 3.6], "teja": "chapa", "color": "chapa", "cumbrera": [[826.6, -1015.4], [809.2, -1044.6]], "nota": "tejado de chapa ondulada crema sobre vigas verdes y pilares blancos gruesos; abierto"}],
 "caras": [
  {"nombre": "la esquina, por la calle de los pinos", "linea": [[860.6, -955.6], [869.0, -938.6]],
   "piezas": [{"que": "hueco", "tipo": "ventana", "x": [13.4, 17.6], "d": 0, "z": [1.9, 4.35], "color": "cristal", "marco": "aluminio", "marco_ancho": .07, "hojas": 5},
              {"que": "hueco", "tipo": "puerta", "x": [9.2, 11.0], "d": .3, "z": [0.75, 3.4], "color": "reja", "marco": "granito", "marco_ancho": .3},
              {"que": "cuerpo", "x": [8.6, 12.4], "d": [-1.2, 0], "z": [4.35, 4.8], "color": "granito", "nota": "marquesina de granito sobre la puerta"},
              {"que": "cuerpo", "x": [8.2, 12.8], "d": [-1.6, 0], "z": [0, .75], "color": "canto", "nota": "cuatro peldaños redondeados"}]},
  {"nombre": "la esquina, por la avenida", "linea": [[869.0, -938.6], [888.6, -960.2]], "piezas": vent(2.0, 28.0, 1.9, 4.3, 8)},
  {"nombre": "pabellón largo, por la calle de los pinos", "linea": [[837.1, -1016.6], [850.1, -987.0]], "piezas": vent(3.0, 30.0, 1.3, 2.7, 6, "reja")},
  {"nombre": "cuerpo de la entrada, por la calle de los pinos", "linea": [[849.0, -977.2], [861.0, -956.0]], "piezas": vent(1.5, 23.0, 1.3, 2.9, 4, "reja")}],
 "sueltos": [
  {"que": "portada", "sitio": [853.2, -986.0], "ancho": 3.2, "alto": 3.4, "color": "ladrillo", "nota": "la puerta de verdad: pilares y dintel de piedra rojiza, puerta de hierro negro; dos farolas negras y palmeras delante"},
  {"que": "murete", "linea": [[836.0, -1014.0], [845.0, -993.0]], "alto": 1.0, "color": "cal", "tapa": "ladrillo", "nota": "jardinera blanca con remate de ladrillo; delante, una rampa con pasamanos negro"},
  {"que": "talud de piedra", "linea": [[806.0, -1047.5], [829.0, -1008.0]], "alto": 0.5, "ancho": 1.6, "color": "pizarra", "nota": "piedra irregular parda en cuesta entre la acera y el murete"},
  {"que": "murete", "linea": [[808.5, -1044.5], [829.5, -1010.0]], "alto": 1.15, "color": "cal", "nota": "revoco rugoso"},
  {"que": "valla", "linea": [[808.5, -1044.5], [829.5, -1010.0]], "sobre": 1.15, "alto": 1.8, "color": "brezo", "nota": "brezo marrón rojizo atado a una malla verde"},
  {"que": "muro", "linea": [[896.8, -985.0], [889.0, -1001.5], [881.0, -1020.5], [878.7, -1029.7]], "alto": 2.1, "color": "cal", "nota": "el muro de la piscina por el lado del mar; a partir de la mitad sube a 2,55 m"},
  {"que": "valla", "linea": [[896.8, -985.0], [889.0, -1001.5]], "sobre": 2.1, "alto": 1.45, "color": "hierro_blanco", "nota": "reja blanca con adornos de hierro, tapada por detrás con cañizo gris"},
  {"que": "pergola", "sitio": [884.5, -1000.0], "rumbo": 24, "largo": 14, "ancho": 4, "alto": 4.9, "color": "viga", "nota": "columnas blancas redondas y gordas con capitel, y vigas grises de madera; se ve por encima del muro"},
  {"que": "farola de globo", "sitios": [[892.0, -996.0]], "alto": 3.9, "color": "hierro_blanco"},
  {"que": "farola de brazo", "sitios": [[871.6, -935.6]], "alto": 9.0, "color": "#a9adb0"},
  {"que": "bandera", "sitio": [856.0, -983.0], "alto": 8.0, "nota": "de España, en la azotea"}],
 "plantas": [
  {"que": "naranjo", "linea": [[866.5, -944.5], [856.0, -964.0]], "cada": 3.2, "alto": 2.8, "nota": "de acera, copa cuadrada, en alcorque a ras"},
  {"que": "pindo", "sitios": [[851.0, -990.5], [848.6, -996.0], [846.4, -1001.0]], "alto": 6.5, "nota": "palmeras finas de tronco claro y hojas plumosas azuladas, delante de la fachada"},
  {"que": "morera", "linea": [[848.0, -975.0], [828.0, -1006.0], [806.0, -1044.0]], "cada": 7.5, "alto": 4.5, "nota": "en invierno, peladas y nudosas"},
  {"que": "datilera", "zona": [[893, -945], [903, -950], [905, -965], [895, -958]], "cuantos": 5, "alto": [8, 12], "nota": "al otro lado de la avenida"}],
 "suelo": [
  {"que": "acera", "linea": [[868.0, -937.0], [846.0, -976.0], [805.0, -1047.0]], "ancho": 3.4, "color": "baldosa_rosa", "color2": "baldosa_gris", "dibujo": "ajedrez_40", "nota": "cuadros de 40 cm rosa oscuro y gris claro, en damero, algunos cambiados de sitio"},
  {"que": "bordillo", "linea": [[866.4, -936.6], [844.4, -975.2], [803.4, -1046.2]], "ancho": .15, "alto": .14, "color": "amarillo", "nota": "pintado de amarillo, con desconchones"},
  {"que": "piscina", "poligono": [[861.3, -1000.7], [883.8, -1010.4], [879.6, -1021.5], [855.6, -1011.6]], "color": "agua", "nota": "con la silueta de un caza en azul oscuro en el fondo, de 5 m"},
  {"que": "pista", "poligono": [[864.0, -1029.5], [879.0, -1033.0], [862.5, -1056.0], [848.0, -1050.5]], "color": "pista", "nota": "tenis; las de pádel, al lado, azules"}],
 "carteles": [],
 "vistas": [
  {"desde": [868.8, -927.9], "rumbo": 170, "cabeceo": 0, "campo": 75, "ojo": 2.35, "se_ve": "la esquina blanca con sus ventanales, la acera ajedrezada y, detrás, la torre de pisos"},
  {"desde": [829.5, -992.9], "rumbo": 69, "cabeceo": 2, "campo": 75, "ojo": 2.35, "se_ve": "el jardín, la rampa, el cubo blanco con el ojo de buey y el bordillo amarillo"},
  {"desde": [898.9, -999.4], "rumbo": 292, "cabeceo": 2, "campo": 75, "ojo": 2.35, "se_ve": "el muro blanco de la piscina, la reja con cañizo y la pérgola"}],
 "fotos": [], "sin_dato": ["las fachadas de dentro, las que dan a la piscina"]
}
json.dump(f, open(R + r"\datos\sitios\club_militar.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
