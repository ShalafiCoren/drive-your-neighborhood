# -*- coding: utf-8 -*-
"""El colegio publico de al lado de la iglesia. Escribe datos/sitios/colegio_loreto.json.
Regla del aulario: p = metros a lo largo, desde la esquina oeste del Catastro (773.84,-656.00) hacia el noreste; q = metros hacia el sureste desde la fachada a la calle Villanubla.
De donde sale: planta, del Catastro; tejados, del laser de 2016 (perfil cada 4 m); fachadas y murales, de ocho vistas de calle puestas de frente con las esquinas del Catastro;
pistas y plazas, de la aerea de 2025; muros, sobre la linea de la finca. Cada cosa lleva su `cota`: el alto del terreno (datos/terreno) donde su z vale 0."""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import json
import math

O, A, B = (773.84, -656.0), (.7247, .689), (.689, -.7247)


def w(p, q):
    return [round(O[0] + p * A[0] + q * B[0], 2), round(O[1] + p * A[1] + q * B[1], 2)]


def caja(p0, p1, q0, q1):
    return [w(p0, q0), w(p1, q0), w(p1, q1), w(p0, q1)]


def elipse(cx, cz, rx, rz, n=20, giro=0):
    g = math.radians(giro)
    r = []
    for i in range(n):
        t = 2 * math.pi * i / n
        a, b = rx * math.cos(t), rz * math.sin(t)
        r.append([round(cx + a * math.cos(g) - b * math.sin(g), 2), round(cz + a * math.sin(g) + b * math.cos(g), 2)])
    return r


def pinta(puntos, color, nota=None, d=0):
    q = {"que": "pared_recortada", "d": [round(-.01 - d, 3), 0], "color": color, "puntos": puntos, "pintado": True}
    if nota:
        q["nota"] = nota
    return q


def modulo(x0, ancho, d=0, bajas=(1, 1, 1), altas=(1, .3, .3)):
    """Un aula: zocalo gris, dos bandas de ventanas (tres grupos de dos) y entre grupo y grupo un pano ocre. `bajas` y `altas`: cuanto baja la persiana en cada grupo (1 = del todo)."""
    k = ancho / 10.0
    r = [{"que": "cuerpo", "x": [round(x0, 2), round(x0 + ancho, 2)], "d": [d, d + .3], "z": [0, 7.95], "color": "ladrillo"},
         {"que": "cuerpo", "x": [round(x0, 2), round(x0 + ancho, 2)], "d": [d - .03, d], "z": [0, 1.25], "color": "zocalo", "nota": "zócalo de cemento gris, liso"},
         {"que": "cuerpo", "x": [round(x0 + .6 * k, 2), round(x0 + ancho - .3, 2)], "d": [d - .01, d], "z": [7.0, 7.45], "color": "ocre", "nota": "banda ocre bajo el alero"},
         {"que": "cuerpo", "x": [round(x0 - .1, 2), round(x0 + ancho + .1, 2)], "d": [d - .6, d], "z": [7.45, 8.05], "color": "granate", "nota": "canto del alero: chapa ondulada granate, gastada a rayas claras; vuela 60 cm"}]
    for z0, z1, per, reja in ((2.35, 3.7, bajas, True), (5.6, 7.0, altas, False)):
        for i, g in enumerate((.9, 4.0, 7.05)):
            for j in (0, 1.25):
                x = x0 + (g + j) * k
                q = {"que": "hueco", "tipo": "ventana", "x": [round(x, 2), round(x + 1.2 * k, 2)], "d": d, "hundido": .1, "z": [z0, z1], "marco": "amarillo", "marco_ancho": .06, "persiana": per[i], "color": "persiana" if per[i] > .6 else "cristal"}
                if reja:
                    q["reja"] = "#d9d9d2"
                r.append(q)
                if .1 < per[i] <= .6:
                    r.append({"que": "cuerpo", "x": q["x"], "d": [d, d + .1], "z": [round(z1 - (z1 - z0) * per[i], 2), z1], "color": "persiana", "nota": "persiana a medio bajar"})
            if i:
                r.append({"que": "cuerpo", "x": [round(x0 + (g - .65) * k, 2), round(x0 + g * k, 2)], "d": [d - .01, d], "z": [z0, z1], "color": "ocre"})
    return r


# ---- aulario
tramos = [(0, 10.04, 0), (10.04, 12.95, .9), (12.95, 22.67, 0), (22.67, 25.56, .8), (25.56, 35.19, 0), (35.19, 38.12, .7), (38.12, 47.85, 0)]
vol = []
for p0, p1, q in tramos:
    vol.append({"que": "prisma", "poligono": caja(p0, p1, q, 6.7), "z": [0, 8.0], "color": "ladrillo", "cota": 5.9})
    vol.append({"que": "dos_aguas", "poligono": caja(p0, p1, q, 6.7), "z": [round(8.05 + .366 * q, 2), 10.5], "cumbrera": [w(p0, 6.69), w(p1, 6.69)], "alero": .6 if q == 0 else .1, "color": "ladrillo", "teja": "placa", "cota": 5.9,
                "nota": "una sola agua: sube de la calle Villanubla hacia el pasillo del centro; por detrás acaba en pared"})
