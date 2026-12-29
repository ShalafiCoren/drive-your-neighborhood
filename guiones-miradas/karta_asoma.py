# -*- coding: utf-8 -*-
"""Visor publico de KartaView, sin cuenta: pincha en un recorrido del mapa y apunta que recorrido es, de que ano y cuantas fotos.

Uso: karta_asoma.py "lat,lon,zoom" x y SALIDA.png     (x, y: pixeles de la pantalla de 1600x1000)
El mapa se abre en un punto redondo, lejos del punto del encargo.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright

centro, x, y, salida = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
lat, lon, z = centro.split(",")
guardadas = []


def mira(r):
    if "api.kartaview.org" in r.url and "tiles" not in r.url:
        try:
            t = r.text()
        except Exception:
            t = ""
        guardadas.append((r.status, r.request.method, re.sub(r"(token|key)=[^&]+", r"\1=...", r.url), t))


with sync_playwright() as p:
    nav = p.chromium.launch(channel="chrome", headless=True, args=["--mute-audio"])
    ctx = nav.new_context(viewport={"width": 1600, "height": 1000}, locale="es-ES")
    pag = ctx.new_page()
    pag.on("response", mira)
    pag.goto(f"https://kartaview.org/map/@{lat},{lon},{z}z", wait_until="domcontentloaded", timeout=60000)
    pag.wait_for_timeout(9000)
    pag.mouse.click(x, y)
    pag.wait_for_timeout(9000)
    os.makedirs(os.path.dirname(salida), exist_ok=True)
    pag.screenshot(path=salida)
    print(pag.url)
    ctx.close()
    nav.close()
for i, (s, m, u, t) in enumerate(guardadas):
    print(s, m, u[:240])
    print("    ", len(t), t[:300].replace("\n", " "))
    with open(salida + f".{i}.json", "w", encoding="utf-8") as f:
        f.write(t)
