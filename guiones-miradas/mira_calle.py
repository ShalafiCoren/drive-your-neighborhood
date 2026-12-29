# -*- coding: utf-8 -*-
"""Mirar una calle en la vista de calle publica de Apple (maps.apple.com), como lo haria una persona:
Chrome sin ventana, perfil vacio, sin cuenta, una vista cada 9-14 s y con tope de vistas por sesion.

Sirve para VER y DESCRIBIR. Las capturas van a miradas/vistas/calle/<nombre>/ y se quitan cuando la ficha esta escrita.
No se bajan sus imagenes por debajo ni se usa ninguna interfaz de programas, y nada de aqui entra en el juego.
(Google Street View no se puede: a un navegador sin ventana le niega las imagenes, y no se rodea.)

Uso: mira_calle.py NOMBRE lista.json
  lista: [{"n": "01", "x": .., "y": .., "rumbo": .., "cabeceo": -4}, ...]     x, y en metros locales; rumbo 0 = norte, horario
         o con "a": [x, y] en vez de "rumbo": se mira hacia ese punto. Si la foto de verdad esta hecha unos metros mas alla,
         se corrige el rumbo desde donde esta y se vuelve a abrir. Los sitios vistos se guardan en panos.json para acertar a la primera.
"""
import base64
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import random
import re
import struct
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo
from playwright.sync_api import sync_playwright

RAIZ = _RAIZ + "/miradas"
E0, N0 = 693000, 4188000            # datos/origen.json
TOPE = 70


def enlace(lat, lon, rumbo, cabeceo):
    """El mismo enlace que da el boton «Compartir» de la pagina."""
    d = b"".join(bytes([(k << 3) | 1]) + struct.pack("<d", v) for k, v in ((1, lat), (2, lon), (3, 62.0), (4, rumbo), (5, cabeceo)))
    m = urllib.parse.quote(base64.b64encode(b"\x0a" + bytes([len(d)]) + d).decode())
    return "https://maps.apple.com/look-around?coordinate=%.5f,%.5f&name=calle&_mvs=%s" % (lat, lon, m)


def desde(u):
    """De donde esta hecha de verdad la foto (la pagina lo pone en su direccion)."""
    v = re.search(r"_mvs=([^&]+)", u)
    if not v:
        return None
    b = base64.b64decode(urllib.parse.unquote(v.group(1)))
    i, r = 2, {}
    while i + 9 <= len(b):
        r[b[i] >> 3] = struct.unpack("<d", b[i + 1:i + 9])[0]
        i += 9
    x, y = geo.a_utm(r[1], r[2])
    return {"x": round(x - E0, 2), "y": round(y - N0, 2), "rumbo": round(r.get(4, 0), 1), "cabeceo": round(r.get(5, 0), 1)}


def main():
    nombre, lista = sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8"))
    sal = os.path.join(RAIZ, "vistas", "calle", nombre)
    os.makedirs(sal, exist_ok=True)
    indice = os.path.join(sal, "vistas.json")
    fpan = os.path.join(RAIZ, "vistas", "calle", "panos.json")
    panos = json.load(open(fpan, encoding="utf-8")) if os.path.exists(fpan) else []
    hechas = json.load(open(indice, encoding="utf-8")) if os.path.exists(indice) else {}
    azar = random.Random()
    with sync_playwright() as p:
        nav = p.chromium.launch(channel="chrome", headless=True, args=["--mute-audio"])
        ctx = nav.new_context(viewport={"width": 1200, "height": 1150}, locale="es-ES", timezone_id="Europe/Madrid")
        pag = ctx.new_page()
        n = 0
        for v in lista:
            if n >= TOPE:
                print("tope de la sesion", flush=True)
                break
            f = os.path.join(sal, v["n"] + ".jpg")
            if os.path.exists(f):
                continue
            x, y = v["x"], v["y"]
            if math.hypot(x - 192.6, y + 226.5) < 12:     # nunca el punto del encargo
                x += 14
            if panos:
                c = min(panos, key=lambda q: math.hypot(q[0] - x, q[1] - y))
                if math.hypot(c[0] - x, c[1] - y) < 4.2:
                    x, y = c
            hacia = (lambda px, py: math.degrees(math.atan2(v["a"][0] - px, v["a"][1] - py)) % 360) if "a" in v else (lambda px, py: float(v["rumbo"]))
            rumbo, real = hacia(x, y), None
            for vuelta in range(2):
                lat, lon = geo.a_geo(x + E0, y + N0)
                try:
                    pag.goto(enlace(lat, lon, rumbo, float(v.get("cabeceo", -6))), wait_until="domcontentloaded", timeout=60000)
                except Exception as e:
                    print(v["n"], "no abre", repr(e)[:120], flush=True)
                    break
                pag.wait_for_timeout(azar.randint(7000, 9500))
                real = desde(pag.url) if "look-around" in pag.url else None
                if not real:
                    break
                if all(math.hypot(q[0] - real["x"], q[1] - real["y"]) > 0.8 for q in panos):
                    panos.append([real["x"], real["y"]])
                bien = hacia(real["x"], real["y"])
                if vuelta or abs((bien - rumbo + 180) % 360 - 180) < 7:
                    break
                x, y, rumbo = real["x"], real["y"], bien
            if not real:
                print(v["n"], "aqui no hay vista de calle", flush=True)
                hechas[v["n"]] = None
                continue
            pag.screenshot(path=f, type="jpeg", quality=90)
            hechas[v["n"]] = real
            n += 1
            print(v["n"], real, "a %.1f m de lo pedido" % math.hypot(real["x"] - x, real["y"] - y), flush=True)
            json.dump(hechas, open(indice, "w", encoding="utf-8"), indent=0)
            json.dump(panos, open(fpan, "w", encoding="utf-8"))
            pag.wait_for_timeout(azar.randint(1500, 4000))
        json.dump(hechas, open(indice, "w", encoding="utf-8"), indent=0)
        ctx.close()
        nav.close()


if __name__ == "__main__":
    main()
