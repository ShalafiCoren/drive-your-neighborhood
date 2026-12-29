# -*- coding: utf-8 -*-
"""Dibuja una acera entera a partir de sus fichas, casa tras casa, sin ninguna foto. Es lo que se puede ensenar en el panel.
Uso: acera.py TROZO_DE_CALLE SALIDA.jpg [--ppm 42] [--filas 3] [--acera 0]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image

import ficha as F
import red
from tira import orden

Z0, Z1 = -.35, 4.9


def main():
    trozo, sal = sys.argv[1], sys.argv[2]
    v = lambda k, d: float(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
    ppm, filas = v("--ppm", 42), int(v("--filas", 3))
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    casas, off, antes = [], 0.0, None
    for q in orden(b, trozo)[int(v("--acera", 0))]:
        try:
            f = F.lee(q["ref"])
        except OSError:
            continue
        if q["f"] in (f.get("frentes") or {}):
            if antes:                                            # el callejon entre dos casas, con su ancho
                off += max(0.0, min(8.0, sum((a - c) * u for a, c, u in zip(q["p"], antes, q["u"]))))
            t = f["frentes"][q["f"]].get("tramos") or [{"de": 0.0, "a": q["L"]}]
            s0, s1 = t[0]["de"], t[-1]["a"]                      # de donde a donde se vio la tapia: se pone una casa tras otra, sin hueco
            casas.append((f, q, off - s0, off + s1 - s0))
            off, antes = off + s1 - s0, q["q"]
    im = F.cielo(int(off * ppm), int((Z1 - Z0) * ppm), ppm, Z0, Z1)
    for capa in ("antenas", "fondo", "detras", "tapia", "delante"):      # capa a capa: una planta puede pasar por delante de la casa de al lado
        for f, q, o, _ in casas:
            F.dibuja(f, q["f"], q["L"], ppm, z0=Z0, z1=Z1, margen=0.0, fr=q["fr"], limites=False, sobre=im, off=o, capas=(capa,))
    cortes, k = [0.0], 1                                         # se corta donde acaba una casa
    for f, q, o, fin in casas:
        if k < filas and fin >= off * k / filas:
            cortes.append(fin)
            k += 1
    cortes.append(off)
    W = int(max(b_ - a for a, b_ in zip(cortes, cortes[1:])) * ppm)
    r = Image.new("RGB", (W, filas * (im.height + 14) - 14), (24, 26, 30))
    for i, (a, b_) in enumerate(zip(cortes, cortes[1:])):
        t = im.crop((int(a * ppm), 0, int(b_ * ppm), im.height))
        r.paste(F.cielo(W, im.height, ppm, Z0, Z1), (0, i * (im.height + 14)))
        r.paste(t, (0, i * (im.height + 14)))
    r.save(sal, quality=92)
    print(len(casas), "casas", r.size)


if __name__ == "__main__":
    main()
