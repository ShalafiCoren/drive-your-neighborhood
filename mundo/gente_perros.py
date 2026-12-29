# -*- coding: utf-8 -*-
"""Los perros del barrio: el paso y la espera, hechos a mano para sus medidas (Rocketbox los da sin ninguna animacion). Lo usa haz_gente.py.
Cada postura son 32 giros y 32 sitios: lo que hay que hacerle a la malla en reposo, metros, mirando a +Y y con los pies en z = 0.
Las patas se resuelven en su plano: el pie que apoya va clavado al suelo a la velocidad del cuerpo, y de ahi salen el codo, la rodilla y el corvejon. La paletilla gira tambien, que es de donde saca el perro la zancada.
"""
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import numpy as np  # noqa: E402

OBRA = _RAIZ + "/bajado/gente/obra/"
HUESOS = ["Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Neck1", "Neck2", "Head", "EarR", "EarL", "L Clavicle", "L UpperArm", "L Forearm", "L Hand", "L Finger0", "R Clavicle", "R UpperArm", "R Forearm", "R Hand", "R Finger0",
          "L Thigh", "L Calf", "L Foot", "L Toe0", "R Thigh", "R Calf", "R Foot", "R Toe0", "Tail", "Tail1", "Tail2", "Tail3"]
PADRE = {"Spine": "Pelvis", "Spine1": "Spine", "Spine2": "Spine1", "Neck": "Spine2", "Neck1": "Neck", "Neck2": "Neck1", "Head": "Neck2", "EarR": "Head", "EarL": "Head", "Tail": "Spine", "Tail1": "Tail", "Tail2": "Tail1", "Tail3": "Tail2"}
for s in "LR":
    PADRE.update({s + " Clavicle": "Neck", s + " UpperArm": s + " Clavicle", s + " Forearm": s + " UpperArm", s + " Hand": s + " Forearm", s + " Finger0": s + " Hand", s + " Thigh": "Spine", s + " Calf": s + " Thigh", s + " Foot": s + " Calf", s + " Toe0": s + " Foot"})
I = {h: i for i, h in enumerate(HUESOS)}
# zancada (m), parte del ciclo en el suelo, lo que levanta el pie, cuando empieza a apoyar cada pata (vueltas), lo que sube y baja el cuerpo, donde pisa respecto a su reposo (mano, pie)
PASO = {"Dog_Beagle_01": dict(zancada=.52, suelo=.54, alza=.045, fase={"L F": .0, "R H": .02, "R F": .5, "L H": .52}, bote=.009, pisa=(-.02, .055), paletilla=.5, baja=.028, cana=.45),
        "Dog_GermanShepard_01": dict(zancada=.70, suelo=.62, alza=.065, fase={"L H": .0, "L F": .25, "R H": .5, "R F": .75}, bote=.010, pisa=(.01, .085), paletilla=.5, baja=.032, cana=.42)}
VUELTAS, CUADROS = 5, 24                                                      # el clip lleva cinco zancadas, para que la cabeza y la cola no se repitan en cada paso


def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def ang(v):
    """Angulo de un vector del plano (y, z), de +y hacia +z: el mismo sentido que rx."""
    return math.atan2(v[1], v[0])


