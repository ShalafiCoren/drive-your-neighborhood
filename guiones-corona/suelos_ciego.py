# -*- coding: utf-8 -*-
"""Examen a ciegas: sitios al azar que se miran en la foto sin saber qué dice la capa, y luego se comparan.

    python -I suelos_ciego.py saca SEMILLA [corona]     elige 160 sitios (30 en `urbano`, 130 en lo demás; sin base, pistas ni salinas) y hace las hojas ciego_1.jpg y ciego_2.jpg
    python -I suelos_ciego.py corrige FICHERO           el fichero lleva, por línea, «número uso [otro uso que también valdría]»; dice cuántas acierta y cuáles no"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
import json
import pickle
from collections import Counter
import coronas as Q
from suelos_apunta import CORTO
F = os.path.join(VER, "ciego_sitios.json")
FUERA = {"base_aerea", "pista", "salina"}


def capa():
    q = pickle.load(open(os.path.join(c.BAJADO, "limpio", "suelos_final.pkl"), "rb"))
    return q["k"], shapely.from_wkb(q["g"])


if __name__ == "__main__":
    k, G = capa()
    T = shapely.STRtree(G)
    if sys.argv[1] == "saca":
        g = np.random.default_rng(int(sys.argv[2]))
        cor = [int(v) for v in sys.argv[3].split(",")] if len(sys.argv) > 3 else [0, 1, 2, 3]
        S, nu, no = [], 0, 0
        while nu < 30 or no < 130:
            x, y = g.uniform(X0 + 40, X1 - 40), g.uniform(Y0 + 40, Y1 - 40)
            i = T.query(Point(x, y), predicate="within")
            if not len(i) or Q.corona_de(*c.tesela(x, y)) not in cor or k[i[0]][0] in FUERA:
                continue
            if k[i[0]][0] == "urbano":
                if nu >= 30:
                    continue
                nu += 1
            else:
                if no >= 130:
                    continue
                no += 1
            S.append([round(x, 1), round(y, 1)])
        o = g.permutation(len(S))
        S = [S[i] for i in o]
        c.guarda_json(F, S)
        for h in range(2):
            t, n = 160, 10
            im = np.zeros((8 * t, n * t, 3), np.uint8)
            for z in range(80):
                x, y = S[h * 80 + z]
                a = foto1(x - 32, y - 32, x + 32, y + 32, .4)
                cv2.drawMarker(a, (80, 80), (0, 255, 255), cv2.MARKER_CROSS, 14, 1)
                cv2.rectangle(a, (0, 0), (159, 159), (0, 0, 0), 1)
                cv2.putText(a, str(h * 80 + z), (3, 13), 0, .45, (0, 0, 0), 3, cv2.LINE_AA)
                cv2.putText(a, str(h * 80 + z), (3, 13), 0, .45, (0, 255, 255), 1, cv2.LINE_AA)
                im[z // n * t:z // n * t + t, z % n * t:z % n * t + t] = a
            print(guarda_img("ciego_%d.jpg" % (h + 1), im, 88))
    else:
        S = json.load(open(F, encoding="utf-8"))
        bien, mal, dudas, por = 0, [], 0, Counter()
        for l in open(sys.argv[2], encoding="utf-8"):
            l = l.split("#")[0].split()
            if len(l) < 2:
                continue
            n, us = int(l[0]), [CORTO.get(v, v) for v in l[1:]]
            x, y = S[n]
            i = T.query(Point(x, y), predicate="within")
            d = k[i[0]] if len(i) else ("mar", None)
            por[(us[0], d[0])] += 1
            if d[0] in us:
                bien += 1
                dudas += d[0] != us[0]
            else:
                # a menos de 3 m de un trozo que sí lo es: el borde, no el uso
                v = {k[j][0] for j in T.query(Point(x, y).buffer(3), predicate="intersects")}
                mal.append((n, x, y, "yo: " + us[0], "capa: %s %s" % (d[0], d[1] or ""), "a 3 m" if set(us) & v else ""))
        t = bien + len(mal)
        print("aciertos %d de %d = %.1f %% (de ellos, %d por la segunda opción); otros %d fallan pero están a menos de 3 m del uso bueno" % (bien, t, 100 * bien / t, dudas, sum(m[-1] != "" for m in mal)))
        for m in mal:
            print("  ", m)
        print(por.most_common(40))
