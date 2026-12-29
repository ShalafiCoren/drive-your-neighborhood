# -*- coding: utf-8 -*-
"""Las cosas de la calle: coches aparcados, farolas, postes de madera con sus cables, contenedores, señales, buzones y papeleras. Lo llama haz_suelo.py cuando ya están las teselas del suelo; las pinta src/barrio/cosas.ts.

Donde el mapa dice qué hay (datos\\mobiliario), se pone eso. Donde no, se reparten por las calles con reglas de calle de verdad, siempre igual para el mismo mapa:
  - los coches, en línea (en una avenida, no; ni junto a una mediana), a un palmo del bordillo, en el sentido de la marcha; donde la calle deja pasar a otro coche; ni en las esquinas, ni delante de una cochera, ni en un vado, ni en un paso de cebra, ni junto a la salida
  - las farolas, en la acera de un lado (en las avenidas, a los dos y al tresbolillo); los postes de madera y sus cables, en haz_cables.py
  - los contenedores, en el sitio de aparcar; las señales, en las esquinas, a la derecha de quien llega

Deja <sale>\\cosas\\<tx>_<ty>.pack:
    coches  f32 n × 8   x, y, z del suelo a mitad de ejes; rumbo; cuesta delante-detrás y de lado a lado (rad); azar 0 … 1; 0
    modelo, tinte u8    el modelo de ciudad\\aparcados.pack y su color
    cosas   f32 m × 8   x, y, z, rumbo; inclinación delante y de lado; azar; metros que pasa de la altura de su malla
    tipo, dibujo u8     CLASES, y el color o la señal (semáforo: el grupo; el de brazo, más 2 × lo que sale, en palmos de 10 cm)
    cables  f32 k × 8   una hebra por fila: de punta a punta, lo que cuelga y su radio (negativo = gris)
    meta: coche0, cosa0 = número del primero en todo el mapa: el coche k tiene los muros 4k … 4k + 3 de los de clase «coche», y la cosa j es el objeto j del suelo

    python -I haz_cosas.py       # solo las mallas: <aquí>\\cosas_mallas.pack
"""
import glob
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import re
import sys
import time
import unicodedata

import numpy as np
import shapely
import shapely.affinity

sys.path.insert(0, _JUEGO + "/pipeline/lib")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))      # con «python -I» la carpeta propia no entra sola
import candado  # noqa: E402
import haz_cables  # noqa: E402
import sitios  # noqa: E402
from pack import read_pack, write_pack

AQUI = os.path.dirname(os.path.abspath(__file__))
#          nombre        radio  alto  clase     masa
CLASES = [("farola", .07, 6.5, "fixed", 0), ("poste", .125, 6.6, "fixed", 0), ("contenedor", .62, 1.35, "breaks", 160), ("ceda", .032, 2.5, "breaks", 14), ("stop", .032, 2.6, "breaks", 14), ("redonda", .032, 2.6, "breaks", 14), ("cuadrada", .032, 2.6, "breaks", 14), ("buzon", .24, 1.35, "breaks", 45), ("papelera", .20, 1.0, "breaks", 10), ("farola_alta", .085, 8.0, "fixed", 0), ("placa", .032, 2.4, "breaks", 9), ("semaforo_brazo", .10, 4.5, "fixed", 0), ("semaforo_poste", .07, 3.4, "breaks", 60), ("cartel", .032, 2.3, "breaks", 9), ("iglu", .70, 1.6, "breaks", 120), ("triangulo", .032, 2.9, "breaks", 14), ("curva", .032, 2.95, "breaks", 16), ("flecha", .05, 1.5, "breaks", 14), ("armario", .45, 1.5, "breaks", 130), ("marquesina", .9, 2.5, "fixed", 0)]
# lo que se aplasta y se levanta solo: no lleva choque ni número
BLANDAS = ["hito", "tapa", "registro", "tapa_acera", "tapa_calle"]
# lo que alguien ha medido pieza a pieza (datos\\calles) con sus medidas y su color: cada una es una clase con su malla, «armario#2», y se añade al final de CLASES
A_MEDIDA = {"armario": (.45, "breaks", 130), "marquesina": (.9, "fixed", 0), "papelera": (.2, "breaks", 12), "bombeo": (.01, "fixed", 0), "tubo": (.05, "fixed", 0), "tablon": (.4, "fixed", 0), "cargador": (.24, "breaks", 90), "armario_carga": (.6, "fixed", 0), "nave": (.01, "fixed", 0), "barandilla_acera": (.01, "fixed", 0)}
PIEZAS = {}                                                    # nombre de clase -> (lo que la distingue, lo que dijo quien la midió)


def pieza(q):
    """La clase propia de una cosa medida, o None si le vale la malla corriente."""
    if q.get("que") not in A_MEDIDA or not str(q.get("color", "")).startswith("#"):
        return None
    k = json.dumps({n: q[n] for n in ("que", "ancho", "fondo", "largo", "alto", "z", "color", "marco", "panel", "zona", "techo", "enchufe") + (("x", "y") if q.get("zona") else ()) if n in q}, sort_keys=True)
    n = next((n for n, w in PIEZAS.items() if w[0] == k), None)
    if n is None:
        n = "%s#%d" % (q["que"], len(PIEZAS) + 1)
        PIEZAS[n] = (k, q)
        r, que, masa = A_MEDIDA[q["que"]]
        CLASES.append((n, max(r, .45 * q.get("ancho", 0)) if q["que"] in ("armario", "tablon") else r, float(q.get("z", 0)) + float(q.get("alto", 1)), que, masa))
    return n


def de_sitios(datos, que):
    """Lo que dicen los sitios que todos reconocen, modelados aparte (sitios.py): `choca` = [(polígono, alto)…], por donde no se pasa; `quita` = [(polígono, 0)…], donde no van cosas ni coches; `loma` = sus montículos, tal cual. Solo en el barrio de verdad."""
    if os.path.normcase(os.path.abspath(datos)) != os.path.normcase(os.path.join(os.path.dirname(AQUI), "datos")):
        return []
    if que == "loma":
        return [q["loma"] for q in sitios.todos().values() if q.get("loma")]
    r = [(q["poligono"], float(q["alto"])) if isinstance(q, dict) else (q, 0.0) for s in sitios.todos().values() for q in s.get(que) or ()]
    return [(shapely.Polygon(z if isinstance(z[0][0], (int, float)) else z[0]).buffer(0), alto) for z, alto in r if len(z) > 2 or not isinstance(z[0][0], (int, float))]


def supuestas(datos, teselas):
    """Las cosas de las calles sin medir, vestidas con trozos de las medidas (datos\\calles_supuestas\\<tesela>.json, listas de hojas): las de pie, y las tapas y arquetas de su suelo."""
    cosas, tapas = [], []
    for t in teselas:
        f = os.path.join(datos, "calles_supuestas", "%d_%d.json" % tuple(t))
        if os.path.exists(f):
            with open(f, encoding="utf-8") as h:
                j = json.load(h)
            for q in j if isinstance(j, list) else j.get("hojas", [j]):
                cosas += [w for w in q.get("cosas", ()) if "x" in w]
                tapas += [w for w in q.get("suelo", ()) if w.get("que") in ("tapa", "arqueta") and "x" in w]
    return cosas, tapas


def bloques(datos):
    """Lo macizo que hay medido con su contorno, para que choque: [(polígono, alto)…]."""
    r = de_sitios(datos, "choca")
    for f in sorted(glob.glob(os.path.join(datos, "calles", "*.json"))):
        for q in json.load(open(f, encoding="utf-8")).get("cosas", ()):
            if q.get("que") in ("bombeo", "nave") and q.get("zona"):
                r.append((shapely.Polygon(q["zona"]).buffer(0), float(q["alto"])))
            elif q.get("que") == "barandilla_acera" and q.get("largo"):          # fina y larga, atravesada a donde mira
                g, l = math.radians(float(q.get("rumbo") or 0)), float(q["largo"]) / 2
                r.append((shapely.LineString([(q["x"] - math.cos(g) * l, q["y"] + math.sin(g) * l), (q["x"] + math.cos(g) * l, q["y"] - math.sin(g) * l)]).buffer(.05, cap_style="flat"), float(q.get("alto", .95))))
    return r


for f_ in sorted(glob.glob(os.path.join(AQUI, "..", "datos", "calles", "*.json"))):
    with open(f_, encoding="utf-8") as h_:
        for q_ in json.load(h_).get("cosas", ()):
            pieza(q_)
# lo de datos\mobiliario que se pone aquí; de lo demás se ocupa haz_suelo.py
MIAS = {"entrada_prohibida", "farola", "poste", "contenedor", "papelera", "buzon", "buzón", "señal", "senal", "semaforo", "semáforo", "semaforo_brazo", "semaforo_poste", "hito", "cartel", "iglu", "iglú", "tapa_redonda", "armario", "marquesina"}
NUM = {c[0]: i for i, c in enumerate(CLASES)}
MODELOS = [dict(largo=q["largo"], ancho=q["ancho"], centro=q["centro"], nombre=q["nombre"]) for q in read_pack(os.path.join(AQUI, "coches.pack"))[0]["modelos"]]     # los hace coches\haz.py
CORTO = min((i for i, q in enumerate(MODELOS) if q["nombre"] in ("ace", "punto")), key=lambda i: MODELOS[i]["largo"])     # el que se mete donde no cabe otro
CYBER = next(i for i, q in enumerate(MODELOS) if q["nombre"] == "cyber")
# de cada cien coches, cuántos de cada; el Cybertruck va aparte, uno en todo el barrio
CUANTOS = {"tres": 6, "y": 4, "ace": 17, "golf": 20, "urban": 13, "dosmil8": 13, "furgo": 13, "p405": 7, "punto": 7}
PESO = np.array([CUANTOS.get(q["nombre"], 0) for q in MODELOS], float)
PESO /= PESO.sum()
#          blanco gris negro azul rojo plata granate verde
COLORES, DE_REPARTO = [.33, .14, .12, .12, .11, .15, .03, .0], [.86, .03, .0, .03, .0, .08, .0, .0]
# cómo llama a un coche quien mide una calle: lo que dice y lo que se pone
TIPO_DE = (("berlina", ("p405",)), ("monovolumen|furgon", ("furgo",)), ("utilitario|pequen", ("ace", "punto")), ("compacto", ("golf",)), ("todoterreno|suv|grande", ("urban", "dosmil8")))
COLOR_DE = (("blanc", 0), ("plat", 5), ("oscur|negr", 2), ("gris", 1), ("azul", 3), ("granate", 6), ("roj", 4), ("verd", 7))
CALLES = {"residential": (.40, 0), "living_street": (.30, 0), "unclassified": (.22, 1), "tertiary": (.16, 1), "secondary": (.06, 2), "primary": (.0, 2)}     # parte ocupada, categoría
ANCHO1, ANCHO2 = 5.5, 7.9            # calzada a partir de la que se aparca a un lado y a los dos
Q = np.arange(-48, 49) * .25


def pon(nuevo, f):
    """Cambia f por el recién hecho. Si alguien lo está leyendo (el juego, por ejemplo), Windows no deja: se espera y se vuelve a probar."""
    for k in range(60):
        try:
            return os.replace(nuevo, f)
        except PermissionError:
            if k == 59:
                raise
            time.sleep(.25)


def azar(*clave):
    h = 1469598103934665603
    for c in clave:
        for b in str(c).encode():
            h = ((h ^ b) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return np.random.default_rng(h)


class Calle:
    """Una calle muestreada cada metro: eje, rumbo y dónde están los dos bordillos (metros a la derecha del eje)."""
    def __init__(self, n, t):
        self.n, self.t = n, t
        L = np.array(t["linea"], float)
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]
        self.largo = float(d[-1])
        self.s = np.arange(0, max(self.largo, .5), 1.0)
        self.x, self.y = np.interp(self.s, d, L[:, 0]), np.interp(self.s, d, L[:, 1])
        q = lambda k: (np.interp(np.clip(self.s + k, 0, self.largo), d, L[:, 0]), np.interp(np.clip(self.s + k, 0, self.largo), d, L[:, 1]))
        (x0, y0), (x1, y1) = q(-2), q(2)
        self.h = np.arctan2(x1 - x0, y1 - y0)

    def bordillos(self, B):
        """B = metros al bordillo en cada muestra × Q."""
        den = B < -.02
        c0 = np.argmin(np.where(den, np.abs(Q), 99.0), 1)
        n = np.arange(len(den))
        self.vale = den[n, c0] & (np.abs(Q[c0]) < 5)
        r = np.cumsum(~den, 1)
        m = den & (r == r[n, c0][:, None])
        i, j = np.argmax(m, 1), m.shape[1] - 1 - np.argmax(m[:, ::-1], 1)
        cruce = lambda k, o: Q[k] + (Q[o] - Q[k]) * np.clip(B[n, k] / np.where(np.abs(B[n, k] - B[n, o]) < 1e-6, -1e-6, B[n, k] - B[n, o]), 0, 1)
        self.a, self.b = cruce(i, np.maximum(i - 1, 0)), cruce(j, np.minimum(j + 1, m.shape[1] - 1))
        self.abierta = (i == 0) | (j == m.shape[1] - 1)

    def punto(self, s, d):
        x, y, h = np.interp(s, self.s, self.x), np.interp(s, self.s, self.y), self.h[min(int(round(s)), len(self.h) - 1)]
        return x + math.cos(h) * d, y - math.sin(h) * d, h


def llano(n):
    """El nombre de una calle, sin acentos ni palabras de relleno: para casar el del mapa con el de quien la ha medido."""
    n = "".join(c for c in unicodedata.normalize("NFD", (n or "").lower()) if unicodedata.category(c) != "Mn")
    return " ".join(w for w in re.findall("[a-z0-9]+", n) if w not in ("calle", "avenida", "avda", "paseo", "plaza", "camino", "de", "del", "la", "las", "los", "el"))


