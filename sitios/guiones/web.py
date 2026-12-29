# -*- coding: utf-8 -*-
"""Mira una página pública sin ventana: captura y direcciones de sus fotos grandes. python -I web.py URL SALIDA.png [ancho alto] [--fotos]"""
import sys
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding="utf-8")
u, s = sys.argv[1:3]
n = [int(a) for a in sys.argv[3:] if a.isdigit()]
w, h = (n + [1400, 1000])[:2] if len(n) >= 2 else (1400, 1000)
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True, args=["--disable-gpu", "--mute-audio"])
    g = b.new_page(viewport={"width": w, "height": h}, locale="es-ES")
    try:
        g.goto(u, wait_until="domcontentloaded", timeout=45000)
    except Exception as e:
        print("AVISO", str(e)[:200])
    g.wait_for_timeout(2500)
    for t in ("Rechazar todo", "Rechazar", "Reject all", "No aceptar", "Continuar sin aceptar"):
        try:
            g.get_by_text(t, exact=True).first.click(timeout=700); g.wait_for_timeout(1200); break
        except Exception:
            pass
    g.screenshot(path=s)
    if "--fotos" in sys.argv:
        for q in g.evaluate("[...document.images].filter(i => i.naturalWidth > 300).map(i => i.naturalWidth + 'x' + i.naturalHeight + ' ' + (i.currentSrc || i.src) + ' | ' + (i.alt || ''))"):
            print(q[:400])
        print(g.title())
    b.close()
