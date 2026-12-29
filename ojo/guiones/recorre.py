# -*- coding: utf-8 -*-
"""El recorrido fijo de «ojo»: la versión publicada, vista desde el asiento, siempre en las mismas paradas y en los mismos tramos.
Solo mira: abre la versión en un Chrome sin ventana, coloca el coche, hace fotos y graba en tiempo real. No cambia ningún fichero del juego.

    python -I recorre.py VERSION RECORRIDO.json CARPETA [solo=P01,T2] [cuadra]
    (como usuario normal, con el turno de la tarjeta cogido)

RECORRIDO.json = { "paradas": [ { "n": "P01", "x", "y", "rumbo", "lados": ["i", "d"], "quieto": 1 } ], "tramos": [ { "n": "T1", "x", "y", "rumbo", "destino": "id", "s": 14 } ] }
    lados    además de la vista al frente, girando la cabeza a la izquierda o a la derecha
    quieto   además, segundo y medio de vídeo con el coche parado: lo que se mueva ahí sin ser gente, coche u hoja, parpadea
    cuadra   (solo para elegir paradas) lleva cada una al carril que diga el juego y apunta dónde ha quedado
Salen CARPETA/P01.jpg, P01_i.jpg, P01_d.jpg, y en CARPETA/crudo: *.h264 (30 por segundo, en tiempo real: un tirón se ve como un fotograma repetido) y *.json (cada imagen: ms, x, y, km/h, teselas, casas).
"""
import base64
import json
import math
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

ver, lista, sal = sys.argv[1], sys.argv[2], sys.argv[3]
solo = next((a[5:].split(",") for a in sys.argv[4:] if a.startswith("solo=")), None)
cuadra = "cuadra" in sys.argv[4:]
R = json.load(open(lista, encoding="utf-8"))
os.makedirs(sal + "/crudo", exist_ok=True)
S.REGISTRO = B + "/ojo/servidor.log"
s = S.Servidor(0, listo=B + "/listo", version=ver)
threading.Thread(target=s.serve_forever, daemon=True).start()