def medidas(datos):
    """Las calles medidas casa a casa (datos\\calles): en ellas va solo lo que dice su fichero."""
    r = {}
    for f in sorted(glob.glob(os.path.join(datos, "calles", "*.json"))):
        with open(f, encoding="utf-8") as h:
            q = json.load(h)
        p = [(c["x"], c["y"]) for k in ("cosas", "miradores", "arboles") for c in q.get(k, ()) if "x" in c] + [tuple(v[:2]) for c in q.get("suelo", ()) for v in c.get("linea", ())]
        r.setdefault(llano(q.get("calle")) or "- " + os.path.basename(f), []).append(dict(q, puntos=np.array(p, float).reshape(-1, 2), entera=str(q.get("trozo", "entera")).lower().startswith("entera")))
    return r


def sin_acentos(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")


def va(q, c):
    """Hacia dónde se circula por una calle: 1 = como su línea, -1 = al revés, 0 = en los dos sentidos. Manda quien la ha medido."""
    t = sin_acentos((q or {}).get("sentido"))
    if "unico" in t:
        d = t.split("(")[0]
        x, y = ("oeste" not in d and "este" in d) - ("oeste" in d), ("norte" in d or "nor" in d) - ("sur" in d)
        if x or y:
            return 1 if x * (c.x[-1] - c.x[0]) + y * (c.y[-1] - c.y[0]) > 0 else -1
    return 0 if "doble" in t else int(c.t.get("sentido") or 0)


def vistos(q, r):
    """Los coches que vio quien midió la calle: [(modelo, color)…]; None si no dice cuántos."""
    w = q.get("coches")
    n = [int(v) for v in re.findall(r"\d+", str(w.get("cuantos", "")))] if isinstance(w, dict) else []
    if not n:
        return None
    nombres, sale = [m["nombre"] for m in MODELOS], []
    for t in re.split("[,;]", sin_acentos(w.get("cuales"))):
        m = next((m for p, m in TIPO_DE if re.search(p, t)), None)
        if m:
            sale.append((nombres.index(m[int(r.integers(len(m)))]), next((k for p, k in COLOR_DE if re.search(p, t)), int(r.choice(8, p=COLORES)))))
    n = int(r.integers(min(n), max(n) + 1))
    while len(sale) < n:
        k = int(r.choice(len(MODELOS), p=PESO))
        sale.append((k, int(r.choice(8, p=DE_REPARTO if nombres[k] == "furgo" else COLORES))))
    return [sale[i] for i in r.permutation(len(sale))[:n]]


TINTES = np.array([(234, 235, 232), (112, 116, 120), (32, 33, 36), (42, 66, 118), (186, 38, 44), (184, 189, 194), (98, 24, 34), (44, 84, 58)], float)


def como_es(q, r):
    """Modelo y color de un coche que alguien ha visto en su sitio (datos\\calles); None si no hay nada parecido (un remolque, por ejemplo)."""
    nombres, forma = [m["nombre"] for m in MODELOS], sin_acentos(q.get("forma"))
    if q.get("modelo") in nombres:
        k = nombres.index(q["modelo"])
    elif forma:
        m = next((m for p, m in TIPO_DE + (("ranchera|familiar", ("dosmil8",)), ("mini", ("ace",))) if re.search(p, forma)), None)
        if m is None:
            return None
        k = nombres.index(m[int(r.integers(len(m)))])
    else:
        k = int(r.choice(len(MODELOS), p=PESO))
    if "tinte" in q:
        return k, int(q["tinte"])
    if str(q.get("color", "")).startswith("#"):
        c = np.array([int(q["color"][i:i + 2], 16) for i in (1, 3, 5)], float)
        return k, int(np.abs(TINTES - c).sum(1).argmin())
    return k, int(r.choice(8, p=COLORES))


def rumbo_de(q):
    """Hacia dónde mira un coche visto en su sitio, en radianes. Quien mide da el rumbo de lo que hay delante de la tapia: en fila, el coche va a lo largo y la deja a su derecha; en batería, de morro contra ella."""
    return math.radians(float(q.get("rumbo") or 0) + (0 if "tinte" in q else 90 if q.get("en") == "fila" else 180))


def lados_de(q, ap, c, alrededor):
    """A qué lado del eje (1 derecha, -1 izquierda) se refiere quien midió la calle."""
    d = str(ap.get("lado", "")).lower()
    if re.search("ambos|los dos|dos lados", d):
        return [1, -1]
    k = {"norte": (0, 1), "sur": (0, -1), "este": (1, 0), "oeste": (-1, 0)}
    v = next((v for n, v in k.items() if n in d), None)
    if v:
        return [1 if v[0] * math.cos(c.h[len(c.h) // 2]) - v[1] * math.sin(c.h[len(c.h) // 2]) > 0 else -1]
    f = [(p["x"], p["y"]) for p in q.get("cosas", ()) if p.get("que") == "farola"]
    if not f:
        return []
    de = np.mean([(x - c.x[i]) * math.cos(c.h[i]) - (y - c.y[i]) * math.sin(c.h[i]) for x, y in f for i in [int(np.hypot(c.x - x, c.y - y).argmin())]])
    casas = 1 if de > 0 else -1
    return [casas if "casa" in d else -casas]


def reparte(m, P, red, sale, inicio=None, ralo=0.0):
    """Coches y cosas de todo el mapa: dos listas de filas. `ralo` (el anillo de teselas lejanas) = qué parte de los coches de siempre; y ahí, además, solo farolas donde hay acera y señales: ni contenedores, ni cables, ni tapas."""
    hay = set(m.teselas)
    calles = []
    grado = {}
    for n, t in enumerate(red.get("tramos", ())):
        if re.search("foot|steps|path|pedestrian|cycleway|construction|proposed|track", t["tipo"]):
            continue
        for k in (t["a"], t["b"]):
            grado.setdefault(k, []).append(n)
        if t.get("puente") or t["tipo"] not in CALLES or not any((math.floor(x / 250), math.floor(y / 250)) in hay for x, y in (t["linea"][0], t["linea"][-1], t["linea"][len(t["linea"]) // 2])):
            continue
        c = Calle(n, t)
        if c.largo > 6:
            calles.append(c)
    if not calles:
        return [], [], [], []
    medida = medidas(m.datos)
    for c in calles:                                              # qué metros de cada calle están medidos, y hacia dónde se circula
        c.medido, c.mide = np.zeros(len(c.s), bool), None
        for q in medida.get(llano(c.t.get("nombre")), ()):
            p = q["puntos"]
            if not len(p):
                continue
            d = np.hypot(c.x[:, None] - p[:, 0], c.y[:, None] - p[:, 1])
            i = d.argmin(0)[d.min(0) < 16]
            if len(i) or q["entera"]:
                a, b = (0, len(c.s)) if q["entera"] else (max(i.min() - 14, 0), i.max() + 15)
                c.medido[a:b], c.mide = True, q
        c.va = va(c.mide, c)
    mano = os.path.join(AQUI, "a_mano.json")                      # lo visto en las fotos que el mapa aún no trae
    mano = json.load(open(mano, encoding="utf-8")) if os.path.exists(mano) and os.path.normcase(os.path.abspath(m.datos)) == os.path.normcase(os.path.join(os.path.dirname(AQUI), "datos")) else {}
    semaforos = np.array([(q["x"], q["y"]) for q in mano.get("cosas", ()) if q["que"].startswith("semaforo")] + [(-1e6, -1e6)])
    suelas = [shapely.Polygon(q["poligono"][0]) for t in m.teselas for q in m.capa("aceras", t) if q.get("poligono") and len(q["poligono"][0]) > 3]
    arbol = shapely.STRtree(suelas)
    islas = shapely.STRtree([shapely.Polygon(q["poligono"][0]) for t in m.teselas for q in m.capa("aceras", t) if q.get("tipo") in ("mediana", "isleta") and q.get("poligono") and len(q["poligono"][0]) > 3])
    # los metros de calle medidos: a menos de 10 m de ellos no se pone nada por regla, ni por parte de otra calle que acabe ahí
    lo_medido = np.array([(x, y) for c in calles for x, y in zip(c.x[c.medido], c.y[c.medido])] + [(-1e6, -1e6)])
    lejos_de_lo_medido = lambda x, y: float(np.hypot(lo_medido[:, 0] - x, lo_medido[:, 1] - y).min()) > 10

    def fondo(x, y, nx, ny):
        """Metros de acera que hay desde el bordillo de (x, y) hacia (nx, ny)."""
        k = np.arange(1, 31) * .2
        i = np.zeros(len(k), bool)
        i[arbol.query(shapely.points(x + nx * k, y + ny * k), predicate="intersects")[0]] = True
        j = np.flatnonzero(i[:4])
        return 1.2 if not len(j) else float(k[min(j[0] + np.argmin(np.r_[i[j[0]:], False]), len(k) - 1)])
    X, Y, H = (np.concatenate([getattr(c, k) for c in calles]) for k in ("x", "y", "h"))
    o = 0
    for i in range(0, len(calles)):                               # por calles, para no gastar memoria
        c = calles[i]
        n = len(c.s)
        c.bordillos(P.borde(c.x[:, None] + np.cos(c.h)[:, None] * Q, c.y[:, None] - np.sin(c.h)[:, None] * Q))
        o += n
    # ---- donde no se puede: cocheras, vados y pasos de cebra (sitio y media anchura)
    orillas = []                                                  # rayas del borde de la calzada: por fuera de ellas está el arcén
    ejes = []                                                     # donde hay eje pintado, un coche en línea tiene que dejar libre su carril entero
    puertas = []                                                  # (x, y, medio ancho): delante no va un poste
    no, rayas, pintado = [], [], set()                            # rayas = lo pintado que lleva señal: (qué, x, y); pintado = teselas de las que se conocen las marcas
    for t in m.teselas:
        f = os.path.join(sale, "frentes", "%d_%d.json" % t)
        if os.path.exists(f):
            for q in json.load(open(f, encoding="utf-8")).get("frentes", ()):
                (x0, y0), (x1, y1) = q["linea"][0], q["linea"][-1]
                l, s = max(math.hypot(x1 - x0, y1 - y0), 1e-6), 0.0
                for k in q.get("tramos", ()):
                    u = (s + k["ancho"] / 2) / l
                    if k.get("que") in ("puerta", "cochera", "hueco"):
                        puertas.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, k["ancho"] / 2))
                    if k.get("que") in ("cochera", "hueco") and k["ancho"] > 1.8:
                        no.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, k["ancho"] / 2, 9.0))
                    s += k.get("ancho", 0)
        for q in m.capa("bordillos", t):
            if q.get("rebajado"):
                L = np.array(q["linea"], float)
                d = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]
                for s0, s1 in q["rebajado"]:
                    if s1 - s0 < 12:
                        no.append((np.interp((s0 + s1) / 2, d, L[:, 0]), np.interp((s0 + s1) / 2, d, L[:, 1]), (s1 - s0) / 2, 2.2))
        for q in m.capa("marcas", t):                             # {"tipo": "paso_cebra", "poligono": [[…]]} · {"tipo": "stop" | "ceda", "linea": […]}
            pintado.add(t)
            if q.get("tipo") in ("eje", "carril") and q.get("linea"):
                ejes.append(shapely.LineString(q["linea"]))
            if q.get("tipo") == "borde" and q.get("linea") and shapely.LineString(q["linea"]).length > 30:      # las cortas son de paradas y vados
                orillas.append(shapely.LineString(q["linea"]))
            if q.get("tipo") == "paso_cebra" and q.get("poligono"):
                r = np.array(shapely.oriented_envelope(shapely.Polygon(q["poligono"][0])).exterior.coords)
                a, b = sorted((math.dist(r[0], r[1]), math.dist(r[1], r[2])))
                no.append((*r[:4].mean(0), a / 2 + 2.0, b / 2 + 1.5))
                rayas.append(("paso", *r[:4].mean(0)))
            elif q.get("tipo") in ("stop", "ceda") and q.get("linea"):
                L = np.array(q["linea"], float)
                no.append((*L.mean(0), 1.0, 8.0))
                rayas.append((q["tipo"], *L.mean(0)))
    # ---- lo supuesto de las calles sin medir: lo que traiga manda sobre la regla. Donde haya algo medido, no entra
    supone, tapas_supuestas = ([q for q in l if lejos_de_lo_medido(q["x"], q["y"])] for l in supuestas(m.datos, m.teselas))
    ya_supuesto = {str(q["que"]).partition(":")[0] for q in supone}
    no += [(q["x"], q["y"], 1.1, 2.6) for q in supone if q["que"] == "contenedor"]
    no = np.array(no, float).reshape(-1, 4)
    salidas, f = [inicio] if inicio else [], os.path.join(sale, "indice.json")
    if os.path.exists(f):                                         # la de la web es otra
        with open(f, encoding="utf-8") as h:
            salidas += [q for q in [json.load(h).get("inicio_web")] if q]
    for q in salidas:
        g = math.radians(q.get("rumbo", 0))                       # delante de la salida, 60 m sin nada: lo primero que hace un niño es acelerar
        no = np.vstack([no, [[q["x"] + math.sin(g) * 25, q["y"] + math.cos(g) * 25, 36.0, 9.0]]])
    ejes = shapely.multilinestrings(ejes) if ejes else shapely.MultiLineString()
    shapely.prepare(ejes)
    orillas = shapely.multilinestrings(orillas) if orillas else shapely.MultiLineString()
    shapely.prepare(orillas)
    en_arcen = lambda x, y, ancho: not orillas.is_empty and ancho / 2 + .15 < shapely.distance(orillas, shapely.Point(x, y)) < 6
    estorba = lambda x, y: not ejes.is_empty and shapely.distance(ejes, shapely.Point(x, y)) < 3.75
    coches, cosas, cables, blandas = [], [], [], []
    # lo que se puede hacer más alto o más bajo alargando el poste, y lo que mide su malla
    ALTO_DE = {q: round(max(v[2] for v in cosa(q, False).V), 2) for q in ("farola", "farola_alta", "poste", "ceda", "stop", "redonda", "cuadrada", "triangulo", "curva", "cartel", "semaforo_poste", "semaforo_brazo")}
    dicho = {t for t in m.teselas if len(m.capa("mobiliario", t))}                                                  # ahí el mapa ya dice lo que hay
    libre_de = lambda x, y, h, medio, w=no: not len(w) or not bool(np.any((np.abs((w[:, 0] - x) * math.sin(h) + (w[:, 1] - y) * math.cos(h)) < w[:, 2] + medio) & (np.abs((w[:, 0] - x) * math.cos(h) - (w[:, 1] - y) * math.sin(h)) < w[:, 3])))
    def vista(calle, rumbo):
        """Cómo es la farola que mira hacia `rumbo` (grados) en esa calle, si se ha visto: forma y altura."""
        return next((q for q in mano.get("farolas", ()) if llano(q["calle"]) == llano(calle) and (math.cos(math.radians(rumbo)) > 0) == (q["mira"] == "norte")), None)
    for c in calles:
        t, n = c.t, len(c.s)
        ocupa, clase = CALLES[t["tipo"]]
        ocupa *= ralo or 1
        ancho = np.where(c.vale, c.b - c.a, 0)
        ancho = np.min([np.r_[ancho[k:], np.zeros(min(k, n))][:n] for k in range(0, 8)] + [np.r_[np.zeros(min(k, n)), ancho[:-k]][:n] for k in range(1, 8)], 0)      # lo más estrecho en 7 m a cada lado: por ahí tiene que pasar el que venga
        cruce_a, cruce_b = len(grado.get(t["a"], ())) > 2, len(grado.get(t["b"], ())) > 2
        lo, hi = 9.0 if cruce_a else 4.0, c.largo - (9.0 if cruce_b else 4.0)
        r = azar(t.get("osm", c.n), round(c.x[0]), round(c.y[0]))
        uno = 1 if r.random() < .5 else -1                          # el lado bueno donde solo cabe una fila
        avenida = np.median(ancho[c.vale]) > 11 if c.vale.any() else False
        quieto = np.zeros(n, bool)                                  # bordillo recto alrededor
        firme = {}
        for lado in (1, -1):
            e = c.b if lado > 0 else c.a
            ok = c.vale & ~c.abierta
            v = np.ones(n, bool)
            for k in range(1, 4):
                q = np.r_[e[k:], np.full(min(k, n), np.nan)][:n] + np.r_[np.full(min(k, n), np.nan), e[:-k]][:n] - 2 * e
                v &= np.abs(np.nan_to_num(q, nan=9)) < .16
                v &= np.r_[ok[k:], np.zeros(min(k, n), bool)][:n] & np.r_[np.zeros(min(k, n), bool), ok[:-k]][:n]
            firme[lado] = ok & v
        gira = np.abs(np.gradient(np.unwrap(c.h))) if n > 2 else np.zeros(n)
        reserva = {1: [], -1: []}
        isla = {}                                                   # lado → en qué metros lo que hay tras el bordillo es una mediana
        for lado in (1, -1):
            e = (c.b if lado > 0 else c.a) + lado * .35
            isla[lado] = np.zeros(n, bool)
            isla[lado][np.unique(islas.query(shapely.points(c.x + np.cos(c.h) * e, c.y - np.sin(c.h) * e), predicate="intersects")[0])] = True
        if isla[uno].mean() > .4:
            uno = -uno
        seguida = set()                                             # los lados en los que aparcan en fila, uno detrás de otro
        aparca, visto = {}, np.zeros(n, bool)                       # donde se sabe dónde aparcan: lado → qué parte está ocupada, y en qué metros
        for ap in mano.get("aparcamiento", ()):
            if llano(ap["calle"]) == llano(t.get("nombre")) and ap.get("tipo", t["tipo"]) == t["tipo"]:
                aparca.update({k: float(ap["ocupado"]) for k in lados_de({}, ap, c, None)})
                visto[:] = True
                if ap.get("seguida"):
                    seguida |= set(lados_de({}, ap, c, None))
        if c.mide and ("aparcamiento" in c.mide or any(q.get("que") == "coche" for q in c.mide.get("cosas", ()))):      # donde alguien ha visto los coches uno a uno, solo esos
            visto |= c.medido
            for ap in [c.mide["aparcamiento"]] if isinstance(c.mide.get("aparcamiento"), dict) else c.mide.get("aparcamiento") or []:
                aparca.update({k: float(ap.get("ocupado", ocupa)) for k in lados_de(c.mide, ap, c, None)})
        c.rayas = []
        for que, x, y in rayas:
            d = np.hypot(c.x - x, c.y - y)
            if d.min() < (2.5 if que == "paso" else 4.5):
                c.rayas.append((que, int(d.argmin())))

        def cabe(s, lado, medio):
            i0, i1 = int(round(s - medio)), int(round(s + medio))
            if i0 >= 0 and i1 < n and (visto[i0:i1 + 1].any() and lado not in aparca or isla[lado][i0:i1 + 1].any()):
                return False
            return i0 >= 0 and i1 < n and lo + medio <= s <= hi - medio and bool(firme[lado][i0:i1 + 1].all()) and gira[i0:i1 + 1].max() < .02 and all(abs(s - q) > medio + w + .4 for q, w in reserva[lado])

        def pegado(s, lado, dentro):
            """Sitio a `dentro` metros del bordillo hacia la calzada (− = en la acera), y rumbo del bordillo."""
            i = int(round(s))
            e = c.b if lado > 0 else c.a
            j0, j1 = max(i - 2, 0), min(i + 2, n - 1)
            f = math.atan2(float(e[j1] - e[j0]), max(j1 - j0, 1))
            x, y, h = c.punto(s, float(np.interp(s, c.s, e)) - lado * dentro)
            return x, y, h + f
        # ---- contenedores: un grupo cada 170 m de calle de casas
        if clase == 0 and c.largo > 45 and "contenedor" not in ya_supuesto and not ralo:
            for k in range(int(r.poisson(c.largo / 170))):
                for _ in range(8):
                    s, lado, cuantos = float(r.uniform(lo, hi)), 1 if r.random() < .5 else -1, int(r.integers(2, 5))
                    medio = cuantos * .95
                    x, y, h = pegado(s, lado, .75) if 0 <= round(s) < n else (0, 0, 0)
                    if not c.medido[min(max(int(s), 0), n - 1)] and (lado == uno or ancho[min(int(s), n - 1)] > ANCHO2) and ancho[min(int(s), n - 1)] > ANCHO1 and cabe(s, lado, medio) and libre_de(x, y, h, medio + .3) and lejos_de_lo_medido(x, y) and (math.floor(x / 250), math.floor(y / 250)) not in dicho:
                        reserva[lado].append((s, medio))
                        for q in range(cuantos):
                            x, y, h = pegado(s + (q - (cuantos - 1) / 2) * 1.9, lado, .75)
                            cosas.append([x, y, h - lado * math.pi / 2 + float(r.normal(0, .03)), "iglu" if q == 2 else "contenedor", 1 if q == 1 else 0, float(r.random()), 0.0, 0])
                        break
        # ---- coches
        gira_a = lambda lado: 0 if (c.va or lado) > 0 else math.pi    # en una calle de un sentido, todos miran hacia donde va
        junto = lambda q, M: .20 + M["ancho"] / 2 + float(np.clip(q.normal(0, .03), -.05, .05))
        lista = vistos(c.mide, azar("vistos", c.n)) if c.mide and c.mide["entera"] and aparca else None
        for lado in aparca if lista else ():
            q = azar("coches", t.get("osm", c.n), c.n, lado)
            sitios = np.arange(lo + 2.5, hi - 2.5, .5)
            for k, color in lista:
                M, medio = MODELOS[k], MODELOS[k]["largo"] / 2
                for s in q.permutation(sitios):
                    x, y, h = pegado(s, lado, junto(q, M)) if 0 <= round(s) < n else (0, 0, 0)
                    if cabe(s, lado, medio) and libre_de(x, y, h, medio + .4) and not estorba(x, y):
                        h += float(q.normal(0, .012)) + gira_a(lado)
                        coches.append([x - math.sin(h) * M["centro"], y - math.cos(h) * M["centro"], h, k, color, float(q.random())])
                        reserva[lado].append((s, medio))
                        break
        fila = {1: [], -1: []}                                      # lo que se ha ido poniendo a cada lado
        def otro(q, lado):
            """Modelo y color del siguiente de la fila: ni el modelo de los dos de antes ni el color del de antes."""
            p = PESO.copy()
            p[[k for k, _ in fila[lado][-2:]]] = 0
            k = int(q.choice(len(MODELOS), p=p / p.sum()))
            w = np.array(DE_REPARTO if MODELOS[k]["nombre"] == "furgo" else COLORES, float)
            w[[v for _, v in fila[lado][-1:]]] = 0
            return k, int(q.choice(8, p=w / w.sum()))
        for lado in () if lista else seguida:                        # una fila seguida: en cada trozo de bordillo sin portón, los que quepan
            q = azar("coches", t.get("osm", c.n), c.n, lado)
            s, toca = lo, None
            while s < hi:
                toca = toca or otro(q, lado)
                k = next((k for k in (toca[0], CORTO) if 0 <= round(s + MODELOS[k]["largo"] / 2) < n and cabe(s + MODELOS[k]["largo"] / 2, lado, MODELOS[k]["largo"] / 2)
                          and libre_de(*pegado(s + MODELOS[k]["largo"] / 2, lado, .20 + MODELOS[k]["ancho"] / 2), MODELOS[k]["largo"] / 2 + .25) and not estorba(*pegado(s + MODELOS[k]["largo"] / 2, lado, .20 + MODELOS[k]["ancho"] / 2)[:2])), None)
                if k is None or ancho[min(int(round(s + 2)), n - 1)] < 4.4:          # que quede sitio para pasar
                    s += .25
                    continue
                M = MODELOS[k]
                if q.random() < 1 - aparca[lado]:                    # un hueco
                    s, toca = s + M["largo"] + 1.0, None
                    continue
                x, y, h = pegado(s + M["largo"] / 2, lado, junto(q, M))
                h += float(q.normal(0, .010)) + gira_a(lado)
                coches.append([x - math.sin(h) * M["centro"], y - math.cos(h) * M["centro"], h, k, toca[1], float(q.random())])
                fila[lado].append((k, toca[1]))
                s, toca = s + M["largo"] + float(q.uniform(.7, 1.2)), None
        for lado in () if lista else {1, -1} - seguida:
            q = azar("coches", t.get("osm", c.n), c.n, lado)
            s = lo + float(q.uniform(0, 14))
            if ralo:                                              # pocos: el primero no tiene por qué estar en este trozo de calle
                s += float(q.exponential(19.0 * (1 - ocupa) / max(ocupa, .002)))
            while s < hi and (ocupa or visto.any()):
                grupo = 1 + int(q.geometric(.42))
                for _ in range(min(grupo, 7)):
                    k, color = otro(q, lado)
                    M = MODELOS[k]
                    medio = M["largo"] / 2
                    s += medio
                    i = min(int(round(s)), n - 1)
                    if s < hi and (lado in aparca if visto[i] else ancho[i] >= ANCHO2 or (ancho[i] >= ANCHO1 and lado == uno)):
                        x, y, h = pegado(s, lado, junto(q, M))
                        if cabe(s, lado, medio) and libre_de(x, y, h, medio + .5) and not estorba(x, y) and (clase < 2 or en_arcen(x, y, M["ancho"])) and (visto[i] or c.medido[i] or lejos_de_lo_medido(x, y)):
                            h += float(q.normal(0, .012)) + gira_a(lado)
                            coches.append([x - math.sin(h) * M["centro"], y - math.cos(h) * M["centro"], h, k, color, float(q.random())])
                            fila[lado].append((k, color))
                    s += medio + float(q.uniform(.8, 1.7))
                f = max(aparca.get(lado, 0) if visto[min(int(s), n - 1)] else ocupa * (1.0 if ancho[min(int(s), n - 1)] < ANCHO2 else .75), .002)
                s += float(q.exponential(min(grupo, 7) * 5.7 * (1 - f) / f))
        # ---- farolas, y postes de madera con sus cables
        def en_acera(s, lado, que, dibujo=0, dentro=-.36, giro=0.0, tam=0.0):
            for ds in (0, 1.5, -1.5, 3, -3, 4.5, -4.5):
                i = int(round(s + ds))
                if not (0 <= i < n) or not c.vale[i] or c.abierta[i] or c.medido[i] or isla[lado][i]:
                    continue
                x, y, h = pegado(s + ds, lado, 0 if dentro is None else dentro)
                if dentro is None:                                # pegada al borde de dentro de la acera
                    w = min(max(fondo(x, y, lado * math.cos(h), -lado * math.sin(h)) - .30, .36), 3.4)
                    x, y = x + lado * math.cos(h) * w, y - lado * math.sin(h) * w
                if (math.floor(x / 250), math.floor(y / 250)) in dicho or (math.floor(x / 250), math.floor(y / 250)) not in hay or not lejos_de_lo_medido(x, y) or not libre_de(x, y, h, .4) or float(P.borde(np.array([x]), np.array([y]))[0]) < .2 or ralo and not len(arbol.query(shapely.Point(x, y), predicate="intersects")):
                    continue
                cosas.append([x, y, h + (0 if lado > 0 else math.pi) + giro, que, dibujo, float(r.random()), tam, 0])
                return x, y
            return None
        if clase < 2 or avenida:
            paso = 30.0 if ralo else 28.0
            for lado in ((1, -1) if avenida else (uno if isla[-uno].mean() > .4 else -uno,)):
                for s in np.arange(5 + (paso / 2 if avenida and lado < 0 else 0), c.largo - 3, paso):
                    w = vista(t.get("nombre"), math.degrees(c.h[min(int(s), n - 1)]) + (90 if lado < 0 else -90)) if avenida else None
                    f = en_acera(float(s), lado, "farola_alta" if avenida else "farola", dentro=None if avenida else -.50, giro=-math.pi / 2, tam=w["alto"] - ALTO_DE["farola_alta"] if w else 0.0)
                    if f and avenida and r.random() < .12 and not ralo:
                        en_acera(float(s) + 1.6, lado, "papelera", dentro=-.45, giro=-math.pi / 2)
        if clase == 0 and r.random() < c.largo / 900 and not ralo:
            en_acera(float(r.uniform(lo, max(hi, lo + 1))), uno, "buzon", dentro=-.55, giro=-math.pi / 2)
        # ---- paso de cebra: su señal, a la derecha de quien llega por cada lado
        for que, k in c.rayas:
            if que == "paso" and 4 < k < c.largo - 4:
                en_acera(k - 3.0, 1, "cuadrada", dentro=-.40)
                if not t.get("sentido"):
                    en_acera(k + 3.0, -1, "cuadrada", dentro=-.40)
        # ---- señales en las esquinas: a la derecha de quien llega
        for fin in (True, False):
            nodo, v = (t["b"], cruce_b) if fin else (t["a"], cruce_a)
            if not v or c.largo < 26:
                continue
            otras = [CALLES.get(red["tramos"][k]["tipo"], (0, 3))[1] for k in grado[nodo] if k != c.n]
            llega = fin or not t.get("sentido")
            if np.hypot(*(semaforos - (c.x[-1 if fin else 0], c.y[-1 if fin else 0])).T).min() < 32:      # ahí manda el semáforo
                continue
            s = c.largo - 7.5 if fin else 7.5
            lado = 1 if fin else -1
            raya = min(((abs((c.largo if fin else 0) - k), float(k), que) for que, k in c.rayas if que != "paso" and abs((c.largo if fin else 0) - k) < 24), default=None)
            if raya and (avenida or clase > max(otras, default=0) or any(que == "paso" and abs(k - raya[1]) < 9 for que, k in c.rayas) and clase >= max(otras, default=0)):      # la raya es la de un paso de peatones o la de un semáforo, no un stop
                pass
            elif llega and raya:                                  # hay línea de detención pintada: la señal va a su altura
                en_acera(raya[1], lado, raya[2], dentro=-.40)
            elif llega and (math.floor(c.x[-1 if fin else 0] / 250), math.floor(c.y[-1 if fin else 0] / 250)) in pintado:
                if max(otras, default=0) > clase:
                    en_acera(s, lado, "ceda", dentro=-.40)
            elif llega and max(otras, default=0) > clase:
                en_acera(s, lado, "stop" if r.random() < .35 else "ceda", dentro=-.40)
            elif llega and clase == 0 and r.random() < .22:
                en_acera(s, lado, "ceda", dentro=-.40)
            if fin and t.get("sentido"):                              # dirección prohibida, de cara a quien entraría por aquí
                en_acera(s, 1, "redonda", 0, dentro=-.40, giro=math.pi)
            if not fin and clase == 0 and max(otras, default=0) > 0 and r.random() < .5:
                en_acera(14.0, 1, "redonda", 1, dentro=-.40, giro=math.pi)          # 30, para quien entra
    # ---- un Cybertruck en todo el barrio: donde le sobra sitio, a un paseo de la salida
    if inicio and len(coches):
        A = np.array([[q[0], q[1]] for q in coches])
        solo = [np.sort(np.hypot(*(A - a).T))[1] if len(A) > 1 else 99 for a in A]
        k = min(range(len(coches)), key=lambda i: (solo[i] < 9.5, abs(math.hypot(A[i][0] - inicio["x"], A[i][1] - inicio["y"]) - 260)))
        x, y, h, m0 = coches[k][:4]
        d = MODELOS[m0]["centro"] - MODELOS[CYBER]["centro"]
        coches[k][:5] = [x + math.sin(h) * d, y + math.cos(h) * d, h, CYBER, 5]
    if ralo:
        return coches, cosas, cables, blandas
    # ---- lo que dice el mapa, lo medido en cada calle y lo visto en las fotos. rumbo = hacia dónde mira la cosa
    lista = [(q[0], q[1], q[2], str(q[3]), {}) if isinstance(q, (list, tuple)) else (q["x"], q["y"], q.get("rumbo", 0), str(q["tipo"]), q) for t in dicho for q in m.capa("mobiliario", t)]
    lista += [(q["x"], q["y"], q.get("rumbo", 0), str(q["que"]), dict(q, calle=c.get("calle"))) for l in medida.values() for c in l for q in c.get("cosas", ()) if "x" in q and q.get("seguro", 1) >= .5]
    lista += [(q["x"], q["y"], q.get("rumbo", 0), str(q["que"]), q) for q in supone]
    for x, y, rumbo, que, q in list(lista):                       # «mueve»: esa cosa ya estaba, y su sitio bueno es el de quien lo dice
        if q.get("mueve"):
            otras = [w for w in lista if w[4] is not q and w[3].split(":")[0] == q["mueve"] and w[4].get("color") != q.get("color") and math.hypot(w[0] - x, w[1] - y) < 6]
            if otras:
                lista.remove(min(otras, key=lambda w: math.hypot(w[0] - x, w[1] - y)))
    miran = [(x, y, r) for x, y, r, que, q in lista if q.get("rumbo") is not None]
    for w in mano.get("mueve", ()):                               # lo que en la foto se ve un poco más allá
        for k, (x, y, r, que, q) in enumerate(lista):
            if que == w["que"] and math.hypot(x - w["x"], y - w["y"]) < 1.0:
                lista[k] = (*w.get("a", (x, y)), r, que, dict(q, **w.get("pon", {})))
    lista += [(q["x"], q["y"], q.get("rumbo", 0), str(q["que"]), q) for q in mano.get("cosas", ()) if not any(w[3].startswith("semaforo") == q["que"].startswith("semaforo") and math.hypot(w[0] - q["x"], w[1] - q["y"]) < 4 for w in lista)]
    borde = lambda x, y: float(P.borde(np.array([x]), np.array([y]))[0])
    anchas = [c for c in calles if c.vale.any() and np.median((c.b - c.a)[c.vale]) > 11]
    for x, y, rumbo, que, q in lista:
        que, _, resto = que.lower().partition(":")
        suya = pieza(q)
        if (math.floor(x / 250), math.floor(y / 250)) not in hay or que not in MIAS and not suya:
            continue
        u, h, dibujo = float(azar("m", round(x, 1), round(y, 1)).random()), math.radians(rumbo or 0), 0
        if que in ("tapa_redonda", "hito"):
            c = str(q.get("color", ""))
            blandas.append([x, y, h, "tapa" if que != "hito" else que, tono(x, y) if que != "hito" else int(c.startswith("#") and int(c[5:7], 16) > int(c[3:5], 16) + 20), u, 0.0])      # 1: los hitos azules
            continue
        if que in ("señal", "senal"):
            que, dibujo = ("stop", 0) if "stop" in resto else ("ceda", 0) if "ceda" in resto else ("redonda", 2) if "adelantar" in resto else ("redonda", 9) if "derecha" in resto and "prohib" in resto else ("triangulo" if "izquierda" in resto or "peaton" not in str(q.get("nota", "")) else "curva", 1 if "izquierda" in resto else 0) if "curva" in resto else ("cuadrada", 0) if re.search("cebra|peaton|parking|aparca", resto) else ("redonda", 0 if "prohib" in resto else 1)
        elif que == "entrada_prohibida":
            que = "redonda"
        elif que == "cartel":
            que = "cartel" if "pinad" in str(q.get("texto", "")).lower() else "flecha"
        elif que in ("semaforo", "semáforo", "semaforo_brazo", "semaforo_poste"):
            que, dibujo = "semaforo_poste" if que in ("semaforo", "semáforo") else que, int(q.get("grupo", 0))
        elif que == "farola" and vista(q.get("calle"), rumbo or 0):
            w = vista(q["calle"], rumbo or 0)
            que, q = w.get("forma", que), dict(q, alto=w["alto"])
        elif que == "farola":
            que = "farola_alta" if q.get("alto", 0) > 7.2 or not q.get("alto") and any(np.hypot(c.x - x, c.y - y).min() < 14 for c in anchas) else que
        que = suya or {"buzón": "buzon", "iglú": "iglu"}.get(que, que)
        if suya and q.get("rumbo") is None and not q.get("zona"):          # no dice hacia dónde mira: como lo que tenga más cerca
            h = math.radians(min(miran, key=lambda w: math.hypot(w[0] - x, w[1] - y))[2])
        if que not in ("farola", "farola_alta", "poste"):         # la malla de lo que tiene cara mira a -Y
            h += math.pi
        if q.get("zona"):                                         # su malla ya va girada, como el mapa
            h = 0.0
        s, k = math.sin(h), math.cos(h)
        if que == "semaforo_brazo":                               # el pie, junto al bordillo que haya en el juego: por el lado del brazo está la calzada
            dibujo += 2 * int(round(10 * min(float(q.get("brazo", BRAZO)), 12.0)))      # el brazo viaja con el grupo
            for _ in range(60):
                b = borde(x, y)
                if .30 <= b <= 1.0:
                    break
                x, y = (x - k * .1, y + s * .1) if b > 1.0 else (x + k * .1, y - s * .1)
            if q.get("luz"):                                      # se sabe sobre qué punto cuelga la luz: el brazo llega hasta ahí desde donde haya quedado el pie
                dibujo = int(q.get("grupo", 0)) + 2 * int(round(10 * min(max((q["luz"][0] - x) * -k + (q["luz"][1] - y) * s, 2.0), 12.0)))
        elif que.split("#")[0] not in ("semaforo_poste", "contenedor", "iglu", "marquesina", "bombeo", "tubo", "cargador", "armario_carga", "nave", "barandilla_acera") and not q.get("z"):  # nada de pie en la calzada: si el bordillo del juego cae un poco más allá, se aparta de él
            for _ in range(12):
                if borde(x, y) >= .15:
                    break
                gx, gy = borde(x + .5, y) - borde(x - .5, y), borde(x, y + .5) - borde(x, y - .5)
                l = max(math.hypot(gx, gy), 1e-6)
                x, y = x + gx / l * .15, y + gy / l * .15
        cosas.append([x, y, h, que, dibujo, u, float(np.clip(float(q["alto"]) - ALTO_DE[que], -2, 6)) if que in ALTO_DE and q.get("alto") else 0.0, .12 if "torcid" in str(q.get("nota", "")).lower() else 0])
    # ---- los coches vistos uno a uno en su sitio
    for q in (q for l in medida.values() for c in l for q in c.get("cosas", ()) if q.get("que") == "coche" and "x" in q and q.get("seguro", 1) >= .5):
        r = azar("coche visto", round(q["x"], 1), round(q["y"], 1))
        es = como_es(q, r) if (math.floor(q["x"] / 250), math.floor(q["y"] / 250)) in hay else None
        if es:
            h = rumbo_de(q) + float(r.normal(0, .010))
            d = MODELOS[es[0]]["centro"]
            coches.append([q["x"] - math.sin(h) * d, q["y"] - math.cos(h) * d, h, *es, float(r.random())])
    # ---- los cables: los medidos, y postes con los suyos en las demás calles de casas bajas
    cables += haz_cables.medidos(medida, np.array([(q[0], q[1]) for q in cosas if q[3] == "poste"], float).reshape(-1, 2), azar("cables"))
    puertas = np.array(puertas or [(-1e6, -1e6, 0)], float)
    sitio = lambda x, y, h: (math.floor(x / 250), math.floor(y / 250)) in hay and (math.floor(x / 250), math.floor(y / 250)) not in dicho and lejos_de_lo_medido(x, y) and libre_de(x, y, h, .4) and borde(x, y) > .25 and bool(np.all(np.hypot(puertas[:, 0] - x, puertas[:, 1] - y) > puertas[:, 2] + .30))
    cables += haz_cables.por_regla(m, calles, cosas, azar, llano, CALLES, fondo, sitio)[0]
    # ---- tapas de registro de las aceras medidas, e hitos en las isletas que los llevan
    for c in calles:
        q = (c.mide or {}).get("tapas")
        if isinstance(q, dict) and q.get("cada"):
            r = azar("tapas", c.n)
            for lado in lados_de(c.mide, dict(lado="casas"), c, None):
                for s in np.arange(4, c.largo - 3, float(q["cada"])):
                    i = min(int(round(s)), len(c.s) - 1)
                    if c.vale[i] and not c.abierta[i]:
                        e = float((c.b if lado > 0 else c.a)[i]) + lado * float(r.uniform(.5, 1.1))
                        x, y, h = c.punto(float(s), e)
                        blandas.append([x, y, h, "registro", 0, float(r.random()), 0.0])
    primera = next((c for l in medida.values() for c in l), None)
    for l in medida.values():
        for q in (q for c in l for q in (*c.get("suelo", ()), *(tapas_supuestas if c is primera else ())) if q.get("que") in ("tapa", "arqueta") and "x" in q):
            if (math.floor(q["x"] / 250), math.floor(q["y"] / 250)) in hay:
                blandas.append([q["x"], q["y"], math.radians(q.get("rumbo", 0)), "registro" if q["que"] == "arqueta" else "tapa_acera", tono_de(q.get("color")), float(azar("m", q["x"], q["y"]).random()), 0.0])
    # ---- y en la calzada de todas las demás, una tapa de hierro cada 35 a 50 m, a menos de un metro del eje; la mitad, con su cuadro de asfalto nuevo
    ya = [(q[0], q[1]) for q in blandas if q[3].startswith("tapa")] + [(-1e6, -1e6)]
    pinturas = shapely.STRtree([shapely.Polygon(w["poligono"][0]).buffer(.7) for t in m.teselas for w in m.capa("marcas", t) if w.get("poligono") and len(w["poligono"][0]) > 3])
    for c in calles:
        if (c.t.get("firme") or "asfalto") != "asfalto":
            continue
        r = azar("registros", c.n)
        s = float(r.uniform(0, 42))
        while s < c.largo - 1:
            i, nuevo, u = min(int(round(s)), len(c.s) - 1), r.random() < .5, float(r.random())
            for e in (-1, 1) if r.random() < .5 else (1, -1):
                e *= float(r.uniform(.68, .95))
                x, y, h = c.punto(s, e)
                if c.medido[i] or not c.vale[i] or not c.a[i] + .8 < e < c.b[i] - .8 or borde(x, y) > -.8 or min(math.hypot(x - v, y - w) for v, w in ya) < 14 or len(pinturas.query(shapely.Point(x, y), predicate="intersects")):
                    continue
                blandas.append([x, y, h, "tapa" if nuevo else "tapa_calle", tono(x, y) if nuevo else 0, u, 0.0])
                ya.append((x, y))
                break
            s += float(r.uniform(35, 50))
    for q in mano.get("hitos", ()):
        g = [shapely.Polygon(w["poligono"][0]) for t in m.teselas for w in m.capa("marcas", t) if w.get("tipo") == "cebreado" and w.get("poligono")]
        g = min(g, key=lambda w: w.distance(shapely.Point(q["x"], q["y"])), default=None)
        if g is None or g.distance(shapely.Point(q["x"], q["y"])) > 6:
            continue
        g = g.buffer(-.45)
        for e in ([g] if g.geom_type == "Polygon" else list(g.geoms)):
            if not e.is_empty:
                l = e.exterior
                k = max(3, round(l.length / float(q.get("cada", 2.1))))
                for p in (l.interpolate(i / k, normalized=True) for i in range(k)):
                    blandas.append([p.x, p.y, 0.0, "hito", 0, float(azar("h", round(p.x, 1), round(p.y, 1)).random()), 0.0])
    # ---- los sitios modelados aparte traen lo suyo: ahí no queda ni un coche, ni una cosa, ni el cable de un poste que se va
    fuera = shapely.union_all([g for g, _ in de_sitios(m.datos, "quita")] + [g.buffer(.3) for g, _ in de_sitios(m.datos, "choca")])
    if not fuera.is_empty:
        shapely.prepare(fuera)
        dentro = lambda q, r=.1: bool(shapely.dwithin(fuera, shapely.Point(q[0], q[1]), r))
        postes = [q[:2] for q in cosas if q[3] == "poste" and dentro(q)]
        coches, cosas, blandas = [q for q in coches if not dentro(q, 1.6)], [q for q in cosas if not dentro(q)], [q for q in blandas if not dentro(q)]
        cables = [q for q in cables if not any(math.hypot(q[i] - x, q[i + 1] - y) < .6 for x, y in postes for i in (0, 3))]
    return coches, cosas, cables, blandas


FIRME = {}


# colores de tapa vistos en las aceras; el número viaja en el dibujo y la misma lista está en cosas.wgsl (TONOS)
TONOS = ("", "#8d7a70", "#a08674", "#7a6a62", "#6b6560", "#8a8578")


def tono_de(color):
    """El de la lista que más se le parece; 0 = el de siempre."""
    if not str(color or "").startswith("#"):
        return 0
    v = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float)
    return 1 + min(range(len(TONOS) - 1), key=lambda i: np.abs(v(TONOS[i + 1]) - v(color)).sum())


def tono(x, y):
    """Lo claro que es el asfalto del juego en ese sitio, de 0 a 15 (0,04 a 0,19 de luz devuelta): la misma cuenta que `betun` en barrio.wgsl, sobre la misma lámina (mundo\\cielo\\calzada.webp)."""
    f = os.path.join(AQUI, "cielo", "calzada.webp")
    if not FIRME and os.path.exists(f):
        from PIL import Image
        FIRME["m"] = np.asarray(Image.open(f).convert("RGBA"), float) / 255
    if not FIRME:
        return 7
    M = FIRME["m"]
    c = np.mean([M[int(math.floor(y + b)) % M.shape[0], int(math.floor(x + a)) % M.shape[1], :3] for a in (-1, 0, 1) for b in (-1, 0, 1)], 0)
    c = .108 * (np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4) / .27) ** 2.5
    return int(np.clip(round((float(c @ (.2126, .7152, .0722)) - .04) / .01), 0, 15))


