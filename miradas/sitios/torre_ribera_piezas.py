# -*- coding: utf-8 -*-
"""Piezas comunes de las seis torres del paseo de La Ribera. Cada torre tiene su guion: torre_ribera_1.py … torre_ribera_6.py
Todo en metros del mapa. En las caras: x a lo largo de la linea, d hacia dentro (negativo sale), z desde el suelo."""
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto

SITIOS = _RAIZ + "/datos/sitios"


def r2(v):
    return round(v + 0.0, 2)


def aerea(x0, y1, escala, dx, dy):
    """De pixeles de la lamina aerea (esquina de arriba x0, y1; escala en px por metro) a metros del mapa, quitando lo que la foto corre el tejado (dx, dy)."""
    return lambda px, py: [r2(x0 + px / escala - dx), r2(y1 - py / escala - dy)]


def largo(a, b):
    return math.dist(a, b)


def pisos(z0, alto, n):
    """Cota del suelo de cada piso."""
    return [r2(z0 + alto * k) for k in range(n)]


def terraza(x0, x1, vuelo, fondo, zs, techo=None, canto=.25, baranda=1.0, puerta=None, cierra=(), color="canto", c_baranda="baranda", c_puerta="cristal", peto=None):
    """Una columna de terrazas: losa que sale `vuelo` y entra `fondo`, barandilla, puerta de cristal al fondo. `techo`: cota de la losa que tapa la ultima.
    `cierra`: pisos (0 es el primero) cerrados con cristalera blanca. `peto`: (alto, color) si delante lleva obra y no solo barrotes."""
    o = []
    for k, z in enumerate(zs):
        o.append({"que": "cuerpo", "x": [r2(x0), r2(x1)], "d": [-vuelo, fondo], "z": [r2(z - canto), z], "color": color})
        if puerta:
            o.append({"que": "hueco", "tipo": "puerta", "x": [r2(puerta[0]), r2(puerta[1])], "d": fondo, "z": [r2(z + .05), r2(z + 2.2)], "color": c_puerta, "marco": "marco"})
        if k in cierra:
            o.append({"que": "hueco", "tipo": "cristalera", "x": [r2(x0 + .05), r2(x1 - .05)], "d": r2(-vuelo + .1), "z": [r2(z + baranda), r2(z + 2.45)], "color": "cristalera", "marco": "marco", "marco_ancho": .07})
        if peto:
            o.append({"que": "cuerpo", "x": [r2(x0), r2(x1)], "d": [-vuelo, r2(-vuelo + .12)], "z": [z, r2(z + peto[0])], "color": peto[1]})
        if baranda > (peto[0] if peto else 0):
            o.append({"que": "barandilla", "x": [r2(x0), r2(x1)], "d": r2(-vuelo + .05), "z": [r2(z + (peto[0] if peto else 0)), r2(z + baranda)], "color": c_baranda})
    if techo:
        o.append({"que": "cuerpo", "x": [r2(x0), r2(x1)], "d": [-vuelo, fondo], "z": [r2(techo - canto), techo], "color": color})
    return o


def ventanas(x0, x1, zs, alfeizar, alto, color="persiana", marco="recerco", ancho_marco=.1, d=0, tipo="ventana", **mas):
    return [dict({"que": "hueco", "tipo": tipo, "x": [r2(x0), r2(x1)], "d": d, "z": [r2(z + alfeizar), r2(z + alfeizar + alto)], "color": color, "marco": marco, "marco_ancho": ancho_marco}, **mas) for z in zs]


def pano(x0, x1, z0, z1, color, d=0, sale=.04, **mas):
    """Un trozo liso de pared de otro color o material."""
    return dict({"que": "cuerpo", "x": [r2(x0), r2(x1)], "d": [r2(d - sale), d], "z": [r2(z0), r2(z1)], "color": color}, **mas)


def recorta(piezas, L, m=1.4):
    """Lo que dobla la esquina se dibuja en la cara hasta 1,4 m fuera de la pared (la losa entera, con su forma, va en `bloque`)."""
    for q in piezas:
        if isinstance(q.get("x"), list):
            q["x"] = [r2(max(-m, q["x"][0])), r2(min(L + m, q["x"][1]))]
    return piezas


def texto(v, s=0):
    """JSON con una pieza por linea: se lee y ocupa poco."""
    j = lambda q: json.dumps(q, ensure_ascii=False, separators=(", ", ": "))
    e = " " * s
    if isinstance(v, dict) and len(j(v)) > 170:
        return "{\n" + ",\n".join("%s %s: %s" % (e, j(k), texto(q, s + 1)) for k, q in v.items()) + "\n" + e + "}"
    if isinstance(v, list) and v and isinstance(v[0], dict):
        return "[\n" + ",\n".join("%s %s" % (e, texto(q, s + 1)) for q in v) + "\n" + e + "]"
    return j(v)


def escribe(f):
    t = texto(f)
    assert json.loads(t) == json.loads(json.dumps(f)), "el texto no dice lo mismo"
    with open(os.path.join(SITIOS, f["id"] + ".json"), "w", encoding="utf-8") as h:
        h.write(t)
    print(f["id"], "escrita:", len(t) // 1024, "KB,", len(f.get("caras") or []), "caras,", sum(len(c["piezas"]) for c in f.get("caras") or []), "piezas")
