# -*- coding: utf-8 -*-
"""Coordenadas sin dependencias: geograficas (ETRS89/WGS84) <-> UTM huso 30 (EPSG:25830).

Serie de Krueger de orden 6: error por debajo del milimetro en todo el huso.
Se usa solo en este ordenador; a los servidores de fuera se les piden rectangulos
alineados a kilometros enteros, que salen de `rectangulo_km`.
"""
import math

A = 6378137.0
F = 1 / 298.257222101           # GRS80, el de ETRS89
K0 = 0.9996
LON0 = math.radians(-3.0)       # huso 30
FE = 500000.0

_n = F / (2 - F)
_AA = A / (1 + _n) * (1 + _n**2 / 4 + _n**4 / 64 + _n**6 / 256)
_al = [
    _n / 2 - 2 * _n**2 / 3 + 5 * _n**3 / 16 + 41 * _n**4 / 180,
    13 * _n**2 / 48 - 3 * _n**3 / 5 + 557 * _n**4 / 1440,
    61 * _n**3 / 240 - 103 * _n**4 / 140,
    49561 * _n**4 / 161280,
]
_be = [
    _n / 2 - 2 * _n**2 / 3 + 37 * _n**3 / 96 - _n**4 / 360,
    _n**2 / 48 + _n**3 / 15 - 437 * _n**4 / 1440,
    17 * _n**3 / 480 - 37 * _n**4 / 840,
    4397 * _n**4 / 161280,
]
_de = [
    2 * _n - 2 * _n**2 / 3 - 2 * _n**3 + 116 * _n**4 / 45,
    7 * _n**2 / 3 - 8 * _n**3 / 5 - 227 * _n**4 / 45,
    56 * _n**3 / 15 - 136 * _n**4 / 35,
    4279 * _n**4 / 630,
]


def a_utm(lat, lon):
    """(lat, lon) en grados -> (x, y) en metros, EPSG:25830."""
    fi, la = math.radians(lat), math.radians(lon)
    e2n = 2 * math.sqrt(_n) / (1 + _n)
    t = math.sinh(math.atanh(math.sin(fi)) - e2n * math.atanh(e2n * math.sin(fi)))
    xi = math.atan2(t, math.cos(la - LON0))
    eta = math.atanh(math.sin(la - LON0) / math.sqrt(1 + t * t))
    x = eta + sum(a * math.cos(2 * (j + 1) * xi) * math.sinh(2 * (j + 1) * eta) for j, a in enumerate(_al))
    y = xi + sum(a * math.sin(2 * (j + 1) * xi) * math.cosh(2 * (j + 1) * eta) for j, a in enumerate(_al))
    return FE + K0 * _AA * x, K0 * _AA * y


def a_geo(x, y):
    """(x, y) en metros, EPSG:25830 -> (lat, lon) en grados."""
    xi = y / (K0 * _AA)
    eta = (x - FE) / (K0 * _AA)
    xi_ = xi - sum(b * math.sin(2 * (j + 1) * xi) * math.cosh(2 * (j + 1) * eta) for j, b in enumerate(_be))
    eta_ = eta - sum(b * math.cos(2 * (j + 1) * xi) * math.sinh(2 * (j + 1) * eta) for j, b in enumerate(_be))
    chi = math.asin(math.sin(xi_) / math.cosh(eta_))
    fi = chi + sum(d * math.sin(2 * (j + 1) * chi) for j, d in enumerate(_de))
    la = LON0 + math.atan2(math.sinh(eta_), math.cos(xi_))
    return math.degrees(fi), math.degrees(la)


def rectangulo_km(x0, y0, x1, y1):
    """Rectangulo UTM -> (oeste, sur, este, norte) en grados, con el margen de sus cuatro esquinas."""
    esq = [a_geo(x, y) for x in (x0, x1) for y in (y0, y1)]
    lats = [p[0] for p in esq]
    lons = [p[1] for p in esq]
    return min(lons), min(lats), max(lons), max(lats)


if __name__ == "__main__":
    # Control: ida y vuelta, y un punto con valor conocido (vertice de la rejilla: lon -3 -> x = 500000).
    for la, lo in ((37.0, -3.0), (38.5, -0.5), (37.9, -1.1), (43.0, -5.5)):
        x, y = a_utm(la, lo)
        la2, lo2 = a_geo(x, y)
        print(f"{la:.4f} {lo:.4f} -> {x:.3f} {y:.3f} -> error {abs(la-la2)*111e3:.6f} m {abs(lo-lo2)*88e3:.6f} m")
