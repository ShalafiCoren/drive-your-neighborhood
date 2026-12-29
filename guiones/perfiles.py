# -*- coding: utf-8 -*-
"""Las calles medidas a pie de calle (datos\\calles\\*.json, de «barrio-miradas»): donde hay `perfil`, manda sobre lo que se ve desde el aire.

La línea de tapias sale de los `frentes` de las fichas de esa calle; desde ella, el perfil dice cuánto mide cada cosa hasta la acera de enfrente.
formas(otras) -> lista de {"calle", "calzada": [polígono], "acera": [(polígono, tipo)], "mediana": [], "eje": [[x, y]…], "ancho"}
Uso: python -I perfiles.py        dice qué calles tiene y qué mide cada una"""
import glob
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import numpy as np
from shapely.geometry import LineString, Point, Polygon

GRIS, ROJA = "baldosa_gris", "baldosa_roja"


def llano(n):
    import re
    import unicodedata
    n = "".join(q for q in unicodedata.normalize("NFD", (n or "").lower()) if unicodedata.category(q) != "Mn")
    return " ".join(w for w in re.findall("[a-z0-9]+", n) if w not in ("calle", "avenida", "avda", "de", "del", "la", "las", "los", "el"))


def frentes(calle):
    """Las líneas de tapia de las fichas que dan a esa calle."""
    r = []
    for f in sorted(glob.glob(os.path.join(c.DATOS, "fichas", "*.json"))):
        for q in c.lee_json(f).get("frentes") or []:
            if q.get("linea") and llano(q.get("calle")) == calle and math.dist(q["linea"][0], q["linea"][-1]) > 3.4:
                r.append(np.array([q["linea"][0], q["linea"][-1]], float))
    return r


def tapias(q):
    """-> (línea de tapias como puntos ordenados, hacia dónde está la calle). La línea es recta si la calle lo es; si no, sigue los frentes."""
    F = frentes(llano(q["calle"]))
    if len(F) < 3:
        return None
    # el rumbo que más se repite, por metros; fuera los costados de los callejones
    d = np.array([(b - a) / np.hypot(*(b - a)) for a, b in F])
    w = np.array([np.hypot(*(b - a)) for a, b in F])
    a2 = np.arctan2(d[:, 1], d[:, 0]) * 2
    mejor = max(a2, key=lambda v: w[np.cos(a2 - v) > .97].sum())
    F = [f for f, a in zip(F, a2) if math.cos(a - mejor) > .97]
    P = np.concatenate(F)
    dentro = [np.array([v["x"], v["y"]]) for v in q.get("miradores", ())] + [np.array(p, float) for s in q.get("suelo", ()) for p in s.get("linea", ())]
    if not dentro:
        return None
    dentro = np.array(dentro)
    m = np.median(P, 0)
    for _ in range(5):                                             # recta que mejor pasa, sin los que se apartan
        u = np.linalg.svd(P - m)[2][0]
        n = np.array([-u[1], u[0]])
        e = (P - m) @ n
        k = np.abs(e - np.median(e)) < max(.35, 2.5 * np.median(np.abs(e - np.median(e))))
        m = P[k].mean(0)
        P_ = P[k]
        u = np.linalg.svd(P_ - m)[2][0]
        n = np.array([-u[1], u[0]])
        e = (P - m) @ n
        P = P[np.abs(e) < 1.2]
    if np.median((dentro - m) @ n) < 0:
        n = -n
    if (dentro[-1] - dentro[0]) @ u < 0:
        u = -u
    s = (P - m) @ u
    return m, u, n, float(s.min()), float(s.max()), float(np.abs((P - m) @ n).max())


def corte(q):
    """El perfil -> (acera de las casas, calzada, acera de enfrente), en metros y con su bordillo dentro de la acera."""
    v = [0., 0., 0.]
    tipo, k = [None, None], 0
    for p in q["perfil"]:
        w, que = float(p.get("ancho") or 0), p["que"]
        if que.startswith("raya"):
            continue
        if que == "bordillo":
            v[0 if k == 0 else 2] += w
            k += 1
        elif que == "acera":
            v[0 if k == 0 else 2] += w
            tipo[0 if k == 0 else 1] = ROJA if "roj" in str(p.get("material", "")) + str(p.get("tipo", "")) else GRIS
        elif que in ("aparcamiento", "carril", "rigola", "calzada", "arcen"):
            v[1] += w
            k = max(k, 1)
    return v, tipo


HACIA = {"este": (1, 0), "oeste": (-1, 0), "norte": (0, 1), "sur": (0, -1)}


