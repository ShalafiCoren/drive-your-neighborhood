# -*- coding: utf-8 -*-
"""Posturas que Rocketbox no trae: tumbado en la toalla, sentado en la arena, en una silla de playa, con los brazos en jarras. Se calculan con las medidas de cada persona, para que apoye de verdad, y respiran.
Lo usa haz_gente.py. Espacio de cada persona: metros, mira a +Y, Z arriba, X su derecha. Tumbado: la cabeza hacia -Y, los pies hacia +Y.

    postura(per, base, 'tumba_a') -> R (posturas, 40, 3, 3), P (posturas, 3)      # 15 por segundo, en bucle
"""
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import numpy as np  # noqa: E402

sys.path.insert(0, _JUEGO + "/pipeline/ciudad")
import gente as G  # noqa: E402

I, CUERPO = G.I, G.CUERPO
DEDOS = {l: [CUERPO.index(q) for q in G.DEDOS if q[0] == l] for l in "LR"}
N = 96                                                                        # 6,4 s: dos respiraciones


def u(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


def marco(x, y):
    """Ejes con X exacto e Y lo mas cerca que se pueda de y."""
    x = u(x)
    z = u(np.cross(x, y))
    return np.stack([x, np.cross(z, x), z], 1)


def rot(eje, grados):
    e, a = u(eje), math.radians(grados)
    K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def dos(h, fin, a, b, polo):
    """Donde va el codo (o la rodilla) para que la mano (o el tobillo) llegue a fin, doblando hacia polo."""
    v = np.asarray(fin, float) - h
    d = float(np.clip(np.linalg.norm(v), abs(a - b) + .01, a + b - .002))
    e = u(v)
    w = u(np.asarray(polo, float) - e * (e @ polo))
    k = (a * a + d * d - b * b) / (2 * d)
    return h + e * k + w * math.sqrt(max(a * a - k * k, 0)), h + e * d


class Muneco:
    """Una persona a la que se le ponen los huesos uno a uno, del tronco a las puntas."""

    def __init__(self, per, base):
        self.per, self.R, self.p = per, base.copy(), np.zeros(3)
        self.base = base

    def sitio(self, h):
        """Donde esta un hueso ahora."""
        c, i = [], I[h]
        while i:
            c.append(i)
            i = I[G.PADRE[G.HUESOS[i]]]
        x = self.p.copy()
        for i in reversed(c):
            x = x + self.R[I[G.PADRE[G.HUESOS[i]]]] @ self.per["off"][i]
        return x

    def tronco(self, **k):
        """hueso = (arriba, frente). Las claviculas van con el pecho."""
        for h, (a, f) in k.items():
            self.R[I[h]] = marco(a, f)
        g = self.R[I["Spine2"]] @ self.base[I["Spine2"]].T
        for l in "LR":
            self.R[I[l + " Clavicle"]] = g @ self.base[I[l + " Clavicle"]]

    def brazo(self, l, fin, codo, dedos, palma, puno=None, hombro=0):
        """Muneca en fin, codo hacia `codo`, los dedos hacia `dedos` y la palma mirando a `palma`. hombro = grados que sube la clavicula."""
        if hombro:
            f = self.R[I["Spine2"]][:, 1]
            self.R[I[l + " Clavicle"]] = rot(f, hombro if l == "L" else -hombro) @ self.R[I[l + " Clavicle"]]
        h = self.sitio(l + " UpperArm")
        a, b = np.linalg.norm(self.per["off"][I[l + " Forearm"]]), np.linalg.norm(self.per["off"][I[l + " Hand"]])
        c, m = dos(h, fin, a, b, codo)
        bis = codo - u(m - h) * (np.asarray(codo, float) @ u(m - h))
        self.R[I[l + " UpperArm"]] = marco(c - h, bis)
        self.R[I[l + " Forearm"]] = marco(m - c, bis)
        v = self.R[I[l + " Hand"]].copy()
        n = marco(dedos, palma)
        self.R[I[l + " Hand"]] = n
        for i in DEDOS[l]:
            self.R[i] = n @ (self.base[I[l + " Hand"]].T @ self.base[i] if puno is None else puno[i])
        return v

    def pierna(self, l, fin, rodilla, punta, planta):
        """Tobillo en fin, rodilla hacia `rodilla`; el pie apunta a `punta` y su suela mira a `planta`."""
        h = self.sitio(l + " Thigh")
        a, b = np.linalg.norm(self.per["off"][I[l + " Calf"]]), np.linalg.norm(self.per["off"][I[l + " Foot"]])
        c, m = dos(h, fin, a, b, rodilla)
        bis = rodilla - u(m - h) * (np.asarray(rodilla, float) @ u(m - h))
        self.R[I[l + " Thigh"]] = marco(c - h, bis)
        self.R[I[l + " Calf"]] = marco(m - c, bis)
        self.R[I[l + " Foot"]] = marco(planta, punta)


def medidas(per):
    """Pierna y brazo de esta persona frente a los del que sirvio de modelo (un hombre de 1,80)."""
    L = lambda *h: sum(np.linalg.norm(per["off"][I[q]]) for q in h)  # noqa: E731
    return L("L Calf", "L Foot") / .797, L("L Forearm", "L Hand") / .537, L("Spine", "Spine1", "Spine2", "Neck", "Head") / .70


LADOS = (("L", -1), ("R", 1))


def _uno(per, base, que, t, como=0):
    """La postura `que` en el momento t (0 a 1 del bucle)."""
    m = Muneco(per, base)
    p, b, s = medidas(per)
    aire = .5 - .5 * math.cos(4 * math.pi * t)                                # dos respiraciones por bucle
    lento = math.sin(2 * math.pi * t)
    if que in ("tumba_a", "tumba_b"):
        m.p = np.array([0, 0, .115])
        q = .020 * aire
        ladea = (.10 if que == "tumba_a" else -.16) + .07 * lento
        m.tronco(Pelvis=((0, -1, .0), (0, 0, 1)), Spine=((0, -1, .03 + q), (0, 0, 1)), Spine1=((0, -1, .02 + q), (0, 0, 1)), Spine2=((0, -1, -.05 - q), (0, 0, 1)), Neck=((0, -1, .02), (ladea * .5, 0, 1)), Head=((0, -1, .10), (ladea, .10, 1)))
        for l, e in LADOS:
            if que == "tumba_a":
                m.brazo(l, (e * .40 * b, -.02, .055), np.array([e * .8, -.2, -.5]), (e * .18, 1, -.03), (-e * .25, 0, -1))
                m.pierna(l, (e * .15, .80 * p, .075), np.array([e * .25, 0, 1.]), (e * .55, .30, .80), (0, 1, -.25))
            else:
                m.brazo(l, (e * .085, -.80 * s, .070), np.array([e * 1., .25, -.25]), (-e * .9, -.45, .12), (0, .15, 1), hombro=18)
                if e < 0:
                    m.pierna(l, (e * .14, .80 * p, .075), np.array([e * .25, 0, 1.]), (e * .55, .30, .80), (0, 1, -.25))
                else:
                    m.pierna(l, (.12, (.44 + .006 * lento) * p, .085), np.array([.10 + .02 * lento, .1, 1.]), (.10, 1, .0), (0, 0, -1))
    elif que == "bocabajo":                                                   # su derecha queda hacia -X
        m.p = np.array([0, 0, .125])
        q = .015 * aire
        gira = 1.15 + .05 * lento
        m.tronco(Pelvis=((0, -1, .02), (0, 0, -1)), Spine=((0, -1, .02 + q), (0, 0, -1)), Spine1=((0, -1, .08 + q), (0, 0, -1)), Spine2=((0, -1, .12 + q), (0, .1, -1)), Neck=((0, -1, .10), (.6, 0, -1)), Head=((-.10, -1, .06), (gira, -.05, -.42)))
        for l, e in LADOS:
            e = -e
            m.brazo(l, (-e * .06, -.80 * s - .05 * (e > 0), .070 + .035 * (e > 0)), np.array([e * 1., .30, -.05]), (-e * 1., -.12, 0), (0, 0, -1), hombro=22)
            m.pierna(l, (e * .13, .79 * p, .115), np.array([e * .15, 0, -1.]), (e * .20, 1., -.22), (0, .22, 1))
    elif que == "suelo_a":                                                    # sentado, echado atras sobre las manos
        m.p = np.array([0, 0, .115])
        q = .02 * aire
        m.tronco(Pelvis=((0, -.52, .86), (0, .86, .52)), Spine=((0, -.50 + q, .87), (0, 1, .5)), Spine1=((0, -.44 + q, .90), (0, 1, .4)), Spine2=((0, -.30, .95), (0, 1, .3)), Neck=((.02 * lento, .16, .98), (.12 * lento, 1, 0)), Head=((.02 * lento, .02, 1), (.25 * lento, 1, -.06)))
        for l, e in LADOS:
            m.brazo(l, (e * .27, -.44 * b, .055), np.array([e * .45, -1., .0]), (e * .55, -.85, -.05), (0, -.1, -1), hombro=8)
            if e < 0:
                m.pierna(l, (e * .13, .80 * p, .080), np.array([e * .22, 0, 1.]), (e * .35, .35, .87), (0, 1, -.30))
            else:
                m.pierna(l, (.15, .52 * p, .088), np.array([.16 + .02 * lento, .2, 1.]), (.16, 1, 0), (0, 0, -1))
    elif que == "suelo_b":                                                    # las rodillas arriba y los brazos encima
        m.p = np.array([0, 0, .115])
        q = .02 * aire
        m.tronco(Pelvis=((0, -.36, .93), (0, .93, .36)), Spine=((0, -.12 + q, .99), (0, 1, .1)), Spine1=((0, .10 + q, .99), (0, 1, -.1)), Spine2=((0, .24, .97), (0, 1, -.24)), Neck=((.02 * lento, .34, .94), (.15 * lento, 1, -.3)), Head=((.02 * lento, .06, 1), (.32 * lento, 1, -.08)))
        for l, e in LADOS:
            m.pierna(l, (e * .13, .47 * p, .088), np.array([e * .20, .2, 1.]), (e * .20, 1, 0), (0, 0, -1))
        for l, e in LADOS:
            k = m.sitio(l + " Calf")
            m.brazo(l, k + [-e * .085, .10 * b, .045 + .012 * (e > 0)], np.array([e * .9, -.35, -.35]), (-e * .75, .62, -.30), (0, -.45, -.9))
    elif que == "suelo_c":                                                    # con las piernas cruzadas y las manos en las rodillas
        m.p = np.array([0, 0, .115])
        q = .02 * aire
        m.tronco(Pelvis=((0, -.26, .97), (0, .97, .26)), Spine=((0, -.06 + q, 1), (0, 1, .1)), Spine1=((0, .10 + q, .99), (0, 1, -.1)), Spine2=((0, .17, .98), (0, 1, -.17)), Neck=((0, .26, .96), (.12 * lento, 1, -.2)), Head=((0, .10, 1), (.28 * lento, 1, -.10)))
        for l, e in LADOS:
            m.pierna(l, (-e * .13, (.31 + .10 * (e > 0)) * p, .075), np.array([e * 1., .35, .16]), (-e * .55, .80, -.12), (-e * .62, -.42, -.66))
        for l, e in LADOS:
            k = m.sitio(l + " Calf")
            m.brazo(l, k + [-e * .035, -.075 * b, .085], np.array([e * .75, -.7, -.2]), (e * .22, .92, -.32), (0, -.25, -1))
    elif que == "silla_playa":                                                # silla baja: asiento a 0,27 m, respaldo caido 27 grados
        m.p = np.array([0, 0, .385])
        q = .02 * aire
        m.tronco(Pelvis=((0, -.42, .91), (0, .91, .42)), Spine=((0, -.44 + q, .90), (0, 1, .44)), Spine1=((0, -.42 + q, .91), (0, 1, .4)), Spine2=((0, -.38, .93), (0, 1, .36)), Neck=((.02 * lento, .02, 1), (.12 * lento, 1, .0)), Head=((.02 * lento, .05, 1), (.30 * lento, 1, -.05)))
        como %= 4                                                             # cada uno se sienta a su manera
        for l, e in LADOS:
            d = e if como < 3 else -e                                         # al de la cuarta, del reves que al de la primera
            apoya = lambda: m.brazo(l, (e * .285, .185 * b, .515), np.array([e * .35, -.8, -.6]), (-e * .04, 1, -.10), (0, -.1, -1))  # noqa: E731, B023
            if como == 1:                                                     # las piernas estiradas con los tobillos juntos, y las manos en el regazo
                m.brazo(l, (e * .055, .205 * b, .478 + .030 * (e > 0)), np.array([e * .9, -.5, -.3]), (-e * .80, .55, -.12), (0, -.15, -1))
                m.pierna(l, (e * .075 + .02, (.80 - .03 * (e > 0)) * p, .085 + .055 * (e > 0)), np.array([e * .15, .2, 1.]), (e * .30 + .1, .42, .85), (0, 1, -.40))
            elif como == 2:                                                   # una mano en la barriga, la otra en el brazo de la silla, y las rodillas hacia un lado
                if e > 0:
                    m.brazo(l, (.035, .165 * b, .600 + .006 * aire), np.array([.9, -.5, -.4]), (-.95, .25, .05), (.05, -1, -.1))
                else:
                    apoya()
                m.pierna(l, (.10 + e * .085, (.58 + .045 * e) * p, .088), np.array([.20 + e * .05, .3, 1.]), (.22 + e * .1, 1, 0), (0, 0, -1))
            elif como == 3:                                                   # un pie adelantado y el otro recogido, con una mano en el muslo
                if e < 0:
                    m.brazo(l, (e * .125, .300 * b, .505), np.array([e * .9, -.5, -.2]), (e * .05, 1, -.10), (0, -.12, -1))
                else:
                    apoya()
                m.pierna(l, (e * .16, (.62 + .13 * d) * p, .088), np.array([e * .16, .3, 1.]), (e * .22, 1, 0), (0, 0, -1))
            else:
                apoya()
                m.pierna(l, (e * (.15 + .012 * lento * e), (.62 + .05 * e) * p, .088), np.array([e * .12, .3, 1.]), (e * .18, 1, 0), (0, 0, -1))
    elif que == "jarras":                                                     # de pie, mirando al mar con los brazos en jarras
        m.p = np.array([.012 * lento, 0, .90 * p])
        q = .012 * aire
        m.tronco(Pelvis=((.03, .02, 1), (0, 1, 0)), Spine=((.02, -.05 + q, 1), (0, 1, 0)), Spine1=((0, -.08 + q, 1), (0, 1, 0)), Spine2=((-.02, -.03, 1), (0, 1, 0)), Neck=((0, .22, .97), (.10 * lento, 1, -.2)), Head=((0, .06, 1), (.30 * lento, 1, -.05)))
        alto = m.sitio("L Thigh")[2] + .135 * p
        for l, e in LADOS:
            m.brazo(l, (e * .185, -.012, alto), np.array([e * 1., -.42, -.05]), (-e * .30, .86, -.42), (-e * .85, -.35, -.2))
            m.pierna(l, (e * .155, .02 * e, .088), np.array([e * .18, 1., 0]), (e * .25, 1, 0), (0, 0, -1))
    return m.R, m.p


def postura(per, base, que, como=0):
    """R (N, 40, 3, 3) y P (N, 3), ya con lo mas bajo del cuerpo en el suelo."""
    R, P = zip(*[_uno(per, base, que, k / N, como) for k in range(N)])
    R, P = np.array(R), np.array(P)
    r, x = G.coloca(per, R[0], P[0])
    z = np.sort(G.piel(per, 1, r, x)[0][:, 2])
    P[:, 2] -= z[max(3, len(z) // 150)] if que != "silla_playa" else 0
    return R, P


TODAS = ["tumba_a", "tumba_b", "bocabajo", "suelo_a", "suelo_b", "suelo_c", "silla_playa", "jarras"]
