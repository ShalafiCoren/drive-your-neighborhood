# -*- coding: utf-8 -*-
"""Quien tiene la culpa de un tiron: el barrio en desarrollo (Vite) con el perfilador de Chrome. Se ejecuta como usuario normal.
python -I perfil_tirones.py [segundos de conducir=14]  ->  las tareas largas y, dentro de cada una, que funciones se llevan el tiempo"""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import json, sys, tempfile, time, collections
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding="utf-8")
S = float(sys.argv[1]) if len(sys.argv) > 1 else 14
URL = "http://127.0.0.1:5199/calle.html"
if len(sys.argv) > 2:                                                    # una version publicada (o «actual»), con su servidor
    import os, threading
    B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); sys.path.insert(0, _JUEGO + "/servidor")
    import servidor as SV
    SV.REGISTRO = B + "/registros/prueba/servidor3.log"; v = open(B + "/listo/actual.txt").read().strip() if sys.argv[2] == "actual" else sys.argv[2]
    s_ = SV.Servidor(0, listo=B + "/listo", version=v); threading.Thread(target=s_.serve_forever, daemon=True).start(); URL = "http://127.0.0.1:%d/" % s_.server_port; print(v)
with sync_playwright() as p, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
    n = p.chromium.launch_persistent_context(perfil, channel="chrome", headless=True, viewport={"width": 1600, "height": 900}, ignore_default_args=["--disable-gpu"], args=["--enable-gpu", "--mute-audio", "--use-angle=d3d11", "--force-high-performance-gpu"])
    g = n.new_page(); t0 = time.time(); g.goto(URL, wait_until="commit")
    while time.time() - t0 < 100:
        g.wait_for_timeout(100)
        try:
            if g.evaluate("!!(window.__app && __app.ui && __app.ui.el.dataset.pagina === 'portada')"): break
        except Exception: pass
    print("portada en %.1f s" % (time.time() - t0), flush=True)
    c = n.new_cdp_session(g); c.send("Profiler.enable"); c.send("Profiler.setSamplingInterval", {"interval": 1000}); c.send("Profiler.start")
    K = g.keyboard; K.press("Enter"); g.wait_for_timeout(100); K.down("KeyW"); g.wait_for_timeout(int(S * 1000 * .6)); K.up("KeyW"); K.down("KeyS"); g.wait_for_timeout(int(S * 400)); K.up("KeyS")
    P = c.send("Profiler.stop")["profile"]; n.close()
N = {q["id"]: q for q in P["nodes"]}; padre = {h: q["id"] for q in P["nodes"] for h in q.get("children") or []}
def nombre(i): f = N[i]["callFrame"]; return "%s (%s:%d:%d)" % (f["functionName"] or "anon", f["url"].split("/")[-1].split("?")[0], f["lineNumber"] + 1, f["columnNumber"] + 1)
def cadena(i):
    o = []
    while i in N: o.append(nombre(i)); i = padre.get(i)
    return o
# tramos seguidos sin «(idle)» ni «(program)» de mas de 60 ms
t = P["startTime"]; tr, act = [], None
for s, d in zip(P["samples"], P["timeDeltas"]):
    t += d; quieto = N[s]["callFrame"]["functionName"] in ("(idle)", "(program)")
    raiz = cadena(s)
    base = raiz[-2] if len(raiz) > 1 else ""
    if quieto: act = None; continue
    if act is None or t - act["fin"] > 4000: act = {"ini": t, "fin": t, "s": []}; tr.append(act)
    act["fin"] = t; act["s"].append((s, d))
tr = sorted([q for q in tr if q["fin"] - q["ini"] > 45000], key=lambda q: q["ini"] - q["fin"])
for q in tr[:7]:
    print("\n%.0f ms a los %.1f s" % ((q["fin"] - q["ini"]) / 1000, (q["ini"] - P["startTime"]) / 1e6)); yo, todo = collections.Counter(), collections.Counter()
    for s, d in q["s"]:
        yo[nombre(s)] += d
        for m in set(cadena(s)): todo[m] += d
    print("   propio:", *["%s %.0f" % (a, b / 1000) for a, b in yo.most_common(6)], sep="\n      "); print("   con lo de dentro:", *["%s %.0f" % (a, b / 1000) for a, b in todo.most_common(16)], sep="\n      ")