vol.append({"que": "prisma", "poligono": caja(.78, 46.8, 6.7, 9.5), "z": [0, 8.1], "color": "ladrillo", "techo": "placa", "cota": 5.9, "nota": "el pasillo, más bajo y metido 80 cm en las dos puntas; en cada punta, una ventana con marco amarillo arriba (z 6,5-7,1) y otra abajo (3,3-4,0), y un alerito granate"})
for p0, p1, q in ((.12, 9.6, 16.12), (9.6, 13.02, 15.3), (13.02, 22.36, 16.43), (22.36, 25.23, 15.28), (25.23, 35.3, 16.23), (35.3, 38.3, 15.09), (38.3, 47.8, 16.21)):
    vol.append({"que": "prisma", "poligono": caja(p0, p1, 9.5, q), "z": [0, 8.0], "color": "ladrillo", "cota": 5.9})
    vol.append({"que": "dos_aguas", "poligono": caja(p0, p1, 9.5, q), "z": [round(10.55 - .37 * (q - 9.5), 2), 10.55], "cumbrera": [w(p0, 9.51), w(p1, 9.51)], "alero": .6 if q > 16 else .1, "color": "ladrillo", "teja": "placa", "cota": 5.9, "nota": "la otra nave: baja hacia los juegos"})
vol.append({"que": "prisma", "poligono": caja(12.0, 36.0, 16.45, 27.9), "z": [0, 4.3], "color": "blanco", "techo": "baldosa_naranja", "cota": 6.1, "nota": "cuerpo bajo de una planta: cubierta plana de baldosa naranja con alero blanco de 30 cm. Por el lado de los juegos es un porche de pilares, con paneles naranjas"})

LADO = 47.85
fach = modulo(0, 9.73, altas=(1, 1, .4)) + modulo(12.66, 9.62) + modulo(25.18, 9.72, altas=(1, .3, .3)) + modulo(37.81, 10.04, altas=(.6, .35, .2))
fach += [
    {"que": "hueco", "tipo": "pavés", "x": [10.0, 12.4], "d": .7, "z": [2.9, 6.0], "color": "paves", "nota": "vidrio de bloques, gris verdoso, cuadrícula de 20 cm; dintel de cemento claro encima"},
    {"que": "hueco", "tipo": "pavés", "x": [35.75, 36.75], "d": .9, "z": [3.0, 6.1], "color": "paves", "nota": "vidrio de bloques"},
    {"que": "hueco", "tipo": "puerta", "x": [22.6, 24.9], "d": .8, "z": [1.3, 3.7], "color": "#5b463a", "nota": "la entrada: puerta marrón con cancela de barrotes"},
    {"que": "hueco", "tipo": "ventana", "x": [24.3, 24.95], "d": .8, "z": [5.5, 6.7], "marco": "amarillo", "marco_ancho": .06, "color": "cristal"},
] + [{"que": "cuerpo", "x": [round(22.3 - .55 * i, 2), round(25.2 + .3 * i, 2)], "d": [round(-.3 * (i + 1), 2), .8], "z": [0, round(1.3 - .163 * i, 2)], "color": "escalera"} for i in range(8)]

hastial_sol = [
    {"que": "pared_recortada", "d": [0, .3], "color": "ladrillo", "puntos": [[0, 0], [6.54, 0], [6.54, 10.4], [0, 8.05]]},
    {"que": "pared_recortada", "d": [-.05, .35], "color": "albardilla", "puntos": [[-.6, 7.83], [6.6, 10.42], [6.6, 10.62], [-.6, 8.03]], "nota": "remate claro del borde del tejado"},
    pinta([[1.65, 6.05], [1.75, 7.3], [2.0, 7.65], [3.6, 7.85], [5.0, 7.6], [5.0, 6.15], [3.6, 6.25]], "azul_cielo", "mural: un boquete pintado en el ladrillo por el que se ve un paisaje. Bordes de ladrillo roto, perfilados en negro. Aquí, el cielo"),
    pinta([[1.65, 5.0], [1.65, 6.05], [3.6, 6.25], [5.0, 6.15], [5.0, 5.0], [2.6, 4.75]], "verde_prado", "la loma verde; por debajo chorrea azul verdoso hasta z 3 (x 1,9-2,4)"),
    pinta(elipse(2.55, 6.9, .42, .42), "sol", "el sol, naranja por un lado", d=.01),
    pinta([[4.95, 7.95], [5.4, 8.0], [5.7, 8.35], [6.3, 8.55], [5.6, 8.6], [5.3, 8.3]], "azul_cielo", "otro trozo de cielo suelto, con forma de pájaro"),
    pinta([[0, 0], [0, 2.0], [1.6, 2.1], [2.6, 2.6], [4.0, 2.65], [4.0, 1.5], [2.2, 0]], "verde_graf", "pintada: letras grandes blancas y amarillas sobre verde (no se copian)"),
    {"que": "hueco", "tipo": "puerta", "x": [4.05, 5.3], "d": 0, "hundido": .25, "z": [1.3, 3.6], "color": "amarillo_puerta", "nota": "`hundido` = metros que se mete el hueco en la pared. Puerta de chapa amarilla, con una rejilla marrón encima hasta 4,25"},
    {"que": "hueco", "tipo": "rejilla", "x": [4.05, 5.3], "d": 0, "hundido": .25, "z": [3.62, 4.25], "color": "#7a6a4a"},
] + [{"que": "cuerpo", "x": [round(2.2 + .23 * i, 2), 5.4], "d": [-1.2, 0], "z": [round(.163 * i, 2), round(.163 * (i + 1), 2)], "color": "escalera"} for i in range(8)]

