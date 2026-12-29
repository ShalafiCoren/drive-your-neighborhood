# -*- coding: utf-8 -*-
"""Abre una pagina en un Chrome sin ventana, con perfil vacio y sin cuenta, y saca una captura.

Uso: asoma.py URL SALIDA.png [--espera 6] [--ancho 1600] [--alto 1000] [--red patron] [--clic "texto"]...
`--red` apunta las direcciones que pide la pagina y casan con el patron (para saber de donde salen los datos).
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("url")
ap.add_argument("salida")
ap.add_argument("--espera", type=float, default=6)
ap.add_argument("--ancho", type=int, default=1600)
ap.add_argument("--alto", type=int, default=1000)
ap.add_argument("--red", default="")
ap.add_argument("--clic", action="append", default=[])
a = ap.parse_args()

vistas = []
with sync_playwright() as p:
    nav = p.chromium.launch(channel="chrome", headless=True,
                            args=["--use-angle=d3d11", "--ignore-gpu-blocklist", "--mute-audio"])
    ctx = nav.new_context(viewport={"width": a.ancho, "height": a.alto}, locale="es-ES",
                          permissions=[], timezone_id="Europe/Madrid")
    pag = ctx.new_page()
    if a.red:
        pag.on("response", lambda r: vistas.append((r.status, r.url)) if re.search(a.red, r.url) else None)
    try:
        pag.goto(a.url, wait_until="domcontentloaded", timeout=60000)
    except Exception as e:
        print("goto:", repr(e)[:200])
    pag.wait_for_timeout(3000)
    for t in a.clic:
        try:
            pag.get_by_text(t, exact=False).first.click(timeout=5000)
            print("clic:", t)
            pag.wait_for_timeout(1500)
        except Exception as e:
            print("sin clic:", t, repr(e)[:120])
    pag.wait_for_timeout(int(a.espera * 1000))
    os.makedirs(os.path.dirname(a.salida), exist_ok=True)
    pag.screenshot(path=a.salida)
    print("titulo:", pag.title(), "| url:", pag.url[:160])
    for s, u in vistas[:60]:
        print(s, re.sub(r"(access_token|token|key)=[^&]+", r"\1=...", u)[:220])
    ctx.close()
    nav.close()
