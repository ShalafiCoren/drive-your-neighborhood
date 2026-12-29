# -*- coding: utf-8 -*-
"""Recorta la foto aérea en metros locales. Uso: python -I recorte.py x0 y0 x1 y1 pixeles salida.jpg [carpeta lado px]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
from PIL import Image

_foto = None

def orto(x0, y0, x1, y1, ancho, *_):
    """La foto aérea como imagen de PIL."""
    global _foto
    import numpy as np
    from tiras import Foto
    _foto = _foto or Foto()
    alto = round(ancho * (y1 - y0) / (x1 - x0))
    k = max(1, round((x1 - x0) / ancho / .12))                    # si se pide más pequeña que la foto, se promedia
    X, Y = np.meshgrid(x0 + (np.arange(ancho * k) + .5) * (x1 - x0) / (ancho * k), y1 - (np.arange(alto * k) + .5) * (y1 - y0) / (alto * k))
    a = _foto.color(X, Y)
    if k > 1:
        a = a.reshape(alto, k, ancho, k, 3).mean((1, 3)).astype(np.uint8)
    return Image.fromarray(a[..., ::-1])

if __name__ == "__main__":
    a = [float(v) for v in sys.argv[1:5]]
    orto(*a, int(sys.argv[5]), *([sys.argv[7], int(sys.argv[8]), int(sys.argv[9])] if len(sys.argv) > 7 else [])).save(sys.argv[6], quality=90)
