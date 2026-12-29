# -*- coding: utf-8 -*-
"""El avión de la rotonda: CASA C-101EB, «79-10». Medidas sacadas de una vista lateral en vuelo, de otra por debajo y de la foto de este mismo avión desmontado (Commons).
Ejes del avión: s hacia la cola desde la punta del morro, r hacia su derecha, z arriba. Metros."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pieza import *  # noqa: E402,F403
import pieza as pz  # noqa: E402

pz.baja()
A = pedido()
PLATA, NARANJA, NEGRO, ACERO = "#d3d7da", "#ee6a22", "#24272a", "#7a4a35"
OSCURO, ROJO, AMARILLO, BLANCO = "#3a3d40", "#a3222b", "#f0b323", "#f1f0ea"
p = Pieza("avion_rotonda", (-406.2, 362.0))
VID = p.calado

# ---------------------------------------------------------------- dónde está: morro, cabeceo y alabeo
G, CAB, ALA = 191., 4.4, 16.3                                          # cabeceo, alabeo y diedro, de postura2.py: las dos fotos a la vez
F0, U = np.array([*rumbo(G), 0.]), np.array([0, 0, 1.])
R0 = np.cross(F0, U)
c_, s_ = math.cos(math.radians(CAB)), math.sin(math.radians(CAB))
F, U1 = F0 * c_ + U * s_, U * c_ - F0 * s_
c_, s_ = math.cos(math.radians(ALA)), math.sin(math.radians(ALA))
R, U2 = R0 * c_ + U1 * s_, U1 * c_ - R0 * s_
APOYO, SITIO = np.array([6.25, 0, -.43]), np.array([-405.4, 362.0, 5.6])
B = np.eye(4)
B[:3, :3] = np.array([-F, R, U2]).T
B[:3, 3] = SITIO - B[:3, :3] @ APOYO
ESPEJO = np.diag([1., -1., 1., 1.])


def tabla(t):
    t = np.array(t, float)
    return lambda s: [float(np.interp(s, t[:, 0], t[:, k])) for k in range(1, t.shape[1])]


def suave(t, n):
    """Interpola una tabla (primera columna creciente) con curvas en vez de rectas."""
    t = np.array(t, float)
    x, r = t[:, 0], []
    m = np.gradient(t[:, 1:], x, axis=0)

    def en(s):
        i = int(np.clip(np.searchsorted(x, s) - 1, 0, len(x) - 2))
        h = x[i + 1] - x[i]
        u = (s - x[i]) / h
        return [float(v) for v in (2 * u ** 3 - 3 * u ** 2 + 1) * t[i, 1:] + (u ** 3 - 2 * u ** 2 + u) * h * m[i] + (-2 * u ** 3 + 3 * u ** 2) * t[i + 1, 1:] + (u ** 3 - u ** 2) * h * m[i + 1]]
    return en


def super_(a, w, h, n):
    c, s = math.cos(a), math.sin(a)
    return w * math.copysign(abs(c) ** (2 / n), c), h * math.copysign(abs(s) ** (2 / n), s)


#        s     ancho  bajo   alto   centro n_bajo n_alto
FUSE = [(0.00, .004, -.004, .004, .000, 2.0, 2.0), (.05, .045, -.035, .040, .000, 2.0, 2.0), (.20, .115, -.085, .105, .01, 2.0, 2.0), (.45, .195, -.130, .205, .03, 2.1, 2.0), (.66, .258, -.156, .272, .045, 2.18, 2.0),
        (1.05, .385, -.182, .395, .08, 2.4, 2.1), (1.43, .495, -.203, .500, .11, 2.6, 2.2), (1.82, .560, -.224, .612, .14, 2.8, 2.3), (2.11, .585, -.238, .690, .16, 3.0, 2.4), (2.6, .600, -.262, .765, .20, 3.1, 3.0),
        (3.2, .605, -.298, .850, .24, 3.2, 3.6), (4.1, .605, -.335, .985, .28, 3.2, 3.8), (4.7, .605, -.358, 1.09, .30, 3.2, 3.8), (5.50, .600, -.385, 1.235, .32, 3.2, 3.6)]
LOMO = [(5.56, .600, -.386, 1.440, .34, 3.2, 2.1), (5.91, .600, -.398, 1.408, .36, 3.2, 2.1), (6.30, .590, -.410, 1.350, .38, 3.0, 2.1), (6.80, .560, -.420, 1.290, .40, 2.8, 2.1), (7.28, .490, -.300, 1.244, .42, 2.4, 2.1),
        (7.96, .390, .100, 1.196, .50, 2.2, 2.1), (8.65, .320, .300, 1.155, .60, 2.2, 2.1), (9.33, .270, .400, 1.114, .66, 2.2, 2.1), (9.655, .250, .420, 1.095, .70, 2.2, 2.2)]
COLA = [(9.655, .250, .420, 1.095, .70, 2.2, 2.2), (10.1, .225, .400, 1.12, .72, 2.3, 2.3), (10.6, .195, .362, 1.14, .74, 2.4, 2.4), (11.0, .165, .380, 1.14, .75, 2.4, 2.4), (11.5, .125, .432, 1.13, .77, 2.4, 2.4),
        (12.0, .080, .485, 1.10, .79, 2.4, 2.4), (12.42, .034, .528, 1.05, .79, 2.2, 2.2), (12.49, .010, .540, 1.03, .79, 2.0, 2.0)]
#        s   dentro fuera  bajo   alto  centro n_fuera hombro n_dentro      (hombro: hasta dónde llega lo plano de arriba)
MOTOR = [(5.02, .655, .985, .150, .860, .52, 2.6, .80, 2.8), (5.09, .645, 1.010, .115, .888, .52, 2.6, .80, 2.8), (5.40, .640, 1.030, .055, .922, .50, 2.5, .79, 3.2), (5.90, .600, 1.035, -.060, .950, .46, 2.4, .76, 5.0), (6.30, .450, 1.030, -.200, .957, .42, 2.4, .72, 8.0),
         (6.70, .300, 1.015, -.340, .952, .37, 2.35, .67, 8.0), (7.28, .120, .985, -.450, .922, .30, 2.3, .57, 8.0), (7.96, .000, .930, -.480, .874, .25, 2.25, .45, 8.0), (8.65, .000, .805, -.448, .805, .20, 2.2, .30, 8.0), (9.20, .000, .680, -.412, .728, .17, 2.15, .17, 8.0),
         (9.655, .000, .582, -.388, .648, .14, 2.1, .08, 8.0), (10.22, .000, .455, -.350, .531, .09, 2.05, .02, 8.0), (10.72, .000, .336, -.308, .366, .03, 2.0, .0, 8.0)]
FINAS = [(.00, .10), (.30, .67)]


def estaciones(t, paso, fijas=()):
    x = [q[0] for q in t]
    s = {x[0], x[-1], *[f for f in fijas if x[0] <= f <= x[-1]]}
    for a, b in zip(x[:-1], x[1:]):
        k = max(1, int(math.ceil((b - a) / paso)))
        s |= {a + (b - a) * i / k for i in range(k)}
    return sorted(s)


def anillo(s, w, zb, zt, zm, nb, nt, n):
    r = []
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n
        x, z = super_(a, w, (zt - zm) if math.sin(a) > 0 else (zm - zb), nt if math.sin(a) > 0 else nb)
        r.append((s, x, zm + z))
    return r


def cuerpo(M, tb, n, paso, color, tapa0=False, tapa1=False):
    e = suave(tb, 0)
    l = estaciones(tb, paso) if paso < 2 else [q[0] for q in tb if q[0] in (0., .66, 2.11, 3.2, 5.5) or tb[0][0] > 5]
    M.loft([anillo(s, *e(s), n) for s in l], PLATA, LISO, color=(lambda i, j: color(l[i], (j + 1) % n / n)) if color else None, tapa0=tapa0, tapa1=tapa1)


def morro(s, t):
    """Cono negro, tira negra contra el brillo encima, y naranja hasta la cabina."""
    if s < .659:
        return NEGRO
    if s >= 2.109:
        return PLATA if s < 2.6 or not .16 < t < .34 else NEGRO if s < 2.62 else PLATA
    return NEGRO if .185 < t < .315 else NARANJA


def medio_motor(M, lado, paso, n, caras=True):
    e = suave(MOTOR, 0)
    l = estaciones(MOTOR, paso) if caras else [5.02, 5.9, 6.7, 7.96, 9.655, 10.72]
    an, nd = [], 7 if caras else 2
    for s in l:
        yi, yo, zb, zt, zm, k, yc, kd = e(s)
        yi, yc = max(0., yi), max(0., yc)
        q = []
        for i in range(n + 1):                                            # por fuera, de abajo arriba
            a = -math.pi / 2 + math.pi * i / n
            x, z = super_(a, yo - yc, (zt - zm) if a > 0 else (zm - zb), k)
            q.append((s, yc + x, zm + z))
        for i in range(1, 2 * nd):                                        # por dentro, de arriba abajo
            a = math.pi / 2 + math.pi * i / (2 * nd)
            x, z = super_(a, yc - yi, (zt - zm) if math.sin(a) > 0 else (zm - zb), kd)
            q.append((s, yc + x, zm + z))
        k_ = max(0., 1 - (s - 5.02) / .9) * .20
        an.append([(a + (zt - c) * k_, b, c) for a, b, c in q])
    M.M = B @ (ESPEJO if lado < 0 else np.eye(4))
    m = len(an[0])
    dentro = lambda i, j: None if (l[i] > 6.6 and n + nd - 2 < j < n + nd + 1) else PLATA
    M.loft(an, PLATA, LISO, color=dentro)
    # la boca: labio, conducto oscuro y fondo
    b = np.array(an[0])
    c = b.mean(0)
    def encoge(k, ds):
        q = b.copy()
        q[:, 1:] = c[1:] + (b[:, 1:] - c[1:]) * k
        q[:, 0] += ds
        return q
    if not caras:
        M.poli(b, OSCURO, LISO, (-1, 0, 0))
        return
    M.loft([encoge(.90, .035), encoge(.955, -.012), b], PLATA, LISO)
    M.loft([encoge(.84, .75), encoge(.88, .30), encoge(.90, .035)], OSCURO, LISO)
    M.poli(encoge(.84, .75), "#17191b", LISO, (-1, 0, 0))


def perfil_ala(n, e):
    """Perfil simétrico: puntos (x de 0 a 1, medio grueso) del borde de ataque al de salida."""
    x = (1 - np.cos(np.linspace(0, math.pi, n))) / 2
    y = 5 * e * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4)
    return x, np.maximum(y, .0)


ATAQUE = lambda y: (5.75 + .0565 * y) - (max(0., 1.77 - y) * .585) + (0 if y < 4.98 else .30 * ((y - 4.98) / .32) ** 2.6)
SALIDA = lambda y: 8.11 - .119 * y
Z_ALA = lambda y: .035 + max(0., y - .6) * math.tan(math.radians(3.4))


def ala(M, lado, ys, n, color):
    M.M = B @ (ESPEJO if lado < 0 else np.eye(4))
    an = []
    for y in ys:
        a, b = ATAQUE(y), SALIDA(y)
        k = 1. if y < 5.16 else max(.10, math.sqrt(max(0., 1 - ((y - 5.16) / .142) ** 2)))
        c = 8.11 - .119 * y - (5.75 + .0565 * y)
        x, h = perfil_ala(n, .15)
        arriba = [(a + (b - a) * u, y, Z_ALA(y) + v * c * k) for u, v in zip(x, h)]
        abajo = [(a + (b - a) * u, y, Z_ALA(y) - v * c * k) for u, v in zip(x[::-1][1:-1], h[::-1][1:-1])]
        an.append(arriba + abajo)
    M.loft(an, PLATA, LISO, color=lambda i, j: color(ys[i]), tapa1=color(ys[-1]))


def cola_plana(M, lado, ys, n):
    M.M = B @ (ESPEJO if lado < 0 else np.eye(4))
    an = []
    for y in ys:
        a = 10.36 + .205 * y + (0 if y < 2.0 else .20 * ((y - 2.0) / .16) ** 2.4)
        b = 11.60 - .045 * y
        k = 1. if y < 2.08 else max(.12, math.sqrt(max(0., 1 - ((y - 2.08) / .082) ** 2)))
        x, h = perfil_ala(n, .10)
        c = 1.24 - .25 * y
        an.append([(a + (b - a) * u, y, .93 + v * c * k) for u, v in zip(x, h)] + [(a + (b - a) * u, y, .93 - v * c * k) for u, v in zip(x[::-1][1:-1], h[::-1][1:-1])])
    M.loft(an, NARANJA, LISO, tapa1=NARANJA)


FILO = [(.95, 9.40), (1.06, 9.72), (1.114, 9.95), (1.237, 10.155), (1.56, 10.50), (2.09, 11.045), (2.435, 11.39), (2.59, 11.57), (2.66, 11.70), (2.70, 11.86), (2.725, 12.06)]


def deriva(M, zs, n):
    M.M = B
    an = []
    for z in zs:
        a = float(np.interp(z, [q[0] for q in FILO], [q[1] for q in FILO]))
        b = 12.49
        e = .23 * min(1., (12.49 - a) / 2.5) * (1. if z < 2.66 else .75 if z < 2.71 else .30)
        x, h = perfil_ala(n, 1.)
        h = h / h.max() * e / 2
        an.append([(b - (b - a) * u, v, z) for u, v in zip(x, h[::-1])] + [(b - (b - a) * u, -v, z) for u, v in zip(x[::-1][1:-1], h[1:-1])])
    M.loft(an, NARANJA, LISO, tapa1=NARANJA)


#        s   ancho  marco   alto
CUPULA = [(2.13, .020, .690, .700), (2.30, .175, .715, .795), (2.50, .285, .745, .912), (2.83, .375, .795, 1.093), (3.17, .415, .845, 1.251), (3.51, .435, .895, 1.367), (3.85, .445, .945, 1.449), (4.20, .448, 1.000, 1.483),
          (4.54, .447, 1.060, 1.497), (4.88, .440, 1.120, 1.492), (5.22, .428, 1.180, 1.475), (5.60, .405, 1.250, 1.449)]


def carlinga(M, e):
    """Lo que se ve por el cristal: el hueco oscuro, los dos asientos lanzables con su cabezal, las viseras de los tableros."""
    f_, g_ = suave(FUSE, 0), "#2a2c2e"
    l = [2.62, 2.95, 3.4, 3.9, 4.4, 4.9, 5.3, 5.57]
    q = []
    for s in l:
        w, z0, z1 = e(s)
        z = f_(min(s, 5.5))[2] + .012
        q.append([(s, w * .97, z0 + .004), (s, w * .55, z), (s, 0, z + .004), (s, -w * .55, z), (s, -w * .97, z0 + .004)])
    M.loft(q, g_, HORMIGON, cierra=False)
    for s, z, k in ((3.86, .93, 1.), (5.13, 1.09, .86)):                   # asiento: respaldo echado atrás, dos raíles y el cabezal delante
        a = uni((math.sin(math.radians(15)), 0, math.cos(math.radians(15))))
        d = np.array([a[2], 0, -a[0]])
        c = np.array([s, 0, z])
        y = np.array([0, 1., 0])
        M.caja(c + a * .20 * k, d * .055, y * .19, a * .24 * k, "#5c5f52", LISO, (5,))
        M.caja(c + a * .36 * k - d * .075, d * .06, y * .125, a * .105 * k, "#26282a", LISO)
        for r in (1, -1):
            M.caja(c + a * .23 * k + d * .075 + y * r * .15, d * .03, y * .022, a * .27 * k, "#a9adb0", LISO, (5,))
        for r in (1, -1):                                                  # los tiradores, amarillos y negros
            M.caja(c + a * .475 * k - d * .05 + y * r * .055, d * .014, y * .03, a * .018, "#d9b520", LISO, (5,))
    for s, z, w, h in ((3.02, .80, .31, .20), (4.44, 1.03, .35, .22)):      # viseras de los tableros
        M.loft([[(s - .20, x * w * .8, z + .02 + v * h * .35) for x, v in A_] for A_ in [[(1, 0), (.8, .8), (0, 1), (-.8, .8), (-1, 0)]]] +
               [[(s + ds, x * w, z + .02 + v * h) for x, v in [(1, 0), (.8, .8), (0, 1), (-.8, .8), (-1, 0)]] for ds in (0., .16)], "#1f2122", HORMIGON, cierra=False)
        M.quad((s + .16, -w, z), (s + .16, w, z), (s + .16, w * .8, z + .02 + h * .8), (s + .16, -w * .8, z + .02 + h * .8), "#17191a", LISO)


def cupula(M, n, paso, fino=True):
    M.M = B
    e = suave(CUPULA, 0)

    def arco(s, k=1., dz=0.):
        w, z0, z1 = e(s)
        return [(s, w * k, z0 - .10)] + [(s, x * k, z0 + z * k + dz) for x, z in (super_(math.pi * i / n, w, z1 - z0, 2.25) for i in range(n + 1))] + [(s, -w * k, z0 - .10)]
    if fino:                                                              # la burbuja es transparente: dentro se ven los dos asientos
        VID.M = B
        VID.loft([arco(s) for s in estaciones(CUPULA, paso)], "#dfe6ea", VIDRIO, cierra=False, ex=21)
        VID.M = None
        carlinga(M, e)
    else:
        M.loft([arco(s) for s in estaciones(CUPULA, paso)], "#8fa0ad", CRISTAL, cierra=False, ao=225)
    if not fino:
        M.loft([arco(s, 1.02) for s in (4.17, 4.36)], PLATA, LISO, cierra=False)
        return
    for a, b, c, k in ((4.17, 4.36, PLATA, 1.022), (2.90, 2.965, "#a9aeb2", 1.018), (5.545, 5.625, PLATA, 1.022)):
        l = [a, (a + b) / 2, b]
        M.loft([arco(l[0], 1.0)] + [arco(s, k) for s in l] + [arco(l[-1], 1.0)], c, LISO, cierra=False)
    for lado in (1, -1):                                                  # el marco de abajo
        l = estaciones(CUPULA, .35)[1:]
        q = []
        for s in l:
            w, z0, z1 = e(s)
            y = w + .012
            q.append([(s, lado * (y + .012), z0 - .085), (s, lado * (y + .012), z0 - .012), (s, lado * y, z0 + .022), (s, lado * (y - .05), z0 + .03)][::lado])
        M.loft(q, "#b4b9bd", LISO, cierra=False, duro=30, color=lambda i, j: NEGRO if l[i] < 3.1 else "#b4b9bd")


def escape(M, n):
    """El tubo de salida, por dentro."""
    M.M = B
    e = lambda s, r: [(s, r * math.cos(a), .028 + r * math.sin(a)) for a in [2 * math.pi * (i + .5) / n for i in range(n)]]
    M.loft([e(10.725, .338), e(10.75, .322), e(10.70, .306)], "#8f9396", LISO)
    M.loft([e(10.70, .306), e(10.1, .29)], "#2b2a2a", LISO)
    M.poli(e(10.1, .29), "#121212", LISO, (1, 0, 0))


def numeros():
    o = lambda x0, y0, x1, y1, c: [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
    cero = (o(0, 0, .66, 1, .16), [o(.20, .18, .46, .82, .07)])
    siete = [(0, 1), (.66, 1), (.66, .83), (.34, 0), (.12, 0), (.43, .81), (.17, .81), (.17, .68), (0, .68)]
    nueve = ([(.16, 1), (.50, 1), (.66, .84), (.66, .16), (.50, 0), (.16, 0), (0, .16), (0, .29), (.20, .29), (.20, .22), (.24, .18), (.42, .18), (.46, .22), (.46, .39), (.16, .39), (0, .55), (0, .84)],
             [[(.20, .61), (.24, .57), (.42, .57), (.46, .61), (.46, .78), (.42, .82), (.24, .82), (.20, .78)]])
    uno = [(.15, 1), (.36, 1), (.36, 0), (.15, 0), (.15, .76), (0, .76), (0, .88)]
    raya = [(0, .41), (.36, .41), (.36, .60), (0, .60)]
    x, r = 0, []
    for g, w in ((siete, .66), (nueve, .66), (raya, .36), (uno, .36), (cero, .66)):
        r.append(([(a + x, b) for a, b in g[0]], [[(a + x, b) for a, b in h] for h in g[1]]) if isinstance(g, tuple) else [(a + x, b) for a, b in g])
        x += w + .17
    return r, x - .17


ROSETA = ((0, .048, ROJO, .007), (.048, .097, AMARILLO, .007), (.097, .145, AMARILLO, .007), (.145, .19, ROJO, .007), (.19, .235, ROJO, .007))


def dibujos(M, arbol):
    """Lo pintado: número, escarapelas, raya roja, aspa del timón, matrícula, triángulos y juntas. Cada cosa se calca sobre el avión ya puesto."""
    M.M = None
    W = lambda s, r, z: B[:3, :3] @ np.array([s, r, z], float) + B[:3, 3]
    D = lambda s, r, z: B[:3, :3] @ np.array([s, r, z], float)

    def cal(V, T, s, r, z, u, v, d, col, sube=.007):
        return M.calca(arbol, V, T, W(s, r, z), D(*u), D(*v), D(*d), col, sube=sube)
    g, w = numeros()
    H, L = .425, 1.48
    V, T = plano(g, .22)
    V = [((x / w - .5) * L, (y - .5) * H) for x, y in V]
    for lado in (1, -1):                                                  # a la izquierda del avión se lee del morro a la cola; a la derecha, al revés
        u = (-lado, 0, 0)
        cal(V, T, 2.93, lado * 2, .25, u, (0, 0, 1), (0, -lado, 0), NEGRO)
        for a, b, c, h in ROSETA:
            cal(*disco(a, b, 26), 9.20, lado * 2, .246, u, (0, 0, 1), (0, -lado, 0), c, h)
        for s, z in ((3.38, .69), (4.78, .84)):                           # triángulos de rescate
            t = lambda k: plano([[(-.115 * k, .085 * k), (.0, -.12 * k), (.115 * k, .085 * k)]], .07)
            cal(*t(1.), s, lado * 2, z, u, (0, 0, 1), (0, -lado, 0), BLANCO, .006)
            cal(*t(.78), s, lado * 2, z, u, (0, 0, 1), (0, -lado, 0), "#c0302b", .010)
        # timón: panel blanco con el aspa
        q = [(12.155, 2.585), (12.480, 2.585), (12.480, 2.165), (12.045, 2.165)]
        V1, T1 = plano([[(s, z) for s, z in q]], .3)
        M.calca(arbol, V1, T1, W(0, lado * 2, 0), D(1, 0, 0), D(0, 0, 1), D(0, -lado, 0), BLANCO, sube=.006)
        for a, b in ((q[0], q[2]), (q[1], q[3])):
            a, b = np.array(a), np.array(b)
            e = uni(b - a)
            f = np.array([-e[1], e[0]]) * .024
            V1, T1 = plano([[tuple(a + e * .03 + f), tuple(a + e * .03 - f), tuple(b - e * .03 - f), tuple(b - e * .03 + f)]], .3)
            M.calca(arbol, V1, T1, W(0, lado * 2, 0), D(1, 0, 0), D(0, 0, 1), D(0, -lado, 0), NEGRO, sube=.011)
        for a, b, k in (((12.17, 2.66), (11.70, .50), .010), ((11.70, .55), (12.47, .60), .0)):      # la junta del timón
            if k:
                a, b = np.array(a), np.array(b)
                e = uni(b - a)
                f = np.array([-e[1], e[0]]) * k
                V1, T1 = plano([[tuple(a + f), tuple(a - f), tuple(b - f), tuple(b + f)]], .35)
                M.calca(arbol, V1, T1, W(0, lado * 2, 0), D(1, 0, 0), D(0, 0, 1), D(0, -lado, 0), "#8a3c17", sube=.005)
        V1, T1, _ = texto("E.25-10", .115, "C:/Windows/Fonts/ARIALNB.TTF" if os.path.exists("C:/Windows/Fonts/ARIALNB.TTF") else "C:/Windows/Fonts/arialbd.ttf", resol=1)
        cal(V1, T1, 11.38, lado * 2, 1.60, u, (0, 0, 1), (0, -lado, 0), "#3a2a20")
        q = [(5.66, .915), (5.74, .955), (6.05, .980), (6.70, .980), (7.15, .945), (7.32, .905), (7.10, .905), (6.10, .925)]
        V1, T1 = plano([q], .12)
        M.calca(arbol, V1, T1, W(0, lado * 2, .75), D(1, 0, 0), D(0, 0, 1), D(0, -lado, -.37), "#26282a", sube=.007)
        for s, z in ((2.95, .60), (4.36, .77)):
            cal(*plano([[(-.022, -.075), (.022, -.075), (.022, .075), (-.022, .075)]], .1), s, lado * 2, z, u, (0, 0, 1), (0, -lado, 0), "#d8b32e")
        em = [[(-.045, .150), (-.06, .205), (-.02, .180), (0, .215), (.02, .180), (.06, .205), (.045, .150)], [(-.035, .135), (.035, .135), (.045, .0), (0, -.045), (-.045, .0)],
              *[[(k * a, b) for a, b in ((.055, .105), (.185, .055), (.150, -.055), (.055, -.010))] for k in (1, -1)], *[[(k * a, b) for a, b in ((.06, -.03), (.10, -.045), (.02, -.155), (-.01, -.135))] for k in (1, -1)]]
        cal(*plano(em, .25), 11.62, lado * 2, 2.02, u, (0, 0, 1), (0, -lado, 0), "#3a2a20")
    # escarapelas del ala y juntas de los mandos, por arriba y por abajo
    for lado in (1, -1):
        for cara in (1, -1):
            d = (0, 0, -cara)
            for a, b, c, h in ROSETA:
                cal(*disco(a, b, 26), 6.78, lado * 3.70, cara * 2, (1, 0, 0), (0, 1, 0), d, c, h)
            for (s0, y0), (s1, y1) in (((SALIDA(1.1) - .26 * 2.1, 1.1), (SALIDA(5.0) - .26 * 1.5, 5.0)), ((SALIDA(3.16) - .26 * 1.75, 3.16), (SALIDA(3.16), 3.16)), ((SALIDA(1.1) - .26 * 2.1, 1.1), (SALIDA(1.1), 1.1)), ((SALIDA(5.) - .26 * 1.5, 5.), (SALIDA(5.), 5.))):
                a, b = np.array([s0, y0 * lado]), np.array([s1, y1 * lado])
                e = uni(b - a)
                f = np.array([-e[1], e[0]]) * .011
                V1, T1 = plano([[tuple(a + f), tuple(a - f), tuple(b - f), tuple(b + f)]], .9)
                M.calca(arbol, V1, T1, W(0, 0, cara * 2), D(1, 0, 0), D(0, 1, 0), D(*d), "#6d7276", sube=.005)
    # raya roja delante de la cola
    e = suave(MOTOR, 0)
    M.M = B
    for lado in (1, -1):
        M.M = B @ (ESPEJO if lado < 0 else np.eye(4))
        an = []
        for s in (9.62, 9.69):
            yi, yo, zb, zt, zm, k, yc, kd = e(s)
            q = []
            for i in range(17):
                a = -math.pi / 2 + math.pi * i / 16
                x, z = super_(a, yo - yc + .007, (zt - zm + .007) if a > 0 else (zm - zb + .007), k)
                q.append((s, yc + max(0., x), zm + z))
            an.append(q)
        M.loft(an, "#8f2830", LISO, cierra=False)
    M.M = None


def avion(M, fino):
    n = 30 if fino else 8
    M.M = B
    cuerpo(M, FUSE, n, .30 if fino else 3., morro if fino else (lambda s, t: NEGRO if s < .659 else NARANJA if s < 2.109 else PLATA))
    cuerpo(M, LOMO if fino else LOMO[::4], n, .40 if fino else 3., None)
    M.loft([anillo(FUSE[-1][0], *FUSE[-1][1:], n), anillo(LOMO[0][0], *LOMO[0][1:], n)], PLATA, LISO, duro=30)
    M.M = B
    e = suave(COLA, 0)
    M.loft([anillo(s, *e(s), 20 if fino else 6) for s in (estaciones(COLA, .3) if fino else (9.655, 10.8, 12.3))], NARANJA, LISO, tapa1=NARANJA)
    for lado in (1, -1):
        medio_motor(M, lado, .28 if fino else 3., 20 if fino else 4, fino)
        ala(M, lado, [.7, .95, 1.2, 1.5, 1.77, 2.3, 3.0, 3.70, 4.4, 4.98, 5.08, 5.16, 5.22, 5.26, 5.285, 5.30] if fino else [.7, 1.77, 3.70, 5.30], 13 if fino else 4, lambda y: NARANJA if y >= 3.699 else PLATA)
        cola_plana(M, lado, [0., .5, 1.2, 1.9, 2.0, 2.06, 2.10, 2.13, 2.16] if fino else [0., 2.16], 10 if fino else 3)
        if fino:                                                          # carenado de la raíz del ala, por detrás
            M.M = B @ (ESPEJO if lado < 0 else np.eye(4))
            q = []
            for s, w, h in ((7.0, .10, .10), (7.6, .19, .165), (8.1, .20, .16), (8.5, .15, .115), (8.8, .08, .06), (8.95, .015, .012)):
                q.append([(s, .86 - (s - 7.0) * .075 + w * math.cos(a), .10 + h * math.sin(a)) for a in [2 * math.pi * i / 12 for i in range(12)]])
            M.loft(q, PLATA, LISO)
    deriva(M, [.95, 1.06, 1.114, 1.237, 1.40, 1.56, 1.85, 2.09, 2.435, 2.59, 2.66, 2.70, 2.725] if fino else [1.0, 1.237, 2.435, 2.70], 11 if fino else 4)
    cupula(M, 14 if fino else 5, .30 if fino else 1.4, fino)
    escape(M, 24 if fino else 6)
    if not fino:
        M.M = None
        return
    M.M = B
    aspa = lambda s0, s1, z0, z1, d, c, r=0.: M.loft([[(s0 + (s1 - s0) * .0, r, z0), (s0 + (s1 - s0) * .4, r + .022, z0), (s1, r, z0), (s0 + (s1 - s0) * .4, r - .022, z0)][::1 if z1 > z0 else -1], [(s0 + d, r, z1), (s0 + d + (s1 - s0) * .3, r + .012, z1), (s1 + d * .4, r, z1), (s0 + d + (s1 - s0) * .3, r - .012, z1)][::1 if z1 > z0 else -1]], c, LISO, tapa1=True, duro=20)
    aspa(5.80, 5.98, 1.38, 1.64, .03, "#dfe2e3")                          # antenas del lomo y de la panza
    aspa(8.58, 8.70, 1.14, 1.245, .03, NEGRO)
    aspa(2.55, 2.68, -.25, -.40, .03, "#dfe2e3")
    aspa(6.95, 7.12, -.45, -.56, .05, NEGRO)
    for lado in (1, -1):                                                  # las dos antenas de hoja en lo alto de la cola
        P = [(11.62, .03 * lado, 2.505), (12.12, .03 * lado, 2.505), (12.05, .22 * lado, 2.50), (11.80, .22 * lado, 2.50)]
        for dz, nn in ((.012, (0, 0, 1)), (-.012, (0, 0, -1))):
            M.poli([(a, b, c + dz) for a, b, c in P], "#cfc9bb" if dz > 0 else "#8f5a35", LISO, nn)
        M.quad(*[(a, b, c + d) for (a, b, c), d in ((P[3], -.012), (P[2], -.012), (P[2], .012), (P[3], .012))][::lado], "#b9ad98")
    M.torno((12.12, 0), [(.05, 2.70), (.05, 2.76), (.035, 2.80), (.03, 2.86)], "#8a4a34", LISO, 8, tapa1="#5a2420")      # luz de encima
    M.barra((1.16, 0, .43), (1.06, 0, .50), .012, "#7d8184", LISO, 5)
    M.barra((1.06, 0, .50), (.93, 0, .50), .011, "#7d8184", LISO, 5)
    M.M = None


def brazo(M, fino):
    """El soporte: un cajón de acero que sale casi derecho del césped y se tumba hacia el morro."""
    P0, P3 = np.array([-404.62, 365.75, .55]), np.array([-405.4, 362.0, 5.30])
    d = np.array([*uni((P3 - P0)[:2]), 0.])
    k = [(0., .55), (.04, .98), (.13, 1.38), (.29, 1.78), (.54, 2.18), (.86, 2.57), (1.22, 2.96), (1.62, 3.38), (2.2, 3.98), (2.9, 4.70), (3.62, 5.42)]
    largo = float(np.hypot(*(P3 - P0)[:2]))
    k = [(a * (largo - .12) / 3.62, z) for a, z in k]
    C = [P0 * [1, 1, 0] + d * a + [0, 0, z] for a, z in k]
    if not fino:
        C = [C[0], C[3], C[5], C[-1]]
    n = len(C)
    esc = [1 - .50 * (i / (n - 1)) ** .85 for i in range(n)]
    g = .42, .37
    M.barrido(C, [(-g[1], -g[0]), (g[1], -g[0]), (g[1], g[0]), (-g[1], g[0])], ACERO, HIERRO, arriba=-d * .3 + np.array([0, 0, 1.]) if False else (0, 0, 1) if False else tuple(-d), escala=esc, duro=35)
    if fino:
        q = B[:3, :3]
        M.caja(C[-1] + np.array([0, 0, .005]), q[:, 0] * .24, q[:, 1] * .22, q[:, 2] * .018, ACERO, HIERRO)
        M.caja(C[-1] + U2 * .11, q[:, 0] * .16, q[:, 1] * .14, q[:, 2] * .13, PLATA, LISO)


avion(p.casas, True)
arbol = p.casas.arbol()
dibujos(p.casas, arbol)
brazo(p.casas, True)
avion(p.lejos, False)
brazo(p.lejos, False)
W = lambda s, r, z: B[:3, :3] @ np.array([s, r, z], float) + B[:3, 3]
print("morro z %.2f  cola z %.2f  ala izq %.2f  der %.2f" % (W(0, 0, 0)[2], W(12.1, 0, 2.72)[2], W(6.8, -5.3, .5)[2], W(6.8, 5.3, .5)[2]))


# ---------------------------------------------------------------- la rotonda: loma de césped, bordillo azul y blanco, letras, olivos y farolas
C = (-405.6, 362.0)
VERDE, AZUL, ADOQUIN = "#6f9440", "#2a5cae", "#5fb4e6"
G_, M_ = p.piso, p.casas
datos, alto_en = loma(G_, C, 17.2, .15, 1.1, VERDE, seco="#97935a")
z_en = lambda x, y: alto_en(min(17.2, math.hypot(x - C[0], y - C[1])))
bordillo_redondo(G_, M_, C, 17.2, 17.45, .02, .20, AZUL)
corona(G_, C, 17.45, 18.80, .145, .085, ADOQUIN, ACERA, sem=6)
bordillo_redondo(G_, M_, C, 18.80, 19.05, -.05, .10, AZUL)
muro_curvo(p.lejos, C, 19.05, 0., .10, AZUL, HORMIGON, True, 32)

# BIENVENIDOS A SAN JAVIER, letra a letra por dentro del bordillo; se lee desde fuera, de norte a oeste
TXT, R_, A0, A1, LETRA = "BIENVENIDOS A SAN JAVIER", 16.75, 348.5, 298., "C:/Windows/Fonts/impact.ttf"
medidas = [texto(c, 1.25, LETRA)[2] if c != " " else .42 for c in TXT]
estira = (math.radians(A0 - A1) * R_ - .115 * (len(TXT) - 1)) / sum(medidas)
s = 0.
for c, w in zip(TXT, medidas):
    if c != " ":
        a = math.radians(A0) - (s + w * estira / 2) / R_
        n, u = np.array([math.sin(a), math.cos(a), 0]), np.array([-math.cos(a), math.sin(a), 0])
        letras(M_, c, 1.25, np.array([*C, 0]) + n * R_ + np.array([0, 0, .27 + 1.25 / 2]), u, n, .24, "#e6e9ea", "#c3c9cd", LISO, LETRA, resol=1, atras=True, estira=estira)
    s += w * estira + .115
print("letras: cada una al %.0f %% de su ancho" % (estira * 100))
for r, f_ in ((17.12, True), (16.62, False)):
    muro_curvo(M_, C, r, .10, .27, "#cfd2d3", HORMIGON, f_, 30, A1 - .6, A0 + .6)
corona(M_, C, 16.62, 17.12, .27, .27, "#d5d8d9", HORMIGON, 30, A1 - .6, A0 + .6)
for a0, a1, z0, z1, k in ((A1, A0, .27, 1.52, "#cfd4d8"),):               # de lejos, una banda clara
    muro_curvo(p.lejos, C, 17., z0, z1, k, LISO, True, 8, a0, a1)

# el cajón blanco con su placa
o, d = np.array([-411.3, 347.3]), rumbo(195)
e = np.array([-d[1], d[0]])
zb = z_en(*o)
M_.caja((*o, zb + .5), (*e * .625, 0), (*d * .5, 0), (0, 0, .5), "#dfe1e2", ENLUCIDO, quita=(5,))
M_.caja((*o, zb + 1.04), (*e * .705, 0), (*d * .58, 0), (0, 0, .04), "#9b9d9c", HORMIGON)
q = np.array([*o, zb + .62]) + np.array([*d, 0]) * .505
M_.caja(q, (*e * .20, 0), (*d * .008, 0), (0, 0, .175), "#33363a", LISO)

# las cuatro farolas altas de disco
for a in (57, 118, 248, 295):
    x, y = np.array(C) + rumbo(a) * 16.3
    zb = z_en(x, y)
    M_.torno((x, y), [(.20, zb - .1), (.20, zb + .05), (.105, zb + .12), (.065, zb + 11.0)], "#e9eaea", HIERRO, 10, duro=30)
    d = -rumbo(a)
    m = np.eye(4)
    m[:3, :3] = np.array([[*d, 0], [-d[1], d[0], 0], [0, 0, 1]]).T @ np.array([[math.cos(.2), 0, -math.sin(.2)], [0, 1, 0], [math.sin(.2), 0, math.cos(.2)]]).T
    m[:3, 3] = (x + d[0] * .25, y + d[1] * .25, zb + 11.05)
    M_.M = m
    M_.torno((0, 0), [(.02, -.07), (.30, -.05), (.41, .0), (.30, .055), (.02, .09)], "#3b444d", LISO, 14, duro=None)
    M_.M = None
    p.lejos.barra((x, y, zb), (x, y, zb + 11), .08, "#e9eaea", LISO, 3, tapas=False)
    p.lejos.caja((x + d[0] * .25, y + d[1] * .25, zb + 11.05), (*d * .4, 0), (-d[1] * .4, d[0] * .4, 0), (0, 0, .05), "#3b444d", LISO)
    p.choca.append((rect((x, y), .3, .3, 0), 11.))

# plantas y arcos de piedra: sitios y copas leídos en la foto aérea de 2025
OLIVOS = [(-403.0, 373.8, 3.7, 3.0), (-400.7, 373.2, 3.3, 2.5), (-397.0, 370.0, 4.2, 3.6), (-392.9, 364.0, 3.5, 2.8), (-394.2, 361.2, 4.3, 3.9), (-399.3, 352.3, 3.4, 2.8), (-406.6, 351.0, 3.9, 3.1), (-410.2, 350.5, 3.5, 2.8),
          (-414.0, 368.3, 4.2, 3.6), (-416.9, 366.8, 3.4, 2.7), (-414.5, 371.6, 3.0, 2.3)]
PALMAS = [(-414.6, 358.6, 2.2, 2.4), (-413.6, 357.2, 1.9, 2.2), (-408.6, 372.6, 2.2, 2.5), (-407.0, 373.3, 2.0, 2.3), (-397.9, 357.4, 2.2, 2.6), (-397.0, 358.6, 1.8, 2.1)]
p.plantas += [[x, y, h, c, "olivo", z_en(x, y) - .05] for x, y, h, c in OLIVOS] + [[x, y, h, c, "cica", z_en(x, y) - .03] for x, y, h, c in PALMAS]
for k, l in enumerate(([(-416.0, 360.9), (-414.0, 360.6), (-412.4, 358.6), (-411.7, 356.2), (-412.6, 354.2)], [(-409.6, 372.6), (-411.0, 371.2), (-410.4, 370.1), (-408.4, 369.9)], [(-397.0, 359.7), (-395.6, 359.3), (-394.7, 359.8)], [(-399.0, 355.6), (-398.8, 354.4), (-398.4, 353.9)])):
    piedras(M_, l, "#a89a83", semilla=k + 3, z=z_en)
p.quita.append(circulo(C, 17.4, 32))
p.meta["loma"] = datos
p.choca.append((rect((-404.6, 365.6), 1.2, 1.2, G), 5.))
p.choca.append((rect(o, 1.4, 1.1, 195), 2.))
for q in p.casas.l:                                                       # el plateado, con brillo de chapa
    k = (q[3][:, :3] == np.array(rgb(PLATA))[:3]).all(1) & (q[4][:, 0] == LISO)
    q[4][k, 2] = PLATEADO
p.guarda(sombra="rapido" not in A)

if "foto" in A:
    S = os.path.join(SITIOS, "mirar")
    p.escena()
    for k, v in enumerate(p.f["vistas"][:4]):
        if "todas" in A or k in (0, 1):
            p.foto(os.path.join(S, "av%d.jpg" % k), v["desde"], v["rumbo"], v["cabeceo"] + 6, 60, v["ojo"])
    # las dos fotos de referencia, desde la cámara que calcula postura2.py (ejes: hacia la cola, a la derecha del avión y arriba, desde el morro)
    with open(os.path.join(S, "postura2.json"), encoding="utf-8") as f:
        PO = json.load(f)
    for k, (an, al) in (("2023", (1200, 800)), ("2011", (1024, 744))):
        q = PO[k]
        E3 = np.array([-F0, R0, U]).T
        c = E3 @ np.array(q["camara"]) + B[:3, 3]
        g, h = math.radians(q["guina"]), math.radians(q["cabeceo"])
        p.foto(os.path.join(S, "av_ref_%s.jpg" % k), c, mira=c + E3 @ np.array([math.sin(g) * math.cos(h), math.cos(g) * math.cos(h), math.sin(h)]), campo=2 * math.degrees(math.atan(an / 2 / q["focal"])), tam=(an, al))
