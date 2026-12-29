# -*- coding: utf-8 -*-
"""Escribe datos/sitios/hamburgueseria_sola.json. Medido con tres vistas de calle cruzadas (el mastil cuadra a 5 cm) y la foto aerea de 2025."""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import json

C = {"torre_parda": "#6b5346", "pared": "#ad978c", "franja": "#7d2f39", "piedra": "#9c8a78", "azotea": "#b9ad98", "rojo": "#b5383f", "naranja": "#e07a45", "rojo_letra": "#b03a2a", "blanco": "#efeee9", "poste": "#534d4c", "negro": "#2b2c30",
     "chapa": "#d9dadb", "azul": "#1f5a80", "cesped": "#6f9a45", "verde_plazas": "#8fc3a3", "acera": "#dfae97", "asfalto": "#74757a"}
N, O, S, E = [-201.7, 481.5], [-209.9, 472.7], [-192.5, 457.2], [-184.8, 465.8]

f = {
 "id": "hamburgueseria_sola", "nombre": "La otra hamburguesería y la gasolinera", "tipo": "restaurante y gasolinera", "zona": "cerca", "orden": 2, "seguro": 0.78, "sitio": [-190.0, 478.0],
 "fincas": [], "sustituye": True,
 "inconfundible": "Un mástil pardo de 17 metros con la hamburguesa de Burger King arriba y dos chapas ovaladas debajo; al pie, una caja baja gris topo con una torre parda en la esquina y, al lado, la gasolinera de techo plano con la franja roja.",
 "nota": "z = 0 es el asfalto del aparcamiento; la avenida va 1 m más alta. En el Catastro la finca es 2986507XG9828F, la del parque comercial entero: solo sobra su trozo F_part2 (305 m2), que está corrido. Las naves grandes de la finca no son de esta ficha.",
 "colores": C,
 "volumenes": [
  {"que": "prisma", "nombre": "restaurante", "poligono": [N, O, S, E], "z": [0, 5.0], "color": "pared", "techo": "azotea", "nota": "azotea con placas solares y máquinas; una chimenea de chapa asoma 1,5 m"},
  {"que": "prisma", "nombre": "torre de la esquina", "poligono": [N, [-204.2, 478.8], [-201.6, 476.4], [-199.1, 479.1]], "z": [0, 6.65], "color": "torre_parda"},
  {"que": "prisma", "nombre": "torre de atrás", "poligono": [[-208.1, 474.6], O, [-206.6, 469.8], [-204.8, 471.7]], "z": [5.0, 6.6], "color": "torre_parda", "nota": "asoma sobre el tejado; de la calle solo se ve su parte alta"},
  {"que": "prisma", "nombre": "juegos de los niños", "poligono": [[-194.5, 457.3], [-197.2, 454.3], [-190.4, 446.5], [-185.7, 451.3]], "z": [0, 4.0], "color": "blanco", "nota": "cubierta blanca lisa, vista solo desde el aire: la altura es a ojo"},
  {"que": "prisma", "nombre": "techo de la gasolinera", "poligono": [[-171.8, 501.1], [-166.7, 496.4], [-179.5, 482.2], [-184.1, 485.6]], "z": [5.3, 6.3], "color": "rojo", "techo": "blanco", "nota": "losa plana de 19 x 6,5 m: el canto, rojo; por debajo, blanca; arriba, dos filas de placas solares. La aguantan tres pares de pilares negros con tirantes en V"},
  {"que": "prisma", "nombre": "segundo techo", "poligono": [[-165.0, 501.5], [-152.1, 489.9], [-156.4, 485.2], [-169.3, 497.2]], "z": [4.6, 5.3], "color": "blanco", "nota": "blanco, en escuadra con el otro. Es posterior a 2023: solo se ha visto desde el aire"},
  {"que": "prisma", "nombre": "caseta de la gasolinera", "poligono": [[-195.1, 496.1], [-190.8, 500.4], [-185.7, 495.3], [-190.0, 489.7]], "z": [0, 3.3], "color": "blanco"}],
 "caras": [
  {"nombre": "la que mira a la avenida", "linea": [N, O], "piezas": [
   {"que": "cuerpo", "x": [0, 3.5], "z": [0, 6.65], "d": [-0.1, 0.3], "color": "torre_parda", "nota": "chapa lisa parda"},
   {"que": "cuerpo", "x": [3.5, 12.0], "z": [0.95, 4.6], "d": [0, 0.3], "color": "pared", "nota": "tablas anchas tendidas gris topo, de 60 cm"},
   {"que": "cuerpo", "x": [3.5, 12.0], "z": [0, 0.95], "d": [-0.05, 0.3], "color": "piedra", "nota": "zócalo de piedra clara con una junta negra arriba"},
   {"que": "moldura", "x": [3.5, 12.0], "z": [4.6, 5.0], "d": [-0.08, 0], "color": "franja", "nota": "franja granate entre dos rayas blancas finas"},
   {"que": "hueco", "tipo": "puerta", "x": [5.4, 6.8], "z": [0, 2.25], "color": "negro", "marco": "negro", "d": 0.1},
   {"que": "cartel", "x": [7.6, 9.3], "z": [0.2, 2.1], "d": [-0.4, -0.2], "color": "torre_parda", "nota": "tablero del menú de los coches, con seis hojas"},
   {"que": "rotulo", "texto": "PLAY KING", "x": [8.0, 9.5], "z": [3.0, 3.3], "d": -0.05, "color": "negro"},
   {"que": "rotulo", "texto": "AUTO KING", "x": [10.4, 11.8], "z": [3.1, 4.2], "d": -0.05, "color": "naranja", "nota": "en dos líneas, con una flecha negra que las cruza hacia la derecha"}]},
  {"nombre": "la que mira a la gasolinera", "linea": [E, N], "piezas": [
   {"que": "cuerpo", "x": [0, 19.4], "z": [0.95, 4.6], "d": [0, 0.3], "color": "pared"},
   {"que": "cuerpo", "x": [0, 19.4], "z": [0, 0.95], "d": [-0.05, 0.3], "color": "piedra"},
   {"que": "moldura", "x": [0, 19.4], "z": [4.6, 5.0], "d": [-0.08, 0], "color": "franja"},
   {"que": "cuerpo", "x": [19.4, 23.1], "z": [0, 6.65], "d": [-0.1, 0.3], "color": "torre_parda"},
   {"que": "hueco", "tipo": "ventana", "x": [9.0, 14.0], "z": [0.1, 2.7], "marco": "negro", "cristal": "negro", "d": 0.1, "nota": "puertas y ventanas oscuras; el sitio es aproximado"}]}],
 "sueltos": [
  {"que": "mástil del Burger King", "sitio": [-205.05, 490.8], "alto": 14.3, "ancho": 0.7, "color": "poste", "nota": "poste redondo pardo oscuro, 70 cm abajo; un collar más ancho a 12,2 m. En una isleta de césped"},
  {"que": "letrero BURGER KING", "sitio": [-205.05, 490.8], "z": [14.3, 17.6], "ancho": 3.0, "fondo": 0.9, "rumbo": 22, "color": "naranja", "nota": "caja de esquinas muy redondas con el canto gris claro: dos medias lunas naranjas (el pan) y en medio «BURGER KING» rojo sobre crema, en dos líneas. Las dos caras iguales"},
  {"que": "chapa AUTO KING", "sitio": [-205.05, 490.8], "z": [13.2, 13.95], "ancho": 3.0, "fondo": 0.7, "rumbo": 22, "color": "blanco", "nota": "ovalada, letras rojas"},
  {"que": "chapa PLAY KING", "sitio": [-205.05, 490.8], "z": [12.2, 13.0], "ancho": 3.0, "fondo": 0.7, "rumbo": 22, "color": "blanco", "nota": "ovalada, letras rojas y naranjas"},
  {"que": "valla grande de la gasolinera", "sitio": [-192.8, 493.4], "z": [4.9, 7.9], "ancho": 8.2, "fondo": 0.4, "rumbo": 43, "color": "blanco", "nota": "con marco pardo, sobre la caseta. En 2023 ponía «E.Leclerc» en azul por las dos caras; la gasolinera estaba en obras y puede haber cambiado"},
  {"que": "tótem de precios", "sitio": [-196.8, 497.0], "z": [0.6, 5.8], "ancho": 1.6, "fondo": 0.3, "rumbo": 43, "color": "rojo", "nota": "rojo, estrecho, con cuatro casillas de precios y «24 h»"},
  {"que": "valla del parque comercial", "sitio": [-148.1, 500.3], "z": [12.3, 18.4], "ancho": 8.9, "fondo": 0.8, "rumbo": 280, "color": "blanco", "nota": "la más alta: panel blanco sobre un mástil blanco de tubo de 90 cm; «PINATAR PARK» en azul marino con un tejadito encima de la N y, debajo, tres filas de dibujos de tiendas"},
  {"que": "tapia del menú", "sitio": [-222.7, 477.8], "alto": 2.45, "ancho": 3.9, "fondo": 0.4, "rumbo": 313, "color": "torre_parda", "nota": "con un cartel blanco de hamburguesas, en la punta de una isleta blanca de tres lados"},
  {"que": "farola", "cada": 28, "linea": [[-160.0, 521.0], [-200.0, 512.0], [-262.0, 462.0]], "alto": 9.0, "color": "blanco", "nota": "poste blanco y dos luminarias negras planas a distinta altura"},
  {"que": "contenedores", "sitio": [-212.0, 507.0], "ancho": 3.4, "fondo": 1.4, "alto": 1.8, "color": "azul", "nota": "uno azul de tapa redonda y otro rojo, en la esquina de la acera"}],
 "plantas": [
  {"que": "árbol joven", "linea": [[-212.0, 517.0], [-262.0, 476.0]], "cada": 16, "alto": 4.5, "nota": "jacarandas de tronco fino y copa rala, en alcorques de la acera de la avenida"},
  {"que": "palmera", "sitios": [[-160.5, 509.0], [-168.0, 515.5]], "alto": 5.0, "nota": "en el césped de la esquina de la rotonda"}],
 "suelo": [
  {"que": "plazas del cargador", "poligono": [[-208.8, 508.1], [-204.5, 503.4], [-195.1, 513.3], [-183.1, 515.9], [-183.5, 519.7], [-191.7, 518.9], [-199.4, 514.6]], "color": "verde_plazas", "nota": "una fila en curva pintada de verde claro con rayas blancas: el cargador de coches"},
  {"que": "césped de la rotonda", "poligono": [[-183.3, 519.5], [-183.0, 515.5], [-175.0, 517.0], [-152.0, 497.0], [-145.5, 498.5], [-146.0, 504.0], [-152.0, 512.5], [-160.0, 517.5], [-172.0, 518.5]], "color": "cesped"},
  {"que": "isleta de césped", "poligono": [[-219.5, 480.5], [-212.0, 489.5], [-204.0, 494.5], [-200.5, 490.0], [-206.0, 489.0], [-215.0, 481.0]], "color": "cesped"},
  {"que": "acera de la avenida", "linea": [[-150.0, 512.0], [-190.0, 521.5], [-209.0, 509.5], [-262.0, 465.0]], "ancho": 2.0, "color": "acera", "nota": "adoquín rosado con bordillo gris"}],
 "carteles": [
  {"texto": "BURGER KING", "que": "letras rojas gruesas y redondeadas entre dos medias lunas naranjas, sobre crema", "medida": [3.0, 3.3], "donde": "lo alto del mástil; otro más pequeño (1,5 m) en la torre de la esquina, del lado de la gasolinera"},
  {"texto": "PINATAR PARK", "que": "azul marino sobre blanco", "medida": [8.9, 6.1], "donde": "la valla alta, a 45 m"}],
 "vistas": [
  {"desde": [-241.5, 502.0], "rumbo": 113.6, "cabeceo": -2, "campo": 75, "ojo": 3.3, "se_ve": "la caja topo con sus torres pardas, el mástil en medio y la gasolinera a la izquierda"},
  {"desde": [-249.1, 495.5], "rumbo": 105, "cabeceo": -2, "campo": 75, "ojo": 3.3, "se_ve": "lo mismo desde más lejos, con las dos vallas"},
  {"desde": [-167.6, 532.4], "rumbo": 201, "cabeceo": -2, "campo": 75, "ojo": 3.3, "se_ve": "desde la rotonda: la gasolinera de canto rojo delante, el restaurante detrás y el mástil a la derecha"}],
 "fotos": [],
 "sin_dato": ["qué marca lleva hoy la gasolinera: en la vista de 2023 estaba en obras", "las caras del sureste y del suroeste del restaurante", "la altura de los juegos y del segundo techo", "el cargador mismo: se ven las plazas verdes, no el poste"]
}
json.dump(f, open(_RAIZ + "/datos/sitios/hamburgueseria_sola.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
