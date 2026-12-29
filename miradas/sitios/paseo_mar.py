import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
# -*- coding: utf-8 -*-
import json
from shapely.geometry import LineString
from shapely.ops import linemerge, substring
R = _RAIZ
red = json.load(open(R + r"\datos\red.json", encoding="utf-8"))["tramos"]
playa = json.load(open(R + r"\datos\calles\playa.json", encoding="utf-8"))
eje = linemerge([LineString(t["linea"]) for t in red if t["tipo"] == "primary" and (t.get("nombre") or "").startswith(("Paseo del Atalay", "Paseo de los Castill"))])
if eje.coords[0][0] > eje.coords[-1][0]:
    eje = LineString(list(eje.coords)[::-1])


def junto(de, a, d):
    """Una linea paralela al eje de la calle, a `d` metros hacia el mar, entre los metros `de` y `a` del paseo (0 = la esquina de la avenida de los pinos, junto al club)."""
    g = substring(eje, de, a).offset_curve(-d)
    p = [[round(x, 2), round(y, 2)] for x, y in g.simplify(.05).coords]
    return p if p[0][0] < p[-1][0] else p[::-1]


mar = next(o["linea"] for o in playa["obras"] if o["que"] == "bordillo_mar")
muro_mar = next(o["linea"] for o in playa["obras"] if o["que"] == "muro_mar")
C = {"balaustrada": "#eeece6", "barandilla": "#4f93c4", "hormigon": "#aea698", "murete_crema": "#dcc79e", "tapa_murete": "#b9b0a0", "acera_rosa": "#d9b0a4", "losa_rosa": "#d6b3ac", "bordillo_piedra": "#a39a88",
     "tierra": "#c49a72", "grava": "#cbbba4", "bloque": "#cfc4b6", "ladrillo": "#a4513f", "viga_verde": "#2f6b4d", "poste_verde": "#1f3f38", "globo": "#e9e2cf", "madera": "#4a2f27", "quiosco": "#c3d2da",
     "crema_club": "#dcbd97", "granito": "#4c5a5c", "pizarra": "#7c7d7a", "panel": "#ebe7de", "valla_verde": "#1f5a45", "columna": "#c3c3c8", "carpa": "#ece7d8", "adoquin_gris": "#9a9c9c", "teja": "#b8583c", "galvanizado": "#a9adb0"}
