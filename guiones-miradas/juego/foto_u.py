# -*- coding: utf-8 -*-
"""Una foto de la version publicada desde el asiento del conductor, para el panel, y de paso si la tecla G pone la flecha a un sitio. Se ejecuta como usuario normal.
python -I foto_dentro.py SALIDA.png [x,y,rumbo[,segundos acelerando]]... [flecha | destino=Nombre]   ->  una foto por sitio, sin marcador"""
import json, os, sys, tempfile, threading, time
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding="utf-8")
B = _RAIZ; sys.path.insert(0, _JUEGO + "/servidor")
import servidor as S  # noqa: E402
S.REGISTRO = B + "/miradas/laminas/juego/servidor.log"; modo = sys.argv.pop(1); v = sys.argv.pop(1)
s = S.Servidor(0, listo=B + "/listo", version=v); threading.Thread(target=s.serve_forever, daemon=True).start()
sale, flecha = sys.argv[1], "flecha" in sys.argv[2:]
with sync_playwright() as p, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
    n = p.chromium.launch_persistent_context(perfil, channel="chrome", headless=True, viewport={"width": 1920, "height": 1080}, ignore_default_args=["--disable-gpu"], args=["--enable-gpu", "--mute-audio", "--force_high_performance_gpu"])
    g = n.new_page(); t0 = time.time(); g.goto("http://127.0.0.1:%d/" % s.server_port, wait_until="commit")
    while time.time() - t0 < 120:
        g.wait_for_timeout(100)
        try:
            if g.evaluate("!!(window.__app && __app.ui && __app.ui.el.dataset.pagina === 'portada')"): break
        except Exception: pass
    print(v, "portada en %.1f s" % (time.time() - t0)); g.keyboard.press("Enter"); g.wait_for_timeout(500)
    dst = next((a[8:] for a in sys.argv[2:] if a.startswith("destino=")), None)
    g.keyboard.press("KeyG"); g.wait_for_timeout(700)
    print("con la G:", g.evaluate("(() => { const D = __app.game.track.libre && __app.game.track.libre.destinos; return D ? JSON.stringify({ hay: D.lista.length, va: D.actual }) : 'no hay destinos'; })()")[:400])
    g.on("console", lambda m: print("consola", m.type, m.text[:300], flush=True) if m.type in ("error", "warning") else None)
    g.evaluate("__app.game.camera = 'cockpit'"); g.keyboard.press("KeyH"); g.wait_for_timeout(1500)
    def salta(x, y, r): g.evaluate("([x, y, r]) => { __app.game.camera = 'cockpit'; __app.game.body.place(y, x, r * Math.PI / 180, 0); }", [x, y, r]); g.wait_for_timeout(4000)
    def foto(n): g.screenshot(path=sale[:-4] + "_" + n + ".png"); print(n, flush=True)
    if modo == "quita":
        foto("q0"); g.evaluate("__app.game.track.libre.destinos.quita()"); g.wait_for_timeout(8000); foto("q1")
        g.keyboard.down("KeyW"); g.wait_for_timeout(4000); g.keyboard.up("KeyW"); foto("q2"); g.wait_for_timeout(6000); foto("q3")
    elif modo == "quita_salta":
        g.evaluate("__app.game.track.libre.destinos.quita()"); g.wait_for_timeout(1500); foto("x0")
        salta(489, -530, 127); foto("x1"); salta(539, -558, 123); foto("x2"); salta(1130, -735, 63); foto("x3")
    elif modo == "marcha_salta":
        for k, q in enumerate(((489, -530, 127), (539, -558, 123), (1130, -735, 63))):
            salta(*q); g.keyboard.down("KeyW"); g.wait_for_timeout(1200); foto("y%d" % k); g.keyboard.up("KeyW"); g.keyboard.down("KeyS"); g.wait_for_timeout(1500); g.keyboard.up("KeyS")
    else:
        for k, q in enumerate(((489, -530, 127), (539, -558, 123), (644, -624, 141), (1130, -735, 63))): salta(*q); foto("s%d" % k)
    n.close()
s.shutdown()
