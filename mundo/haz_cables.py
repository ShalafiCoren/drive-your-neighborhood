# -*- coding: utf-8 -*-
"""Los postes de madera y sus cables. Lo llama haz_cosas.py cuando ya están puestas las demás cosas de la calle.

En las calles medidas, los que dice su fichero (datos\\calles\\*.json): {"que": "cable", "linea": [[x, y, alto]…], "hebras": 4, "color": "#2b2b2b"}; con «tubo», el viento de un poste, y esos metros del principio van dentro de un tubo gris.
En las demás calles de casas bajas, como en las fotos de la zona: poste de 6,6 m pegado a la tapia cada 30 a 40 m, siempre por el mismo lado de la calle, con un mazo de tres o cuatro cables negros a 6,2 m, y alguno que cruza hasta una casa.
Nada de esto en la avenida, en las calles anchas ni donde no hay casas.

Cada hebra es una fila: x, y, metros sobre el suelo, y lo mismo del otro extremo; lo que cuelga; y su radio en metros (negativo = gris, de acero o de tubo).
"""
import math
import numpy as np
import shapely
import shapely.ops

ALTO, ENGANCHE, CADA = 6.6, 6.2, 36.0                                # del poste, del mazo, y metros entre poste y poste
ANCHA = 8.8                                                          # una calle más ancha que esto es nueva: lleva los cables enterrados


def cuelga(l):
    """Lo que cuelga por el medio un vano de l metros."""
    return .0006 * l * l + .04


def mazo(a, b, hebras, r, holgura=1.0):
    """Un vano: `hebras` cables casi juntos, cada uno con su comba."""
    l = math.hypot(b[0] - a[0], b[1] - a[1])
    u = ((b[1] - a[1]) / max(l, 1e-6), -(b[0] - a[0]) / max(l, 1e-6))
    sale = []
    for k in range(hebras):
        e, z = (k % 2 - .5) * .07, -.085 * k
        sale.append([a[0] + u[0] * e, a[1] + u[1] * e, a[2] + z, b[0] + u[0] * e, b[1] + u[1] * e, b[2] + z, cuelga(l) * holgura * float(r.uniform(.88, 1.25)), (.013, .009, .007, .008)[k % 4]])
    return sale


def medidos(medida, postes, r):
    """Los de las calles medidas. Una punta que se queda a unos metros de un poste es que en la foto no se veía el final: acaba en él."""
    def punta(p, d=None):
        if len(postes):
            v = postes - p[:2]
            l = np.hypot(v[:, 0], v[:, 1])
            if l.min() < 5.5:
                return [*postes[l.argmin()], p[2]]
            if d is not None:                                    # o en el siguiente poste hacia donde va
                g = np.abs(np.arctan2(v[:, 0] * d[1] - v[:, 1] * d[0], v[:, 0] * d[0] + v[:, 1] * d[1]))
                k = np.flatnonzero((g < math.radians(16)) & (l < 46))
                if len(k):
                    return [*postes[k[l[k].argmin()]], p[2]]
        return list(p)
    sale = []
    for q in (q for l in medida.values() for c in l for q in c.get("cosas", ()) if q.get("que") == "cable" and len(q.get("linea", ())) > 1 and q.get("seguro", 1) >= .5):
        L = [list(map(float, p)) for p in q["linea"]]
        if q.get("tubo"):                                        # el viento de un poste: tirante, de acero, y su tubo
            a, b = L[0], L[-1]
            l = math.dist(a, b)
            m = [a[i] + (b[i] - a[i]) * min(float(q["tubo"]) / l, 1) for i in range(3)]
            sale += [[*a, *b, 0.0, -.006], [*a, *m, 0.0, -.024]]
            continue
        d0, d1 = (L[0][0] - L[1][0], L[0][1] - L[1][1]), (L[-1][0] - L[-2][0], L[-1][1] - L[-2][1])
        L = [punta(L[0], d0)] + [punta(p) for p in L[1:-1]] + [punta(L[-1], d1)]
        for a, b in zip(L, L[1:]):
            if math.dist(a[:2], b[:2]) > 1:
                sale += mazo(a, b, int(q.get("hebras", 3)), r)
    return sale