f = {
 "id": "paseo_mar", "nombre": "El paseo y los barcos", "tipo": "paseo", "zona": "cerca", "orden": 1, "seguro": 0.9, "sitio": [1035.0, -830.0], "fincas": [], "sustituye": False,
 "inconfundible": "Una carretera de dos carriles pegada al mar: a un lado, la acera rosa, un murete con barandilla azul celeste y un parque de tierra con eucaliptos y palmeras; detrás, la balaustrada blanca seguida y el Mar Menor lleno de barcas fondeadas. Más allá, la playa, con un murete crema y palmeras canarias gordas.",
 "nota": "Lo que se ve desde el aire (tierra, arena, muelles, barcas, árboles, bancos) está ya en datos\\calles\\playa.json. Aquí va cómo es de cerca, mirado desde la calle. Si no coinciden, manda esto en forma y color, y aquello en el sitio.",
 "colores": C,
 "volumenes": [
  {"que": "prisma", "nombre": "aseos de la playa", "poligono": [[1247.0, -627.6], [1249.0, -624.0], [1258.0, -629.0], [1256.0, -632.6]], "z": [0, 2.6], "color": "quiosco", "nota": "caja prefabricada azul grisáceo muy claro, techo plano con canto blanco; en la cara de la calle, dos ventanucos cuadrados de 40 cm con marco blanco, a 1,7 m; en el costado oeste, una puerta gris. Es la «caseta blanca» de playa.json"},
  {"que": "prisma", "nombre": "bar de la playa", "poligono": [[1216.5, -661.5], [1222.0, -656.0], [1229.5, -663.5], [1224.0, -669.0]], "z": [0, 2.7], "color": "#7a3b30", "nota": "barra de madera granate con el frente abierto y techo plano; mesas y sillas de aluminio al lado del mar"},
  {"que": "prisma", "nombre": "carpa del bar", "poligono": [[1225, -654.5], [1231.5, -648], [1239.5, -654], [1232, -660.5]], "z": [2.5, 3.6], "color": "carpa", "nota": "toldo abovedado crema sobre postes blancos, abierto por los lados"}],
 "caras": [
  {"nombre": "club, por la calle", "linea": [[851.6, -1140.5], [845.0, -1187.5]], "alto": 3.6, "color": "crema_club",
   "nota": "una sola planta baja y larga, techo plano; detrás asoma otra más alta. Zócalo de mampostería de pizarra hasta 0,95 m; pared lisa crema tostada; a 2,6 m, una faja de granito verde oscuro de 35 cm que vuela 10 cm, con focos encima; arriba, 60 cm más de pared y un canto fino marrón. Ventanas blancas de dos hojas, de 1,1 x 1,3 m, con el cajón de la persiana a la vista y 30 cm de persiana bajada. Delante, a 1,6 m, un murete de la misma piedra, de 0,9 m, con pasamanos de tubo de acero"}],
 "sueltos": [
  {"que": "balaustrada", "linea": mar, "alto": 0.92, "color": "balaustrada", "nota": "seguida, por el borde del mar, de punta a punta del parque. Balaustres torneados cada 20 cm, pasamanos y zócalo de 12 cm y un pilar liso cada 4,8 m que sobresale 5 cm, con tapa plana"},
  {"que": "barandilla", "linea": junto(16, 276, 5.9), "alto": 0.55, "sobre": 0.38, "color": "barandilla", "nota": "azul celeste. Dos pletinas (arriba y a 10 cm del murete) y barrotes finos cada 13 cm; una pata cada 2 m"},
  {"que": "barandilla", "linea": junto(291, 345, 6.6), "alto": 0.55, "sobre": 0.38, "color": "barandilla", "nota": "igual que la otra: sigue pasado el semáforo"},
  {"que": "murete", "linea": junto(14, 287, 5.9), "alto": 0.38, "ancho": 0.3, "color": "hormigon", "nota": "hormigón rugoso con la tapa plana, gastado; debajo de la barandilla. Del lado del parque la tierra llega casi arriba"},
  {"que": "murete", "linea": junto(291, 345, 6.6), "alto": 0.38, "ancho": 0.3, "color": "hormigon"},
  {"que": "murete", "linea": junto(366, 432, 6.6), "alto": 0.6, "ancho": 0.3, "color": "murete_crema", "tapa": "tapa_murete", "nota": "revoco rugoso crema, tapa de cemento gris que vuela 3 cm. Empieza y acaba en pico, en rampa"},
  {"que": "murete", "linea": junto(438, 560, 6.0), "alto": 0.7, "ancho": 0.3, "color": "murete_crema", "tapa": "tapa_murete", "nota": "se corta 3 m delante de cada calle que baja a la playa, y ahí el paseo baja en rampa hasta la acera"},
  {"que": "murete", "linea": junto(566, 735, 6.0), "alto": 0.7, "ancho": 0.3, "color": "murete_crema", "tapa": "tapa_murete"},
  {"que": "muro", "linea": [[855.9, -1135.5], [862.6, -1105.0], [868.9, -1084.0]], "alto": 0.45, "color": "hormigon", "nota": "murete bajo; encima, la valla de las pistas"},
  {"que": "valla", "linea": [[855.9, -1135.5], [862.6, -1105.0], [868.9, -1084.0]], "alto": 4.0, "sobre": 0.45, "color": "valla_verde", "nota": "malla electrosoldada verde con postes cuadrados cada 2,5 m y puntal; los 1,9 m de abajo van tapados con tela verde oscura. Dentro, pistas de pádel y de tenis de suelo verde y palmeras altas"},
  {"que": "muro", "linea": [[868.9, -1084.0], [880.5, -1052.0], [893.0, -1024.0], [906.0, -998.0], [917.5, -977.0]], "alto": 1.95, "color": "bloque", "tapa": "#e6ded0", "nota": "bloque de hormigón partido, de cara rota, crema rosado (40 x 20 cm, junta clara), sobre un escalón de hormigón de 15 cm; tapa lisa clara. Detrás asoman tejadillos de teja roja y un techo largo y oscuro de madera, y palmeras muy altas"},
  {"que": "puerta doble", "sitio": [910.5, -989.0], "ancho": 3.0, "alto": 2.1, "color": "#f0efea", "nota": "de lamas de pie blancas entre dos pilares blancos, la salida del club"},
  {"que": "pergola", "sitio": [954.2, -940.6], "rumbo": 35, "largo": 9.0, "ancho": 4.6, "alto": 2.45, "color": "viga_verde", "nota": "seis pilares de ladrillo rojo de 40 x 40 cm y 2,1 m; encima, vigas de madera verde oscuro que vuelan 40 cm y tablas cruzadas. Debajo, bancos. Suelo de losas claras separadas"},
  {"que": "farola de globo", "sitios": [[948.4, -942.5], [952.3, -937.1], [1094.3, -793.8]], "alto": 3.6, "color": "poste_verde", "nota": "poste redondo verde casi negro con la base más gorda y una bola blanca hueso de 45 cm. Hay una cada 12 a 15 m por todo el parque y por el borde del mar; en el parque, algunas llegan a 4,8 m"},
  {"que": "farola de brazo", "cada": 30, "linea": junto(5, 740, -4.6), "alto": 8.5, "color": "galvanizado", "nota": "poste gris galvanizado que arriba se curva sobre la calle y acaba en una luminaria plana; en la acera de las casas. En el paseo de la playa hay otra más moderna, recta, con la luminaria en T"},
  {"que": "banco", "color": "madera", "nota": "listones oscuros con respaldo, de 2 m, patas de hierro. Papelera de listones de madera, redonda, sobre un poste, a un metro de cada banco"},
  {"que": "aparato de gimnasia de troncos", "sitio": [1031.0, -852.0], "color": "#5b3b2a", "nota": "seis barras bajas de madera en fila, de 60 cm de alto"},
  {"que": "barras de ejercicio", "sitio": [1131.0, -790.0], "alto": 2.6, "color": "#22323a", "nota": "tres postes finos con barras arriba"},
  {"que": "semaforo", "sitio": [1105.9, -765.8], "nota": "poste verde oscuro con brazo curvo sobre la calle, en el paso de peatones"},
  {"que": "mastil con bandera", "sitio": [1258.0, -634.0], "alto": 9.0, "nota": "blanco, con una bandera morada pequeña"},
  {"que": "canasta de baloncesto", "sitio": [1274.0, -638.0], "alto": 3.4, "color": "#eef0f0", "nota": "poste blanco y tablero transparente con marco azul, en una pista de patinar rosa"},
  {"que": "columnas grises", "sitios": [[1204, -668], [1208, -664], [1212, -660], [1201, -672], [1206, -674], [1211, -669], [1215, -665]], "alto": 2.7, "color": "columna", "nota": "columnas redondas gris claro con dos anillos, sueltas, sobre una losa; arriba, cables tensados de una a otra. Son la sombra del bar"},
  {"que": "bolardos en pico", "linea": [[831.5, -1207.0], [838.6, -1168.0]], "cada": 1.9, "alto": 0.75, "color": "#50504f", "nota": "de hierro, cuadrados y afilados hacia arriba, en el borde de la acera del club"},
  {"que": "muro", "linea": [[836.2, -1213.0], [844.6, -1187.5]], "alto": 1.75, "color": "panel", "nota": "tapia del patio del club: 0,75 m de pizarra en seco, pilares de la misma piedra cada 3 m y paños lisos blanco hueso entre ellos; detrás, moreras de copa redonda"}],
 "plantas": [
  {"que": "eucalipto", "zona": [[1012, -866], [1030, -838], [1062, -812], [1096, -786], [1105, -796], [1068, -828], [1034, -856]], "cuantos": 16, "alto": [9, 14], "nota": "tronco liso gris crema con placas pardas, retorcido e inclinado; copa alta y rala, de hojas largas que cuelgan, verde ceniza y pardo. Son lo que da carácter al parque; en playa.json salen como «pimentero»"},
  {"que": "pino carrasco", "zona": [[1070, -806], [1128, -770], [1134, -806], [1100, -818]], "cuantos": 8, "alto": [5, 8], "nota": "tronco inclinado, copa en nubes verde oscuro"},
  {"que": "palmera datilera", "sitio": [956.5, -928.5], "cuantos": 9, "alto": [8, 13], "nota": "corro de datileras muy altas y juntas, troncos finos y torcidos, entre la pérgola y los juegos"},
  {"que": "palmera canaria", "linea": junto(362, 735, 9.5), "cada": 8.5, "alto": [3.2, 5.5], "nota": "tronco corto y muy gordo (0,9 a 1,1 m), con cicatrices en rombos; copa ancha de 5 m. En fila por todo el paseo de la playa, cada una en un hueco cuadrado del suelo"},
  {"que": "washingtonia", "sitio": [1145.0, -732.6], "alto": 7.5, "nota": "sola, en la punta, junto a la barandilla azul"},
  {"que": "adelfa", "zona": junto(18, 60, 7.5), "alto": 1.2, "nota": "también detrás del murete de la playa pequeña del sur: matas redondas con flor fucsia y roja"}],
 "suelo": [
  {"que": "acera", "linea": junto(8, 345, 4.8), "ancho": 2.2, "color": "acera_rosa", "dibujo": "ladrillo_10x20", "nota": "adoquín rosa pálido, tumbado, con dibujo de rayas; la del lado del mar"},
  {"que": "acera", "linea": junto(366, 740, 5.4), "ancho": 1.2, "color": "acera_rosa", "dibujo": "ladrillo_10x20"},
  {"que": "bordillo", "linea": junto(8, 345, 3.7), "ancho": 0.25, "alto": 0.13, "color": "bordillo_piedra", "nota": "piedra natural en bloques de 0,8 a 1,2 m, de cantos rotos y tonos distintos; ninguno casa con el de al lado"},
  {"que": "raya continua", "linea": junto(0, 746, 3.2), "ancho": 0.12, "color": "#d9d0b8", "nota": "raya de borde blanca amarillenta, a 30 cm del bordillo, a los dos lados"},
  {"que": "paseo", "linea": junto(366, 740, 11.0), "ancho": 8.0, "color": "losa_rosa", "dibujo": "losa_40", "nota": "losa rosa de 40 cm con tiras; canaleta de rejilla negra a lo largo"},
  {"que": "calzada de adoquin", "poligono": [[823.5, -1262], [829.5, -1262], [838.5, -1210], [842.5, -1170], [836.5, -1168], [831.5, -1210]], "color": "adoquin_gris", "dibujo": "adoquin_en_zigzag", "nota": "delante de la playa pequeña y del club la calle es de adoquín gris a ras de la acera, que es de adoquín salmón (#cfa68d) con cuadros de césped artificial al pie de cada palmera"}],
 "carteles": [],
 "vistas": [
  {"desde": [931.8, -942.9], "rumbo": 59, "cabeceo": 4, "campo": 75, "ojo": 2.35, "se_ve": "la calle, la acera rosa, la barandilla azul, la pérgola de ladrillo y vigas verdes, el corro de palmeras altas y la balaustrada blanca con las barcas detrás"},
  {"desde": [1008.8, -843.4], "rumbo": 92, "cabeceo": 2, "campo": 75, "ojo": 2.35, "se_ve": "eucaliptos torcidos sobre tierra naranja, la barandilla azul en primer plano y el mar entre los troncos"},
  {"desde": [1074.6, -782.6], "rumbo": 89, "cabeceo": 3, "campo": 75, "ojo": 2.35, "se_ve": "el parque abierto, con bancos oscuros, farolas de globo y toda la balaustrada recortada contra el agua"},
  {"desde": [1181.1, -677.2], "rumbo": 56, "cabeceo": 2, "campo": 75, "ojo": 2.35, "se_ve": "la calle con el murete crema, las palmeras canarias en fila y el bar de la playa con sus columnas grises"},
  {"desde": [1300.0, -583.0], "rumbo": 233, "cabeceo": 3, "campo": 75, "ojo": 2.35, "se_ve": "la playa hacia el sur: el murete crema, los setos y, al fondo, las torres"},
  {"desde": [828.6, -1214.7], "rumbo": 40, "cabeceo": 2, "campo": 75, "ojo": 2.35, "se_ve": "la calle de adoquín, los bolardos en pico y la tapia de pizarra y paños blancos del club"}],
 "fotos": [{"ruta": "miradas/bajado/commons", "de": "Wikimedia Commons, CC BY-SA 4.0, 2017: «Mar Menor - Paseo del Atalayón»", "sirve_para": "la balaustrada y las barcas, desde (938, -980)"}],
 "sin_dato": ["el dibujo de los juegos infantiles de cerca", "la cara del club que da al mar", "dónde va cada farola del parque"]
}
json.dump(f, open(R + r"\datos\sitios\paseo_mar.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(json.dumps(f)), eje.length)
