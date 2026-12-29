# -*- coding: utf-8 -*-
"""Hoja de contacto: varias imagenes con su rotulo en una sola, para mirarlas con Read.

Uso: hoja.py SALIDA.jpg COLUMNAS ANCHO_CELDA imagen1[=rotulo] imagen2[=rotulo] ...
     hoja.py SALIDA.jpg COLUMNAS ANCHO_CELDA @lista.txt      (una por linea: ruta<TAB>rotulo)
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFile, ImageFont, ImageOps

ImageFile.LOAD_TRUNCATED_IMAGES = True      # algunas fotos del Catastro vienen cortadas en el ultimo byte


def fuente(t):
    for f in ("arialbd.ttf", "segoeuib.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(os.path.join(r"C:\Windows\Fonts", f), t)
        except OSError:
            pass
    return ImageFont.load_default()


def hoja(salida, columnas, ancho, cosas, proporcion=None, calidad=88):
    """cosas: lista de (ruta o Image, rotulo)."""
    im = []
    for r, t in cosas:
        try:
            i = r if isinstance(r, Image.Image) else ImageOps.exif_transpose(Image.open(r)).convert("RGB")
        except Exception as e:
            i = Image.new("RGB", (400, 300), (90, 0, 0))
            t = f"{t} [no se abre: {e}]"
        im.append((i, t))
    if proporcion is None:
        ps = sorted(i.height / i.width for i, _ in im)
        proporcion = ps[len(ps) // 2]
    alto = int(ancho * proporcion)
    tam = max(14, ancho // 26)
    fu = fuente(tam)
    pie = tam + 8
    filas = (len(im) + columnas - 1) // columnas
    h = Image.new("RGB", (columnas * (ancho + 6) + 6, filas * (alto + pie + 6) + 6), (28, 28, 28))
    d = ImageDraw.Draw(h)
    for k, (i, t) in enumerate(im):
        x = 6 + (k % columnas) * (ancho + 6)
        y = 6 + (k // columnas) * (alto + pie + 6)
        j = ImageOps.contain(i, (ancho, alto), Image.LANCZOS)
        h.paste(j, (x + (ancho - j.width) // 2, y + (alto - j.height) // 2))
        d.text((x + 3, y + alto + 2), t, font=fu, fill=(255, 235, 130))
    os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
    h.save(salida, quality=calidad)
    return h.size


if __name__ == "__main__":
    sal, col, an = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    ent = sys.argv[4:]
    if len(ent) == 1 and ent[0].startswith("@"):
        ent = [l.rstrip("\n").replace("\t", "=", 1) for l in open(ent[0][1:], encoding="utf-8") if l.strip()]
    cosas = []
    for e in ent:
        r, _, t = e.partition("=")
        cosas.append((r, t or os.path.splitext(os.path.basename(r))[0]))
    print(hoja(sal, col, an, cosas))
