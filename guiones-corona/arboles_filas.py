# -*- coding: utf-8 -*-
"""Las plantaciones: dónde hay árboles en filas, su rumbo y sus dos separaciones, leído en la foto parcela a parcela con la transformada de Fourier.

1. En la transformada de una parcela plantada salen picos limpios: el de las filas y el de los árboles dentro de la fila. Se afinan hasta el centímetro.
2. La fase de cada pico dice dónde cae cada fila: con eso se comprueba el dibujo en la foto (en la fila hay copa, entre filas no) y se ve hasta dónde llega.
3. Lo que sobra de la parcela se vuelve a mirar, por si tiene otra plantación con otro rumbo.
Uso: python -I arboles_filas.py corona parte de          escribe bajado\\limpio\\arboles_corona\\campos_<corona>_<parte>.json
     python -I arboles_filas.py mira corona ref …        dice lo medido en esas parcelas"""
import math
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arboles_ver as V
import comun as c
import coronas as Q
import numpy as np
import cv2
import shapely
from scipy import ndimage as nd
from skimage.feature import peak_local_max
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

r = V.r
PMIN, PMAX = 2.2, 13.0                    # separaciones que se buscan, en metros


def partes(g):
    if g.is_empty:
        return []
    return [g] if g.geom_type == "Polygon" else [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]


def dentro(g, v):
    """Máscara de un polígono sobre la vista."""
    m = np.zeros(v.copa.shape, np.uint8)
    for p in partes(g):
        for k, a in enumerate([p.exterior, *p.interiors]):
            q = np.asarray(a.coords)[:, :2]
            cv2.fillPoly(m, [np.round(np.stack([(q[:, 0] - v.x0) / r - .5, (v.y1 - q[:, 1]) / r - .5], 1)).astype(np.int32)], int(k == 0))
    return m > 0


def contorno(m, v, minimo=200.):
    """De máscara a polígonos en metros."""
    cs, je = cv2.findContours(m.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    P = []
    for k, a in enumerate(cs):
        if je[0][k][3] >= 0 or len(a) < 4:
            continue
        z = lambda a: [(v.x0 + (x + .5) * r, v.y1 - (y + .5) * r) for x, y in a[:, 0]]
        h = [z(cs[i]) for i in range(len(cs)) if je[0][i][3] == k and cv2.contourArea(cs[i]) * r * r > 60]
        g = Polygon(z(a), h).buffer(0).simplify(.6)
        P += [q for q in partes(g) if q.area >= minimo]
    return P


def en(g, k, v):
    """La transformada de g en una frecuencia cualquiera (este, norte), con el 0,0 en el origen del mapa."""
    n, m = g.shape
    x, y = v.x0 + (np.arange(m) + .5) * r, v.y1 - (np.arange(n) + .5) * r
    k = np.atleast_2d(k)
    return np.array([np.exp(-2j * np.pi * q[1] * y) @ (g @ np.exp(-2j * np.pi * q[0] * x)) for q in k])


def afina(g, k, v, paso):
    """El pico, con precisión: se va acercando la lupa."""
    n, m = g.shape
    x, y = (np.arange(m) + .5 - m / 2) * r, -(np.arange(n) + .5 - n / 2) * r
    k = np.array(k, float)
    for _ in range(6):
        d = np.linspace(-1, 1, 5) * paso
        A = np.abs(np.exp(-2j * np.pi * np.outer(k[1] + d, y)) @ g @ np.exp(-2j * np.pi * np.outer(k[0] + d, x)).T)
        i, j = np.unravel_index(A.argmax(), A.shape)
        k += (d[j], d[i])
        paso *= .5
    return k


def malla(img, m):
    """img: cuánto de copa hay en cada píxel; m: dónde mirar. -> (g, picos [(frecuencia, claro, fuerza)]) o None"""
    w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5 / r) * m
    ancho = cv2.GaussianBlur(img * w, (0, 0), 9 / r) / np.maximum(cv2.GaussianBlur(w, (0, 0), 9 / r), 1e-3)          # sin los cambios lentos
    g = ((img - ancho) * w).astype(np.float32)
    if float((g * g).sum()) <= 0:
        return None
    n = max(1024, 1 << int(math.ceil(math.log2(max(img.shape) * 1.5))))
    G = np.fft.rfft2(g, (n, n))
    h = int(n * r * .52)                                                                   # solo hacen falta las separaciones de 2 m para arriba
    G = np.concatenate([G[-h:, :h + 1], G[:h + 1, :h + 1]])                                # fila h = frecuencia 0
    P = (G.real ** 2 + G.imag ** 2).astype(np.float32)
    ky, kx = np.arange(-h, h + 1)[:, None] / (n * r), np.arange(0, h + 1)[None] / (n * r)
    k = np.hypot(kx, ky)
    zona = (k > 1 / PMAX) & (k < 1 / PMIN) & ((kx > 0) | (ky > 0))
    b = np.minimum((k * 60).astype(int), 40)                                               # cuánto sobresale del ruido de su anillo
    med = np.array([np.median(P[b == q]) if (b == q).any() else 1 for q in range(41)])
    med = np.maximum(nd.uniform_filter1d(med, 3), 1e-9)
    S = P / med[b]
    B = np.where(zona, P, 0)
    lado = max(3, int(n * r / math.sqrt(m.sum() * r * r) * 1.2))                               # lo ancho que es un pico
    picos = []
    for _ in range(12):
        i, j = np.unravel_index(B.argmax(), B.shape)
        if B[i, j] <= 0:
            break
        picos.append((np.array([j / (n * r), -(i - h) / (n * r)]), float(S[i, j]), float(P[i, j])))
        B[max(0, i - lado):i + lado + 1, max(0, j - lado):j + lado + 1] = 0
        if j <= lado:                                                                      # el espejo, cerca de kx = 0
            z = 2 * h - i
            B[max(0, z - lado):z + lado + 1, 0:lado - j + 1] = 0
    return (g, picos, 1 / (n * r)) if picos else None


