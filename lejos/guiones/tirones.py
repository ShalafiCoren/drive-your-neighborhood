# -*- coding: utf-8 -*-
"""Cuanto tarda cada imagen yendo deprisa por el anillo, con el juego de verdad (Vite), a su paso y sin esperar a nada.
    python -I tirones.py [kmh=90] [seg=60] [desde=x,y] [hacia=x,y] [w=1600 h=900]
El coche va por la calle mas rapida que encuentra (red.json), puesto a mano en cada imagen. Dice cuantas pasan de 33 y de 50 ms y que se hacia entonces."""
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys
sys.path[:0] = [_JUEGO + "/herramientas"]
os.environ.setdefault("ESTUDIO_URL", "http://127.0.0.1:5398")
import foto  # noqa: E402
sys.stdout.reconfigure(encoding="utf-8")
o = dict(kmh="90", seg="60", desde="700,2300", hacia="-2700,-3300", w="1600", h="900", via="motorway", url="", js="")
for a in sys.argv[1:]:
    k, q = a.split("=", 1)
    o[k] = q
with open(_RAIZ + "/datos/red.json", encoding="utf-8") as f:
    T = [q for q in json.load(f)["tramos"] if q["tipo"] in o["via"].split(",")]
# una ruta larga: se encadenan tramos por el extremo, el que menos gire
x, y = map(float, o["desde"].split(","))
hx, hy = map(float, o["hacia"].split(","))
a_favor = lambda t: (t["linea"][-1][0] - t["linea"][0][0]) * (hx - x) + (t["linea"][-1][1] - t["linea"][0][1]) * (hy - y) > 0
q = min((t for t in T if a_favor(t)), key=lambda t: min(math.dist(p, (x, y)) for p in t["linea"]))
ruta, vistos = list(q["linea"]), {id(q)}
while True:
    d = (ruta[-1][0] - ruta[-2][0], ruta[-1][1] - ruta[-2][1])
    m = (.5, None)
    for t in T:
        if id(t) in vistos or math.dist(t["linea"][0], ruta[-1]) > 1:
            continue
        e = (t["linea"][1][0] - t["linea"][0][0], t["linea"][1][1] - t["linea"][0][1])
        k = (d[0] * e[0] + d[1] * e[1]) / (math.hypot(*d) * math.hypot(*e) + 1e-9)
        if k > m[0]:
            m = (k, t)
    if not m[1]:
        break
    vistos.add(id(m[1]))
    ruta += m[1]["linea"][1:]
L = sum(math.dist(a, b) for a, b in zip(ruta[:-1], ruta[1:]))
print("ruta de %.1f km, de %s a %s" % (L / 1000, [round(v) for v in ruta[0]], [round(v) for v in ruta[-1]]))
js = """const A=__app,G=A.game,R=%s,V=%f,SEG=%f,LA=A.scene.parts.get('anillo'),B=A.scene.parts.get('barrio'); const S=[0]; for(let i=1;i<R.length;i++) S.push(S[i-1]+Math.hypot(R[i][0]-R[i-1][0],R[i][1]-R[i-1][1]));
const en=s=>{let i=1; while(i<S.length-1&&S[i]<s) i++; const u=(s-S[i-1])/(S[i]-S[i-1]||1),a=R[i-1],b=R[i]; return [a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u,Math.atan2(b[0]-a[0],b[1]-a[1])];};
const pon=s=>{const [x,y,r]=en(s); G.body.place(y,x,r,V);}; pon(0); await new Promise(ok=>setTimeout(ok,9000)); const t0=performance.now(),M=[],E=[]; let ant=t0; const obs=new PerformanceObserver(l=>{for(const e of l.getEntries()) E.push([Math.round(e.startTime-t0),Math.round(e.duration)]);}); try{obs.observe({entryTypes:['longtask']});}catch{}
let n0=LA.teselas.size,cargas=0; const vio=new Set(LA.teselas.keys());
await new Promise(ok=>{const f=()=>{const t=performance.now(); let nuevas=''; for(const k of LA.teselas.keys()) if(!vio.has(k)){vio.add(k); nuevas+=k+' ';} M.push([Math.round((t-ant)*10)/10,Math.round(t-t0),nuevas,LA.pide.size,B.teselas.size]); ant=t; const s=(t-t0)/1000*V; if(t-t0>SEG*1000||s>S[S.length-1]-5) return ok(); pon(s); requestAnimationFrame(f);}; requestAnimationFrame(f);}); obs.disconnect();
const d=M.slice(1).map(m=>m[0]).sort((a,b)=>a-b),q=p=>d[Math.floor(p*(d.length-1))]; return JSON.stringify({imagenes:d.length,media:+(d.reduce((a,b)=>a+b)/d.length).toFixed(1),p50:q(.5),p90:q(.9),p99:q(.99),peor:d[d.length-1],de33:d.filter(v=>v>33).length,de50:d.filter(v=>v>50).length,cargadas:vio.size-n0,quedan:LA.teselas.size,megas:Math.round(LA.megas),falta:LA.pide.size,mal:[...LA.mal],largas:E.filter(e=>e[1]>50).slice(0,30),peores:M.slice(1).filter(m=>m[0]>33).sort((a,b)=>b[0]-a[0]).slice(0,25)});""" % (json.dumps([[round(v, 2) for v in p] for p in ruta]), float(o["kmh"]) / 3.6, float(o["seg"]))
foto.en_pie() or sys.exit("no esta mi estudio: source lejos/guiones/mio.sh")
r = foto.pide("/foto", {"url": "/calle.html?ui=0&cam=chase&audio=0" + o["url"], "w": int(o["w"]), "h": int(o["h"]), "plazo": 220, "pasos": [{"js": o["js"] + js, "ms": 20}]}, plazo=600)
for p in r.get("pasos", []):
    e = json.loads(p["js"])
    peores, largas = e.pop("peores"), e.pop("largas")
    print(json.dumps(e, ensure_ascii=False))
    for m in peores:
        print("  ", m)
    print("   largas:", largas)
for l in r.get("registro", [])[:12]:
    if "powerPreference" not in l:
        print(l[:300])
if not r.get("bien"):
    print(str(r)[:1500])
