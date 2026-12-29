# -*- coding: utf-8 -*-
"""Como postura.py, pero las dos fotos a la vez y con el diedro y el alto del ala como incógnitas: un solo cabeceo y un solo alabeo para las dos."""
import json, os
import numpy as np
from scipy.optimize import least_squares
np.set_printoptions(precision=2, suppress=True)
FIJ = {"morro": (0, 0, 0), "timon_arriba": (12.48, 0, 2.71), "timon_abajo": (12.49, 0, .53), "tubo_arriba": (10.77, 0, .366), "tubo_abajo": (10.69, 0, -.305), "escarapela": (9.20, -.70, .246), "boca_arriba": (5.05, -.98, .80),
       "marco": (4.27, 0, 1.49), "deriva_quiebro": (11.57, 0, 2.60), "cristal_atras": (5.60, 0, 1.45), "lomo_deriva": (9.9, 0, 1.11), "panza": (2.11, -.25, -.235)}
F = {"2023": (dict(morro=(187, 466), timon_arriba=(1207, 223), timon_abajo=(1214, 440), escarapela=(890, 484), boca_arriba=(530, 420), deriva_quiebro=(1120, 237), marco=(493, 340), cristal_atras=(603, 346), lomo_deriva=(945, 383), tubo_arriba=(1061, 455), panza=(320, 496)), {"d": (407, 540)}, (700, 582), 905),
     "2011": (dict(morro=(218, 375), timon_arriba=(1181, 345), timon_abajo=(1147, 515), boca_arriba=(684, 396), marco=(605, 313), cristal_atras=(716, 345), deriva_quiebro=(1130, 345), tubo_abajo=(1030, 557), lomo_deriva=(985, 433), panza=(422, 434)), {"t": (1093, 530)}, (700, 554), 890)}
def Rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def Ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
# mundo: X hacia la cola, Y hacia la derecha del avión, Z arriba. avión->mundo: cabeceo (morro arriba) y alabeo (izquierda abajo)
def avion(cab, ala): return Ry(cab) @ Rx(ala)
def proyecta(P, cab, ala, q, cx, cy):
    C, gui, cae, f = q[:3], q[3], q[4], np.exp(q[5])                      # la cámara está derecha: solo guiña y cabecea
    W = P @ avion(cab, ala).T - C
    fw = np.array([np.sin(gui) * np.cos(cae), np.cos(gui) * np.cos(cae), np.sin(cae)]); r = np.array([np.cos(gui), -np.sin(gui), 0]); u = np.cross(r, fw)
    z = W @ fw
    return np.c_[cx + f * (W @ r) / z, cy - f * (W @ u) / z]
def res(v, todo=False):
    cab, ala, die, zr = v[:4]; e = []; k = 4
    for n, (pts, ala_p, (cx, cy), hor) in F.items():
        q = v[k:k + 6]; k += 6
        Z = lambda y: zr + (y - .6) * np.tan(die)
        P = [FIJ[a] for a in pts] + [(6.10, -5.25, Z(5.25)) if a == "d" else (7.49, -5.29, Z(5.29)) for a in ala_p]; x = list(pts.values()) + list(ala_p.values())
        e.append((proyecta(np.array(P, float), cab, ala, q, cx, cy) - np.array(x, float)).ravel())
        h = cy + np.exp(q[5]) * np.tan(q[4]); e.append([(h - hor) / 6.])     # el horizonte
        if n == "2023":                                                  # el ala derecha no asoma por encima del lomo
            d = proyecta(np.array([(6.6, 5.2, Z(5.2) + .06), (7.4, 5.2, Z(5.2))]), cab, ala, q, cx, cy); l = proyecta(np.array([(8.0, 0, 1.196), (10., 0, 1.12)]), cab, ala, q, cx, cy)
            for a in d: e.append([min(0., a[1] - np.interp(a[0], l[:, 0], l[:, 1]) - 2) * 1.])
    e.append([(zr - .035) / .01, (die - np.radians(5)) / np.radians(.8)])   # lo que dicen los planos, con su holgura
    return np.concatenate(e)
mejor = None
for a0 in (10, 14, 18):
    for gx in (26, 12):
        v0 = [np.radians(4), np.radians(a0), np.radians(4), .035, gx, -38, -3, np.radians(-32), np.radians(5), np.log(4000), -10, -27, -5, np.radians(30), np.radians(8), np.log(2700)]
        r = least_squares(res, v0, loss="soft_l1", f_scale=5, max_nfev=600)
        if mejor is None or r.cost < mejor.cost: mejor = r
v = mejor.x; print("coste %.1f  morro arriba %.2f  alabeo %.2f  diedro %.2f  raiz %.3f" % (mejor.cost, *np.degrees(v[:3]), v[3]))
k = 4; SALE = dict(cabeceo=float(np.degrees(v[0])), alabeo=float(np.degrees(v[1])), diedro=float(np.degrees(v[2])))
for n, (pts, ala_p, c, hor) in F.items():
    q = v[k:k + 6]; k += 6
    print("==", n, "camara", q[:3], "guiña %.1f cabeceo %.1f focal %.0f" % (*np.degrees(q[3:5]), np.exp(q[5])))
    P = [FIJ[a] for a in pts]; e = proyecta(np.array(P, float), v[0], v[1], q, *c) - np.array(list(pts.values()), float)
    print("   ", " ".join("%s(%.0f,%.0f)" % (a, *b) for a, b in zip(pts, e)))
    SALE[n] = dict(camara=q[:3].tolist(), guina=float(np.degrees(q[3])), cabeceo=float(np.degrees(q[4])), focal=float(np.exp(q[5])))
json.dump(SALE, open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mirar", "postura2.json"), "w"), indent=1)
