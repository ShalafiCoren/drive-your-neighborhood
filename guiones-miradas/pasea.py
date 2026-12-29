# -*- coding: utf-8 -*-
"""Pasear por una calle en la vista publica de Apple y mirar a los lados, como lo haria una persona:
Chrome sin ventana, perfil vacio, sin cuenta. En cada parada abre la vista y gira la cabeza arrastrando con el raton de la pagina.

Sirve para VER y MEDIR, no para bajar en bloque. Va a mano: como mucho cuatro paradas cada vez; se miran, se escriben sus fichas y se
pide la tanda siguiente. Y nunca hay dos paseos a la vez en este ordenador (un cerrojo lo impide): el segundo espera su turno.
Las calles, en el orden del barrio (de oeste a este) y todas al mismo paso: ninguna casa se mira mas que otra.
Las capturas van a miradas/vistas/paseo/ y se vacian al cerrar las fichas (cierra.py). Nada de aqui entra en el juego ni en el panel.

Uso: pasea.py paradas.json CALLE [desde-hasta]        ej.: pasea.py paradas.json majahonda 5-8    (sin tramo: las cuatro primeras sin mirar)
     pasea.py paradas.json CALLE suelo [11,12]        calle adelante y hacia abajo, en una parada de cada cuatro (cuatro como mucho): pintura, farolas, senales
"""
import contextlib
import json
import math
import os
import random
import socket
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo
from mira_calle import E0, N0, RAIZ, desde, enlace
from playwright.sync_api import sync_playwright

ANCHO, ALTO = 1400, 1100
SAL = os.path.join(RAIZ, "vistas", "paseo")
TANDA = 4                          # paradas por vez
CABECEO, CABECEO_SUELO = 4.0, 12.0 # en el enlace, positivo es mirar hacia abajo (majahonda se miro con -4: se veia poco suelo)
PX_GRADO = 800 / 44.7              # medido: arrastrar despacio 800 px gira 44,7 grados


def dif(a, b):
    return (a - b + 180) % 360 - 180


@contextlib.contextmanager
def cerrojo():
    """Un solo paseo a la vez: se coge un puerto de esta maquina mientras dura (si el proceso muere, se suelta solo)."""
    s = socket.socket()
    avisa = True
    while True:
        try:
            s.bind(("127.0.0.1", 47811))
            break
        except OSError:
            if avisa:
                print("hay otro paseo en marcha; espero a que acabe", flush=True)
                avisa = False
            time.sleep(3)
    try:
        yield
    finally:
        s.close()


def quieta(pag, tope=9):
    """Espera a que la direccion deje de cambiar y dice hacia donde se mira."""
    antes = None
    for _ in range(tope):
        pag.wait_for_timeout(450)
        r = desde(pag.url) if "look-around" in pag.url else None
        if r and antes and r == antes:
            return r
        antes = r
    return antes


def gira(pag, r, hasta):
    """Arrastra la imagen (hacia la izquierda para mirar a la derecha) hasta mirar hacia `hasta`. Lee el rumbo y corrige."""
    for _ in range(4):
        falta = dif(hasta, r["rumbo"])
        if abs(falta) < 6:
            return r
        px = max(-62, min(62, falta)) * PX_GRADO
        x0 = ANCHO / 2 + px / 2
        pag.mouse.move(x0, 300)
        pag.wait_for_timeout(60)
        pag.mouse.down()
        for k in range(1, 31):
            pag.mouse.move(x0 - px * k / 30, 300)
            pag.wait_for_timeout(12)
        pag.wait_for_timeout(120)
        pag.mouse.up()
        pag.wait_for_timeout(900)
        r = quieta(pag) or r
    return r


