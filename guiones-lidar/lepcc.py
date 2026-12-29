# -*- coding: utf-8 -*-
"""Descomprime los bloques LEPCC de una nube I3S de Esri. Escrito a partir de github.com/Esri/lepcc (Apache 2.0).

xyz(b) -> matriz n x 3 en float64, y el error máximo de cada eje
color(b) -> n x 3 en uint8     ·     intensidad(b) -> n en uint16
"""
import struct

import numpy as np

_PESO = 1 << np.arange(32, dtype=np.uint64)


def _bits(b, i, n, k):
    """n enteros de k bits seguidos, el bit bajo primero."""
    m = (n * k + 7) // 8
    v = np.unpackbits(np.frombuffer(b, np.uint8, m, i), bitorder="little")[:n * k].reshape(n, k)
    return (v * _PESO[:k]).sum(1).astype(np.int64), i + m


def enteros(b, i):
    """BitStuffer2::Decode (versión 3). Devuelve (valores, posición siguiente)."""
    c = b[i]
    i += 1
    a = c >> 6
    nb = 4 if a == 0 else 3 - a
    k = c & 31
    n = int.from_bytes(b[i:i + nb], "little")
    i += nb
    if not c & 32:
        if k == 0:
            return np.zeros(n, np.int64), i
        return _bits(b, i, n, k)
    m = b[i] - 1
    i += 1
    tabla, i = _bits(b, i, m, k)
    j, i = _bits(b, i, n, int(m).bit_length())
    return np.r_[0, tabla][j], i


def tramos(b, i):
    minimos, i = enteros(b, i)
    sale = []
    for m in minimos:
        v, i = enteros(b, i)
        sale.append(v + m)
    return (np.concatenate(sale) if sale else np.zeros(0, np.int64)), i


def fletcher32(b):
    """Suma de control del original (palabras de 16 bits, el byte alto primero)."""
    n = len(b)
    w = np.frombuffer(b, ">u2", n // 2).astype(np.uint64)
    if n & 1:
        w = np.r_[w, np.uint64(b[-1] << 8)]
    s1 = s2 = 0xffff
    for k in range(0, len(w), 359):
        p = w[k:k + 359]
        c = np.cumsum(p) + np.uint64(s1)
        s2 = int(s2 + c.sum())
        s1 = int(c[-1])
        s1 = (s1 & 0xffff) + (s1 >> 16)
        s2 = (s2 & 0xffff) + (s2 >> 16)
    s1 = (s1 & 0xffff) + (s1 >> 16)
    s2 = (s2 & 0xffff) + (s2 >> 16)
    return (s2 << 16) | s1


def xyz(b, comprueba=False):
    if b[:10] != b"LEPCC     ":
        raise ValueError("no es un bloque LEPCC de xyz: %r" % b[:16])
    suma = struct.unpack_from("<I", b, 12)[0]
    tam, *r = struct.unpack_from("<q9dII", b, 16)
    bajo, alto, err, n = np.array(r[:3]), np.array(r[3:6]), np.array(r[6:9]), r[9]
    if comprueba and fletcher32(b[16:tam]) != suma:
        raise ValueError("la suma de control no cuadra")
    i = 104
    dy, i = tramos(b, i)
    fila, i = tramos(b, i)
    dx, i = tramos(b, i)
    z, i = tramos(b, i)
    if i != tam or len(dx) != n or len(z) != n or fila.sum() != n:
        raise ValueError("bloque mal leído: %d de %d bytes, %d puntos de %d" % (i, tam, len(dx), n))
    iy = np.repeat(np.cumsum(dy), fila)
    c = np.cumsum(dx)
    ini = np.r_[0, np.cumsum(fila)[:-1]]
    ix = c - np.repeat(np.where(ini > 0, c[ini - 1], 0), fila)
    p = bajo + np.c_[ix, iy, z] * (2 * err)
    return np.minimum(p, alto), err
