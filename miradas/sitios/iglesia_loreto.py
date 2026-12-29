# -*- coding: utf-8 -*-
"""La iglesia del barrio y su plaza de los naranjos. Escribe datos/sitios/iglesia_loreto.json.
Regla de este sitio: s = metros a lo largo de la fachada desde la esquina oeste del Catastro (822.49,-649.87) hacia el sureste; d = metros hacia dentro (negativo: hacia la plaza).
De donde sale: tejados y aleros, del laser de 2016 (dos puntos de la espadana caen a 5 cm de lo leido en la foto); fachada, de la foto del Catastro puesta de frente
y de dos vistas de calle; plaza, de la vista de calle y la aerea de 2025; esquinas de la finca, del Catastro. z = 0 es el suelo del atrio (cota 6,45 en datos/terreno)."""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import json
import math

A, U, V = (822.49, -649.87), (.6572, -.7536), (.7536, .6572)
CAL, OCRE, TEJA, PIEDRA, HIERRO, PUERTA, ROSA = "cal", "ocre", "teja", "piedra", "hierro", "puerta", "rosa"
EJE = 6.25                                                        # el eje de la fachada, en metros desde el principio de su linea


def w(s, d):
    return [round(A[0] + s * U[0] + d * V[0], 2), round(A[1] + s * U[1] + d * V[1], 2)]


def caja(s0, s1, d0, d1):
    return [w(s0, d0), w(s1, d0), w(s1, d1), w(s0, d1)]


def simetrico(medio):
    """De la mitad derecha del perfil (distancia al eje, alto), de abajo arriba, al contorno entero."""
    return [[round(EJE - x, 2), z] for x, z in medio] + [[round(EJE + x, 2), z] for x, z in reversed(medio)]


def trebol(r=.5, sep=.66, cuadro=.73, zc=7.26):
    """El roseton: cuatro lobulos redondos y un cuadrado con las esquinas asomando entre ellos."""
    p = []
    for g in (0, 90, 180, 270):
        c = (sep * math.cos(math.radians(g)), sep * math.sin(math.radians(g)))
        for t in range(-80, 81, 20):
            p.append((c[0] + r * math.cos(math.radians(g + t)), c[1] + r * math.sin(math.radians(g + t))))
        e = math.radians(g + 45)
        k = cuadro * math.sqrt(2)
        p.append((k * math.cos(e), k * math.sin(e)))
    return [[round(EJE + x, 2), round(zc + y, 2)] for x, y in p]


muro = simetrico([(6.15, 0), (6.15, 6.72), (5.45, 7.08), (5.45, 8.3), (2.32, 10.0)])
espadana = simetrico([(2.32, 10.0), (2.29, 10.56), (1.91, 10.69), (2.21, 10.86), (2.3, 11.18), (2.15, 11.75), (2.07, 12.03), (2.1, 12.37), (1.97, 12.54), (1.97, 12.72), (1.83, 12.95), (1.85, 13.15),
                      (1.85, 13.28), (.38, 13.83), (.37, 14.27), (.24, 14.36), (.21, 14.53)])


def filo(x0, z0, x1, z1, g=.1):
    return [[round(x0, 2), z0], [round(x1, 2), z1], [round(x1, 2), round(z1 + g, 2)], [round(x0, 2), round(z0 + g, 2)]]


filos = []
for k in (-1, 1):
    for (a, za), (b, zb) in (((6.27, 6.68), (5.45, 7.1)), ((5.65, 8.3), (2.32, 10.0)), ((2.02, 13.24), (.38, 13.84))):
        filos.append(filo(EJE + k * a, za, EJE + k * b, zb))

