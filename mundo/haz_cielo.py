# -*- coding: utf-8 -*-
"""Cuanto cielo ve cada sitio del barrio, un punto por metro. Va al final de la cadena: lee lo que ya esta hecho (teselas\\*.pack: casas, tapias y plantas; suelo\\: el terreno).

    python haz_cielo.py [--hoja]      ->  cielo\\cielo.webp (sin perdida) y cielo\\cielo.json;  --hoja: ademas cielo\\hoja.jpg para mirarlo

    rojo    cielo que ve el suelo, 0 .. 1 (sobre una casa: el que ve su tejado)
    verde   pinocha: cuanto pino hay encima, 0 .. 1
    azul    altura del suelo: z0 + azul * rango metros (cielo.json)

y campo.webp, de los mismos puntos:

    rojo    hierba seca y matojos: cuanta crece ahi, 0 .. 1 (solares, cultivos, parques y orillas; nada en calles, aceras, casas y patios)
    verde   metros al borde de la calzada: verde * 5.28 - 4, menos por dentro (fino junto al bordillo; de 1,2 para dentro, a medio metro)
    azul    tierra suelta alrededor, 0 .. 1: el polvo que llega al borde del asfalto
    alfa    255 = hierba seca y alta; 128 = matojos verdes y bajos

y calzada.webp: el color del asfalto en cada franja de la calle, de la foto aerea y sin coches, sombras ni pintura: los carriles pardos y las orillas claras de verdad. Fuera de la calle, donde alfa vale 128, el color al sol del suelo que alguien ha mirado en la calle (datos/calles/*.json, lista `suelos`); en lo demas, 255. En la calzada, 128 = junto al bordillo pintado de amarillo, donde no hay tira de mortero.

y altura.f16: metros sobre z0 de lo que se pisa, un punto cada 2 m (numeros de 16 bits con coma), colocado igual.

La imagen se repite: el punto (x, y) del barrio cae en la columna x mod ancho y la fila y mod alto. Asi vale para cualquier recorte y no hay que contar desde donde empieza.
La cuenta: 16 rumbos alrededor de cada punto; en cada uno, lo mas alto que asoma hasta 50 m. Las copas no tapan del todo: se cuentan aparte, con lo que dejan pasar."""
import glob
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
import numpy as np
from PIL import Image, ImageDraw
from scipy import fft, ndimage

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, _JUEGO + "/pipeline/lib"]
import pack  # noqa: E402

SALE, L = os.path.join(AQUI, "cielo"), 250
RUMBOS, PASOS = 16, [1, 1.5, 2.2, 3.2, 4.6, 6.6, 9.4, 13, 18, 25, 35, 50]
MARGEN = 64
# especie: cuanto tapa la copa vista desde abajo, y a que parte de su alto empieza. Lo que no esta (matojos, hierba) no tapa nada
COPA = {0: (.70, .45), 1: (.72, .60), 6: (.85, .28), 7: (.75, .28), 8: (.55, .72), 9: (.65, .62), 10: (.5, .3), 11: (.72, .35), 12: (.60, .30), 13: (.90, .45), 14: (.95, .10), 15: (.60, .15), 18: (.95, .05), 19: (.60, .75)}
SETOS, PINOS = (2, 3, 4), (0, 1)
DATOS = os.path.join(os.path.dirname(AQUI), "datos")
HIERBA = {"solar": 1., "cultivo": .55, "parque": .45, "aparcamiento": .1, "casa": 0., "edificio": 0.}      # lo que no es de nadie (cunetas, medianas de tierra): .7


