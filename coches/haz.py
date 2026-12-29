# -*- coding: utf-8 -*-
"""Coches corrientes para aparcar: de los .glb bajados (creditos.json) y de los Tesla de la ciudad a mundo\\coches.pack, tres niveles por coche.

    python -I haz.py [nombre ...]

1. Aquí: cada triángulo con su clase (chapa, cristal, plástico…), el coche a su tamaño, con el morro a +Y y el origen en el suelo a mitad de ejes; fuera las ruedas suyas y dentro las nuestras.
2. aligera.mjs: quita lo que no se ve desde fuera, aligera y calcula cuánto cielo ve cada punto.
3. Aquí: el paquete.
"""
import io, json, math, os, subprocess, sys, time
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); JUEGO = _JUEGO + "/"
sys.path[:0] = [AQUI, JUEGO + "pipeline/lib", JUEGO + "pipeline/ciudad"]
import pack  # noqa: E402
from mira import Glb  # noqa: E402
CHAPA, CRISTAL, NEGRO, METAL, GOMA, LLANTA, PILOTO, FARO, PLACA = range(9)
NADA, TEX, BRILLO = -1, -2, -3
# largo, ancho sin espejos, batalla y radio de rueda del coche de verdad (m); altura del centro de las matrículas, delante y detrás
COCHES = {
    "y": dict(llanta=1, placa_y=.022, largo=4.74, ancho=1.93, batalla=2.891, rueda=.352, placas=(.50, .87), via=.818, delante=.885),
    "tres": dict(llanta=0, placa_y=.015, largo=4.684, ancho=1.87, batalla=2.875, rueda=.334, placas=(.46, .74), via=.790, delante=.841),
    "cyber": dict(llanta=1, largo=5.678, ancho=2.02, batalla=3.635, rueda=.445, placas=(.60, .68), via=.86, delante=.93),
    "ace": dict(llanta=1, largo=4.039, ancho=1.735, batalla=2.525, rueda=.316, placas=(.42, .80), ruedas=lambda n, m: n.startswith("wheel")),
    "golf": dict(llanta=0, tope=(46000, 9000), largo=4.258, ancho=1.799, batalla=2.620, rueda=.316, placas=(.465, .50), ruedas=lambda n, m: re_(m, "tire|sidewall")),
    "urban": dict(llanta=2, largo=4.315, ancho=1.822, batalla=2.673, rueda=.343, placas=(.52, .86), ruedas=lambda n, m: n.startswith("wheels")),
    "furgo": dict(llanta=3, placa_x=.17, largo=4.400, ancho=1.695, batalla=2.725, rueda=.305, placas=(.60, .88), tope=(26000, 7000, "encadena"), ruedas=lambda n, m: "tyre" in n),
    "dosmil8": dict(llanta=1, tope=(50000, 9000), largo=4.300, ancho=1.770, batalla=2.605, rueda=.345, placas=(.49, .775), ruedas=lambda n, m: "wheel" in m),
    "p405": dict(llanta=3, largo=4.408, ancho=1.700, batalla=2.669, rueda=.298, placas=(.38, .66), ruedas=lambda n, m: "wheel" in n),
    "punto": dict(llanta=3, largo=3.760, ancho=1.625, batalla=2.450, rueda=.277, placas=(.36, .74), ruedas=lambda n, m: n.startswith("wheel")),
}


def re_(t, p):
    import re
    return re.search(p, t) is not None