AYUDA = r"""
(() => {
  const A = window.__app, G = A.game, B = A.scene.parts.get('barrio');
  const N = A.scene.parts.get('anillo'), lejos = (k, c) => { const [x, y] = k.split('_').map(v => +v * 250); return Math.hypot(Math.max(x - c.x, c.x - x - 250, 0), Math.max(y - c.y, c.y - y - 250, 0)); };
  window.__falta = () => { const c = G.car; return [B.cercanas(c.x, c.y, 750).filter(k => !B.teselas.has(k) && !B.mal.has(k)).length, B.cercanas(c.x, c.y, 420).filter(k => { const t = B.teselas.get(k); return !t || t.cerca === 0 || t.cerca === 1; }).length, N ? [...N.hay].filter(k => lejos(k, c) < 520 && !N.teselas.has(k) && !N.mal.has(k)).length : 0]; };
  window.__mal = () => JSON.stringify([[...B.mal], N ? [...N.mal] : 'sin anillo', A.scene.missing ?? []]);
  window.__pon = (x, y, r) => { G.auto = false; G.camera = 'cockpit'; G.input.look.yaw = 0; G.input.look.pitch = 0; G.body.place(y, x, r * Math.PI / 180, 0); const D = G.track.libre.destinos; if (D) D.quita(); };
  let rec = null;
  window.__empieza = async (fps, ritmo) => {
    const c = document.querySelector('canvas'), W = c.width & ~1, H = c.height & ~1, conf = { codec: 'avc1.640033', width: W, height: H, bitrate: ritmo, framerate: fps, latencyMode: 'realtime', hardwareAcceleration: 'prefer-hardware', avc: { format: 'annexb' } };
    if (!(await VideoEncoder.isConfigSupported(conf)).supported) conf.hardwareAcceleration = 'prefer-software';
    const q = rec = { trozos: [], log: [], fallo: '', t0: 0, k: 0, ult: null, tarde: 0, W, H, hw: conf.hardwareAcceleration }; q.enc = new VideoEncoder({ output: t => { const b = new Uint8Array(t.byteLength); t.copyTo(b); q.trozos.push(b); }, error: e => { q.fallo = String(e); } }); q.enc.configure(conf);
    const mete = f => { if (q.enc.state !== 'configured') return; if (q.enc.encodeQueueSize > 12) { q.tarde++; return; } q.enc.encode(f, { keyFrame: q.k % (fps * 2) === 0 }); };
    const pinta = Object.getPrototypeOf(A).drawGame;
    A.drawGame = function (now) {
      pinta.call(A, now); if (rec !== q) return; const t = performance.now(); if (!q.t0) q.t0 = t; const ms = t - q.t0, k = Math.floor(ms * fps / 1000), car = G.car; let n = 0; for (const x of B.teselas.values()) if (x.cerca === 2) n++;
      q.log.push([+ms.toFixed(1), +car.x.toFixed(2), +car.y.toFixed(2), +(Math.hypot(car.vx, car.vy) * 3.6).toFixed(1), B.teselas.size, n]);
      if (k < q.k) return; while (q.ult && q.k < k) { const r = new VideoFrame(q.ult, { timestamp: Math.round(q.k * 1e6 / fps) }); mete(r); r.close(); q.k++; }
      q.k = k; const f = new VideoFrame(c, { timestamp: Math.round(k * 1e6 / fps) }); mete(f); q.ult?.close(); q.ult = f; q.k = k + 1;
    };
    return conf.hardwareAcceleration;
  };
  window.__acaba = async () => { const q = rec; rec = null; delete A.drawGame; await q.enc.flush(); q.enc.close(); q.ult?.close(); const l = q.trozos.reduce((s, b) => s + b.length, 0), todo = new Uint8Array(l); let o = 0; for (const b of q.trozos) { todo.set(b, o); o += b.length; } window.__video = todo; return JSON.stringify({ bytes: l, n: q.k, W: q.W, H: q.H, hw: q.hw, fallo: q.fallo, tarde: q.tarde, log: q.log }); };
  window.__saca = (de, n) => { const b = window.__video.subarray(de, de + n); let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode.apply(null, b.subarray(i, i + 32768)); return btoa(s); };
})()
"""


def toca(q):
    return not solo or q["n"] in solo