def muestras(P, T, paso=.55):
    """Puntos repartidos por los triangulos, y la normal de cada uno."""
    A, B, C = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    n = np.cross(B - A, C - A)
    area = np.linalg.norm(n, axis=1) / 2
    sirve = area > .20                                                   # sin chapas ni tuberias
    A, B, C, n, area = A[sirve], B[sirve], C[sirve], n[sirve], area[sirve]
    n = n / (2 * area[:, None])
    k = np.clip(np.ceil(np.maximum(np.linalg.norm(B - A, axis=1), np.maximum(np.linalg.norm(C - A, axis=1), np.linalg.norm(C - B, axis=1))) / paso), 1, 120).astype(int)
    Q, N = [], []
    for m in np.unique(k):
        q = k == m
        i, j = np.meshgrid(np.arange(m + 1), np.arange(m + 1))
        u, v = i[i + j <= m] / m, j[i + j <= m] / m
        Q.append((A[q][:, None] + (B - A)[q][:, None] * u[None, :, None] + (C - A)[q][:, None] * v[None, :, None]).reshape(-1, 3))
        N.append(np.repeat(n[q, 2], len(u)))
    return (np.concatenate(Q), np.concatenate(N)) if Q else (np.zeros((0, 3)), np.zeros(0))


def discos(l, X0, Y0, W, H, radio=1.0):
    """Lo que dejan pasar todas las copas juntas: producto de (1 - lo que tapa cada una). l = [(x, y, r, tapa)]"""
    T = np.ones((H, W), "f4")
    for x, y, r, t in l:
        r *= radio
        i0, i1, j0, j1 = max(0, int(y - Y0 - r)), min(H, int(y - Y0 + r) + 2), max(0, int(x - X0 - r)), min(W, int(x - X0 + r) + 2)
        if i0 >= i1 or j0 >= j1:
            continue
        d = np.hypot(np.arange(j0, j1)[None, :] + .5 + X0 - x, np.arange(i0, i1)[:, None] + .5 + Y0 - y) / r
        q = np.clip((1.12 - d) / .37, 0, 1)
        T[i0:i1, j0:j1] *= 1 - t * q * q * (3 - 2 * q)
    return T


def reparte(C, h):
    """Parte del cielo que quita una capa de copas C a h metros de altura: cada trozo cuenta segun lo de frente que se ve."""
    n = [fft.next_fast_len(s + 2 * MARGEN, True) for s in C.shape]
    y, x = [np.minimum(np.arange(s), s - np.arange(s)) for s in n]
    K = h * h / (math.pi * (x[None, :] ** 2 + y[:, None] ** 2 + h * h) ** 2)
    K = (K / K.sum()).astype("f4")
    return fft.irfft2(fft.rfft2(C, n, workers=4) * fft.rfft2(K, workers=4), n, workers=4)[:C.shape[0], :C.shape[1]]


def lee(capa, t):
    p = os.path.join(DATOS, capa, "%d_%d.json" % t)
    if not os.path.isfile(p):
        return []
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def campo(T, X0, Y0, W, H, X, Y, casa, pinocha, P, dentro):
    """La lamina de hierba, borde y tierra."""
    I = Image.new("F", (W, H), .7)
    d = ImageDraw.Draw(I)
    def pinta(capa, valor):
        for t in T:
            for q in lee(capa, t):
                v = valor(q)
                for k, a in enumerate(q.get("poligono") or []):
                    if len(a) > 2 and (k == 0 or v == 0):                    # un hueco en una calle vuelve a ser lo que era: se queda en 0 y no pasa nada
                        d.polygon([(x - X0 - .5, y - Y0 - .5) for x, y in a], fill=v)
    pinta("parcelas", lambda q: HIERBA.get(q.get("tipo"), .5))
    pinta("aceras", lambda q: .5 if q.get("tipo") == "isleta" else 0.)
    pinta("calzadas", lambda q: 0.)
    import playa
    import shapely
    from shapely.geometry import box
    ver = lambda g, v: [d.polygon([(x - X0 - .5, y - Y0 - .5) for x, y in k.exterior.coords], fill=v) for k in shapely.get_parts(g) if k.geom_type == "Polygon" and len(k.exterior.coords) > 3]
    for j in playa.lee(DATOS):                                           # el parque del paseo es tierra pisada: cuatro matas
        for q in j.get("suelos") or []:
            if q["que"] == "parque":
                ver(playa.zona(q), .10)
    ver(playa.sin_plantas(DATOS, box(X0, Y0, X0 + W, Y0 + H)), 0.)
    b = np.asarray(I, "f4").copy()
    borde = P.borde(X, Y).astype("f4")
    b[(borde < .3) | casa] = 0
    # la foto dice donde crece algo: lo claro es tierra pisada; lo oscuro y lo verdoso, matas
    F = np.full((H, W, 3), .6, "f4")
    for t in T:
        f = os.path.join(DATOS, "orto", "%d_%d.jpg" % t)
        if os.path.isfile(f):
            with Image.open(f) as im:
                F[t[1] * L - Y0:t[1] * L - Y0 + L, t[0] * L - X0:t[0] * L - X0 + L] = np.asarray(im.convert("RGB").resize((L, L), Image.BOX), "f4")[::-1] / 255
    l = F.mean(2)
    v = np.clip(F[..., 1] - np.maximum(F[..., 0], F[..., 2] * 1.02), 0, .1)
    hierba = b * np.clip(.22 + 1.7 * (.70 - l) + 5 * v, .04, 1) * (1 - .75 * np.clip(pinocha, 0, 1))
    tierra = np.clip(.30 + 1.3 * ndimage.gaussian_filter((b > .3).astype("f4"), 5), 0, 1)
    borde = np.where((borde < -1.1) & (dentro > 0), np.minimum(-dentro, borde), borde)
    return np.stack([ndimage.gaussian_filter(hierba, .5), (borde + 4) / 5.28, tierra], -1)