def clase(coche, nodo, mat, atras):
    """Clase de un material; TEX = según lo que diga su dibujo; BRILLO = cristal donde su mapa dice que es liso; NADA = fuera."""
    n, m = nodo.lower(), mat.lower()
    if coche == "ace":
        return CRISTAL if m == "glass" and not n.startswith("headlights") else FARO if n.startswith("headlights") else NEGRO if "interior" in m else TEX
    if coche == "urban":
        return {"dust_body": CHAPA, "dust_glass": CRISTAL, "dust_glass_rim": NEGRO, "dust_void": NEGRO, "dust_headlights": PILOTO if atras else FARO}.get(m, NEGRO)
    if coche == "furgo":
        if n.startswith(("text", "antena", "circle")) or m in ("material.002", "material.010"):
            return NADA
        if re_(n, "crist") and not re_(n, "faro") or "parabrisas" in n:
            return CRISTAL
        if re_(n, "faro|calav|stop"):
            return PILOTO if atras else FARO
        return CHAPA if m in ("material.014", "cajuela", "cofre", "puertas_tras", "puertas") else METAL if "iron" in m or "stainless" in m else NEGRO
    if coche == "golf":
        if re_(m, "car_paint|white_paint"):
            return CHAPA if m == "car_paint" else NEGRO
        if re_(m, "glassred|light_red|dark_red|^material$|stop_light|rear_refl"):
            return PILOTO
        if re_(m, "glass_clear"):
            return PILOTO if atras else FARO
        return CRISTAL if "glass" in m else METAL if re_(m, "chrome|alumin|badge") else NADA if m in ("yellow", "blue", "white") else NEGRO
    if coche == "p405":
        if re_(m, "shadow|collision"):
            return NADA
        return CHAPA if m.endswith("body") else BRILLO if m.endswith("plastic") else METAL if m.endswith("metal") else (PILOTO if atras else FARO) if m.endswith("light") else NEGRO
    if coche == "punto":
        if m == "numberplates":
            return NADA
        if m == "krmlgtbdy85_headlights":
            return PILOTO if n.startswith("tail") else FARO
        return CHAPA if m == "body" else CRISTAL if "glass" in m else METAL if "badges" in m or n.startswith("headlights") else NEGRO
    if coche == "dosmil8":
        if re_(m, "bianca|vehicl"):
            return CHAPA
        if re_(m, "rouge"):
            return PILOTO
        if re_(m, "led|cligno"):
            return PILOTO if atras else FARO
        return CRISTAL if re_(m, "vitres|glass") else METAL if "chrome" in m else NEGRO
    return NEGRO


def parte(v, nn, uv, c, eje, corte):
    """Los triángulos que cruzan el plano eje = corte, partidos por él: así un color puede acabar en una línea recta."""
    d = v[..., eje] - corte
    k = np.flatnonzero((d.max(1) > 1e-4) & (d.min(1) < -1e-4))
    if not len(k):
        return v, nn, c
    sv, sn, sc = [], [], []
    for t in k:
        solo = int(np.argmax([(d[t, i] > 0) != (d[t, (i + 1) % 3] > 0) and (d[t, i] > 0) != (d[t, (i + 2) % 3] > 0) for i in range(3)]))
        i = [(solo + j) % 3 for j in range(3)]
        p, n, e = v[t][i], nn[t][i], d[t][i]
        a, b = e[0] / (e[0] - e[1]), e[0] / (e[0] - e[2])
        pa, pb, na, nb = p[0] + (p[1] - p[0]) * a, p[0] + (p[2] - p[0]) * b, n[0] + (n[1] - n[0]) * a, n[0] + (n[2] - n[0]) * b
        sv += [(p[0], pa, pb), (pa, p[1], p[2]), (pa, p[2], pb)]
        sn += [(n[0], na, nb), (na, n[1], n[2]), (na, n[2], nb)]
        sc += [c[t]] * 3
    q = np.ones(len(v), bool)
    q[k] = False
    return np.concatenate([v[q], np.array(sv)]), np.concatenate([nn[q], np.array(sn)]), np.concatenate([c[q], np.array(sc, c.dtype)])


