# -*- coding: utf-8 -*-
"""La avenida del centro, leída a ojo en la foto aérea de junio de 2025 y en las fotos de coche de julio de 2022 (KartaView). En metros a lo largo (s) y de lado (t), ver avenida.py.

formas()  -> {"calzada": [polígono], "acera": [(polígono, tipo)], "mediana": [polígono]} para calles.py: aquí manda esto
marcas()  -> lista de marcas con el formato de datos\\marcas
cosas()   -> (cosas, arboles) con el formato de datos\\calles\\*.json
Uso: python -I avenida_mano.py        escribe datos\\calles\\avenida_mirador.json"""
import json
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import avenida as A
import comun as c
import numpy as np
from shapely.geometry import LineString, Polygon


def lin(p, paso=2.0):
    """Quebrada en (s, t) -> puntos (x, y), cada 2 m para que siga la curva."""
    s, t = [], []
    for (a, u), (b, v) in zip(p[:-1], p[1:]):
        n = max(1, int(math.hypot(b - a, v - u) / paso))
        for k in range(n):
            s.append(a + (b - a) * k / n)
            t.append(u + (v - u) * k / n)
    s.append(p[-1][0])
    t.append(p[-1][1])
    x, y = A.a_mapa(s, t)
    return [[round(float(a), 2), round(float(b), 2)] for a, b in zip(x, y)]


def foto(x, y):
    """Un punto leído en la foto, llevado al mapa."""
    return [round(float(v), 2) for v in A.al_mapa(x, y)]


def pol(p):
    return Polygon(lin(p + p[:1])).buffer(0)


def banda(a, b):
    """Entre dos quebradas en (s, t)."""
    return Polygon(lin(a) + lin(b)[::-1]).buffer(0)


def corta(p, s0, s1):
    """El trozo de una quebrada entre s0 y s1."""
    S, T = [q[0] for q in p], [q[1] for q in p]
    v = [(s0, float(np.interp(s0, S, T)))] + [q for q in p if s0 < q[0] < s1] + [(s1, float(np.interp(s1, S, T)))]
    return v


# ---- pintura y bordes, de oeste a este
EJE = [(20, -4.2), (50, -3.4), (80, -3.75), (100, -3.8), (150, -4.3), (205, -4.35), (240, -4.07), (280, -3.83), (300, -3.5), (330, -3.8), (360, -3.93), (400, -3.87), (440, -3.8), (478, -4.0), (494, -3.8), (506, -3.3), (515, -2.4), (529, -1.2), (546, -1.2), (574, -.6),
       (604, -.35), (620, -.4), (640, -.8), (655, -1.9), (668, -2.9), (680, -3.6), (700, -3.75), (760, -3.9), (810, -3.9)]