def haz(m, P, red, sale, inicio=None):
    """Reparte, apoya cada cosa en su suelo y lo escribe por teselas. Devuelve todo junto, en el orden en que quedan numeradas."""
    coches, cosas, cables, blandas = reparte(m, P, red, sale, inicio)
    donde = [*m.teselas, *getattr(m, "lejanas", ())]
    if len(donde) > len(m.teselas):                               # el anillo: lo mismo, más ralo, y detrás en la numeración
        lejos = reparte(m.anillo(), P, red, sale, None, 1 / 3)
        coches, cosas = coches + lejos[0], cosas + lejos[1]
    casa = os.path.join(sale, "cosas")
    os.makedirs(casa, exist_ok=True)
    C = np.array(coches, float).reshape(-1, 6)
    K = np.array([[q[0], q[1], q[2], NUM[q[3]], q[4], q[5], q[6]] for q in cosas], float).reshape(-1, 7)
    torcido = np.array([q[7] for q in cosas], float)
    W = np.array(cables, float).reshape(-1, 8)
    B = np.array([[q[0], q[1], q[2], len(CLASES) + BLANDAS.index(q[3]), q[4], q[5], q[6]] for q in blandas], float).reshape(-1, 7)
    Bz, Bc, Br = (np.zeros(len(B)) for _ in range(3))
    if len(B):
        s, c, l = np.sin(B[:, 2]), np.cos(B[:, 2]), np.where(B[:, 3] == len(CLASES) + BLANDAS.index("tapa"), .5, np.where(B[:, 3] == len(CLASES) + BLANDAS.index("tapa_calle"), .3, .2))
        z = lambda a, b: P(B[:, 0] + c * a + s * b, B[:, 1] - s * a + c * b)
        Bz, llano_ = z(0, 0), B[:, 3] != len(CLASES) + BLANDAS.index("hito")
        Bc, Br = np.arctan((z(0, l) - z(0, -l)) / (2 * l)) * llano_, np.arctan((z(-l, 0) - z(l, 0)) / (2 * l)) * llano_
    tb = np.floor(B[:, :2] / 250).astype(int)
    e = 1.4
    if len(C):
        x, y, s, c = C[:, 0], C[:, 1], np.sin(C[:, 2]), np.cos(C[:, 2])
        z = lambda a, b: P.terreno(x + c * a + s * b, y - s * a + c * b)
        del_, det, izq, der = z(0, e), z(0, -e), z(-.8, 0), z(.8, 0)
        Cz, cuesta, roll = (del_ + det) / 2, np.arctan((del_ - det) / (2 * e)), np.arctan((izq - der) / 1.6)
    if len(K):
        Kz = P(K[:, 0], K[:, 1])
    if len(W):
        z0, z1 = P(W[:, 0], W[:, 1]) + W[:, 2], P(W[:, 3], W[:, 4]) + W[:, 5]
    tc, tk = np.floor(C[:, :2] / 250).astype(int), np.floor(K[:, :2] / 250).astype(int)
    todos, cada, c0, k0 = [], [], 0, 0
    for t in donde:
        i, j = np.flatnonzero((tc == t).all(1)), np.flatnonzero((tk == t).all(1))
        w = np.flatnonzero((np.floor((W[:, :2] + W[:, 3:5]) / 500).astype(int) == t).all(1)) if len(W) else np.zeros(0, int)
        a = dict(coches=np.column_stack([C[i, 0], C[i, 1], Cz[i], C[i, 2], cuesta[i], roll[i], C[i, 5], np.zeros(len(i))]).astype("f4") if len(i) else np.zeros((0, 8), "f4"), modelo=C[i, 3].astype("u1"), tinte=C[i, 4].astype("u1"),
                 cosas=np.column_stack([K[j, 0], K[j, 1], Kz[j], K[j, 2], np.zeros(len(j)), torcido[j], K[j, 5], K[j, 6]]).astype("f4") if len(j) else np.zeros((0, 8), "f4"), tipo=K[j, 3].astype("u1"), dibujo=K[j, 4].astype("u1"),
                 cables=np.column_stack([W[w, 0], W[w, 1], z0[w], W[w, 3], W[w, 4], z1[w], W[w, 6], W[w, 7]]).astype("f4") if len(w) else np.zeros((0, 8), "f4"))
        b = np.flatnonzero((tb == t).all(1))
        a.update(dibujob=B[b, 4].astype("u1"), blandas=np.column_stack([B[b, 0], B[b, 1], Bz[b], B[b, 2], Bc[b], Br[b], B[b, 5], B[b, 6]]).astype("f4") if len(b) else np.zeros((0, 8), "f4"), blanda=B[b, 3].astype("u1"))
        f = os.path.join(casa, "%d_%d.pack" % t)
        write_pack(f + ".nuevo", dict(tx=t[0], ty=t[1], coche0=c0, cosa0=k0), a, gz=True)
        pon(f + ".nuevo", f)
        todos.append(a)
        c0, k0 = c0 + len(i), k0 + len(j)
    with open(os.path.join(casa, "indice.json.nuevo"), "w") as h:
        json.dump(dict(teselas=[list(t) for t in donde]), h)
    pon(os.path.join(casa, "indice.json.nuevo"), os.path.join(casa, "indice.json"))
    f = os.path.join(sale, "cosas_mallas.pack")
    if not os.path.exists(f) or os.path.getmtime(f) < max(map(os.path.getmtime, [os.path.abspath(__file__), *glob.glob(os.path.join(AQUI, "..", "datos", "calles", "*.json")), *glob.glob(os.path.join(AQUI, "..", "datos", "calles_supuestas", "*.json"))])):
        mallas(f)
    junta = lambda n: np.concatenate([a[n] for a in todos])
    return {n: junta(n) for n in ("coches", "modelo", "tinte", "cosas", "tipo", "dibujo", "cables")}


