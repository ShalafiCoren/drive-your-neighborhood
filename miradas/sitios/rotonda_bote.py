import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
# -*- coding: utf-8 -*-
import json
import math

R = math.radians(81)                                          # la proa mira al este (rumbo 81)
O = (1753.5, 2980.4)                                          # popa


def Q(s, t=0.0, k=None):
    """s: metros desde la popa; t: hacia estribor (sur)."""
    p = [round(O[0] + s * math.sin(R) + t * math.cos(R), 2), round(O[1] + s * math.cos(R) - t * math.sin(R), 2)]
    return p if k is None else p + [k]


def casco(e, s0, s1):
    m = [(0, .5), (.6, 1.3), (2, 1.95), (4.5, 2.25), (8, 2.25), (10.5, 1.85), (12.3, 1.1), (13.5, .4), (13.9, .06)]
    f = lambda s: s0 + (s1 - s0) * s / 13.9
    return [Q(f(s), w * e) for s, w in m] + [Q(f(s), -w * e) for s, w in m[::-1]]


C = (1760.2, 2981.0)
aro = [[round(C[0] + 24.2 * math.cos(t * math.pi / 24), 2), round(C[1] + 24.2 * math.sin(t * math.pi / 24), 2)] for t in range(48)]
SETO = [[1750.6, 2977.6], [1753.4, 2974.8], [1757.8, 2973.6], [1762.5, 2974.4], [1766.5, 2976.4], [1767.6, 2979.0], [1767.4, 2983.4], [1764.6, 2986.4], [1760.0, 2988.0], [1754.0, 2987.0], [1750.8, 2984.0], [1749.6, 2980.6]]