def lee(nom):
    """Triángulos sueltos: puntos (n, 3, 3), normales y clase, en el espacio del coche; y sus ruedas aparte."""
    g, K = Glb(os.path.join(AQUI, "bajado", nom, nom + ".glb")), COCHES[nom]
    mats, dib = g.j.get("materials", []), {}
    P, N, C, R = [], [], [], []
    piezas = []
    for q, W, m in g.nodos():
        for p in m["primitives"]:
            if p.get("mode", 4) != 4:
                continue
            t = g.tris(p)
            v = g.acc(p["attributes"]["POSITION"]).astype(float) @ W[:3, :3].T + W[:3, 3]
            nn = g.acc(p["attributes"]["NORMAL"]).astype(float) @ np.linalg.inv(W[:3, :3]) if "NORMAL" in p["attributes"] else None
            piezas.append((q.split("/")[-1], mats[p["material"]] if "material" in p else {}, v[t], nn[t] if nn is not None else None, g.acc(p["attributes"]["TEXCOORD_0"])[t].mean(1) if "TEXCOORD_0" in p["attributes"] else None))
    todo = np.concatenate([p[2].reshape(-1, 3) for p in piezas])
    # el largo, el morro (el lado más bajo) y la derecha
    lo, hi = np.percentile(todo, .02, 0), np.percentile(todo, 99.98, 0)
    e = 0 if hi[0] - lo[0] > hi[2] - lo[2] else 2
    L = hi[e] - lo[e]
    s = 1 if todo[todo[:, e] > hi[e] - L * .08][:, 1].max() < todo[todo[:, e] < lo[e] + L * .08][:, 1].max() else -1
    gira = (lambda a: np.stack([s * a[..., 2], s * a[..., 0], a[..., 1]], -1)) if e == 0 else (lambda a: np.stack([-s * a[..., 0], s * a[..., 2], a[..., 1]], -1))
    f = K["largo"] / L
    rue = np.concatenate([gira(p[2]).reshape(-1, 3) for p in piezas if K["ruedas"](p[0].lower(), p[1].get("name", "").lower())]) * f
    cx, cy = (gira(lo)[0] + gira(hi)[0]) / 2 * f, (gira(lo)[1] + gira(hi)[1]) / 2 * f
    c4 = [rue[(np.sign(rue[:, 0] - cx) == a) & (np.sign(rue[:, 1] - cy) == b)] for b in (1, -1) for a in (1, -1)]
    caja = [(np.percentile(q, .1, 0), np.percentile(q, 99.9, 0)) for q in c4]
    ejes = [((a[1] + b[1]) / 2, (b[2] - a[2]) / 2, (a[2] + b[2]) / 2, abs((a[0] + b[0]) / 2 - cx), b[0] - a[0]) for a, b in caja]
    y1, y0 = (ejes[0][0] + ejes[1][0]) / 2, (ejes[2][0] + ejes[3][0]) / 2
    r, suelo, via = float(np.mean([q[1] for q in ejes])), float(np.mean([q[2] - q[1] for q in ejes])), float(np.mean([q[3] for q in ejes]))
    print("  %s: por unidad %.5f m; batalla %.3f (de verdad %.3f), rueda %.3f (%.3f), vía %.2f, ancho goma %.2f, alto %.3f" % (nom, f, y1 - y0, K["batalla"], r, K["rueda"], 2 * via, np.mean([q[4] for q in ejes]), (hi[1] - lo[1]) * f))
    mueve = np.array([cx, (y0 + y1) / 2, suelo])
    for nodo, m, v, nn, uv in piezas:
        if K["ruedas"](nodo.lower(), m.get("name", "").lower()):
            continue
        v = gira(v) * f - mueve
        if np.linalg.det(np.eye(3)) < 0:
            v = v[:, ::-1]
        nn = gira(nn) if nn is not None else np.repeat(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])[:, None], 3, 1)
        medio = v.mean(1)
        c = np.array([clase(nom, nodo, m.get("name", ""), False), clase(nom, nodo, m.get("name", ""), True)])[(medio[:, 1] < 0).astype(int)]
        if (c < NADA).any():
            k = m["pbrMetallicRoughness"]["baseColorTexture" if (c == TEX).any() else "metallicRoughnessTexture"]["index"]
            if k not in dib:
                im = g.j["images"][g.j["textures"][k]["source"]]
                w = g.j["bufferViews"][im["bufferView"]]
                dib[k] = np.asarray(Image.open(io.BytesIO(g.b[w.get("byteOffset", 0):w.get("byteOffset", 0) + w["byteLength"]])).convert("RGB")).astype(int)
            D = dib[k]
            q = D[np.clip((uv[:, 1] % 1 * D.shape[0]).astype(int), 0, D.shape[0] - 1), np.clip((uv[:, 0] % 1 * D.shape[1]).astype(int), 0, D.shape[1] - 1)]
            t = np.where(q.min(1) > 120, CHAPA, np.where((q[:, 0] > 45) & (q[:, 0] > 1.6 * q[:, 1]), PILOTO, NEGRO))
            c = np.where(c == TEX, t, np.where(c == BRILLO, np.where(q[:, 1] < 24, CRISTAL, NEGRO), c))
        if nom == "furgo":                                        # este modelo no trae pilotos: van en las esquinas de atrás, de arriba abajo
            k = (medio[:, 1] < -1.75) & (c == CHAPA)
            v1, n1, c1 = v[k], nn[k], c[k]
            for eje, corte in ((2, .82), (2, 1.26), (0, .72), (0, -.72), (1, -1.95)):
                v1, n1, c1 = parte(v1, n1, None, c1, eje, corte)
            v, nn, c = np.concatenate([v[~k], v1]), np.concatenate([nn[~k], n1]), np.concatenate([c[~k], c1])
            medio = v.mean(1)
            c = np.where((c == CHAPA) & (np.abs(medio[:, 0]) > .72) & (medio[:, 1] < -1.95) & (medio[:, 2] > .82) & (medio[:, 2] < 1.26), PILOTO, c)
        # fuera lo que cae dentro de donde van las ruedas: frenos y bujes
        d = np.min([np.hypot(v[..., 1] - (y - mueve[1]), v[..., 2] - r) for y in (y0, y1)], 0).max(1)
        k = (c != NADA) & ~((d < r * 1.02) & (np.abs(medio[:, 0]) > via - .20))
        P.append(v[k]), N.append(nn[k]), C.append(c[k])
    P, N, C = np.concatenate(P), np.concatenate(N), np.concatenate(C)
    k = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 1e-9
    P, N, C = P[k], N[k], C[k]
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    lo, hi = np.percentile(P.reshape(-1, 3), .02, 0), np.percentile(P.reshape(-1, 3), 99.98, 0)
    print("     triángulos %d por clase %s; caja %s … %s" % (len(C), np.bincount(C, minlength=9).tolist(), np.round(lo, 2).tolist(), np.round(hi, 2).tolist()))
    return P, N, C, dict(r=r, via=via, y1=y1 - mueve[1], y0=y0 - mueve[1], goma=float(np.mean([q[4] for q in ejes])), lo=lo, hi=hi)