pelo = [[1.94, 6.46], [2.15, 6.75], [2.62, 7.28], [3.2, 7.58], [4.03, 7.66], [4.97, 7.46], [5.79, 6.87], [6.38, 6.1], [6.64, 5.16], [6.5, 4.34], [6.38, 3.75], [5.9, 3.93], [5.56, 4.8], [5.26, 5.5], [4.73, 5.7], [3.8, 5.93], [2.85, 6.28]]
hastial_cara = [
    {"que": "pared_recortada", "d": [0, .3], "color": "salmon", "puntos": [[0, 0], [6.8, 0], [6.8, 8.05], [0, 10.5]], "nota": "toda la pared pintada de salmón, del color del ladrillo; arriba del todo, letras oscuras muy borradas"},
    {"que": "cuerpo", "x": [0, 6.8], "d": [-.03, 0], "z": [0, 1.2], "color": "zocalo", "nota": "zócalo gris con dibujos pequeños de los niños, en azul oscuro"},
    pinta(elipse(6.15, 3.2, .42, .85, giro=-15), "gris_cara", "la oreja, sombreada"),
    pinta(pelo, "negro_mural", "mural: una cara enorme de chaval, de tres cuartos, que ocupa toda la pared. En negros y grises sobre el salmón: la piel es la propia pared. Aquí, el pelo, corto y con tupé, con un poco de brillo gris a la derecha"),
    pinta(elipse(1.68, 3.87, 1.08, 1.15), "gris_cara", "montura clara de las gafas"), pinta(elipse(4.03, 3.87, 1.13, .98), "gris_cara"),
    pinta(elipse(1.68, 3.87, .95, 1.02), "negro_mural", "gafas de sol grandes, negras, con un reflejo en cada cristal", d=.01), pinta(elipse(4.03, 3.87, 1.0, .85), "negro_mural", d=.01),
    pinta([[2.62, 4.3], [3.1, 4.3], [3.1, 4.15], [2.62, 4.15]], "gris_cara", "el puente", d=.01),
    pinta(elipse(3.06, 2.1, .86, .76), "gris_cara", "la boca, abierta del todo, como si gritara o cantara"), pinta(elipse(3.06, 2.28, .66, .42), "negro_mural", "dentro de la boca; la lengua, en gris claro, abajo", d=.01),
]
hastial_mar = [
    {"que": "pared_recortada", "d": [0, .3], "color": "azul_cielo", "puntos": [[0, 0], [6.55, 0], [6.55, 8.1], [0, 10.6]], "nota": "mural: toda la pared es un cielo azul claro con nubes blancas muy suaves (hacia x 1-5, z 6,5-8,5). Se ve la hilada del ladrillo por debajo de la pintura"},
    {"que": "pared_recortada", "d": [-.05, .35], "color": "azul_remate", "puntos": [[0, 10.4], [7.15, 7.75], [7.15, 7.97], [0, 10.65]], "nota": "remate del borde del tejado, también pintado de azul claro"},
    pinta([[0, .8], [6.55, .8], [6.55, 3.15], [4.5, 3.2], [2.5, 3.05], [0, 3.15]], "mar", "el mar, azul turquesa más oscuro, con el horizonte algo ondulado y juncos claros en la orilla"),
    pinta(elipse(5.05, 2.72, .42, .3), "piedra_mural", "un muñeco hecho de piedras redondas, sentado y mirando de frente: cabeza ancha con un moño encima", d=.01), pinta(elipse(5.1, 3.1, .17, .15), "piedra_mural", d=.01),
    pinta(elipse(5.05, 2.12, .5, .36), "piedra_mural", "cuerpo con los brazos cruzados", d=.01), pinta(elipse(4.65, 1.25, .5, .5), "piedra_mural", "piernas y pies", d=.01), pinta(elipse(5.55, 1.2, .5, .5), "piedra_mural", d=.01),
    {"que": "cuerpo", "x": [-.1, 7.0], "d": [-1.2, -1.1], "z": [.3, .8], "color": "#5d9c86", "nota": "vallita de tablas verticales de colores que se repiten: verde, amarillo, rojo y blanco. Sobre un bordillo blanco, con un tronco gris por arriba"},
]

