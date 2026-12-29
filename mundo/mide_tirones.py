# -*- coding: utf-8 -*-
"""Tirones de una versión publicada, como la abre quien juega: Chrome nuevo sin nada guardado. Necesita el servidor del juego (servidor/servidor.py), que no se publica. Se ejecuta como usuario normal.
python -I mide_tirones.py [version] [perfil]   (sin decirla, la de listo/actual.txt; con «perfil», qué funciones se llevan cada tirón)
Fases: portada, salir y acelerar, frenar, cámara de dentro, volver a fuera. De cada una: imágenes de más de 25 ms y qué se hacía."""
import json, os, sys, tempfile, threading, time
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding="utf-8")
BARRIO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
sys.path.insert(0, _JUEGO + "/servidor")
import servidor as S  # noqa: E402
S.REGISTRO = BARRIO + "/registros/prueba/servidor2.log"
PERFIL = "perfil" in sys.argv[1:]; ver = [a for a in sys.argv[1:] if a != "perfil"]
v = ver[0] if ver else open(BARRIO + "/listo/actual.txt").read().strip()
s = S.Servidor(0, listo=BARRIO + "/listo", version=v)
threading.Thread(target=s.serve_forever, daemon=True).start()
SONDA = open(_JUEGO + "/registros/barrio/sonda.js", encoding="utf-8").read()
with sync_playwright() as p, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
    n = p.chromium.launch_persistent_context(perfil, channel="chrome", headless=True, viewport={"width": 1920, "height": 1080}, ignore_default_args=["--disable-gpu"], args=["--enable-gpu", "--mute-audio", "--force_high_performance_gpu"])
    g = n.new_page(); t0 = time.time()
    g.goto("http://127.0.0.1:%d/" % s.server_port, wait_until="commit")
    while time.time() - t0 < 120:
        g.wait_for_timeout(100)
        try:
            if g.evaluate("!!(window.__app && __app.ui && __app.ui.el.dataset.pagina === 'portada')"): break
        except Exception: pass
    print(v, "portada en %.1f s" % (time.time() - t0)); g.evaluate(SONDA); fases = []
    if PERFIL:
        cdp = n.new_cdp_session(g); cdp.send("Profiler.enable"); cdp.send("Profiler.setSamplingInterval", {"interval": 1000}); cdp.send("Profiler.start"); cero = g.evaluate("performance.now() - __sonda.t0")
    def fase(nombre, haz, ms):
        a = g.evaluate("performance.now() - __sonda.t0"); haz(); g.wait_for_timeout(ms); fases.append((nombre, a, g.evaluate("performance.now() - __sonda.t0")))
    K = g.keyboard
    fase("portada", lambda: None, 1500)
    fase("salir y acelerar", lambda: (K.press("Enter"), g.wait_for_timeout(100), K.down("KeyW")), 6000)
    fase("frenar", lambda: (K.up("KeyW"), K.down("KeyS")), 1800); K.up("KeyS")
    for k in range(5): fase("cámara %d" % (k + 1), lambda: K.press("KeyC"), 1500)
    fase("volver a la calle (R)", lambda: K.press("KeyR"), 1500)
    fase("otro wrap (E)", lambda: K.press("KeyE"), 2500)
    fase("pausa y seguir", lambda: (K.press("Escape"), g.wait_for_timeout(900), K.press("Escape")), 1200)
    culpa = lambda a, b: ""
    if PERFIL:
        import collections
        F = cdp.send("Profiler.stop")["profile"]; N = {q["id"]: q for q in F["nodes"]}; padre = {h: q["id"] for q in F["nodes"] for h in q.get("children") or []}
        nombre_ = lambda i: "%s (%s:%d:%d)" % (N[i]["callFrame"]["functionName"] or "anon", N[i]["callFrame"]["url"].split("/")[-1].split("?")[0], N[i]["callFrame"]["lineNumber"] + 1, N[i]["callFrame"]["columnNumber"] + 1)
        T, t_ = [], F["startTime"]
        for i, d in zip(F["samples"], F["timeDeltas"]): t_ += d; T.append(((t_ - F["startTime"]) / 1000 + cero, i, d / 1000))
        def culpa(a, b):
            yo, todo = collections.Counter(), collections.Counter()
            for t, i, d in T:
                if a <= t < b:
                    yo[nombre_(i)] += d; vis = set()
                    while i in N:
                        if nombre_(i) not in vis: vis.add(nombre_(i)); todo[nombre_(i)] += d
                        i = padre.get(i)
            return "\n           propio: " + "; ".join("%s %.0f" % q for q in yo.most_common(6)) + "\n           con lo de dentro: " + "; ".join("%s %.0f" % q for q in todo.most_common(14))
    j = json.loads(g.evaluate("JSON.stringify({im: __sonda.im, de: __sonda.de.filter(q => q[2] >= 6 || /SINCRONA|tarea|tesela/.test(q[1]))})"))
    for nombre, a, b in fases:
        q = sorted(x[1] for x in j["im"] if a <= x[0] < b); m = [x for x in j["im"] if a <= x[0] < b and x[1] > 25]
        if not q: print(nombre, "sin imágenes"); continue
        print("%-24s %4d imágenes · mediana %.1f · 99 %% %.0f · peor %.0f · largas %d (%d ms perdidos)" % (nombre, len(q), q[len(q) // 2], q[int(len(q) * .99)], q[-1], len(m), sum(x[1] - 16.7 for x in m)))
        for x in sorted(m, key=lambda x: -x[1])[:5]:
            c = [d for d in j["de"] if x[0] - x[1] - 12 <= d[0] <= x[0] + 12]; print("      %5d ms: %.0f  " % (x[0], x[1]), "; ".join("%s %s ms %s" % (d[1], d[2], d[3]) for d in c)[:420], culpa(x[0] - x[1], x[0]) if x[1] > 60 else "")
    n.close()
s.shutdown()
