# -*- coding: utf-8 -*-
"""Fotos del barrio con mis teselas.  python -I ver.py nombre=x,y,rumbo,h,caida,fov ... [w=1600 h=900]
Camara en x,y (metros del mapa) a h metros del suelo, mirando a rumbo (0 norte, horario), caida grados hacia abajo, fov horizontal. nombre=x,y,rumbo = desde el asiento (h 1.25, fov 70). Sale en casas\\vistas\\<nombre>.png"""
import json, math, os, shutil, sys
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
os.environ["ESTUDIO_URL"] = "http://127.0.0.1:5498"
sys.path.insert(0, _JUEGO + "/herramientas")
import foto
sys.stdout.reconfigure(encoding="utf-8")
R = _RAIZ + "/registros/barrio/"          # salen aquí, en la carpeta de trabajo (no va a git)
os.makedirs(R, exist_ok=True)
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vistas")
w, h, espera, v = 1600, 900, 40, []
for a in sys.argv[1:]:
    k, q = a.split("=", 1)
    if k in ("w", "h", "espera"):
        globals()[k] = int(q)
    else:
        v.append((k, [float(z) for z in q.split(",")]))
ini = """const A=__app,G=A.game; cancelAnimationFrame(A.raf); A.tick=()=>{}; window.r0=performance.now(); window.P=async n=>{for(let i=0;i<n;i++){window.r0+=1000/60;A.drawGame(window.r0); if(i%4==3) await A.gpu.queue.onSubmittedWorkDone();} await A.gpu.queue.onSubmittedWorkDone();};
window.OJO=null; const m0=A.moment.bind(A); A.moment=g=>{ const o=window.OJO; if(!o) return m0(g); const r=o.rumbo*Math.PI/180,c=o.caida*Math.PI/180,f=[Math.sin(r)*Math.cos(c),Math.cos(r)*Math.cos(c),-Math.sin(c)],R=[Math.cos(r),-Math.sin(r),0],U=[R[1]*f[2]-R[2]*f[1],R[2]*f[0]-R[0]*f[2],R[0]*f[1]-R[1]*f[0]]; const M=new (g.view.matrix.constructor)(16); M.set([...R,0,...U,0,-f[0],-f[1],-f[2],0,o.x,o.y,o.z,1]); return {mundo:g.mundo,car:g.car,events:g.events,weather:g.weather,damage:g.damage,salida:g.salida,view:{mode:'free',matrix:M,fov:o.fov??g.view.fov,inCar:null,car:g.view.car,cut:o.corte-->0}}; }; return 'ya'"""
pasos = [{"js": ini, "ms": 20}]
fin = "for(let k=0;k<220;k++){await P(6); const c=G.car; if(B.cercanas(c.x,c.y,740).every(t=>B.teselas.has(t)||B.mal.has(t))&&B.cercanas(c.x,c.y,400).every(t=>!B.teselas.has(t)||B.teselas.get(t).cerca!==0&&B.teselas.get(t).cerca!==1)) break; await new Promise(s=>setTimeout(s,40));} await P(%d); return JSON.stringify(['%%s',B.teselas.size,B.triangles,B.megas.toFixed(0)])" % espera
for n, q in v:
    x, y, r = q[:3]
    alto, caida, fov = (q + [1.25, 0., 70.][len(q) - 3:])[3:6] if len(q) < 6 else q[3:6]
    a = math.radians(r); cx, cy = x - math.sin(a) * 14, y - math.cos(a) * 14
    js = "const G=__app.game,B=__app.scene.parts.get('barrio'); window.OJO=null; G.body.place(%r,%r,%r,0); await P(3); const z=G.track.suelo?G.track.suelo(%r,%r):G.track.height(%r,%r); window.OJO={x:%r,y:%r,z:z+%r,rumbo:%r,caida:%r,fov:%r,corte:2}; " % (cy, cx, a, x, y, y, x, x, y, alto, r, caida, fov)
    pasos.append({"js": js + fin % n, "ms": 30, "out": R + "casas_%s.png" % n})
o = foto.pide("/foto", {"url": "/calle.html?ui=0&test=1&cam=chase&w=%d&h=%d&step=60&audio=0" % (w, h), "w": w, "h": h, "plazo": 240, "pasos": pasos}, plazo=500)
os.makedirs(A, exist_ok=True)
for n, _ in v:
    p = R + "casas_%s.png" % n
    if os.path.isfile(p):
        shutil.move(p, os.path.join(A, n + ".png"))
print(o.get("bien"), o.get("error", ""), [k.get("js") for k in o.get("pasos", [])][1:])
for l in o.get("registro", []):
    if "powerPreference" not in l:
        print("  ", l[:300])
