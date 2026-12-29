import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
# -*- coding: utf-8 -*-
import json


def entre(a, b, t):
    return [round(a[0] + (b[0] - a[0]) * t, 1), round(a[1] + (b[1] - a[1]) * t, 1)]


def lomos(o, e, n):                                           # n cumbres paralelas entre dos bordes: o (oeste, de sur a norte) y e (este)
    return [[entre(*o, (i + .5) / n), entre(*e, (i + .5) / n)] for i in range(n)]


SAL = [
 {"que": "monton", "nombre": "montaña grande", "poligono": [[3995.7, 95.2], [4008.2, 96.3], [4024.0, 91.8], [4041.0, 79.3], [4043.4, 70.2], [4040.0, 43.0], [4033.0, 22.6], [4020.7, -5.7], [4012.7, -9.1], [3987.8, -1.2], [3969.7, 6.3], [3959.5, 19.2], [3961.7, 34.0], [3978.7, 63.4]],
  "arriba": [[4010.0, 81.1], [4037.5, 69.0], [4024.2, 12.5], [3977.5, 21.3]], "z": [0, 8.2], "color": "sal", "techo": "sal", "lomos": lomos(([3977.5, 21.3], [4010.0, 81.1]), ([4024.2, 12.5], [4037.5, 69.0]), 12), "valle_z": 6.4,
  "nota": "no es un cono: son doce montones largos pegados, con la cumbre a la misma altura y un surco de casi 2 m entre uno y otro. Cada lomo acaba en medio cono. Por el lado oeste la sal cae lisa y muy blanca, a 38 grados"},
 {"que": "monton", "nombre": "montaña segunda", "poligono": [[4046.8, 43.0], [4055.8, 41.2], [4091.0, 24.9], [4097.8, 21.5], [4097.8, 13.5], [4089.8, 6.7], [4071.7, -27.3], [4046.8, -17.0], [4029.8, -9.1], [4027.5, 2.2], [4032.0, 15.8]],
  "arriba": [[4055.0, 34.0], [4089.0, 19.5], [4072.5, -19.0], [4036.5, -4.0]], "z": [0, 8.0], "color": "sal", "techo": "sal_vieja", "lomos": lomos(([4036.5, -4.0], [4055.0, 34.0]), ([4072.5, -19.0], [4089.0, 19.5]), 8), "valle_z": 6.8, "nota": "la cima esta llena de conitos de medio metro, en filas; el lado este esta cortado casi a plomo"},
 {"que": "monton", "nombre": "monton pegado", "poligono": [[4086.4, 6.7], [4100.0, -3.5], [4095.5, -18.2], [4083.0, -32.9], [4074.0, -29.5], [4073.0, -20.0]], "z": [0, 5.0], "color": "sal"},
 {"que": "monton", "nombre": "monton del este", "poligono": [[4135.0, 22.0], [4144.0, 38.0], [4162.0, 39.0], [4182.0, 31.0], [4182.0, 16.0], [4174.0, 2.0], [4162.0, 3.0], [4152.0, 6.0], [4138.0, 11.0]], "z": [0, 7.0], "color": "sal", "lomos": lomos(([4148.0, 9.0], [4147.0, 32.0]), ([4172.0, 8.0], [4176.0, 27.0]), 5), "valle_z": 5.4},
 {"que": "monton", "nombre": "monton bajo", "poligono": [[4122.0, 0.0], [4128.0, 8.0], [4140.0, 9.0], [4156.0, -2.0], [4148.0, -14.0], [4136.0, -12.0]], "z": [0, 4.0], "color": "sal"},
 {"que": "monton", "nombre": "monton del sureste", "poligono": [[4156.0, -4.0], [4166.0, -2.0], [4174.0, -12.0], [4175.6, -28.0], [4173.0, -51.0], [4158.0, -60.0], [4150.0, -52.0], [4148.0, -36.0], [4154.0, -18.0]], "z": [0, 7.0], "color": "sal_vieja", "nota": "un lomo largo de norte a sur"},
 {"que": "monton", "nombre": "monton del sur", "poligono": [[4138.0, -95.0], [4141.0, -86.0], [4148.0, -84.0], [4156.0, -90.0], [4157.0, -98.0], [4150.0, -106.0], [4141.0, -103.0]], "z": [0, 5.0], "color": "sal"},
 {"que": "monton", "nombre": "sal recien recogida", "poligono": [[3984.0, 164.0], [3988.0, 172.0], [4000.0, 188.0], [4010.0, 189.0], [4030.0, 175.0], [4024.0, 158.0], [4004.0, 137.0], [3996.0, 140.0], [3986.0, 150.0]], "z": [0, 3.5], "color": "sal_rosa", "nota": "chata y un poco rosa: aun esta mojada"},
 {"que": "monton", "nombre": "sal recien recogida, la pequena", "poligono": [[3965.0, 170.0], [3969.0, 178.0], [3977.0, 181.0], [3985.0, 176.0], [3987.0, 167.0], [3980.0, 159.0], [3970.0, 161.0]], "z": [0, 3.0], "color": "sal_rosa"}]