def derechas(nom, P, N):
    """Las normales del modelo entero (obra\\NOMBRE_normales.npz, de normales.py) en la malla aligerada. Las que traía, torcidas en las juntas, pintaban abolladuras en el paragolpes."""
    from scipy.spatial import cKDTree
    f = os.path.join(AQUI, "obra", nom + "_normales.npz")
    if not os.path.exists(f):
        return N
    d = np.load(f)
    # el modelo entero, a puntos: uno por centímetro cuadrado, con la normal que le toca dentro de su triángulo
    T, U, q = d["P"].astype(float), d["N"].astype(float), P.reshape(-1, 3)
    n = np.maximum(1, np.ceil(np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2 * 1e4)).astype(int)
    k, r = np.repeat(np.arange(len(T)), n), np.random.default_rng(5).random((int(n.sum()), 2))
    r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r)
    r = np.column_stack([1 - r.sum(1), r])
    X, M = np.concatenate([(T[k] * r[..., None]).sum(1), T.reshape(-1, 3)]), np.concatenate([(U[k] * r[..., None]).sum(1), U.reshape(-1, 3)])
    M /= np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-9)
    w = q[::5]
    a = np.array([0.0, (w[:, 1].min() + w[:, 1].max() - X[:, 1].min() - X[:, 1].max()) / 2, w[:, 2].max() - X[:, 2].max()])
    for _ in range(30):                                           # el mismo coche, con otro origen: solo hay que correrlo
        e, i = cKDTree(X + a).query(w)
        k = e <= np.percentile(e, 60)
        a = a + np.median((w - (X + a)[i])[k], 0)
    A = cKDTree(X + a)
    g = np.repeat(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])[:, None], 3, 1).reshape(-1, 3)
    g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)
    g *= np.where((g * N.reshape(-1, 3)).sum(1) < 0, -1, 1)[:, None]                                      # hacia fuera, como la que traía
    e, i = A.query(q, k=24)
    z = M[i]
    z = z * np.where((z * g[:, None]).sum(2) < 0, -1, 1)[..., None]                                       # hay chapas con las dos caras
    peso = (np.clip((z * g[:, None]).sum(2) - .55, 0, None)) / (e + .003) ** 4                             # solo las de su mismo lado de la arista, y las más cercanas: debajo del capó hay más chapa
    n = (z * peso[..., None]).sum(1)
    l = np.linalg.norm(n, axis=1)
    bien = (l > 1e-6) & (e[:, 0] < .04)
    print("     normales del modelo entero: corrido %s, a %.1f mm (el 99 %%, a %.1f); puestas en el %.1f %%" % (a.round(3).tolist(), 1000 * np.median(e[:, 0]), 1000 * np.percentile(e[:, 0], 99), 100 * bien.mean()))
    return np.where(bien[:, None], n / np.maximum(l, 1e-9)[:, None], N.reshape(-1, 3)).reshape(N.shape)


