# -*- coding: utf-8 -*-
"""Fotos de las teselas lejanas en el motor de verdad, desde el asiento o desde donde se diga.
    python -I mira.py [base=CARPETA] nombre=x,y,rumbo[,h[,caida[,fov]]] ... [w=1600 h=900] [url=...] [sin=barrio,lejos] [espera=30]
rumbo en grados (0 norte, horario); h, metros sobre el suelo (1.2 si no se dice). La camara va suelta y el coche se queda 14 m detras.
base: carpeta de mundo de donde salen las lejanas (haz_anillo.py --prueba); las de cerca con el mismo nombre se quitan, para comparar. Sin base, las de verdad.
Salen en registros/lejos/<nombre>.png. El guion que hace las fotos, ver.py, es de la carpeta de trabajo del juego (registros/barrio), que no se publica."""
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import re
import sys
sys.path[:0] = [_JUEGO + "/herramientas", _RAIZ + "/mundo"]
os.environ.setdefault("ESTUDIO_URL", "http://127.0.0.1:5398")
import foto  # noqa: E402
import haz_anillo as h  # noqa: E402
sys.stdout.reconfigure(encoding="utf-8")
A = _RAIZ + "/registros/lejos/"          # carpeta de trabajo: no va a git
os.makedirs(A, exist_ok=True)
RED = []


def desde(x, y):
    """El punto de calle mas cercano a un sitio, a mas de 25 m de el, y el rumbo para verlo sin mirar del todo de lado."""
    if not RED:
        with open(_RAIZ + "/datos/red.json", encoding="utf-8") as f:
            RED.extend(q["linea"] for q in json.load(f)["tramos"] if q["ancho"] > 3.4)
    m = (1e9,)
    for l in RED:
        for (x0, y0), (x1, y1) in zip(l[:-1], l[1:]):
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 5))
            for i in range(n):
                px, py = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
                d = math.hypot(px - x, py - y)
                if 25 < d < m[0]:
                    m = (d, px, py, math.atan2(x1 - x0, y1 - y0))
    d, px, py, r = m
    a = math.atan2(x - px, y - py)
    r = r if math.cos(r - a) > 0 else r + math.pi
    g = (a - r + math.pi) % (2 * math.pi) - math.pi
    return px, py, math.degrees(r + max(-.7, min(.7, g)))


o = dict(w="1600", h="900", url="", base="", sin="", espera="30", js="", hoja="")
v = []
for a in sys.argv[1:]:
    k, q = a.split("=", 1)
    if k in o:
        o[k] = q
    elif q.startswith("a:"):                                             # a:x,y[,h[,caida]] = desde la calle mas cercana, mirando hacia ese sitio
        e = [float(p) for p in q[2:].split(",")]
        v.append((k, [*desde(*e[:2]), *e[2:]]))
    else:
        v.append((k, [float(e) for e in q.split(",")]))
s = open(_JUEGO + "/registros/barrio/ver.py", encoding="utf-8").read()
ini = re.search(r'ini = """(.*?)"""', s, re.S).group(1).replace("return 'ya '", "window.ya='ya '")
if o["base"]:
    ini += """; const m=await import('/src/barrio/anillo.ts'),B=A.scene.parts.get('barrio'); let q=A.scene.parts.get('anillo'); if(!q){ q=new m.Anillo(A.scene.R,G.track); A.scene.R.parts.unshift(q); A.scene.parts.set('anillo',q); } q.hay.clear(); q.base='barrio/%s/'; await q.load(); for(const k of q.hay) if(B.hay.has(k)){B.hay.delete(k); if(B.teselas.has(k)) B.suelta(k);} return 'lejanas '+q.hay.size""" % o["base"]
ini += "; return 'listo'"
quita = "".join("{const p=__app.scene.R.parts,i=p.findIndex(e=>e.name===%r); if(i>=0)p.splice(i,1);}" % n for n in o["sin"].split(",") if n)
pasos = [{"js": ini, "ms": 20}]
Z = h.Terreno(h.Datos())
fin = """for(let k=0;k<260;k++){await P(6); const c=G.car; if(B.cercanas(c.x,c.y,740).every(t=>B.teselas.has(t)||B.mal.has(t)) && (!L||L.ready&&!L.pide.size&&!L.turnos.length)) break; await new Promise(s=>setTimeout(s,40));} await P(%s); const e=await A.gpu.device.popErrorScope?.call; return JSON.stringify([%%r,G.car.x.toFixed(1),G.car.y.toFixed(1),G.car.z.toFixed(1),'cerca '+B.teselas.size, L?'lejanas '+[...L.teselas.keys()].join(' ')+' mal '+[...L.mal].join(' ')+' '+L.triangles+' tri '+L.megas.toFixed(0)+' MB':''])""" % o["espera"]
for n, q in v:
    x, y, r = q[:3]
    alto, caida, fov = q[3] if len(q) > 3 else 1.2, q[4] if len(q) > 4 else 0., q[5] if len(q) > 5 else 72.
    a = math.radians(r)
    z = Z.uno(x, y)
    js = "const A=__app,G=A.game,B=A.scene.parts.get('barrio'),L=A.scene.parts.get('anillo'); %s window.OJO=null; G.body.place(%r,%r,%r,0); await P(3); window.OJO={x:%r,y:%r,z:%r,rumbo:%r,caida:%r,fov:%r,corte:2}; %s " % (quita, y - math.cos(a) * 14, x - math.sin(a) * 14, a, x, y, z + alto, r, caida, fov, o["js"])
    quita = ""
    pasos.append({"js": js + fin % n, "ms": 30, "out": A + n + ".png"})
foto.en_pie() or sys.exit("no esta mi estudio: source lejos/guiones/mio.sh")
r = foto.pide("/foto", {"url": "/calle.html?ui=0&test=1&cam=chase&w=%s&h=%s&step=60&audio=0%s" % (o["w"], o["h"], o["url"]), "w": int(o["w"]), "h": int(o["h"]), "plazo": 220, "pasos": pasos}, plazo=500)
for l in json.dumps(r, ensure_ascii=False, indent=0).splitlines():
    if "powerPreference" not in l and len(l) > 3:
        print(l[:1500])
if o["hoja"]:                                                             # todas juntas, de tres en tres, en una sola imagen
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (2100, (len(v) + 2) // 3 * 394), (20, 20, 20))
    d, f = ImageDraw.Draw(im), ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 19)
    for i, (n, q) in enumerate(v):
        with Image.open(A + n + ".png") as k:
            im.paste(k.convert("RGB").resize((696, 391)), (i % 3 * 700, i // 3 * 394))
        d.text((i % 3 * 700 + 6, i // 3 * 394 + 4), "%s  %.0f,%.0f" % (n, *q[:2]), fill=(255, 40, 40), font=f)
    im.save(A + o["hoja"] + ".jpg", quality=88)
