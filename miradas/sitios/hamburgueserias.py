# -*- coding: utf-8 -*-
"""Escribe datos/sitios/hamburgueserias.json. Medido con diez vistas de calle ajustadas a la vez (menos de 2 px de error) y amarradas a la foto aerea y al Catastro."""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import json
import math


def marco(a, b):
    """Ejes de una fachada: u a lo largo (izquierda a derecha desde fuera), n hacia fuera."""
    l = math.dist(a, b)
    u = ((b[0] - a[0]) / l, (b[1] - a[1]) / l)
    return u, (u[1], -u[0]), l


def en(a, b, s, fuera=0.0):
    u, n, _ = marco(a, b)
    return [round(a[0] + u[0] * s + n[0] * fuera, 2), round(a[1] + u[1] * s + n[1] * fuera, 2)]


def rect(a, b, s0, s1, f0, f1):
    """Rectangulo en planta: de s0 a s1 a lo largo y de f0 a f1 hacia fuera (negativo: hacia dentro)."""
    return [en(a, b, s0, f0), en(a, b, s1, f0), en(a, b, s1, f1), en(a, b, s0, f1)]


C = {
    "lama": "#8a5a45", "panel_pardo": "#6b4a3c", "verde": "#2a3a38", "verde_faldon": "#5f7a72", "blanco": "#f1efe9", "amarillo": "#f5c518", "azotea": "#8f918c", "cristal": "#23292c",
    "rojo_pollos": "#d23e5a", "rojo_oscuro": "#9a2436", "madera": "#b9794f", "visera": "#6f6f6d", "gris_panel": "#7d7e78", "cubierta_blanca": "#dfe0dc",
    "azul_pizza": "#22387f", "rojo_pizza": "#e23a4c", "azul_logo": "#1268b3", "torre_gris": "#6f716c", "persiana": "#2e3234", "beis": "#cdbfa8", "piedra": "#b3aba0",
    "mastil": "#4a4c48", "canto": "#a9a69a", "granate": "#5e1f2b", "cesped": "#4f7a3a", "losa": "#8b8782", "asfalto": "#74757a", "acera_rosa": "#e0a58c", "acera_ocre": "#e8b878", "crema": "#ecd9b0", "poste_madera": "#a9643f", "malla": "#8d9294"}

# 1 · McDonald's: E = esquina de la rotonda, N, O y S
E, N, O, S = [-470.24, 370.83], [-489.74, 394.23], [-499.19, 386.36], [-479.69, 362.96]
# 2 · KFC: A y B, las esquinas de delante; lo de atras esta 5,93 m mas adentro
A, B = [-495.22, 334.21], [-489.21, 339.11]
K = lambda s, dentro: en(A, B, s, -dentro)
# 3 · Domino's: Z = esquina oeste de delante, T = esquina de la torre
Z, T = [-504.2, 326.0], [-498.15, 330.65]
D = lambda s, dentro: en(Z, T, s, -dentro)
LD = math.dist(Z, T)


def lamas(x0, x1, cada=0.21, letrero=None):
    """El alero de lamas del primero: casi de pie arriba y tumbado abajo, con un montante cada dos metros."""
    p = [{"que": "faldon", "x": [x0, x1], "d": [-0.5, -0.13], "z": [4.05, 5.6], "color": "lama", "nota": "lamas pardas horizontales de 9 cm con hueco de 9: por arriba se ve el cielo entre ellas. Casi de pie"},
         {"que": "faldon", "x": [x0, x1], "d": [-1.87, -0.5], "z": [2.88, 4.05], "color": "lama", "nota": "las mismas lamas, tumbadas como un toldo: sale 1,87 m de la pared"}]
    return p


