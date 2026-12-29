# -*- coding: utf-8 -*-
"""Milisegundos por imagen y triangulos con las teselas de antes y las de ahora, en los mismos sitios.  python -I mide_ms.py [vueltas]
Alterna ahora/antes para que el ruido de la tarjeta caiga en los dos. «antes» = casas\\viejas (el generador del 23-dic a las 15:53 con los datos de hoy); «ahora» = mundo\\teselas."""
import json, math, os, shutil, statistics, sys
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
A = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(A)
s = open(os.path.join(A, "ver.py"), encoding="utf-8").read()
ini = s.split('ini = """')[1].split('"""')[0]
os.environ["ESTUDIO_URL"] = "http://127.0.0.1:5498"
sys.path.insert(0, _JUEGO + "/herramientas")
import foto
sys.stdout.reconfigure(encoding="utf-8")
L = open(os.path.join(A, "lista_viejas.txt")).read().split(); D = os.path.join(A, "teselas")
P = [("avenida", 302.9, -324.7, 130.), ("calle", 88., -194., 215.)]
def pon(de):
    for t in L:
        for f in (t + ".pack", t + "_c.pack"):
            q = os.path.join(de, f)
            if os.path.isfile(q):
                shutil.copyfile(q, os.path.join(D, f))
def mide():
    pasos = [{"js": ini, "ms": 20}]
    for n, x, y, r in P:
        a = math.radians(r); cx, cy = x - math.sin(a) * 14, y - math.cos(a) * 14
        pasos.append({"ms": 30, "js": "const G=__app.game,B=__app.scene.parts.get('barrio'); window.OJO=null; G.body.place(%r,%r,%r,0); await P(3); const z=G.track.suelo?G.track.suelo(%r,%r):G.track.height(%r,%r); window.OJO={x:%r,y:%r,z:z+1.25,rumbo:%r,caida:0,fov:70,corte:2}; for(let k=0;k<220;k++){await P(6); const c=G.car; if(B.cercanas(c.x,c.y,740).every(t=>B.teselas.has(t)||B.mal.has(t))&&B.cercanas(c.x,c.y,400).every(t=>!B.teselas.has(t)||B.teselas.get(t).cerca!==0&&B.teselas.get(t).cerca!==1)) break; await new Promise(s=>setTimeout(s,40));} await P(40); const m=[]; for(let k=0;k<7;k++){const t=performance.now(); await P(40); m.push((performance.now()-t)/40)} m.sort((a,b)=>a-b); return JSON.stringify([%r,m[3],m[0],B.triangles,B.megas])" % (cy, cx, a, x, y, y, x, x, y, r, n)})
    o = foto.pide("/foto", {"url": "/calle.html?ui=0&test=1&cam=chase&w=1600&h=900&step=60&audio=0", "w": 1600, "h": 900, "plazo": 200, "pasos": pasos}, plazo=400)
    if not o.get("bien"):
        print("MAL", str(o.get("error"))[:300])
    return [json.loads(k["js"]) for k in o.get("pasos", [])[1:] if k.get("js")]
T = {"antes": {}, "ahora": {}}
for v in range(int(sys.argv[1]) if len(sys.argv) > 1 else 2):
    for q, de in (("ahora", os.path.join(R, "mundo", "teselas")), ("antes", os.path.join(A, "viejas"))):
        pon(de)
        for n, ms, mi, tri, mb in mide():
            T[q].setdefault(n, []).append((ms, mi, tri, mb)); print(v, q, n, "%.2f ms (min %.2f) %d triangulos %.0f MB" % (ms, mi, tri, mb), flush=True)
pon(os.path.join(R, "mundo", "teselas"))
for n in T["ahora"]:
    print(n, "antes %.2f ms, %d tri | ahora %.2f ms, %d tri" % (statistics.median(z[0] for z in T["antes"][n]), T["antes"][n][0][2], statistics.median(z[0] for z in T["ahora"][n]), T["ahora"][n][0][2]))