def vuelta(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def suave(a, b, x):
    t = min(1., max(0., (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def dos(S, W, a, b, signo):
    """El punto del medio de dos huesos de largo a y b entre S y W, en el plano (y, z). signo: hacia que lado dobla."""
    d = W - S
    l = float(np.hypot(*d))
    m = min(l, (a + b) * .9995)
    c = max(-1., min(1., (a * a + m * m - b * b) / (2 * a * m)))
    h = ang(d) + signo * math.acos(c)
    return S + a * np.array([math.cos(h), math.sin(h)]), max(0., l - (a + b) * .9995)


class Perro:
    def __init__(self, nom):
        self.nom = nom
        d = np.load(OBRA + nom + ".npz")
        self.m = {k: d[k] for k in d.files if k != "huesos"}
        self.P = self.m["P0"].astype(float)
        self.c = PASO.get(nom)
        # los dedos van siempre a la altura que tienen en reposo cuando el pie apoya
        self.zpie = {q: self.P[I[q]][2] for q in ("L Finger0", "R Finger0", "L Toe0", "R Toe0")}

    def cuerpo(self, D, baja=0., en=None):
        """Sitios de los huesos del tronco con los giros D (dict hueso -> giro en el mundo; lo que falte copia a su padre)."""
        X, G = np.zeros((32, 3)), [None] * 32
        G[0], X[0] = D.get("Pelvis", np.eye(3)), (self.P[0] if en is None else np.asarray(en, float)) + [0, 0, -baja]
        for i, h in enumerate(HUESOS[1:], 1):
            p = I[PADRE[h]]
            G[i] = D[h] if h in D else G[p]
            X[i] = X[p] + G[p] @ (self.P[i] - self.P[p])
        return G, X

    def pata(self, G, X, lado, mano, pie, fi, dedo, extra=0.):
        """Resuelve una pata. pie = (y, z) de los dedos; fi = giro de la cana (mano o metatarso); dedo = giro de los dedos."""
        q = ["Clavicle", "UpperArm", "Forearm", "Hand", "Finger0"] if mano else [None, "Thigh", "Calf", "Foot", "Toe0"]
        n = [None if k is None else I[lado + " " + k] for k in q]
        P = self.P
        if mano:                                                             # la paletilla lleva el hombro hacia donde va el pie
            G[n[0]] = G[I["Neck"]] @ rx(extra)
            X[n[1]] = X[n[0]] + G[n[0]] @ (P[n[1]] - P[n[0]])
        S = X[n[1]][1:]
        c = P[n[4]][1:] - P[n[3]][1:]
        A = np.asarray(pie, float) - (rx(fi)[1:, 1:] @ c)                    # la muneca o el corvejon
        a, b = np.hypot(*(P[n[2]] - P[n[1]])[1:]), np.hypot(*(P[n[3]] - P[n[2]])[1:])
        M, corto = dos(S, A, a, b, -1 if mano else 1)
        t1 = vuelta(ang(M - S) - ang((P[n[2]] - P[n[1]])[1:]))
        t2 = vuelta(ang(A - M) - ang((P[n[3]] - P[n[2]])[1:]))
        for k, t in ((n[1], t1), (n[2], t2), (n[3], fi), (n[4], dedo)):
            G[k] = rx(t)
        X[n[2]] = X[n[1]] + G[n[1]] @ (P[n[2]] - P[n[1]])
        X[n[3]] = X[n[2]] + G[n[2]] @ (P[n[3]] - P[n[2]])
        X[n[4]] = X[n[3]] + G[n[3]] @ (P[n[4]] - P[n[3]])
        return corto

    def anda(self, u, w):
        """u = por donde va la zancada (vueltas); w = por donde va el clip entero (0 a 1)."""
        c, tau = self.c, 2 * math.pi
        trote = c["suelo"] < .58
        bote = c["bote"] * math.cos(2 * tau * u + (.6 if trote else 1.9))
        # la cabeza mira a un lado y a otro una vez por clip; el cuello acompana el paso; la cola se mueve a su aire
        mira = .42 * suave(.15, .24, w) * (1 - suave(.38, .46, w)) - .34 * suave(.62, .70, w) * (1 - suave(.84, .92, w))
        cola = (.30 + .10 * math.sin(tau * w)) * math.sin(tau * (11 if trote else 7) * w)
        gui = .045 * math.sin(tau * u)
        cab = .035 * math.sin(2 * tau * u + .8)
        D = {"Pelvis": rz(gui) @ ry(.02 * math.sin(tau * u + 1.2)), "Spine": rz(gui) @ ry(.02 * math.sin(tau * u + 1.2)), "Spine1": rz(gui * .2), "Spine2": rz(-gui * .7), "Neck": rz(-gui * .7) @ rx(-.01),
             "Neck1": rz(mira * .30) @ rx(-.05 + cab * .5), "Neck2": rz(mira * .62) @ rx(-.05 + cab * .4), "Head": rz(mira) @ rx(.02 - cab * .3)}
        for k, s in (("EarR", -1), ("EarL", 1)):
            D[k] = D["Head"] @ rx(.10 * math.sin(2 * tau * u - .6)) @ ry(s * (.05 + .06 * math.sin(2 * tau * u - 1.)))
        for i, k in enumerate(("Tail", "Tail1", "Tail2", "Tail3")):
            D[k] = D["Pelvis"] @ rz(cola * (.45 + .25 * i)) @ rx(.05 * math.sin(2 * tau * u - .5 * i))
        G, X = self.cuerpo(D, baja=-bote + c["baja"])
        L, d = c["zancada"], c["suelo"]
        mal = 0.
        for lado in "LR":
            for mano in (True, False):
                f = (u - c["fase"][lado + (" F" if mano else " H")]) % 1.
                n = I[lado + (" Finger0" if mano else " Toe0")]
                y0, z0 = self.P[n][1] + c["pisa"][0 if mano else 1], self.P[n][2]
                m = L * d / 2
                if f < d:                                                     # en el suelo: atras, a la velocidad del cuerpo
                    k = f / d
                    y, z = y0 + m - 2 * m * k, z0
                    fi = (c["cana"] * (1 - 2 * k) - c["cana"] * .9 * suave(.55, 1., k)) if mano else .24 * (1 - 2 * k) - .36 * suave(.60, 1., k)
                    dedo = 0. if k < .8 else -.35 * suave(.80, 1., k)
                    z += .012 * suave(.88, 1., k)
                else:                                                         # en el aire: sale plegado, y se estira antes de pisar
                    k = (f - d) / (1 - d)
                    e = k - math.sin(tau * k) / tau * .55                     # sale y llega sin tirones
                    y = y0 - m + 2 * m * e
                    z = z0 + c["alza"] * math.sin(math.pi * min(1., k * 1.04)) ** 1.15 * (1.15 if mano else 1.) + .012 * (1 - suave(0., .2, k))
                    a, b = (-1.9 * c["cana"], c["cana"]) if mano else (-.60, .24)
                    fi = a + (b - a) * suave(.35, .95, k) - (1.05 if mano else .45) * math.sin(math.pi * k) ** 1.3 * (1 - .45 * k)
                    dedo = -.35 + (.35 + .10) * suave(.45, .9, k) - .55 * math.sin(math.pi * k) * (1 - k * .6) - .10 * suave(.9, 1., k)
                extra = math.atan2(y - y0, .33 if self.nom.startswith("Dog_B") else .55) * c["paletilla"] if mano else 0.
                falta = self.pata(G, X, lado, mano, (y, z), fi, dedo, extra)
                mal = max(mal, falta if f < d * .9 else 0.)
        return np.array(G), X, mal

    def espera(self, w):
        """De pie, a ratos mirando a los lados, moviendo la cola."""
        tau = 2 * math.pi
        res = .5 - .5 * math.cos(tau * 4 * w)
        mira = .75 * suave(.08, .16, w) * (1 - suave(.34, .42, w)) - .60 * suave(.55, .62, w) * (1 - suave(.80, .88, w))
        alto = .12 * suave(.30, .40, w) * (1 - suave(.52, .60, w))
        cola = (.10 + .32 * suave(.36, .44, w) * (1 - suave(.60, .70, w)) + .22 * suave(.86, .92, w) * (1 - suave(.96, 1., w))) * math.sin(tau * 14 * w)
        D = {"Pelvis": np.eye(3), "Spine": np.eye(3), "Spine1": rx(.010 * res), "Spine2": rx(.016 * res), "Neck": np.eye(3), "Neck1": rz(mira * .25) @ rx(-.10 + alto * .5), "Neck2": rz(mira * .60) @ rx(-.08 + alto), "Head": rz(mira) @ rx(.04 + alto * .4)}
        oreja = .22 * math.exp(-((w - .47) / .008) ** 2)
        D["EarR"], D["EarL"] = D["Head"] @ ry(-.03 - oreja), D["Head"] @ ry(.03 + oreja * .3)
        for i, k in enumerate(("Tail", "Tail1", "Tail2", "Tail3")):
            D[k] = rz(cola * (.45 + .25 * i)) @ rx(.03 * res)
        G, X = self.cuerpo(D, baja=.004 - .003 * res)
        mal = 0
        for lado in "LR":
            for mano in (True, False):
                n = I[lado + (" Finger0" if mano else " Toe0")]
                mal += self.pata(G, X, lado, mano, self.P[n][1:], 0., 0., 0.)
        return np.array(G), X, mal

    def posa(self, G, X, k=0):
        """Puntos y normales de un nivel."""
        m, T = self.m, X - np.einsum("bij,bj->bi", G, self.P)
        h, w = m["h%d" % k], m["w%d" % k]
        p = np.einsum("vk,vkij,vj->vi", w, G[h], m["p%d" % k]) + np.einsum("vk,vki->vi", w, T[h])
        n = np.einsum("vk,vkij,vj->vi", w, G[h], m["n%d" % k])
        return p, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)

    def suela(self, k=1):
        """Que puntos son de los pies, por pata."""
        m = self.m
        return {q: np.nonzero(m["h%d" % k][:, 0] == I[q])[0] for q in ("L Finger0", "R Finger0", "L Toe0", "R Toe0")}

    def clip(self, que):
        """Todas las posturas de un movimiento: giros (n, 32, 3, 3), sitios (n, 32, 3) y metros que avanza."""
        n = VUELTAS * CUADROS if que == "anda" else 120
        S, r = self.suela(), []
        for i in range(n):
            G, X, mal = self.anda(i / CUADROS % 1., i / n) if que == "anda" else self.espera(i / n)
            r.append((G, X, mal))
        z = [min(self.posa(G, X, 1)[0][s, 2].min() for s in S.values()) for G, X, _ in r]
        baja = float(np.median(z))
        return np.array([q[0] for q in r]), np.array([q[1] for q in r]) - [0, 0, baja], (VUELTAS * self.c["zancada"] if que == "anda" else 0.), dict(corta=max(q[2] for q in r), suela=(np.array(z) - baja))


if __name__ == "__main__":
    for nom in PASO:
        p = Perro(nom)
        for que in ("anda", "espera"):
            G, X, m, o = p.clip(que)
            print(nom, que, len(G), "posturas, avanza %.2f m" % m, "| a la pata que menos llega le faltan %.1f mm" % (o["corta"] * 1000), "| suela mas baja, cm: %.1f a %.1f" % (o["suela"].min() * 100, o["suela"].max() * 100))