# el almacen grande: seis naves pegadas; cada cumbrera corre de oeste a este
N0, U, V = (4103.81, 172.85), (0.9115, -0.4113), (-0.4113, -0.9115)          # esquina norte, a lo largo de cada nave, de nave en nave


def g(u, v):
    return [round(N0[0] + U[0] * u + V[0] * v, 2), round(N0[1] + U[1] * u + V[1] * v, 2)]


NAVES = []
for a, c, b in ((0, 11.7, 20.5), (20.5, 29.2, 38), (38, 47, 57), (57, 67.2, 80), (80, 92.3, 105), (105, 117.3, 126.6)):
    p = [g(0, a), g(60.3, a), g(60.3, b), g(0, b)]
    NAVES += [{"que": "prisma", "nombre": "almacen grande, paredes", "poligono": p, "z": [0.6, 6.4], "color": "crema"},
              {"que": "dos_aguas", "nombre": "almacen grande, tejado", "poligono": p, "z": [6.4, 8.6], "cumbrera": [g(0, c), g(60.3, c)], "color": "crema", "teja": "uralita", "alero": 0.2}]


def nave(n, p, alero, cima, cu, teja="uralita", pared="cal"):
    return [{"que": "prisma", "nombre": n, "poligono": p, "z": [0.2, alero], "color": pared}, {"que": "dos_aguas", "nombre": n + ", tejado", "poligono": p, "z": [alero, cima], "cumbrera": cu, "color": pared, "teja": teja, "alero": 0.2}]


FABRICA = (nave("nave larga blanca", [[3976.95, 335.47], [3981.0, 346.69], [3983.02, 347.48], [4002.18, 298.06], [3992.85, 294.45]], 5.0, 7.6, [[3979.8, 341.5], [3997.5, 296.3]])
           + nave("nave del norte", [[3942.45, 322.11], [3939.2, 330.5], [3981.0, 346.69], [3976.95, 335.47]], 4.6, 7.0, [[3940.8, 326.3], [3979.5, 341.3]])
           + nave("nave alta", [[3951.13, 299.73], [3961.38, 303.7], [3974.75, 269.2], [3964.5, 265.23]], 7.0, 9.8, [[3956.3, 301.7], [3969.6, 267.2]], "uralita_parda")
           + nave("nave del sur", [[3979.41, 271.01], [3975.43, 281.28], [4004.4, 292.4], [4008.32, 282.21]], 5.6, 7.6, [[3977.4, 276.1], [4006.4, 287.3]], "chapa")
           + nave("casita del patio", [[3944.26, 317.44], [3956.38, 322.14], [3961.08, 310.02], [3948.96, 305.32]], 5.0, 6.6, [[3946.6, 311.4], [3958.7, 316.1]])
           + [{"que": "prisma", "nombre": "oficinas", "poligono": [[3986.96, 185.67], [3975.11, 193.94], [3982.26, 204.19], [3996.57, 194.2]], "z": [0.2, 7.5], "color": "cal", "techo": "chapa", "nota": "dos plantas, tejado plano y ventanas pequenas en fila"},
              {"que": "prisma", "nombre": "nave del oeste, paredes", "poligono": [[3906.92, 207.32], [3922.9, 219.63], [3941.22, 195.91], [3932.39, 189.09], [3923.0, 201.0], [3911.0, 191.5], [3909.77, 171.65], [3891.47, 195.4]], "z": [0.1, 8.0], "color": "cal", "techo": "chapa", "nota": "sus tejados llegan a 12 m"}])

