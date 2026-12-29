# -*- coding: utf-8 -*-
"""La paleta del barrio: un nombre para cada pintura que se repite, con su color al sol y limpio de sombra (sRGB).

Las fichas llevan el nombre, no el numero: si un color hay que afinarlo, se cambia aqui y cambia en todas las casas.
Uso: paleta.py    ->  miradas/paleta.json y miradas/paleta.jpg
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PALETA = {
    # paredes
    "blanco": "#f1efe9", "blanco_roto": "#e9e4d9", "blanco_sucio": "#d6d1c6", "crema": "#ebe0c8", "vainilla": "#efe2b6", "beige": "#d2c1a4",
    "arena": "#c8ad85", "amarillo": "#e5c469", "albero": "#d8a64c", "ocre": "#c48b43", "naranja": "#d78a53", "salmon": "#dba88f",
    "rosa": "#d6a59c", "terracota": "#b86a4c", "rojo": "#a5382f", "rojo_ingles": "#8a4036", "granate": "#6a2a30",
    "marron_claro": "#a47e5f", "marron": "#785843", "marron_oscuro": "#493730",
    "gris_claro": "#cbcac6", "gris": "#9b9b98", "gris_oscuro": "#5f6163", "antracita": "#383c41", "negro": "#1f2022",
    "azul_claro": "#a3bfd6", "azul": "#3b66a6", "azul_oscuro": "#27406b", "verde_agua": "#93bcae", "verde": "#417c58", "verde_oscuro": "#234a39",
    # materiales
    "hormigon": "#b5b0a6", "bloque": "#c2bbad", "piedra_clara": "#cbbd9f", "piedra_dorada": "#b58d52", "piedra_gris": "#a39b90", "ladrillo": "#a9694f",
    "madera_clara": "#b88a58", "madera": "#875a38", "madera_oscura": "#573823", "brezo": "#7d6250", "canizo": "#b59a72",
    "azulejo_azul": "#a9b6cc", "cristal_mate": "#cfdad8", "lona_verde": "#2f6d50", "lona_blanca": "#dfe0dc", "galvanizado": "#a9adb0",
    "seto_artificial": "#5f8c48", "seto_artificial_oscuro": "#4b6a58", "celosia_verde": "#6d8f82", "pizarra": "#8c8d8a", "ladrillo_vario": "#c2967d",
    "salmon_claro": "#ebc5a4", "rosado": "#cfc0b6",
    # tejas
    "teja_marron": "#9b7f69", "teja_vieja": "#a08a6c", "teja_naranja": "#b38361", "teja_rojiza": "#b06c5b", "teja_clara": "#c99a72", "teja_roja": "#a8503f",
    # cubiertas planas
    "gres_rojo": "#a9604a", "grava": "#b9b3a7", "lamina_blanca": "#dcdad4",
}
FLORES = {"fucsia": "#c22a83", "morada": "#8d3f96", "roja": "#c2263a", "naranja": "#e07a35", "rosa": "#e79ab4", "blanca": "#f3f0e6", "amarilla": "#e8c63c"}


def hexa(c, si=None):
    """Nombre o #rrggbb -> #rrggbb. Un nombre que no esta en la paleta es un error, no un color por defecto."""
    if c is None:
        return si
    if isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c):
        return c.lower()
    if c in PALETA:
        return PALETA[c]
    if c in FLORES:
        return FLORES[c]
    raise KeyError("color que no esta en la paleta: %r" % (c,))


if __name__ == "__main__":
    import red
    from hoja import fuente
    from PIL import Image, ImageDraw
    json.dump({"colores": PALETA, "flores": FLORES}, open(os.path.join(red.RAIZ, "paleta.json"), "w", encoding="utf-8"), indent=1)
    todo = list(PALETA.items()) + [("flor " + k, v) for k, v in FLORES.items()]
    col, w, h = 8, 190, 92
    im = Image.new("RGB", (col * w, ((len(todo) + col - 1) // col) * h), (250, 250, 250))
    d = ImageDraw.Draw(im)
    for i, (n, c) in enumerate(todo):
        x, y = (i % col) * w, (i // col) * h
        d.rectangle([x + 4, y + 4, x + w - 5, y + h - 28], fill=c, outline=(120, 120, 120))
        d.text((x + 6, y + h - 25), n, font=fuente(17), fill=(10, 10, 10))
    im.save(os.path.join(red.RAIZ, "paleta.jpg"), quality=95)
    print(len(todo), im.size)