# ---------------------------------------------------------------- mallas de las cosas: 20 bytes por punto, como las de ciudad\aparcados.pack
ACERO, MADERA, LOZA, COLOR, NEGRO, SENAL, CHAPA, CORREOS, LUZ, GRIS, PARDO, AZUL, CELESTE, LENTE, HITO, TAPA, TAPA_CONT, IGLU, HIERRO, PASO, FLECHA, ARMARIO, VIDRIO, CERCO, COLADO, GALVA, MUPI, PINTADO = range(16, 44)
BRAZO, ALTO_BRAZO, CURVA = 4.4, 6.3, 2.3                       # semáforo de báculo: lo que sale el brazo en la malla (cada uno lleva el suyo), a qué altura y el radio de la curva


class Malla:
    def __init__(self):
        self.V, self.N, self.M, self.F = [], [], [], []
        self.tinta = (.5, .5)                                     # el color de lo PINTADO, en las uv

    def cara(self, p, n, mat, uv=None, ao=1.0):
        o = len(self.V)
        for k, q in enumerate(p):
            self.V.append(q)
            self.N.append(n if np.ndim(n[0]) == 0 else n[k])
            self.M.append((mat, ao if np.ndim(ao) == 0 else ao[k], *(uv[k] if uv else self.tinta)))
        self.F += [(o, o + k, o + k + 1) for k in range(1, len(p) - 1)]

    def pinta(self, color):
        """De qué color va lo PINTADO que venga detrás: «#rrggbb» en 5, 6 y 5 bits, repartidos en las dos uv."""
        r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
        v = r >> 3 << 11 | g >> 2 << 5 | b >> 3
        self.tinta = ((v >> 8) / 255, (v & 255) / 255)
        return PINTADO

    def prisma(self, g, z0, z1, mat):
        """Un polígono levantado: paredes y tapa."""
        g = shapely.geometry.polygon.orient(g)
        p = np.array(g.exterior.coords)[:-1]
        for a, b in zip(p, np.roll(p, -1, 0)):
            d = (b - a) / max(np.hypot(*(b - a)), 1e-9)
            self.cara([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], (d[1], -d[0], 0.0), mat, ao=[.6, .6, 1, 1])
        for t in shapely.constrained_delaunay_triangles(g).geoms:
            self.cara([(x, y, z1) for x, y in list(t.exterior.coords)[:3]], (0, 0, 1), mat)

    def torno(self, perfil, n, mat, eje=(0, 0), tapa=True, ao=1.0):
        """Revolución alrededor de la vertical que pasa por `eje`; perfil = [(radio, alto)…] de abajo arriba."""
        a = np.arange(n + 1) * 2 * np.pi / n
        for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
            nz = (r0 - r1) / max(math.hypot(z1 - z0, r0 - r1), 1e-6)
            nr = math.sqrt(max(1 - nz * nz, 0))
            for k in range(n):
                p = [(eje[0] + r * math.cos(t), eje[1] + r * math.sin(t), z) for r, z, t in ((r0, z0, a[k]), (r0, z0, a[k + 1]), (r1, z1, a[k + 1]), (r1, z1, a[k]))]
                q = [(nr * math.cos(t), nr * math.sin(t), nz) for t in (a[k], a[k + 1], a[k + 1], a[k])]
                self.cara(p, q, mat, ao=ao)
        if tapa:
            r, z = perfil[-1]
            if r > .004:
                self.cara([(eje[0] + r * math.cos(t), eje[1] + r * math.sin(t), z) for t in a[:-1]], (0, 0, 1), mat)

    def tubo(self, puntos, r, n, mat):
        """Tubo por una línea de puntos."""
        P = np.array(puntos, float)
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        u = np.cross(T, np.eye(3)[np.abs(T).max(0).argmin()])                  # el eje del que más se aparta toda la línea
        u /= np.linalg.norm(u, axis=1, keepdims=True)
        v = np.cross(T, u)
        a = np.arange(n + 1) * 2 * np.pi / n
        R = np.broadcast_to(r, len(P))
        for i in range(len(P) - 1):
            for k in range(n):
                d = [np.cos(t) * u[j] + np.sin(t) * v[j] for j, t in ((i, a[k]), (i, a[k + 1]), (i + 1, a[k + 1]), (i + 1, a[k]))]
                self.cara([tuple(P[j] + R[j] * q) for j, q in zip((i, i, i + 1, i + 1), d)], [tuple(q) for q in d], mat)

    def caja(self, c, m, mat, estrecha=1.0, ao=(1, 1)):
        """Caja centrada en c (abajo), medio ancho, medio fondo y alto; arriba, `estrecha` veces más chica."""
        x, y, z = c
        a, b, h = m
        k = estrecha
        e = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for i in range(4):
            p, q = e[i], e[(i + 1) % 4]
            n = np.array([p[1] - q[1], q[0] - p[0], 0.0]) * -1
            n = n / np.linalg.norm(n)
            self.cara([(x + p[0] * a, y + p[1] * b, z), (x + q[0] * a, y + q[1] * b, z), (x + q[0] * a * k, y + q[1] * b * k, z + h), (x + p[0] * a * k, y + p[1] * b * k, z + h)], tuple(n), mat, ao=[ao[0], ao[0], ao[1], ao[1]])
        self.cara([(x + p[0] * a * k, y + p[1] * b * k, z + h) for p in e], (0, 0, 1), mat, ao=ao[1])

    def bulto(self, c, a, b, sube, baja, n, arriba, abajo):
        """Una pastilla: elipse de a × b, `sube` por encima del centro y `baja` por debajo; n = puntos alrededor, hacia arriba y hacia abajo."""
        x, y, z = c
        for alto, k, mat in ((sube, n[1], arriba), (-baja, n[2], abajo)):
            for i in range(k):
                t0, t1 = math.pi / 2 * i / k, math.pi / 2 * (i + 1) / k
                for j in range(n[0]):
                    p, q = [], []
                    for t, u in ((t0, j), (t0, j + 1), (t1, j + 1), (t1, j)):
                        w = 2 * math.pi * u / n[0]
                        p.append((x + a * math.cos(w) * math.cos(t), y + b * math.sin(w) * math.cos(t), z + alto * math.sin(t)))
                        m = np.array([math.cos(w) * math.cos(t) / a, math.sin(w) * math.cos(t) / b, math.sin(t) / alto])
                        q.append(tuple(m / max(np.linalg.norm(m), 1e-9)))
                    self.cara(p, q, mat)

    def luces(self, c, cuales, fino, giro=0.0):
        """Una cabeza de semáforo con el centro en c y de cara a −Y (girada `giro` a la derecha): caja, cristales de 20 cm y sus viseras. cuales = qué luz es cada cristal, de arriba abajo: 0 roja, 1 ámbar, 2 verde, 3 y 4 las de a pie."""
        o = len(self.V)
        m = len(cuales) * .125
        self.caja((0, .035, -m), (.135, .075, 2 * m), CELESTE)
        self.cara([(-.128, -.0415, -m + .008), (.128, -.0415, -m + .008), (.128, -.0415, m - .008), (-.128, -.0415, m - .008)], (0, -1, 0), NEGRO)
        for k, cual in enumerate(cuales):
            z, l = m - .125 - .25 * k, 12 if fino else 6
            e = [(math.cos(2 * math.pi * i / l), math.sin(2 * math.pi * i / l)) for i in range(l)]
            self.cara([(.102 * a, -.046, z + .102 * b) for a, b in e], (0, -1, 0), LENTE, [(a * .5 + .5, b * .5 + .5) for a, b in e], ao=cual / 255)
            if fino:
                w = np.linspace(-.35, math.pi + .35, 9)
                for a, b in zip(w, w[1:]):
                    v = lambda t, y: (.112 * math.cos(t), y, z + .112 * math.sin(t))
                    f = .5 - .5 * math.cos((a + b) / 2 * 2)
                    self.cara([v(a, -.042), v(b, -.042), v(b, -.095 - .10 * f), v(a, -.095 - .10 * f)], (math.cos((a + b) / 2), 0, math.sin((a + b) / 2)), CELESTE if m > .3 else NEGRO)
        s, k = math.sin(giro), math.cos(giro)
        for i in range(o, len(self.V)):
            (x, y, z), t = self.V[i], self.N[i]
            self.V[i] = (c[0] + x * k + y * s, c[1] - x * s + y * k, c[2] + z)
            self.N[i] = (t[0] * k + t[1] * s, -t[0] * s + t[1] * k, t[2])

    def placa(self, puntos, z, r, y=-.045, mat=None):
        """Una señal: chapa plana que mira hacia −Y (a quien llega), con su dibujo en u, v; por detrás, chapa."""
        p = [(a * r, y, z + b * r) for a, b in puntos]
        self.cara(p, (0, -1, 0), SENAL if mat is None else mat, [(a * .5 + .5, b * .5 + .5) for a, b in puntos])
        self.cara([(q[0], y + .012, q[2]) for q in p[::-1]], (0, 1, 0), CHAPA)

    def bytes(self):
        V, N, M, F = np.array(self.V, "f4"), np.array(self.N, float), np.array(self.M, float), np.array(self.F, "u4")
        # hacia fuera: que la normal y el giro de los triángulos digan lo mismo
        a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        mal = np.einsum("ij,ij->i", np.cross(b - a, c - a), N[F].mean(1)) < 0
        F[mal] = F[mal][:, ::-1]
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        o = N / np.abs(N).sum(1, keepdims=True)
        xy = np.where(o[:, 2:] < 0, (1 - np.abs(o[:, 1::-1])) * np.where(o[:, :2] >= 0, 1, -1), o[:, :2])
        d = np.zeros(len(V), dtype=[("p", "f4", 3), ("n", "i2", 2), ("m", "u1", 4)])
        d["p"], d["n"] = V, np.round(np.clip(xy, -1, 1) * 32767)
        d["m"] = np.c_[M[:, 0], np.round(np.clip(M[:, 1:], 0, 1) * 255)]
        return d.tobytes(), F


