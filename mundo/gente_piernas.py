# -*- coding: utf-8 -*-
"""Pantalon corto y pies descalzos para quien esta en la arena. Lo usa haz_gente.py.
A cada persona se le corta el pantalon por un plano (y se le quitan los zapatos), y de ahi para abajo se le ponen unas pantorrillas y unos pies de verdad: los de los dos modelos de Rocketbox que van descalzos.
Todos los adultos de Rocketbox del mismo sexo llevan el mismo esqueleto al milimetro, asi que encajan sin tocarlos; a los niños se les encogen segun sus huesos.
La piel va en dos laminas aparte (una por sexo), con su color dejado en gris medio: el tono de cada uno lo pone el sombreador."""
import math
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import gente as G  # noqa: E402
import numpy as np  # noqa: E402

I = G.I
CLASE = 15
DE = {"f": "Sports_Female_01", "m": "Sports_Male_01"}
NO = ("Female_Adult_02", "Female_Child_02")                                   # con falda o tunica: no van
LADO = {s: [I["%s %s" % (s, h)] for h in ("Thigh", "Calf", "Foot")] for s in "LR"}


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def recorta(A, tri, z0, abajo=False):
    """Triangulos de `tri` por encima (o por debajo) del plano z = z0. A = dict de arrays por punto. Devuelve A con los puntos nuevos detras, y los triangulos."""
    s = -1. if abajo else 1.
    d = s * (A["p"][:, 2] - z0)
    e = d[tri] > 0
    n = e.sum(1)
    fuera, nuevos, llave = [tri[n == 3]], [], {}

    def corte(i, j):
        k = (min(i, j), max(i, j))
        if k not in llave:
            llave[k] = len(A["p"]) + len(nuevos)
            nuevos.append((*k, d[k[0]] / (d[k[0]] - d[k[1]])))
        return llave[k]
    T = []
    for q, v in zip(tri[(n == 1) | (n == 2)], e[(n == 1) | (n == 2)]):
        if v.sum() == 1:
            a = int(np.argmax(v))
            i, j, k = q[a], q[(a + 1) % 3], q[(a + 2) % 3]
            T.append((i, corte(i, j), corte(i, k)))
        else:
            a = int(np.argmin(v))
            i, j, k = q[a], q[(a + 1) % 3], q[(a + 2) % 3]
            x, y = corte(i, j), corte(i, k)
            T += [(x, j, k), (x, k, y)]
    if T:
        fuera.append(np.array(T))
    if nuevos:
        N = np.array(nuevos)
        i, j, t = N[:, 0].astype(int), N[:, 1].astype(int), N[:, 2]
        B = {k: A[k][i] * (1 - t.reshape(-1, *[1] * (A[k].ndim - 1))) + A[k][j] * t.reshape(-1, *[1] * (A[k].ndim - 1)) for k in ("p", "n", "uv", "a")}
        B["z"], B["c"] = A["z"][i], A["c"][i]
        W = np.zeros((len(N), len(G.HUESOS)))
        for q, u in ((i, 1 - t), (j, t)):
            for k in range(4):
                np.add.at(W, (np.arange(len(N)), A["h"][q, k]), A["w"][q, k] * u)
        B["h"] = np.argsort(-W, 1)[:, :4]
        B["w"] = np.take_along_axis(W, B["h"], 1)
        B["w"] /= B["w"].sum(1, keepdims=True)
        A = {k: np.concatenate([A[k], B[k]]) for k in A}
    return A, np.concatenate(fuera).astype(int)


def bajo(per, nom, obra):
    """La altura a la que acaba la tela, si ya va en pantalon corto. None = pantalon largo."""
    if "p" not in G.PIEL.get(nom, ""):
        return None
    _, _, _, pi = G.mascara_cuerpo(obra + "/fuente/" + nom + "_body.png", nom, per)
    z, uv, c = G.zonas(per, 0, nom), per["uv0"], per["c0"]
    piel = pi[np.clip(((1 - uv[:, 1]) * 1023).astype(int), 0, 1023), np.clip((uv[:, 0] * 1023).astype(int), 0, 1023)] > .5
    q, h = (z == G.ABAJO) & (c == 0), per["p0"][:, 2]
    r = per["P0"][I["L Calf"]][2]
    for a in np.arange(r * .75, r * 1.7, .01):                                # de abajo arriba: donde la tela pasa a ser mayoria y ya no deja de serlo
        w = [q & (abs(h - b) < .012) for b in (a, a + .02, a + .04)]
        if all(x.sum() > 6 and piel[x].mean() < .5 for x in w):
            return float(a)
    return None