caras = [
    {"nombre": "1 noreste (aparcamiento)", "linea": [E, N], "edificio": "McDonald's", "piezas":
        [{"que": "cuerpo", "x": [0, 30.46], "z": [0, 4.8], "d": [0, 0.2], "color": "panel_pardo", "nota": "paneles pardos horizontales de 1,2 m de alto con junta oscura"}]
        + lamas(1.2, 11.65)
        + [{"que": "faldon", "x": [11.65, 13.83], "d": [-0.5, -0.13], "z": [4.05, 5.55], "color": "verde", "nota": "cuadro oscuro con marco blanco de 25 cm y la M amarilla de bulto"},
           {"que": "faldon", "x": [11.65, 13.83], "d": [-1.7, -0.5], "z": [2.85, 4.05], "color": "blanco"},
           {"que": "faldon", "x": [13.83, 22.6], "d": [-0.5, -0.13], "z": [4.05, 5.55], "color": "verde"},
           {"que": "faldon", "x": [13.83, 22.6], "d": [-1.6, -0.5], "z": [2.85, 4.05], "color": "verde_faldon"}]
        + lamas(22.9, 29.1)
        + [{"que": "rotulo", "texto": "M", "x": [12.1, 13.35], "z": [4.05, 5.3], "d": -0.7, "color": "amarillo"},
           {"que": "rotulo", "texto": "McDonald's", "x": [15.4, 21.0], "z": [4.12, 4.78], "d": -0.65, "color": "blanco"}]
        + [{"que": "hueco", "tipo": "ventana", "x": [a, b], "z": [0.1, 2.75], "marco": "#3a3230", "marco_ancho": 0.06, "cristal": "cristal", "d": 0.05} for a, b in ((1.47, 3.45), (3.55, 5.5), (8.06, 10.6), (11.1, 12.4), (12.5, 13.7))]
        + [{"que": "hueco", "tipo": "puerta", "x": [5.95, 7.7], "z": [0, 2.75], "marco": "#3a3230", "marco_ancho": 0.06, "cristal": "cristal", "d": 0.05, "nota": "doble, de cristal"},
           {"que": "hueco", "tipo": "puerta", "x": [23.15, 24.2], "z": [0, 2.05], "color": "#26211f", "marco": "#26211f", "d": 0.03, "nota": "de servicio, ciega y negra"},
           {"que": "hueco", "tipo": "puerta", "x": [25.0, 26.0], "z": [0, 2.25], "marco": "#3a3230", "cristal": "cristal", "d": 0.03},
           {"que": "moldura", "x": [24.3, 26.9], "z": [2.45, 2.7], "d": [-1.2, 0], "color": "blanco", "nota": "marquesina blanca de canto redondeado sobre la puerta"}]},
    {"nombre": "1 sureste (terraza)", "linea": [S, E], "edificio": "McDonald's", "piezas":
        [{"que": "cuerpo", "x": [0, 12.3], "z": [0, 4.8], "d": [0, 0.2], "color": "panel_pardo"}]
        + lamas(0.8, 11.2)
        + [{"que": "rotulo", "texto": "M", "x": [1.7, 2.8], "z": [4.05, 5.1], "d": -0.7, "color": "amarillo"},
           {"que": "rotulo", "texto": "McDonald's", "x": [4.1, 9.6], "z": [4.15, 4.85], "d": -0.65, "color": "blanco"},
           {"que": "hueco", "tipo": "ventana", "x": [0.9, 4.1], "z": [0.1, 2.7], "marco": "#3a3230", "cristal": "cristal", "d": 0.05},
           {"que": "hueco", "tipo": "puerta", "x": [4.9, 6.3], "z": [0, 2.7], "marco": "#3a3230", "cristal": "cristal", "d": 0.05},
           {"que": "hueco", "tipo": "ventana", "x": [6.4, 10.8], "z": [0.1, 2.7], "marco": "#3a3230", "cristal": "cristal", "d": 0.05}]},
    {"nombre": "1 suroeste (carril de coches)", "linea": [O, S], "edificio": "McDonald's", "piezas":
        [{"que": "cuerpo", "x": [0, 30.46], "z": [0, 4.8], "d": [0, 0.2], "color": "#4b4541"}]
        + [{"que": "faldon", "x": [a, b], "d": [-0.5, -0.13], "z": [4.05, 5.55], "color": c} for a, b, c in ((0.6, 4.6, "verde"), (4.6, 6.8, "verde"), (6.8, 15.4, "lama"), (15.4, 17.6, "verde"), (17.6, 23.0, "verde"), (23.0, 25.2, "verde"), (25.2, 29.9, "verde"))]
        + [{"que": "faldon", "x": [a, b], "d": [-1.7, -0.5], "z": [2.85, 4.05], "color": c} for a, b, c in ((0.6, 4.6, "verde_faldon"), (4.6, 6.8, "blanco"), (6.8, 15.4, "lama"), (15.4, 17.6, "blanco"), (17.6, 23.0, "verde_faldon"), (23.0, 25.2, "blanco"), (25.2, 29.9, "verde_faldon"))]
        + [{"que": "rotulo", "texto": "M", "x": [a, a + 1.25], "z": [4.05, 5.3], "d": -0.7, "color": "amarillo"} for a in (5.05, 15.85, 23.45)]},
    {"nombre": "2 frente sureste", "linea": [A, B], "edificio": "KFC", "piezas": [
        {"que": "cuerpo", "x": [0, 2.04], "z": [0, 5.62], "d": [0, 3.9], "color": "rojo_pollos", "nota": "torre roja lisa; remate gris oscuro de 12 cm"},
        {"que": "cuerpo", "x": [2.04, 5.81], "z": [2.95, 4.5], "d": [0.35, 0.6], "color": "madera", "nota": "tablas de madera tendidas, de 20 cm, con remate gris arriba"},
        {"que": "cuerpo", "x": [2.04, 3.11], "z": [0, 2.65], "d": [0.35, 0.6], "color": "gris_panel"},
        {"que": "hueco", "tipo": "ventana", "x": [3.11, 5.81], "z": [0.05, 2.65], "marco": "#3a3a3a", "cristal": "cristal", "d": 0.4, "nota": "con un cartel colgado por dentro, de 0,75 x 1 m"},
        {"que": "cuerpo", "x": [5.81, 7.77], "z": [0, 5.62], "d": [0, 1.07], "color": "rojo_pollos"},
        {"que": "moldura", "x": [-0.45, 8.1], "z": [2.65, 2.95], "d": [-0.45, 0.4], "color": "visera", "nota": "visera gris corrida: da la vuelta a todo el edificio a la misma altura"}]},
    {"nombre": "2 frente sureste, lo de atras", "linea": [K(7.75, 5.93), K(13.9, 5.93)], "edificio": "KFC", "piezas": [
        {"que": "cuerpo", "x": [0, 2.72], "z": [2.95, 4.4], "d": [0, 0.25], "color": "madera"},
        {"que": "hueco", "tipo": "puerta", "x": [0.3, 2.6], "z": [0, 2.6], "marco": "#3a3a3a", "cristal": "cristal", "d": 0.1, "nota": "la entrada: puerta de cristal de dos hojas"},
        {"que": "cuerpo", "x": [2.72, 6.15], "z": [0, 5.55], "d": [0, 3.15], "color": "rojo_pollos"},
        {"que": "cartel", "x": [3.21, 5.74], "z": [3.98, 6.5], "d": [-0.15, 0], "color": "rojo_pollos", "nota": "la cara del coronel, ver carteles"},
        {"que": "rotulo", "texto": "KFC", "x": [3.21, 5.74], "z": [3.05, 3.82], "d": -0.12, "color": "blanco"},
        {"que": "moldura", "x": [0, 6.4], "z": [2.65, 2.95], "d": [-0.35, 0], "color": "visera"}]},
    {"nombre": "2 noreste (carril de coches)", "linea": [K(13.9, 5.93), K(13.9, 26.3)], "edificio": "KFC", "piezas": [
        {"que": "cuerpo", "x": [0, 3.15], "z": [0, 5.55], "d": [0, 0.3], "color": "rojo_pollos"},
        {"que": "cartel", "x": [0.41, 3.0], "z": [3.98, 6.5], "d": [-0.15, 0], "color": "rojo_pollos", "nota": "otra vez el coronel"},
        {"que": "rotulo", "texto": "KFC", "x": [0.42, 3.0], "z": [3.05, 3.85], "d": -0.12, "color": "blanco"},
        {"que": "cuerpo", "x": [3.15, 11.85], "z": [2.95, 4.47], "d": [0, 0.25], "color": "madera"},
        {"que": "hueco", "tipo": "ventana", "x": [3.4, 11.7], "z": [0.1, 2.65], "marco": "#3a3a3a", "cristal": "cristal", "d": 0.1},
        {"que": "cuerpo", "x": [11.85, 13.05], "z": [0, 4.6], "d": [-0.1, 0.25], "color": "rojo_pollos"},
        {"que": "cuerpo", "x": [13.05, 20.37], "z": [0, 4.4], "d": [0, 0.25], "color": "#4b4541"},
        {"que": "moldura", "x": [0, 20.37], "z": [2.65, 2.95], "d": [-0.35, 0], "color": "visera"}]},
    {"nombre": "2 suroeste (mira a la pizzería)", "linea": [K(0, 26.3), K(0, 0)], "edificio": "KFC", "piezas": [
        {"que": "cuerpo", "x": [22.4, 26.3], "z": [0, 5.62], "d": [0, 0.3], "color": "rojo_oscuro", "nota": "el mismo rojo, casi siempre en sombra"},
        {"que": "cartel", "x": [22.85, 25.45], "z": [3.98, 6.6], "d": [-0.2, 0], "color": "rojo_pollos", "nota": "el coronel: por detras se le ve el bastidor gris oscuro asomando sobre el tejado"},
        {"que": "rotulo", "texto": "KFC", "x": [22.85, 25.45], "z": [3.1, 3.95], "d": -0.12, "color": "blanco"},
        {"que": "cuerpo", "x": [9.6, 22.4], "z": [2.95, 4.6], "d": [0.65, 0.9], "color": "#5a5556"},
        {"que": "moldura", "x": [9.6, 26.7], "z": [2.65, 2.95], "d": [-0.45, 0.6], "color": "visera"}]},
    {"nombre": "3 frente sureste", "linea": [Z, T], "edificio": "Domino's Pizza", "piezas": [
        {"que": "cuerpo", "x": [0, 5.25], "z": [3.05, 5.7], "d": [0, 0.3], "color": "azul_pizza", "nota": "chapa azul marino con ondas de pie cada 25 cm; remate gris"},
        {"que": "moldura", "x": [-0.35, 5.5], "z": [2.75, 3.08], "d": [-0.6, 0], "color": "rojo_pizza", "nota": "visera roja: dobla las esquinas y sigue por los dos lados"},
        {"que": "cuerpo", "x": [0, 0.45], "z": [0, 2.72], "d": [0, 0.3], "color": "piedra", "nota": "pilar chapado de piedra clara en lajas"},
        {"que": "hueco", "tipo": "puerta", "x": [0.85, 3.2], "z": [0, 2.7], "marco": "#3a3a3a", "cristal": "cristal", "d": 0.2},
        {"que": "cuerpo", "x": [3.3, 5.25], "z": [0.1, 2.75], "d": [0, 0.2], "color": "persiana", "nota": "chapa negra de ondas tendidas"},
        {"que": "cuerpo", "x": [5.25, LD], "z": [0, 10.1], "d": [-0.1, 1.93], "color": "torre_gris", "nota": "chapa lisa gris con juntas finas"},
        {"que": "rotulo", "texto": "Domino's", "x": [1.6, 3.6], "z": [3.85, 4.2], "d": -0.1, "color": "blanco"},
        {"que": "rotulo", "texto": "Pizza", "x": [2.0, 3.15], "z": [3.4, 3.75], "d": -0.1, "color": "blanco"}]},
    {"nombre": "3 noreste (mira a los pollos)", "linea": [T, D(LD, 35.0)], "edificio": "Domino's Pizza", "piezas": [
        {"que": "cuerpo", "x": [0, 1.93], "z": [0, 10.1], "d": [-0.05, 0.85], "color": "torre_gris"},
        {"que": "cuerpo", "x": [1.93, 35.0], "z": [3.05, 5.7], "d": [0.85, 1.15], "color": "azul_pizza"},
        {"que": "moldura", "x": [1.93, 12.0], "z": [2.75, 3.08], "d": [0.3, 0.85], "color": "rojo_pizza"},
        {"que": "cuerpo", "x": [1.93, 35.0], "z": [0, 2.75], "d": [0.95, 1.2], "color": "#8f8a86"},
        {"que": "hueco", "tipo": "ventana", "x": [2.3, 7.4], "z": [0.1, 2.65], "marco": "#3a3a3a", "cristal": "cristal", "d": 0.95},
        {"que": "rotulo", "texto": "Domino's Pizza", "x": [3.6, 11.6], "z": [3.9, 4.9], "d": 0.75, "color": "blanco"}]},
    {"nombre": "3 suroeste (mira al supermercado)", "linea": [D(0, 35.0), Z], "edificio": "Domino's Pizza", "piezas": [
        {"que": "cuerpo", "x": [0, 35.0], "z": [3.05, 5.7], "d": [0, 0.3], "color": "azul_pizza"},
        {"que": "moldura", "x": [12.0, 35.3], "z": [2.75, 3.08], "d": [-0.6, 0], "color": "rojo_pizza"},
        {"que": "cuerpo", "x": [0, 35.0], "z": [0, 2.72], "d": [0.1, 0.35], "color": "#9a938e", "nota": "paneles de piedra gris claro y, entre ellos, ventanales oscuros"},
        {"que": "hueco", "tipo": "ventana", "x": [26.0, 29.0], "z": [0.1, 2.65], "marco": "#3a3a3a", "cristal": "cristal", "d": 0.05},
        {"que": "hueco", "tipo": "ventana", "x": [31.0, 34.5], "z": [0.1, 2.65], "marco": "#3a3a3a", "cristal": "cristal", "d": 0.05},
        {"que": "rotulo", "texto": "Domino's Pizza", "x": [21.5, 30.5], "z": [3.85, 4.9], "d": -0.1, "color": "blanco"}]}]