QUE_PARCELA = {"pinar": ("parque", "jardin"), "solar": ("solar", "cultivo")}


def rgb(s):
    return np.array([int(s.lstrip("#")[k:k + 2], 16) for k in (0, 2, 4)], "f4")


def medidos(T, X0, Y0, W, H, C, dentro):
    """Los suelos de campo que se han mirado en la calle (`suelos` de datos/calles/*.json): su color al sol y sus matojos. Mandan sobre lo que se adivina de la foto aerea.
    Donde: su `zona` si la trae (un poligono o varios); si no, la parcela de ese tipo que mas toca la calle. Cambia C (la lamina campo) y devuelve color y mascara, y los puntos de calzada junto a un bordillo amarillo."""
    ejes, o, hay, limpio = {}, np.zeros((H, W, 3), "f4"), np.zeros((H, W), bool), np.zeros((H, W), bool)
    f = os.path.join(os.path.dirname(AQUI), "miradas", "vistas", "paradas.json")
    if os.path.isfile(f):
        with open(f, encoding="utf-8") as g:
            for q in json.load(g):
                ejes.setdefault(q.get("calle"), []).append((q["x"], q["y"]))

    def lamina(poligonos):
        I = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(I)
        for a in poligonos:
            if len(a) > 2:
                d.polygon([(x - X0 - .5, y - Y0 - .5) for x, y in a], fill=255)
        return np.asarray(I) > 0

    P = [q for t in T for q in lee("parcelas", t)]
    firme = lamina([q["poligono"][0] for capa in ("calzadas", "aceras") for t in T for q in lee(capa, t) if q.get("poligono")])
    suya = lamina([q["poligono"][0] for q in P if q.get("poligono") and q.get("tipo") in ("casa", "edificio")])
    lejos = ndimage.distance_transform_edt(~firme)                        # metros a la acera o a la calle
    luz = np.full((H, W), .5, "f4")
    for t in T:
        f = os.path.join(DATOS, "orto", "%d_%d.jpg" % t)
        if os.path.isfile(f):
            with Image.open(f) as im:
                luz[t[1] * L - Y0:t[1] * L - Y0 + L, t[0] * L - X0:t[0] * L - X0 + L] = np.asarray(im.convert("L").resize((L, L), Image.BOX), "f4")[::-1] / 255
    azar = np.random.default_rng(7)
    mancha = lambda s: (lambda a: a / a.std())(ndimage.gaussian_filter(azar.standard_normal((H, W)).astype("f4"), s))
    grumo = mancha(1.1) * .7 + mancha(3.) * .7
    for f in sorted(glob.glob(os.path.join(DATOS, "calles", "*.json"))):
        with open(f, encoding="utf-8") as g:
            c = json.load(g)
        for s in c.get("suelo") or []:                                   # bordillo pintado de amarillo: ahi no se pinta la tira de mortero
            if s.get("que") == "raya_amarilla" and len(s.get("linea") or []) > 1:
                I = Image.new("L", (W, H), 0)
                ImageDraw.Draw(I).line([(x - X0 - .5, y - Y0 - .5) for x, y in s["linea"]], fill=255, width=3)
                limpio |= np.asarray(I) > 0
        for s in c.get("suelos") or []:
            z, tipos = s.get("zona"), QUE_PARCELA.get(s.get("que"))
            if z:
                m = lamina(z if isinstance(z[0][0], (list, tuple)) else [z])
            else:
                E = ejes.get(c.get("calle"), [])
                if len(E) < 2 or not tipos:
                    continue
                n, _ = ndimage.label(lamina([q["poligono"][0] for q in P if q.get("poligono") and q.get("tipo") in tipos]))
                E = np.concatenate([np.linspace(a, b, 8, endpoint=False) for a, b in zip(E, E[1:])])
                toca = {}
                for x, y in E:
                    i, j = int(y - Y0), int(x - X0)
                    for k in np.unique(n[max(i - 9, 0):i + 10, max(j - 9, 0):j + 10]):
                        toca[k] = toca.get(k, 0) + (k > 0)
                k = max(toca, key=toca.get, default=0)
                if not k or toca[k] < 8:
                    continue
                m = n == k
            m = ndimage.binary_dilation(m, iterations=4) & ~firme & ~suya & ~hay    # hasta la acera: la raya del catastro no llega o se pasa
            sol, oscura = s.get("tierra_sol") or s.get("tierra_clara"), s.get("tierra_oscura")
            if not sol or not m.any():
                continue
            a = np.repeat(rgb(sol)[None], m.sum(), 0)
            if oscura:                                                   # lo pisado y las rodadas salen de la foto aerea, con estos dos colores
                l = ndimage.gaussian_filter(luz, .6)[m]
                p, q = np.percentile(l, [12, 80])
                v = np.clip((l - p) / max(q - p, .02), 0, 1)[:, None]
                a = rgb(oscura) * (1 - v) + a * v
            o[m], hay = a, hay | m
            C[m, 0] = 0
            v = m & (lejos > .3) & (lejos < 2.6) & (grumo - .35 * lejos > -.1)           # matojos a manchas, pegados a la acera
            C[v, 0] = np.clip(.55 + .3 * grumo[v], .3, 1)
            C[ndimage.binary_dilation(v, iterations=2) & m, 3] = .5
            print("suelo medido: %s de %s, %d m2, %d de matojos" % (s.get("que"), c.get("calle"), m.sum(), v.sum()))
    m = lamina([q["poligono"][0] for t in T for q in lee("aceras", t) or [] if q.get("tipo") == "isleta"])      # el centro de las rotondas es cesped, y la foto aerea lo da pardo
    if m.any():
        o[m] = np.array([112., 122., 60.]) * (1 + .10 * np.clip(grumo[m], -1.5, 1.5))[:, None]
        hay = hay | m
        C[m, 0] = 0
    return o, hay, limpio & (dentro > 0)