class Piernas:
    def __init__(self, obra):
        self.per = {s: G.lee_persona(obra, n) for s, n in DE.items()}

    def de(self, per, sexo, nivel, tope):
        """Pantorrillas y pies en el cuerpo en reposo de `per`, hasta la altura `tope`."""
        s = self.per[sexo]
        A = {k: s["%s%d" % (k, nivel)].astype(float) if k not in "hc" else s["%s%d" % (k, nivel)].astype(int) for k in ("p", "n", "uv", "h", "w", "a", "c")}
        tri = s["f%d" % nivel].astype(int)
        A["z"] = np.full(len(A["p"]), 0 if sexo == "f" else 1)
        P, L = A["p"].copy(), np.where(np.isin(A["h"][:, 0], LADO["L"]), 0, np.where(np.isin(A["h"][:, 0], LADO["R"]), 1, -1))
        for i, q in enumerate("LR"):
            ks, ts, kt, tt = s["P0"][I[q + " Calf"]], s["P0"][I[q + " Foot"]], per["P0"][I[q + " Calf"]], per["P0"][I[q + " Foot"]]
            v = L == i
            g = np.linalg.norm(kt - tt) / np.linalg.norm(ks - ts)            # cuanto encoge
            g = g if abs(g - 1) > .02 else 1.
            t = (P[v, 2] - ts[2]) / (ks[2] - ts[2])
            eje = lambda a, b: a[:2] + np.clip(t, 0, 1.6)[:, None] * (b[:2] - a[:2])  # noqa: E731
            A["p"][v, :2] = eje(tt, kt) + (P[v, :2] - eje(ts, ks)) * (g ** .92)
            A["p"][v, 2] = np.where(t > 0, tt[2] + t * (kt[2] - tt[2]), P[v, 2] * tt[2] / ts[2])
        # solo la pierna: ni tronco ni la otra lamina
        f = tri[(L[tri] >= 0).all(1) & (A["c"][tri[:, 0]] == 0)]
        A, f = recorta(A, f, tope, True)
        u = np.unique(f)
        m = np.full(len(A["p"]), -1)
        m[u] = np.arange(len(u))
        A = {k: A[k][u] for k in A}
        A["uv"] = np.stack([np.clip(A["uv"][:, 0], 0, 1), (1 - np.clip(A["uv"][:, 1], 0, 1)) * 2 / 3], 1)
        A["c"][:] = CLASE
        A["lado"] = np.where(np.isin(A["h"][:, 0], LADO["L"]), 0, 1)
        return A, m[f]


