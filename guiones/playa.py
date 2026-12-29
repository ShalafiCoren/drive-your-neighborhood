# -*- coding: utf-8 -*-
"""El paseo, la playa y los muelles, leídos a ojo en la foto de 2025 (ya en el marco del mapa) y con las cotas del láser -> datos\\calles\\playa.json.

suelos: zonas de suelo  {"que": arena | paseo | parque | caucho | hormigon | rocas | muelle, "zona": [[x, y]…], "color", y en los muelles "z" (cota de la tabla), "canto" y "pilotes"}
obras:  muretes y bordes  {"que": murete | muro_mar, "linea", "alto" sobre el suelo, "ancho", "color"}
casetas: lo techado que no está en el Catastro  {"poligono", "z", "alto", "color", "techo"}
cosas:  una a una  {"que": barca | sombrilla | sombrilla_paja | banco | mesa_picnic | arbusto…, "x", "y", …}
Uso: python -I playa.py [--pinta x0 y0 x1 y1 píxeles salida.jpg]"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union


def px(x0, y1, k, puntos):
    """Lo leído en una imagen: píxeles -> metros del mapa."""
    return [(x0 + u / k, y1 - v / k) for u, v in puntos]


# trozos del murete que separa el paseo de la arena, de suroeste a noreste; en los huecos hay rampas y pasos a la playa
PAREDES = [[(1141.5, -765), (1148, -761), (1153.3, -757), (1155.4, -752.5), (1155, -748.5), (1152.5, -745.5), (1148, -744.8)],
           [(1153, -741.5), (1157, -731), (1162, -725.5), (1170, -716), (1178, -707.5), (1186, -704)],
           [(1191, -695.2), (1197, -694), (1205.5, -687), (1215, -676.5), (1225.5, -667), (1239, -651), (1252, -638.5), (1254.6, -632), (1254.6, -625)],
           [(1270, -620), (1282.5, -609), (1296, -597.5), (1312, -589.5)], [(1318.5, -587), (1335, -581), (1352, -573), (1370, -565), (1385, -559.5), (1398, -555)], [(1402.5, -553.5), (1420, -548.8), (1440, -544), (1456, -538.7)],
           [(1461, -537.5), (1472, -534), (1487, -532)]]
# el borde entero: los muretes, los huecos y el corro de tierra de los juegos de madera
MURETE = [(1138.3, -806), (1138.3, -768), *PAREDES[0][:5], *PAREDES[1], (1188.5, -703.6), (1192, -698.5), *PAREDES[2][:-1], (1257, -634), (1262, -633.5), (1268, -630.5), (1272, -626), *PAREDES[3], *PAREDES[4], *PAREDES[5], *PAREDES[6], (1491, -535), (1497, -535), (1512, -530), (1524, -527.8)]
ROCAS = [px(1080, -590, 6, [(382, 1165), (400, 1172), (498, 1290), (505, 1320), (484, 1330), (410, 1245), (385, 1200)]),
         px(1290, -440, 5.556, [(1195, 540), (1215, 535), (1322, 690), (1345, 715), (1325, 720), (1205, 580)]),
         px(865, -1165, 15, [(150, 725), (215, 705), (330, 730), (400, 770), (438, 792), (415, 818), (290, 822), (165, 790)])]
# el paseo junto al agua: del final del parque al sur (la verja del club) a la playa. Por fuera, un bordillo blanco sobre el muro
ANCHO_PASEO = 3.5
PASEO_SUR, PASEO_NORTE = (938, -989.5), (1138.3, -768)
CAUCHO = [[(977.1, -905.2), (978, -895.9), (987.7, -886.5), (993.3, -885.6), (995.6, -889.3), (994.3, -894), (985.9, -903.3), (980.3, -906.1)],
          [(1122.5, -772.2), (1126.5, -773.8), (1126.5, -789.2), (1120.9, -789.6), (1120.5, -785.2), (1117.3, -785.4), (1117.5, -779.6), (1119.2, -778.5), (1119.2, -775.4)]]
RAMPA = [(1127.7, -759.8), (1135.4, -761.9), (1141, -763.6), (1140.4, -769.8), (1134.2, -768.5), (1126.5, -765.4)]
PARQUE = [(921, -971), (929, -978.5), (934, -987), (938, -989.5), (1000, -899), (1037, -858), (1060, -842), (1127, -820), (1138, -806), (1138.3, -769), (1126.5, -765), (1127.5, -759), (1140, -745), (1118, -750), (1090, -770), (1050, -803), (1010, -843), (975, -888), (943, -935)]
# muelles de madera sobre pilotes
MUELLES = [dict(n="club del norte", zona=[(947.5, -1040.3), (968.3, -1049.3), (960.3, -1069.3), (939, -1062.3)], pasarelas=[([(911.8, -1038.7), (942.8, -1051.5)], 1.7), ([(959.5, -1069.4), (1001, -1087)], 2.0), ([(1003.2, -1082.4), (1001.2, -1088)], 2.6)]),
           dict(n="escuela de vela", zona=[(1138.0, -835.4), (1140.6, -836.2), (1147.5, -844.5), (1156, -838.2), (1167.2, -851.5), (1170.8, -848.5), (1173.6, -852), (1167, -857.2), (1152.5, -869.8), (1146.5, -863.2), (1143, -866.3), (1128.7, -848), (1138.2, -840)], pasarelas=[([(1126.8, -820.2), (1138.5, -835.4)], 2.1)]),
           dict(n="club del sur", zona=[(937.1, -1191.3), (956.8, -1203.7), (940.8, -1229.4), (920.9, -1217.5), (923.5, -1212), (930.8, -1205.5)], pasarelas=[([(876, -1177.6), (905, -1192.6)], 1.6), ([(905, -1193), (931, -1206.4)], 2.6), ([(916.5, -1194.5), (921.5, -1197)], 6.4)])]
CASETAS = [dict(poligono=[(1138.1, -837.3), (1141.5, -837.5), (1149.9, -848), (1140, -855.6), (1137.2, -852), (1133.9, -854.4), (1128.8, -848.1), (1138.1, -840)], alto=3.2, que="toldo grande", techo="#dcdbd5", color=None, sobre="muelle"),
           dict(poligono=[(906.9, -1188.2), (914.9, -1192.3), (911.5, -1199.6), (903.6, -1195.4)], alto=2.9, que="caseta de tejado rojo", techo="#b0605c", color="#efe9df", sobre="muelle", aguas=2),
           dict(poligono=[(927.7, -1196.8), (935, -1201), (932.8, -1204.3), (926, -1200.5)], alto=2.6, que="caseta de tejado rojo", techo="#a85a5a", color="#efe9df", sobre="muelle", aguas=2),
           dict(poligono=[(924.5, -1203), (931, -1207), (928.5, -1211.5), (922.3, -1208.5)], alto=2.6, que="caseta de tejado rojo", techo="#a85a5a", color="#efe9df", sobre="muelle", aguas=2),
           dict(poligono=[(1235.1, -643.6), (1239.8, -648.2), (1229.8, -658.8), (1224.7, -654.1)], alto=3.4, que="carpa blanca", techo="#dfddd6", color=None),
           dict(poligono=[(1215.5, -664.5), (1222, -658), (1229.5, -662.5), (1220.5, -669.5)], alto=3.0, que="chiringuito", techo="#d8d3c9", color="#e9e4da"),
           dict(poligono=[(1246.4, -651.2), (1250.8, -654), (1246.8, -658), (1242.2, -654.8)], alto=2.9, que="caseta azul", techo="#4c9fd0", color="#6db4dd"),
           dict(poligono=[(1254.6, -622), (1257.6, -621.8), (1258.4, -628), (1255.6, -628.4)], alto=2.8, que="caseta blanca", techo="#dfded9", color="#e6e3dc"),
           dict(poligono=[(1287.4, -639.2), (1294, -632.6), (1297.6, -636), (1291.2, -642.6)], alto=2.7, que="aseos de la playa", techo="#cbbfae", color="#d8cbb8")]
PAJA = [(1226.8, -672.3), (1224.6, -674.6), (1231, -675.6), (1225.2, -677.6), (1222.2, -677.4), (1228.2, -677.9), (1219.9, -679.8), (1222.6, -680.4), (1226, -680.8), (1217.8, -682.5), (1220.2, -682.6), (1222.9, -683), (1215.2, -684.7), (1218, -685.2), (1221.1, -685.8), (1218.7, -688.2)]
PAJA_MUELLE = [(939, -1199.8), (935.8, -1204.4), (946, -1203.9), (943, -1208.8), (932.6, -1210.2), (939.6, -1214.4), (924.4, -1215.8), (929, -1215.2), (931.4, -1219.7), (936.4, -1219.8), (938.2, -1223.8)]
TOLDOS_MUELLE = [(952, -1207.3), (928, -1218.3)]
# cuadradas, del tamaño de una mesa con dos bancos; y bancos sueltos del parque y del paseo: x, y, rumbo de la espalda al frente
MESAS = [(951.5, -937.5), (948.3, -942.2), (953, -944.6), (957, -941.5), (946.5, -946), (950.6, -947.2)]
BANCOS = [(964.7, -939, 125), (966.8, -936.5, 125), (956.5, -951, 125), (953.8, -955, 125), (946.5, -967, 125), (1109.6, -776.6, 0), (1114.6, -774.2, 330), (1103.5, -783.2, 90), (1094, -791.6, 330), (1076.8, -805.7, 330), (1085, -790.8, 330), (1134.6, -779.5, 90), (1128.6, -771.5, 90), (1127.8, -784, 60),
          (1119.6, -791.5, 40), (1129.6, -805, 60), (1097.4, -808, 300), (1107.8, -803.5, 0), (1081.8, -826.7, 20), (1070.8, -825.7, 20)]
# setos bajos y recortados de los arriates: x, y, ancho
ARBUSTOS = [(1286, -595.8, 3.4), (1296, -590.2, 4.0), (1303.8, -586.2, 4.0), (1326, -576.8, 2.8), (1329.7, -575, 3.4), (1333.2, -573.6, 2.0), (1347.5, -567.8, 2.2), (1352, -566.3, 3.0), (1361.8, -561.8, 2.6), (1364, -561.2, 2.4), (1381.4, -554, 3.2), (1385, -552.5, 2.8), (1387.6, -551.6, 2.8),
            (1391.4, -550.6, 2.8), (1394, -549.8, 2.6), (1406.6, -546.5, 3.0), (1415.8, -544, 2.0), (1418.6, -543.3, 1.8), (1421.2, -542.5, 2.0), (1423.8, -541.8, 1.8), (1426.6, -541, 1.8), (1430.4, -540.2, 2.2), (1432.6, -539.8, 1.6), (1435.6, -538.9, 1.6), (1438.6, -538.2, 1.8), (1138.2, -772.4, 3.4)]
# el parque de antes de la playa: pie del árbol, especie, alto y copa. El láser es de 2017 y casi todos son posteriores
ARBOLES_PARQUE = [(941.3, -963.0, "datilera", 12, 6), (937.4, -960.6, "datilera", 12, 6), (933.5, -965.0, "datilera", 5, 4.4), (934.4, -974.5, "datilera", 9, 5.5), (952.4, -929.4, "datilera", 12, 7), (956.7, -931.6, "datilera", 10, 6), (964.7, -929.6, "datilera", 10, 6),
          (969.3, -914.6, "datilera", 11, 6.5), (960.4, -926.0, "datilera", 11, 6), (964.4, -924.5, "datilera", 11, 6), (970.0, -925.5, "datilera", 10, 6), (967.5, -920.0, "datilera", 10, 6), (976.3, -911.3, "datilera", 11, 5), (999.8, -865.0, "datilera", 9, 5),
          (991.7, -874.8, "datilera", 11, 5), (998.8, -883.5, "datilera", 6, 4.4), (1012.3, -863.5, "datilera", 3, 3.2), (992.0, -897.5, "ficus", 4, 5),
          (1072.5, -798.0, "pimentero", 5, 4.2), (1083.5, -797.3, "pimentero", 6, 5.6), (1092.5, -808.5, "pimentero", 7, 7), (1094.0, -817.8, "pimentero", 4.5, 4.2), (1103.0, -819.3, "pimentero", 4.5, 4.6), (1071.5, -820.8, "pimentero", 4.5, 4.4), (1121.8, -816.8, "pimentero", 4, 3.6),
          (1120.0, -803.0, "pimentero", 5, 5), (1125.5, -766.0, "pimentero", 6, 6), (1058.5, -827.3, "pimentero", 5.5, 5.2), (1062.0, -832.8, "pimentero", 4.5, 5), (1052.5, -839.5, "pimentero", 6, 5.6), (1031.5, -844.0, "pimentero", 5, 5.2), (1083.0, -819.3, "pimentero", 7, 10),
          (1004.5, -875.5, "pimentero", 2.5, 2.2), (1011.8, -872.3, "seto_hoja", 1.6, 2.0), (1010.0, -878.6, "seto_hoja", .8, 1.0)]
# las palmeras del paseo, en fila junto al murete: x, y de la copa en la foto, ancho de la copa y alto
PALMERAS = [(1158.7, -729.5, 4.6, 6), (1165.3, -719, 3.6, 5), (1168.3, -713.7, 4.4, 5.5), (1178.3, -700, 4.8, 6), (1189.5, -688, 5.4, 6.5), (1198.6, -678.6, 5., 6.2), (1202.2, -673.8, 4.8, 6), (1207.2, -669.5, 5.2, 6.4), (1211.3, -665.5, 4.8, 6), (1185.6, -689.8, 2., 2.4),
            (1249, -627, 5., 6), (1258.8, -620, 4.8, 6), (1263.5, -615.2, 2.6, 3), (1268, -612.7, 3., 3.2), (1273, -609.2, 2.4, 3), (1278.8, -606.5, 4., 4.6), (1289.3, -599.7, 2.6, 3), (1294.3, -596.8, 2.6, 3), (1300.2, -595.7, 4.6, 6.4), (1315.9, -587.9, 4.6, 6.2), (1328.2, -583.2, 5.4, 6.6),
            (1333.2, -580, 5.4, 6.4), (1338.7, -577.6, 4.4, 5.6), (1344.9, -575.3, 5., 6), (1350.4, -572.9, 4.6, 5.6), (1355.9, -570.6, 4.6, 5.6), (1361.6, -568.9, 5.4, 6.4), (1372.4, -563.3, 3.6, 4.6), (1378, -561.3, 3.2, 4.2),
            (1290.5, -584.5, 5.8, 7.5), (1296, -581, 5.8, 7), (1269.5, -593, 5.8, 7.5), (1388.6, -543.2, 5.8, 7)]
# las de la escuela de vela, sobre la tabla: x, y, hacia dónde mira la proa
BARCAS_EN_TIERRA = [(1151.9, -847.5, 160), (1156.4, -841.5, 120), (1155.7, -843.2, 130), (1154.4, -845.2, 150), (1156.6, -845.6, 160), (1149.6, -849.8, 150), (1155.8, -848.6, 110), (1158.4, -847.6, 140), (1160.2, -849, 130), (1161.4, -850.6, 60), (1162.8, -851, 50), (1155.2, -851.4, 140), (1146.3, -853, 145), (1149.2, -854.2, 150), (1151.2, -853.8, 150), (1157.6, -853.6, 60),
                    (1145.4, -856.4, 140), (1148.6, -856.6, 120), (1152.4, -857, 60), (1141.9, -859, 160), (1151.6, -867.4, 145), (1153.2, -865.2, 145), (1155.2, -863.6, 145), (1156.6, -862.2, 145), (1158.4, -861, 145), (1160.2, -859.6, 145), (1162, -858, 145), (1163.8, -856.6, 145), (1165.4, -855.4, 145)]


def rumbo(a, b):
    return round(math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360, 1)


def tira(l, w):
    return LineString(l).buffer(w / 2, cap_style="flat", join_style="mitre")


if __name__ == "__main__":
    M = c.lee_json(os.path.join(c.DATOS, "mar.json"))
    mar = Polygon(M["poligonos"][0][0], M["poligonos"][0][1:]).buffer(0)
    orilla = LineString(M["orilla"][0])
    r2 = lambda l: [[round(float(x), 2), round(float(y), 2)] for x, y in l]
    uno = lambda g: max(getattr(g, "geoms", [g]), key=lambda q: q.area)
    # --- la arena: entre el murete y el agua, y la playa del sur
    norte = uno(Polygon([*MURETE, (1530, -560), (1500, -640), (1300, -760), (1190, -830), (1140, -835), (1138.3, -806)]).buffer(0).difference(mar))
    sur = uno(Polygon([(861, -1200), (870, -1196), (873.5, -1180), (890, -1180), (930, -1215), (930, -1300), (838, -1300), (838.5, -1250), (840, -1238), (842.5, -1226), (843, -1215), (848, -1211), (857, -1211), (861, -1203)]).buffer(0).difference(mar))
    # --- el paseo junto al agua
    a, b = orilla.project(Point(PASEO_SUR)), orilla.project(Point(1127, -820.5))
    borde = shapely.ops.substring(orilla, a, b)
    if Point(borde.coords[0]).distance(Point(PASEO_SUR)) > 5:
        borde = borde.reverse()
    borde = LineString([*borde.coords, (1131.2, -817.6), (1135, -813.2), (1137.3, -808), (1138.1, -802), (1138.3, -790), PASEO_NORTE]).simplify(.15)
    P_ = Polygon(PARQUE).buffer(0)
    paseo = max((uno(borde.buffer(h * ANCHO_PASEO, single_sided=True)) for h in (1, -1)), key=lambda g: g.intersection(P_).area)      # el lado de tierra
    parque = uno(Polygon(PARQUE).buffer(0).difference(paseo).difference(unary_union([Polygon(q) for q in CAUCHO])))
    # --- el paseo de la playa: de la acera de la carretera al murete. Se recorta con lo que ya es calzada o acera
    ancha = uno(Polygon([*MURETE[1:], (1524, -515), (1480, -522), (1395, -545), (1300, -582), (1225, -628), (1180, -676), (1150, -712), (1118, -746), (1126, -764)]).buffer(0))
    pisa = []
    for i in range(3, 7):
        for j in range(-5, -1):
            for capa in ("calzadas", "aceras"):
                f = os.path.join(c.DATOS, capa, c.nombre(i, j) + ".json")
                if os.path.exists(f):
                    pisa += [Polygon(p["poligono"][0], p["poligono"][1:]).buffer(.01) for p in c.lee_json(f)]
    pisa = unary_union(pisa) if pisa else Polygon()
    rosa = ancha.difference(pisa).difference(Polygon(RAMPA))
    rosa = unary_union([g for g in getattr(rosa, "geoms", [rosa]) if g.area > 3])
    parque = parque.difference(pisa).difference(Polygon(RAMPA)).difference(rosa)
    parque = unary_union([g for g in getattr(parque, "geoms", [parque]) if g.area > 3])
    # --- cotas: las del láser de 2017
    import glob
    import laspy
    P = []
    for f in glob.glob(os.path.join(c.BAJADO, "lidar", "listo", "nube_2016_69[34]_418[67].laz")):
        l = laspy.read(f)
        q = np.isin(np.asarray(l.classification), (2, 3, 9))
        P.append(np.c_[l.x - c.E0, l.y - c.N0, l.z][q])
    P = np.vstack(P)
    nivel = M["nivel"]
    from scipy.ndimage import gaussian_filter1d
    S = np.arange(0, borde.length + 1, 4.)
    en = P[shapely.contains_xy(paseo.buffer(1), P[:, 0], P[:, 1]) & (P[:, 2] > nivel + .8)]
    s_ = borde.project(shapely.points(en[:, :2]))
    zp = np.array([np.median(en[np.abs(s_ - v) < 9, 2]) if (np.abs(s_ - v) < 9).sum() > 4 else np.nan for v in S])
    zp = np.interp(S, S[~np.isnan(zp)], zp[~np.isnan(zp)])
    zp = gaussian_filter1d(zp, 2.5)
    cota = lambda x, y: float(np.interp(borde.project(Point(x, y)), S, zp))
    from tiras import Foto
    foto = Foto()

    def color(g, q=50):
        g = g.buffer(-.4) if not g.buffer(-.4).is_empty else g
        x0, y0, x1, y1 = g.bounds
        X, Y = np.meshgrid(np.arange(x0, x1, .3), np.arange(y0, y1, .3))
        m = shapely.contains_xy(g, X, Y)
        return "#%02x%02x%02x" % tuple(int(v) for v in np.percentile(foto.color(X, Y)[m], q, axis=0)[::-1])

    suelos, obras, casetas, cosas = [], [], [], []

    def zona(que, g, **k):
        for h in getattr(g, "geoms", [g]):
            if h.geom_type == "Polygon" and h.area > .5:
                h = shapely.orient_polygons(h.simplify(.04))
                d = {"que": que, "zona": r2(h.exterior.coords[:-1]), **k}
                if h.interiors:
                    d["huecos"] = [r2(q.coords[:-1]) for q in h.interiors]
                suelos.append(d)

    rocas = [Polygon(q).buffer(0) for q in ROCAS]
    duro = unary_union(rocas)
    for g in (norte, sur):
        g = g.difference(duro)
        zona("arena", g, color=color(g), color_mojada=color(g.intersection(orilla.buffer(2.5)), 40), nota="arena gris claro, de grano fino; 4 m junto al agua, más oscura por mojada")
    zona("arena_sumergida", uno(orilla.buffer(26).intersection(mar).difference(borde.buffer(26, cap_style="flat")).difference(Polygon([(850, -1190), (1000, -1190), (1140, -835), (1140, -790), (900, -900)]))), color="#5f7466", nota="el fondo claro que se ve bajo el agua hasta unos 25 m; más allá, algas casi negras (#26343a)")
    g = paseo.difference(pisa)
    zona("paseo", paseo, color=color(paseo), material="hormigon", nota="junto al agua, a %.1f m sobre ella; losa maciza: su cara de fuera es el muro que baja al mar" % (np.median(zp) - nivel))
    p = suelos[-1]
    p["z"], p["canto"], p["macizo"] = [round(cota(*q), 2) for q in p["zona"]], round(float(np.median(zp) - nivel) + 1.2, 1), True
    zona("paseo", rosa, color=color(rosa), material="baldosa", nota="paseo de la playa: baldosa rosada, a la altura de la acera")
    zona("parque", parque, color=color(parque, 60), material="tierra", nota="tierra clara apisonada, con pinos, palmeras, mesas y bancos")
    for q in CAUCHO:
        zona("caucho", Polygon(q), color=color(Polygon(q)), nota="suelo de juegos infantiles, con un bordillo claro de 30 cm")
    zona("hormigon", Polygon(RAMPA), color=color(Polygon(RAMPA)), nota="rampa por la que bajan los coches de servicio a la arena")
    for g in rocas:
        e = P[shapely.contains_xy(g, P[:, 0], P[:, 1])]
        zona("rocas", g, color=color(g), alto=round(float(np.percentile(e[:, 2], 85) - nivel), 1) if len(e) > 3 else 1.0, nota="espigón de piedras sueltas de medio metro a uno")
    for m in MUELLES:
        g = Polygon(m["zona"]).buffer(0)
        e = P[shapely.contains_xy(g.buffer(-.6), P[:, 0], P[:, 1])]
        e = e[(e[:, 2] > nivel + .4) & (e[:, 2] < nivel + 1.6)]
        z = round(float(np.median(e[:, 2])), 2)
        x0, y0, x1, y1 = g.minimum_rotated_rectangle.bounds
        w = np.array(g.minimum_rotated_rectangle.exterior.coords)[:3]
        u, v = w[1] - w[0], w[2] - w[1]
        nu, nv = [max(2, int(round(np.hypot(*q) / 4.))) for q in (u, v)]
        pil = [tuple(w[0] + u * (i / nu) + v * (j / nv)) for i in range(nu + 1) for j in range(nv + 1)]
        pil = [q for q in pil if g.buffer(.3).contains(Point(q))]
        zona("muelle", g, z=z, canto=.35, material="madera", color=color(g), pilotes=r2(pil), nota="tablas sobre pilotes: " + m["n"])
        for l, w in m["pasarelas"]:
            l_ = LineString(l)
            n = max(1, int(l_.length / 4))
            d = {"que": "pasarela", "zona": r2(shapely.orient_polygons(tira(l, w)).exterior.coords[:-1]), "linea": r2(l), "ancho": w, "canto": .25, "material": "madera", "color": color(tira(l, w)), "pilotes": r2([l_.interpolate(k / n, normalized=True).coords[0] for k in range(n + 1)])}
            h = [cota(*l[0]) if Point(l[0]).distance(borde) < 4 else 1.98 if Point(l[0]).distance(orilla) < 5 else z, z]         # del muro baja a la tabla en los primeros metros
            d["z"] = [round(h[0], 2), round(h[1], 2)]
            if h[0] > z + .2:
                d["nota"] = "baja del muro a la tabla en los primeros 5 m"
                d["bajada"] = 5.0
            suelos.append(d)
    # --- muros y muretes
    todo_muro = shapely.ops.substring(orilla, *sorted((orilla.project(Point(871, -1192)), orilla.project(Point(PASEO_SUR)))))
    obras.append({"que": "muro_mar", "linea": r2(todo_muro.simplify(.1).coords), "arriba": 2.1, "abajo": round(nivel - .8, 2), "ancho": .4, "color": "#d6cdbd", "nota": "muro de las terrazas que dan al agua, al sur del paseo; a su lado de tierra el suelo va a esa altura"})
    obras.append({"que": "bordillo_mar", "linea": r2(borde.coords), "alto": .12, "ancho": .45, "color": "#e6dfd0", "nota": "remate claro del muro, por fuera del paseo"})
    for l in PAREDES:
        obras.append({"que": "murete", "linea": r2(l), "alto": .45, "ancho": .35, "color": "#cfc6b6", "nota": "asiento corrido entre el paseo y la arena; del lado de la arena baja unos 70 cm"})
    for q in CASETAS:
        d = {k: v for k, v in q.items() if v is not None}
        d["poligono"] = r2(shapely.orient_polygons(Polygon(q["poligono"])).exterior.coords[:-1])
        casetas.append(d)
    # --- cosas
    fuera = unary_union([Polygon(m["zona"]).buffer(1.2) for m in MUELLES] + [tira(l, w + 1.) for m in MUELLES for l, w in m["pasarelas"]])
    for q in c.lee_json(os.path.join(c.BAJADO, "limpio", "playa_vista.json"))["barcas"]:
        g = Point(q["x"], q["y"])
        if q["largo"] < 11 and (not fuera.contains(g) or q["largo"] > 3.4 and g.distance(Polygon(MUELLES[1]["zona"])) > 0) and not any(g.distance(Polygon(d["poligono"])) < 1 for d in CASETAS) and g.distance(duro) > 1.5:
            cosas.append({"que": "barca", **{k: q[k] for k in ("x", "y", "rumbo", "largo", "ancho", "color")}, "tipo": "catamaran" if q["ancho"] > 3.4 else "bote" if q["largo"] < 4.4 else "lancha"})
    for x, y, r in BARCAS_EN_TIERRA:
        cosas.append({"que": "barca", "x": x, "y": y, "rumbo": r, "largo": 3.3 if y > -858 or x < 1148 else 2.4, "ancho": 1.4, "color": "#d8d8d2", "tipo": "vela ligera", "sobre": "muelle"})
    for x, y in PAJA:
        cosas.append({"que": "sombrilla_paja", "x": round(x + .5, 2), "y": round(y - .25, 2), "alto": 2.3, "ancho": 2.0, "color": "#5d5248"})
    for x, y in PAJA_MUELLE:
        cosas.append({"que": "sombrilla_paja", "x": x, "y": y, "alto": 2.3, "ancho": 1.9, "color": "#5d5248", "sobre": "muelle"})
    for x, y in TOLDOS_MUELLE:
        cosas.append({"que": "toldo", "x": x, "y": y, "rumbo": 58.0, "alto": 2.5, "ancho": 3.4, "color": "#e4e3de", "sobre": "muelle"})
    for q in c.lee_json(os.path.join(c.BAJADO, "limpio", "sombrillas.json")) + [dict(x=1168., y=-780., ancho=2.3, color="#d5d3cc"), dict(x=1420.2, y=-564.8, ancho=2.1, color="#c07a70"), dict(x=1422.4, y=-563.3, ancho=2.1, color="#c4857b")]:
        cosas.append({"que": "sombrilla", "x": q["x"], "y": q["y"], "alto": 2.0, "ancho": q["ancho"], "color": q["color"]})
    for x, y in MESAS:
        cosas.append({"que": "mesa_picnic", "x": x, "y": y, "rumbo": 35.0})
    for x, y, r in BANCOS:
        cosas.append({"que": "banco", "x": x, "y": y, "rumbo": r})
    from especies import al_pie
    arboles = [{"especie": "seto_hoja", "x": x, "y": y, "alto": round(min(1.6, .3 * d + .4), 1), "copa": d, "nota": "seto bajo de un arriate"} for x, y, d in ARBUSTOS]
    arboles.append({"especie": "ficus", "x": 1186.0, "y": -693.6, "alto": 4.2, "copa": 7.0, "copa_desde": .6, "nota": "mata grande y cerrada, hasta el suelo"})
    for x, y, d, h in PALMERAS:
        p = al_pie(x, y, h)
        arboles.append({"especie": "datilera", "x": round(p[0], 2), "y": round(p[1], 2), "alto": h, "copa": d})
    for x, y, e, h, d in ARBOLES_PARQUE:                           # leídos por su pie (donde nace la sombra), sin pasar por al_pie
        arboles.append(dict({"especie": e, "x": x, "y": y, "alto": h, "copa": d}, **({"nota": "taray: se parece a un pimentero pequeño"} if e == "pimentero" else {})))
    cosas.append({"que": "juego_infantil", "x": 986.5, "y": -895.5, "rumbo": 40.0, "ancho": 6.0}), cosas.append({"que": "juego_infantil", "x": 1123.4, "y": -781.0, "rumbo": 0.0, "ancho": 5.0}), cosas.append({"que": "juego_madera", "x": 1268.5, "y": -625.5, "rumbo": 40.0, "ancho": 11.0, "nota": "cabañas y puentes de troncos"})
    from collections import Counter
    sale = {"calle": "Paseo y playa", "de": "foto aérea de 2025 (a ojo y midiendo) y láser de 2017 para las cotas", "por": "barrio-datos", "seguro": .85, "nivel_del_agua": nivel,
            "nota": "Las zonas de tierra van a la altura del terreno; las que traen z son losas con esa cota (z suelta, o una por punto). Las barcas flotan en el nivel del agua.", "suelos": suelos, "obras": obras, "casetas": casetas, "cosas": cosas, "arboles": arboles}
    c.guarda_json(os.path.join(c.DATOS, "calles", "playa.json"), sale, separators=(",", ":"))
    print("suelos", Counter(q["que"] for q in suelos), "| obras", len(obras), "| casetas", len(casetas), "| cosas", Counter(q["que"] for q in cosas), "| plantas", len(arboles))
    print("paseo a %s m; muelles a %s" % (np.percentile(zp, [0, 50, 100]).round(2), [q["z"] for q in suelos if q["que"] == "muelle"]), "| colores", {q["que"] + str(i): q["color"] for i, q in enumerate(suelos)})
    if "--pinta" in sys.argv:
        import cv2
        from tiras import Foto
        i = sys.argv.index("--pinta")
        x0, y0, x1, y1, W = [float(v) for v in sys.argv[i + 1:i + 6]]
        k = W / (x1 - x0)
        X, Y = np.meshgrid(np.arange(x0, x1, 1 / k), np.arange(y1, y0, -1 / k))
        im = Foto().color(X, Y)
        q = lambda l: np.round((np.array(l) - (x0, y1)) * (k, -k)).astype(int)
        pol = lambda g, col: [cv2.polylines(im, [q(h.exterior.coords)] + [q(r.coords) for r in h.interiors], True, col, 1) for h in getattr(g, "geoms", [g])]
        pol(norte, (0, 0, 255)), pol(sur, (0, 0, 255)), pol(paseo, (255, 0, 255)), pol(parque, (0, 160, 0))
        for g in ROCAS:
            pol(Polygon(g), (0, 255, 255))
        for g in (*CAUCHO, RAMPA):
            pol(Polygon(g), (255, 255, 0))
        for m in MUELLES:
            pol(Polygon(m["zona"]), (0, 200, 255))
            for l, w in m["pasarelas"]:
                pol(tira(l, w), (0, 200, 255))
        for g in CASETAS:
            pol(Polygon(g["poligono"]), (255, 80, 0))
        for l in PAREDES:
            cv2.polylines(im, [q(l)], False, (255, 0, 0), 2)
        for l, col, r in ((PAJA, (0, 0, 255), 1.1), (PAJA_MUELLE, (0, 0, 255), 1.1), (MESAS, (255, 255, 0), 1.), (BANCOS, (255, 0, 255), .8), (ARBUSTOS, (0, 255, 0), 1.2)):
            for h in l:
                cv2.circle(im, tuple(int(v) for v in q([h[:2]])[0]), int(r * k), col, 1)
        for x, y, d, h in PALMERAS:
            cv2.circle(im, tuple(int(v) for v in q([(x, y)])[0]), int(d / 2 * k), (0, 0, 255), 1)
        cv2.imencode(".jpg", im, [1, 88])[1].tofile(sys.argv[i + 6])