# ---- puerta principal (la del rotulo): t = metros sobre la linea de la finca, desde (820.30,-733.68) hacia el sureste
G0, GU = (820.30, -733.68), (9.78 / 14.29, -10.42 / 14.29)


def g(t, fuera=0):
    return [round(G0[0] + t * GU[0] + fuera * GU[1], 2), round(G0[1] + t * GU[1] - fuera * GU[0], 2)]


def pilar(a, b, z=2.1):
    return {"que": "cuerpo", "x": [a, b], "d": [-.05, .45], "z": [0, z], "color": "piedra", "nota": "pilar de piedra irregular con tapa de cemento a cuatro aguas"}


puerta = [pilar(2.83, 3.39), pilar(4.36, 4.92), pilar(5.84, 6.32), pilar(11.5, 11.95),
          {"que": "cuerpo", "x": [0, 2.83], "d": [0, .35], "z": [0, 1.0], "color": "piedra"}, {"que": "valla", "x": [0, 2.83], "d": .15, "z": [1.05, 2.3], "color": "verde_oscuro"},
          {"que": "cuerpo", "x": [4.92, 5.84], "d": [0, .4], "z": [0, .9], "color": "piedra"}, {"que": "barandilla", "x": [4.92, 5.84], "d": .2, "z": [.95, 2.3], "color": "verde_oscuro"},
          {"que": "barandilla", "x": [3.39, 4.36], "d": .2, "z": [.05, 2.3], "color": "verde_oscuro", "nota": "la puerta de los niños: una hoja de barrotes"},
          {"que": "barandilla", "x": [6.32, 11.5], "d": .25, "z": [.05, 2.0], "color": "verde_oscuro", "nota": "portón corredero de cuatro paños (marcos gordos en x 7,65, 9,0 y 10,35): malla de barrotes arriba y cuatro tubos tumbados abajo (z 0,1-0,5)"},
          {"que": "cuerpo", "x": [11.95, 14.29], "d": [0, .35], "z": [0, .85], "color": "piedra"}, {"que": "valla", "x": [11.95, 14.29], "d": .15, "z": [.9, 2.3], "color": "verde_oscuro"},
          {"que": "cuerpo", "x": [2.95, 6.05], "d": [.1, .16], "z": [2.33, 2.72], "color": "verde_oscuro", "nota": "bastidor de tubo que sujeta el rótulo; va sobre los tres primeros pilares, encima de la puerta de los niños"},
          {"que": "cuerpo", "x": [3.07, 5.95], "d": [.06, .1], "z": [2.38, 2.66], "color": "azulejo", "nota": "tira de azulejos blancos, uno por letra"},
          {"que": "rotulo", "x": [3.12, 5.9], "d": .05, "z": [2.42, 2.62], "texto": "COLEGIO P. NRA. SRA. DE LORETO", "color": "letra", "letra": "palo seco negra, estrecha; la RA de NRA y SRA va pequeña y en alto"}]


def muro(linea, alto, color, valla, cota, red=None, nota=None, panel=3.05):
    q = [{"que": "muro", "linea": linea, "z": [0, alto], "grueso": .35, "color": color, "cota": cota}]
    if nota:
        q[0]["nota"] = nota
    q.append({"que": "valla", "linea": linea, "z": [round(alto + .05, 2), round(alto + 1.65, 2)], "color": valla, "cota": cota, "panel": panel, "nota": "bastidores de tubo con malla electrosoldada, dos pies derechos dentro de cada paño y poste redondo entre paños"})
    if red:
        q.append({"que": "red", "linea": red[0], "z": [round(alto + 1.65, 2), red[1]], "color": valla, "cota": cota, "nota": "alambrada de rombos en postes altos, para los balones"})
    return q