avisos = []
with sync_playwright() as p, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
    n = p.chromium.launch_persistent_context(perfil, channel="chrome", headless=True, viewport={"width": 1920, "height": 1080}, ignore_default_args=["--disable-gpu"], args=["--enable-gpu", "--mute-audio", "--force_high_performance_gpu"])
    print("perfil", perfil, flush=True)
    g = n.new_page()
    g.on("pageerror", lambda e: avisos.append("ROTO " + str(e)[:300]))
    g.on("console", lambda m: avisos.append(m.type + ": " + m.text[:300]) if m.type in ("error", "warning") else None)
    t0 = time.time()
    g.goto("http://127.0.0.1:%d/" % s.server_port, wait_until="commit")
    while time.time() - t0 < 120:
        g.wait_for_timeout(100)
        try:
            if g.evaluate("!!(window.__app && __app.ui && __app.ui.el.dataset.pagina === 'portada')"):
                break
        except Exception:
            pass
    print(ver, "portada en %.1f s" % (time.time() - t0), flush=True)
    g.wait_for_timeout(500)
    if toca({"n": "portada"}):
        g.screenshot(path=sal + "/portada.jpg", type="jpeg", quality=88)
    g.keyboard.press("Enter")
    g.wait_for_timeout(600)
    if toca({"n": "salida"}):
        g.wait_for_timeout(1500)
        g.screenshot(path=sal + "/salida_fuera.jpg", type="jpeg", quality=88)
    g.keyboard.press("KeyH")
    g.evaluate(AYUDA)
    print("fase", g.evaluate("__app.game.phase"), "· calidad", g.evaluate("JSON.stringify([__app.settings.quality, __app.pace.size, __app.pace.scale, document.querySelector('canvas').width, document.querySelector('canvas').height])"), flush=True)

    def espera(minimo=1800, tope=15):
        t = time.time()
        while time.time() - t < tope:
            g.wait_for_timeout(120)
            f = g.evaluate("__falta()")
            if not any(f):
                break
        tarda = time.time() - t
        g.wait_for_timeout(minimo)
        return tarda, f

    def graba(nombre, seg, ritmo=26e6):
        g.evaluate("(r) => __empieza(30, r)", ritmo)
        g.wait_for_timeout(int(seg * 1000))
        d = json.loads(g.evaluate("__acaba()"))
        with open("%s/crudo/%s.h264" % (sal, nombre), "wb") as f:
            for k in range(0, d["bytes"], 6_000_000):
                f.write(base64.b64decode(g.evaluate("([a, b]) => __saca(a, b)", [k, 6_000_000])))
        json.dump(d, open("%s/crudo/%s.json" % (sal, nombre), "w"))
        v = [b[0] - a[0] for a, b in zip(d["log"], d["log"][1:])]
        print("   %s: %d imágenes en %.1f s · mediana %.1f ms · más de 25 ms: %d · más de 50: %d · peor %.0f · %s %s" % (nombre, len(d["log"]), seg, sorted(v)[len(v) // 2], sum(x > 25 for x in v), sum(x > 50 for x in v), max(v), d["hw"], d["fallo"] or ("sin sitio %d" % d["tarde"] if d["tarde"] else "")), flush=True)

    for q in [q for q in R.get("paradas", []) if toca(q)]:
        x, y, r = q["x"], q["y"], q["rumbo"]
        if cuadra:
            c = json.loads(g.evaluate("([x, y, r]) => JSON.stringify(__app.game.track.libre.alaCalle(x, y, r * Math.PI / 180))", [x, y, r]))
            x, y, r = round(c["x"], 2), round(c["y"], 2), round(math.degrees(c["rumbo"]) % 360, 1)
        g.evaluate("([x, y, r]) => __pon(x, y, r)", [x, y, r])
        tarda, f = espera()
        g.screenshot(path="%s/%s.jpg" % (sal, q["n"]), type="jpeg", quality=92)
        print("%s %s,%s,%s · carga %.1f s %s" % (q["n"], x, y, r, tarda, f if any(f) else ""), flush=True)
        if q.get("quieto"):
            graba(q["n"] + "_quieto", 1.6)
        for l in q.get("lados", []):
            g.evaluate("(v) => { __app.game.input.look.yaw = v; }", -.6 if l == "i" else .95)
            g.wait_for_timeout(1500)
            g.screenshot(path="%s/%s_%s.jpg" % (sal, q["n"], l), type="jpeg", quality=92)
    for q in [q for q in R.get("tramos", []) if toca(q)]:
        g.evaluate("([x, y, r]) => __pon(x, y, r)", [q["x"], q["y"], q["rumbo"]])
        tarda, f = espera(1200)
        print("%s sale de %s,%s,%s · carga %.1f s" % (q["n"], q["x"], q["y"], q["rumbo"], tarda), flush=True)
        ok = g.evaluate("""([d]) => { const G = __app.game, D = G.track.libre.destinos, f = __app.scene.parts.get('flecha'); const ok = D ? D.elige(d) : false; if (f) f.draw = () => {}; G.auto = true; return ok; }""", [q["destino"]])
        if not ok:
            print("   el destino no existe:", q["destino"], flush=True)
        g.wait_for_timeout(300)
        graba(q["n"], q["s"], q.get("ritmo", 26e6))
        g.evaluate("() => { const f = __app.scene.parts.get('flecha'); if (f) delete f.draw; __app.game.auto = false; }")
    print("teselas que han fallado (cerca, fuera) y piezas que faltan:", g.evaluate("__mal()"), flush=True)
    malos = [a for a in dict.fromkeys(avisos)]
    print("avisos:", len(malos), *malos[:12], sep="\n   ")
    print("en total %.0f s" % (time.time() - t0), flush=True)
    n.close()
s.shutdown()