BORDE_S = [(20, -7.6), (30, -7.3), (50, -6.85), (62, -7.1), (105, -7.1), (125, -7.35), (147, -7.5), (190, -7.6), (215, -7.75), (240, -7.35), (267, -7.2), (290, -7.1), (310, -7.15), (337, -7.25), (360, -7.4), (419, -7.3)]
BORDILLO_S = [(20, -8.25), (50, -7.9), (62, -8.3), (125, -8.3), (147, -8.6), (190, -8.75), (230, -8.7), (246, -8.4), (256, -8.4), (270, -8.1), (290, -8.0), (300, -7.75), (337, -7.8)]
# desde el 338 la acera se retira: hay sitio para aparcar
BAHIA_S = [(338, -7.9), (339.2, -8.8), (340.6, -10.1), (342.5, -10.5), (400, -10.45), (420, -10.4), (428, -10.4), (431, -10.9), (433.2, -12.2), (434.6, -14.5), (435, -17)]
VIA_S = [(447, -17), (447.6, -14.9), (449.2, -13.7), (452, -13.4), (470, -13.35), (478, -12.7), (490, -12.4), (500, -11.9), (505, -11.3), (510, -10.7), (518, -9.8), (524, -8.9), (530, -8.3), (540, -9.0), (560, -9.2), (580, -9.5), (600, -9.75), (608, -9.9), (610.5, -11.3), (612, -14)]
FUERA_S = [(20, -10.9), (125, -11.0), (245, -11.2), (256, -13.6), (291, -13.6), (299, -11.4), (337, -11.5), (342, -13.1), (420, -13.1), (431, -15.5), (436, -17)]
FUERA_E = [(446, -17), (452, -15.7), (490, -15.6), (500, -14.6), (510, -13.8), (520, -12.8), (530, -12.0), (540, -12.1), (550, -12.3), (560, -12.7), (590, -12.4), (600, -12.5), (610, -13.0), (612.5, -14.5)]
ESTE_S = [(622, -9), (623.2, -5.0), (626, -3.9), (640, -4.4), (655, -5.4), (668, -6.6), (674, -7.2), (677, -9.2), (677.6, -13)]
ESTE_S2 = [(682, -13), (683, -8.6), (686, -7.9), (700, -8.0), (733, -8.3), (735.3, -9.5), (735.6, -14)]
ESTE_S3 = [(742, -14), (742.4, -9.2), (745, -8.5), (770, -8.2), (779, -8.2), (781, -9.8), (781.3, -14)]
SEPARA = [(446.3, -8.25), (456, -8.35), (470, -8.45), (485, -8.6), (497.5, -8.0), (503, -7.7), (510, -7.35), (516, -6.9), (521, -6.35), (527, -6.0), (535, -5.8), (550, -5.8), (558, -5.75), (575, -5.4), (590, -5.1), (609, -4.8)]
MEDIANA_N = [(256.5, 1.2), (280, 1.15), (296, 1.1), (311.3, .9), (340, .85), (360, .75), (420, .9), (455.6, .85)]
NORTE = [(20, 1.0), (60, .9), (100, .8), (150, .75), (185, .7), (255, .75)]
NORTE_VIA = [(257, 6.9), (296.5, 7.2)]
NORTE_VIA2 = [(311, 7.3), (420, 7.3), (462, 7.4)]
# farolas de la acera sur: el pie sale de la punta de su sombra (aérea) y de las fotos de coche; las dos cosas casan a menos de un metro
FAROLAS_S = [(40.6, -10.8), (67.4, -10.8), (93.6, -10.8), (119.3, -10.9), (146.1, -11.1), (170.8, -11.2), (195.0, -11.4), (219.5, -11.2), (243.6, -10.9), (263.8, -10.9), (288.2, -10.8), (302.7, -10.9), (326.8, -10.8), (353.9, -12.9), (379.0, -13.0), (405.2, -13.0),
             (430.3, -12.9), (454.6, -14.3), (480.8, -14.2), (507.5, -13.4), (534.8, -11.5), (564.3, -12.1), (590.2, -11.9), (613.5, -11.6), (624.0, -8.4), (650.0, -7.4), (698.3, -10.9), (722.7, -10.9), (749.6, -11.1), (775.6, -11.1)]
# las de la acera norte, solo por las fotos de coche (± 3 m)
FAROLAS_N = [(299, 8.0), (323, 8.0), (347.5, 8.0), (386, 8.0), (411, 8.0), (435, 8.0), (457, 8.1)]
# ficus en bola de la acera sur: s, t, copa
FICUS = [(24.1, -11.3, 2.0), (50.2, -10.6, 2.3), (58.2, -10.6, 2.8), (68.2, -10.9, 2.4), (76.2, -10.8, 2.6), (81.3, -10.5, 2.6), (85.0, -10.7, 2.8), (94.5, -10.9, 2.3), (102.7, -10.9, 2.4), (110.8, -11.0, 1.9), (120.2, -10.9, 2.0), (131.5, -11.1, 1.7),
         (139.7, -11.2, 2.5), (147.0, -11.4, 2.0), (155.7, -11.3, 2.2), (163.6, -11.5, 2.5), (172.0, -11.1, 2.3), (187.8, -11.1, 1.9), (196.5, -11.0, 2.2), (203.0, -11.1, 1.7), (211.0, -11.3, 2.0), (226.9, -11.1, 2.6), (234.6, -11.0, 1.6),
         (264.9, -10.75, 2.3), (272.25, -10.98, 1.8), (279.8, -10.85, 1.7), (304.05, -10.55, 2.1), (311.25, -10.3, 1.9), (319.7, -10.15, 1.7), (329.1, -10.7, 2.2), (344.9, -13.1, 3.0), (354.0, -13.2, 2.6), (361.9, -12.8, 1.9), (370.25, -13.25, 2.8),
         (380.0, -12.9, 2.2), (388.1, -13.05, 2.2), (396.5, -13.0, 2.2), (414.1, -12.9, 1.7), (464.2, -14.41, 1.8), (472.4, -14.49, 1.9), (481.5, -14.14, 1.7), (490.0, -13.58, 2.7), (502.4, -12.8, 2.2), (509.4, -11.9, 1.8), (520.3, -10.9, 1.7), (529.2, -9.6, 1.7),
         (539.2, -10.1, 1.7), (548.2, -10.1, 1.6), (563.0, -10.4, 1.5), (587.9, -10.5, 1.8), (598.5, -10.6, 2.4), (607.2, -10.8, 2.6), (663.4, -9.8, 2.8), (673.4, -10.6, 2.2), (698.0, -10.3, 2.4), (713.9, -10.7, 2.6), (723.4, -10.5, 1.9), (750.0, -11.0, 2.7),
         (758.1, -11.0, 2.0), (765.6, -11.2, 2.2), (778.2, -11.3, 2.7)]