def forma(z, m, radio):
    """La mancha sin dientes ni agujeros: cierra y abre con un disco, a 1 m por píxel, que a 0,25 tarda diez veces más."""
    n, w = z.shape
    p = lambda a: cv2.resize(a.astype(np.float32), (max(1, w // 4), max(1, n // 4)), interpolation=cv2.INTER_AREA)
    b = int(radio + .5) + 2
    q = cv2.copyMakeBorder((p(z) > .5).astype(np.uint8), b, b, b, b, cv2.BORDER_CONSTANT)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(radio + .5) + 1,) * 2)
    q = cv2.morphologyEx(cv2.morphologyEx(q, cv2.MORPH_CLOSE, k), cv2.MORPH_OPEN, k)[b:-b, b:-b]
    et, ne = nd.label(q)
    if ne:
        tam = np.bincount(et.ravel())
        tam[0] = 0
        q = (tam[et] > 260).astype(np.uint8)
    return (cv2.resize(q.astype(np.float32), (w, n), interpolation=cv2.INTER_LINEAR) > .5) & m


def una(v, img, m, modo="verde"):
    """Busca una plantación en la máscara m. -> dict con todo lo medido, o None."""
    R = malla(img, m)
    if not R:
        return None
    g, picos, paso = R
    k1, c1, p1 = picos[0]
    for q, cl, p in picos[1:]:                                                              # ¿el más fuerte es el doble de la separación de verdad?
        if np.hypot(*(q * 2 - k1)) < 3 * paso and p > .15 * p1:
            k1, c1, p1 = q, cl, p
            break
    k1 = afina(g, k1, v, paso)
    f1 = en(g, k1, v)[0]
    n1 = k1 / np.hypot(*k1)
    D = 1 / np.hypot(*k1)
    seg = None
    for q, cl, p in picos[1:]:
        sen = abs(n1[0] * q[1] - n1[1] * q[0]) / np.hypot(*q)
        if sen > .5 and cl > max(20, .025 * c1):
            q = afina(g, q, v, paso)
            # ¿y si hay un árbol también en medio? (un marco de 3 m con uno grande y uno pequeño parece de 6)
            fu = lambda k0: max(((abs(z) ** 2, k0 + a * k1) for a, z in zip((-2, -1, 0, 1, 2), en(g, [k0 + a * k1 for a in (-2, -1, 0, 1, 2)], v))), key=lambda z: z[0])
            u_ = np.array([-n1[1], n1[0]])
            if 1 / abs(q @ u_) >= 3.8:
                (p2, k2_), (p1_, _) = fu(2 * q), fu(q)
                if p2 > .5 * p1_:
                    q = afina(g, k2_, v, paso / 2)
            seg = (q, cl, en(g, q, v)[0])
            break
    n, w = img.shape
    X, Y = v.x0 + (np.arange(w) + .5) * r, v.y1 - (np.arange(n) + .5) * r
    onda = lambda k, f: np.cos(2 * np.pi * (k[0] * X[None] + k[1] * Y[:, None]) + np.angle(f)).astype(np.float32)
    # hasta dónde llega: la fuerza de las filas en cada sitio, con la fase de toda la parcela
    o1 = onda(k1, f1)
    s = 1.05 * D / r
    pes = cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)
    A = cv2.GaussianBlur(np.where(m, img, 0).astype(np.float32) * o1, (0, 0), s) * 2 / np.maximum(pes, .15)
    media = cv2.GaussianBlur(np.where(m, img, 0).astype(np.float32), (0, 0), s) / np.maximum(pes, .15)
    z = A[m]
    if not len(z) or z.max() <= 0:
        return None
    tipo = float(np.median(z[z > .5 * np.quantile(z, .97)]))
    zona = forma(m & (A > .42 * tipo) & (A > .10), m, .7 * D)
    if not zona.any():
        return None
    fil, ent = zona & (o1 > .80), zona & (o1 < -.80)
    q = dict(k1=k1, c1=c1, f1=float(np.angle(f1)), filas=float(D), rumbo=float(math.degrees(math.atan2(-n1[1], n1[0])) % 180), en_fila=float(img[fil].mean()), entre=float(img[ent].mean()),
             zona=zona, area=float(zona.sum() * r * r), arboles=None, origen=None, k2=None, c2=0., toda=float(zona.sum() / m.sum()))
    # los árboles dentro de la fila
    u = np.array([-n1[1], n1[0]])
    if seg is not None:
        k2, c2, f2 = seg
        M = np.linalg.inv(np.array([k1, k2]))                                                 # columnas: los dos pasos
        a, b = M[:, 0], M[:, 1]
        o = M @ np.array([-np.angle(f1) / 2 / np.pi, -np.angle(f2) / 2 / np.pi])
        for _ in range(20):
            if a @ a > b @ b:
                a, b = b, a
            t = round(float(a @ b) / float(a @ a))
            if t == 0:
                break
            b = b - t * a
        T = float(np.hypot(*a))
        F_ = float(abs(a[0] * b[1] - a[1] * b[0]) / T)
        nudo = (onda(k1, f1) + onda(k2, f2)) / 2
        en1, en0 = zona & (nudo > .72), zona & (o1 > .8) & (nudo < .15)
        q["en_nudo"], q["en_hueco"] = float(img[en1].mean()) if en1.any() else 0., float(img[en0].mean()) if en0.any() else 0.
        q.update(k2=k2, c2=c2, f2=float(np.angle(f2)))
        if (q["en_nudo"] - q["en_hueco"] > .10 or c2 > 90) and T > 1.6:
            q.update(arboles=T, filas=F_, rumbo=float(math.degrees(math.atan2(a[0], a[1])) % 180), origen=[float(o[0]), float(o[1])], pasos=[a.tolist(), b.tolist()])
    if q["origen"] is None:
        q["origen"] = (n1 * (-q["f1"] / 2 / np.pi) * D).tolist()                             # un punto de una fila
    # el origen, cerca del campo y no a kilómetros
    I, J = np.nonzero(zona)
    ce = np.array([X[int(J.mean())], Y[int(I.mean())]])
    if q["arboles"]:
        B_ = np.array(q["pasos"]).T
        o = np.array(q["origen"])
        q["origen"] = (o + B_ @ np.round(np.linalg.solve(B_, ce - o))).tolist()
    else:
        o = np.array(q["origen"])
        q["origen"] = (o + n1 * round(float((ce - o) @ n1) / D) * D + u * float((ce - o) @ u)).tolist()
    # las copas: lo verde o, en almendros y olivos de hoja gris, lo oscuro
    copa = img > .5
    if modo == "verde" or (v.copa & fil).sum() > .6 * (copa & fil).sum():
        copa = v.copa
    cop = copa & zona
    q["verde"] = float(cop.sum() / zona.sum())
    for nn, zz in (("L", v.Ls), ("a", v.a), ("b", v.b), ("grano", v.grano)):
        q[nn] = float(zz[cop].mean()) if cop.any() else None
    su = zona & ~copa & (o1 < 0)
    for nn, zz in (("suelo_L", v.Ls), ("suelo_a", v.a), ("suelo_b", v.b)):
        q[nn] = float(np.median(zz[su])) if su.any() else None
    # cuántas copas se ven, sin saber nada de filas: si son bastantes más que los nudos, el dibujo encontrado no es el de los árboles
    s = .22 * min(D, q["arboles"] or D)
    su = cv2.GaussianBlur(img, (0, 0), s / r)
    q["copas_vistas"] = int((zona[tuple(peak_local_max(su, min_distance=max(2, int(1.4 * s / r)), threshold_abs=.33).T)]).sum())
    # cuántos quedan en pie, y lo ancha que es la copa
    if q["arboles"]:
        N = nudos(q, zona, v)
        i, j = v.pix(N[:, 0], N[:, 1])
        d = cv2.blur((copa & m).astype(np.float32), (5, 5))
        hay = nd.map_coordinates(d, [i, j], order=1) > .4 if len(N) else np.zeros(0, bool)
        q["nudos"], q["llena"] = int(len(N)), float(hay.mean()) if len(N) else 0.
        tira = q["verde"] * q["filas"] / max(q["llena"], .4)                                # si se tocan en la fila, el ancho de la fila
        q["copa"] = tira if tira > .9 * q["arboles"] else 2 * math.sqrt(q["verde"] * q["filas"] * q["arboles"] / max(q["llena"], .3) / math.pi)
    else:
        q["llena"] = float((copa & fil).sum() / max(1, fil.sum()))
        q["copa"] = q["verde"] * q["filas"] / max(q["llena"], .4)
    return q


