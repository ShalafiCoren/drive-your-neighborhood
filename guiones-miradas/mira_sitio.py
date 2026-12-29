# -*- coding: utf-8 -*-
"""Mirar un sitio conocido (una iglesia, un molino, una rotonda) en la vista de calle publica de Apple, desde donde se quiera y hacia el sitio.
Mismas reglas que pasea.py y el mismo cerrojo: Chrome sin ventana, perfil vacio, sin cuenta, a ritmo de persona, cuatro vistas como mucho cada vez,
nunca dos a la vez en este ordenador. Es para ver y medir: las capturas se borran al cerrar la ficha y no entran en el juego ni en el panel.

Uso: mira_sitio.py ID  X,Y>AX,AY[,cabeceo]  [X,Y>AX,AY…]        desde X,Y mirando hacia AX,AY (metros del mapa); cabeceo: positivo hacia abajo (4 si no se dice; -8 para una torre)
Sale: miradas/vistas/sitios/<ID>/<nn>.jpg (1400 x 1100, 75 grados de ancho, focal 912 px) y vistas.json con el sitio y el rumbo de verdad de cada una.
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo
from mira_calle import E0, N0, RAIZ, enlace
from pasea import ALTO, ANCHO, cerrojo, dif, quieta
from playwright.sync_api import sync_playwright


def main():
    ide, quiero = sys.argv[1], []
    for a in sys.argv[2:]:
        d, h = a.split(">")
        x, y = [float(v) for v in d.split(",")]
        h = [float(v) for v in h.split(",")]
        quiero.append((x, y, h[0], h[1], h[2] if len(h) > 2 else 4.0))
    if not 1 <= len(quiero) <= 4:
        raise SystemExit("de una a cuatro vistas cada vez")
    sal = os.path.join(RAIZ, "vistas", "sitios", ide)
    os.makedirs(sal, exist_ok=True)
    ind = os.path.join(sal, "vistas.json")
    azar = random.Random()
    with cerrojo(), sync_playwright() as p:
        hechas = json.load(open(ind, encoding="utf-8")) if os.path.exists(ind) else {}
        nav = p.chromium.launch(channel="chrome", headless=True, args=["--mute-audio", "--window-name=barrio-miradas"])
        ctx = nav.new_context(viewport={"width": ANCHO, "height": ALTO}, locale="es-ES", timezone_id="Europe/Madrid")
        pag = ctx.new_page()
        for x, y, ax, ay, cab in quiero:
            n = "%02d" % (len(hechas) + 1)
            r = None
            for vez in range(3):                                          # la foto de verdad suele estar unos metros mas alla: se corrige hacia donde se mira
                x0, y0 = (r["x"], r["y"]) if r else (x, y)
                rumbo = math.degrees(math.atan2(ax - x0, ay - y0)) % 360
                if r and abs(dif(rumbo, r["rumbo"])) < 7 and abs(r["cabeceo"] - cab) < 2:
                    break
                la, lo = geo.a_geo(x0 + E0, y0 + N0)
                try:
                    pag.goto(enlace(la, lo, rumbo, cab), wait_until="domcontentloaded", timeout=60000)
                except Exception as e:
                    print("no abre", repr(e)[:90], flush=True)
                    break
                pag.wait_for_timeout(azar.randint(6000, 8500))
                q = quieta(pag)
                if not q:
                    break
                r = q
            if not r:
                print("desde %.0f,%.0f no hay vista" % (x, y), flush=True)
                continue
            for vez in range(3):
                try:
                    f = pag.screenshot(type="jpeg", quality=88, timeout=90000)
                except Exception as e:                                     # la maquina va cargada: se espera y se repite
                    print("captura lenta", repr(e)[:60], flush=True)
                    f = b""
                if len(f) > 90000:
                    break
                pag.wait_for_timeout(5000)
            else:
                print("no ha llegado a cargar", flush=True)
                continue
            with open(os.path.join(sal, n + ".jpg"), "wb") as h_:
                h_.write(f)
            hechas[n] = dict(r, hacia=[ax, ay])
            json.dump(hechas, open(ind, "w", encoding="utf-8"), indent=0)
            print(n, "desde", r["x"], r["y"], "rumbo", r["rumbo"], "cabeceo", r["cabeceo"], "a %.1f m del sitio" % math.hypot(ax - r["x"], ay - r["y"]), flush=True)
            pag.wait_for_timeout(azar.randint(1500, 3500))
        ctx.close()
        nav.close()


if __name__ == "__main__":
    main()
