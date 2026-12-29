import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
# -*- coding: utf-8 -*-
import json
import math


def aro(c, r, n=40):
    return [[round(c[0] + r * math.cos(2 * math.pi * i / n), 2), round(c[1] + r * math.sin(2 * math.pi * i / n), 2)] for i in range(n)]


C, D = [2355.3, 2590.0], [2355.0, 2590.0]
# el barco de papel: eslora casi norte-sur (rumbo 8). l: a lo largo, t: a lo ancho
B, R8 = (2354.5, 2590.0), math.radians(8)


def Q(l, t):
    return [round(B[0] + l * math.sin(R8) + t * math.cos(R8), 2), round(B[1] + l * math.cos(R8) - t * math.sin(R8), 2)]


f = {
 "id": "rotonda_barco", "nombre": "La rotonda del barco de papel", "tipo": "rotonda", "zona": "lejos", "orden": 1, "seguro": 0.9,
 "sitio": [2355.0, 2590.0], "fincas": [], "sustituye": True,
 "inconfundible": "Un barco de papel blanco, grande, como los que se doblan en el cole, encima de un disco azul celeste; alrededor, grava blanca, palmeras gordas y un anillo celeste con el bordillo a trozos blancos y azules.",
 "colores": {"celeste": "#73bfe6", "blanco": "#f1f4f5", "canto": "#dfe3e4", "papel": "#e4f1f6", "papel_sombra": "#a9d3e4", "grava": "#c9c4ba", "amarillo": "#f2c11d", "tierra": "#8a6b52", "roca": "#cbbb9c", "poste": "#e9ecee", "barro": "#c49a77", "tronco": "#7a6854"},
 "volumenes": [
  {"que": "cilindro", "nombre": "isla de grava", "centro": C, "radio": 10.4, "z": [0, .28], "color": "celeste", "techo": "grava", "nota": "sube un poco hacia el centro"},
  {"que": "cilindro", "nombre": "anillo celeste", "centro": C, "radio": 12.5, "z": [0, .16], "color": "blanco", "techo": "celeste", "nota": "anillo de cemento pintado de celeste, de 2,1 m; el canto lleva trozos de 1,2 m, uno blanco y otro celeste"},
  {"que": "cilindro", "nombre": "disco del barco", "centro": D, "radio": 5.0, "z": [.25, 1.15], "color": "canto", "techo": "celeste", "nota": "tambor bajo de obra: el canto blanco y la tapa celeste"},
  {"que": "piramide", "nombre": "barco, vela del centro", "poligono": [Q(1.25, 0), Q(0, .42), Q(-1.25, 0), Q(0, -.42)], "cima": Q(0, 0), "z": [1.6, 2.85], "color": "papel", "nota": "el pico de en medio: una piramide fina que sale de dentro del casco"}],
 "caras": [
  {"nombre": "barco, costado del oeste", "linea": [Q(2.6, -.55), Q(-2.6, -.55)], "piezas": [
   {"que": "chapa", "puntos": [[0, 2.85], [.85, 1.15], [4.35, 1.15], [5.2, 2.85], [2.6, 1.85]], "d": 0, "color": "papel", "nota": "una chapa lisa doblada: proa y popa en punta, altas; en medio el borde baja en V. Los dos costados se juntan en las puntas y se abren 1,1 m en el centro"}]},
  {"nombre": "barco, costado del este", "linea": [Q(-2.6, .55), Q(2.6, .55)], "piezas": [
   {"que": "chapa", "puntos": [[0, 2.85], [.85, 1.15], [4.35, 1.15], [5.2, 2.85], [2.6, 1.85]], "d": 0, "color": "papel"}]}],
 "sueltos": [
  {"que": "tronco de palmera sin hojas", "sitio": [2361.6, 2592.4], "z": [.28, 3.9], "ancho": .85, "largo": .85, "color": "tronco", "nota": "gordo, con escamas; la copa se la han cortado"},
  {"que": "foco", "sitio": [2351.2, 2591.6], "z": [1.15, 1.45], "ancho": .35, "largo": .35, "color": "tronco"},
  {"que": "vasija de barro", "sitio": [2347.6, 2595.6], "z": [.2, .8], "ancho": .6, "largo": .6, "color": "barro"},
  {"que": "farola", "sitio": [2343.4, 2595.6], "alto": 9, "color": "poste", "nota": "blanca, lisa, con el foco plano negro. Hay mas fuera de la rotonda, una por calle"},
  {"que": "farola", "sitio": [2345.7, 2582.3], "alto": 9, "color": "poste"},
  {"que": "señal redonda azul de rotonda", "sitio": [2366.6, 2597.0], "z": [0, 2.5], "ancho": .6, "largo": .05, "rumbo": 90, "color": "celeste"}],
 "plantas": [
  {"que": "palmera canaria", "sitio": [2354.5, 2583.3], "alto": 8.0, "copa": 4.0, "nota": "la mas grande: tronco de 80 cm de ancho, con escamas de piña, y copa muy ancha"},
  {"que": "palmera canaria", "sitio": [2346.5, 2588.5], "alto": 4.9, "copa": 2.8}, {"que": "palmera canaria", "sitio": [2351.7, 2596.9], "alto": 5.3, "copa": 3.0},
  {"que": "mata redonda", "sitio": [2349.5, 2593.3], "alto": 1.2, "copa": .9, "nota": "bola podada, verde oscuro"}, {"que": "arbolito podado en nubes", "sitio": [2349.9, 2594.8], "alto": 1.9, "copa": .8},
  {"que": "arbolito podado en bola", "sitio": [2358.6, 2596.6], "alto": 2.0, "copa": .8}, {"que": "yuca", "sitio": [2356.8, 2597.0], "alto": 2.8, "copa": .9},
  {"que": "palmito", "sitio": [2361.4, 2586.2], "alto": 1.7, "copa": 1.1}],
 "suelo": [
  {"que": "anillo", "poligono": aro(C, 12.5), "color": "celeste"}, {"que": "grava", "poligono": aro(C, 10.4), "color": "grava", "dibujo": "piedra blanca de 4 cm, revuelta"},
  {"que": "arriate", "poligono": [[2356.2, 2596.0], [2360.2, 2597.0], [2359.8, 2594.6]], "color": "tierra", "dibujo": "triangulo de tierra con borde de tablas y una piedra clara en cada punta. Hay cuatro iguales"},
  {"que": "arriate", "poligono": [[2359.7, 2585.4], [2361.2, 2587.8], [2362.8, 2585.0]], "color": "tierra"}, {"que": "arriate", "poligono": [[2350.8, 2585.0], [2353.6, 2583.4], [2351.2, 2582.2]], "color": "tierra"}, {"que": "arriate", "poligono": [[2347.6, 2592.4], [2350.8, 2594.0], [2348.4, 2595.8]], "color": "tierra"},
  {"que": "isleta", "poligono": [[2327.0, 2614.0], [2344.0, 2607.0], [2337.5, 2600.5]], "color": "celeste", "dibujo": "las cuatro isletas de las calles tambien son celestes, con el bordillo a trozos blancos y celestes"},
  {"que": "isleta", "poligono": [[2370.8, 2604.5], [2379.0, 2609.0], [2374.0, 2599.5]], "color": "celeste"}, {"que": "isleta", "poligono": [[2338.0, 2579.0], [2342.0, 2574.0], [2334.0, 2569.0]], "color": "celeste"}, {"que": "isleta", "poligono": [[2363.0, 2570.0], [2368.0, 2573.0], [2368.0, 2564.5]], "color": "celeste"}],
 "carteles": [],
 "vistas": [
  {"desde": [2337.3, 2592.1], "rumbo": 95, "cabeceo": -3, "campo": 75, "ojo": 2.35, "se_ve": "el barco de costado, con el pico en medio, y tres palmeras"},
  {"desde": [2357.3, 2569.0], "rumbo": 0, "cabeceo": -3, "campo": 75, "ojo": 2.35, "se_ve": "la palmera grande tapa medio barco"},
  {"desde": [2375.4, 2591.9], "rumbo": 270, "cabeceo": -3, "campo": 75, "ojo": 2.35, "se_ve": "el otro costado, con el tronco cortado delante"},
  {"desde": [2348.2, 2609.4], "rumbo": 161, "cabeceo": -3, "campo": 75, "ojo": 2.35, "se_ve": "desde el norte: la palmera, el barco y la casa de tejado naranja al fondo"}],
 "fotos": [],
 "sin_dato": ["en una pasada el bordillo sale blanco y amarillo, y en tres sale blanco y celeste: vale el celeste, que es el de las vistas nuevas", "si el barco es de chapa o de cemento"]
}
json.dump(f, open(_RAIZ + "/datos/sitios/rotonda_barco.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