def nudos(q, zona, v):
    a, b = np.array(q["pasos"])
    o = np.array(q["origen"])
    I, J = np.nonzero(zona)
    x, y = v.x0 + (J[[0, -1]] + .5) * r, None
    lx, ly = v.x0 + np.array([J.min(), J.max()]) * r, v.y1 - np.array([I.max(), I.min()]) * r
    e = np.array([(x, y) for x in lx for y in ly]) - o
    M = np.linalg.inv(np.array([a, b]).T)
    s = e @ M.T
    i0, j0 = np.floor(s.min(0)).astype(int)
    i1, j1 = np.ceil(s.max(0)).astype(int)
    A, B = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing="ij")
    P = o + A.ravel()[:, None] * a + B.ravel()[:, None] * b
    i, j = v.pix(P[:, 0], P[:, 1])
    i, j = np.round(i).astype(int), np.round(j).astype(int)
    d = (i >= 0) & (j >= 0) & (i < zona.shape[0]) & (j < zona.shape[1])
    d[d] = zona[i[d], j[d]]
    return P[d]


def vale(q):
    """¿Es de verdad una plantación? Dibujo claro, copa en la fila y suelo entre filas."""
    if q["a"] is None or q["a"] < -7.2 or not .03 < q["verde"] < .95 or q["area"] < 260:
        return False
    d = q["en_fila"] - q["entre"]
    dn = q["en_nudo"] - q["en_hueco"] if q["arboles"] else 0
    gris = q["suelo_a"] is not None and q["suelo_a"] - q["a"] > 1.4 and q["b"] > 0                       # hoja gris o árbol pequeño: más verde que el suelo, aunque no sea verde
    if (q["a"] > -1.3 and not (gris and (dn > .16 or (d > .3 and q["filas"] > 3.5)))) or q["b"] < -1.5:
        return False
    if q["arboles"] and dn > .10 and q["copas_vistas"] > 1.4 * q["nudos"] and q["filas"] > 6.5 and q["arboles"] > 4:
        return False
    # dos picos muy limpios, el de las filas y el de los árboles: es un huerto aunque las copas casi se toquen
    if q["arboles"] and 2.2 <= q["filas"] <= 11 and q["filas"] * q["arboles"] > 6 and q["c1"] > 250 and q["c2"] > 90 and d > .12 and q["llena"] * q["nudos"] >= 9:
        return True
    if q["filas"] < 4.2 and (q["arboles"] or 9) < 4.2 and d < .36:                          # un jardín con muchos árboles sin orden
        return False
    if q["arboles"]:
        if dn > .10:
            return 2.2 <= q["filas"] <= 11 and q["filas"] * q["arboles"] > 6 and q["c1"] > 40 and d > .16 and q["llena"] > .3 and q["llena"] * q["nudos"] >= 7
    # solo filas: los bancales de hortaliza también las tienen, pero cada 8 o 9 m y casi sin hueco
    return 2.6 <= q["filas"] <= 7.7 and q["llena"] > .5 and q["area"] > 700 and (q["c1"] > 100 and d > .42 or q["c1"] > 1500 and d > .28 and q["verde"] < .8)


