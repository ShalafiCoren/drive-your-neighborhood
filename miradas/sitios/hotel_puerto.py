import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
# -*- coding: utf-8 -*-
import json

NO, SO, NE = [2419.46, 2115.08], [2424.47, 2068.35], [2500.81, 2123.8]
PISOS = (4.9, 8.5, 12.0, 15.6)


def balcones(x0, x1):
    """Cuatro pisos de terraza corrida con el frente de cristal oscuro, y el quinto es la baranda de la azotea."""
    o = [{"que": "hueco", "tipo": "terraza corrida", "x": [x0, x1], "d": 1.6, "z": [z + 1.3, z + 3.2], "color": "sombra", "nota": "hueco en sombra; cada 3,6 m, un tabique oscuro y una puerta de cristal"} for z in PISOS]
    o += [{"que": "losa", "nombre": "frente de cristal", "x": [x0, x1], "d": [-.25, -.1], "z": [z - .1, z + 1.35], "color": "cristal_oscuro"} for z in PISOS]
    n = max(1, int((x1 - x0) / 7.2))
    o += [{"que": "pilar", "nombre": "columna redonda", "x": [round(x0 + 1.5 + 7.2 * i, 2), round(x0 + 1.95 + 7.2 * i, 2)], "d": [-.08, .3], "z": [4.9, 19.2], "color": "crema"} for i in range(n) if x0 + 1.95 + 7.2 * i < x1]
    return o + [{"que": "losa", "nombre": "baranda de la azotea", "x": [x0, x1], "d": [-.25, -.1], "z": [19.1, 20.7], "color": "cristal_oscuro"}]


