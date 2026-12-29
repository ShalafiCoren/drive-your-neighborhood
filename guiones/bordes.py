# -*- coding: utf-8 -*-
"""Mide en la foto aérea dónde está el bordillo de cada lado de cada calle, a partir de la línea de parcela.

Por cada tramo de línea de parcela que da a una calle, estira la foto en una banda (distancia a la parcela, de -1,5 a 8 m), junta 12 m de calle
para que coches y sombras no manden, y busca a la vez dos bordes: el muro (w, cerca de la parcela) y el bordillo (w + b). Lo resuelve con
programación dinámica: los dos avanzan suaves a lo largo de la manzana.

Sale `bajado\\limpio\\bordes.json`: [{x0,y0,x1,y1,ancho,muro,fia}] = trocitos de línea de parcela con la distancia al bordillo (ancho), la del
muro (muro) y cuánto se fía (0 a 1). Uso: python -I bordes.py x0 y0 x1 y1 [--pinta carpeta]
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math
import comun as c
import calles as K
from tiras import Foto
import numpy as np
import cv2
cv2.setNumThreads(4)
from scipy.ndimage import uniform_filter1d
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union, linemerge
from shapely.strtree import STRtree

DS, DU = 0.5, 0.1
U = np.arange(-3.5, 9.51, DU)
W = np.arange(-0.6, 1.21, DU)                 # el muro, respecto a la línea de parcela
WS = np.arange(-2.6, 1.21, DU)                # lo mismo cuando la finca no tiene casa: la acera puede estar metida en ella
B = np.arange(0.7, 5.61, DU)                  # ancho de la acera
iu = lambda v: int(round((v - U[0]) / DU))


def lados(pub, vias, caja):
    """Trozos rectos de la línea de parcela que miran a una calle: (p, q, normal hacia la calle, distancia al eje, tipo de calle)."""
    ejes = [(v, g) for v, g in vias if v["tags"]["highway"] not in ("track", "motorway", "trunk", "motorway_link", "service", "construction")]
    arbol = STRtree([g for _, g in ejes])
    rayos = K.Rayos([pub])
    r = []
    for p in K.partes(pub):
        for a in [p.exterior, *p.interiors]:
            pts = list(LineString(a.coords).simplify(.12).coords)
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                L = math.hypot(bx - ax, by - ay)
                if L < 1.5:
                    continue
                m = Point((ax + bx) / 2, (ay + by) / 2)
                if not caja.contains(m):
                    continue
                # el suelo público queda a la izquierda del anillo exterior (antihorario) y a la izquierda también en los agujeros (horarios)
                ux, uy = (bx - ax) / L, (by - ay) / L
                nx, ny = -uy, ux
                if not pub.contains(Point(m.x + nx * .3, m.y + ny * .3)):
                    nx, ny = -nx, -ny
                    if not pub.contains(Point(m.x + nx * .3, m.y + ny * .3)):
                        continue
                k = arbol.nearest(m)
                v, g = ejes[k]
                d = g.distance(m)
                if d > 16:
                    continue
                q = g.interpolate(g.project(m))
                if d > .5 and ((q.x - m.x) * nx + (q.y - m.y) * ny) / d < .5:
                    continue                       # el eje no está delante, está al lado
                # la mitad de la calle, medida de parcela a parcela: el eje de OSM a veces va pegado a un lado
                O = np.array([(ax + (bx - ax) * f, ay + (by - ay) * f) for f in (.2, .5, .8)])
                h, _ = rayos.tira(O, np.tile([nx, ny], (3, 1)), 30, desde=.2)
                G = float(np.median(np.minimum(h, 30)))
                r.append(((ax, ay), (bx, by), (nx, ny), G / 2 if G < 26 else max(d, 5), v))
    return r


def cadenas(ls):
    """Une trozos seguidos y casi alineados de la misma calle, para medir la manzana entera de una vez."""
    r, act = [], []
    for l in ls:
        if act:
            (a, b, n, d, v), (a2, b2, n2, d2, v2) = act[-1], l
            if math.hypot(b[0] - a2[0], b[1] - a2[1]) < 6 and n[0] * n2[0] + n[1] * n2[1] > .94 and (v["tags"].get("name"), v["tags"]["highway"]) == (v2["tags"].get("name"), v2["tags"]["highway"]):
                act.append(l)
                continue
            r.append(act)
        act = [l]
    if act:
        r.append(act)
    return r


def mide(foto, cad, W=W):
    P, N, trozo = [], [], []
    for k, (a, b, n, d, v) in enumerate(cad):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        for s in np.arange(DS / 2, L, DS):
            P.append((a[0] + (b[0] - a[0]) * s / L, a[1] + (b[1] - a[1]) * s / L))
            N.append(n)
            trozo.append(k)
    P, N, trozo = np.array(P), np.array(N, float), np.array(trozo)
    if len(P) < 6:
        return None
    X = P[:, 0][:, None] + N[:, 0][:, None] * U[None]
    Y = P[:, 1][:, None] + N[:, 1][:, None] * U[None]
    im = foto.color(X, Y)
    lab = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)           # (s, u, 3)
    # junta a lo largo de la calle: mediana de 12 m
    n = max(3, min(len(P), int(12 / DS)) // 2 * 2 + 1)
    pad = np.pad(lab, ((n // 2, n // 2), (0, 0), (0, 0)), mode="edge")
    med = np.median(np.lib.stride_tricks.sliding_window_view(pad, n, axis=0), axis=-1)
    k = 4                                                                          # 0,4 m a cada lado del borde
    cs = np.cumsum(np.pad(med, ((0, 0), (1, 0), (0, 0))), axis=1)
    dentro, fuera = np.zeros_like(med), np.zeros_like(med)
    nu = len(U)
    for j in range(k, nu - k):
        dentro[:, j] = (cs[:, j] - cs[:, j - k]) / k
        fuera[:, j] = (cs[:, j + k] - cs[:, j]) / k
    dif = dentro - fuera
    dif[:, :k] = dif[:, nu - k:] = 0
    # el asfalto de esta calle: el color de junto al eje. Lo que queda por fuera del bordillo tiene que parecerse (ni sombra, ni acera rosa, ni copa)
    dm = np.array([cad[t][3] for t in trozo])
    ref = np.zeros((len(P), 3), np.float32)
    for q in np.unique(np.round(dm, 1)):
        z = np.round(dm, 1) == q
        a0, a1 = max(iu(min(q, 7.5) - 1.8), k), min(iu(min(q, 7.5) + .4), nu)
        ref[z] = np.median(med[z][:, a0:a1].reshape(-1, 3), axis=0)
    f_ = fuera - ref[:, None]
    raro = np.abs(f_[..., 1]) + .7 * np.abs(f_[..., 2]) + np.maximum(-f_[..., 0] - 4, 0) + np.maximum(f_[..., 0] - 7, 0) * .6
    kerb = np.maximum(dif[..., 0], 0) * 1.0 + np.maximum(dif[..., 1], 0) * 3.0 - np.maximum(-dif[..., 0], 0) * .6          # la acera, más clara o más rojiza que el asfalto
    muro = np.abs(dif[..., 0]) * .6 + np.abs(dif[..., 1]) + np.abs(dif[..., 2]) * .6
    kerb, muro = np.minimum(kerb, 11) - np.minimum(raro, 14) * .9, np.minimum(muro, 14)
    iw = np.array([iu(w) for w in W])
    ib = np.round(B / DU).astype(int)
    E = np.zeros((len(P), len(W), len(B)), np.float32)
    dmin = dm
    for a, w in enumerate(iw):
        for b_, b in enumerate(ib):
            j = w + b
            if j < nu:
                E[:, a, b_] = kerb[:, j] + .5 * muro[:, w]
            else:
                E[:, a, b_] = -20
    gran = cad[0][4]["tags"]["highway"] in ("primary", "secondary", "tertiary")
    previo = -((np.maximum(B - 1.9, 0) * (.5 if gran else 1.5)) + (np.maximum(1.0 - B, 0) * 6))
    E += previo[None, None]
    E += -np.abs(W)[None, :, None] * (1.5 if len(W) < 25 else .8)
    ancho = W[:, None] + B[None]
    E[(ancho[None] > (dmin - 1.3)[:, None, None])] = -30                          # el bordillo no puede pasar del medio de la calle
    # programación dinámica con pasos de una casilla
    paso = 2.2
    D = E[0].copy()
    atras = np.zeros((len(P), len(W), len(B)), np.int8)
    mov = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]
    for s in range(1, len(P)):
        mejor = np.full(D.shape, -1e9, np.float32)
        cual = np.zeros(D.shape, np.int8)
        for m, (da, db) in enumerate(mov):
            q = np.full(D.shape, -1e9, np.float32)
            a0, a1, b0, b1 = max(0, da), D.shape[0] + min(0, da), max(0, db), D.shape[1] + min(0, db)
            q[a0:a1, b0:b1] = D[a0 - da:a1 - da, b0 - db:b1 - db] - (paso if m else 0)
            z = q > mejor
            mejor[z], cual[z] = q[z], m
        D = mejor + E[s]
        atras[s] = cual
    a, b = np.unravel_index(D.argmax(), D.shape)
    cam = np.zeros((len(P), 2), int)
    for s in range(len(P) - 1, -1, -1):
        cam[s] = a, b
        da, db = mov[atras[s, a, b]]
        a, b = a - da, b - db
    w, an = W[cam[:, 0]], W[cam[:, 0]] + B[cam[:, 1]]
    fuerza = np.array([max(kerb[s, max(0, iu(an[s]) - 2):iu(an[s]) + 3].max(), 0) for s in range(len(P))])
    # de qué color es la acera (mediana entre el muro y el bordillo)
    color = np.array([np.median(med[s, iu(w[s] + .25):max(iu(w[s] + .25) + 1, iu(an[s] - .2))], axis=0) for s in range(len(P))])
    # donde no se fía (copa de árbol encima, sombra), vale lo de los lados que sí
    fi = np.clip(uniform_filter1d(fuerza, 9) / 5, 0, 1)
    bien = fi > .45
    if bien.any() and not bien.all():
        x = np.arange(len(P))
        an, w = np.interp(x, x[bien], an[bien]), np.interp(x, x[bien], w[bien])
        color = np.stack([np.interp(x, x[bien], color[bien, q]) for q in range(3)], 1)
    return {"P": P, "N": N, "trozo": trozo, "muro": w, "ancho": an, "color": color, "algo": bool(bien.any()), "fia": np.clip(uniform_filter1d(fuerza, 9) / 5, 0, 1), "im": im}


if __name__ == "__main__":
    x0, y0, x1, y1 = [float(v) for v in sys.argv[1:5]]
    pinta = sys.argv[sys.argv.index("--pinta") + 1] if "--pinta" in sys.argv else None
    caja = box(x0, y0, x1, y1)
    s, o = K.lee()
    vias = K.vias_coche(o, caja.buffer(60))
    pub = K.suelo_publico(s, vias, caja.buffer(60))
    cs = cadenas(lados(pub, vias, caja))
    foto = Foto()
    sal, hoja, n, k = [], [], 0, 0
    pl = list(s["parcelas"].values())
    con = STRtree([p["g"] for p in pl])

    def con_casa(cad):
        si = tot = 0
        for a, b, nn, d, v in cad:
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            m = Point((a[0] + b[0]) / 2 - nn[0] * .6, (a[1] + b[1]) / 2 - nn[1] * .6)
            tot += L
            si += L * any(pl[i]["ref"] in s["edificios"] for i in con.query(m, predicate="intersects"))
        return si / tot > .5
    for ic, cad in enumerate(cs):
        casa = con_casa(cad)
        r = mide(foto, cad, W if casa else WS)
        if r is None:
            for a, b, nn, d, v in cad:
                sal.append({"a": a, "b": b, "n": [round(float(q), 4) for q in nn], "ancho": None, "muro": 0, "fia": 0, "calle": v["tags"].get("name")})
            continue
        # clase de acera, con la mayoría de 30 m alrededor
        L_, A_, B_ = r["color"].T
        hay = (L_ > 61) & ((B_ < 9.6) | ((A_ > 2.4) & (B_ < 12))) & (r["ancho"] - r["muro"] > 1.25)      # junto a un solar o un campo, acera solo si se ve
        cl = np.where(A_ > 2.4, 2, 0) if casa else np.where(hay, np.where(A_ > 2.4, 2, 0), -1)
        v_ = np.stack([uniform_filter1d((cl == q).astype(float) * (.15 + r["fia"]), min(len(cl), int(30 / DS))) for q in (-1, 0, 2)], 1)
        cl = np.array(["tierra", "baldosa_gris", "baldosa_roja"])[v_.argmax(1)]
        for i in range(len(cad)):
            z = r["trozo"] == i
            if not z.any():
                continue
            a, b = np.array(cad[i][0]), np.array(cad[i][1])
            q = np.nonzero(z)[0]
            # trocitos de unos 4 m
            m = max(1, int(round(len(q) * DS / 4)))
            for h, g in enumerate(np.array_split(q, m)):
                sal.append({"a": list(np.round(a + (b - a) * h / m, 3)), "b": list(np.round(a + (b - a) * (h + 1) / m, 3)), "ancho": round(float(np.median(r["ancho"][g])), 2),
                            "muro": round(float(np.median(r["muro"][g])), 2), "fia": round(float(r["fia"][g].mean()), 2), "calle": cad[i][4]["tags"].get("name"),
                            "n": [round(float(v), 4) for v in cad[i][2]], "lab": [round(float(v), 1) for v in np.median(r["color"][g], axis=0)], "algo": r["algo"], "tipo": str(cl[g][len(g) // 2]), "cad": ic, "casa": casa})
        k += 1
        if pinta and len(r["P"]) >= 24:
            im = np.repeat(np.repeat(r["im"].transpose(1, 0, 2), 2, 0), 5, 1)[:, :1500]
            im = cv2.GaussianBlur(im, (0, 0), .8)
            for x in range(min(im.shape[1], len(r["P"]) * 5)):
                i = x // 5
                for v, col in ((0, (0, 235, 255)), (r["muro"][i], (60, 60, 255)), (r["ancho"][i], (255, 255, 0) if r["fia"][i] > .4 else (255, 0, 255))):
                    y = int((v - U[0]) / DU * 2)
                    if 0 <= y < im.shape[0]:
                        im[y, x] = col
            m = np.full((im.shape[0], 1560, 3), 30, np.uint8)
            m[:, 56:56 + im.shape[1]] = im
            for v in range(-3, 10):
                y = int((v - U[0]) / DU * 2)
                if y < im.shape[0]:
                    cv2.line(m, (40, y), (55, y), (255, 255, 255), 1)
                    cv2.putText(m, "%d" % v, (12, y + 4), 0, .4, (255, 255, 255), 1, cv2.LINE_AA)
            cab = np.zeros((18, 1560, 3), np.uint8)
            import unicodedata
            t = "%s de (%.0f,%.0f) a (%.0f,%.0f) ancho %.1f fia %.2f" % (cad[0][4]["tags"].get("name"), *r["P"][0], *r["P"][-1], np.median(r["ancho"]), r["fia"].mean())
            cv2.putText(cab, "".join(q for q in unicodedata.normalize("NFD", t) if ord(q) < 128), (6, 13), 0, .45, (0, 255, 255), 1, cv2.LINE_AA)
            hoja.append(np.vstack([cab, m]))
            if len(hoja) == 6:
                os.makedirs(pinta, exist_ok=True)
                cv2.imencode(".jpg", np.vstack(hoja), [1, 88])[1].tofile(os.path.join(pinta, "b%02d.jpg" % n))
                hoja, n = [], n + 1
    if pinta and hoja:
        cv2.imencode(".jpg", np.vstack(hoja), [1, 88])[1].tofile(os.path.join(pinta, "b%02d.jpg" % n))
    c.guarda_json(os.path.join(c.BAJADO, "limpio", "bordes.json"), sal)
    v = np.array([q["ancho"] for q in sal if q["ancho"]])
    print(len(cs), "lados de manzana,", len(sal), "trocitos; ancho mediano %.2f" % np.median(v), np.round(np.percentile(v, [10, 25, 50, 75, 90]), 2), "se fía de", round(np.mean([q["fia"] > .4 for q in sal]), 2))
