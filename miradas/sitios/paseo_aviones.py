# -*- coding: utf-8 -*-
"""El paseo de los aviones (Museo Aeronautico Tiflologico): maquetas de aluminio para tocar, por el paseo de La Ribera. Ficha sencilla, de fotos libres."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from torre_ribera_piezas import escribe

F = "miradas/bajado/commons/fotos/MAT - %s.jpg"
PED = {"tam": [.5, .45, 1.05], "color": "corten", "nota": "acero oxidado: por delante recto con letras caladas (SAN JAVIER CIUDAD DEL AIRE y un avioncito); por detras, curvo como una C. Arriba, tapa inclinada con dos placas grises y dos cuadraditos"}


def avion(modelo, sitio, rumbo, largo, ancho, partes, foto):
    return {"que": "maqueta_de_avion", "modelo": modelo, "sitio": sitio, "rumbo": rumbo, "tam": {"largo": largo, "ancho_de_alas": ancho}, "z": [1.35, 1.75], "color": "aluminio", "acabado": "aluminio fundido, gris con manchas mates; numeros en relieve, sin pintar",
            "partes": partes, "pedestal": PED, "apoyo": "un brazo curvo de acero oxidado de 30 cm entre el pedestal y la panza", "foto": F % foto}


def banco(sitio, rumbo, color, nota):
    return {"que": "banco_ala", "sitio": sitio, "rumbo": rumbo, "tam": [2.0, .55, .48], "color": color, "patas": "negro", "nota": "banco con forma de ala de avion, sobre dos patas negras; " + nota}


def murete(a, b, brazo):
    return {"que": "murete", "linea": [a, b], "alto": .65, "grueso": .25, "color": "azul", "rotulo": {"texto": "AYUNTAMIENTO DE SAN JAVIER / CIUDAD DEL AIRE", "color": "blanco", "alto_letra": .22}, "nota": "azul claro arriba y azul fuerte abajo, letras blancas. En ángulo sale otro murete %s con la silueta de un avion; dentro del ángulo, cesped artificial" % brazo}


escribe({
    "id": "paseo_aviones", "nombre": "El paseo de los aviones", "tipo": "monumento", "zona": "lejos", "orden": 1, "seguro": 0.8,
    "sitio": [385.0, -2440.0], "fincas": [], "sustituye": False,
    "inconfundible": "Aviones de metal en pequeño, sobre pedestales oxidados, repartidos por el paseo de la playa; al lado de cada uno, un banco con forma de ala. El primero tiene un poste con dos cintas en espiral, roja y amarilla, y siete avioncitos que salen volando: la Patrulla Águila.",
    "colores": {"aluminio": "#a3a8ad", "corten": "#84482c", "placa": "#b5b2a4", "azul": "#1f7dbd", "azul_claro": "#43a5d6", "blanco": "#f1efe9", "negro": "#26262a", "rojo": "#b3262b", "amarillo": "#e3c21f", "naranja": "#e8661f", "gris_claro": "#cfd5d3", "cesped": "#4d7a35", "poste": "#8c9296", "losas": "#b77765", "losas_mar": "#b39c88"},
    "volumenes": [],
    "caras": [],
    "sueltos": [
        {"que": "poste_patrulla", "sitio": [386.3, -2300.7], "z": [0, 9.0], "radio": .13, "color": "poste", "foto": F % "CASA C-101 Mirlo - banco y formación",
         "partes": [{"que": "espiral", "color": "rojo", "z": [3.2, 5.6], "radio": .8, "vueltas": 1.75, "grueso": .06}, {"que": "espiral", "color": "amarillo", "z": [3.5, 5.6], "radio": .75, "vueltas": 1.5, "grueso": .06}, {"que": "espiral", "color": "rojo", "z": [3.8, 5.5], "radio": .8, "vueltas": 1.25, "grueso": .06},
                    {"que": "avioncitos", "cuantos": 7, "tam": [.38, .32], "color": "aluminio", "formacion": "en cuña: tres, luego dos, uno y uno", "z": [5.2, 6.3], "hacia": 200, "separados_del_poste": [.8, 2.2], "nota": "van pinchados en la punta de las tres cintas, subiendo y girando hacia un lado"}]},
        avion("CASA C-101 Aviojet (Mirlo), el de la Patrulla Águila", [385.6, -2301.1], 255, 1.55, 1.35, "morro afilado, cabina alta de dos plazas en fila, ala baja recta, dos tomas de aire cuadradas a los lados y cola alta", "CASA C-101 Mirlo"),
        banco([380.2, -2295.9], 345, "gris_claro", "gris claro con la punta roja, dos rayos rojos de borde amarillo y una escarapela"),
        avion("Hispano Aviación HA-200 Saeta", [361.4, -2342.7], 250, 1.4, 1.65, "fuselaje de pez, morro con boca redonda, ala baja recta con un deposito largo en cada punta y cola alta", "HA-200 Saeta"),
        banco([354.9, -2347.3], 340, "gris_claro", "gris"),
        {"que": "panel_de_foto", "sitio": [351.4, -2417.9], "rumbo": 200, "tam": [2.1, .1, 2.3], "color": "blanco", "rotulo": {"texto": "AYUNTAMIENTO DE SAN JAVIER / CIUDAD DEL AIRE", "color": "negro"}, "nota": "panel blanco para hacerse fotos: dos pilotos en mono azul y verde y un nino de rojo, sin cara: el hueco es para asomarse", "foto": F % "photocall"},
        {"que": "atril", "sitio": [350.3, -2426.8], "rumbo": 200, "tam": [1.0, .1, 1.6], "color": "blanco", "marco": "corten", "nota": "el indice del recorrido"},
        avion("North American T-6 Texan", [356.4, -2432.2], 240, 1.3, 1.85, "motor redondo de estrella con helice, cabina larga de cristal con muchos marcos, ala baja en punta redonda, rueda atras; numero 793-25", "T-6 Texan"),
        banco([346.6, -2432.0], 300, "amarillo", "amarillo con escarapela roja y amarilla"),
        murete([354.2, -2429.4], [359.0, -2431.0], "blanco"),
        avion("Beechcraft T-34 Mentor", [389.0, -2505.2], 250, 1.25, 1.45, "avion de helice pequeno, morro corto, cabina larga, ala baja y cola recta", "Beechcraft T-34 Mentor"),
        banco([383.8, -2506.5], 300, "gris_claro", "gris con la punta naranja y escarapela roja y amarilla"),
        murete([389.4, -2503.2], [394.0, -2505.0], "negro"),
        avion("Dornier J Wal, el hidroavión del Plus Ultra", [431.8, -2589.8], 235, 1.35, 1.95, "barco con alas: casco de lancha, ala alta recta sobre el fuselaje con dos motores en fila encima, uno delante y otro detras, y flotadores cortos a los lados", "Dornier J Wal"),
        banco([426.4, -2591.6], 300, "gris_claro", "gris"),
        murete([432.0, -2587.8], [436.8, -2589.6], "negro")],
    "plantas": [{"que": "datilera", "sitio": s, "alto": h} for s, h in (([392.0, -2498.0], 6.5), ([383.0, -2500.5], 9.0), ([352.0, -2424.0], 8.5), ([360.0, -2425.5], 9.0), ([428.0, -2584.0], 8.0))],
    "suelo": [{"que": "cesped", "poligono": [[353.0, -2428.6], [359.0, -2430.6], [361.0, -2425.0], [354.5, -2422.6]], "color": "cesped"}, {"que": "cesped", "poligono": [[389.0, -2502.8], [386.5, -2496.0], [380.5, -2498.2], [384.0, -2503.8]], "color": "cesped"}, {"que": "cesped", "poligono": [[431.6, -2587.4], [429.0, -2580.8], [423.2, -2583.0], [426.6, -2588.4]], "color": "cesped"}],
    "carteles": [],
    "vistas": [{"desde": [380.6, -2294.6], "rumbo": 142, "cabeceo": 0, "campo": 60, "ojo": 1.6, "se_ve": "el banco ala, el avion Mirlo y el poste de la patrulla con el mar detras", "foto": F % "CASA C-101 Mirlo - banco y formación"}],
    "fotos": [{"ruta": F % n, "de": "Wikimedia Commons, 2020-21, CC BY-SA 4.0", "sirve_para": q} for n, q in (("CASA C-101 Mirlo", "el pedestal y el C-101"), ("CASA C-101 Mirlo - banco y formación", "el poste con las cintas y los siete avioncitos"), ("HA-200 Saeta", "el Saeta"), ("T-6 Texan", "el Texan"), ("Beechcraft T-34 Mentor", "el Mentor y el murete azul"), ("Dornier J Wal", "el hidroavion"), ("photocall", "el panel de los pilotos"), ("T-6 Texan - banco", "el banco amarillo"), ("Beechcraft T-34 Mentor - banco", "el banco gris y naranja"))],
    "nota": "Cada sitio viene de la posicion apuntada en su foto: puede bailar 2 o 3 m. Los tamanos estan sacados de la foto, comparando con el pedestal.",
    "sin_dato": ["el rumbo exacto del Saeta y del Texan", "los bancos del Saeta y del Dornier (color)", "que hay en el parque Patrulla Aguila, (433,-2640)"]
})