def lee_campo(v, g, vueltas=5):
    """Las plantaciones de una parcela, una tras otra. -> lista (con `vale` dicho en cada una)"""
    m = dentro(g, v) & ~v.negro
    sale = []
    for _ in range(vueltas):
        if m.sum() * r * r < 380 or (v.copa & m).sum() < .03 * m.sum():
            break
        suelo = np.median(v.Ls[m])
        oscuro = np.clip((suelo + 3 - v.Ls) / 14, 0, 1) * (v.b > -4)
        L = []
        for modo, img in (("verde", cv2.GaussianBlur(np.maximum(v.verde, .75 * v.copa), (0, 0), .35 / r)), ("oscuro", cv2.GaussianBlur(oscuro.astype(np.float32), (0, 0), .35 / r))):
            q = una(v, img.astype(np.float32), m, modo)
            if q:
                q["modo"], q["vale"] = modo, vale(q)
                if not q["vale"] and q["toda"] < .7 and q["en_fila"] - q["entre"] > .2 and q["area"] > 700:      # está en un trozo de la parcela: se mira solo ese trozo
                    z = una(v, img.astype(np.float32), m & (cv2.distanceTransform((~q["zona"]).astype(np.uint8), cv2.DIST_L2, 5) < 3 / r), modo)
                    if z:
                        z["modo"], z["vale"] = modo, vale(z)
                        q = z if z["vale"] else q
                L.append(q)
        if not L:
            break
        q = max(L, key=lambda q: (q["vale"], (q["en_nudo"] - q["en_hueco"] if q["arboles"] else 0) + .5 * (q["en_fila"] - q["entre"])))
        sale.append(q)
        if not q["vale"]:
            break
        m = m & (cv2.distanceTransform((~q["zona"]).astype(np.uint8), cv2.DIST_L2, 5) > 1.5 / r)
        m = forma(m, m, 5)
    return sale


