# -*- coding: utf-8 -*-
"""Las calles de las coronas (coronas.py): calzadas, aceras y bordillos de cada tesela, con el mismo motor que las 50 del centro.

El ancho de cada calle sale de la foto (franja del color del firme, a 25 cm por píxel) y del hueco entre fincas: entre dos fincas con casa quedan sus dos aceras.
Uso: python -I corona_calles.py k [procesos]            hace la corona k entera y escribe datos\\corona\\{calzadas,aceras,bordillos}
     (se llama a sí mismo: … k --bandas p n   y   … k --teselas p n)"""
import os
import pickle
import subprocess
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c
import calles as K
import calles_teselas as KT
import coronas as Q
import numpy as np
from shapely.geometry import box

SITIO = os.path.join(c.BAJADO, "limpio", "calles_corona")
URBANAS = ("residential", "living_street", "tertiary", "secondary", "primary", "unclassified", "pedestrian")


def caja(k, m=60):
    a, b, d, e = Q.CAJAS[k]
    return box(a * 250 - m, b * 250 - m, (d + 1) * 250 + m, (e + 1) * 250 + m)


def f_bandas(k, p):
    return os.path.join(SITIO, "bandas_%d_%d.json" % (k, p))


def bandas_de(k):
    """Todas las franjas que hay: las del centro mandan."""
    import glob
    r = {}
    for f in sorted(glob.glob(os.path.join(SITIO, "bandas_*.json"))):
        r.update(c.lee_json(f))
    r.update(c.lee_json(os.path.join(c.BAJADO, "limpio", "bandas.json")))
    return r


def lee(k=None):
    """El Catastro (con el municipio de al lado, si está) y las vías. Con k, solo lo de esa corona y 300 m más: cabe en menos de la mitad de memoria."""
    if k:
        f = os.path.join(SITIO, "trozo_%d.pkl" % k)
        de = [os.path.join(c.BAJADO, "limpio", q) for q in ("catastro.pkl", "osm.pkl", "catastro_03.pkl", "fincas_tapia.json")]
        if not os.path.exists(f) or os.path.getmtime(f) < max(os.path.getmtime(q) for q in de if os.path.exists(q)):
            subprocess.run([sys.executable, "-I", os.path.abspath(__file__), str(k), "--trozo"], check=True, creationflags=0x4000)
        with open(f, "rb") as z:                                             # lo escribe la opción --trozo, aquí mismo
            return pickle.load(z)
    return dos_catastros(), K.lee_osm()


def dos_catastros():
    s = K.lee_catastro()
    f = os.path.join(c.BAJADO, "limpio", "catastro_03.pkl")
    if os.path.exists(f):                                                    # lo escribe lee_catastro.py en esta misma carpeta
        with open(f, "rb") as z:
            q = pickle.load(z)
        s = dict(s, **{w: {**s[w], **q[w]} for w in ("edificios", "partes", "parcelas")})
    return s


def haz_trozo(k):
    import gc
    from shapely import prepare
    s = dos_catastros()                                                      # primero uno y luego el otro: los dos a la vez pasan de 1 GB
    C = caja(k, 300)
    prepare(C)
    P = {r: p for r, p in s["parcelas"].items() if C.intersects(p["g"])}
    E = {r: e for r, e in s["edificios"].items() if r in P or C.intersects(e["g"])}
    x0, y0, x1, y1 = C.bounds
    s = dict(parcelas=P, edificios=E, partes={r: s["partes"].get(r, []) for r in E}, direcciones=[q for q in s["direcciones"] if x0 < q["x"] < x1 and y0 < q["y"] < y1], otras=[])
    gc.collect()
    o = K.lee_osm()
    V = {i: v for i, v in o["vias"].items() if v["xy"] and max(p[0] for p in v["xy"]) > x0 and min(p[0] for p in v["xy"]) < x1 and max(p[1] for p in v["xy"]) > y0 and min(p[1] for p in v["xy"]) < y1}
    N = {i: v for i, v in o["nodos"].items() if x0 < v["x"] < x1 and y0 < v["y"] < y1}
    d = (s, {"vias": V, "nodos": N, "relaciones": {}})
    f = os.path.join(SITIO, "trozo_%d.pkl" % k)
    with open(f + ".parte", "wb") as z:
        pickle.dump(d, z, protocol=5)
    os.replace(f + ".parte", f)
    print("corona %d: %d fincas, %d edificios, %d vías" % (k, len(P), len(E), len(V)), flush=True)


def hueco(S, i, d, fia, a, b):
    """Los bordes de la foto (i a la izquierda, d a la derecha) contra las fincas de los dos lados (a, b: a cuánto están del eje)."""
    hay = np.isfinite(a) & np.isfinite(b) & (a + b > 5) & (a + b < 21)
    a, b = np.where(hay, a, 0), np.where(hay, b, 0)
    W = a + b
    ac = np.clip(.17 * W, .9, 2.2)                                            # la acera corriente de una calle de ese ancho
    minima = np.minimum(ac, np.where(W < 8, .8, 1.2))
    bien = fia > .35
    i_ = np.where(bien, np.minimum(i, a - minima), a - ac)
    d_ = np.where(bien, np.maximum(d, -(b - minima)), -(b - ac))
    # la foto puede haber tomado media calle: entre dos fincas, la calzada no baja de lo que dejan dos aceras anchas
    corta = bien & (i_ - d_ < W - 2 * 2.9)
    i_, d_ = np.where(corta, a - 2.6, i_), np.where(corta, -(b - 2.6), d_)
    return np.where(hay, i_, i), np.where(hay, d_, d), np.where(hay, np.maximum(fia, .5), fia), hay


