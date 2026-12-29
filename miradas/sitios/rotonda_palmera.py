# -*- coding: utf-8 -*-
"""La rotonda de la palmera, al final de la avenida del Mirador. Escribe datos/sitios/rotonda_palmera.json.
De donde sale: cuatro vistas de calle. El sitio de cada camara se saca de los dos bordes del bordillo de fuera, y los cuatro rayos al mastil se cruzan con menos de 15 cm de diferencia.
El circulo es la isleta que ya tiene la base (radio 8,4). Aerea de 2025 para comprobar. z=0 es el asfalto pegado al bordillo."""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import json
import math

M = [500.8, -527.1]
AZUL, BLANCO = "#4c78a8", "#efebe4"


def polar(rumbo, r):
    a = math.radians(rumbo)
    return [round(M[0] + r * math.sin(a), 2), round(M[1] + r * math.cos(a), 2)]


def circulo(r, n=24):
    return [polar(-360 * i / n, r) for i in range(n)]


def redonda(rumbo, z=2.75, r=6.15, alto=3.1):
    return {"que": "señal redonda azul de rotonda con tres flechas blancas", "sitio": polar(rumbo, r), "alto": alto, "disco": .62, "disco_z": z, "rumbo": rumbo, "color": "azul_senal", "nota": "en poste gris de 6 cm, pegada al bordillo crema; mira a quien entra"}


def islote(nombre, puntos, senal, rumbo):
    return [{"que": "islote", "nombre": nombre, "poligono": puntos, "z": [0, .14], "color": "adoquin", "color2": "azul_vivo", "borde": .22,
             "nota": "isleta en cuña: por dentro adoquín rojo; el borde, piezas de medio metro pintadas dos azules y dos blancas. Alrededor, raya blanca de 15 cm en el asfalto"}], \
           [{"que": "señal redonda azul con una flecha blanca hacia abajo a la derecha", "sitio": senal, "alto": 1.75, "disco": .62, "disco_z": 1.4, "rumbo": rumbo, "color": "azul_senal", "nota": "poste gris corto, en la punta del islote; mira a quien llega a la rotonda"}]


islotes = [islote("avenida Academia, suroeste", [[489.73, -537.89], [490.83, -538.78], [487.3, -543.2], [486.7, -542.9]], [490.1, -538.8], 220),
           islote("avenida España, sureste", [[512.8, -537.69], [512.11, -538.71], [515.17, -540.87], [515.65, -540.4]], [512.9, -538.5], 131),
           islote("avenida Academia, noreste", [[509.77, -514.79], [511.0, -515.32], [513.64, -510.98], [513.25, -510.89]], [510.9, -514.4], 40),
           islote("avenida del Mirador, noroeste", [[488.73, -517.89], [489.32, -516.68], [485.38, -514.37], [485.21, -514.68]], [488.65, -517.15], 306)]

# estrelitzias gigantes: son las «palmeras» de la rotonda
A, B_, C = polar(243, 4.5), polar(132, 4.2), polar(13, 4.1)
plantas = [
    {"que": "estrelitzia gigante", "sitio": A, "alto": 4.8, "copa": 2.2, "z0": .35, "color": "hoja_ancha", "tronco": "#8d8472",
     "nota": "la que parece una palmera: un tronco gris pelado de 3 m, de 20 cm de grueso, y arriba un abanico de diez hojas anchas de platanera, rajadas y arqueadas, de 1,3 m. Al pie, una mata de hojas jóvenes de 1,9 m de alto y 1,8 de ancho"},
    {"que": "mata de estrelitzia", "sitio": polar(243, 4.9), "alto": 1.9, "copa": 1.8, "z0": .3, "color": "hoja_ancha", "nota": "la mata del pie: hojas de pala, derechas, verde amarillento, las de abajo secas y pardas"},
    {"que": "mata de estrelitzia", "sitio": B_, "alto": 2.4, "copa": 2.3, "z0": .35, "color": "hoja_ancha", "nota": "la más tupida: varios pies juntos, sin tronco; hojas de pala de 1,2 m, con muchas secas colgando"},
    {"que": "mata de estrelitzia", "sitio": C, "alto": 2.0, "copa": 1.8, "z0": .35, "color": "hoja_ancha", "nota": "igual, algo más baja. De su centro sale un tallo fino de unos 4 m con pocas hojas"},
    {"que": "arbolito", "sitio": polar(188, 4.0), "alto": 1.4, "copa": .7, "z0": .35, "color": "#8b8a4c", "nota": "recién plantado: un palito con cuatro hojas"},
    {"que": "arbusto", "sitio": polar(89, 3.4), "alto": 1.0, "copa": .9, "z0": .4, "color": "#6d7a3f"},
] + [{"que": "cica", "sitio": polar(r, d), "alto": 1.5, "copa": 1.9, "z0": 1.0, "color": "cica",
      "nota": "dentro de la jardinera: tronco gordo de 30 cm y corona de plumas rígidas, verde muy oscuro, que se abre como un paraguas. Las cuatro juntas tapan el pie del mástil"} for r, d in ((228, 1.25), (318, 1.2), (43, 1.25), (138, 1.2))]