V = lambda x, z: {"que": "hueco", "tipo": "ventana", "x": [x, x + 1.1], "d": .2, "z": [z, z + 1.2], "color": "cristal_oscuro"}
f = {
 "id": "hotel_puerto", "nombre": "El hotel grande", "tipo": "hotel", "zona": "lejos", "orden": 2, "seguro": 0.7,
 "sitio": [2476.0, 2096.0], "fincas": ["5502501XG9950D"], "sustituye": True,
 "inconfundible": "Un hotel enorme color crema con todas las terrazas de cristal azul oscuro, una pared entera de espejo azul al norte y, en la azotea, un cubo azul con una H blanca y cuatro estrellas.",
 "colores": {"crema": "#e6cfb2", "crema_piedra": "#dcc9b0", "cristal_oscuro": "#34455c", "espejo": "#2f5694", "junta": "#8ea3bd", "sombra": "#8b7d6d", "columna": "#e9e4da", "azul_h": "#1d3f73", "blanco": "#f2f3f2", "reja": "#a7a8a6", "tapia": "#a3a5a6", "acera": "#b5796a", "paja": "#7d5640", "azotea": "#b9ac9a"},
 "volumenes": [
  {"que": "prisma", "nombre": "ala oeste", "poligono": [NO, SO, [2448.7, 2071.0], [2443.5, 2117.6]], "z": [0, 19.6], "color": "crema", "techo": "azotea"},
  {"que": "prisma", "nombre": "ala norte", "poligono": [NO, NE, [2502.6, 2110.0], [2421.0, 2101.3]], "z": [0, 19.6], "color": "crema", "techo": "azotea"},
  {"que": "prisma", "nombre": "ala este", "poligono": [[2479.6, 2115.6], [2501.5, 2117.9], [2506.6, 2077.2], [2481.6, 2074.5]], "z": [0, 19.6], "color": "crema", "techo": "azotea"},
  {"que": "prisma", "nombre": "ala sur", "poligono": [[2446.0, 2070.7], [2444.4, 2085.6], [2480.7, 2089.5], [2481.6, 2074.5]], "z": [0, 19.0], "color": "crema", "techo": "azotea"},
  {"que": "prisma", "nombre": "cubo de la H", "poligono": [[2492.6, 2114.0], [2498.2, 2114.6], [2497.6, 2120.2], [2492.0, 2119.6]], "z": [20.0, 27.4], "color": "azul_h", "nota": "cubo azul oscuro; en cada cara, una H blanca de 3 m y debajo cuatro estrellas blancas"},
  {"que": "prisma", "nombre": "plataforma de la piscina", "poligono": [[2505.0, 2127.0], [2534.0, 2130.0], [2538.0, 2084.0], [2506.6, 2080.5]], "z": [0, 2.1], "color": "crema_piedra", "techo": "acera", "nota": "terraza con hamacas y sombrillas de paja; baranda de cristal oscuro alrededor"},
  {"que": "prisma", "nombre": "restaurante de la terraza", "poligono": [[2510.7, 2090.1], [2510.2, 2094.4], [2534.1, 2097.0], [2534.4, 2092.6]], "z": [2.1, 6.2], "color": "blanco"}],
 "caras": [
  {"nombre": "oeste", "linea": [NO, SO], "piezas": balcones(0, 34.5) + [V(37.5, z + 1.2) for z in PISOS] + [
   {"que": "hueco", "tipo": "ventanal", "x": [x, x + 2.4], "d": .25, "z": [1.3, 4.0], "color": "cristal_oscuro"} for x in (1.6, 6.0)] + [{"que": "hueco", "tipo": "porche", "x": [12.0, 33.0], "d": 1.5, "z": [1.4, 4.2], "color": "sombra"}]},
  {"nombre": "norte", "linea": [NE, NO], "piezas": [
   {"que": "hueco", "tipo": "muro de espejo", "x": [2.0, 71.5], "d": 0, "z": [4.9, 18.2], "color": "espejo", "nota": "cristal azul que refleja las nubes. Rayas blancas finas a lo largo cada 1,1 m, y juntas casi invisibles cada 1,8 m"}] + [
   {"que": "moldura", "nombre": "raya", "x": [2.0, 71.5], "d": 0, "z": [round(4.9 + 1.33 * i, 2), round(4.98 + 1.33 * i, 2)], "sale": .05, "color": "junta"} for i in range(1, 10)] + [
   {"que": "hueco", "tipo": "rejilla", "x": [40.0, 47.0], "d": 0, "z": [15.4, 16.6], "color": "sombra"},
   {"que": "hueco", "tipo": "porche de cristal", "x": [8.0, 62.0], "d": 2.5, "z": [.9, 4.6], "color": "cristal_oscuro", "nota": "la entrada, metida hacia dentro, con columnas redondas blancas delante"}] + [
   {"que": "pilar", "nombre": "columna redonda", "x": [x, x + .6], "d": [-.1, .5], "z": [0, 4.9], "color": "columna"} for x in (9.0, 18.0, 27.0, 36.0, 45.0, 54.0, 61.0)]},
  {"nombre": "este", "linea": [[2506.6, 2077.15], [2501.54, 2117.94]], "piezas": [{"que": "hueco", "tipo": "muro de espejo", "x": [1.0, 11.0], "d": -.6, "z": [4.9, 18.8], "color": "cristal_oscuro"}] + balcones(11.5, 40.8)},
  {"nombre": "sur", "linea": [SO, [2506.6, 2077.15]], "piezas": balcones(8.0, 80.0)}],
 "sueltos": [
  {"que": "letrero de aparcamiento", "sitio": [2461.0, 2126.5], "z": [2.2, 3.4], "ancho": 1.0, "largo": .1, "rumbo": 6, "color": "azul_h", "nota": "placa azul con una P blanca, sobre un poste"},
  {"que": "valla de lamas", "linea": [[2420.0, 2101.0], [2422.2, 2081.0]], "alto": 2.2, "color": "reja", "nota": "lamas verticales grises, un poco giradas"},
  {"que": "valla de lamas", "linea": [[2538.6, 2130.0], [2541.6, 2084.0]], "alto": 1.8, "color": "reja", "nota": "sobre un murete gris de 1 m"},
  {"que": "farola", "sitio": [2413.6, 2110.0], "alto": 9, "color": "blanco"}, {"que": "farola", "sitio": [2411.0, 2075.0], "alto": 9, "color": "blanco"}] + [
  {"que": "sombrilla de paja", "sitio": s, "z": [4.2, 4.9], "ancho": 2.6, "largo": 2.6, "color": "paja"} for s in ([2529.0, 2122.0], [2530.0, 2114.0], [2531.0, 2106.0], [2532.0, 2100.0], [2525.0, 2126.0])],
 "plantas": [
  {"que": "arbolito podado a muñones", "sitio": [2415.6, 2099.0], "alto": 3.4, "copa": .8}, {"que": "arbolito podado a muñones", "sitio": [2417.0, 2087.0], "alto": 3.4, "copa": .8}, {"que": "arbolito podado a muñones", "sitio": [2543.0, 2104.0], "alto": 4.4, "copa": .9},
  {"que": "seto alto", "sitio": [2427.0, 2120.6], "alto": 3.4, "copa": 2.2}, {"que": "seto alto", "sitio": [2432.0, 2121.2], "alto": 3.4, "copa": 2.2}, {"que": "arbolito podado en bola", "sitio": [2455.0, 2124.0], "alto": 3.6, "copa": 1.2},
  {"que": "palmera", "sitio": [2515.0, 2129.5], "alto": 7, "copa": 2.6}, {"que": "palmera", "sitio": [2521.0, 2130.5], "alto": 7, "copa": 2.6}, {"que": "palmera", "sitio": [2527.0, 2131.0], "alto": 7, "copa": 2.6}],
 "suelo": [{"que": "acera", "poligono": [[2413.0, 2119.0], [2413.6, 2121.5], [2506.0, 2131.0], [2506.0, 2126.0], [2419.5, 2115.2], [2424.4, 2068.4], [2418.0, 2067.0]], "color": "acera", "dibujo": "adoquin rojizo"}],
 "carteles": [{"texto": "H ****", "que": "H blanca y cuatro estrellas en las cuatro caras del cubo", "alto": 3.0, "sitio": [2495.1, 2117.1], "z": 22.6}],
 "vistas": [
  {"desde": [2404.7, 2124.4], "rumbo": 120, "cabeceo": -10, "campo": 75, "ojo": 2.35, "se_ve": "la esquina: el muro de espejo a la izquierda y las terrazas a la derecha"},
  {"desde": [2546.3, 2107.8], "rumbo": 256, "cabeceo": -6, "campo": 75, "ojo": 2.35, "se_ve": "la terraza de la piscina, las sombrillas y el cubo de la H arriba"},
  {"desde": [2479.2, 2133.1], "rumbo": 233, "cabeceo": -14, "campo": 75, "ojo": 2.35, "se_ve": "el muro de espejo, desde la entrada"},
  {"desde": [2412.3, 2059.6], "rumbo": 31, "cabeceo": -10, "campo": 75, "ojo": 2.35, "se_ve": "la otra esquina, con la pared crema y sus cuatro ventanas"}],
 "fotos": [],
 "sin_dato": ["la cara sur solo se ha visto de esquina", "los patios de dentro no se ven desde la calle", "las alturas salen del laser y de una sola vista: pueden bailar un metro", "el nombre del hotel no se pone"]
}
json.dump(f, open(_RAIZ + "/datos/sitios/hotel_puerto.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