f = {
 "id": "rotonda_bote", "nombre": "La rotonda del bote", "tipo": "rotonda", "zona": "lejos", "orden": 2, "seguro": 0.85,
 "sitio": [1760.2, 2981.0], "fincas": [], "sustituye": True,
 "inconfundible": "Un barco de pesca de verdad, verde, blanco y azul, subido a un seto en medio de la rotonda; al lado, un mastil altisimo con la bandera de España, y letras blancas grandes: SAN PEDRO DEL PINATAR.",
 "colores": {"verde": "#23754a", "casco_blanco": "#eef2f3", "azul": "#1b6fae", "cabina": "#f1f1ec", "palo": "#e3e6e8", "seto": "#56653c", "cesped": "#8fa548", "letras": "#e9eef2", "base_letras": "#5f7d62", "bordillo_azul": "#4aa3dc", "bordillo_blanco": "#ecebe6", "grava": "#cfc6b4", "madera": "#6d5a4c", "rojo": "#c8242b", "gualda": "#f0b81f", "cristal": "#39474f"},
 "volumenes": [
  {"que": "prisma", "nombre": "isla de cesped", "poligono": aro, "z": [0, .18], "color": "bordillo_blanco", "techo": "cesped", "nota": "el cesped sube hasta 60 cm junto al seto. Bordillo a trozos de 1 m, uno azul y otro blanco"},
  {"que": "prisma", "nombre": "seto que sostiene el barco", "poligono": SETO, "z": [.18, 2.3], "color": "seto", "nota": "recortado en olas: el borde de arriba sube y baja 40 cm; a trozos verde y a trozos pardo"},
  {"que": "prisma", "nombre": "casco, franja azul", "poligono": casco(.78, 1.1, 12.7), "z": [2.2, 2.85], "color": "azul", "nota": "fondo, se mete hacia dentro abajo"},
  {"que": "prisma", "nombre": "casco, franja blanca", "poligono": casco(.92, .5, 13.4), "z": [2.85, 3.5], "color": "casco_blanco"},
  {"que": "prisma", "nombre": "casco, franja verde", "poligono": casco(1, 0, 13.9), "z": [3.5, 4.15], "color": "verde", "techo": "casco_blanco", "nota": "la borda sube hacia las puntas: 4,3 m en la popa y 4,8 m en la proa, que es afilada"},
  {"que": "prisma", "nombre": "proa levantada", "poligono": [Q(11.4, 1.5), Q(12.7, .9), Q(13.9, .05), Q(12.7, -.9), Q(11.4, -1.5)], "z": [4.15, 4.65], "color": "verde"},
  {"que": "prisma", "nombre": "cabina del timon", "poligono": [Q(3.0, 1.05), Q(5.3, 1.05), Q(5.3, -1.05), Q(3.0, -1.05)], "z": [4.1, 5.9], "color": "cabina", "nota": "blanca, con el frente (hacia la proa) un poco echado adelante y ventanitas oscuras arriba"},
  {"que": "prisma", "nombre": "techo de la cabina", "poligono": [Q(2.8, 1.2), Q(5.6, 1.2), Q(5.6, -1.2), Q(2.8, -1.2)], "z": [5.9, 6.02], "color": "cabina"}],
 "caras": [
  {"nombre": "cabina por el sur", "linea": [Q(3.0, 1.05), Q(5.3, 1.05)], "piezas": [{"que": "hueco", "tipo": "ventana", "x": [.3, .8], "d": .03, "z": [4.95, 5.2], "color": "cristal"}, {"que": "hueco", "tipo": "ventana", "x": [1.4, 2.1], "d": .03, "z": [5.25, 5.65], "color": "cristal"}]},
  {"nombre": "cabina por el norte", "linea": [Q(5.3, -1.05), Q(3.0, -1.05)], "piezas": [{"que": "hueco", "tipo": "ventana", "x": [.2, .9], "d": .03, "z": [5.25, 5.65], "color": "cristal"}, {"que": "hueco", "tipo": "ventana", "x": [1.4, 1.9], "d": .03, "z": [4.95, 5.2], "color": "cristal"}]}],
 "sueltos": [
  {"que": "palo del barco", "de": Q(9.4, .75, 4.1), "a": Q(9.9, .1, 9.0), "grueso": .11, "color": "palo", "nota": "palo de dos patas en A, blanco, con dos travesaños"}, {"que": "palo del barco", "de": Q(9.4, -.75, 4.1), "a": Q(9.9, -.1, 9.0), "grueso": .11, "color": "palo"},
  {"que": "travesaño", "de": Q(9.6, .5, 6.3), "a": Q(9.6, -.5, 6.3), "grueso": .08, "color": "palo"}, {"que": "travesaño", "de": Q(9.8, .3, 7.7), "a": Q(9.8, -.3, 7.7), "grueso": .08, "color": "palo"},
  {"que": "antena", "de": Q(9.9, 0, 9.0), "a": Q(9.9, 0, 12.0), "grueso": .04, "color": "palo"}, {"que": "antena", "de": Q(3.4, 0, 6.0), "a": Q(3.4, 0, 9.6), "grueso": .05, "color": "palo"},
  {"que": "cable", "de": Q(9.9, 0, 10.6), "a": Q(1.0, 0, 4.3), "grueso": .03, "color": "palo"}, {"que": "cable", "de": Q(9.9, 0, 8.6), "a": Q(13.6, 0, 4.7), "grueso": .03, "color": "palo"},
  {"que": "mastil con bandera", "sitio": [1773.4, 2980.6], "alto": 20.3, "color": "palo", "nota": "tubo blanco de 40 cm de ancho abajo; bandera de España de 6 x 4 m, arriba del todo"},
  {"que": "farola", "sitio": [1744.6, 2981.0], "alto": 1.0, "color": "madera", "nota": "foco bajo en el arriate en estrella"},
  {"que": "señal redonda azul de rotonda", "sitio": [1762.4, 3003.6], "z": [0, 2.4], "ancho": .9, "largo": .05, "rumbo": 0, "color": "bordillo_azul"}, {"que": "señal redonda azul de rotonda", "sitio": [1783.0, 2984.0], "z": [0, 2.4], "ancho": .9, "largo": .05, "rumbo": 90, "color": "bordillo_azul"}],
 "plantas": [
  {"que": "palmera de abanico", "sitio": [1761.0, 2997.0], "alto": 6.5, "copa": 2.6, "nota": "tronco grueso de color canela"}, {"que": "palmera de abanico", "sitio": [1759.6, 3001.6], "alto": 5.0, "copa": 2.2},
  {"que": "arbol ave del paraiso gigante", "sitio": [1748.8, 2988.0], "alto": 7.0, "copa": 2.2, "nota": "grupo de tres o cuatro troncos finos, con hojas como de platanera"},
  {"que": "arbol ave del paraiso gigante", "sitio": [1772.4, 2977.0], "alto": 8.5, "copa": 2.2, "nota": "otro grupo igual, al lado del mastil"},
  {"que": "palmera", "sitio": [1776.0, 2984.2], "alto": 7.0, "copa": 2.8}, {"que": "palmera", "sitio": [1774.6, 2987.0], "alto": 5.0, "copa": 2.2},
  {"que": "arbolito podado en bola", "sitio": [1771.0, 2968.8], "alto": 2.9, "copa": 1.3, "nota": "bola perfecta sobre un tronco corto. Hay unas ocho repartidas"}, {"que": "arbolito podado en bola", "sitio": [1762.6, 2970.6], "alto": 2.4, "copa": 1.1}, {"que": "arbolito podado en bola", "sitio": [1767.0, 2998.6], "alto": 2.4, "copa": 1.0}, {"que": "arbolito podado en bola", "sitio": [1778.6, 2978.4], "alto": 2.4, "copa": 1.0},
  {"que": "mata redonda", "sitio": [1753.4, 2972.4], "alto": 1.7, "copa": 1.1}, {"que": "mata redonda", "sitio": [1750.6, 2973.4], "alto": 1.5, "copa": 1.0},
  {"que": "cica", "sitio": [1764.8, 2965.8], "alto": 1.6, "copa": 1.4, "nota": "hojas verde oscuro en corona, como una palmera sin tronco"}, {"que": "cica", "sitio": [1742.0, 2979.0], "alto": 1.5, "copa": 1.3}],
 "suelo": [
  {"que": "cesped", "poligono": aro, "color": "cesped"},
  {"que": "arriate en estrella", "poligono": [[1742.0, 2983.2], [1743.6, 2980.4], [1746.8, 2979.4], [1744.2, 2977.6], [1743.0, 2974.6], [1741.0, 2977.6], [1737.8, 2978.8], [1740.6, 2980.6]], "color": "grava", "dibujo": "grava blanca con borde de traviesas de madera vieja y una piedra en cada punta"},
  {"que": "arriate en estrella", "poligono": [[1764.6, 2970.2], [1766.2, 2967.2], [1769.4, 2965.0], [1766.0, 2963.6], [1763.0, 2960.8], [1762.0, 2964.2], [1758.8, 2967.0], [1762.4, 2967.4]], "color": "grava", "dibujo": "igual que el otro"}],
 "carteles": [
  {"texto": "SAN PEDRO DEL PINATAR", "que": "letras de bulto blancas, gruesas, sin adornos, cada una sobre dos patitas", "alto": 1.15, "grueso": .3, "linea": [[1769.0, 3000.6], [1753.2, 3001.4]], "color": "letras", "nota": "se leen desde el norte, donde estan los supermercados: la S al este y la R al oeste"},
  {"texto": "SAN PEDRO DEL PINATAR", "que": "las mismas letras sobre un murete verde curvo que sube de 0,3 a 0,8 m", "alto": 1.15, "grueso": .3, "linea": [[1748.0, 2976.6], [1749.2, 2972.8], [1751.6, 2969.4], [1757.6, 2966.4]], "color": "letras", "nota": "se leen desde el sur y el suroeste: la S al norte y la R al sureste"}],
 "vistas": [
  {"desde": [1759.6, 2950.7], "rumbo": 0, "cabeceo": -2, "campo": 75, "ojo": 2.35, "se_ve": "el barco entero de costado, con la proa a la derecha; las letras a la izquierda y la bandera a la derecha"},
  {"desde": [1756.0, 3010.8], "rumbo": 176, "cabeceo": -2, "campo": 75, "ojo": 2.35, "se_ve": "las letras en primer plano y el barco detras, con la proa a la izquierda"},
  {"desde": [1733.1, 2986.0], "rumbo": 99, "cabeceo": -2, "campo": 75, "ojo": 2.35, "se_ve": "la popa redonda, la cabina y la bandera"}],
 "fotos": [],
 "sin_dato": ["las plantas estan colocadas a ojo: valen los grupos, no cada mata", "la rampa de hormigon del suroeste, junto a las letras: parece la boca de una tuberia"]
}
json.dump(f, open(_RAIZ + "/datos/sitios/rotonda_bote.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