def formas():
    q = lambda *v: list(v)
    calz = [banda(corta(NORTE, 20, 255), corta(BORDILLO_S, 20, 255)),                                       # hasta el principio de la mediana
            banda([(255, .75), (257.6, 1.9), (257.9, 6.9)] + NORTE_VIA[1:] + [(311, 7.3)] + NORTE_VIA2[1:] + [(462, 7.4)], corta(BORDILLO_S, 255, 337) + BAHIA_S[:-4] + [(447.6, -10.4), (462, -10.4)]),
            banda([(447.6, -4), (612, -4)], VIA_S[1:-2] + [(612, -9.9)]),                                      # la vía de servicio del sur y su calzada
            banda([(462, 7.4), (471, 7.3), (502.5, 7.3), (515, 8.2), (519, 9.7), (557.5, 9.6)], [(462, -4.2), (557.5, -5)]),    # a la derecha del cruce, el norte es ancho: llega a la tapia
            pol([(427, -10.4), (431, -10.9), (433.2, -12.2), (434.6, -14.5), (435, -17), (447, -17), (447.6, -14.9), (449.2, -13.7), (452, -13.4), (453, -10)]),                     # la boca de la calle que cruza
            banda([(551, 3.0), (612, 3.0), (640, 2.4), (655, 1.4), (668, .8), (690, -.2), (780, -.3)], [(551, -5), (612, -5), (622, -4.2)] + corta(ESTE_S, 626, 674) + [(677, -7.3), (683, -7.8)] + corta(ESTE_S2, 686, 733) + [(745, -8.4), (780, -8.1)])]
    roja = "baldosa_roja"
    acera = [(banda(corta(BORDILLO_S, 20, 246), corta(FUERA_S, 20, 246)), roja), (banda(corta(BORDILLO_S, 256.5, 290.5), corta(FUERA_S, 256.5, 290.5)), roja),
             (banda(corta(BORDILLO_S, 299, 337) + BAHIA_S, corta(FUERA_S, 299, 436)), roja), (banda(VIA_S, FUERA_E), roja),
             (banda(ESTE_S, [(622, -9), (626, -7.0), (640, -7.6), (655, -9.0), (668, -10.0), (674, -11), (676, -13)]), roja), (banda(ESTE_S2, [(683.5, -13), (686, -11.8), (733, -11.8), (734.5, -14)]), roja),
             (banda(ESTE_S3, [(743.5, -14), (746, -12.0), (779, -12.0), (780, -14)]), roja)]
    med = [LineString(lin(corta(MEDIANA_N, a, b))).buffer(.62, cap_style="round") for a, b in ((257, 295.6), (311.8, 454.9))]
    med += [LineString(lin(corta(SEPARA, a, b))).buffer(.28, cap_style="flat") for a, b in ((446.3, 456.0), (460.7, 484.8), (497.3, 551.2), (557.0, 609.0))]
    return {"calzada": calz, "acera": acera, "mediana": med}


BLANCO = "blanco"


def linea(tipo, p, ancho=.12, trazo=None, **k):
    return dict({"tipo": tipo, "linea": lin(p, 4), "ancho": ancho, "trazo": trazo, "color": BLANCO}, **k)


def paso(p, **k):
    return dict({"tipo": "paso_cebra", "poligono": [lin(p + p[:1])[:-1]], "ancho": .5, "trazo": [.5, .5], "color": BLANCO}, **k)