def tesla(nom):
    """Los Tesla que ya aparca la ciudad (ciudad\\aparcados.pack): su nivel fino, para aligerarlo igual que los demás. Los niveles bajos de ese paquete tienen agujeros en la chapa."""
    m, a = pack.read_pack(JUEGO + "public/assets/ciudad/aparcados.pack")
    q, K = next(q for q in m["modelos"] if q["nombre"] == nom), COCHES[nom]
    V, (i0, n) = a["vb"].reshape(-1, 20), q["niveles"][0]
    F = a["ib"][i0:i0 + n].reshape(-1, 3)
    p = np.frombuffer(V[:, :12].tobytes(), "<f4").reshape(-1, 3).astype(float)
    e = np.frombuffer(V[:, 12:16].tobytes(), "<i2").reshape(-1, 2) / 32767.0
    z = 1 - np.abs(e).sum(1)
    t = np.maximum(-z, 0)
    N = np.column_stack([e[:, 0] + np.where(e[:, 0] >= 0, -t, t), e[:, 1] + np.where(e[:, 1] >= 0, -t, t), z])
    P, N, C = p[F], (N / np.linalg.norm(N, axis=1, keepdims=True))[F], V[F[:, 0], 16].astype(int)
    N = derechas(nom, P, N)
    r, via, y1 = K["rueda"], K["via"], K["batalla"] / 2
    d = np.min([np.hypot(P[..., 1] - y, P[..., 2] - r) for y in (y1, -y1)], 0).max(1)
    k = ~((d < r * 1.02) & (np.abs(P[..., 0].mean(1)) > via - .20)) & (C != GOMA) & (C != LLANTA)
    P, N, C = P[k], N[k], C[k]
    if nom != "cyber":                                            # el piloto entero es rojo, y en el techo solo hay cristal
        medio = P.mean(1)
        C = np.where((C == FARO) & (medio[:, 1] < 0), PILOTO, C)
        C = np.where((C == CHAPA) & (np.abs(P[..., 0]).max(1) < .56) & (P[..., 2].min(1) > 1.22), CRISTAL, C)
    if nom == "cyber":                                            # ahí el acero lleva la clase del plástico: es acero lo que está en un plano grande, por encima de los pasos de rueda
        g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        A = np.linalg.norm(g, axis=1) / 2
        g /= np.maximum(2 * A[:, None], 1e-12)
        g *= np.where((g * N.mean(1)).sum(1) < 0, -1, 1)[:, None]
        llave = np.column_stack([np.round(g / .09), np.round((g * P.mean(1)).sum(1) / .05)]).astype(int)
        _, i = np.unique(llave, axis=0, return_inverse=True)
        grande = np.bincount(i.ravel(), A)[i.ravel()] > .16
        C = np.where((C == NEGRO) & grande & (P[..., 2].mean(1) > .62), CHAPA, C)
    print("  %s: %d triángulos del nivel fino" % (nom, len(C)))
    return P, N, C, dict(r=r, via=via, y1=y1, y0=-y1, goma=.245 if nom != "cyber" else .285, lo=P.reshape(-1, 3).min(0), hi=P.reshape(-1, 3).max(0))


