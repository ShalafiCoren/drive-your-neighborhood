# -*- coding: utf-8 -*-
"""Los troncos contra los que choca el coche: los de los árboles que se pintan, en su sitio y con su grueso. Va DESPUÉS de haz_teselas.py, que es quien decide dónde está cada planta.

    python -I haz_troncos.py

Deja suelo\\troncos.pack: objetos (x y radio alto tipo) y la lista de tipos. Lo lee src/barrio/suelo.ts y lo pone detrás de los objetos de suelo.pack.
De cada planta se busca su dibujo (la misma cuenta que verde.ts), y de él el tronco a medio metro del suelo, que es donde da el parachoques: un pino torcido no choca en su raíz sino donde está su tronco."""
import gzip
import json
import os
import struct
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.environ.get("JUEGO_DIR", os.path.join(AQUI, "..", "..", "drive-your-tesla")), "pipeline", "lib"))      # el juego, en su repositorio
from pack import read_pack, write_pack  # noqa: E402
sys.path.insert(0, AQUI)
from haz_cosas import pon  # noqa: E402
from haz_suelo import Pisa  # noqa: E402

ALTURA, FINO = .5, .05                                          # m: a qué altura se mide, y el radio desde el que un tronco para un coche


def una(ruta, nombre):
    """Una sola lista de un paquete, sin leer lo demás."""
    with open(ruta, "rb") as f:
        n = struct.unpack("<I", f.read(8)[4:])[0]
        e = json.loads(f.read(n))["arrays"].get(nombre)
        if not e:
            return np.zeros(0, "f4")
        f.seek(8 + n + e["offset"])
        b = f.read(e["bytes"])
    return np.frombuffer(gzip.decompress(b) if e["codec"] == "gz" else b, "<f4")


def troncos(meta, palos):
    """-> de cada dibujo, (x, y, radio) de su tronco a ALTURA metros de su propio alto, o None."""
    s = []
    for v in meta["variantes"]:
        s.append(None)
        if v["modulo"] or not v["cortes"]:
            continue
        w = palos[v["palos"]:v["palos"] + v["cortes"][0]]
        P = np.array(v["lo"]) + np.array(v["size"]) * np.column_stack([w[:, 0] & 0xffff, w[:, 0] >> 16, w[:, 1] & 0xffff]) / 65535
        r, empieza = ((w[:, 1] >> 16) & 4095) * .00025, (w[:, 1] >> 31) == 1
        for j in range(1, len(w)):
            a, b = P[j - 1], P[j]
            if not empieza[j] and min(a[2], b[2]) <= ALTURA < max(a[2], b[2]):
                u = (ALTURA - a[2]) / (b[2] - a[2])
                q = (*(a[:2] + (b[:2] - a[:2]) * u), r[j - 1] + (r[j] - r[j - 1]) * u)
                if s[-1] is None or q[2] > s[-1][2]:
                    s[-1] = q
    return s


def main():
    meta, a = read_pack(os.path.join(AQUI, "plantas", "plantas.pack"))
    T, de = troncos(meta, a["palos"]), {int(k): v for k, v in meta["especies"].items()}
    with open(os.path.join(AQUI, "plantas", "especies.json"), encoding="utf-8") as f:
        nombre = {e["n"]: e["nombre"] for e in json.load(f)["especies"]}
    palmera = {n for n, k in nombre.items() if k in ("datilera", "canaria", "washingtonia")}
    S, cuenta = [], {}
    for n in sorted(os.listdir(os.path.join(AQUI, "teselas"))):
        if not n.endswith(".pack") or "cerca" in n:
            continue
        for x, y, z, alto, ancho, rumbo, e, _ in una(os.path.join(AQUI, "teselas", n), "verde").reshape(-1, 8).astype(float):
            V = de.get(int(e)) or []
            if not V or T[V[0]] is None:
                continue
            i = V[min(len(V) - 1, int((abs(np.sin(x * 12.9898 + y * 78.233) * 43758.5453) % 1) * len(V)))]      # la misma cuenta que verde.ts: qué dibujo le toca
            tx, ty, r = T[i]
            k, c, s = ancho / meta["variantes"][i]["ancho"], np.cos(rumbo), np.sin(rumbo)
            if r * k < FINO:
                continue
            S.append((x + (tx * c + ty * s) * k, y + (ty * c - tx * s) * k, r * k, z + min(alto * .9, 9), int(e) in palmera))
            cuenta[nombre[int(e)]] = cuenta.get(nombre[int(e)], 0) + 1
    # una planta mal puesta en medio de la calle no para un coche: el choque se quita, y se dice dónde está para que se quite también el dibujo
    S = np.array(S, float).reshape(-1, 5)
    en = Pisa(AQUI).borde(S[:, 0], S[:, 1]) < -.3
    if en.any():
        print("en la calzada, sin choque: " + "; ".join("(%.1f, %.1f)" % tuple(q[:2]) for q in S[en]))
    S = S[~en]
    f = os.path.join(AQUI, "suelo", "troncos.pack")
    write_pack(f + ".nuevo", dict(tipos=["arbol", "palmera"]), dict(objetos=S.astype("f4")), gz=True)
    pon(f + ".nuevo", f)
    print("troncos: %d (%s)" % (len(S), ", ".join("%s %d" % q for q in sorted(cuenta.items(), key=lambda q: -q[1]))))


if __name__ == "__main__":
    main()
