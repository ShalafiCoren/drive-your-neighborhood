# -*- coding: utf-8 -*-
"""La version montada para la web (listo\\<version>), con un Chrome nuevo: el anillo carga, no se queja y se conduce por el.
    python -I publicada.py [version]        sin decirla, la de listo\\actual.txt; el Python tiene que llevar playwright
Deja registros/lejos/web_<n>.png y sale con 1 si algo va mal. Necesita el servidor del juego (servidor/servidor.py), que no se publica."""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys
import tempfile
import threading
import time

from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding="utf-8")
B = _RAIZ
sys.path.insert(0, _JUEGO + "/servidor")
import servidor as S  # noqa: E402
S.REGISTRO = B + "/lejos/pruebas/servidor.log"
v = sys.argv[1] if len(sys.argv) > 1 else open(B + "/listo/actual.txt").read().strip()
s = S.Servidor(0, listo=B + "/listo", version=v)
threading.Thread(target=s.serve_forever, daemon=True).start()
SITIOS = [("centro", None), ("molino", (2716, 233, 80)), ("autovia", (-735, 905, 215)), ("ribera", (628, -1262, 155)), ("base", (-780, -3703, 330))]
mal = []
with sync_playwright() as p, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
    n = p.chromium.launch_persistent_context(perfil, channel="chrome", headless=True, viewport={"width": 1280, "height": 720}, ignore_default_args=["--disable-gpu"], args=["--enable-gpu", "--mute-audio", "--force_high_performance_gpu"])
    g = n.new_page()
    dice = []
    g.on("console", lambda m: dice.append(m.type + ": " + m.text) if m.type in ("error", "warning") else None)
    g.on("pageerror", lambda e: dice.append("excepcion: " + str(e)))
    g.on("response", lambda r: dice.append("%d %s" % (r.status, r.url)) if r.status >= 400 else None)
    t0 = time.time()
    g.goto("http://127.0.0.1:%d/" % s.server_port, wait_until="commit")
    while time.time() - t0 < 150:
        g.wait_for_timeout(200)
        try:
            if g.evaluate("!!(window.__app && __app.ui && __app.ui.el.dataset.pagina === 'portada')"):
                break
        except Exception:
            pass
    print(v, "portada en %.1f s" % (time.time() - t0), flush=True)
    g.keyboard.press("Enter")
    for i, (nombre, q) in enumerate(SITIOS):
        if q:
            g.evaluate("([x,y,r])=>{__app.game.body.place(y,x,r*Math.PI/180,0)}", list(q))
        t1, e = time.time(), {}
        while time.time() - t1 < 45:
            g.wait_for_timeout(1000)
            e = g.evaluate("()=>{const a=__app.scene.parts.get('anillo'); return a?{lista:a.ready,teselas:a.teselas.size,pide:a.pide?.size??-1,mal:[...a.mal],hay:a.hay.size}:null}")
            if e and e["lista"] and e["teselas"] > 4 and e["pide"] == 0:
                break
        g.wait_for_timeout(2500)
        os.makedirs(_RAIZ + "/registros/lejos", exist_ok=True); g.screenshot(path=_RAIZ + "/registros/lejos/web_%s.png" % nombre)
        c = g.evaluate("()=>Object.keys(__app.game.body).slice(0,14).join(' ')")
        print("  %-8s en %.0f s: %s coche %s" % (nombre, time.time() - t1, e, c), flush=True)
        if not e or not e["lista"] or e["teselas"] < 5 or e["mal"]:
            mal.append(nombre)
    n.close()
print("\n".join(sorted(set(q[:260] for q in dice if "powerPreference" not in q))[:14]) or "consola limpia")
print("BIEN" if not mal else "MAL: " + ", ".join(mal), flush=True)
os._exit(1 if mal else 0)
