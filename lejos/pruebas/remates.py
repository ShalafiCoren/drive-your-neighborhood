# -*- coding: utf-8 -*-
"""Ninguna pared puede salirse de lo que cabe en 16 bits: 128 m antes de la tesela y 512 en total. Si se sale, el juego pinta un triangulo de cientos de metros encima de las calles.
    python -I remates.py [CARPETA=mundo] [--rompe]      -> las teselas malas, y sale con 1. --rompe pega al tope una punta de una pared, para ver que la prueba sabe fallar"""
import json
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys

import numpy as np
sys.path[:0] = [_JUEGO + "/pipeline/lib"]
import pack  # noqa: E402
C = _RAIZ + "/mundo/"


def s16(b, c):
    b = np.asarray(b, "u1")
    n = len(b) // 2
    v = b[:n].astype("i4") | b[n:].astype("i4") << 8
    return ((v >> 1) ^ -(v & 1)).reshape(c, -1).T


def malas(base):
    r = {}
    for f in sorted(os.listdir(base + "anillo")):
        if not f.endswith(".pack"):
            continue
        m, A = pack.read_pack(base + "anillo/" + f)
        q = s16(A["m_p"], 4)
        if not len(q):
            continue
        e = (np.cumsum(q.reshape(-1, 2), 0) & 65535).reshape(-1, 4)      # las dos puntas, en 1/128 m
        if "--rompe" in sys.argv and f == "0_2.pack":                     # justo lo que hacia el fallo: una punta pegada al tope
            e[0, 0] = 0
        k = ((e < 40) | (e > 65495)).any(1)                               # a menos de 30 cm del tope: el grueso de la tapia ya da la vuelta
        l = np.hypot(*(q[:, 2:] / 128.).T)
        if k.any() or l.max() > 250:
            r[f[:-5]] = (int(k.sum()), float(l.max()))
    return r


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = [q for q in sys.argv[1:] if not q.startswith("--")]
    r = malas(C + (a[0] + "/" if a and a[0] != "mundo" else ""))
    print(len(r), "teselas con paredes que se salen")
    print(" ".join(r))
    print({k: v for k, v in list(r.items())[:12]})
    sys.exit(1 if r else 0)