def marcas():
    r = [linea("eje", corta(EJE, a, b), .15) for a, b in ((20, 418.8), (447.5, 455.7), (461, 487), (495, 551.0), (557.3, 805))]
    r += [linea("borde", corta(BORDE_S, a, b), .15) for a, b in ((20, 246), (256, 291), (299, 337))]
    r += [linea("borde", corta(BORDE_S, 337, 418.5), .15, [1.0, 1.15])]                                       # trazos cortos: a la derecha se puede parar
    r += [linea("borde", [(s, t + .95) for s, t in corta(SEPARA, a, b)], .12) for a, b in ((447, 456), (461, 485), (497.5, 551), (557.3, 609))]
    r += [linea("borde", [(s, t) for s, t in p], .12) for p in ([(20, .15), (100, .0), (150, -.05), (254, -.05)], [(257, .05), (296, -.1)], [(311, -.2), (360, -.35), (420, -.2), (455, -.2)])]
    r += [linea("borde", [(s, t) for s, t in p], .12) for p in ([(477, .3), (500, .5), (515, 1.6), (530, 2.6), (545, 2.7), (551, 2.7)], [(592, 3.1), (612, 3.0), (640, 2.5), (655, 1.5), (668, 1.0), (685, -.1), (780, -.2)])]
    # líneas de parar
    r += [linea("stop", p, .4) for p in ([(419.4, -4.1), (419.4, -7.2)], [(451.4, 1.8), (451.4, 4.5)], [(476.2, -.7), (476.2, -3.7)], [(550.4, -1.5), (550.4, -4.8)], [(557.9, 5.6), (557.9, -.9)])]
    # el paso con semáforo cruza la avenida entera; el de la curva, también; el viejo de la vía de servicio
    r += [paso([(456.2, -13.2), (460.5, -13.2), (460.5, .15), (456.2, .15)]), paso([(456.5, 1.5), (461.0, 1.5), (462.3, 7.3), (457.8, 7.3)]), paso([(551.9, -9.1), (556.7, -9.1), (556.7, 9.5), (551.9, 9.5)]),
          paso([(489.0, -12.3), (494.0, -12.1), (494.0, -8.4), (489.0, -8.4)]), paso([(488.3, -6.6), (494.0, -6.6), (494.0, -.6), (488.3, -.6)], gastado=.7)]
    # cebreados: el pico de antes del cruce y los dos triángulos de la calle que sale en diagonal, con sus hitos verdes
    r += [{"tipo": "cebreado", "poligono": [lin([(424.4, -7.45), (430.4, -9.7), (428.6, -10.25), (422.4, -10.25), (424.4, -7.45)])[:-1]], "ancho": .5, "trazo": [.5, 1.1], "color": BLANCO},
          {"tipo": "cebreado", "poligono": [[foto(314.1, -333.6), foto(318.6, -343.6), foto(329.0, -344.2)]], "ancho": .5, "trazo": [.5, .55], "color": BLANCO, "hitos": 2.1},
          {"tipo": "cebreado", "poligono": [[foto(320.4, -348.3), foto(324.2, -355.6), foto(328.6, -348.3)]], "ancho": .5, "trazo": [.5, .55], "color": BLANCO, "hitos": 2.1}]
    return r


def cosa(que, s, t, mira, **k):
    x, y = A.a_mapa(s, t)
    return dict({"que": que, "x": round(float(x), 2), "y": round(float(y), 2), "rumbo": round((A.rumbo(s) + mira) % 360, 1)}, **k)


