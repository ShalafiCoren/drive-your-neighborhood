import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
# -*- coding: utf-8 -*-
import json
import math

EJE, BUJE = [2749.1, 219.9], [2748.45, 217.8]


def en_la_torre(rumbo, z):                                    # un punto de la pared redonda, mirando hacia `rumbo` (0 norte, horario)
    r = 2.32 - (2.32 - 2.0) * z / 6.5
    t = math.radians(rumbo)
    return [round(EJE[0] + r * math.sin(t), 2), round(EJE[1] + r * math.cos(t), 2)]


huecos = [{"que": "puerta", "sitio": en_la_torre(241, 1), "z": [0.1, 1.95], "ancho": 0.95, "rumbo": 241, "color": "madera_azul", "nota": "dos hojas de tablas, metida 15 cm en el muro"}]
for r in (241, 333, 150):
    huecos += [{"que": "ventana", "sitio": en_la_torre(r, 3.8), "z": [3.35, 4.3], "ancho": 0.6, "rumbo": r, "color": "madera_azul", "nota": "hueco derecho con contraventana cerrada, metida 12 cm"},
               {"que": "ventana", "sitio": en_la_torre(r, 5.5), "z": [5.2, 5.95], "ancho": 0.48, "rumbo": r, "color": "madera_azul", "nota": "la de arriba, mas pequena"}]

TORRE = [[2725.76, 202.96], [2726.93, 206.77], [2730.69, 205.71], [2729.58, 201.89]]


def crece(p, d):
    cx, cy = sum(a for a, _ in p) / 4, sum(b for _, b in p) / 4
    return [[round(cx + (a - cx) * (1 + d / 2.0), 2), round(cy + (b - cy) * (1 + d / 2.0), 2)] for a, b in p]


def paredes(l):                                               # debajo de cada tejado, sus paredes encaladas hasta el alero
    o = []
    for v in l:
        if v["que"] == "dos_aguas":
            o.append({"que": "prisma", "nombre": "paredes de la " + v["nombre"], "poligono": v["poligono"], "z": [0, v["z"][0]], "color": "cal"})
        o.append(v)
    return o


