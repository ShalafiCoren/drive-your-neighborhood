# -*- coding: utf-8 -*-
"""Cabeceo y alabeo del avión, sacados de dos fotos: se busca la cámara que casa los puntos y luego se mira dónde queda la vertical (la foto está derecha y se sabe el horizonte)."""
import numpy as np
from scipy.optimize import least_squares
np.set_printoptions(precision=2, suppress=True)
Z = lambda y: .035 + max(0., y - .6) * np.tan(np.radians(5))
P = {"morro": (0, 0, 0), "timon_arriba": (12.48, 0, 2.71), "timon_abajo": (12.49, 0, .53), "tubo_arriba": (10.77, 0, .366), "tubo_abajo": (10.69, 0, -.305),
     "escarapela": (9.20, -.70, .246), "boca_arriba": (5.05, -.98, .80), "marco": (4.40, 0, 1.49), "punta_izq_del": (6.10, -5.25, Z(5.25)), "punta_izq_det": (7.49, -5.29, Z(5.29)), "deriva_quiebro": (11.57, 0, 2.60),
     "carenado": (8.95, -.72, .10), "cola_izq_punta": (11.50, -2.15, .985), "cristal_atras": (5.60, 0, 1.45), "naranja_abajo": (2.11, -.3, -.23), "lomo_deriva": (9.9, 0, 1.11)}
FOTOS = {
 "2023": (dict(morro=(187, 466), timon_arriba=(1207, 223), timon_abajo=(1214, 440), escarapela=(890, 484), boca_arriba=(530, 420), punta_izq_del=(407, 540), carenado=(857, 497), deriva_quiebro=(1120, 237), cola_izq_punta=(1000, 432), marco=(493, 340), cristal_atras=(603, 346), lomo_deriva=(945, 383), tubo_arriba=(1061, 455)), (700, 582), 905),
 "2011": (dict(morro=(218, 375), timon_arriba=(1181, 345), timon_abajo=(1147, 515), boca_arriba=(684, 396), marco=(605, 313), cristal_atras=(716, 345), deriva_quiebro=(1130, 345), punta_izq_det=(1093, 530), tubo_abajo=(1030, 557), lomo_deriva=(985, 433)), (700, 554), 890)}
import json, os
SALE = {}
for k, (pts, (cx, cy), hor) in FOTOS.items():
    X, x = np.array([P[q] for q in pts], float), np.array(list(pts.values()), float)
    def rot(a):
        t = np.linalg.norm(a)
        if t < 1e-9: return np.eye(3)
        u = a / t; K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
        return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
    # cámara a la izquierda del avión: mira hacia +r; derecha de la foto = +s; abajo = -z
    R0 = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
    def res(q):
        R = rot(q[:3]) @ R0; C = q[3:6]; f = np.exp(q[6])
        Y = (X - C) @ R.T
        return ((Y[:, :2] / Y[:, 2:3] * f + [cx, cy]) - x).ravel()
    mejor = None
    for d in (18, 30, 45):
        for dz in (-3, -6):
            for ds in (-6, 0, 6):
                r = least_squares(res, [0, 0, 0, 6 + ds, -d, dz, np.log(80 * d)], loss="soft_l1", f_scale=6)
                if mejor is None or r.cost < mejor.cost: mejor = r
    q = mejor.x; R = rot(q[:3]) @ R0; f = np.exp(q[6]); e = res(q).reshape(-1, 2)
    print("==", k, "coste %.0f" % mejor.cost, "camara en ejes del avion", q[3:6], "focal px %.0f (campo de 1200 px: %.0f grados)" % (f, 2 * np.degrees(np.arctan(600 / f))))
    SALE[k] = dict(camara=q[3:6].tolist(), mira=(R.T @ [0, 0, 1]).tolist(), arriba=(R.T @ [0, -1, 0]).tolist(), focal=float(f))
    for n, v in zip(pts, e): print("   %-16s %6.1f %6.1f" % (n, *v))
    for h in (hor - 25, hor, hor + 25):                                  # el horizonte: donde la vertical es perpendicular
        up = np.array([0, -f, -(h - cy)]) ; up = up / np.linalg.norm(up)   # en cámara (y hacia abajo): normal del plano del horizonte
        up = np.array([0, -f, (h - cy)]) / np.hypot(f, h - cy)
        g = R.T @ up                                                    # hacia arriba, en ejes del avión (s, r, z)
        cab = np.degrees(np.arcsin(-g[0])); ala = np.degrees(np.arctan2(g[1], g[2]))
        print("   horizonte %d: morro arriba %.1f, ala izquierda abajo %.1f" % (h, cab, ala))

json.dump(SALE, open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mirar", "postura.json"), "w"), indent=1)