def cosas():
    al_norte, al_sur, a_oeste, a_este = -90, 90, 180, 0                                                   # hacia dónde mira, respecto a la marcha oeste-este
    r = [cosa("farola", s, t, al_norte, alto=9.0, donde="acera sur") for s, t in FAROLAS_S]
    r += [cosa("farola", s, t, al_sur, alto=9.0, donde="acera norte", seguro=.6) for s, t in FAROLAS_N]
    r += [cosa("semaforo_brazo", 423.9, -11.3, a_oeste, alto=5.7, brazo=4.0, grupo=0, color="#1f3d6b", nota="columna azul que se curva; lleva además un semáforo a media altura"),
          cosa("semaforo_brazo", 473.4, -.45, a_este, alto=5.7, brazo=3.4, grupo=0, color="#1f3d6b", nota="para quien viene del este, sobre una isleta de bordillo a franjas amarillas y blancas"),
          dict(cosa("semaforo_brazo", 447.5, -23.6, 0, alto=5.0, brazo=4.0, grupo=1, color="#1f3d6b"), **dict(zip("xy", foto(216.5, -272.4))), rumbo=209.6),
          cosa("semaforo_poste", 434.8, -13.3, a_oeste, alto=3.4, grupo=1, color="#1f3d6b", nota="dos cuerpos: el de la calle que cruza y el de quien cruza a pie"),
          cosa("semaforo_poste", 450.2, -8.3, a_oeste, alto=3.6, grupo=0, color="#1f3d6b"),
          cosa("semaforo_poste", 451.3, -14.2, a_oeste, alto=3.4, grupo=0, color="#1f3d6b"),
          cosa("semaforo_poste", 454.4, .85, a_oeste, alto=3.4, grupo=0, color="#1f3d6b"),
          cosa("semaforo_poste", 461.3, 8.0, a_oeste, alto=3.0, grupo=0, color="#1f3d6b", seguro=.6),
          cosa("armario", 449.7, -14.1, al_norte, alto=1.5, ancho=1.1, fondo=.45, color="#4d5b45", nota="caja verde de los semáforos, sobre un pie claro"),
          cosa("senal:curva", 425.9, -11.3, a_oeste, alto=2.9, nota="curva a la derecha y, debajo, paso de peatones"),
          cosa("senal:peatones", 433.4, -12.3, a_oeste, alto=2.7), cosa("cartel", 431.0, -15.8, a_oeste, alto=1.5, ancho=1.6, alto_chapa=.35, color="#e8e8e4", texto="ecoparque", nota="flecha blanca baja, con dos postes"),
          cosa("senal:prohibido_adelantar", 349.4, -11.8, a_oeste, alto=2.6), cosa("senal:prohibido_adelantar", 349.4, 1.0, a_oeste, alto=2.6, seguro=.6),
          cosa("senal:stop", 447.4, -8.3, al_sur, alto=2.6, seguro=.6), cosa("senal:peatones", 546.5, -5.8, a_oeste, alto=3.0), cosa("senal:curva_izquierda", 591.4, -5.1, a_oeste, alto=2.9),
          cosa("marquesina", 407.7, -12.6, al_norte, alto=2.5, ancho=5.2, fondo=1.4, nota="parada de autobús; en la aérea de 2025 se ve su techo oscuro"),
          cosa("poste", 535.0, 9.8, 0, alto=8.0, nota="de madera, junto a la tapia"), cosa("poste", 503.0, 6.8, 0, alto=8.0, nota="de madera, en la esquina"), cosa("poste", 576.4, -11.9, 0, alto=8.0, nota="de madera, junto a la tapia"),
          cosa("contenedor", 594.0, 8.3, al_sur, color="#6f757b", seguro=.6), cosa("iglu", 596.2, 8.3, al_sur, color="#3f9a4d", seguro=.6)]
    a = []
    for s, t, copa in FICUS:
        x, y = A.a_mapa(s, t)
        a.append({"especie": "ficus", "alto": round(2.3 + .55 * copa, 1), "copa": copa, "x": round(float(x), 2), "y": round(float(y), 2), "forma": "bola", "tronco_libre": 1.7})
    a.append({"especie": "washingtonia", "alto": 15, "copa": 3.0, **dict(zip("xy", foto(270.3, -297.7))), "nota": "sola y muy alta"})
    return r, a


def suelo():
    parche = lambda s, t, largo, ancho, color, nota: dict(zip(("x", "y"), [round(float(v), 2) for v in A.a_mapa(s, t)]), que="parche", largo=largo, ancho=ancho, color=color, nota=nota, rumbo=round(A.rumbo(s), 1))
    return [parche(462.1, -10.0, 6.4, 2.3, "#55554f", "asfalto nuevo en la vía de servicio"), parche(444.6, -6.0, .35, 13.0, "#6a6a64", "zanja tapada, de lado a lado")]


if __name__ == "__main__":
    r, a = cosas()
    f = os.path.join(c.DATOS, "calles", "avenida_mirador.json")
    c.guarda_json(f, {"calle": "Avenida del Mirador", "trozo": "de 400 m al oeste a 400 m al este del centro", "de": "foto aérea de 2025 y fotos de coche de 2022", "por": "barrio-datos", "seguro": .9,
                      "nota": "Los ficus y las farolas de la acera sur, a menos de 1 m. Las farolas del norte, a unos 3 m. La valla de anuncios de 2022 ya no está en 2025: ahora hay una obra. La palmera seca del cruce tampoco.",
                      "cosas": r, "arboles": a, "suelo": suelo()}, indent=1)
    print(len(r), "cosas,", len(a), "árboles ->", f)
    m = marcas()
    print(len(m), "marcas")