f = {
    "id": "rotonda_palmera", "nombre": "La rotonda de la palmera", "tipo": "rotonda", "zona": "cerca", "orden": 1, "seguro": 0.92,
    "sitio": M, "fincas": [], "sustituye": False,
    "sustituye_es": "se pone encima de la isleta de datos/aceras (la misma, radio 8,4). El asfalto, las rayas y las aceras de alrededor son los de la base",
    "z_es": "z=0 es el asfalto junto al bordillo. Las plantas llevan `z0`: el alto del suelo donde nacen",
    "inconfundible": "Una rotonda redonda con un ancho anillo de adoquín rojo, bordillo a tramos azules y blancos y, en medio, una jardinera redonda azul fuerte llena de cicas. De ella sale un mástil altísimo con seis focos en corona. Sobre el césped, matas de hoja de platanera; una ha echado tronco y parece una palmera.",
    "colores": {"adoquin": "#cf9a92", "azul": AZUL, "azul_vivo": "#5b9bd6", "blanco": BLANCO, "crema": "#cfc5a8", "cesped": "#8b8f50", "azul_jardinera": "#0f62b0", "grava": "#dcdad3", "piedra": "#a79e8c", "mastil": "#aab4b9",
                "hoja_ancha": "#7b8640", "hoja_seca": "#8f7146", "cica": "#46502e", "azul_senal": "#1b5192", "morado": "#7a2557", "galvanizado": "#9aa3a7", "raya": "#ebe9e3", "rejilla": "#4a4b4c"},
    "volumenes": [
        {"que": "monton", "poligono": circulo(6.0), "z": [.22, .6], "color": "cesped", "nota": "césped algo seco, en loma muy suave: 22 cm en el borde y 60 junto a la jardinera"},
        {"que": "cilindro", "centro": M, "radio": 2.3, "z": [.45, 1.1], "color": "azul_jardinera", "techo": "grava",
         "nota": "la jardinera: murete redondo de piedra plana de unos 60 cm de alto, pintado de azul fuerte y desconchado por abajo, donde asoma la piedra clara. Por dentro va llena de grava blanca hasta arriba, un poco abombada"}],
    "caras": [],
    "sueltos": [
        {"que": "torre de luz", "sitio": M, "z": [1.0, 13.7], "alto": 13.7, "diametro": [.3, .16], "color": "mastil",
         "corona": {"z": [13.6, 14.4], "diametro": 2.6, "focos": 6, "aro": 1.2}, "nota": "mástil redondo de acero galvanizado en el centro exacto. Arriba, un aro con seis focos planos rectangulares de 60 x 35 cm en estrella, vueltos hacia fuera y un poco hacia abajo. De noche ilumina toda la rotonda con luz blanca"}],
    "plantas": plantas,
    "suelo": [
        {"que": "bordillo", "centro": M, "radio": 8.4, "ancho": .25, "alto": .14, "color": "azul", "color2": "blanco", "cada": 1.0,
         "nota": "a tramos de un metro (dos piezas azules, dos blancas), 26 de cada. Está gastado: el azul es claro por el suroeste y casi negro (#2f3a49) por el resto"},
        {"que": "adoquin", "centro": M, "radio": [6.15, 8.15], "color": "adoquin", "pieza": [.2, .1], "nota": "el anillo rojo: 2 m de ancho, en cuesta suave hacia la calzada (de 0,14 a 0,2 m)"},
        {"que": "bordillo", "centro": M, "radio": 6.1, "ancho": .12, "alto": .1, "color": "crema", "nota": "bordillo fino de hormigón crema, sin pintar, entre el adoquín y el césped"},
        {"que": "raya", "centro": M, "radio": 9.05, "ancho": .15, "color": "raya", "nota": "raya blanca continua en el asfalto, a medio metro del bordillo"},
        {"que": "rejilla", "linea": [[486.5, -522.4], [493.5, -513.0]], "ancho": .4, "color": "rejilla", "nota": "canal de desagüe con rejilla de hierro que cruza la avenida del Mirador de lado a lado, cortado por el islote"},
        {"que": "rejilla", "linea": [[495.9, -511.4], [502.1, -511.4]], "ancho": .4, "color": "rejilla", "nota": "igual, en la bocacalle del norte"}] + [q for a, _ in islotes for q in a],
    "carteles": [redonda(204), redonda(118), redonda(16), redonda(288)] + [q for _, b in islotes for q in b] + [
        {"que": "cartel de dirección, en flecha hacia la derecha", "texto": "Facultad Ciencias del Deporte", "sitio": [495.6, -523.8], "z": [2.45, 2.9], "alto": .45, "largo": 1.47, "rumbo": 315, "color": "morado", "postes": 2,
         "nota": "letra blanca en dos renglones, sobre dos postes grises separados 80 cm, en el anillo rojo. Mira a la avenida del Mirador. Por detrás es gris"},
        {"que": "valla publicitaria", "linea": [[506.8, -546.9], [503.4, -548.6]], "z": [2.2, 5.35], "color": "#dfe3dd", "seguro": .6, "nota": "panel blanco con un rectángulo verde, sobre dos postes metálicos, en el solar del sur; mira a la rotonda. Es un anuncio: sin marca ni texto"},
        {"que": "valla publicitaria", "linea": [[503.0, -548.6], [500.2, -549.8]], "z": [2.25, 5.3], "color": "#8fa3a0", "seguro": .6, "nota": "al lado de la otra: fondo verde agua con una figura oscura. Sin marca ni texto"}],
    "alrededor": "Al este, los bloques amarillos de cuatro plantas con celosías blancas; al norte, la fila de casas pardas con teja; al sur, un solar de tierra con valla baja amarilla. Al oeste había una fila de vallas publicitarias grandes sobre una tapia: en la aérea de 2025 ya no están y hay una obra",
    "vistas": [
        {"desde": [481.7, -542.6], "rumbo": 47, "cabeceo": -6, "campo": 75, "ojo": 2.35, "se_ve": "llegando por la avenida del suroeste: la rotonda entera, la estrelitzia alta a la izquierda del mástil y los bloques amarillos detrás"},
        {"desde": [516.6, -545.4], "rumbo": 316, "cabeceo": -6, "campo": 75, "ojo": 2.35, "se_ve": "llegando por la avenida España: la mata grande delante de la jardinera azul y las casas pardas al fondo"},
        {"desde": [518.6, -508.3], "rumbo": 220, "cabeceo": -6, "campo": 75, "ojo": 2.35, "se_ve": "llegando por el noreste: la jardinera azul con la grava blanca y las cicas, sin nada delante"},
        {"desde": [482.4, -509.3], "rumbo": 130, "cabeceo": -6, "campo": 75, "ojo": 2.35, "se_ve": "llegando por la avenida del Mirador: el cartel morado, la rejilla que cruza la calle y el solar del fondo"}],
    "fotos": [],
    "copa_es": "`copa` es el diámetro, en metros",
    "linda_con": "Las isletas pintadas en rojo y blanco de datos/marcas son estas mismas cuñas: en la calle están levantadas y pintadas en azul y blanco",
    "sin_dato": ["las vistas son de dos fechas: en la del noroeste, más vieja, el bordillo y la jardinera estaban sin pintar. Se da lo pintado, que casa con la aérea de 2025", "si el tallo alto de la mata del norte sigue en pie", "la cola de los islotes, a unos 50 cm", "cómo está hoy la obra del oeste"],
}
json.dump(f, open(_RAIZ + "/datos/sitios/rotonda_palmera.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("rotonda_palmera escrita")