def rueda(R, A, n, tipo):
    """Una rueda, con el eje en X y la cara buena a +X: goma de flanco abombado y llanta. tipo: 0, cinco radios dobles; 1, cinco anchos; 2, diez finos; 3, tapacubos de chapa. Triángulos, normales suaves y clase."""
    P, N, C = [], [], []
    a = np.arange(n + 1) * 2 * math.pi / n
    h, rl = A / 2, R * .70

    def torno(perfil, mat):
        """Revolución de un perfil [(x, radio)…] que se recorre con lo de fuera a la izquierda; las normales, suaves a lo largo de él."""
        p = np.array(perfil, float)
        t = np.gradient(p, axis=0) if len(p) > 2 else np.repeat(p[1:] - p[:1], 2, 0)
        m = np.column_stack([-t[:, 1], t[:, 0]])
        m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
        for i in range(len(p) - 1):
            for k in range(n):
                q = [(p[e][0], p[e][1] * math.cos(a[g]), p[e][1] * math.sin(a[g])) for e, g in ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))]
                u = [(m[e][0], m[e][1] * math.cos(a[g]), m[e][1] * math.sin(a[g])) for e, g in ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))]
                for f in ((0, 1, 2), (0, 2, 3)):
                    P.append([q[w] for w in f]), N.append([u[w] for w in f]), C.append(mat)
    torno([(-h * .86, rl), (-h * .98, R * .84), (-h * .95, R * .93), (-h * .80, R * .985), (-h * .55, R), (h * .55, R), (h * .80, R * .985), (h * .95, R * .93), (h * .98, R * .84), (h * .86, rl)] if n > 12 else [(-h, R * .9), (-h * .7, R), (h * .7, R), (h, R * .9), (h * .9, rl)], GOMA)
    if n <= 12:
        torno([(h * .9, rl), (h * .62, .01)], LLANTA)
        return np.array(P), np.array(N), np.array(C)
    torno([(h * .86, rl * 1.01), (h * .92, rl * .995), (h * .90, rl * .955)], LLANTA)                       # el labio
    if tipo == 3:                                                 # tapacubos: un plato con ocho ventanas
        torno([(h * .90, rl * .955), (h * .80, rl * .90), (h * .86, rl * .72), (h * .93, rl * .42), (h * .98, rl * .20), (h * .99, .004)], LLANTA)
        for k in range(8):
            t0 = 2 * math.pi * k / 8
            e = [(r, t0 + g * d) for r, g, d in ((rl * .86, -1, .20), (rl * .86, 1, .20), (rl * .66, 1, .13), (rl * .66, -1, .13))]
            q = [(h * (.845 if r > rl * .8 else .895), r * math.cos(t), r * math.sin(t)) for r, t in e]
            for f in ((0, 1, 2), (0, 2, 3)):
                P.append([q[w] for w in f]), N.append([(1, 0, 0)] * 3), C.append(NEGRO)
        return np.array(P), np.array(N), np.array(C)
    torno([(h * .90, rl * .955), (h * .30, rl * .93), (-h * .35, rl * .92)], LLANTA)                        # el cubo por dentro
    torno([(-h * .10, rl * .92), (-h * .12, .02)], NEGRO)
    torno([(h * .02, rl * .66), (h * .03, rl * .30)], METAL)                                                # el disco de freno
    radios = [(2 * math.pi * (k // 2) / 5 + (.17 if k % 2 else -.17), .021, .024) for k in range(10)] if tipo == 0 else [(2 * math.pi * k / 5, .052, .040) for k in range(5)] if tipo == 1 else [(2 * math.pi * k / 10, .017, .021) for k in range(10)]
    for t, w0, w1 in radios:
        c_, s_ = math.cos(t), math.sin(t)
        pon = lambda x, r, w: (x, r * c_ - w * s_, r * s_ + w * c_)
        gira = lambda x, w: (x, -w * s_, w * c_)
        largo = [(.10 * rl, w0, h * .66), (.55 * rl, (w0 + w1) / 2, h * .74), (.965 * rl, w1 * 1.12, h * .86)]
        for (r0, a0, x0), (r1, a1, x1) in zip(largo, largo[1:]):
            for g in (-1, 1):                                     # media cara de delante, redondeada, y el costado
                q = [pon(x0, r0, 0), pon(x1, r1, 0), pon(x1 - .004, r1, g * a1), pon(x0 - .004, r0, g * a0)]
                u = [(1, 0, 0), (1, 0, 0), gira(.80, g * .60), gira(.80, g * .60)]
                l = [pon(x0 - .004, r0, g * a0), pon(x1 - .004, r1, g * a1), pon(x1 - .045, r1, g * a1 * .8), pon(x0 - .045, r0, g * a0 * .8)]
                m = [gira(.35, g * .94)] * 2 + [gira(-.1, g)] * 2
                for q_, u_ in ((q, u), (l, m)):
                    for f in ((0, 1, 2), (0, 2, 3)):
                        P.append([q_[w] for w in f]), N.append([u_[w] for w in f]), C.append(LLANTA)
    torno([(h * .60, .062), (h * .72, .050), (h * .75, .030), (h * .755, .003)], LLANTA)                    # el buje y su tapa
    return np.array(P), np.array(N), np.array(C)


def ruedas(w, lados, tipo):
    p, n, c = rueda(w["r"], min(max(w["goma"], .19), .285), lados, tipo)
    P, N, C = [], [], []
    for y in (w["y1"], w["y0"]):
        for s in (1, -1):
            P.append(p * [s, 1, 1] + [s * w["via"], y, w["r"]]), N.append(n * [s, 1, 1]), C.append(c)
    return np.concatenate(P), np.concatenate(N), np.concatenate(C)


def faros(p, c, F):
    """Los faros de delante, cada uno con sus ejes: [(lado, centro, hacia fuera, hacia arriba, si es grande)…]. Con eso el sombreado pone dos ópticas redondas detrás del cristal."""
    T = F[(c[F[:, 0]] == FARO) & (p[F].mean(1)[:, 1] > .8)]
    if not len(T):
        return []
    u, k = np.unique(np.round(p[T.ravel()], 3), axis=0, return_inverse=True)
    G = k.reshape(-1, 3)
    n, l = connected_components(coo_matrix((np.ones(2 * len(G)), (np.r_[G[:, 0], G[:, 1]], np.r_[G[:, 1], G[:, 2]])), shape=(len(u), len(u))), directed=False)
    sale = []
    for j in range(n):
        q = u[G[l[G[:, 0]] == j]]
        a = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) / 2
        m = q.mean(1)
        o = (m * a[:, None]).sum(0) / max(a.sum(), 1e-9)
        w, E = np.linalg.eigh(((m - o) * a[:, None]).T @ (m - o))
        e, f = E[:, 2], E[:, 1]
        sale.append((np.sign(o[0]), o, e * (np.sign(e[0] * o[0]) or 1), f * (np.sign(f[2]) or 1), a.sum() > .04 and abs(o[0]) > .2, q.reshape(-1, 3).min(0), q.reshape(-1, 3).max(0)))
    return sale


def placas(P, C, z, x=0.0, sale_=0.0):
    """Dos chapas con la matrícula, delante y detrás, apoyadas en lo que más sobresale ahí."""
    q = P.reshape(-1, 3)
    sale = []
    for s, zc in ((1, z[0]), (-1, z[1])):
        m = x if s < 0 else 0.0
        w = q[(np.abs(q[:, 0] - m) < .27) & (np.abs(q[:, 2] - zc) < .07) & (q[:, 1] * s > 0)]
        y = (w[:, 1] * s).max() + .008 + (sale_ if s > 0 else 0) if len(w) else (q[:, 1] * s).max()
        e = [(-.26, -.055), (.26, -.055), (.26, .055), (-.26, .055)]
        sale.append(([(m + a * -s, y * s, zc + b) for a, b in e], (0, s, 0), [((a / .52 + .5), .5 - b / .11) for a, b in e]))
    return sale


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    quien = [] if sys.argv[1:] == ["--junta"] else sys.argv[1:] or list(COCHES)          # --junta: solo vuelve a hacer coches.pack con lo que hay en obra
    obra = os.path.join(AQUI, "obra")
    os.makedirs(obra, exist_ok=True)
    for nom in quien:
        P, N, C, w = (tesla if "delante" in COCHES[nom] else lee)(nom)
        R = [ruedas(w, n, COCHES[nom]["llanta"]) for n in (40, 18, 10)]
        with open(os.path.join(obra, nom + ".bin"), "wb") as h:
            cab = dict(n=len(C), ruedas=[len(q[2]) for q in R])
            b = json.dumps(cab).encode()
            b += b" " * (-(4 + len(b)) % 4)
            h.write(len(b).to_bytes(4, "little") + b)
            for p, n, c in [(P, N, C)] + R:
                h.write(p.astype("<f4").tobytes() + n.astype("<f4").tobytes() + c.astype("<i4").tobytes())
        subprocess.run(["node", "--max-old-space-size=3000", os.path.join(AQUI, "aligera.mjs"), os.path.join(obra, nom), *map(str, COCHES[nom].get("tope", (14000, 4000)))], check=True)
        json.dump(dict(eje=float(abs(w["y1"])), radio=float(w["r"]), delante=float(w["hi"][1]), detras=float(w["lo"][1]), alto=float(w["hi"][2]), placas=placas(P, C, COCHES[nom]["placas"], COCHES[nom].get("placa_x", 0.0), COCHES[nom].get("placa_y", 0.0))), open(os.path.join(obra, nom + ".json"), "w"))
    vb, ib, meta, nv, ni = [], [], [], 0, 0
    for nom, K in COCHES.items():
        f = os.path.join(obra, nom + "_sale.bin")
        if not os.path.exists(f):
            continue
        b = open(f, "rb").read()
        l = int.from_bytes(b[:4], "little")
        cab, o, nn = json.loads(b[4:4 + l]), 4 + l, []
        M = json.load(open(os.path.join(obra, nom + ".json")))
        luces = None
        for q in cab["niveles"]:
            n, t = q["n"], q["t"]
            p, no, c, a, fa = (np.frombuffer(b, d, k, o + s) for d, k, s in (("<f4", 3 * n, 0), ("<f4", 3 * n, 12 * n), ("<i4", n, 24 * n), ("<f4", n, 28 * n), ("<u4", 3 * t, 32 * n)))
            o += 32 * n + 12 * t
            V = np.zeros((n + 8, 20), "u1")
            p, no = p.reshape(-1, 3), no.reshape(-1, 3)
            pl = M["placas"]
            p = np.concatenate([p, np.array([v for s in pl for v in s[0]], "f4")])
            no = np.concatenate([no, np.array([s[1] for s in pl for _ in range(4)], "f4")])
            V[:, :12] = p.astype("<f4").view("u1").reshape(-1, 12)
            V[:, 12:16] = pack.snorm(pack.oct_encode(no.astype(float)), 16).view("u1").reshape(-1, 4)
            V[:, 16] = np.r_[c, [PLACA] * 8]
            V[:, 17] = np.clip(np.round(np.r_[np.clip(a, 0, 1) ** .8, [.85] * 8] * 255), 0, 255)
            k = np.flatnonzero((c == GOMA) | (c == LLANTA))         # para que giren: el centro de su rueda
            V[k, 18], V[k, 19] = round(M["eje"] / 2.55 * 255), round(M["radio"] / .5 * 255)
            luces = faros(p[:n].astype(float), c, fa.reshape(-1, 3)) if luces is None else luces
            for i in np.flatnonzero((c == FARO) & (p[:n, 1] > .8)):          # en un faro: metros desde su centro, hacia fuera / 0,8 y hacia arriba / 0,4; en los pequeños, nada: un reflector liso
                g = min(luces, key=lambda g: np.linalg.norm(np.maximum(np.maximum(g[5] - p[i], p[i] - g[6]), 0)), default=None)
                V[i, 18:] = 0 if g is None or not g[4] else np.clip(np.round((.5 + np.array([(p[i] - g[1]) @ g[2] / .8, (p[i] - g[1]) @ g[3] / .4])) * 255), 1, 255)
            V[n:, 18:] = np.round(np.clip([u for s in pl for u in s[2]], 0, 1) * np.array(255.0))
            F = np.concatenate([fa, n + np.array([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7])])
            vb.append(V), ib.append((F + nv).astype("u4"))
            nn.append([ni, int(F.size)])
            nv, ni = nv + len(V), ni + F.size
        meta.append(dict(radio=M["radio"], nombre=nom, largo=K["largo"], ancho=K["ancho"], alto=M["alto"], batalla=K["batalla"], delante=M["delante"] - K["batalla"] / 2, centro=(M["delante"] + M["detras"]) / 2, niveles=nn))
    f = os.path.join(os.path.dirname(AQUI), "mundo", "coches.pack")
    t = pack.write_pack(f + ".nuevo", dict(modelos=meta), dict(vb=np.concatenate(vb), ib=np.concatenate(ib)), gz=True)
    for k in range(40):                                           # si el juego lo está leyendo, se espera
        try:
            os.replace(f + ".nuevo", f)
            break
        except PermissionError:
            time.sleep(.25)
    print("coches.pack %.2f MB" % (os.path.getsize(f) / 1e6), {q["nombre"]: [n[1] // 3 for n in q["niveles"]] for q in meta})