coronel = "un cuadrado rojo con la cara de un señor mayor sonriente, dibujada en negro y hueso: gafas, perilla, corbata de lazo negra y delantal rojo con rayas blancas"
rombo = "dos cuadros juntos en diagonal, con borde blanco: arriba a la derecha el rojo con un punto blanco, abajo a la izquierda el azul con dos"

f = {
 "id": "hamburgueserias", "nombre": "Las hamburgueserías", "tipo": "restaurantes", "zona": "cerca", "orden": 1, "seguro": 0.88, "sitio": [-499.0, 356.0],
 "fincas": ["2483109XG9828C", "2483113XG9828C"], "sustituye": True,
 "inconfundible": "Tres restaurantes de carretera seguidos con tres mástiles altos: el rombo rojo y azul en un tubo blanco, el coronel de KFC sobre KFC y AUTO, y la M amarilla sobre un cartel negro. Debajo, las torres rojas de los pollos, la torre gris de la pizzería y el alero de lamas pardas con el McDonald's en blanco.",
 "nota": "z = 0 es el asfalto de los aparcamientos. La nacional y la avenida del norte van 0,9 a 1,2 m más bajas. El polígono del Catastro del primero está corrido 4,5 m al noroeste: mandan estos.",
 "colores": C,
 "volumenes": [
  {"que": "prisma", "nombre": "1 McDonald's", "poligono": [E, N, O, S], "z": [0, 4.8], "color": "panel_pardo", "techo": "azotea", "nota": "azotea gris con placas solares azul oscuro en la mitad de la terraza y dos máquinas blancas en la otra"},
  {"que": "prisma", "nombre": "2 KFC, delante", "poligono": [K(0.65, 0.35), K(7.75, 0.35), K(7.75, 5.93), K(0.65, 5.93)], "z": [0, 4.4], "color": "#5a5556", "techo": "cubierta_blanca"},
  {"que": "prisma", "nombre": "2 KFC, detrás", "poligono": [K(0.65, 5.93), K(13.9, 5.93), K(13.9, 26.3), K(2.0, 26.3), K(2.0, 16.7), K(0.65, 16.7)], "z": [0, 4.4], "color": "#5a5556", "techo": "cubierta_blanca"},
  {"que": "prisma", "nombre": "2 KFC, torre roja izquierda", "poligono": [K(0, 0), K(2.04, 0), K(2.04, 3.9), K(0, 3.9)], "z": [0, 5.62], "color": "rojo_pollos", "techo": "visera"},
  {"que": "prisma", "nombre": "2 KFC, torre roja del centro", "poligono": [K(5.81, 0), K(7.77, 0), K(7.77, 1.07), K(5.81, 1.07)], "z": [0, 5.62], "color": "rojo_pollos", "techo": "visera"},
  {"que": "prisma", "nombre": "2 KFC, torre roja derecha", "poligono": [K(10.47, 5.93), K(13.9, 5.93), K(13.9, 9.1), K(10.47, 9.1)], "z": [0, 5.55], "color": "rojo_pollos", "techo": "visera"},
  {"que": "prisma", "nombre": "2 KFC, cobertizo de atrás", "poligono": [K(2.0, 27.0), K(13.9, 27.0), K(13.9, 30.2), K(2.0, 30.2)], "z": [2.6, 3.0], "color": "cubierta_blanca"},
  {"que": "prisma", "nombre": "3 Domino's", "poligono": [Z, D(6.75, 0), D(6.75, 35.0), D(0, 35.0)], "z": [0, 5.65], "color": "azul_pizza", "techo": "beis"},
  {"que": "prisma", "nombre": "3 Domino's, torre", "poligono": [D(5.25, -0.1), D(LD, -0.1), D(LD, 1.93), D(5.25, 1.93)], "z": [0, 10.1], "color": "torre_gris", "techo": "#3b3d3c"},
  {"que": "prisma", "nombre": "1 juegos de los niños", "poligono": [[-467.3, 350.1], [-469.9, 353.2], [-472.1, 351.4], [-469.5, 348.3]], "z": [0, 3.6], "color": "granate", "techo": "#a9aaa8",
   "nota": "caja de paneles lisos de colores, de dos pisos: blanco, pardo, granate; con dibujos de línea blanca, ojos de buey redondos (uno con el aro amarillo) y un arco de entrada. Encima, un techo de chapa gris clara curvado como medio barril, de 4,8 x 5 m: 4,45 m en lo alto y 3,6 en los bordes; por el sureste se le ven las cerchas"},
  {"que": "prisma", "nombre": "1 porche de la terraza", "poligono": [[-466.4, 360.0], [-463.2, 363.9], [-459.0, 360.4], [-462.2, 356.5]], "z": [2.7, 3.05], "color": "blanco", "nota": "techo curvo de chapa blanca sobre cuatro postes de madera"},
  {"que": "prisma", "nombre": "1 otro porche", "poligono": [[-477.0, 356.8], [-473.9, 360.6], [-470.0, 357.2], [-473.2, 353.5]], "z": [2.6, 3.05], "color": "blanco"}],
 "caras": caras,
 "sueltos": [
  {"que": "mástil de los pollos", "sitio": [-482.3, 342.2], "alto": 15.7, "ancho": 0.45, "color": "mastil", "nota": "poste cuadrado gris oscuro de 45 cm. Arriba, tres cajas de 1 m de grueso con el canto gris claro y las dos caras iguales; miran a 50 grados y a 230"},
  {"que": "caja del coronel", "sitio": [-482.35, 342.0], "z": [11.7, 15.7], "ancho": 4.0, "fondo": 1.0, "rumbo": 50, "color": "rojo_oscuro", "nota": "trapecio: 4,0 m de ancho arriba y 3,3 abajo"},
  {"que": "caja KFC", "sitio": [-482.7, 341.9], "z": [10.2, 11.1], "ancho": 3.25, "fondo": 1.0, "rumbo": 50, "color": "rojo_oscuro"},
  {"que": "caja AUTO", "sitio": [-482.7, 341.9], "z": [8.6, 9.6], "ancho": 3.25, "fondo": 1.0, "rumbo": 50, "color": "#1d2422"},
  {"que": "mástil de la pizzería", "sitio": [-498.65, 323.75], "alto": 11.6, "ancho": 0.6, "color": "#e9eef2", "nota": "tubo redondo blanco de 60 cm"},
  {"que": "rombo de la pizzería", "sitio": [-499.9, 324.2], "z": [10.2, 14.1], "ancho": 4.0, "fondo": 0.7, "rumbo": 52, "color": "rojo_pizza", "nota": "caja de 3,7 x 1,9 m girada 45 grados, con el canto blanco: el cuadro rojo arriba, hacia el sureste, y el azul abajo, hacia el noroeste. Las dos caras iguales"},
  {"que": "mástil del McDonald's", "sitio": [-446.4, 369.7], "alto": 16.0, "ancho": 0.55, "color": "mastil", "nota": "poste gris verdoso de ocho caras, 60 cm abajo y 40 arriba, en una isleta de césped artificial"},
  {"que": "caja de la M", "sitio": [-446.4, 369.7], "z": [17.3, 19.45], "ancho": 2.45, "fondo": 1.2, "rumbo": 88, "color": "#23302c"},
  {"que": "caja de McAuto", "sitio": [-446.4, 369.7], "z": [16.0, 17.2], "ancho": 2.45, "fondo": 1.2, "rumbo": 88, "color": "#6f5a50"},
  {"que": "tótem del supermercado", "sitio": [-502.0, 312.0], "z": [2.4, 6.2], "ancho": 1.9, "fondo": 0.35, "rumbo": 142, "color": "#2b3043", "nota": "sobre dos postes grises: cuadro azul marino con un círculo amarillo de borde rojo y «LIDL» en azul; debajo, dos franjas grises con el horario en blanco"},
  {"que": "monolito de la entrada de coches", "sitio": [-484.6, 344.9], "alto": 2.6, "ancho": 0.8, "fondo": 0.35, "rumbo": 141, "color": "#1c1d1f", "nota": "negro con el canto rojo, una flecha blanca y «AUTO»; de lo alto sale una barra roja de 2 m a 2,7 m de altura, sobre el carril"},
  {"que": "monolito KFC", "sitio": [-485.5, 325.6], "alto": 1.6, "ancho": 1.0, "fondo": 0.3, "rumbo": 141, "color": "#1c1d1f", "nota": "negro con marco rojo y «KFC» en blanco arriba"},
  {"que": "farola del aparcamiento", "sitios": [[-459.6, 357.7], [-472.5, 336.7], [-482.0, 333.6], [-492.1, 332.9], [-453.2, 354.8]], "alto": 4.95, "color": "malla", "nota": "poste redondo gris de 10 cm con dos brazos planos cortos"},
  {"que": "farol de terraza", "sitios": [[-461.5, 358.0], [-458.3, 358.4], [-461.7, 352.6], [-460.8, 350.7], [-461.5, 348.4], [-462.4, 347.0], [-463.1, 356.8]], "alto": 2.7, "color": "poste_madera", "nota": "poste de madera de 15 cm con un farol gris de sombrero plano"},
  {"que": "banderola con la M", "sitios": [[-448.3, 378.3], [-451.3, 379.7]], "alto": 6.5, "color": "#4a4a3a", "nota": "mástil blanco fino y tela estrecha verde oscura de 0,8 x 3,4 m"},
  {"que": "valla de la terraza de los pollos", "linea": [K(2.1, -5.3), K(4.07, -8.0), K(7.16, -8.1)], "alto": 1.0, "color": "visera", "nota": "postes grises cuadrados cada 1,5 m, malla fina y una tabla de madera abajo"},
  {"que": "valla de la terraza de los pollos", "linea": [K(9.57, -8.0), K(13.25, -7.9)], "alto": 1.0, "color": "visera"},
  {"que": "valla de la terraza del McDonald's", "linea": [[-466.5, 366.0], [-458.6, 359.0], [-463.0, 346.0], [-468.5, 344.5]], "alto": 0.95, "color": "poste_madera", "nota": "postes redondos de madera y pasamanos gris con malla"},
  {"que": "pérgola de la terraza de los pollos", "sitio": K(12.0, -1.5), "z": [2.55, 2.75], "ancho": 5.0, "largo": 9.0, "rumbo": 141, "color": "crema", "nota": "postes grises finos y velas de tela crema tensadas; debajo, mesas de madera con bancos"},
  {"que": "muro bajo de hormigón", "linea": [[-432.0, 361.0], [-436.0, 376.0], [-441.5, 385.5], [-455.0, 398.0]], "alto": 0.92, "color": "canto", "nota": "del lado de la nacional, con manchas de agua; encima, valla de malla gris de 1 m. Sujeta el aparcamiento. Su trazado puede fallar 3 m"}],
 "plantas": [
  {"que": "ágave", "sitios": [[-461.0, 356.0], [-462.6, 350.0], [-463.0, 348.0]], "alto": 0.9, "nota": "oscuros, en el césped artificial del borde de la terraza"},
  {"que": "seto granate", "sitio": [-470.5, 365.0], "alto": 1.3, "nota": "matas de hoja rojiza junto a la pared de la terraza"}],
 "suelo": [
  {"que": "terraza de los pollos", "poligono": [K(2.0, 0), K(2.1, -5.3), K(4.0, -8.0), K(13.3, -8.0), K(13.9, 5.9), K(7.8, 5.9), K(7.8, 0)], "color": "losa"},
  {"que": "césped artificial", "poligono": [K(-0.2, -4.6), K(4.0, -8.2), K(7.4, -8.2), K(7.4, -12.2), K(2.6, -12.2)], "color": "cesped"},
  {"que": "césped artificial", "poligono": [K(9.6, -8.2), K(14.5, -8.2), K(15.5, -12.2), K(9.45, -12.2)], "color": "cesped"},
  {"que": "camino de losa", "poligono": [K(7.4, -12.2), K(9.45, -12.2), K(9.6, 0), K(7.8, 0)], "color": "losa"},
  {"que": "acera de la avenida", "linea": [[-445.0, 330.0], [-470.0, 309.5], [-500.0, 284.5], [-528.0, 260.5]], "ancho": 4.5, "color": "acera_rosa", "color2": "acera_ocre", "nota": "adoquín grande rosa y ocre mezclado, con dos líneas de bordillo gris a lo largo; entre la avenida y la calle del aparcamiento"},
  {"que": "aparcamiento", "nota": "asfalto gris con plazas en batería pintadas en blanco a los dos lados; pasos de cebra blancos entre un restaurante y otro. Entre el segundo y el tercero, un carril de coches de un solo sentido"}],
 "carteles": [
  {"texto": "KFC / AUTO", "que": coronel + "; debajo, «KFC» blanco hueso inclinado con remates sobre rojo, y «AUTO» hueso, grueso e inclinado, sobre negro", "donde": "mástil de los pollos, por las dos caras", "z": [8.6, 15.7]},
  {"texto": "KFC", "que": coronel + "; debajo, letras blancas de bulto de 77 cm", "medida": [2.55, 2.5], "donde": "tres veces en el edificio: las dos caras de la torre derecha y la cara oeste de la izquierda. Asoma un metro por encima de la torre"},
  {"texto": "", "que": "el cubo de los pollos: redondo, rojo y blanco", "medida": [1.2, 1.2], "z": [3.66, 4.85], "donde": "cara noreste de la torre del centro"},
  {"texto": "Domino's Pizza", "que": rombo + "; al lado o debajo, letras blancas redondeadas y gruesas", "donde": "en las tres caras azules; el rombo solo, en las cuatro caras de la torre (2,0 x 1,0 m girado, z 8,0 a 9,6; en las del este y el sur se ve entero) y en el mástil"},
  {"texto": "McDonald's", "que": "letras blancas gruesas de bulto y, a su izquierda, la M amarilla de arcos", "medida": [5.6, 0.68], "donde": "sobre las lamas de la terraza y sobre el panel verde del aparcamiento"},
  {"texto": "< McAuto", "que": "letra blanca fina con una silueta de coche, sobre pardo", "donde": "mástil del McDonald's, bajo la M"},
  {"texto": "LIDL", "que": "azul con la i roja, en un círculo amarillo de borde rojo sobre azul marino", "donde": "tótem del supermercado, junto a la pizzería"}],
 "vistas": [
  {"desde": [-425.5, 351.4], "rumbo": 285, "cabeceo": -2, "campo": 75, "ojo": 2.35, "se_ve": "los tres juntos desde la rotonda: a la izquierda el rombo y la torre gris, el coronel en su mástil, el parque de juegos y el McDonald's; a la derecha, el mástil de la M"},
  {"desde": [-478.8, 304.0], "rumbo": 320, "cabeceo": -2, "campo": 75, "ojo": 2.35, "se_ve": "la pizzería y los pollos de frente; a la izquierda, el tótem del supermercado"},
  {"desde": [-454.7, 316.5], "rumbo": 315.8, "cabeceo": -3, "campo": 75, "ojo": 2.35, "se_ve": "desde la avenida: torre gris, torres rojas, el mástil de canto y los juegos delante del McDonald's"},
  {"desde": [-520.0, 266.0], "rumbo": 18, "cabeceo": -2, "campo": 75, "ojo": 2.35, "se_ve": "llegando desde el sur: la nave azul larga y los tres mástiles en fila"}],
 "fotos": [],
 "sin_dato": ["la parte de atrás del McDonald's (noroeste) y del KFC", "la cara noroeste de la pizzería y sus ventanas del costado", "cuántas farolas hay en cada aparcamiento: van las vistas", "el dibujo exacto de los paneles de los juegos"]
}
json.dump(f, open(_RAIZ + "/datos/sitios/hamburgueserias.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
