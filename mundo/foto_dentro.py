# -*- coding: utf-8 -*-
"""Una foto de la version publicada desde el asiento del conductor, para el panel, y de paso si la tecla G pone la flecha a un sitio. Se ejecuta como usuario normal.
python -I foto_dentro.py SALIDA.png [x,y,rumbo[,segundos acelerando]]... [flecha | destino=Nombre]   ->  una foto por sitio, sin marcador"""
import json, os, sys, tempfile, threading, time
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding="utf-8")
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); sys.path.insert(0, _JUEGO + "/servidor")
import servidor as S  # noqa: E402
S.REGISTRO = B + "/registros/prueba/servidor4.log"; v = open(B + "/listo/actual.txt").read().strip()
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
    for k, q in enumerate([a for a in sys.argv[2:] if "," in a and "=" not in a] or [None]):
        if q:
            x, y, r, *mas = map(float, q.split(",")); g.evaluate("([x, y, r]) => { __app.game.camera = 'cockpit'; __app.game.body.place(y, x, r * Math.PI / 180, 0); }", [x, y, r]); g.wait_for_timeout(6000 if k == 0 else 4000)
        if dst: print("va a", g.evaluate("(n) => { const D = __app.game.track.libre.destinos, l = D.lista.find(q => q.nombre === n); if (l) D.elige(l.id); return JSON.stringify(D.actual); }", dst))
        elif not flecha: g.evaluate("__app.game.track.libre.destinos && __app.game.track.libre.destinos.quita()")
        g.evaluate("__app.game.camera = 'cockpit'")
        if k == 0: g.keyboard.press("KeyH")
        g.keyboard.down("KeyW"); g.wait_for_timeout(int(1000 * (mas[0] if q and mas else 1.2))); f = sale if k == 0 else sale[:-4] + "_%d.png" % (k + 1); g.screenshot(path=f); g.keyboard.up("KeyW"); g.keyboard.down("KeyS"); g.wait_for_timeout(1500); g.keyboard.up("KeyS")
        print("foto", f, g.evaluate("JSON.stringify([__app.game.car.x.toFixed(1), __app.game.car.y.toFixed(1)])"))
    n.close()
s.shutdown()