def por_regla(m, calles, cosas, azar, llano, CALLES, fondo, vale_sitio):
    """Postes y cables de las calles sin medir. Añade los postes a `cosas` y devuelve los cables."""
    casas = [(shapely.Polygon(p["poligono"][0]), float(p.get("alto") or 3)) for t in m.teselas for q in m.capa("edificios", t) for p in q.get("partes", ()) if p.get("poligono") and len(p["poligono"][0]) > 3]
    arbol = shapely.STRtree([p for p, _ in casas])
    altos = np.array([a for _, a in casas] or [0.0])
    troncos = np.array([(q[0], q[1]) for t in m.teselas for q in m.capa("arboles", t)] or [(-1e6, -1e6)], float)
    puestas = [(q[0], q[1]) for q in cosas]
    grupos = {}
    for c in calles:
        clase, ancho = CALLES[c.t["tipo"]][1], np.median((c.b - c.a)[c.vale]) if c.vale.any() else 99
        if clase < 2 and ancho < ANCHA and (c.t.get("firme") or "asfalto") == "asfalto" and not c.t.get("rotonda") and c.largo > 12:
            grupos.setdefault(llano(c.t.get("nombre")) or "sin nombre %d" % c.n, []).append(c)
    cables, cuantos = [], 0
    for nombre, G in grupos.items():
        r = azar("postes", nombre)
        g = sum(c.largo * np.exp(2j * c.h[len(c.h) // 2]) for c in G)          # hacia dónde va la calle, para que los postes sigan siempre por la misma acera
        g = float(np.angle(g)) / 2
        lateral = np.array([math.cos(g), -math.sin(g)]) * (1 if r.random() < .5 else -1)
        hebras, puntas = 3 + int(r.random() < .55), []
        for c in G:
            h = c.h[len(c.h) // 2]
            lado = 1 if math.cos(h) * lateral[0] - math.sin(h) * lateral[1] > 0 else -1
            k = max(1, round((c.largo - 8) / CADA))
            fila, antes = [], None
            for s0 in ([4 + (c.largo - 8) * i / k for i in range(k + 1)] if c.largo > 26 else [c.largo / 2]):
                sitio = None
                for ds in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7, 8, -8, 9, -9, 10, -10):
                    s = s0 + ds
                    i = int(round(s))
                    if not 2.5 <= s <= c.largo - 2.5 or i >= len(c.s) or not c.vale[i] or c.abierta[i] or c.medido[i]:
                        continue
                    x, y, h = c.punto(s, float((c.b if lado > 0 else c.a)[i]))
                    nx, ny = lado * math.cos(h), -lado * math.sin(h)
                    w = min(max(fondo(x, y, nx, ny) - .28, .40), 4.0)
                    x, y = x + nx * w, y + ny * w
                    p = shapely.Point(x, y)
                    cerca = arbol.query(p, predicate="dwithin", distance=20.0)
                    if not len(cerca) or np.median(altos[cerca]) > 7.6:             # donde no hay casas, o son bloques, no
                        continue
                    if vale_sitio(x, y, h) and np.hypot(*(troncos - (x, y)).T).min() > .9 and min(math.hypot(x - u, y - v) for u, v in puestas) > 1.1 and not len(arbol.query(p, predicate="intersects")):
                        sitio = (x, y, h, lado)
                        break
                if sitio and (antes is None or math.dist(sitio[:2], antes[:2]) > 14):
                    fila.append(sitio)
                    antes = sitio
            for x, y, h, _ in fila:
                cosas.append([x, y, h + (0 if lado > 0 else math.pi), "poste", 0, float(r.random()), 0.0, float(r.normal(0, .012))])
                puestas.append((x, y))
                cuantos += 1
            tramos = [(a, b) for a, b in zip(fila, fila[1:])]
            if fila:
                puntas.append((c, fila[0], fila[-1]))
            for a, b in tramos:
                cables += vano(a, b, hebras, r, arbol, altos)
            # alguno cruza la calle, o se mete por encima de la tapia, hasta una casa
            for x, y, h, _ in fila:
                if r.random() < .55:
                    cables += acometida(x, y, r, casas, arbol, altos)
        # de un tramo al siguiente de la misma calle, por encima del cruce
        hechos = set()
        for i, (c, a0, a1) in enumerate(puntas):
            for a in (a0, a1):
                otros = sorted((math.dist(a[:2], b[:2]), j, b) for j, (_, b0, b1) in enumerate(puntas) if j != i for b in (b0, b1))
                for l, j, b in otros[:1]:
                    if 8 < l < 46 and (min(i, j), max(i, j)) not in hechos and abs(math.sin(math.atan2(b[0] - a[0], b[1] - a[1]) - g)) < .5:
                        hechos.add((min(i, j), max(i, j)))
                        cables += vano(a, b, hebras, r, arbol, altos)
    return cables, cuantos


def vano(a, b, hebras, r, arbol, altos):
    l = math.dist(a[:2], b[:2])
    k = arbol.query(shapely.LineString([a[:2], b[:2]]), predicate="intersects") if l < 50 else [0]
    if l > 50 or len(k) and altos[k].max() > ENGANCHE - cuelga(l) - .5:          # por medio de una casa, no
        return []
    return mazo([a[0], a[1], ENGANCHE], [b[0], b[1], ENGANCHE], hebras, r)


def acometida(x, y, r, casas, arbol, altos):
    """Un cable, o dos, de un poste al alero de una casa baja que tenga a mano."""
    p = shapely.Point(x, y)
    k = [i for i in arbol.query(p, predicate="dwithin", distance=20.0) if 2.6 < altos[i] < 7.2]
    r.shuffle(k)
    for i in k[:5]:
        q = shapely.ops.nearest_points(casas[i][0].exterior, p)[0]
        l = math.hypot(q.x - x, q.y - y)
        if l < 4 or any(j != i and altos[j] > 4.6 for j in arbol.query(shapely.LineString([(x, y), (q.x, q.y)]), predicate="intersects")):
            continue
        alto = min(float(altos[i]) - .30, 5.9)
        return mazo([x, y, ENGANCHE - .12], [q.x, q.y, alto], 1 + int(r.random() < .3), r, 1.6)
    return []