sueltos = []
sueltos += muro([[790.11, -699.88], [818.21, -735.2]], 1.15, "piedra", "verde_oscuro", 5.5, nota="piedra gris azulada irregular con mucha junta clara. Es el muro de las pistas: la estampa de la calle de la Iglesia")
sueltos += muro([[763.0, -655.61], [783.09, -689.35]], 1.15, "piedra", "verde_oscuro", 5.8, nota="el muro de los juegos, igual")
sueltos += muro([[783.3, -689.1], [798.6, -675.6]], .85, "piedra_rubia", "verde", 5.75, nota="el lado izquierdo de la plaza de la iglesia: piedra más rubia, con albardilla lisa")
sueltos += muro([[790.3, -699.7], [807.1, -685.0]], .85, "piedra_rubia", "verde", 5.75, red=([[790.3, -699.7], [807.1, -685.0]], 3.4), nota="el lado derecho de la plaza de la iglesia")
sueltos += muro([[763.18, -650.18], [847.48, -570.4]], 1.2, "blanco_sucio", "verde", 5.6, red=([[786.5, -628.1], [847.48, -570.4]], 4.7), nota="tapia blanca encalada, con desconchones abajo; a la altura del aulario no lleva red")
sueltos += muro([[850.9, -570.13], [874.6, -590.69]], 1.3, "blanco_sucio", "verde", 5.0, red=([[850.9, -570.13], [874.6, -590.69]], 5.0), nota="igual, por la calle Griñón; hace un escalón de 25 cm a mitad")
sueltos += muro([[874.6, -590.69], [922.04, -644.2]], 1.2, "blanco_sucio", "verde_oscuro", 4.6, nota="tapia blanca muy desconchada; en la acera, horquillas amarillas de tubo en U cada 2 m, de 80 cm de alto")
sueltos += muro([[838.36, -758.56], [853.23, -775.76]], .85, "piedra_rubia", "verde", 4.7)
sueltos += muro([[853.23, -775.76], [948.62, -679.34]], .85, "piedra_rubia", "verde", 4.4, nota="por Villafría: piedra rubia con albardilla lisa de cemento")
sueltos += [
    {"que": "pilar de piedra", "sitio": [782.9, -689.2], "z": [0, 1.87], "ancho": .68, "color": "piedra", "cota": 5.75, "nota": "en la esquina de la plaza de la iglesia, con tapa y un farol roto encima (50 cm)"},
    {"que": "chimenea", "sitio": w(-.2, 6.65), "z": [4.3, 11.6], "diametro": .25, "color": "inox", "cota": 5.9, "nota": "tubo de acero, pegado a la esquina del hastial del sol; pasa 1,2 m del tejado"},
    {"que": "poste de celosía", "sitio": [763.1, -655.7], "alto": 9.0, "ancho": .55, "color": "galvanizado", "cota": 5.8, "nota": "torreta eléctrica cuadrada, en la acera, junto a la puerta de la esquina. Al lado, un armario metálico gris de 1,2 m"},
    {"que": "poste de madera", "sitio": [857.5, -696.3], "alto": 9.0, "color": "#5a4a3c", "cota": 5.0, "nota": "con un farol y cables, junto al paseo de dentro"},
    {"que": "banderas", "sitio": [803.3, -618.2], "alto": 6.5, "cuantas": 4, "cota": 5.7, "seguro": .5, "nota": "cuatro mástiles juntos con banderas, en el patio, pasada la última aula"},
] + [{"que": "torre de luz", "sitio": s, "alto": 11.5, "color": "galvanizado", "cota": 5.9, "nota": "poste redondo con dos focos cuadrados en cruceta: una en cada esquina de la pista roja"} for s in ([798.4, -706.0], [812.7, -724.8], [815.5, -693.1], [831.1, -710.6])] + [
    {"que": "portería", "sitio": s, "ancho": 3.0, "alto": 2.0, "color": "blanco", "rumbo": r, "cota": 5.9, "nota": "de balonmano, a franjas blancas y rojas"} for s, r in (([803.6, -693.4], 141), ([829.0, -724.2], 321))] + [
    {"que": "canasta", "sitio": s, "alto": 3.0, "color": "#6f7579", "cota": 5.45} for s in ([852.0, -663.0], [841.5, -672.9], [866.5, -678.3], [855.0, -688.4])] + [
    {"que": "casita con tobogán", "sitio": [780.2, -676.0], "alto": 2.2, "color": "#8e2f45", "cota": 6.05, "nota": "torre de madera con techo a dos aguas y faldón granate con un muñeco amarillo; de ella baja un tobogán gris"},
    {"que": "pasarela de barrotes", "sitio": [778.4, -671.0], "largo": 2.4, "alto": 1.5, "color": "#b5714a", "cota": 6.05, "nota": "de madera y barras amarillas, en cuesta"},
    {"que": "escalera de juego", "sitio": [785.3, -679.3], "alto": 1.2, "color": "#d9632e", "cota": 6.05},
    {"que": "muelle", "sitio": [786.4, -675.7], "alto": .8, "color": "#3a3a3a", "cota": 6.05},
    {"que": "banco", "sitio": [788.6, -682.6], "largo": 1.8, "alto": .8, "rumbo": 319, "color": "#7a5640", "cota": 6.05}, {"que": "banco", "sitio": [775.5, -650.4], "largo": 2.2, "alto": .8, "rumbo": 316, "color": "#4a4038", "cota": 5.9, "nota": "junto a la fachada, bajo las ventanas"},
    {"que": "valla de tablas", "linea": [[785.0, -671.2], [794.7, -678.5]], "z": [.3, .8], "color": "#5d9c86", "cota": 6.05, "nota": "tablas verticales verdes, amarillas, rojas y blancas"},
    {"que": "muro azul", "linea": [[798.2, -674.8], [813.5, -661.0]], "z": [0, .9], "color": "azul_muro", "cota": 6.1, "nota": "murete azul con el nombre del colegio escrito a mano en blanco («Nuestra Señora de Loreto»), detrás de los juegos"},
    {"que": "muro de colores", "linea": [[824.0, -735.5], [860.4, -693.6], [879.7, -675.2]], "z": [0, .8], "color": "azul_muro", "cota": 5.3, "seguro": .6, "nota": "murete que separa el paseo de entrada de las pistas, pintado a tramos de verde, azul y rojo; al fondo, todo azul claro. Lleva una barandilla de barrotes encima"},
]