def poligono(n, giro=0.0):
    return [(math.sin(giro + 2 * math.pi * k / n), math.cos(giro + 2 * math.pi * k / n)) for k in range(n)][::-1]


def cosa(que, fino):
    """La malla de cada clase, origen en el suelo, de cara a −Y (quien llega por detrás)."""
    M, n = Malla(), 12 if fino else 5
    if que in PIEZAS:
        return a_medida(M, n, PIEZAS[que][1], fino)
    if que == "farola":                                           # la de las calles: poste recto galvanizado, sin brazo, y en la punta una pieza ovalada y plana que mira a la calzada (+Y)
        h, r = 6.5, .070
        if fino:
            M.caja((0, 0, 0), (.15, .15, .02), ACERO)
            M.caja((r * .85, 0, .55), (.028, .040, .34), ACERO)
        M.torno([(r, 0), (r * .82, h * .5), (r * .64, h)], n, ACERO)
        M.bulto((0, .20, h + .02), .125, .30, .070, .045, (12, 3, 2) if fino else (6, 2, 1), ACERO, LUZ)
    elif que == "farola_alta":                                    # la de la avenida: poste cónico galvanizado, un codo, un brazo corto y la cabeza ovalada y gorda, con su cristal por debajo
        h, r = 8.0, .098
        if fino:
            M.caja((0, 0, 0), (.18, .18, .02), GALVA)
            M.caja((r * .80, 0, .55), (.032, .050, .38), GALVA)
        M.torno([(r, 0), (r * .80, h * .45), (r * .54, h - .10)], n, GALVA)
        M.torno([(.056, h - .20), (.070, h - .17), (.070, h + .02), (.045, h + .05)], n, GALVA)
        M.tubo([(0, 0, h - .07), (0, .20, h - .055), (0, .46, h - .02)], (.036, .038, .072), 8 if fino else 4, GALVA)
        M.bulto((0, .84, h - .01), .205, .42, .155, .125, (16, 5, 4) if fino else (8, 2, 2), GALVA, LUZ)
    elif que == "poste":                                          # de madera, 6,6 m: arriba, el fleje con su gancho, de donde salen los cables, y la caja negra de los empalmes
        M.torno([(.118, -.1), (.112, 1.5), (.082, 6.56), (.060, 6.6)], n, MADERA)
        if fino:
            M.torno([(.088, 6.12), (.090, 6.13), (.090, 6.19), (.087, 6.20)], n, GALVA, tapa=False)
            M.caja((0, -.12, 6.14), (.020, .045, .022), GALVA)
            M.caja((0, .125, 5.62), (.085, .045, .15), NEGRO)
            M.tubo([(.05, .10, 5.77), (.04, .11, 5.95), (.02, .09, 6.12)], .012, 5, NEGRO)
            M.caja((0, -.112, 1.75), (.045, .006, .055), CHAPA)
    elif que == "contenedor":                                     # de cuatro ruedas, 1,35 x 1,05 y 1,35 de alto: cuerpo gris y tapa curva
        a, b, z0, alto, k = .60, .455, .15, .92, 1.10
        M.caja((0, 0, z0), (a, b, alto), COLOR, k, ao=(.55, 1))
        x, y, z1 = a * k + .025, b * k + .025, z0 + alto - .02
        q = np.linspace(0, math.pi, 9 if fino else 4)
        arco = [(-y * math.cos(t), z1 + .27 * math.sin(t) ** .8) for t in q]
        for (y0, h0), (y1, h1) in zip(arco, arco[1:]):
            nn = np.array([0, -(h1 - h0), y1 - y0])
            nn = tuple(nn / max(np.linalg.norm(nn), 1e-6))
            M.cara([(-x, y0, h0), (x, y0, h0), (x, y1, h1), (-x, y1, h1)], nn, TAPA_CONT, ao=.98)
        for s in (-1, 1):
            M.cara([(s * x, u, v) for u, v in arco], (s, 0, 0), TAPA_CONT, ao=.9)
        if fino:
            M.caja((0, -y - .005, z1 - .03), (x * .96, .02, .05), TAPA_CONT)
            for s in (-1, 1):
                M.caja((s * (x + .02), 0, .86), (.035, .09, .09), GRIS)
                for t in (-1, 1):
                    M.tubo([(s * .49 - .035, t * .35, .085), (s * .49 + .035, t * .35, .085)], .085, 9, NEGRO)
            M.cara([(-.17, -.475, .58), (.17, -.475, .58), (.17, -.487, .80), (-.17, -.487, .80)], (0, -1, 0), LOZA)
    elif que == "iglu":                                           # el del vidrio: verde, redondo, con dos bocas
        M.torno([(.62, .04), (.69, .10), (.70, .85), (.64, 1.18), (.46, 1.45), (.22, 1.57), (.10, 1.60)], 18 if fino else 8, IGLU)
        for s in (-1, 1):
            M.tubo([(0, s * .585, 1.16), (0, s * .665, 1.13)], .125, 12 if fino else 6, IGLU)
            e = [(.105 * math.cos(2 * math.pi * i / 12), .105 * math.sin(2 * math.pi * i / 12)) for i in range(12)]
            M.cara([(u, s * .668, 1.13 + v) for u, v in e], (0, s, 0), NEGRO)
        if fino:
            M.tubo([(-.10, 0, 1.58), (-.07, 0, 1.69), (.07, 0, 1.69), (.10, 0, 1.58)], .016, 6, ACERO)
    elif que == "cartel":                                         # chapa blanca con letras: no aparcar en la pinada
        M.torno([(.026, 0), (.026, 2.27)], 8 if fino else 4, ACERO)
        M.placa([(-.82, 1), (-.82, -1), (.82, -1), (.82, 1)][::-1], 2.02, .275)
    elif que == "tapa":                                           # redonda, de hierro colado, en la calzada; alrededor, un cuadro de asfalto nuevo de bordes rectos
        M.cara([(u * .56, v * .56, .012) for u, v in ((1, 1), (-1, 1), (-1, -1), (1, -1))], (0, 0, 1), CERCO, [(u * .5 + .5, v * .5 + .5) for u, v in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
        e = [(math.cos(2 * math.pi * i / (40 if fino else 12)), math.sin(2 * math.pi * i / (40 if fino else 12))) for i in range(40 if fino else 12)]
        M.cara([(.31 * u, .31 * v, .018) for u, v in e], (0, 0, 1), COLADO, [(u * .5 + .5, v * .5 + .5) for u, v in e])
    elif que == "tapa_calle":                                     # la de la calzada, a ras del asfalto de siempre
        e = [(math.cos(2 * math.pi * i / (40 if fino else 12)), math.sin(2 * math.pi * i / (40 if fino else 12))) for i in range(40 if fino else 12)]
        M.cara([(.31 * u, .31 * v, .012) for u, v in e], (0, 0, 1), COLADO, [(u * .5 + .5, v * .5 + .5) for u, v in e])
    elif que == "tapa_acera":                                     # la misma tapa, sin asfalto alrededor
        e = [(math.cos(2 * math.pi * i / (36 if fino else 12)), math.sin(2 * math.pi * i / (36 if fino else 12))) for i in range(36 if fino else 12)]
        M.cara([(.31 * u, .31 * v, .010) for u, v in e], (0, 0, 1), HIERRO, [(u * .5 + .5, v * .5 + .5) for u, v in e])
    elif que == "registro":                                       # cuadrada, de 40 cm, en la acera
        M.cara([(u * .2, v * .2, .010) for u, v in ((1, 1), (-1, 1), (-1, -1), (1, -1))], (0, 0, 1), HIERRO, [(u * .5 + .5, v * .5 + .5) for u, v in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    elif que in ("triangulo", "curva"):                            # peligro: triángulo con la punta arriba y, en «curva», el paso de peatones debajo
        M.torno([(.030, 0), (.030, 2.92)], 8 if fino else 4, ACERO)
        M.placa(poligono(3), 2.62, .46)
        if que == "curva":
            M.placa([(-1, 1), (-1, -1), (1, -1), (1, 1)][::-1], 2.02, .29, mat=PASO)
    elif que == "flecha":                                         # la blanca y baja del ecoparque, con dos postes
        for x in (-.55, .55):
            M.torno([(.028, 0), (.028, 1.40)], 6 if fino else 4, ACERO, eje=(x, 0))
        M.placa([(-1, .22), (-1, -.22), (1, -.22), (1, .22)][::-1], 1.24, .80, mat=FLECHA)
    elif que == "armario":                                        # la caja verde de los semáforos
        M.caja((0, 0, 0), (.52, .21, .36), LOZA)
        M.caja((0, 0, .36), (.55, .225, 1.10), ARMARIO)
        M.caja((0, 0, 1.46), (.58, .25, .04), ARMARIO)
        if fino:
            M.caja((0, -.228, .40), (.006, .004, 1.02), NEGRO)
            M.caja((.10, -.235, .92), (.012, .012, .12), GRIS)
    elif que == "marquesina":                                     # parada de autobús: techo oscuro, tres cristales detrás y uno al lado por donde llega el autobús, banco, y al otro lado el cartel iluminado
        for x in (-2.50, -.84, .84, 2.50):
            M.caja((x, .60, 0), (.035, .045, 2.36), GALVA)
        M.caja((2.50, -.42, 0), (.035, .035, 2.36), GALVA)
        M.caja((0, -.02, 2.36), (2.68, .76, .05), GRIS)
        M.caja((0, -.02, 2.41), (2.72, .80, .08), NEGRO)
        for a, b in ((-2.46, -.88), (-.80, .80), (.88, 2.46)):
            M.cara([(a, .60, .22), (b, .60, .22), (b, .60, 2.20), (a, .60, 2.20)], (0, -1, 0), VIDRIO, [(0, 0), (b - a, 0), (b - a, 1.98), (0, 1.98)], ao=(b - a) / 2)
            if fino:
                for z in (.19, 2.20):
                    M.caja(((a + b) / 2, .60, z), ((b - a) / 2, .018, .03), GALVA)
        M.cara([(2.50, .56, .22), (2.50, -.38, .22), (2.50, -.38, 2.20), (2.50, .56, 2.20)], (1, 0, 0), VIDRIO, [(0, 0), (.94, 0), (.94, 1.98), (0, 1.98)], ao=.47)
        M.caja((-2.50, 0, .28), (.075, .66, 1.98), GRIS)
        for s in (-1, 1):
            M.cara([(-2.50 + s * .079, -s * .60, .36), (-2.50 + s * .079, s * .60, .36), (-2.50 + s * .079, s * .60, 2.16), (-2.50 + s * .079, -s * .60, 2.16)], (s, 0, 0), MUPI, [(0, 0), (1, 0), (1, 1), (0, 1)])
        M.caja((-.05, .33, .42), (1.55, .19, .045), MADERA)
        if fino:
            for y in (-.45, .45):
                M.caja((-2.50, y, 0), (.05, .06, .28), GRIS)
            for x in (-1.25, -.05, 1.15):
                M.caja((x, .36, 0), (.03, .12, .42), GRIS)
    elif que in ("ceda", "stop", "redonda", "cuadrada", "placa"):
        h = {"ceda": 2.45, "stop": 2.55, "redonda": 2.55, "cuadrada": 2.55, "placa": 2.35}[que]
        M.torno([(.030, 0), (.030, h)], 8 if fino else 4, ACERO)
        if que == "ceda":
            M.placa(poligono(3, math.pi), 2.18, .46)
        elif que == "stop":
            M.placa(poligono(8, math.pi / 8), 2.22, .33)
        elif que == "redonda":
            M.placa(poligono(20 if fino else 9), 2.24, .30)
        elif que == "cuadrada":
            M.placa([(-1, 1), (-1, -1), (1, -1), (1, 1)][::-1], 2.24, .28)
        else:
            M.placa([(-1, .3), (-1, -.3), (1, -.3), (1, .3)][::-1], 2.15, .42)
    elif que == "semaforo_brazo":                                 # báculo: el brazo sale a la izquierda de quien llega, por encima de su carril
        z0 = ALTO_BRAZO - CURVA
        M.torno([(.15, 0), (.15, .03), (.105, .10), (.098, 1.2), (.088, z0)], n, AZUL, tapa=False)
        q = np.linspace(0, math.pi / 2, 9 if fino else 4)
        M.tubo([(-CURVA * (1 - math.cos(t)), 0, z0 + CURVA * math.sin(t)) for t in q] + [(-BRAZO, 0, ALTO_BRAZO)], np.r_[np.linspace(.088, .064, len(q)), .050], n, AZUL)
        M.luces((-BRAZO + .02, -.12, ALTO_BRAZO - .24), (0, 1, 2), fino)
        M.luces((-.27, -.10, 2.80), (0, 1, 2), fino)
        if fino:
            M.caja((-.14, -.02, 2.50), (.10, .02, .025), AZUL)
            M.caja((-.14, -.02, 3.06), (.10, .02, .025), AZUL)
    elif que == "semaforo_poste":                                 # columna baja: arriba el de los coches, a media altura y de lado el de quien cruza a pie
        M.torno([(.16, 0), (.16, .05), (.075, .16), (.066, 1.2), (.060, 2.78)], n, AZUL)
        M.luces((0, 0, 3.17), (0, 1, 2), fino)
        M.luces((-.21, 0, 2.30), (3, 4), fino, giro=math.pi / 2)
        if fino:
            M.caja((-.10, 0, 2.28), (.08, .02, .025), AZUL)
            M.torno([(.069, 1.25), (.068, 1.46)], n, SENAL, tapa=False)
    elif que == "hito":                                           # 75 cm, verde y con dos franjas blancas
        M.torno([(.108, 0), (.100, .03), (.100, .70), (.090, .735), (.035, .75)], 14 if fino else 7, HITO)
    elif que == "buzon":
        M.torno([(.17, 0), (.17, .10), (.24, .13), (.25, 1.12), (.262, 1.14), (.262, 1.20), (.22, 1.28), (.12, 1.34), (.0, 1.355)], 16 if fino else 7, CORREOS, tapa=False)
        M.caja((0, -.245, .97), (.11, .015, .035), NEGRO)
    elif que == "papelera":
        M.torno([(.028, 0), (.028, 1.02)], 7 if fino else 4, ACERO, eje=(0, .24))
        M.torno([(.15, .42), (.19, .95), (.205, .96), (.205, .99)], 14 if fino else 6, COLOR, tapa=False)
        M.torno([(.19, .985), (.16, .93)], 14 if fino else 6, NEGRO)
    return M


def a_medida(M, n, q, fino):
    """Una pieza medida: con el ancho, el fondo, el alto y el color que dijo quien la vio."""
    que, a, f, h, z = q["que"], q.get("ancho", 1.0) / 2, q.get("fondo", .45) / 2, float(q.get("alto", 1.0)), float(q.get("z", 0))
    if que == "armario":                                          # caja de chapa: zócalo, cuerpo, tejadillo, la junta de las dos puertas, la cerradura y las rejillas de abajo
        if not z:
            M.caja((0, 0, 0), (a - .02, f - .02, .09), LOZA)
        mat = M.pinta(q["color"])
        M.caja((0, 0, z + .09), (a, f, h - .13), mat)
        M.caja((0, 0, z + h - .04), (a + .025, f + .025, .04), mat)
        if fino:
            M.caja((0, -f - .002, z + .13), (.004, .004, h - .20), NEGRO)
            M.caja((.07, -f - .010, z + h * .55), (.012, .012, .11), GRIS)
            for x in (-a / 2, a / 2):
                for k in range(4):
                    M.caja((x, -f - .001, z + .16 + .035 * k), (a * .30, .003, .012), NEGRO)
        if q.get("marco"):
            mat = M.pinta(q["marco"])
            for x in (-a, 0, a):
                M.caja((x, -f - .004, z + .05), (.035, .014, h - .06), mat)
            for w in (z + .05, z + h - .09):
                M.caja((0, -f - .004, w), (a, .014, .05), mat)
    elif que == "marquesina":                                     # la de techo curvo: tres postes detrás, el cristal, el banco, y a un lado el tablero de los horarios
        l, f = q.get("largo", 4.0) / 2, q.get("fondo", 1.5) / 2
        for x in (-l + .08, 0, l - .08):
            M.torno([(.038, 0), (.038, h - .20)], 8 if fino else 4, GALVA, eje=(x, f - .16))
            if fino:
                M.tubo([(x, f - .16, h - .22), (x, f - .45, h - .13), (x, -f + .25, h - .17)], (.030, .030, .022), 6, GALVA)
        mat = M.pinta(q["color"])
        k = 9 if fino else 4
        y = np.linspace(f, -f, k)
        alto = h - .16 + .16 * np.cos(y / f * math.pi / 2 * .98) - .06 * (y < 0) * (y / f) ** 2
        for i in range(k - 1):
            d = np.array([0, -(alto[i + 1] - alto[i]), y[i + 1] - y[i]])
            d = d / np.linalg.norm(d) * -1
            M.cara([(-l, y[i], alto[i]), (l, y[i], alto[i]), (l, y[i + 1], alto[i + 1]), (-l, y[i + 1], alto[i + 1])], tuple(d), mat)
            M.cara([(-l, y[i], alto[i] - .045), (l, y[i], alto[i] - .045), (l, y[i + 1], alto[i + 1] - .045), (-l, y[i + 1], alto[i + 1] - .045)], tuple(-d), mat, ao=.6)
            for s in (-1, 1):
                M.cara([(s * l, y[i], alto[i]), (s * l, y[i + 1], alto[i + 1]), (s * l, y[i + 1], alto[i + 1] - .045), (s * l, y[i], alto[i] - .045)], (s, 0, 0), mat)
        for i, s in ((0, 1), (-1, -1)):
            M.caja((0, y[i], alto[i] - .07), (l, .02, .075), mat)
        for x0, x1 in ((-l + .14, -.06), (.06, l - .14)):
            M.cara([(x0, f - .16, .30), (x1, f - .16, .30), (x1, f - .16, 1.95), (x0, f - .16, 1.95)], (0, -1, 0), VIDRIO, [(0, 0), (x1 - x0, 0), (x1 - x0, 1.65), (0, 1.65)], ao=(x1 - x0) / 2)
            if fino:
                for w in (.27, 1.95):
                    M.caja(((x0 + x1) / 2, f - .16, w), ((x1 - x0) / 2, .016, .03), GALVA)
        s = 1 if "der" in str(q.get("panel", "")) else -1           # el tablero: blanco, con la cabecera del color del techo y las líneas de los horarios
        M.caja((s * (l - .05), 0, .55), (.03, f - .30, 1.35), LOZA)
        for w in (-1, 1):
            M.cara([(s * (l - .05) + w * .032, -w * (f - .32), 1.66), (s * (l - .05) + w * .032, w * (f - .32), 1.66), (s * (l - .05) + w * .032, w * (f - .32), 1.88), (s * (l - .05) + w * .032, -w * (f - .32), 1.88)], (w, 0, 0), mat)
            if fino:
                for r in range(9):
                    M.cara([(s * (l - .05) + w * .032, -w * (f - .42), .72 + .095 * r), (s * (l - .05) + w * .032, w * (f - .42 - .10 * (r % 3)), .72 + .095 * r), (s * (l - .05) + w * .032, w * (f - .42 - .10 * (r % 3)), .75 + .095 * r), (s * (l - .05) + w * .032, -w * (f - .42), .75 + .095 * r)], (w, 0, 0), GRIS)
        for y0 in (-f + .30, f - .30):
            M.caja((s * (l - .05), y0, 0), (.025, .025, 1.95), GALVA)
        if q.get("banco"):
            M.caja((.25, f - .42, .43), (l * .62, .18, .04), GRIS)
            for x in (.25 - l * .5, .25 + l * .5):
                M.caja((x, f - .40, 0), (.03, .12, .43), GALVA)
    elif que == "papelera":
        mat = M.pinta(q["color"])
        M.torno([(.17, 0), (.20, .04), (.215, h - .03), (.225, h)], 14 if fino else 6, mat, tapa=False)
        M.torno([(.20, h - .005), (.17, h - .10)], 14 if fino else 6, NEGRO)
    elif que == "tubo":                                           # respiradero: sube, da la vuelta y mira al suelo
        t = np.linspace(0, math.pi, 7 if fino else 4)
        M.tubo([(0, 0, z - .05), (0, 0, z + h - .13)] + [(0, -.10 + .10 * math.cos(w), z + h - .13 + .10 * math.sin(w)) for w in t[1:]] + [(0, -.20, z + h - .20)], .045, 9 if fino else 5, M.pinta(q["color"]))
    elif que == "tablon":
        mat = M.pinta(q["color"])
        for x in (-a + .05, a - .05):
            M.caja((x, 0, 0), (.045, .045, h), mat)
        M.caja((0, -.055, .80), (a, .018, h - .95), mat)
        if fino:
            for w in (.80, h - .20):
                M.caja((0, -.075, w), (a, .012, .05), mat)
    elif que == "cargador":                                       # poste de carga rápida: un aro blanco, alto y plano, con el hueco por el que se ve; la manguera, en el costado
        a, b, r = q["ancho"] / 2, q["fondo"] / 2, .13
        def aro(a, z0, z1, r, n):
            """Contorno de esquinas redondas, en (x, z), en el sentido de las agujas."""
            return [(sx * (a - r) + r * math.sin(t), cz + r * math.cos(t)) for sx, cz, t0 in ((1, z1 - r, 0), (1, z0 + r, 90), (-1, z0 + r, 180), (-1, z1 - r, 270)) for t in np.radians(t0 + np.linspace(0, 90, n))]
        n_ = 7 if fino else 3
        fuera, hueco, mat = aro(a, .04, h, r, n_), aro(a - .085, .62, h - .10, .075, n_), M.pinta(q["color"])
        for L, s in ((fuera, 1), (hueco, -1)):                      # los cantos: el de fuera blanco, el del hueco rojo oscuro
            if s < 0:
                mat = M.pinta("#a51d22")
            for (x0, z0), (x1, z1) in zip(L, L[1:] + L[:1]):
                l = max(math.hypot(x1 - x0, z1 - z0), 1e-9)
                M.cara([(x0, -b, z0), (x1, -b, z1), (x1, b, z1), (x0, b, z0)], (-(z1 - z0) / l * s, 0.0, (x1 - x0) / l * s), mat)
        mat = M.pinta(q["color"])
        for y in (-b, b):
            for (p, q0), (p1, q1) in zip(zip(fuera, hueco), zip(fuera[1:] + fuera[:1], hueco[1:] + hueco[:1])):
                M.cara([(p[0], y, p[1]), (p1[0], y, p1[1]), (q1[0], y, q1[1]), (q0[0], y, q0[1])], (0.0, math.copysign(1, y), 0.0), mat)
        M.caja((0, 0, 0), (a + .03, b + .03, .05), GRIS)
        M.caja((0, -b - .004, .30), (.05, .006, .16), NEGRO)
        s = -1 if q.get("enchufe") else 1
        x = s * (a + .03)
        M.caja((s * (a + .005), -.02, .98), (.035, .055, .20), NEGRO)
        if q.get("enchufe"):                                        # con un coche cargando: la manguera cuelga hasta su toma
            ex, ey, ez = q["enchufe"]
            M.tubo([(x, -.03, 1.0), (x - .05, -.10, .66), (x - .10, -.28, .34), ((x + ex) / 2 - .06, ey * .62, .30), (ex - .10, ey * .90, .58), (ex - .07, ey, ez - .10), (ex - .03, ey, ez)], .018, 6 if fino else 3, NEGRO)
            M.bulto((ex - .02, ey, ez), .055, .05, .05, .05, (8, 2, 2), NEGRO, NEGRO)
        elif fino:
            M.tubo([(x, -.03, 1.06), (x + .045, -.05, .84), (x + .07, -.07, .52), (x + .055, -.08, .26), (x, -.07, .12), (x - .06, -.05, .07)], .017, 6, NEGRO)
    elif que == "barandilla_acera":                               # aros de tubo, uno detrás de otro, con un travesaño
        l = float(q.get("largo", 2.0))
        k = max(1, round(l / 1.3))
        mat, w, r = M.pinta(q["color"]), l / k, .16
        for i in range(k):
            x0, x1 = -l / 2 + w * i + .03, -l / 2 + w * (i + 1) - .03
            codo = [(x0 + r - r * math.cos(t), 0, h - r + r * math.sin(t)) for t in np.linspace(0, math.pi / 2, 5 if fino else 2)]
            M.tubo([(x0, 0, -.05), *codo, *[(x0 + x1 - a, b, c) for a, b, c in codo[::-1]], (x1, 0, -.05)], .024, 7 if fino else 3, mat)
            M.tubo([(x0, 0, h * .48), (x1, 0, h * .48)], .017, 6 if fino else 3, mat)
    elif que == "armario_carga":                                  # el armario que da la corriente: blanco, con rejillas a los lados y un ventilador arriba
        a, b = q["ancho"] / 2, q["fondo"] / 2
        M.caja((0, 0, 0), (a - .03, b - .03, .10), NEGRO)
        mat = M.pinta(q["color"])
        M.caja((0, 0, .10), (a, b, h - .10), mat)
        if fino:
            M.torno([(.33, h), (.33, h + .05)], 14, GRIS)
            M.torno([(.27, h + .05), (.27, h + .055)], 14, NEGRO)
            for k in range(7):
                M.caja((0, -b - .006, .35 + .20 * k), (a * .78, .008, .09), GRIS)
            M.caja((-a * .985, -b - .003, .14), (.008, .008, h - .2), GRIS)
    elif que == "nave":                                           # caseta o nave de cuatro esquinas: paredes, techo (a dos aguas si dice la cumbrera) y puerta
        e = np.array(q["zona"], float) - (q["x"], q["y"])
        if np.hypot(*(e[1] - e[0])) < np.hypot(*(e[2] - e[1])):       # u, a lo largo
            e = np.roll(e, -1, 0)
        u, L = (e[1] - e[0]) / np.hypot(*(e[1] - e[0])), float(np.hypot(*(e[1] - e[0])))
        v, W = (e[2] - e[1]) / np.hypot(*(e[2] - e[1])), float(np.hypot(*(e[2] - e[1])))
        c, en = e.mean(0), lambda s, t: tuple(e.mean(0) + u * s + v * t)
        rect = lambda s0, s1, t0, t1: shapely.Polygon([en(s0, t0), en(s1, t0), en(s1, t1), en(s0, t1)])
        M.prisma(rect(-L / 2, L / 2, -W / 2, W / 2), -.4, h, M.pinta(q["color"]))
        techo = M.pinta(q.get("techo", q["color"]))
        if q.get("cumbrera"):
            z1, k = float(q["cumbrera"]), max(1, round(L / float(q.get("vano", 5))))
            nz = np.array([(z1 - h), W / 2]) / math.hypot(z1 - h, W / 2)
            for lado in (-1, 1):
                f = v * lado
                M.cara([(*en(-L / 2 - .1, lado * (W / 2 + .15)), h - .02), (*en(L / 2 + .1, lado * (W / 2 + .15)), h - .02), (*en(L / 2 + .1, 0), z1), (*en(-L / 2 - .1, 0), z1)], (f[0] * nz[0], f[1] * nz[0], nz[1]), techo)
            for s in (-1, 1):                                       # los dos testeros
                M.cara([(*en(s * L / 2, -W / 2), h - .02), (*en(s * L / 2, W / 2), h - .02), (*en(s * L / 2, 0), z1)], (u[0] * s, u[1] * s, 0.0), techo)
            if fino:                                                # los arcos que se marcan en la lona
                mat = M.pinta("#cfcec8")
                for i in range(k + 1):
                    s = -L / 2 + L * i / k
                    for lado in (-1, 1):
                        M.tubo([(*en(s, lado * (W / 2 + .02)), 0), (*en(s, lado * (W / 2 + .02)), h)], .05, 5, mat)
                        M.tubo([(*en(s, lado * (W / 2 + .12)), h), (*en(s, 0), z1 + .01)], .05, 5, mat)
        else:
            M.prisma(rect(-L / 2 - .07, L / 2 + .07, -W / 2 - .07, W / 2 + .07), h, h + .12, techo)
        if q.get("puerta") and fino:
            mat = M.pinta("#7c8a80")
            M.prisma(rect(-.95, .05, -W / 2 - .03, -W / 2 + .02), 0, 2.05, mat)
            M.prisma(rect(.35, 1.35, -W / 2 - .03, -W / 2 + .02), 1.1, 1.9, mat)
    elif que == "bombeo":                                         # bloque de obra con su contorno, que empieza bajo tierra; los escalones y las chapas, si los dice la nota
        g = shapely.affinity.translate(shapely.Polygon(q["zona"]).buffer(0), -q["x"], -q["y"])
        mat, nota = M.pinta(q["color"]), str(q.get("nota", ""))
        M.prisma(g, -.8, h, mat)
        w = re.search(r"escalones en \(\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\)", nota)
        if w:
            p = np.array([float(w[1]) - q["x"], float(w[2]) - q["y"]])
            e = np.array(shapely.geometry.polygon.orient(g).exterior.coords)
            i = min(range(len(e) - 1), key=lambda i: shapely.LineString(e[i:i + 2]).distance(shapely.Point(p)))
            u = (e[i + 1] - e[i]) / np.hypot(*(e[i + 1] - e[i]))
            v = np.array([u[1], -u[0]])                            # hacia fuera
            p = e[i] + u * np.clip((p - e[i]) @ u, .65, max(np.hypot(*(e[i + 1] - e[i])) - .65, .65))
            for k in range(3):
                M.prisma(shapely.Polygon([p - u * .6 - v * .05, p + u * .6 - v * .05, p + u * .6 + v * .28 * (k + 1), p - u * .6 + v * .28 * (k + 1)]), -.8 if not k else -.8, h * (3 - k) / 4, mat)
        if "chapas" in nota:
            mat, c0 = M.pinta("#8f9497"), np.array(g.representative_point().coords[0])
            r = shapely.minimum_rotated_rectangle(g)
            e = np.array(r.exterior.coords)
            u = max((e[1] - e[0], e[2] - e[1]), key=lambda w: np.hypot(*w))
            u = u / np.hypot(*u)
            v = np.array([-u[1], u[0]])
            for k in (-1.7, 0, 1.7):
                w = shapely.Polygon([c0 + u * (k + i) + v * j for i, j in ((-.62, -.5), (.62, -.5), (.62, .5), (-.62, .5))])
                if g.buffer(-.1).contains(w):
                    M.prisma(w, h - .01, h + .025, mat)
    return M


def letras():
    """Cifras y letras de las matrículas y los carteles, en el orden de `letra` (cosas.wgsl): 9 × 4 casillas de 40 × 52 puntos con lo que hay de cada punto al borde de la letra; 128 = el borde. La letra ocupa 30 × 42: seis puntos por cada una de sus 5 × 7 partes."""
    from PIL import Image, ImageDraw, ImageFont
    from scipy.ndimage import distance_transform_edt as edt
    K = 8
    f = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", 60 * K)
    f.set_variation_by_axes([560, 88])
    alto = f.getbbox("H", anchor="ls")
    S = np.zeros((4 * 52, 9 * 40), "u1")
    for n, q in enumerate("0123456789BCDFGHJKLMNPRSTVWXYZOAEIUQ"):
        a = Image.new("L", (90 * K, 90 * K))
        ImageDraw.Draw(a).text((45 * K, 70 * K), q, 255, f, anchor="ms")
        x0, _, x1, _ = a.getbbox()
        k = 42 * K / -alto[1]                                     # la altura de una mayúscula, 42 puntos; a lo ancho, lo suyo, y lo que pase de 31 se estrecha
        w = min((x1 - x0) * k, 31 * K)
        c = Image.new("L", (40 * K, 52 * K))
        t = a.crop((x0, 70 * K + alto[1] - round(5 * K / k), x1, 70 * K + round(5 * K / k))).resize((round(w), 52 * K), Image.LANCZOS)
        c.paste(t, (round(20 * K - w / 2), 0))
        b = np.asarray(c) > 127
        d = ((edt(b) - edt(~b)) / K).reshape(52, K, 40, K).mean((1, 3))
        S[n // 9 * 52:n // 9 * 52 + 52, n % 9 * 40:n % 9 * 40 + 40] = np.clip(np.round(128 + d * 12.7), 0, 255)
    return S


def mallas(sale):
    vb, ib, meta, v0, i0 = [], [], [], 0, 0
    for que, h in [(q[0], q[2]) for q in CLASES] + [(q, .75) for q in BLANDAS]:                      # las blandas, detrás
        niveles, vidrio = [], None
        for fino in (True, False):
            M = cosa(que, fino)
            v, f = M.bytes()
            claro = np.array([M.M[k[0]][0] == VIDRIO for k in f])             # los cristales van aparte: se pintan al final, dejando ver lo de detrás
            f = np.concatenate([f[~claro], f[claro]])
            vb.append(v), ib.append(f.ravel() + v0)
            m = 3 * int((~claro).sum())
            niveles.append([i0, m])
            if fino and claro.any():
                vidrio = [i0 + m, f.size - m]
            if fino:
                radio = float(np.hypot(*np.array(M.V, float)[:, :2].T).max())
            v0, i0 = v0 + len(v) // 20, i0 + f.size
        meta.append(dict(nombre=que, alto=h, radio=round(radio, 2), niveles=niveles, **(dict(vidrio=vidrio) if vidrio else {})))
    write_pack(sale + ".nuevo", dict(clases=meta), dict(vb=np.frombuffer(b"".join(vb), "u1").reshape(-1, 20), ib=np.concatenate(ib).astype("u4"), letras=letras()), gz=True)
    pon(sale + ".nuevo", sale)
    print("mallas de las cosas: %d puntos, %d triangulos, %.0f KB" % (v0, i0 // 3, os.path.getsize(sale) / 1024), {q["nombre"]: [n[1] // 3 for n in q["niveles"]] for q in meta})


if __name__ == "__main__":
    candado.coge(os.path.join(AQUI, "suelo"))
    mallas(os.path.join(AQUI, "cosas_mallas.pack"))
