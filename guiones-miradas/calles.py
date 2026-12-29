# -*- coding: utf-8 -*-
"""Lo que hay entre las casas: de miradas/calles/<calle>.calle.json (escrito por quien mira, con hoja, s y t de las laminas de suelo.py)
a datos/calles/<calle>.json, ya en metros del mapa y con los colores en numeros.

Sitios: la vista de la calle y el Catastro no caen en el mismo punto (hasta metro y medio). Por eso cada farola se pone a la distancia medida
de SU tapia, y la tapia es la linea de la parcela, que es la que usa el juego («barrio-datos» ha encajado tambien la foto aerea a esa linea). Uso: calles.py [CALLE ...]"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alzado as A
import numpy as np
import red
from paleta import hexa

DE = os.path.join(red.RAIZ, "calles")
A_ = os.path.join(os.path.dirname(red.RAIZ), "datos", "calles")


def extremos(k, n, L):
    """Donde empieza y acaba la tapia en la regla de la vista (lo dice su ficha): lo que se sale de 0 y de L es lo que la vista va corrida a lo largo."""
    f = os.path.join(red.RAIZ, "fichas", k + ".json")
    if os.path.exists(f):
        t = ((json.load(open(f, encoding="utf-8")).get("frentes") or {}).get(n) or {}).get("tramos")
        if t and abs(t[0]["de"]) < 1 and abs(t[-1]["a"] - L) < 1:
            return t[0]["de"], t[-1]["a"]
    return 0.0, L


def frentes():
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    for k, v in b.items():
        for f in v["frentes"]:
            if f["da"]:
                (x0, y0), (x1, y1) = f["linea"]
                L = math.dist(*f["linea"])
                yield k, dict(f, extremos=extremos(k, f["nombre"], L)), (x0, y0), ((x1 - x0) / L, (y1 - y0) / L), L


F = list(frentes())


def al_juego(x, y):
    """De donde se vio a donde va en el juego: (x, y, finca, distancia a su tapia). Lo del otro lado de la calle se mueve lo mismo que la tapia de
    enfrente: asi el ancho de la calle es el que se ha medido."""
    m = None
    for k, f, p, u, L in F:
        n = (u[1], -u[0])
        e = A.mueve(*f["linea"])
        s = (x - p[0]) * u[0] + (y - p[1]) * u[1]
        d = (x - p[0]) * n[0] + (y - p[1]) * n[1] - e            # por fuera de la tapia de verdad
        if e and -14 <= d < 22 and -14 < s < L + 14 and (d >= -.5 or not 0 < s < L):       # delante de la tapia, o detras pero en un callejon
            c = max(0, -s, s - L) + abs(d) * .5
            if m is None or c < m[0]:
                a0, a1 = f["extremos"]
                m = (c, k, d, n, e, u, float(np.interp(s, [a0, a1], [-a0, L - a1])))
    if m is None:
        return round(x, 2), round(y, 2), None, None
    _, k, d, n, e, u, l = m
    return round(x - n[0] * e + u[0] * l, 2), round(y - n[1] * e + u[1] * l, 2), k, round(d, 2)


def colores(o):
    if isinstance(o, dict):
        return {k: (hexa(v) if k == "color" and isinstance(v, str) else colores(v)) for k, v in o.items()}
    return [colores(v) for v in o] if isinstance(o, list) else o


def main():
    os.makedirs(A_, exist_ok=True)
    pide = sys.argv[1:] or [f[:-11] for f in sorted(os.listdir(DE)) if f.endswith(".calle.json")]
    for c in pide:
        d = json.load(open(os.path.join(DE, c + ".calle.json"), encoding="utf-8"))
        ej = json.load(open(os.path.join(DE, c + "_ejes.json"), encoding="utf-8"))
        def pon(q, s="s", hoja="hoja"):
            if "mapa" in q:                                 # ya en metros del mapa
                return tuple(q["mapa"]) + (None, None, 0)
            if "foto" in q:                                 # medido en la vista, sin hoja: lo de la acera de otra calle
                return al_juego(*q["foto"]) + (0,)
            h = ej[q[hoja] - 1]
            (px, py), (ux, uy) = h["p"], h["u"]
            return al_juego(px + ux * q[s] - uy * q["t"], py + uy * q[s] + ux * q["t"]) + (math.degrees(math.atan2(ux, uy)) % 360,)

        def limpio(q):
            return {a: v for a, v in q.items() if a not in ("hoja", "s", "t", "hasta_hoja", "hasta_s", "mira", "mapa", "foto")}
        mob, suelo, arb = [], [], []
        for q in d.pop("cosas", []):
            gx, gy, k, dist, eje = pon(q)
            r = dict(limpio(q), x=gx, y=gy)
            if k:
                r.update(delante_de=k, a_la_tapia=dist)
            # rumbo: hacia donde mira. «calle» = hacia el eje; «largo» = a lo largo, en el sentido de las paradas; «contra» = al reves
            mira = q.get("mira", "calle")
            r["rumbo"] = round({"calle": (eje + (90 if q.get("t", 1) > 0 else -90)) % 360, "largo": eje, "contra": (eje + 180) % 360}.get(mira, mira if isinstance(mira, (int, float)) else 0), 1)
            mob.append(r)
        for q in d.pop("arboles", []):
            gx, gy, k, dist, _ = pon(q)
            arb.append(dict(limpio(q), x=gx, y=gy, a_la_tapia=dist))
        for q in d.pop("pintura", []):                      # de aqui a alli, por su centro
            a, b = pon(q), pon(q, "hasta_s", "hasta_hoja")
            suelo.append(dict(limpio(q), linea=[list(a[:2]), list(b[:2])]))
        for q in d.pop("parches", []):
            r = dict(limpio(q), que="parche", nota=q["que"])
            if q.get("esquinas"):                          # contorno de verdad: [hoja, s, t] de cada esquina
                r.pop("esquinas")
                r["poligono"] = [list(pon({"hoja": h, "s": s_, "t": t_})[:2]) for h, s_, t_ in q["esquinas"]]
            else:
                a = pon(q)
                r.update(x=a[0], y=a[1], rumbo=round(a[4], 1))
            suelo.append(r)
        d["suelo"], d["arboles"] = suelo, arb
        # Desde donde se ha mirado calle adelante: una captura del juego desde el mismo sitio se puede comparar de tu a tu
        d["miradores"], d["miradores_casas"] = [], []       # `miradores_casas`: de lado, hacia las tapias, para comparar casa por casa
        for n, v in sorted(A.miradas().items()):
            if n.rsplit("_", 2)[0] == c:
                x, y = al_juego(v["x"], v["y"])[:2]
                d["miradores" if n.endswith("_e") else "miradores_casas"].append({"n": n.split("_")[1] if n.endswith("_e") else n.split("_", 1)[1], "x": x, "y": y, "rumbo": round(v["rumbo"] - A.CONVERGENCIA, 1), "hacia_abajo": v["cabeceo"], "campo_horizontal": A.CAMPO, "sobre_el_asfalto": 2.21, "imagen": [1400, 1100]})
        d["cosas"] = mob
        s = os.path.join(A_, c + ".json")
        for k in ("miradores", "miradores_casas"):          # con las capturas ya vacias, los sitios desde los que se miro se guardan
            if not d[k] and os.path.exists(s):
                d[k] = json.load(open(s, encoding="utf-8")).get(k) or []
        with open(s + ".nuevo", "w", encoding="utf-8", newline="\n") as h:
            json.dump(colores(d), h, ensure_ascii=False, indent=1)
        os.replace(s + ".nuevo", s)
        print(c, len(mob), "cosas")


if __name__ == "__main__":
    main()