fachada = [
    {"que": "pared_recortada", "d": [0, .45], "color": CAL, "puntos": muro, "nota": "lisa, encalada. Los dos hombros de abajo son el canto del primer contrafuerte"},
    {"que": "pared_recortada", "d": [0, 1.3], "color": CAL, "puntos": espadana, "nota": "la espadaña: cuerpo macizo de 1,3 m de grueso con los costados en curva (panza abajo, dos escaloncitos arriba), tejadillo de dos aguas y un dado que lleva la cruz"},
] + [{"que": "pared_recortada", "d": [-.1, .5], "color": TEJA, "puntos": p, "nota": "filo de teja, una hilada, vuela 10 cm"} for p in filos] + [
    {"que": "cuerpo", "x": [EJE - .755, EJE - .505], "d": [-.05, .1], "z": [11.33, 12.74], "color": OCRE, "nota": "marco de la campana: resalta 5 cm"},
    {"que": "cuerpo", "x": [EJE + .505, EJE + .755], "d": [-.05, .1], "z": [11.33, 12.74], "color": OCRE},
    {"que": "cuerpo", "x": [EJE - .85, EJE + .85], "d": [-.12, .1], "z": [11.18, 11.33], "color": OCRE, "nota": "alféizar, sobresale 10 cm a cada lado"},
    {"que": "pared_recortada", "d": [-.05, .1], "color": OCRE, "puntos": [[EJE - .755, 12.74], [EJE + .755, 12.74], [EJE + .755, 13.03], [EJE + .45, 13.16], [EJE, 13.21], [EJE - .45, 13.16], [EJE - .755, 13.03]], "nota": "por arriba el marco acaba en un arco muy rebajado"},
    {"que": "hueco", "tipo": "hueco de campana, de parte a parte: se ve el cielo", "x": [EJE - .505, EJE + .505], "d": [0, 1.3], "z": [11.33, 12.74], "color": "cielo", "nota": "por dentro, blanco"},
    {"que": "pared_recortada", "d": [-.01, .35], "color": OCRE, "puntos": trebol(), "nota": "rosetón en forma de trébol de cuatro hojas, hundido unos 35 cm y pintado de ocre por dentro; 2,3 m de lado a lado"},
    {"que": "hueco", "tipo": "disco del rosetón", "forma": "círculo", "x": [EJE - .49, EJE + .49], "d": [-.02, .33], "z": [6.77, 7.75], "color": "oscuro", "nota": "al fondo del hueco, a 33 cm; redondo, de 0,98 m, oscuro, con una imagen en relieve que de lejos no se distingue"},
    {"que": "rotulo", "x": [EJE - .82, EJE + .82], "d": -.01, "z": [5.81, 5.94], "texto": "PARROQUIA CASTRENSE", "color": "letra", "letra": "romana con remates, versalitas"},
    {"que": "rotulo", "x": [EJE - 1.16, EJE + 1.16], "d": -.01, "z": [5.54, 5.76], "texto": "NTRA. SRA. DE LORETO", "color": "letra", "letra": "romana con remates; LORETO, más alta que el resto"},
    {"que": "rotulo", "x": [EJE - 1.06, EJE + 1.06], "d": -.01, "z": [5.34, 5.47], "texto": "ACADEMIA GENERAL DEL AIRE", "color": "letra", "letra": "romana con remates, versalitas"},
    {"que": "cuerpo", "x": [EJE - 2.15, EJE - 1.55], "d": [-.6, 0], "z": [0, 3.92], "color": PIEDRA, "nota": "jamba de sillares grandes, junta fina"},
    {"que": "cuerpo", "x": [EJE + 1.55, EJE + 2.15], "d": [-.6, 0], "z": [0, 3.92], "color": PIEDRA},
    {"que": "cuerpo", "x": [EJE - 2.15, EJE + 2.15], "d": [-.6, 0], "z": [3.92, 4.5], "color": PIEDRA, "nota": "dintel; en el centro, un escudo pequeño oscuro de 30 cm"},
    {"que": "hueco", "tipo": "puerta", "x": [EJE - 1.55, EJE + 1.55], "d": -.1, "z": [.5, 3.92], "color": PUERTA, "hojas": 2, "nota": "dos hojas de tablas; en cada una, un herraje negro en forma de cruz de 0,9 m, a media altura y junto al centro"},
    {"que": "cuerpo", "x": [EJE - 3.0, EJE + 3.0], "d": [-1.6, 0], "z": [0, .17], "color": "escalon", "nota": "tres peldaños claros delante de la puerta (0,17 cada uno, el de arriba de 60 cm)"},
]