# ---- los otros dos edificios: los tejados de la base valen (salen del laser); aqui va como vestirlos
se = lambda x0, x1, alto=False: [
    {"que": "cuerpo", "x": [x0, x1], "d": [0, .3], "z": [0, 5.0], "color": "ladrillo_claro"},
    {"que": "cuerpo", "x": [x0, x1], "d": [-.03, 0], "z": [0, 1.65], "color": "zocalo_verdoso", "nota": "zócalo de cemento rugoso"},
    {"que": "hueco", "tipo": "banda de ventanas", "x": [round(x0 + .5, 2), round(x1 - .25, 2)], "d": 0, "hundido": .08, "z": [3.15, 4.85], "marco": "blanco", "marco_ancho": .06, "color": "lamas", "nota": "ventana corrida con lamas verticales blancas detrás; montante cada metro"},
    {"que": "cuerpo", "x": [round(x0 - .2, 2), round(x1 + .2, 2)], "d": [-.6, 0], "z": [5.0, 5.6], "color": "granate", "nota": "canto del tejado: chapa ondulada granate, muy gastada, a rayas blancas"}]
villafria = se(0, 7.07)
griñon = [{"que": "cuerpo", "x": [0, 19.1], "d": [0, .3], "z": [0, 4.9], "color": "blanco_sucio", "nota": "pared lisa, blanca, con chorretones negros bajo el borde de arriba"},
          {"que": "cuerpo", "x": [0, 19.1], "d": [-.04, 0], "z": [0, .75], "color": "laja", "nota": "zócalo de lajas grises con junta blanca ancha"}] + [
    {"que": "hueco", "tipo": "ventana", "x": x, "d": 0, "hundido": .1, "z": [1.6, 3.15], "color": "persiana", "reja": "#2b2b2b", "nota": "persiana crema bajada y reja negra saliente"} for x in ([1.5, 3.15], [5.85, 7.5], [14.85, 16.5])] + [
    {"que": "hueco", "tipo": "puerta", "x": [10.0, 11.05], "d": 0, "hundido": .1, "z": [.6, 3.1], "color": "verde_puerta", "nota": "verde muy oscuro, con tres peldaños"}]

pinos = [([833.5, -741.0], 15.5, 9), ([843.0, -733.0], 15.0, 9), ([845.0, -739.5], 16.0, 9), ([851.0, -745.0], 17.0, 10), ([841.0, -752.0], 15.0, 9), ([853.0, -738.0], 15.0, 8)]