def haz_bandas(k, p, n):
    import bandas as BB
    from tiras import Foto
    s, o = lee(k)
    foto = Foto("pnoa1000", 1000, 4096, guarda=4)
    ya = set(bandas_de(k))
    C = caja(k)
    vias = [(v, g) for v, g in K.vias_coche(o, C) if str(v["id"]) not in ya][p::n]
    pub = K.Rayos([K.suelo_publico(s, K.vias_coche(o, C.buffer(100)), C.buffer(100))])
    r, t, calle = {}, time.time(), 0
    for z, (v, g) in enumerate(vias):
        h = v["tags"]["highway"]
        try:
            S, i, d, fia = BB.banda(foto, g, K.ANCHO[h] / 2, pub if h not in ("track", "service") else None)
        except Exception as e:
            print("  sin foto:", v["id"], h, round(g.length), e, flush=True)
            S = BB.puntos(g)[0]
            i, d, fia = np.full(len(S), K.ANCHO[h] / 2), np.full(len(S), -K.ANCHO[h] / 2), np.zeros(len(S))
        if h in URBANAS:
            _, P, N = BB.puntos(g)
            a, _ = pub.tira(P, N, 14)
            b, _ = pub.tira(P, -N, 14)
            i, d, fia, hay = hueco(S, i, d, fia, a, b)
            calle += hay.mean() > .5
        r[str(v["id"])] = {"s": [round(float(q), 1) for q in S], "i": [round(float(q), 2) for q in i], "d": [round(float(q), 2) for q in d], "fia": [round(float(q), 2) for q in fia]}
        if z % 100 == 0:
            print("  franjas %d de %d, %.0f s" % (z, len(vias), time.time() - t), flush=True)
    c.guarda_json(f_bandas(k, p), r)
    print("  franjas: %d vías en %.0f s; fía media %.2f; entre dos fincas %d" % (len(r), time.time() - t, np.mean([np.mean(q["fia"]) for q in r.values()]) if r else 0, calle), flush=True)


def prepara(k):
    t = time.time()
    s, o = lee(k)
    C, man = caja(k), K.manual()
    vias = K.vias_coche(o, C)
    pub = K.suelo_publico(s, vias, C)
    urbanas = dict(s, parcelas={r: p for r, p in s["parcelas"].items() if not p["ref"][5].isalpha()})
    pisable = K.suelo_publico(urbanas, vias, C)                              # todo menos las fincas del pueblo
    fr = K.franjas(vias, pub, man.get("vias"), bandas_de(k))
    G = {"vias": vias, "pub": pub, "fr": fr, "tiras": {v["id"]: K.franja_poligono(fr[v["id"]]) for v, _ in vias}, "privadas": {v["id"] for v, g in vias if K.es_privada(v, g, pisable)}, "calles": [], "pisable": pisable.buffer(.25)}
    f = os.path.join(SITIO, "entera_%d.pkl" % k)
    with open(f + ".parte", "wb") as z:
        pickle.dump(G, z, protocol=5)
    os.replace(f + ".parte", f)
    print("corona %d: %d vías de punta a punta, %.0f s" % (k, len(vias), time.time() - t), flush=True)


def haz_teselas(k, p, n):
    s, o = lee(k)
    with open(os.path.join(SITIO, "entera_%d.pkl" % k), "rb") as z:              # lo escribe prepara(), aquí mismo
        G = pickle.load(z)
    M, t = KT.Mapa(s, G, SITIO), time.time()
    suyas = Q.teselas(k)[p::n]
    for z, (i, j) in enumerate(suyas):
        d, que = M.una(i, j)
        for capa, q in (("calzadas", KT.json_calzadas(d, i, j)), ("aceras", KT.json_aceras(d, i, j)), ("bordillos", KT.json_bordillos(d, i, j))):
            c.guarda_json(os.path.join(Q.RAIZ, capa, c.nombre(i, j) + ".json"), q, separators=(",", ":"))
        if z % 10 == 9 or z == len(suyas) - 1:
            print("  teselas %d de %d, %.0f s" % (z + 1, len(suyas), time.time() - t), flush=True)


def reparte(k, que, n):
    P = [subprocess.Popen([sys.executable, "-I", "-u", os.path.abspath(__file__), str(k), que, str(p), str(n)], creationflags=0x4000) for p in range(n)]
    mal = [p.wait() for p in P]
    assert not any(mal), (que, mal)


if __name__ == "__main__":
    os.makedirs(SITIO, exist_ok=True)
    k = int(sys.argv[1])
    if "--trozo" in sys.argv:
        haz_trozo(k)
    elif len(sys.argv) > 3 and sys.argv[2] == "--bandas":
        haz_bandas(k, int(sys.argv[3]), int(sys.argv[4]))
    elif len(sys.argv) > 3 and sys.argv[2] == "--teselas":
        haz_teselas(k, int(sys.argv[3]), int(sys.argv[4]))
    else:
        lee(k)
        n, t = int(sys.argv[2]) if len(sys.argv) > 2 else 3, time.time()
        if "--sin-bandas" not in sys.argv:
            reparte(k, "--bandas", n)
        prepara(k)
        reparte(k, "--teselas", n)
        print("corona %d: calles hechas en %.0f s" % (k, time.time() - t), flush=True)