def costado(al_reves):
    """Los dos costados son iguales, en espejo: contrafuertes con teja cada 4 m y, entre ellos, ventanas altas de medio punto."""
    x = (lambda d: 22 - d) if al_reves else (lambda d: d)
    q = []
    for d in (5.7, 9.7, 13.7, 17.7, 21.7):
        q.append({"que": "cuerpo", "x": sorted([round(x(d) - .25, 2), round(x(d) + .25, 2)]), "d": [-.8, 0], "z": [0, 6.65], "color": CAL, "nota": "contrafuerte"})
        q.append({"que": "faldon", "x": sorted([round(x(d) - .3, 2), round(x(d) + .3, 2)]), "d": [-.88, 0], "z": [6.65, 7.05], "color": TEJA, "nota": "tejadillo del contrafuerte"})
    for d in (7.7, 11.7, 15.7):
        q.append({"que": "hueco", "tipo": "ventana", "arriba": "arco", "x": [round(x(d) - .35, 2), round(x(d) + .35, 2)], "d": .15, "z": [1.25, 3.85], "color": "oscuro", "nota": "alta y estrecha, arco de medio punto (clave a 4,2 m), sin marco"})
    return q


NO, SE = (4.05, "costado noroeste (da al patio del colegio)"), (15.36, "costado sureste (da a las pistas)")
verja_s = [7.2, 8.67, 10.15, 11.62, 13.1]
D = -34.65                                                        # la linea de la verja: la da la finca del Catastro y la aerea