f = {
    "id": "colegio_loreto", "nombre": "El colegio de Loreto", "tipo": "colegio", "zona": "cerca", "orden": 1, "seguro": 0.88,
    "sitio": [801.0, -643.0], "fincas": ["3974901XG9837F"], "sustituye": False,
    "quita": [caja(-1.0, 48.9, -1.0, 17.0)], "quita_es": "solo sobran los volúmenes de la base dentro de este contorno (el aulario): su tejado de verdad son dos naves que suben hacia un pasillo. Los demás edificios de la finca se quedan como están y se visten con `viste`",
    "z_es": "cada cosa lleva su `cota`: el alto de datos/terreno donde su z vale 0. La finca cae metro y medio de Villanubla a Villafría",
    "inconfundible": "Un edificio largo de ladrillo con marcos amarillos y tres murales gigantes en las puntas: la cara de un chaval con gafas de sol y la boca abierta, un mar con un muñeco de piedras sobre una pared toda azul, y un boquete con un sol. Alrededor, muro de piedra con valla verde, la pista roja y, en la otra esquina, la puerta con el rótulo de azulejos.",
    "colores": {"ladrillo": "#a97b6a", "ladrillo_claro": "#c49b80", "salmon": "#bd8a78", "amarillo": "#d9b52f", "amarillo_puerta": "#c9a53c", "ocre": "#c19a5c", "granate": "#84463f", "placa": "#b9a58c", "zocalo": "#8f8d86", "zocalo_verdoso": "#a3a497",
                "persiana": "#e6e4dc", "lamas": "#d9d3c6", "cristal": "#2f3438", "paves": "#76827f", "escalera": "#d3d0c6", "albardilla": "#cfc3b2", "blanco": "#f1efe9", "blanco_sucio": "#e4e0d8", "baldosa_naranja": "#c08a72",
                "azul_cielo": "#84b4d6", "azul_remate": "#9cc6de", "mar": "#4d93ad", "piedra_mural": "#9fb8cc", "verde_prado": "#5f9a78", "sol": "#e8b23c", "verde_graf": "#2f7d57", "negro_mural": "#2a2c2f", "gris_cara": "#9a837b",
                "piedra": "#8d8a82", "piedra_rubia": "#b3a58f", "laja": "#77766f", "verde": "#3a6b52", "verde_oscuro": "#1f3029", "verde_puerta": "#2a4034", "azul_muro": "#2f5f9e", "azulejo": "#dcdcd8", "letra": "#1d1f22", "inox": "#aab0b3", "galvanizado": "#9aa0a3",
                "pista_roja": "#b5837b", "pista_vino": "#93706c", "pista_azul": "#6f8bb0", "pista_beis": "#b3a496", "caucho_rojo": "#a5524f", "caucho_verde": "#7fa894", "tierra": "#c3ad92", "cesped": "#7f8a74", "raya": "#d9d7d0"},
    "volumenes": vol,
    "caras": [
        {"nombre": "aulario, fachada a Villanubla", "cota": 5.9, "linea": [w(LADO, 0), w(0, 0)], "piezas": fach},
        {"nombre": "aulario, mural de la cara (noreste)", "cota": 5.8, "linea": [w(LADO, 6.8), w(LADO, 0)], "piezas": hastial_cara},
        {"nombre": "aulario, mural del sol (suroeste)", "cota": 5.9, "linea": [w(0, 0), w(0, 6.54)], "piezas": hastial_sol},
        {"nombre": "aulario, mural del mar (suroeste)", "cota": 6.0, "linea": [w(.12, 9.57), w(.12, 16.12)], "piezas": hastial_mar},
        {"nombre": "aulario, costado a los juegos (primera aula)", "cota": 6.0, "linea": [w(.12, 16.12), w(9.6, 16.12)], "piezas": modulo(0, 9.48, bajas=(.5, .5, .5), altas=(.7, .7, 1))},
        {"nombre": "puerta principal, con el rótulo", "cota": 5.0, "linea": [g(0), g(14.29)], "piezas": puerta},
        {"nombre": "puerta de la esquina de Villanubla", "cota": 5.8, "linea": [[763.18, -650.18], [763.0, -655.61]], "piezas": [
            {"que": "cuerpo", "x": [0, .75], "d": [0, .5], "z": [0, 2.1], "color": "blanco", "acabado": "rugoso"}, {"que": "cuerpo", "x": [4.55, 5.2], "d": [0, .5], "z": [0, 2.1], "color": "blanco", "acabado": "rugoso"},
            {"que": "barandilla", "x": [.8, 4.5], "d": .2, "z": [.05, 2.0], "color": "verde_oscuro", "nota": "portón corredero de tres paños: barrotes arriba y cuatro tubos tumbados abajo"}]},
        {"nombre": "edificio de Villafría, módulo tipo", "cota": 4.7, "linea": [[869.59, -742.41], [875.06, -737.93]], "piezas": villafria},
        {"nombre": "edificio blanco, a la calle Griñón", "cota": 5.1, "linea": [[906.72, -637.87], [894.08, -623.57]], "piezas": griñon},
    ],
    "viste": [
        {"donde": "edificio grande del sureste (partes 1 y 3 del Catastro)", "caja": [853, -743, 926, -677], "pared": "ladrillo_claro", "tejado": "placa", "hastial": "granate",
         "como": "ladrillo claro anaranjado sobre zócalo gris de 1,65 m. Tejados de una sola agua, en escalones, de placa ondulada amarillenta, con canto granate de 60 cm. Los triángulos entre tejado y tejado son de chapa granate de onda ancha, vertical. Ventanas en bandas corridas de z 3,15 a 4,85 y, donde hay dos plantas, otra de 6,65 a 8,2. En cada quiebro, un paño retranqueado de ventana y panel gris. Un triángulo cerca de la puerta principal lleva un mural turquesa"},
        {"donde": "edificio blanco en U del campo de césped (parte 2)", "caja": [851, -671, 912, -610], "pared": "blanco_sucio", "zocalo": "laja", "techo": "#b08a80",
         "como": "una planta, cubierta plana rojiza con borde blanco de 30 cm; a mitad de la fachada de Griñón, un porche de paso con pilar. La cara que mira a las pistas (de [851.4, -641.3] a [875.7, -665.2]) es un mural de curvas y círculos azules sobre blanco, de punta a punta"}],
    "sueltos": sueltos,
    "plantas": [{"que": "falso pimentero", "sitio": s, "alto": h, "copa": c, "cota": 6.0, "nota": "hoja fina colgante, verde amarillento, tronco oscuro y torcido"} for s, h, c in (([772.3, -662.3], 7.8, 5.4), ([775.7, -669.4], 7.5, 6), ([783.4, -678.0], 8.2, 7), ([790.5, -681.0], 6.8, 6))]
    + [{"que": "pino carrasco", "sitio": s, "alto": h, "copa": c, "cota": 5.0, "nota": "tronco rojizo inclinado, limpio hasta 5 m, copa ancha"} for s, h, c in pinos]
    + [{"que": "árbol de sombra", "sitio": [848.8, -708.5], "alto": 7.5, "copa": 10, "cota": 5.2, "nota": "de hoja caída, copa ancha"}],
    "suelo": [
        {"que": "pista de balonmano", "poligono": [[795.2, -697.9], [811.0, -688.1], [837.7, -718.0], [821.3, -731.2]], "color": "pista_roja", "color2": "raya", "cota": 5.95, "dibujo": "rojo gastado, con las áreas en arco y rayas blancas de 5 cm"},
        {"que": "pista de fútbol sala", "poligono": [[827.4, -677.2], [815.3, -685.8], [837.4, -710.2], [849.8, -700.2]], "color": "pista_vino", "color2": "pista_azul", "cota": 5.85, "dibujo": "vino oscuro, con un área azul en medio círculo (radio 7 m) en cada punta y círculo en el centro"},
        {"que": "pistas de baloncesto", "poligono": [[858.7, -655.9], [835.1, -676.3], [850.4, -692.7], [872.8, -673.7]], "color": "pista_beis", "color2": "pista_azul", "cota": 5.45, "dibujo": "cemento rosado con cuatro zonas azules, dos en cada lado largo"},
        {"que": "suelo de los juegos", "poligono": [[772.6, -668.6], [783.2, -688.6], [797.9, -675.4], [785.9, -663.9], [778.9, -664.2]], "color": "caucho_rojo", "color2": "caucho_verde", "cota": 6.05, "dibujo": "caucho rojo con manchas verdes de borde ondulado"},
        {"que": "campo de césped", "poligono": [[872.3, -608.0], [850.5, -629.3], [876.3, -655.5], [896.3, -638.4]], "color": "cesped", "cota": 5.7, "dibujo": "césped artificial viejo, verde gris"},
        {"que": "patio de tierra", "poligono": [[848.5, -572.0], [806.5, -613.5], [826.0, -619.5], [842.5, -636.0], [872.0, -607.0], [857.0, -590.0]], "color": "tierra", "cota": 5.5},
        {"que": "huerto", "poligono": [[853.5, -574.5], [876.5, -594.5], [870.5, -601.5], [858.0, -589.0]], "color": "#6f6a4c", "cota": 5.3, "dibujo": "bancales estrechos, con setos alrededor"},
        {"que": "paseo de entrada", "poligono": [[826.8, -738.5], [830.3, -742.2], [870.0, -703.0], [889.0, -684.5], [884.0, -679.5], [862.0, -700.0]], "color": "#b5ada0", "cota": 5.0, "dibujo": "cemento; va del portón al fondo, entre las pistas y el edificio grande"}],
    "carteles": [{"texto": "COLEGIO P. NRA. SRA. DE LORETO", "que": "letras negras sobre una tira de azulejos blancos, en un bastidor de tubo verde", "alto": .28, "largo": 2.9, "sitio": g(4.5), "z": 2.38, "cota": 5.0, "rumbo": 223, "nota": "encima de la puerta pequeña, en la esquina de la calle de la Iglesia"}],
    "vistas": [
        {"desde": [820.6, -745.7], "rumbo": 46, "cabeceo": -3, "campo": 75, "ojo": 2.35, "se_ve": "la puerta principal con su rótulo, los pilares de piedra, los pinos a la derecha y la iglesia asomando a la izquierda"},
        {"desde": [756.3, -652.1], "rumbo": 86, "cabeceo": -6, "campo": 75, "ojo": 2.35, "se_ve": "la esquina: el portón verde, la fachada de aulas en fuga, el hastial del sol y el borde del mural azul", "foto": "miradas/bajado/catastro_foto/3974901XG9837F.jpg"},
        {"desde": [809.7, -598.2], "rumbo": 170, "cabeceo": -4, "campo": 75, "ojo": 2.35, "se_ve": "el mural de la cara, por encima de la tapia blanca y la valla"},
        {"desde": [771.0, -685.7], "rumbo": 55, "cabeceo": -4, "campo": 75, "ojo": 2.35, "se_ve": "el mural del mar y los juegos, detrás del muro de piedra y los pimenteros"},
        {"desde": [805.4, -729.1], "rumbo": 25, "cabeceo": -3, "campo": 75, "ojo": 2.35, "se_ve": "la pista roja detrás del muro de piedra, con el aulario a la izquierda y la iglesia en el centro"},
        {"desde": [874.0, -760.5], "rumbo": 16, "cabeceo": -5, "campo": 75, "ojo": 2.35, "se_ve": "el edificio grande por Villafría, con sus tejados en escalones y los triángulos granates"}],
    "fotos": [{"ruta": "miradas/bajado/catastro_foto/3974901XG9837F.jpg", "de": "Catastro, hacia 2014", "sirve_para": "la esquina de Villanubla: el aulario, el portón y la torreta. Entonces no estaban los murales"}],
    "copa_es": "`copa` es el diámetro, en metros. En datos/arboles los cuatro pimenteros de los juegos salen como pino u olivo: son falsos pimenteros",
    "linda_con": "La plaza, el atrio y la iglesia van en iglesia_loreto; los dos muros de piedra que cierran la plaza van aquí",
    "sin_dato": ["las fachadas de dentro de la finca (a los patios y al campo de césped)", "el dibujo exacto del mural de círculos azules y el del triángulo turquesa: solo se ven de lejos", "la mitad de la fachada de Villanubla la tapa un naranjo: las aulas de en medio se dan iguales a las que se ven", "el sitio exacto de las banderas (a unos 3 m)"],
}
json.dump(f, open(_RAIZ + "/datos/sitios/colegio_loreto.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("colegio_loreto escrito")