f = {
 "id": "molino_quintin", "nombre": "El molino de Quintín", "tipo": "molino", "zona": "lejos", "orden": 1, "seguro": 0.93,
 "sitio": EJE, "fincas": ["30036A00609005"], "sustituye": True,
 "inconfundible": "Un molino de sal: torre redonda blanca, tejado en punta de tablas casi negras y ocho palos largos y pelados, sin velas, abiertos como una araña y unidos por cuerdas. Delante, una caseta blanca muy alta y estrecha con tejadillo de teja; detrás, el agua de las salinas.",
 "colores": {"cal": "#f1ece2", "desconchon": "#bda687", "tablas": "#3b3835", "palo": "#2e2723", "madera_azul": "#7f93a1", "uralita": "#c0a988", "teja": "#c1754f", "teja_vieja": "#b8905f", "tierra": "#dcc6ab",
             "muro_canal": "#75695c", "valla": "#2f4a40", "adoquin": "#cc9f88", "agua": "#3f5a58", "farola": "#e6e6e2", "hierro": "#5c7168", "puerta_gris": "#8d9296"},
 "volumenes": [
  {"que": "cilindro", "nombre": "torre", "centro": EJE, "radio": 2.32, "radio_arriba": 2.0, "z": [0, 6.5], "color": "cal", "acabado": "cal a mano, con desconchones de 0,3 a 1 m en la mitad de abajo (color desconchon), sobre todo al sur y al oeste"},
  {"que": "cono", "nombre": "tejado", "centro": EJE, "radio": 2.2, "radio_arriba": 0.1, "z": [6.4, 9.7], "color": "tablas", "acabado": "tablas verticales finas, algo desiguales en el borde de abajo",
   "nota": "por el lado de las aspas (rumbo 198) el cono esta cortado a plomo: un frente plano de tablas de 1,6 m de ancho con un hueco negro por donde sale el eje"},
  {"que": "prisma", "nombre": "caseta alta", "poligono": TORRE, "z": [0, 7.95], "color": "cal", "acabado": "revoco blanco liso, con algun roto gris abajo"},
  {"que": "prisma", "nombre": "cornisa de la caseta", "poligono": crece(TORRE, 0.22), "z": [7.95, 8.45], "color": "cal", "nota": "la pared se abre en curva 25 cm hacia fuera, justo bajo el tejado"},
  {"que": "piramide", "nombre": "tejado de la caseta", "poligono": crece(TORRE, 0.26), "z": [8.45, 10.3], "teja": "teja", "color": "teja", "alero": 0.1, "nota": "cuatro aguas de teja curva; los cantos y el borde, casi negros de suciedad"},
  {"que": "prisma", "nombre": "bajo de la caseta", "poligono": [[2730.69, 205.71], [2726.93, 206.77], [2727.1, 207.38], [2731.45, 206.15], [2731.28, 205.54]], "z": [0, 3.2], "color": "cal", "nota": "cuerpo bajo pegado a la cara norte; su techo hace de balcon"},
  {"que": "dos_aguas", "nombre": "nave larga", "poligono": [[2741.0, 231.6], [2745.3, 232.6], [2749.3, 246.1], [2745.71, 247.34]], "z": [2.7, 4.55], "cumbrera": [[2743.2, 232.1], [2747.5, 246.7]], "color": "cal", "teja": "uralita", "alero": 0.15, "nota": "tejado de uralita ondulada beige; la punta del hastial sobresale medio metro"},
  {"que": "dos_aguas", "nombre": "colgadizo de la nave", "poligono": [[2736.69, 232.15], [2741.38, 230.42], [2744.9, 240.2], [2740.39, 242.22]], "z": [1.75, 4.25], "cumbrera": [[2741.38, 230.42], [2744.9, 240.2]], "color": "cal", "teja": "uralita", "alero": 0.1, "nota": "una sola agua: la cumbrera es su borde este y cae hacia el canal"},
  {"que": "dos_aguas", "nombre": "casita de delante", "poligono": [[2741.38, 230.42], [2742.66, 228.43], [2746.82, 231.04], [2745.32, 233.75]], "z": [3.4, 4.25], "cumbrera": [[2741.38, 230.42], [2745.32, 233.75]], "color": "cal", "teja": "teja_vieja", "alero": 0.05, "nota": "una sola agua que cae hacia el molino, de teja curva amarillenta"},
  {"que": "dos_aguas", "nombre": "casita de teja naranja", "poligono": [[2750.9, 239.2], [2752.9, 231.1], [2757.3, 231.9], [2755.2, 240.2]], "z": [2.9, 4.7], "cumbrera": [[2753.1, 239.7], [2755.2, 231.5]], "color": "cal", "teja": "teja", "alero": 0.1, "nota": "la mitad norte del tejado es de teja vieja, mas parda; el hastial del sur, blanco y liso"}],
 "caras": [
  {"nombre": "caseta por el norte", "linea": [[2730.69, 205.71], [2726.93, 206.77]], "piezas": [
   {"que": "hueco", "tipo": "puerta", "x": [0.75, 1.6], "d": 0.05, "z": [3.2, 5.4], "color": "puerta_gris", "marco": "puerta_gris", "marco_ancho": 0.05, "nota": "da al balcon"},
   {"que": "barandilla", "x": [-0.4, 3.9], "d": -0.6, "z": [3.2, 4.2], "color": "hierro", "nota": "tubo fino, solo dos barras"},
   {"que": "hueco", "tipo": "puerta", "x": [1.5, 3.0], "d": -0.65, "z": [0.1, 2.45], "color": "puerta_gris", "nota": "porton de chapa de dos hojas en el bajo"}]},
  {"nombre": "nave por el sur", "linea": [[2736.69, 232.15], [2741.38, 230.42]], "piezas": [
   {"que": "hueco", "tipo": "puerta", "x": [3.1, 4.0], "d": 0.08, "z": [0.1, 2.1], "color": "madera_azul"}]}],
 "sueltos": [
  {"que": "aspas de molino", "sitio": BUJE, "sitio_es": "el buje, donde se cruzan los palos", "z": 7.8, "rumbo": 198, "sube": 14, "sube_es": "grados: el eje no es plano, apunta un poco hacia arriba",
   "palos": 8, "largo": 6.9, "grueso": [0.2, 0.1], "primero": 0, "primero_es": "uno de los palos esta derecho hacia arriba; los demas, cada 45 grados", "color": "palo",
   "punta_arriba_z": 14.3, "punta_abajo_z": 0.8, "eje_de_tejado_a_buje": 2.0,
   "palo_delante": {"largo": 3.7, "grueso": 0.12, "nota": "sale del buje hacia delante, siguiendo el eje"},
   "cuerdas": "una cuerda fina une las ocho puntas en rueda, y otras van de cada punta a la del palo de delante. Se ven como hilos",
   "giran": "no: los palos estan fijos y sin velas. En el juego pueden girar despacio"},
  {"que": "palo de cola", "de": [2749.8, 222.0, 6.5], "a": [2753.5, 226.1, 0.1], "grueso": 0.22, "color": "palo", "nota": "tronco que baja del tejado al suelo por detras, con un puntal en cruz cerca del pie"},
  {"que": "remate", "sitio": EJE, "z": [9.65, 10.15], "color": "tablas", "nota": "dos bolas de madera, una sobre otra, y una punta"}] + huecos + [
  {"que": "farola", "sitio": [2718.5, 213.8], "alto": 9.4, "color": "farola", "nota": "poste blanco liso con una sola lampara plana en la punta, hacia el aparcamiento"},
  {"que": "farola", "sitio": [2733.1, 243.4], "alto": 10.2, "color": "farola", "nota": "igual que la otra"},
  {"que": "valla", "linea": [[2717.6, 203.5], [2727.3, 225.5], [2736.0, 253.0]], "alto": 1.6, "color": "valla", "nota": "malla verde de barrotes finos, con postes cada 2,5 m, al borde del canal. Delante, la acera de adoquin; detras, el muro del canal"}],
 "plantas": [
  {"que": "mata de saladar", "sitio": s, "alto": 0.7, "nota": "matas bajas y redondas, verde gris"} for s in ([2751.0, 215.4], [2753.8, 216.6], [2759.0, 230.5], [2750.8, 244.6], [2747.2, 232.8])],
 "suelo": [
  {"que": "tierra", "poligono": [[2727.5, 201.5], [2733.0, 225.0], [2741.0, 250.0], [2750.0, 250.0], [2757.0, 229.5], [2765.0, 216.0], [2790.0, 214.5], [2790.0, 211.0], [2765.0, 210.0], [2752.0, 205.0], [2745.0, 202.0]], "color": "tierra", "nota": "tierra clara y pisada, con el camino que sale hacia el este por el borde de las salinas"},
  {"que": "canal", "poligono": [[2718.5, 203.0], [2725.5, 201.5], [2733.0, 222.5], [2742.5, 249.5], [2736.5, 251.5], [2728.0, 226.0]], "color": "agua", "muro": "muro_canal", "nota": "el agua queda 1,2 m por debajo de la acera, entre muros de obra; dos compuertas lo cruzan, en y=204 y en y=224"},
  {"que": "balsa pequena", "poligono": [[2739.6, 218.0], [2738.9, 216.2], [2741.6, 212.0], [2742.7, 212.4]], "color": "agua", "muro": "cal", "nota": "pileta de obra con el borde encalado, 40 cm sobre la tierra"},
  {"que": "acera", "linea": [[2716.0, 204.0], [2726.0, 226.0], [2734.6, 253.0]], "ancho": 2.6, "color": "adoquin", "nota": "adoquin rojizo; el bordillo es alto, de 25 cm. Pegado, un carril bici de asfalto de 2 m"}],
 "carteles": [],
 "vistas": [
  {"desde": [2699.2, 209.2], "rumbo": 70, "cabeceo": -7, "campo": 75, "ojo": 2.35, "se_ve": "desde la calle del paseo: el molino en el centro, la caseta alta a la derecha y las naves blancas a la izquierda"},
  {"desde": [2715.0, 223.8], "rumbo": 93, "cabeceo": -7, "campo": 75, "ojo": 2.35, "se_ve": "desde el aparcamiento: el molino casi de lado, con las aspas a la derecha y la puerta azul gris; detras, la balsa grande"},
  {"desde": [2757.5, 190.5], "rumbo": 344, "cabeceo": -8, "campo": 60, "ojo": 1.6, "se_ve": "desde el paseo, al otro lado del agua: las aspas de frente",
   "foto": "miradas/bajado/commons/fotos/Molino en las salinas.jpg"}],
 "fotos": [
  {"ruta": "miradas/bajado/commons/fotos/Molino en las salinas.jpg", "de": "Wikimedia Commons, CC BY-SA 4.0, 2019", "sirve_para": "la mejor: las aspas de frente, el tejado de tablas y las casitas, como ahora"},
  {"ruta": "miradas/bajado/commons/fotos/San Pedro Del Pinatar Salinas Paseo.jpg", "de": "Wikimedia Commons, CC BY-SA 4.0, 2016", "sirve_para": "el molino desde el paseo, con el canal delante"},
  {"ruta": "miradas/bajado/commons/fotos/Molino de viento en el Mar Menor.jpg", "de": "Wikimedia Commons, CC BY 2.0, 2018", "sirve_para": "la silueta a contraluz, con el palo de cola"},
  {"ruta": "miradas/bajado/commons/fotos/Molino de Quintín, Salinas de San Pedro del Pinatar (6065429806).jpg", "de": "Wikimedia Commons, CC BY 2.0, 2011", "sirve_para": "el lado de la puerta. Es de antes de arreglar el tejado: ahora no le faltan tablas"},
  {"ruta": "miradas/bajado/commons/fotos/Ezequiela's windmill - Windmill at San Pedro del Pinetar, Mar Menor.jpg", "de": "Wikimedia Commons, CC BY-SA 3.0, 2013", "sirve_para": "las aspas de frente y de cerca (el titulo dice otro molino, pero es este). El tejado ya no esta roto"}],
 "sin_dato": ["la cara este de la torre", "la columna de ventanas de rumbo 150 se ve en una foto, sin medir", "la escalera que sube al balcon de la caseta"]
}
f["volumenes"] = paredes(f["volumenes"])
json.dump(f, open(_RAIZ + "/datos/sitios/molino_quintin.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
