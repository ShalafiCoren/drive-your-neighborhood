# -*- coding: utf-8 -*-
"""Lo suelto de una calle, apuntado en metros de la tapia que tiene detras, a metros del mapa del juego.

Uso: cosas.py ENTRADA.txt SALIDA(.json en datos/calles)
Cabecera:   #h clave=valor ...                  calle, trozo, seguro, nota, completa (el fichero de otro al que se suma)
            #l NOMBRE x0,y0;x1,y1 [ds dd]       una linea del mapa con nombre; ds,dd = lo que la foto va corrida a lo largo y hacia la calle
            #p que k=v ...                      el corte de la calle, de una tapia a la otra
Cada linea: que SITIO s d [k=v ...]             una cosa en su sitio (SITIO = REF:FRENTE, NOMBRE o x0,y0;x1,y1)
            que SITIO s0:s1 [d=] [k=v ...]      un trozo de acera, de bordillo o de raya, a lo largo (a `d` metros de la tapia)
            que SITIO poli s,d;s,d;... [k=v]    una mancha de suelo con su contorno
            que mapa x,y [zona=x,y;x,y;...]     lo que no tiene tapia detras
            arbol:ESPECIE SITIO s d alto= copa= [tronco_libre= tronco=]
            cable SITIO s,d,z;s,d,z;...         un cable de poste a poste"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pie
import red

LINEAS = {}


def valor(v):
    try:
        return float(v)
    except ValueError:
        return {"si": True, "no": False}.get(v, v.replace("_", " "))


def claves(resto):
    q = {}
    for t in resto:
        k, _, v = t.partition("=")
        if k in ("zona", "poligono"):
            q[k] = [[float(a) for a in w.split(",")] for w in v.split(";")]
        elif v.startswith("#") or k in ("color", "finca", "material"):
            q[k] = v
        else:
            q[k] = valor(v)
    return q


def donde(sitio, s, d):
    lin, ds, dd = LINEAS.get(sitio, (sitio, 0.0, 0.0))
    return pie.donde(lin, s + ds, d + dd)


def normal(sitio):
    return pie.frente(LINEAS.get(sitio, (sitio,))[0])[4]


def main():
    ent, sal = sys.argv[1:3]
    r = {"por": "barrio-miradas", "nota": "`mueve`: esa cosa ya estaba, y su sitio bueno es este (busca la mas cercana de ese tipo). `rumbo`: hacia donde mira, en grados desde el norte. "
         "Las manchas de suelo pasan por debajo de las tapias y del bordillo a proposito: recortalas con la acera.", "perfil": [], "cosas": [], "suelo": [], "arboles": []}
    for i, l in enumerate(open(ent, encoding="utf-8"), 1):
        p = l.split()
        if not p or p[0].startswith("#c"):
            continue
        try:
            if p[0] == "#h":
                c = claves(p[1:])
                if "nota" in c:
                    c["nota"] += " " + r["nota"]
                r.update(c)
                continue
            if p[0] == "#l":
                LINEAS[p[1]] = (p[2], *([float(v) for v in p[3:5]] or [0.0, 0.0]))
                continue
            if p[0] == "#p":
                r["perfil"].append(dict(que=p[1], **claves(p[2:])))
                continue
            q = {"que": p[0]}
            n, resto, a = None, p[3:], "cosas"
            if p[1] == "mapa":
                q["x"], q["y"] = [float(v) for v in p[2].split(",")]
            elif p[2] == "poli":
                q["poligono"] = [list(donde(p[1], *[float(a) for a in w.split(",")])) for w in p[3].split(";")]
                resto, a = p[4:], "suelo"
            elif p[0] == "cable":
                q["linea"] = [[*donde(p[1], w[0], w[1]), w[2]] for w in [[float(a) for a in t.split(",")] for t in p[2].split(";")]]
            elif ":" in p[2]:
                s0, s1 = [float(v) for v in p[2].split(":")]
                n = normal(p[1])
                d = next((float(t[2:]) for t in resto if t.startswith("d=")), 0)
                resto = [t for t in resto if not t.startswith("d=")]
                q.update(linea=[list(donde(p[1], s0, d)), list(donde(p[1], s1, d))], hacia=[round(n[0], 4), round(n[1], 4)], largo=round(s1 - s0, 2))
                a = "suelo"
            else:
                n = normal(p[1])
                q["x"], q["y"] = donde(p[1], float(p[2]), float(p[3]))
                q["rumbo"], q["a_la_tapia"] = round(math.degrees(math.atan2(n[0], n[1])) % 360, 1), float(p[3])
                resto = p[4:]
            if ":" in p[1] and ";" not in p[1]:
                q["finca"] = p[1]
            q.update(claves(resto))
            if p[0].startswith("arbol:"):
                q = dict(especie=p[0][6:], **{k: v for k, v in q.items() if k not in ("que", "rumbo")})
                a = "arboles"
            elif q["que"] in ("tapa", "arqueta", "explanada", "tierra"):
                a = "suelo"
            r[a].append(q)
        except (ValueError, IndexError, StopIteration) as e:
            sys.exit("linea %d: %s -> %r" % (i, l.strip()[:90], e))
    r = {k: v for k, v in r.items() if v != []}
    d = os.path.join(os.path.dirname(red.RAIZ), "datos", "calles", sal + ".json")
    with open(d + ".nuevo", "w", encoding="utf-8", newline="\n") as h:
        json.dump(r, h, ensure_ascii=False, indent=1)
    os.replace(d + ".nuevo", d)
    print(d, *["%s %d" % (k, len(v)) for k, v in r.items() if isinstance(v, list)])


if __name__ == "__main__":
    main()