def de_playa(P, per, sexo, nivel, A, tri, zc):
    """El mismo cuerpo con el pantalon cortado a la altura zc y descalzo. A = los puntos ya listos para el paquete. Devuelve (A con los puntos nuevos detras, triangulos descalzo, triangulos con sus zapatos)."""
    n0 = len(A["p"])
    zt = A["z"][tri[:, 0]]
    cuerpo = A["c"][tri[:, 0]] == 0
    pant, zap = cuerpo & (zt == G.ABAJO), cuerpo & (zt == G.CALZADO)
    B, T = recorta(A, tri[pant], zc)
    L, f = P.de(per, sexo, nivel, zc + .045)
    # ---- los puntos del bajo del pantalon: copia, porque los del cuerpo entero no se tocan
    cerca = np.unique(T[(B["p"][T, 2] < zc + .11).any(1)])
    m = np.arange(len(B["p"]))
    m[cerca] = len(B["p"]) + np.arange(len(cerca))
    C = {k: B[k][cerca].copy() for k in B}
    T = m[T]
    eje = {i: (per["P0"][I[q + " Foot"]], per["P0"][I[q + " Calf"]], per["P0"][I[q + " Thigh"]]) for i, q in enumerate("LR")}

    def centro(i, z):
        a, b, c = eje[i]
        t, u = (z - a[2]) / (b[2] - a[2]), (z - b[2]) / (c[2] - b[2])
        return np.where((z < b[2])[:, None], a[:2] + t[:, None] * (b[:2] - a[:2]), b[:2] + u[:, None] * (c[:2] - b[:2]))
    for i, q in enumerate("LR"):
        v = np.where(np.isin(C["h"][:, 0], LADO[q]))[0]
        k = L["lado"] == i
        if not len(v) or not k.any():
            continue
        e, g = C["p"][v, :2] - centro(i, C["p"][v, 2]), L["p"][k, :2] - centro(i, L["p"][k, 2])
        r, rl = np.hypot(*e.T), np.hypot(*g.T)
        an, al, zl = np.arctan2(e[:, 1], e[:, 0]), np.arctan2(g[:, 1], g[:, 0]), L["p"][k, 2]
        for j in range(len(v)):                                               # que la tela quede por fuera de la pierna, y el bajo un poco volado
            d = np.abs((al - an[j] + math.pi) % (2 * math.pi) - math.pi)
            w = (d < .5) & (np.abs(zl - C["p"][v[j], 2]) < .05)
            quiere = (rl[w].max() if w.any() else 0) + .006
            b = suave(zc + .11, zc + .01, C["p"][v[j], 2])
            r1 = r[j] + (max(quiere, r[j]) - r[j]) * b + .010 * b * b
            C["p"][v[j], :2] = centro(i, C["p"][v[j:j + 1], 2])[0] + e[j] / max(r[j], 1e-6) * r1
        # y la pierna, por dentro del bajo, se mete un poco
        x = L["p"][k]
        x[:, :2] = centro(i, x[:, 2]) + g * (1 - .16 * suave(zc - .004, zc + .03, x[:, 2]))[:, None]
        L["p"][k] = x
    L["a"] = np.clip(L["a"], .3, 1) * (1 - .42 * suave(zc - .055, zc - .002, L["p"][:, 2]))
    nb, nc = len(B["p"]), len(C["p"])
    D = {k: np.concatenate([B[k], C[k], L[k]]) for k in A}
    t = np.concatenate([tri[~pant & ~zap], T, f + nb + nc])
    assert (D["p"][:n0] == A["p"]).all()
    # con sus zapatos: el pie se quita y la pierna entra en el zapato
    alto = np.percentile(A["p"][np.unique(tri[zap]), 2], 97) if zap.any() else 0.
    pie = L["p"][f, 2].max(1) < min(alto - .004, .10)
    z = np.concatenate([tri[~pant & ~zap], tri[zap], T, f[~pie] + nb + nc])
    return D, t, z


def lamina(sexo, obra):
    """La piel de las piernas en gris medio (0,5 en luz) y su relieve, en laminas como las de la gente. De la lamina entera solo se guardan las pantorrillas y los pies."""
    import io
    from PIL import Image, ImageDraw, ImageFilter
    f, per = obra + "/fuente/" + DE[sexo], G.lee_persona(obra, DE[sexo])
    a = np.asarray(Image.open(f + "_body.png").convert("RGB"))
    L, r = np.isin(per["h0"][:, 0], LADO["L"] + LADO["R"]), per["P0"][I["L Calf"]][2]
    T = per["f0"][(L[per["f0"]] & (per["p0"][per["f0"], 2] < r + .19)).all(1) & (per["c0"][per["f0"][:, 0]] == 0)]
    M = Image.new("L", (1024, 1024))
    d = ImageDraw.Draw(M)
    uv = np.stack([per["uv0"][:, 0], 1 - per["uv0"][:, 1]], 1) * 1024
    for t in T:
        d.polygon([tuple(q) for q in uv[t]], fill=255)
    m = np.asarray(M.filter(ImageFilter.MaxFilter(9))) > 0
    lin = G.lineal(a)
    med = np.median(lin[np.asarray(M) > 0], 0)
    x = np.clip(lin / med * .5, 0, 1)
    x[~m] = .5
    s8 = np.clip(np.round(np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 1e-9, None) ** (1 / 2.4) - .055) * 255), 0, 255).astype(np.uint8)
    A, B = np.full((1536, 1024, 4), 188, np.uint8), np.full((768, 512, 3), (128, 128, 255), np.uint8)
    A[..., 3] = 255
    A[:1024, :, :3] = s8
    b = np.asarray(Image.open(f + "_body_normal.png").convert("RGB").resize((512, 512))).copy()
    b[~np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((512, 512)))[..., None].repeat(3, 2).astype(bool)] = 128
    b[..., 2] = np.where(b[..., 2] == 128, 255, b[..., 2])
    B[:512] = b
    sale = []
    for q, c in ((A, 86), (B, 88)):
        t = io.BytesIO()
        Image.fromarray(q).save(t, "WEBP", quality=c, method=5, exact=True)
        sale.append(np.frombuffer(t.getvalue(), np.uint8))
    return sale