def main():
    par = json.load(open(sys.argv[1], encoding="utf-8"))
    if len(sys.argv) < 3:
        raise SystemExit("di que calle toca")
    par = [p for p in par if p["n"].rsplit("_", 1)[0] == sys.argv[2]]
    if not par:
        raise SystemExit("no hay paradas de %r" % sys.argv[2])
    suelo = len(sys.argv) > 3 and sys.argv[3] == "suelo"
    if suelo and len(sys.argv) > 4:
        par = [p for p in par if str(int(p["n"][-3:])) in sys.argv[4].split(",")][:TANDA]
    elif suelo:
        k = max(4, math.ceil(len(par) / TANDA))
        par = par[::k]
    elif len(sys.argv) > 3:
        d, h = (sys.argv[3].split("-") * 2)[:2]
        par = [p for p in par if int(d) <= int(p["n"][-3:]) <= int(h)]
        if len(par) > TANDA:
            raise SystemExit("como mucho %d paradas cada vez: se miran, se escriben las fichas y se pide la tanda siguiente" % TANDA)
    os.makedirs(SAL, exist_ok=True)
    ind = os.path.join(SAL, "miradas.json")
    azar = random.Random()
    paradas_hechas = 0
    with cerrojo(), sync_playwright() as p:
        hechas = json.load(open(ind, encoding="utf-8")) if os.path.exists(ind) else {}       # dentro del cerrojo: leido antes, quien esperaba pisaba lo de otro
        nav = p.chromium.launch(channel="chrome", headless=True, args=["--mute-audio", "--window-name=barrio-miradas"])
        ctx = nav.new_context(viewport={"width": ANCHO, "height": ALTO}, locale="es-ES", timezone_id="Europe/Madrid")
        pag = ctx.new_page()
        for s in par:
            # a la derecha: rumbo + 60 y + 120; a la izquierda: + 240 y + 300
            quiero = [(t, (s["rumbo"] + g) % 360) for lado, t, g in (("d", "d1", 60), ("d", "d2", 120), ("i", "i1", 240), ("i", "i2", 300)) if lado in s["lados"]]
            # Donde solo hay casas a un lado, una mirada al otro cada dos paradas: arboles, acera, vallas.
            if len(s["lados"]) == 1 and int(s["n"][-3:]) % 2:
                quiero.append(("o", (s["rumbo"] + (270 if s["lados"] == ["d"] else 90)) % 360))
            if suelo:
                quiero = [("e", s["rumbo"])]
            # Se repiten las que quedaron mirando a otro lado
            quiero = [(t, h) for t, h in quiero if s["n"] + "_" + t not in hechas or (hechas[s["n"] + "_" + t] and abs(dif(h, hechas[s["n"] + "_" + t]["rumbo"])) > 20)]
            if not quiero:
                continue
            if paradas_hechas >= TANDA:
                print("hasta aqui esta tanda; la siguiente empieza en", s["n"], flush=True)
                break
            paradas_hechas += 1
            x, y = s["x"], s["y"]
            lat, lon = geo.a_geo(x + E0, y + N0)
            try:
                pag.goto(enlace(lat, lon, quiero[0][1], CABECEO_SUELO if suelo else CABECEO), wait_until="domcontentloaded", timeout=60000)
            except Exception as e:
                print(s["n"], "no abre", repr(e)[:100], flush=True)
                continue
            pag.wait_for_timeout(azar.randint(6000, 8500))
            r = quieta(pag)
            if not r:
                print(s["n"], "aqui no hay vista", flush=True)
                hechas[s["n"] + "_" + quiero[0][0]] = None
                json.dump(hechas, open(ind, "w", encoding="utf-8"), indent=0)
                continue
            for k, (t, h) in enumerate(quiero):
                if k:
                    r = gira(pag, r, h)
                    if abs(dif(h, r["rumbo"])) > 14:          # a veces la imagen no se deja arrastrar: se vuelve a abrir mirando hacia alli
                        la, lo = geo.a_geo(r["x"] + E0, r["y"] + N0)
                        pag.goto(enlace(la, lo, h, CABECEO_SUELO if suelo else CABECEO), wait_until="domcontentloaded", timeout=60000)
                        pag.wait_for_timeout(azar.randint(6000, 8000))
                        r = quieta(pag) or r
                    pag.wait_for_timeout(azar.randint(500, 1300))
                for vez in range(3):
                    f = pag.screenshot(type="jpeg", quality=88)
                    if len(f) > 90000:                    # una vista sin cargar es un gris liso y pesa muy poco
                        break
                    pag.wait_for_timeout(5000)
                    r = quieta(pag) or r
                else:
                    print(s["n"], t, "no ha llegado a cargar: se queda sin mirar", flush=True)
                    continue
                with open(os.path.join(SAL, s["n"] + "_" + t + ".jpg"), "wb") as h_:
                    h_.write(f)
                hechas[s["n"] + "_" + t] = dict(r, calle=s["calle"])
            json.dump(hechas, open(ind, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
            print(s["n"], r["x"], r["y"], "a %.1f m" % math.hypot(r["x"] - x, r["y"] - y), [round(hechas[s["n"] + "_" + t]["rumbo"]) for t, _ in quiero if hechas.get(s["n"] + "_" + t)], flush=True)
            pag.wait_for_timeout(azar.randint(1200, 3000))
        ctx.close()
        nav.close()
    print("FIN", flush=True)


if __name__ == "__main__":
    main()