def lados():
    """Las calles con perfil que tienen fichas a los lados -> por lado: (calle, recta u n, s de cada tapia, a cuánto va la tapia, ancho de su acera).
    El ancho de la acera, con su bordillo, se mide desde la tapia de cada ficha. Majahonda va aparte (formas), que solo tiene casas a un lado."""
    from shapely.geometry import MultiPoint
    import retoques_lee
    propio, cuadro = retoques_lee.lee().get("acera_frente", {}), retoques_lee.lee().get("perfil_zona", {})
    T = []
    for f in sorted(glob.glob(os.path.join(c.DATOS, "fichas", "*.json"))):
        for w in c.lee_json(f).get("frentes") or ():
            if w.get("linea") and math.dist(*w["linea"]) > 2.4:
                T.append((os.path.basename(f)[:7] + str(w.get("nombre")), llano(w.get("calle")), np.array(w["linea"], float)))
    r = []
    for f in sorted(glob.glob(os.path.join(c.DATOS, "calles", "*.json"))):
        q = c.lee_json(f)
        P = q.get("perfil")
        if not P or q.get("miradores"):
            continue
        A = [p for p in P if p["que"] == "acera"]
        if len(A) != 2:
            continue
        b = [float(p["ancho"]) for p in P if p["que"] == "bordillo"] or [0]
        sitios = [(v["x"], v["y"]) for k in ("cosas", "suelo", "arboles") for v in q.get(k) or () if "x" in v] + [p for v in q.get("suelo") or () for p in list(v.get("linea") or ()) + list(v.get("poligono") or ())]
        zona = MultiPoint(sitios).convex_hull.buffer(9)
        if os.path.basename(f)[:-5] in cuadro:
            from shapely.geometry import box
            zona = zona.intersection(box(*cuadro[os.path.basename(f)[:-5]]))
        nombre = llano(q["calle"]) if "nombre" not in llano(q["calle"]) else ""
        V = [HACIA.get(p.get("lado")) for p in A]
        for k in (0, 1):
            if V[k] is None and V[1 - k] is not None:
                V[k] = tuple(-z for z in V[1 - k])
        if None in V:
            continue
        for k in (0, 1):
            if A[k].get("lado") in retoques_lee.lee().get("perfil_sin_lado", {}).get(os.path.basename(f)[:-5], ()):
                continue
            F = []
            for id_, calle, l in T:
                u = (l[1] - l[0]) / math.dist(*l)
                n = np.array([u[1], -u[0]])                      # hacia la calle
                if calle == nombre and zona.contains(Point(l.mean(0))) and -n @ np.array(V[k]) > .4:
                    F.append((id_, l, n))
            if not F:
                continue
            w = np.array([math.dist(*l) for _, l, _ in F])
            n = (np.array([n for _, _, n in F]) * w[:, None]).sum(0)
            n /= np.hypot(*n)
            F = [z for z in F if z[2] @ n > .96]
            u = np.array([n[1], -n[0]])
            m = F[0][1][0]
            S = sorted((float((p - m) @ u), float((p - m) @ n), propio.get(id_, float(A[k]["ancho"]) + b[0 if k == 0 else -1])) for id_, l, _ in F for p in (l[0] * .98 + l[1] * .02, l[0] * .02 + l[1] * .98))
            r.append((os.path.basename(f)[:-5] + " " + str(A[k].get("lado")), m, u, n, *[np.array(z) for z in zip(*S)]))
    return r


def formas(otras=None):
    """otras: calzada de las demás calles, para que los extremos y los callejones empalmen."""
    r = []
    for f in sorted(glob.glob(os.path.join(c.DATOS, "calles", "*.json"))):
        q = c.lee_json(f)
        if not q.get("perfil") or not q.get("miradores"):              # las demás van por lados()
            continue
        z = tapias(q)
        if z is None:
            continue
        m, u, n, s0, s1, _ = z
        (a1, cz, a2), (t1, t2) = corte(q)
        if cz < 2.5:
            continue
        caja = lambda s, e, d0, d1: Polygon([m + u * s + n * d0, m + u * e + n * d0, m + u * e + n * d1, m + u * s + n * d1])
        calz = [caja(s0 - 5, s1 + 5, a1, a1 + cz)]
        nada = otras.buffer(.02) if otras is not None else Polygon()
        ac = [(caja(s0, s1, -.05, a1).difference(nada), t1 or GRIS), (caja(s0 - 2, s1 + 2, a1 + cz, a1 + cz + a2).difference(nada), t2 or GRIS)]
        if otras is not None:                                      # la punta de la calzada, solo hasta la calle con la que cruza
            calz = [caja(s0, s1, a1, a1 + cz).union(calz[0].intersection(otras.buffer(2.6)))]
        eje = [(m + u * s + n * (a1 + cz / 2)).round(2).tolist() for s in np.arange(s0, s1 + 1, 6)]
        r.append({"calle": q["calle"], "calzada": calz, "acera": [(g, t) for g, t in ac if a1 > .2 or g.area > 1], "mediana": [], "eje": eje, "ancho": cz, "zona": caja(s0, s1, -.05, a1 + cz + a2), "detras": caja(s0 + 1, s1 - 3.5, a1 + cz + a2 - .1, a1 + cz + a2 + 3.2)})
    return r


if __name__ == "__main__":
    for f in sorted(glob.glob(os.path.join(c.DATOS, "calles", "*.json"))):
        q = c.lee_json(f)
        if not q.get("perfil"):
            print(os.path.basename(f), "sin perfil")
            continue
        z = tapias(q)
        if z is None:
            print(os.path.basename(f), "sin frentes suficientes para situarla")
            continue
        m, u, n, s0, s1, e = z
        v, t = corte(q)
        print("%s: rumbo %.1f, %.0f m, los frentes se apartan %.2f m como mucho; acera %.2f + calzada %.2f + acera %.2f; tipos %s" % (os.path.basename(f), math.degrees(math.atan2(*u)) % 360, s1 - s0, e, *v, t))
        for s in q.get("suelo", ()):
            if "linea" in s:
                print("   ", s["que"], "a", np.round((np.array(s["linea"], float) - m) @ n, 2).tolist(), "m de la tapia")