FRANJAS = [0, .5, 1, 1.5, 2, 2.5, 3, 3.5, 4.5, 6, 8.5, 99]


def calzada(T, X0, Y0, W, H):
    """Color del firme (sRGB, un punto por metro) y metros al borde por dentro. Cada punto toma la media de los de su misma franja (la distancia al bordillo) y su mismo lado en unos 20 m a la redonda: asi sale el carril entero sin lo que tenia encima aquel dia."""
    I = Image.new("L", (W * 2, H * 2), 0)
    d = ImageDraw.Draw(I)
    for capa, vale in (("calzadas", lambda q: q.get("firme") != "tierra"), ("calzadas", lambda q: q.get("firme") == "tierra"), ("aceras", lambda q: True)):
        for t in T:
            for q in lee(capa, t):
                if vale(q):
                    dentro = capa == "calzadas" and q.get("firme") != "tierra"
                    for k, a in enumerate(q.get("poligono") or []):
                        if len(a) > 2:
                            d.polygon([((x - X0) * 2 - .5, (y - Y0) * 2 - .5) for x, y in a], fill=int(dentro and k == 0))
    m = np.asarray(I) > 0
    dist = np.maximum(ndimage.distance_transform_edt(m).astype("f4") / 2 - .25, 0)
    F = np.zeros((H * 2, W * 2, 3), "f4")
    for t in T:
        f = os.path.join(DATOS, "orto", "%d_%d.jpg" % t)
        if os.path.isfile(f):
            with Image.open(f) as im:
                y, x = (t[1] * L - Y0) * 2, (t[0] * L - X0) * 2
                F[y:y + L * 2, x:x + L * 2] = np.asarray(im.convert("RGB").resize((L * 2, L * 2), Image.BOX), "f4")[::-1]
    gy, gx = np.gradient(ndimage.gaussian_filter(dist, 2))
    y, x = np.nonzero(m)                                                  # solo los puntos de calle
    D, F, gy, gx = dist[y, x], F[y, x], gy[y, x], gx[y, x]
    l, hi, lo = F.mean(1), F.max(1), F.min(1)
    vale = (l > 95) & (l < 208) & (hi - lo < 42) & (F[:, 1] <= np.maximum(F[:, 0], F[:, 2]) + 3) & (F[:, 2] <= F[:, 0] + 5)
    lado = np.where(np.hypot(gx, gy) < .22, 4, np.floor((np.arctan2(gy, gx) + math.pi / 4) / (math.pi / 2)).astype(int) % 4)
    franja = np.digitize(D, FRANJAS[1:-1])
    B = 6                                                                 # medias en bloques de 3 m
    h, w = -(-H * 2 // B) + 1, -(-W * 2 // B) + 1
    bloque, punto = y // B * w + x // B, (y >> 1) * W + (x >> 1)
    def junta(q):
        n = np.bincount(bloque[q], minlength=h * w).reshape(h, w).astype("f4")
        n_ = ndimage.gaussian_filter(n, 3, truncate=2.5) + .02
        o = []
        for c in range(3):
            v = F[q, c]
            o.append((ndimage.gaussian_filter(np.bincount(bloque[q], v, h * w).reshape(h, w).astype("f4"), 3, truncate=2.5) + .02 * (v.mean() if len(v) else 150)) / n_)
        return np.stack(o, -1)
    def lee_en(a, p):
        Y, X = np.clip((p // W + .5) * 2 / B - .5, 0, h - 1.001), np.clip((p % W + .5) * 2 / B - .5, 0, w - 1.001)
        j, i = Y.astype(int), X.astype(int)
        v, u = (Y - j)[:, None].astype("f4"), (X - i)[:, None].astype("f4")
        return (a[j, i] * (1 - u) + a[j, i + 1] * u) * (1 - v) + (a[j + 1, i] * (1 - u) + a[j + 1, i + 1] * u) * v
    S, N = np.zeros((H * W, 3), "f4"), np.zeros(H * W, "f4")
    for k in range(len(FRANJAS) - 1):
        q = np.nonzero(franja == k)[0]
        if not len(q):
            continue
        media = junta(q[vale[q]]).mean(2).ravel()[bloque[q]]
        ok = vale[q] & (np.abs(l[q] - media) < .13 * media)               # lo que se sale de lo suyo: coches, sombras, pintura
        for s in range(5):
            v = lado[q] == s
            if v.any():
                n = np.bincount(punto[q[v]], minlength=H * W)
                p = np.nonzero(n)[0]
                S[p] += lee_en(junta(q[v & ok]), p) * n[p][:, None]
                N[p] += n[p]
    S, N = S.reshape(H, W, 3), N.reshape(H, W)
    dentro = N > 0
    C = S / np.maximum(N, 1e-6)[..., None]
    cerca = ndimage.distance_transform_edt(~dentro, return_distances=False, return_indices=True)
    C = C[cerca[0], cerca[1]]                                             # fuera de la calle, el del borde mas cercano: que al leer entre dos puntos no se cuele otra cosa
    C = np.stack([ndimage.gaussian_filter(C[..., q], .6) for q in range(3)], -1)
    return C, dist.reshape(H, 2, W, 2).mean((1, 3))


def carriles(C, dentro, T, X0, Y0, W, H):
    """Lo que la foto aerea aplana y desde el coche salta a la vista. Todas las calles, a un tono parecido: cada vuelo trae el suyo. Y en las anchas, lo medido en fotos hechas desde un coche por la avenida: el centro oscuro, los dos metros de junto a la acera claros y arenosos, y la via de servicio, clara entera."""
    def lejos(vale):
        I = Image.new("L", (W * 2, H * 2), 1)
        d = ImageDraw.Draw(I)
        for t in T:
            for q in lee("aceras", t):
                if vale(str(q.get("tipo"))) and len((q.get("poligono") or [[]])[0]) > 2:
                    d.polygon([((x - X0) * 2 - .5, (y - Y0) * 2 - .5) for x, y in q["poligono"][0]], fill=0)
        return ndimage.distance_transform_edt(np.asarray(I)).astype("f4").reshape(H, 2, W, 2).mean((1, 3)) / 2
    def suave(a, b, x):
        x = np.clip((x - a) / (b - a), 0, 1)
        return x * x * (3 - 2 * x)
    c = ((np.clip(C, 1, 255) / 255 + .055) / 1.055) ** 2.4
    luz, m = np.array([.2126, .7152, .0722], "f4"), (dentro > .5).astype("f4")
    R = (ndimage.gaussian_filter((c @ luz) * m, 30) / np.maximum(ndimage.gaussian_filter(m, 30), 1e-3)).clip(.12, .6)
    dm, da = lejos(lambda q: q == "mediana"), lejos(lambda q: q.startswith("baldosa"))
    ancha = suave(3.4, 4.6, ndimage.gaussian_filter(ndimage.maximum_filter(dentro, 13), 3))
    servicio = (1 - suave(6.8, 7.8, dm + da)) * (dm < 7)
    franja = np.where(dm < da, .6 - .6 * suave(.2, 1.2, dentro), 1 - suave(1.3, 3.0, dentro))
    f = 1.02 + .26 * (1 - suave(2.6, 4.4, dentro)) + .72 * franja
    f, arena = 1 + ancha * (f - 1), ancha * franja
    f, arena = f + servicio * (1.75 - f), np.maximum(arena, servicio * .8)
    suyo = np.maximum(ancha, servicio)[..., None]                         # donde manda lo medido, lo de la foto aerea cuenta menos
    c = .27 * (R[..., None] / .27) ** .15 * (c / R[..., None]) ** (1 - .6 * suyo)
    c *= (f[..., None] * (1 + arena[..., None] * (np.array([1.07, 1., .83]) - 1))) ** (1 / 2.5)      # el sombreador lo eleva a 2.5
    return (1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - .055) * 255


def main():
    t0 = time.time()
    with open(os.path.join(AQUI, "indice.json"), encoding="utf-8") as f:
        T = [tuple(t) for t in json.load(f)["teselas"]]
    tx, ty = [t[0] for t in T], [t[1] for t in T]
    X0, Y0, W, H = min(tx) * L, min(ty) * L, (max(tx) - min(tx) + 1) * L, (max(ty) - min(ty) + 1) * L
    X, Y = np.meshgrid(np.arange(W) + X0 + .5, np.arange(H) + Y0 + .5)
    from haz_suelo import Pisa
    suelo = Pisa(AQUI)
    Z = suelo.terreno(X, Y).astype("f4")
    hay = np.zeros((H, W), bool)
    for t in T:
        hay[t[1] * L - Y0:t[1] * L - Y0 + L, t[0] * L - X0:t[0] * L - X0 + L] = True
    Z[~hay] = np.median(Z[hay])
    alto, casa, bajo = np.full(H * W, -1e9, "f4"), np.zeros(H * W, "f4"), np.full(H * W, 1e9, "f4")
    altas, bajas, pinos = [], [], []
    for t in T:
        A = {}
        for f in ("%d_%d.pack" % t, "%d_%d_c.pack" % t):                   # el suelo, lo de lejos y las plantas; y las casas con todo
            f = os.path.join(AQUI, "teselas", f)
            for intento in range(20):                                    # puede estar cambiandose en este momento
                try:
                    A.update(pack.read_pack(f)[1])
                    break
                except FileNotFoundError:
                    break
                except (OSError, ValueError):
                    time.sleep(.5)
        if "lejos_vb" in A:
            P = A["lejos_vb"][:, :12].copy().view("<f4").reshape(-1, 3).astype(float)
            q, nz = muestras(P, A["lejos_ib"].reshape(-1, 3))
            i, j = np.floor(q[:, 1] - Y0).astype(int), np.floor(q[:, 0] - X0).astype(int)
            d = (i >= 0) & (i < H) & (j >= 0) & (j < W)
            k = i[d] * W + j[d]
            np.maximum.at(alto, k, q[d, 2].astype("f4"))
            u = nz[d] > .3
            casa += np.bincount(k[u], minlength=H * W).astype("f4")
        if "casas_vb" in A:                                              # techos vistos desde abajo: porches y voladizos
            P = A["casas_vb"][:, :12].copy().view("<f4").reshape(-1, 3).astype(float)
            I = A["casas_ib"].reshape(-1, 3)
            n = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
            I = I[n[:, 2] < -.6]                                         # mas de medio metro cuadrado y mirando al suelo
            if len(I):
                q, _ = muestras(P, I)
                i, j = np.floor(q[:, 1] - Y0).astype(int), np.floor(q[:, 0] - X0).astype(int)
                d = (i >= 0) & (i < H) & (j >= 0) & (j < W)
                np.minimum.at(bajo, i[d] * W + j[d], q[d, 2].astype("f4"))
        if "verde" in A:
            for x, y, z, al, an, _, e, _ in A["verde"].reshape(-1, 8):
                e = int(e)
                if e in SETOS:
                    i, j = int(y - Y0), int(x - X0)
                    if 0 <= i < H and 0 <= j < W:
                        alto[i * W + j] = max(alto[i * W + j], z + al)
                elif e in COPA:
                    tapa, base = COPA[e]
                    (altas if al * base > 2.6 else bajas).append((x, y, an / 2, tapa))
                    if e in PINOS:
                        pinos.append((x, y, an / 2, .85))
    alto, casa, bajo = alto.reshape(H, W), casa.reshape(H, W) > 0, bajo.reshape(H, W)
    casa = ndimage.binary_closing(casa, iterations=1) & (alto > Z + 1.9)
    porche = ndimage.binary_opening((bajo < 1e8) & (bajo > Z + 1.9) & (bajo < Z + 6), np.ones((2, 2))) & ~casa
    alto = np.where(alto > Z + .35, alto, Z)
    base = np.where(casa, alto + .05, Z)
    # lo que asoma en cada rumbo
    p, S, antes = np.pad(alto, MARGEN, mode="edge"), [], 0.
    for s in PASOS:
        m = max(1, int(round(s - antes)))
        S.append(ndimage.maximum_filter(p, m) if m > 1 else p)
        antes = s
    luz = np.zeros((H, W), "f4")
    tapado = np.where(porche, bajo - Z, 0).astype("f4")
    tp = np.pad(tapado, MARGEN)
    for k in range(RUMBOS):
        a = (k + .5) * 2 * math.pi / RUMBOS
        g = np.zeros((H, W), "f4")
        techo, sigue = np.full((H, W), 1e6, "f4"), porche.copy()
        for s, q in zip(PASOS, S):
            i, j = MARGEN + int(round(s * math.sin(a))), MARGEN + int(round(s * math.cos(a)))
            np.maximum(g, (q[i:i + H, j:j + W] - base) / s, out=g)
            if porche.any():
                v = tp[i:i + H, j:j + W]
                sigue &= v > 0
                techo = np.where(sigue, v / (s + .5), techo)
        o = 1 / (1 + g * g)                                              # del horizonte al cenit, contando mas lo de arriba
        if porche.any():
            techo = np.where(porche & (techo > 1e5), tapado / .7, techo)
            o = np.where(porche, np.maximum(o - 1 / (1 + techo * techo), 0), o)
        luz += o / RUMBOS
    solido = luz.copy()
    for l, h in ((altas, 6.), (bajas, 1.7)):
        if l:
            luz *= 1 - np.clip(reparte(1 - discos(l, X0, Y0, W, H), h), 0, .9)
    pinocha = 1 - discos(pinos, X0, Y0, W, H, 1.22)
    pinocha = np.where(casa, 0, ndimage.gaussian_filter(pinocha, .8))
    z0, rango = float(np.floor(Z[hay].min() - 1)), float(np.ceil(Z[hay].max() - np.floor(Z[hay].min() - 1) + 1))
    I = np.stack([luz, pinocha, (Z - z0) / rango], -1)
    I = (np.clip(I, 0, 1) * 255 + .5).astype("u1")
    I[~hay, 0], I[~hay, 1] = 255, 0
    firme, dentro = calzada(T, X0, Y0, W, H)
    firme = carriles(firme, dentro, T, X0, Y0, W, H)
    C = np.concatenate([campo(T, X0, Y0, W, H, X, Y, casa, pinocha, suelo, dentro), np.ones((H, W, 1))], -1)
    visto, es, amarillo = medidos(T, X0, Y0, W, H, C, dentro)
    firme = np.concatenate([np.where(es[..., None], visto, firme), np.where(es | amarillo, 128, 255)[..., None]], -1)
    C = (np.clip(C, 0, 1) * 255 + .5).astype("u1")
    C[~hay] = (0, 255, 255, 255)
    os.makedirs(SALE, exist_ok=True)
    x2, y2 = np.meshgrid(X0 + 1. + 2 * np.arange(W // 2), Y0 + 1. + 2 * np.arange(H // 2))
    A2 = np.asarray(suelo(x2, y2), "f4") - z0
    A2[~hay[::2, ::2][:H // 2, :W // 2]] = float(np.median(Z[hay])) - z0
    f = os.path.join(SALE, "altura.f16")
    with open(f + ".nuevo", "wb") as s:
        s.write(np.roll(A2, (Y0 // 2 % (H // 2), X0 // 2 % (W // 2)), (0, 1)).astype("<f2").tobytes())
    os.replace(f + ".nuevo", f)
    for n, Q in (("calzada", (np.clip(firme, 0, 255) + .5).astype("u1")), ("campo", C), ("cielo", I)):
        f = os.path.join(SALE, n + ".webp")
        Image.fromarray(np.roll(Q, (Y0 % H, X0 % W), (0, 1))).save(f + ".nuevo", "WEBP", lossless=True, quality=60, method=3)
        os.replace(f + ".nuevo", f)
    with open(os.path.join(SALE, "cielo.json"), "w", encoding="utf-8", newline="\n") as g:
        json.dump({"ancho": W, "alto": H, "z0": z0, "rango": rango, "x0": X0, "y0": Y0}, g)
    if "--hoja" in sys.argv:
        Image.fromarray(np.concatenate([np.repeat(Q[::-1, :, k:k + 1], 3, 2) if k < 9 else Q[::-1, :, :3] for Q, k in ((I, 0), (C, 0), (np.clip(firme, 0, 255).astype("u1"), 9))], 1)).resize((W * 3 * 900 // H, 900), Image.LANCZOS).save(os.path.join(SALE, "hoja.jpg"), quality=88)
        np.save(os.path.join(SALE, "_mira.npy"), np.stack([solido, luz, pinocha, casa, porche], -1).astype("f2"))
    print("cielo: %d x %d m, %d arboles altos, %d bajos, %d m2 de porche; calle abierta %.2f, pinar %.2f, %.1f MB, %.0f s" % (W, H, len(altas), len(bajas), porche.sum(), np.percentile(luz[hay & ~casa], 90), luz[pinocha > .9].mean() if (pinocha > .9).any() else 0, os.path.getsize(f) / 1e6, time.time() - t0))


if __name__ == "__main__":
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)      # prioridad baja
        sys.stdout.reconfigure(encoding="utf-8")
    main()