def vista_de(g, margen=6):
    x0, y0, x1, y1 = [round(q * 4) / 4 for q in g.bounds]
    return V.Vista(x0 - margen, y0 - margen, x1 + margen, y1 + margen)


def candidatas(b):
    """Las parcelas donde puede haber plantaciones: las rústicas y las urbanas grandes casi sin casa. [(ref, polígono)]"""
    L = []
    for ref, g in b["parcelas"].items():
        rus = len(ref) == 14 and ref[5].isalpha()
        if g.area < 450 or (not rus and (g.area < 1500 or b["huella"].get(ref, 0) > .25 * g.area)):
            continue
        L.append((ref, g))
    return L


def limpia(q, v):
    """Lo que se guarda."""
    z = {n: (round(float(a), 4) if isinstance(a, (float, np.floating)) else a) for n, a in q.items() if n not in ("zona", "k1", "k2", "pasos")}
    z["k1"] = [round(float(a), 6) for a in q["k1"]]
    z["k2"] = [round(float(a), 6) for a in q["k2"]] if q["k2"] is not None else None
    z["pasos"] = [[round(a, 4) for a in b] for b in q["pasos"]] if "pasos" in q else None
    z["origen"] = [round(a, 2) for a in q["origen"]]
    z["poligonos"] = [[[[round(x, 1), round(y, 1)] for x, y in h.coords] for h in [g.exterior, *g.interiors]] for g in contorno(q["zona"], v)]
    return z