f = {
 "id": "salinas", "nombre": "Las montañas de sal", "tipo": "paisaje", "zona": "lejos", "orden": 1, "seguro": 0.85,
 "sitio": [4015.0, 60.0], "sitio_nota": "la lista las ponia junto al molino (2746,192) y no es: estan 1,3 km al este, en la salinera, visto en la foto aerea",
 "fincas": ["SL3703000XG98H", "SL3701900XG98H", "SL3702600XG98H", "SL3702500XG98H"], "sustituye": True,
 "inconfundible": "Montañas de sal muy blancas y alargadas, de unos 8 metros, con el lomo a surcos como una fila de tiendas de campaña, junto a naves blancas; y delante, hasta la carretera, balsas de agua rosa.",
 "colores": {"sal": "#f4efe6", "sal_vieja": "#d9cfc1", "sal_rosa": "#e6d3cb", "agua_rosa": "#c98f86", "agua_rosa_clara": "#d3a79b", "agua_parda": "#b98d7c", "cal": "#f0ece4", "crema": "#dcd2bd", "uralita": "#bdb09d", "uralita_parda": "#7d6a5b",
             "chapa": "#b9bdbd", "suelo_sal": "#d1cac2", "piedra_mota": "#9c6a50", "tierra": "#b9a688", "madera": "#9b9384", "hierro": "#5a4c44"},
 "volumenes": SAL + NAVES + FABRICA,
 "caras": [
  {"nombre": "almacen grande por el norte", "linea": [[4158.77, 148.05], [4103.81, 172.85]], "z0": 0.6, "piezas":
   [{"que": "hueco", "tipo": "ventana", "x": [round(3 + i * 3.3, 1), round(4.2 + i * 3.3, 1)], "d": 0.05, "z": [3.4, 4.1], "color": "#4d5358"} for i in range(17)]},
  {"nombre": "nave larga por el este", "linea": [[4002.18, 298.06], [3983.02, 347.48]], "z0": 0.2, "piezas":
   [{"que": "hueco", "tipo": "ventana", "x": [round(3 + i * 4.6, 1), round(3.9 + i * 4.6, 1)], "d": 0.05, "z": [3.6, 4.3], "color": "#4d5358"} for i in range(11)]}],
 "sueltos": [
  {"que": "cinta de la sal", "de": [3937.0, 152.0, 7.0], "a": [3952.0, 138.0, 1.5], "grueso": 0.9, "color": "hierro", "nota": "cinta transportadora de hierro oxidado, inclinada: por ahi cae la sal"},
  {"que": "cinta de la sal", "de": [4042.0, 95.0, 6.0], "a": [4055.0, 104.0, 7.5], "grueso": 0.9, "color": "hierro"},
  {"que": "silos", "sitio": [4070.0, 88.0], "z": [0.6, 11.0], "ancho": 5, "largo": 5, "rumbo": 24, "color": "chapa", "nota": "tubos y depositos de chapa que asoman por encima del almacen grande, en un patio abierto"},
  {"que": "barandilla de madera", "linea": [[3953.0, 697.0], [3998.0, 643.0], [4035.0, 596.0], [4062.0, 565.0], [4100.0, 531.0], [4150.0, 516.0]], "alto": 0.95, "color": "madera", "nota": "postes redondos de madera gris, cada 2 m, con un solo tronco por arriba. Va entre la carretera y la senda de tierra"},
  {"que": "torre electrica", "sitio": [4080.0, 456.0], "alto": 15, "ancho": 0.7, "largo": 0.7, "color": "chapa", "nota": "de celosia, estrecha, con cruceta en V de 4 m arriba y tres cables; esta sobre la mota, entre las dos balsas de la carretera. Hay mas, en fila hacia la fabrica"}],
 "plantas": [
  {"que": "palmera datilera", "sitio": s, "alto": h} for s, h in (([3905.0, 352.0], 8), ([3912.0, 350.0], 9), ([3921.0, 354.0], 7), ([3930.0, 356.0], 9), ([3938.0, 360.0], 8), ([4004.0, 236.0], 7))] + [
  {"que": "mata de saladar", "sitio": s, "alto": 1.0, "nota": "oscura y seca, entre la senda y el agua"} for s in ([4030.0, 592.0], [4021.0, 603.0], [4048.0, 571.0], [4070.0, 546.0], [4084.0, 536.0])],
 "suelo": [
  {"que": "balsa rosa", "poligono": [[3788.5, 700.0], [3887.0, 442.6], [4143.9, 476.5], [4106.0, 516.0], [4040.0, 578.0], [3990.0, 642.0], [3945.0, 700.0]], "color": "agua_rosa", "nota": "la que se ve desde la carretera; llega hasta 6 m de la senda. De lejos refleja el cielo y se ve lila"},
  {"que": "balsa rosa", "poligono": [[3963.5, 440.4], [4153.0, 465.7], [4120.2, 191.0], [4041.6, 215.3]], "color": "agua_rosa_clara"},
  {"que": "balsa rosa", "poligono": [[3729.0, 552.0], [3807.0, 573.5], [3893.5, 350.0], [3816.5, 317.7]], "color": "agua_rosa"},
  {"que": "balsa rosa", "poligono": [[3652.0, 645.0], [3678.0, 641.0], [3742.0, 459.0], [3650.0, 405.0]], "color": "agua_rosa"},
  {"que": "balsa rosa", "poligono": [[3652.0, 396.0], [3745.4, 441.5], [3815.4, 255.7], [3640.0, 186.0]], "color": "agua_rosa"},
  {"que": "balsa parda", "poligono": [[3917.5, 11.3], [3985.5, -13.2], [3940.2, -155.4], [3829.0, -102.1]], "color": "agua_parda"},
  {"que": "balsa rosa", "poligono": [[3989.0, -17.0], [4052.4, -40.9], [4019.5, -170.0], [3943.6, -170.0]], "color": "agua_rosa"},
  {"que": "balsa rosa", "poligono": [[4061.5, -46.6], [4103.4, -60.2], [4099.4, -170.0], [4027.5, -170.0]], "color": "agua_rosa"},
  {"que": "balsa rosa", "poligono": [[3832.5, 128.0], [3866.5, 142.8], [3909.6, 19.2], [3820.0, -94.0], [3790.0, -60.0]], "color": "agua_rosa_clara"},
  {"que": "explanada de sal", "poligono": [[3941.0, 153.0], [3990.0, 182.0], [4060.0, 168.0], [4080.0, 100.0], [4110.0, 28.0], [4200.0, 50.0], [4180.0, -60.0], [4120.0, -60.0], [4054.0, -36.0], [3918.0, 14.0], [3880.0, 140.0]], "color": "suelo_sal", "nota": "tierra gris con costra blanca y rodadas"},
  {"que": "motas", "nota": "entre balsa y balsa hay un muro bajo de piedra seca rojiza (piedra_mota), de 60 cm de alto y 1,5 a 3 m de ancho, con costra de sal blanca en la orilla"},
  {"que": "senda", "linea": [[3950.0, 696.0], [3996.0, 641.0], [4033.0, 594.0], [4060.0, 563.0], [4099.0, 529.0], [4150.0, 514.0]], "ancho": 2.6, "color": "tierra", "nota": "tierra compactada, con bordillo gris hacia las matas"}],
 "carteles": [],
 "vistas": [
  {"desde": [4042.7, 591.6], "rumbo": 183, "cabeceo": -2, "campo": 75, "ojo": 2.35, "se_ve": "la carretera de las salinas: barandilla de madera, senda, matas y la balsa rosa; al fondo, el almacen grande a la izquierda, la sal en medio y la fabrica blanca a la derecha"},
  {"desde": [4152.4, 520.2], "rumbo": 197, "cabeceo": -2, "campo": 75, "ojo": 2.35, "se_ve": "los montones blancos asoman a los dos lados del almacen grande"},
  {"desde": [3900.0, -70.0], "rumbo": 48, "cabeceo": -1, "campo": 75, "ojo": 2.35, "se_ve": "la balsa rosa delante y la montaña grande detras. No se pasa en coche: es para revisar la forma"}],
 "fotos": [
  {"ruta": "miradas/bajado/commons/fotos/Salinas san pedro pinatar.jpg", "de": "Wikimedia Commons, CC BY-SA 2.5 es, 2006", "sirve_para": "la forma de los lomos, de cerca. Esta en blanco y negro: la sal es blanca"},
  {"ruta": "miradas/bajado/commons/fotos/Salt pond at San Pedro del Pinatar, Spain - 20070406.jpg", "de": "Wikimedia Commons, dominio publico, 2007", "sirve_para": "el lado cortado a plomo y el suelo de alrededor"},
  {"ruta": "miradas/bajado/commons/fotos/Salinas y Arenales de San Pedro del Pinatar.jpg", "de": "Wikimedia Commons, CC BY-SA 4.0, 2013", "sirve_para": "el color rosa del agua: rosa teja cerca, lila lejos"},
  {"ruta": "miradas/bajado/commons/fotos/Instalaciones de Salinera Española.jpg", "de": "Wikimedia Commons, CC BY-SA 4.0, 2018", "sirve_para": "la fabrica y un monton, al atardecer"},
  {"ruta": "miradas/bajado/commons/fotos/Saltutvinning ved marmenor eller mar menor i spania - making salt from seawater in spain.jpg", "de": "Wikimedia Commons, CC BY-SA 4.0, 2016", "sirve_para": "el muro de piedra seca rojiza de las balsas, y la sal al fondo"},
  {"ruta": "miradas/bajado/commons/fotos/Salinas de San Pedro del Pinatar (2).jpg", "de": "Wikimedia Commons, CC BY-SA 4.0, 2020", "sirve_para": "la barandilla de madera y la costra de sal junto a la carretera"}],
 "sin_dato": ["los montones cambian cada temporada: la forma es la de la foto aerea; la altura, la de la vista de calle (8,3 m) y el laser de 2009 (7 m)", "las cintas transportadoras, solo a grandes rasgos"]
}
json.dump(f, open(_RAIZ + "/datos/sitios/salinas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