f = {
    "id": "iglesia_loreto", "nombre": "La iglesia de Loreto", "tipo": "iglesia", "zona": "cerca", "orden": 1, "seguro": 0.9,
    "sitio": [837.0, -650.0], "fincas": ["3974902XG9837F"], "sustituye": True,
    "inconfundible": "Una fachada blanca y lisa, con una espadaña de curvas en lo alto: campana en un hueco ocre, reloj redondo debajo, rosetón ocre en forma de trébol y cruz fina de hierro arriba. Está al fondo de una plaza rosa con dos filas de naranjos.",
    "suelo_z": "z = 0 es el atrio (cota 6,45 en datos/terreno). La plaza está a -0,65 y la calle a -0,8: se sube por cuatro escalones",
    "colores": {"cal": "#f1efe9", "ocre": "#d9b463", "teja": "#cf8d69", "teja_vieja": "#b98a72", "piedra": "#bead8e", "hierro": "#26282a", "puerta": "#5e3428", "rosa": "#bfa39b", "escalon": "#cfc4ab", "bordillo": "#d8cfbf",
                "tierra": "#c9a988", "oscuro": "#3a3836", "cielo": "#9fc4ea", "letra": "#2b2a2a", "esfera": "#dfe3e4", "campana": "#8d9193", "yugo": "#5a4038", "galvanizado": "#9aa0a3", "atrio_claro": "#cfc8be", "atrio_rosa": "#c9aea4",
                "hoja_naranjo": "#6f7a2c", "hoja_oscura": "#33432b"},
    "volumenes": [
        {"que": "prisma", "poligono": caja(4.05, 15.36, .45, 22), "z": [0, 8.2], "color": CAL, "nota": "la nave"},
        {"que": "dos_aguas", "poligono": caja(4.05, 15.36, .45, 22), "z": [8.2, 11.05], "cumbrera": [w(9.7, .45), w(9.7, 22)], "alero": .45, "color": CAL, "teja": TEJA,
         "nota": "teja curva. La falda del sureste, al sol, naranja; la otra, más vieja, con muchas tejas crema. Debajo del alero, una cornisa blanca de 35 cm. Atrás acaba en un hastial blanco liso"},
        {"que": "prisma", "poligono": caja(4.05, 15.36, 22, 25.55), "z": [0, 3.7], "color": CAL, "techo": "teja_vieja", "nota": "cuerpo bajo de atrás: tejado de teja casi plano (de 3,65 junto a la nave a 3,95 atrás)"},
        {"que": "prisma", "poligono": caja(0, 4.05, 0, 4.73), "z": [0, 3.9], "color": CAL, "nota": "anejo del noroeste"},
        {"que": "cuatro_aguas", "poligono": caja(0, 4.05, 0, 4.73), "z": [3.9, 4.75], "cumbrera": [w(4.0, .9), w(4.0, 3.9)], "alero": .3, "color": CAL, "teja": "teja_vieja", "nota": "arrimado a la nave: cae hacia fuera y hacia los dos lados"},
        {"que": "prisma", "poligono": caja(15.36, 18.99, 0, 4.73), "z": [0, 3.9], "color": CAL, "nota": "anejo del sureste; en su frente, una ventana con reja (en `caras`)"},
        {"que": "cuatro_aguas", "poligono": caja(15.36, 18.99, 0, 4.73), "z": [3.9, 4.75], "cumbrera": [w(15.4, .9), w(15.4, 3.9)], "alero": .3, "color": CAL, "teja": "teja_vieja"},
    ] + [{"que": "prisma", "poligono": caja(7.1, 13.2, D - .1 - .32 * (i + 1), D - .1), "z": [-.65, round(-.16 * i, 2)], "color": "escalon", "nota": "escalón %d de 4, de piedra clara" % (i + 1)} for i in range(4)] + [
        {"que": "prisma", "poligono": caja(6.65, 7.1, D - .25, D + .2), "z": [-.65, 2.1], "color": CAL, "nota": "pilar blanco de la verja; por fuera baja con un ala curva que abraza los escalones"},
        {"que": "prisma", "poligono": caja(13.2, 13.65, D - .25, D + .2), "z": [-.65, 2.1], "color": CAL, "nota": "el otro pilar, igual"},
        {"que": "prisma", "poligono": caja(6.75, 7.1, D - 1.45, D - .25), "z": [-.65, .25], "color": CAL, "nota": "ala de los escalones"},
        {"que": "prisma", "poligono": caja(13.2, 13.55, D - 1.45, D - .25), "z": [-.65, .25], "color": CAL, "nota": "ala de los escalones"},
        {"que": "prisma", "poligono": caja(3.7, 6.65, D - .1, D + .1), "z": [-.65, 1.25], "color": CAL, "nota": "murete a los lados de la verja, con barrotes negros encima hasta 2,1 m"},
        {"que": "prisma", "poligono": caja(13.65, 14.85, D - .1, D + .1), "z": [-.65, 1.25], "color": CAL, "nota": "murete; entre él y el muro de piedra queda el paso de la rampa, con una cancela negra"},
        {"que": "prisma", "poligono": [w(16.35, D), w(16.55, D), w(18.35, -11.7), w(18.15, -11.7)], "z": [-.1, 1.0], "color": CAL, "nota": "tapia blanca del atrio hacia las pistas; encima, malla verde hasta 3,4 m"},
    ],
    "caras": [
        {"nombre": "fachada (mira al suroeste)", "linea": [w(3.45, 0), w(15.95, 0)], "piezas": fachada},
        {"nombre": NO[1], "linea": [w(NO[0], 22), w(NO[0], 0)], "piezas": costado(True) + [
            {"que": "hueco", "tipo": "ventana", "x": [1.0, 1.55], "d": .1, "z": [.95, 2.4], "color": "oscuro", "reja": "#2c2c2e"},
            {"que": "hueco", "tipo": "ventana", "x": [2.15, 2.9], "d": .1, "z": [.95, 2.4], "color": "oscuro", "reja": "#2c2c2e"}]},
        {"nombre": SE[1], "linea": [w(SE[0], 0), w(SE[0], 22)], "piezas": costado(False)},
        {"nombre": "frente del anejo sureste", "linea": [w(15.36, 0), w(18.99, 0)], "piezas": [{"que": "hueco", "tipo": "ventana", "x": [.85, 1.85], "d": .1, "z": [1.25, 2.85], "color": "oscuro", "reja": "#2c2c2e"}]},
    ],
    "sueltos": [
        {"que": "cruz", "sitio": w(9.7, .3), "z": [14.53, 16.22], "ancho": 1.4, "brazo_z": 15.44, "grueso": .04, "color": HIERRO, "nota": "de hierro, muy fina, con dos volutas pequeñas al pie"},
        {"que": "campana", "sitio": w(9.7, .55), "z": [11.5, 12.0], "diametro": .47, "color": "campana", "nota": "una sola, gris plata, colgada de un yugo de madera"},
        {"que": "yugo", "sitio": w(9.7, .55), "z": [12.05, 12.55], "ancho": .55, "color": "yugo", "nota": "con un eje de hierro de lado a lado a 12,1 m"},
        {"que": "reloj", "sitio": w(9.7, -.03), "z": 9.68, "diametro": .98, "rumbo": 229, "color": "esfera", "nota": "esfera blanca con aro negro de 5 cm, números negros grandes y agujas negras"},
        {"que": "farol", "sitio": w(7.8, -.85), "z": [3.8, 4.3], "color": HIERRO, "nota": "de forja, en la jamba izquierda"},
        {"que": "farol", "sitio": w(11.6, -.85), "z": [3.8, 4.3], "color": HIERRO, "nota": "igual, en la derecha"},
        {"que": "altavoz", "sitio": w(7.45, .3), "z": 10.65, "color": "oscuro", "nota": "bocina pequeña en cada hombro de la espadaña (la otra, enfrente)"},
        {"que": "verja", "linea": [w(verja_s[0], D), w(verja_s[-1], D)], "z": [.05, 2.5], "color": HIERRO, "postes": [w(s, D) for s in verja_s],
         "nota": "negra, cuatro paños de 1,47 m. Barrotes redondos cada 13 cm acabados en punta de lanza, dos travesaños arriba y zócalo de chapa de 40 cm abajo. Los dos postes de la puerta (2.º y 4.º) son gordos, de 20 cm; el del centro y los de los lados, finos"},
        {"que": "farola", "sitio": [805.25, -683.65], "z": [-.65, 8.1], "color": "galvanizado", "nota": "poste recto galvanizado con dos focos cuadrados, uno en la punta y otro a 7,4 m, que alumbran la plaza"},
        {"que": "barandilla", "linea": [w(14.85, -41.9), w(14.85, D - .3)], "z": [-.65, .35], "color": "galvanizado", "nota": "de la rampa: dos tubos, poste cada 2 m; sube con ella hasta 1 m sobre el atrio"},
    ],
    "plantas": [{"que": "naranjo", "sitio": w(6.45, d), "z0": -.65, "alto": h, "copa": c, "nota": "copa redonda recortada, tronco torcido y limpio hasta 1,4 m"} for d, h, c in ((-57.0, 4.0, 2.2), (-53.4, 3.4, 2.2), (-49.7, 3.2, 2.2), (-46.0, 3.1, 2.1), (-42.6, 3.1, 2.1), (-39.9, 3.0, 2.0))]
    + [{"que": "naranjo", "sitio": w(13.1, d), "z0": -.65, "alto": h, "copa": 2.1, "nota": "copa redonda recortada, tronco torcido y limpio hasta 1,4 m"} for d, h in ((-39.4, 2.9), (-43.3, 3.0), (-46.9, 3.2), (-50.7, 3.2), (-57.7, 3.4))]
    + [{"que": "palmera de abanico", "sitio": w(12.85, -2.6), "alto": 7.0, "copa": 4.0, "nota": "a la derecha de la puerta: tapa parte de la fachada. Ha crecido: en la foto de 2014 llegaba a media puerta"}]
    + [{"que": "ficus recortado", "sitio": [x, y], "alto": h, "copa": c, "nota": "copa ancha y tupida, verde muy oscuro, plana por debajo a 1,6 m; varios troncos"} for x, y, h, c in
       ((816.6, -662.0, 3.2, 5.2), (822.1, -667.9, 3.8, 7.0), (810.1, -668.2, 3.5, 5.2), (806.9, -670.9, 3.6, 6.0), (815.6, -673.5, 3.4, 5.8), (812.3, -676.9, 3.5, 6.0), (820.1, -658.7, 2.6, 2.8))],
    "suelo": [
        {"que": "plaza", "poligono": [[783.09, -689.35], [790.11, -699.88], [807.11, -684.86], [798.78, -675.43]], "z": -.65, "color": ROSA, "dibujo": "baldosa rosa de 40 cm con estrías cortas, a junta corrida"},
        {"que": "jardinera", "poligono": caja(5.55, 7.25, -58.3, -49.55), "z": -.6, "color": "tierra", "borde": {"ancho": .12, "alto": .12, "color": "bordillo"}, "nota": "tierra pelada con bordillo claro"},
        {"que": "jardinera", "poligono": caja(5.55, 7.25, -47.2, -39.1), "z": -.6, "color": "tierra", "borde": {"ancho": .12, "alto": .12, "color": "bordillo"}},
        {"que": "jardinera", "poligono": caja(12.05, 13.65, -58.3, -49.9), "z": -.6, "color": "tierra", "borde": {"ancho": .12, "alto": .12, "color": "bordillo"}},
        {"que": "jardinera", "poligono": caja(12.05, 13.65, -47.5, -39.4), "z": -.6, "color": "tierra", "borde": {"ancho": .12, "alto": .12, "color": "bordillo"}},
        {"que": "rampa", "poligono": caja(14.9, 16.3, -42.0, D), "z": [-.65, 0], "color": "atrio_claro", "nota": "sube del lado de la calle hacia el atrio, pegada al muro de piedra"},
        {"que": "atrio", "poligono": [[798.43, -675.02], [807.11, -684.86], [823.0, -671.69], [832.34, -663.72], w(15.9, 0), w(0, 0), [820.6, -649.96], [823.0, -652.68], [813.57, -660.99]], "z": 0, "color": "atrio_claro", "color2": "atrio_rosa",
         "dibujo": "paños cuadrados de unos 3,5 m, claros y rosados, alternados"},
    ],
    "vistas": [
        {"desde": [780.1, -696.0], "rumbo": 49, "cabeceo": -6, "campo": 75, "ojo": 2.35, "se_ve": "la estampa: la plaza con los naranjos en primer plano, los escalones y la verja, y la fachada al fondo, en el centro", "foto": "miradas/bajado/catastro_foto/3974902XG9837F.jpg"},
        {"desde": [791.8, -709.9], "rumbo": 34, "cabeceo": -4, "campo": 75, "ojo": 2.35, "se_ve": "la iglesia por encima de la valla de las pistas rojas, con el alero y los contrafuertes del costado"},
        {"desde": [805.4, -729.1], "rumbo": 25, "cabeceo": -3, "campo": 75, "ojo": 2.35, "se_ve": "de lado, con su tejado naranja, al otro lado de las pistas"},
        {"desde": [810.3, -597.8], "rumbo": 150, "cabeceo": -4, "campo": 75, "ojo": 2.35, "se_ve": "el costado largo de la nave detrás del patio de tierra del colegio"}],
    "fotos": [{"ruta": "miradas/bajado/catastro_foto/3974902XG9837F.jpg", "de": "Catastro, hacia 2014", "sirve_para": "la fachada entera, casi de frente: espadaña, campana, reloj, rosetón, rótulo y portada. Desde entonces solo han crecido los árboles y la palmera"}],
    "copa_es": "`copa` es el diámetro, en metros. El primer naranjo de la izquierda la tiene cargada hacia la calle, 25 cm: así no tapa la iglesia al llegar",
    "linda_con": "Los dos muros de piedra con valla verde que cierran la plaza por los lados, el pilar de piedra de la esquina y los juegos de la izquierda van en colegio_loreto",
    "sin_dato": ["las ventanas del costado sureste (se dan iguales a las del otro, que sí se ven)", "lo que hay entre la nave y el colegio por detrás", "la imagen del rosetón y el escudo de la puerta: de lejos no se leen", "los peldaños de la puerta: se ven entre los barrotes; son dos o tres"],
}
json.dump(f, open(_RAIZ + "/datos/sitios/iglesia_loreto.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("iglesia_loreto escrita")
