# -*- coding: utf-8 -*-
"""Abre una versión del barrio como la abre quien juega (sin ventana), con el servidor del juego (servidor/servidor.py, que no se publica), sale a conducir con las teclas y mira que anda. Fotos en registros\\prueba. Se ejecuta como usuario normal."""
import json, os, sys, tempfile, threading, time
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding="utf-8")
BARRIO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
sys.path.insert(0, _JUEGO + "/servidor")
import servidor as S  # noqa: E402
REG = BARRIO + "/registros/prueba"
os.makedirs(REG, exist_ok=True)
S.REGISTRO = REG + "/servidor.log"
v = sys.argv[1]
s = S.Servidor(0, listo=BARRIO + "/listo", version=v)
threading.Thread(target=s.serve_forever, daemon=True).start()
fallos, avisos = [], []
def di(ok, que, *mas):
    print("  bien " if ok else "  MAL  ", que, *mas, flush=True)
    ok or fallos.append(que)
with sync_playwright() as p, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
    n = p.chromium.launch_persistent_context(perfil, channel="chrome", headless=True, viewport={"width": 1920, "height": 1080}, ignore_default_args=["--disable-gpu"], args=["--enable-gpu", "--mute-audio", "--force_high_performance_gpu"])
    g = n.new_page()
    g.on("pageerror", lambda e: avisos.append("ROTO " + str(e)[:500]))
    g.on("console", lambda m: avisos.append(m.type + ": " + m.text[:300]) if m.type == "error" else None)
    t0 = time.time()
    g.goto("http://127.0.0.1:%d/" % s.server_port, wait_until="commit")
    ok = False
    while time.time() - t0 < 120 and not ok:
        g.wait_for_timeout(250)
        try:
            ok = g.evaluate("!!(window.__app && __app.ui && __app.ui.el.dataset.pagina === 'portada')")
            if g.evaluate("window.__fail || ''"):
                break
        except Exception:
            pass
    di(ok, "llega a la portada", "en %.1f s" % (time.time() - t0), g.evaluate("window.__fail || ''"))
    if ok:
        g.wait_for_timeout(1500)
        g.screenshot(path=REG + "/1_portada.png")
        g.keyboard.press("Enter")
        g.wait_for_timeout(800)
        di(g.evaluate("__app.game.phase") == "drive", "sale a conducir", g.evaluate("__app.game.phase"))
        a = g.evaluate("[__app.game.car.x, __app.game.car.y]")
        g.screenshot(path=REG + "/2_salida.png")
        g.evaluate("(() => { const M = window.__saltos = []; let a = 0; const f = t => { requestAnimationFrame(f); if (a) M.push(t - a); a = t; }; requestAnimationFrame(f); })()")
        g.keyboard.down("KeyW")
        g.wait_for_timeout(3500)
        g.screenshot(path=REG + "/3_anda.png")
        g.keyboard.up("KeyW")
        b = g.evaluate("[__app.game.car.x, __app.game.car.y, __app.game.car.speed * 3.6]")
        di(abs(a[0] - b[0]) + abs(a[1] - b[1]) > 12, "anda", "%.0f m, a %.0f km/h" % (((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5, b[2]))
        g.keyboard.down("KeyS"); g.wait_for_timeout(2500); g.keyboard.up("KeyS")
        g.keyboard.press("KeyC"); g.keyboard.press("KeyC"); g.wait_for_timeout(1200); g.screenshot(path=REG + "/4_dentro.png")
        g.keyboard.press("KeyR"); g.wait_for_timeout(700)
        q = sorted(g.evaluate("window.__saltos"))
        print("   imágenes: mediana %.1f ms, 99 %% %.1f, peor %.0f · calle: %s · calidad %s · teselas %s, %s triángulos" % (q[len(q) // 2], q[int(len(q) * .99)], q[-1], g.evaluate("__app.game.hud.street"), g.evaluate("__app.settings.quality"), g.evaluate("__app.scene.parts.get('barrio').teselas.size"), g.evaluate("__app.scene.parts.get('barrio').triangles")))
    if ok:                                                               # la ayuda para los pequeños está en Ajustes, y apagada de serie
        try:
            g.keyboard.press("Escape"); g.wait_for_timeout(700); g.get_by_text("Ajustes", exact=True).first.click(timeout=15000); g.wait_for_timeout(900); g.screenshot(path=REG + "/5_ajustes.png")
            di(g.get_by_text("Ayuda para no salirse").first.is_visible() and not g.evaluate("!!__app.settings.carril"), "la ayuda está en Ajustes, apagada")
        except Exception as e: di(False, "la ayuda está en Ajustes", str(e)[:200])
    di(not g.evaluate("window.__fail || ''"), "sin averías", g.evaluate("window.__fail || ''")[:400])
    malos = [x for x in dict.fromkeys(avisos) if "404" not in x]
    di(not malos, "sin errores", *malos[:6])
    n.close()
s.shutdown()
print("no pasa: " + "; ".join(fallos) if fallos else "pasa")
sys.exit(1 if fallos else 0)