if __name__ == "__main__":
    import arboles_base as B
    if sys.argv[1] == "mira":
        b = B.lee(int(sys.argv[2]))
        for ref in sys.argv[3:]:
            g = b["parcelas"][ref]
            for q in lee_campo(vista_de(g), g):
                print(ref, {k: (round(float(z), 2) if isinstance(z, float) else z) for k, z in q.items() if k not in ("zona", "k1", "k2", "pasos")})
        sys.exit()
    k, p, de = [int(q) for q in sys.argv[1:4]]
    t0 = time.time()
    b = B.lee(k)
    zona = b["zona"]
    shapely.prepare(zona)
    inv = b["invernaderos"] + b["agua"] + b["casas"]
    TI = shapely.STRtree(inv)
    C = [(ref, g) for ref, g in candidatas(b) if zona.intersects(g)]
    C.sort(key=lambda q: (q[1].centroid.x // 1000, q[1].centroid.y // 1000, q[0]))
    C = C[len(C) * p // de:len(C) * (p + 1) // de]
    sale, sin, foto = [], 0, box(*(q - z for q, z in zip(c.R3, (c.E0, c.N0) * 2)))
    f = os.path.join(V.HECHO, "campos_%d_%d.json" % (k, p))

    for n, (ref, g) in enumerate(C):
        g = g.intersection(foto)                                                           # lo que se sale de los 9 x 9 km no tiene foto
        if g.is_empty:
            continue
        a = g.bounds
        if a[2] - a[0] > 450 or a[3] - a[1] > 450:                                         # las grandes, a trozos de 400 m, que un proceso de más de 1 GB se queda en pausa
            Z = [(x, y) for x in range(int(a[0] // 400) * 400, int(a[2]) + 1, 400) for y in range(int(a[1] // 400) * 400, int(a[3]) + 1, 400)]
            T = [("%s#%d_%d" % (ref, x, y), g.intersection(box(x, y, x + 400, y + 400))) for x, y in Z]
        else:
            T = [(ref, g)]
        for ref_, g_ in T:
            if g_.area < 400 or not zona.intersects(g_):
                continue
            i = TI.query(g_, predicate="intersects")
            h = g_.difference(unary_union([inv[q] for q in i]).buffer(.5)) if len(i) else g_
            if h.area < 400:
                continue
            v = vista_de(g_)
            if v.negro.mean() > .95:
                sin += 1
                continue
            for q in lee_campo(v, h.buffer(-.5)):
                z = limpia(q, v)
                z["ref"] = ref_
                sale.append(z)
        if n % 60 == 59:
            print("  %d de %d, %d plantaciones, %.0f s" % (n + 1, len(C), sum(z["vale"] for z in sale), time.time() - t0), flush=True)
    c.guarda_json(f, sale, separators=(",", ":"))
    print("corona", k, "parte", p, "|", len(C), "parcelas (%d sin foto)" % sin, "|", sum(z["vale"] for z in sale), "plantaciones, %.1f ha" % (sum(z["area"] for z in sale if z["vale"]) / 1e4), "en %.0f s" % (time.time() - t0), flush=True)
