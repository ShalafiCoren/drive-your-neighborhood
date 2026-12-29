# -*- coding: utf-8 -*-
"""Lo que se ve de una finca desde la calle: tapias, pilares, rejas, puertas y cocheras. Va el primero: decide el dibujo de cada frente sin levantar nada.

    python -I haz_frentes.py [tx_ty ...]

Entra: datos\\parcelas (o prov\\parcelas mientras no llegue), calzadas, aceras, edificios, fichas\\<id>.json (lo visto en foto: manda) y zona.json (lo corriente de aqui).
Sale: frentes\\<tx>_<ty>.json = {"frentes": [{"finca", "linea" (de izquierda a derecha visto desde la calle), "tramos"}], "vecinos": [{"linea", "alto", "color"}]}
Lo leen haz_suelo.py (para que se choque con ello) y haz_teselas.py (para levantarlo). Un tramo: {"ancho", "que": pilar|muro|puerta|cochera|seto|hueco, "alto", "color", "base": {"alto", "color", "acabado"}, "encima": {"que", "alto", "color"}, "remate"}.
"""
import hashlib
import json
import math
import os
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, MultiLineString, Point, Polygon
from shapely.ops import linemerge, unary_union

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.environ.get("BARRIO_DATOS") or os.path.join(os.path.dirname(AQUI), "datos")
SALE = os.environ.get("BARRIO_FRENTES") or os.path.join(AQUI, "frentes")
L = 250.

# lo corriente de aqui, visto en las fotos de fachada de estas calles; zona.json lo cambia
ZONA = {
    "tapia": [["#f3f1ea", 5], ["#eee6d2", 3], ["#e6d6b8", 2], ["#cbb79c", 1.5], ["#efe9dc", 3], ["#d9cdb8", 1], ["#f0d9a8", 1.5]],
    "acabado": [["liso", 7.0], ["bloque", .8], ["laja", 1.0], ["mamposteria", .6], ["ladrillo", .6]],
    "encima": [["reja", 4.5], ["reja_malla", 2.6], ["celosia", 1.4], ["balaustrada", .9], ["malla", .6], ["lamas", .6], ["nada", 1.2]],
    "reja": [["#1f2224", 5], ["#f2f2ef", 2], ["#2f4a3a", 1.2], ["#5a3a28", 1]],
    "puerta": [["#1f2224", 4], ["#f2f2ef", 2], ["#2f5a46", 1], ["#6b4229", 1.4], ["#8a8d90", 1]],
    "remate": [["losa", 5], ["piramide", 1.6], ["pina", 1], ["bola", .5], ["teja", 1]],
    "seto": .35, "buganvilla": .22, "naranjo": .3,
}
PIEDRAS = {"laja": ["#b9a78f", "#a89f94", "#c4b7a4"], "mamposteria": ["#c9bb9f", "#bfae90"], "ladrillo": ["#a5563e", "#b0654a", "#9b5a44"], "bloque": ["#d8c4a4", "#cfc6b8", "#e8e2d4"], "piedra": ["#cbbd9f", "#a39b90", "#b58d52"], "azulejo": ["#dba88f", "#cbcac6", "#d2c1a4"]}


MATERIALES = {                                                           # cual de los medidos toca a cada acabado (vistos.py), con lo que se ve en la calle ya mirada
    "losa": [["losa_lisa", 5], ["losa_veta", 1.5], ["caliza", 1.2]], "piedra": [["pizarra_ocre", 1.2], ["cuarcita", 1.2], ["pizarra_gris", 1]], "mamposteria": [["irregular_blanca", 1.2], ["irregular_parda", 1.2], ["irregular_dorada", 1]],
    "laja": [["laja_fina", 2], ["laja_fina_clara", 1]], "azulejo": [["azulejo_rombos", 1.5], ["losa_jaspeada", 1]], "rugoso": [["tirolesa_gruesa", 1]], "ladrillo": [["plaqueta", 1]],
}


class Azar:
    def __init__(self, clave):
        self.r = np.random.default_rng(int(hashlib.md5(str(clave).encode()).hexdigest()[:12], 16))

    def __call__(self, a=0., b=1.):
        return a + (b - a) * float(self.r.random())

    def uno(self, lista):
        return lista[int(self.r.integers(len(lista)))]

    def segun(self, pares):
        t = self() * sum(p[1] for p in pares)
        for v, p in pares:
            t -= p
            if t <= 0:
                return v
        return pares[-1][0]


def lee(capa, t, raiz=DATOS):
    p = os.path.join(raiz, capa, "%d_%d.json" % t)
    if not os.path.isfile(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def pol(a):
    p = Polygon(a[0], [q for q in a[1:] if len(q) > 2])
    return p if p.is_valid else p.buffer(0)


def fichas():
    d, o = os.path.join(DATOS, "fichas"), {}
    if os.path.isdir(d):
        for n in os.listdir(d):
            if n.endswith(".json"):
                try:
                    with open(os.path.join(d, n), encoding="utf-8") as f:
                        o[n[:-5]] = json.load(f)
                except (OSError, ValueError):
                    pass
    for k, v in o.items():                                               # «igual que la de al lado», con sus diferencias
        if v.get("igual_que") in o:
            o[k] = {**o[v["igual_que"]], **v}
    return o


def supuestas(t):
    """Las fincas que nadie ha mirado, vestidas de arriba abajo con la tapia de una casa vista del mismo tipo (barrio-miradas): {id: ficha}. Manda sobre el sorteo pieza a pieza, y no sobre una ficha."""
    p = os.path.join(DATOS, "supuestas", "%d_%d.json" % t)
    if not os.path.isfile(p):
        return {}
    try:
        with open(p, encoding="utf-8") as f:
            return {q["id"]: q for q in json.load(f)}
    except (OSError, ValueError):
        return {}


def seguida(tr, W):
    """La misma tapia por un lado sin puertas: su ritmo de pilares y panos. Un muro ciego largo, solo si ella lo es."""
    muros = [x for x in tr if x["que"] == "muro"]
    calados = [x for x in muros if x.get("encima")]
    liso, pil = max(calados or muros, key=lambda x: x["ancho"]), next((x for x in tr if x["que"] == "pilar"), None)
    if pil is None or W < 2.4:
        return [{**liso, "ancho": round(W, 3)}]
    wp = min(.45, pil["ancho"])
    pano = min(3.4, max(2.2, liso["ancho"]))
    n = max(1, int(round((W - wp) / (pano + wp))))
    v = (W - wp * (n + 1)) / n
    if v < .5:
        return [{**liso, "ancho": round(W, 3)}]
    s = [{**pil, "ancho": wp}]
    for _ in range(n):
        s += [{**liso, "ancho": round(v, 3)}, {**pil, "ancho": wp}]
    return s


def reparte(ficha, lados):
    """Que frente prestado va en cada lado de la finca: eligen primero los lados mas largos. {lado: frente}"""
    s, libres = {}, set(i for i, d in enumerate(ficha.get("frentes") or []) if len(d.get("linea") or []) > 1 and d.get("tramos"))
    for j in sorted(range(len(lados)), key=lambda j: -math.dist(*lados[j])):
        a, b = lados[j]
        W = math.dist(a, b)
        u, m = ((b[0] - a[0]) / max(W, 1e-6), (b[1] - a[1]) / max(W, 1e-6)), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        mejor = None
        for i in libres:
            l = ficha["frentes"][i]["linea"]
            w = math.dist(l[0], l[-1]) or 1.
            gira = 1 - ((l[-1][0] - l[0][0]) * u[0] + (l[-1][1] - l[0][1]) * u[1]) / w
            k = math.hypot((l[0][0] + l[-1][0]) / 2 - m[0], (l[0][1] + l[-1][1]) / 2 - m[1]) + 12 * gira + abs(w - W) * .5
            if mejor is None or k < mejor[0]:
                mejor = (k, i)
        tr = ficha["frentes"][mejor[1]]["tramos"] if mejor else []
        muros = [x for x in tr if x["que"] == "muro"]
        if mejor and muros and W >= sum(x["ancho"] for x in tr if x["que"] != "muro") + .5 * len(muros):      # cabe con sus puertas
            s[j] = mejor[1]
            libres.discard(mejor[1])
    return s


def prestada(ficha, a, b, usadas, cual=-1):
    """El frente prestado que mejor le va al lado a-b de una finca, estirado a su medida: los muros dan de si, puertas, cocheras y pilares guardan su ancho. cual = el que le toca (reparte), o None. (tramos, cosas, plantas) o None."""
    W = math.hypot(b[0] - a[0], b[1] - a[1])
    m, u = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), ((b[0] - a[0]) / max(W, 1e-6), (b[1] - a[1]) / max(W, 1e-6))
    mejor = None
    for i, d in enumerate(ficha.get("frentes") or []):
        l = d.get("linea") or []
        if len(l) < 2 or not d.get("tramos"):
            continue
        w = math.hypot(l[-1][0] - l[0][0], l[-1][1] - l[0][1]) or 1.
        gira = 1 - ((l[-1][0] - l[0][0]) * u[0] + (l[-1][1] - l[0][1]) * u[1]) / w      # 0 si va en el mismo sentido
        lejos = math.hypot((l[0][0] + l[-1][0]) / 2 - m[0], (l[0][1] + l[-1][1]) / 2 - m[1])
        k = lejos + 12 * gira + abs(w - W) * .5 + (30 if i in usadas else 0) - (1000 if i == cual else 0)
        if mejor is None or k < mejor[0]:
            mejor = (k, i, d)
    if mejor is None:
        return None
    k, i, d = mejor
    tr = [dict(x) for x in d["tramos"]]
    muros = [x for x in tr if x["que"] == "muro"]
    if not muros:
        return None
    fijo = sum(x["ancho"] for x in tr if x["que"] != "muro")
    liso = max(muros, key=lambda x: x["ancho"])
    if W < 1.2 or i in usadas or cual is None or W < fijo + .5 * len(muros):      # no cabe con sus puertas, o esa puerta ya esta puesta en otro lado: la misma tapia, seguida
        return seguida(tr, W), [], []
    usadas.add(i)
    antes = np.cumsum([0.] + [x["ancho"] for x in tr])
    libre = sum(x["ancho"] for x in muros)
    for x in muros:
        x["ancho"] = round(x["ancho"] * (W - fijo) / libre, 3)
    ahora = np.cumsum([0.] + [x["ancho"] for x in tr])
    lleva = lambda x: round(float(np.interp(x, antes, ahora)), 3)
    cosas = [{**q, "x": lleva(q["x"])} for q in d.get("cosas") or [] if "x" in q]
    verde = [{**v, **({"x": lleva(v["x"])} if "x" in v else {})} for v in d.get("verde") or []]
    return tr, cosas, verde


# ---------------------------------------------------------------- inventar un frente
# que se ve de tapia segun la finca: hileras estrechas o chales. (tipo, peso)
TIPOS = {
    False: [["calado", 4.2], ["tela", 2.0], ["ciega", 1.4], ["reja", 1.6], ["seto", .8], ["balaustrada", .8], ["lamas", .7]],
    True: [["seto", 4.0], ["ciega", 2.4], ["tela", 1.2], ["lamas", 1.5], ["reja", 1.0], ["calado", .5], ["brezo", .8]],
}


def inventa(r, W, Z, ancha):
    """Los tramos de un frente de W metros, como los de aqui."""
    tela = r.uno(["#2f6f52", "#234a39", "#3b7a5a", "#2b5e4a", "#47604f", "#dfe0dc", "#64823f"])
    tipo = r.segun(TIPOS[ancha])
    acab = r.segun(Z["acabado"]) if tipo not in ("seto", "ciega", "brezo") else "liso"
    col = r.uno(PIEDRAS[acab]) if acab in PIEDRAS else r.segun(Z["tapia"])
    pil = col if r() < .55 or acab == "liso" else r.segun(Z["tapia"])
    hierro = r.segun(Z["reja"])
    puerta = hierro if r() < .6 else r.segun(Z["puerta"])
    enc = {"calado": "celosia", "tela": "reja_malla", "ciega": "nada", "reja": "reja", "seto": "nada", "balaustrada": "balaustrada", "lamas": "lamas", "brezo": "canizo"}[tipo]
    alto = round(r(1.8, 2.1), 2)
    base = {"ciega": alto, "seto": r(.7, 1.15), "calado": r(.45, .75), "balaustrada": r(.4, .6)}.get(tipo) or r(.75, 1.15)
    base = round(base, 2)
    remate, wp = r.segun(Z["remate"]), round(r(.30, .42), 2)
    if tipo in ("seto", "ciega", "brezo") and r() < .75:                  # encalada, con el canto redondo
        remate = "redondo"
    b = {"alto": base, "color": col, "acabado": acab}
    if acab in MATERIALES:
        b["material"] = r.segun(MATERIALES[acab])

    def muro(w):
        q = {"ancho": w, "que": "muro", "alto": alto, "base": b, "remate": remate if remate == "redondo" else None, "tipo": tipo}
        if enc == "reja_malla":
            q["encima"] = {"que": "reja", "alto": round(alto - base - .12, 2), "color": hierro, "detras": "malla", "color_detras": tela}
        elif enc in ("celosia", "balaustrada"):
            h = .4 if enc == "celosia" else .62
            q["encima"] = {"que": enc, "alto": h, "color": calado, "luego": {"que": "reja", "alto": round(max(.3, alto - base - h - .15), 2), "color": hierro}}
        elif enc != "nada":
            q["encima"] = {"que": enc, "alto": round(alto - base - .12, 2), "color": hierro if enc == "reja" else "#383c41" if enc == "lamas" and r() < .75 else r.uno(["#7b5a3c", "#8d7350", "#6f5a41"])}
        return q
    calado = r.uno(["#f1efe9", "#f1efe9", "#e9e4d9", "#ebe0c8"])
    tela_, _ = r.uno(["#2f6f52", "#234a39", "#3b7a5a", "#2b5e4a"]), r.uno(["#f1efe9", "#f1efe9", "#e9e4d9", "#ebe0c8"])
    pilar = {"ancho": wp, "que": "pilar", "alto": round(alto + .06, 2), "color": pil, "base": {"alto": round(alto + .06, 2), "color": pil, **({"acabado": acab, **({"material": b["material"]} if b.get("material") else {})} if pil == col and acab not in ("laja",) else {"acabado": "liso"})}, "remate": remate}
    pu = {"ancho": round(r(.9, 1.05), 2), "que": "puerta", "alto": round(alto - r(0, .12), 2), "color": puerta, "estilo": r.uno(["barrotes", "barrotes", "chapa_barrotes", "chapa", "lamas"]) if tipo != "lamas" else "lamas"}
    co = {"ancho": round(r(2.6, 3.1), 2), "que": "cochera", "alto": round(alto - r(0, .15), 2), "color": puerta, "estilo": r.uno(["chapa_barrotes", "chapa_barrotes", "chapa_barrotes", "chapa", "barrotes", "lamas"]) if tipo != "lamas" else "lamas", "chapa": round(r(.35, .6), 2)}
    if co["estilo"] in ("chapa_barrotes", "barrotes"):
        co["hojas"] = 3 if r() < .55 else 2
        co["arco"] = r() < .6
    if pu["estilo"] == "chapa_barrotes":
        pu["chapa"], pu["arco"] = round(r(.35, .65), 2), r() < .2
    if tipo == "tela":
        co["forro"] = tela if r() < .6 else None
    if W < 1.2:
        return [{**muro(W)}]
    s, queda = [dict(pilar)], W - 2 * wp
    piezas = []
    cabe = queda - pu["ancho"] - 2 * wp
    if queda > 2.2:
        piezas = [pu]
        if cabe > co["ancho"] + .3 and r() < (.42 if not ancha else .85):
            piezas = [pu, co] if r() < .5 else [co, pu]
    resto = queda - sum(p["ancho"] for p in piezas) - wp * max(0, len(piezas))
    if resto < 0:
        piezas, resto = [], queda
    izq = resto * (r(.15, .85) if piezas else 1.)
    if izq < .5:
        izq = 0.
    if resto - izq < .5:
        izq = resto

    def panos(w):
        """Un pano largo se parte con pilares cada tres metros."""
        n = max(1, int(round(w / r(2.6, 3.4))))
        v = (w - (n - 1) * wp) / n
        o = []
        for k in range(n):
            o += ([dict(pilar)] if k else []) + [muro(v)]
        return o
    if izq > 0:
        s += panos(izq) + [dict(pilar)]
        queda_p = len(piezas)
    for k, p in enumerate(piezas):
        s += [p, dict(pilar)]
    if resto - izq > .02:
        s += panos(resto - izq)
        s += [dict(pilar)]
    t = sum(q["ancho"] for q in s)
    lib = [q for q in s if q["que"] == "muro"]
    if lib:                                                              # que sumen el largo exacto
        for q in lib:
            q["ancho"] += (W - t) / len(lib)
        if min(q["ancho"] for q in lib) < .15:
            return [{**muro(W)}]
    else:
        for q in s:
            q["ancho"] *= W / t
    for q in s:
        q["ancho"] = round(q["ancho"], 3)
    return s


def verdor(r, W, tramos, Z, ancha):
    """Setos detras de la reja o encima del murete, buganvillas que cuelgan, naranjos que asoman."""
    s, x = [], 0.
    muros = []
    for q in tramos:
        if q["que"] == "muro":
            muros.append((x, q["ancho"], q))
        x += q["ancho"]
    k, tipo = r(), next((q.get("tipo") for q in tramos if q.get("tipo")), "")
    if tipo == "seto" or k < Z["seto"] * .5 and tipo not in ("ciega", "lamas", "brezo"):
        que, h, t = r.uno(["seto_cipres", "seto_cipres", "seto_hoja", "hiedra"] if tipo == "seto" else ["seto_cipres", "seto_hoja", "hiedra"]), r(2.0, 2.9), r()
        for a, w, q in muros:
            if w > .8:
                s.append({"que": que, "x": round(a + .05, 2), "ancho": round(w - .1, 2), "dentro": .62 if que != "hiedra" else .56, "alto": round(h, 2), "tono": round(t, 2)})
    elif k > 1 - Z["buganvilla"] and muros:
        a, w, q = max(muros, key=lambda m: m[1])
        n = max(1., min(w, r(1.5, 4.)))
        s.append({"que": r.segun([["buganvilla", 3], ["buganvilla_poca", 5]]), "x": round(a + r() * (w - n), 2), "ancho": round(n, 2), "dentro": .25, "alto": round(r(1.1, 2.), 2), "z0": q["alto"] - .1, "tono": round(r(.05, .5) if r() < .75 else r(.7, .95), 2)})
    if r() < Z["naranjo"] * (1.6 if ancha else 1):
        for _ in range(1 + int(r() < .35)):
            s.append({"que": r.uno(["naranjo", "naranjo", "limonero", "olivo", "cica", "pimentero" if ancha else "naranjo"]), "x": round(r(.5, max(.6, W - 2.2)), 2), "ancho": round(r(1.8, 2.8), 2), "dentro": round(r(1.4, 2.3), 2), "alto": round(r(2.3, 3.4), 2), "tono": round(r() * .62, 2)})
    if ancha and r() < .16:
        s.append({"que": r.uno(["datilera", "canaria", "datilera"]), "x": round(r(1., max(1.1, W - 4.)), 2), "ancho": round(r(4.5, 6.5), 1), "dentro": round(r(2.2, 3.4), 2), "alto": round(r(5., 9.5), 1), "tono": round(r(), 2)})
    return s


FLOR = {"fucsia": .25, "rosa": .45, "blanca": .45, "morada": .73, "roja": .97, "naranja": .97}                # el tono de cada flor en el modelo (verde)


def planta_vista(v):
    """Una planta de una ficha (x, ancho, z0 y z1 medidos en la foto, desde la acera) con las medidas del modelo: la buganvilla y la hiedra cuelgan por debajo de su pie."""
    que, z0, z1, w = v["que"], float(v.get("z0") or 0), float(v.get("z1") or 2.4), float(v.get("ancho") or 1.5)
    if v.get("visto") in ("yuca", "platanera", "pindo", "cardon", "cheflera", "excelsa", "morera"):
        que = v["visto"]
    if que == "cipres" and w > .5 * max(1., z1):                          # un cipres viejo y abierto no es una columna: es un pino oscuro de copa ancha
        que = "pino_borde"
    q = {"que": que, "x": round(float(v.get("x") or 0), 2), "ancho": round(w, 2), "dentro": round(float(v.get("dentro") or .5), 2), "alto": round(max(.6, z1), 2)}
    if que == "buganvilla":
        h, fl = max(.8, z1 - z0), v.get("flores")
        fl = .5 if fl is None else float(fl)
        q.update(que="buganvilla_seca" if v.get("seca") else "buganvilla" if fl >= .3 else "buganvilla_poca", alto=round(h * .64, 2), z0=round(z0 + .38 * h, 2), dentro=.2, tono=FLOR.get(str(v.get("flor", "")).lower(), .4))
    elif que == "hiedra":
        h = max(.6, z1 - z0)
        if v.get("follaje"):                                             # de las tres que hay, la que mas se parece a la vista
            m = [int(v["follaje"][i:i + 2], 16) for i in (1, 3, 5)]
            q["que"] = min((("hiedra", (91, 109, 62)), ("hiedra_parda", (95, 85, 56)), ("hiedra_clara", (154, 160, 74))), key=lambda k: sum((a - b) ** 2 for a, b in zip(m, k[1])))[0]
        q.update(alto=round(h * .72, 2), z0=round(z0 + .24 * h, 2), dentro=.2, colgada=True)
    elif que == "yuca":                                                  # el pie queda detras del murete
        q.update(alto=round(max(1., z1 - z0), 2), desde=round(max(0., z0 - .15), 2), dentro=round(max(.75, q["dentro"]), 2))
    elif "seto" in que:
        q["dentro"] = round(max(.55, min(1.2, q["dentro"])), 2)
    elif que in ("naranjo", "limonero"):
        q["tono"] = round(min(1., float(v.get("fruta") or 0) * 1.6), 2)
    if que in ("cipres", "arbusto", "adelfa", "hibisco", "palmito", "platanera", "cardon", "arbusto_bola"):      # tupidas desde el suelo: detras de la tapia enteras, sin asomar por su cara
        q["dentro"] = round(max(q["dentro"], min(1.6, w / 2) + .16), 2)
    if v.get("medida") and v.get("sitio"):                               # con dos miradas y el laser: va en su punto exacto
        q["sitio"] = v["sitio"]
    return q


def medidos(p, ficha, casas, paso):
    """Los frentes que se han medido en las fotos, en su propia linea y con sus anchos; lo que falte o sobre lo ponen los muros. Los supuestos (callejones), solo donde no hay casa ni calzada."""
    s = []
    for d in ficha.get("frentes") or []:
        ln = LineString(d["linea"])
        g = ln.difference(casas).difference(paso) if d.get("supuesto") else ln
        for q in getattr(g, "geoms", [g]):
            if q.is_empty or q.length < (.5 if d.get("supuesto") else .2):
                continue
            k = [tuple(np.round(q.coords[0], 2)), tuple(np.round(q.coords[-1], 2))]
            W = math.hypot(k[1][0] - k[0][0], k[1][1] - k[0][1])
            tr = [dict(x) for x in d["tramos"]]
            libres = [x for x in tr if x["que"] == "muro"] or tr
            falta, tot = W - sum(x["ancho"] for x in tr), sum(x["ancho"] for x in libres)
            for x in libres:
                x["ancho"] = round(max(.02, x["ancho"] + falta * x["ancho"] / max(.01, tot)), 3)
            s.append({"finca": p["id"], "linea": k, "tramos": tr, "visto": True, "verde": [planta_vista(v) for v in d.get("verde") or []], **({"cosas": d["cosas"]} if d.get("cosas") else {})})
    return s


# ---------------------------------------------------------------- de las parcelas a los frentes
def une(lados):
    """Lados seguidos y casi en linea recta, en uno."""
    s = []
    for p, q in lados:
        if s and math.hypot(s[-1][-1][0] - p[0], s[-1][-1][1] - p[1]) < .02:
            a, b = s[-1][-2], s[-1][-1]
            g = math.atan2(q[1] - p[1], q[0] - p[0]) - math.atan2(b[1] - a[1], b[0] - a[0])
            if abs((g + math.pi) % (2 * math.pi) - math.pi) < .12:
                s[-1][-1] = q
                continue
        s.append([p, q])
    return s


dobles = []


def doble(q, lineas):
    """Un lado que va paralelo a un frente ya medido, a menos de 2,6 m y enfrente de el. Una esquina de verdad gira."""
    a, b, m = np.array(q.coords[0]), np.array(q.coords[-1]), q.interpolate(.5, normalized=True)
    u = (b - a) / max(1e-6, np.hypot(*(b - a)))
    for l in lineas:
        c, d = np.array(l.coords[0]), np.array(l.coords[-1])
        w = float(np.hypot(*(d - c)))
        v = (d - c) / max(w, 1e-6)
        if l.distance(m) < 2.6 and abs(float(u @ v)) > .9 and -.5 < float((np.array(m.coords[0]) - c) @ v) < w + .5:
            return True
    return False


def recorta(g, zona_):
    """Lo que cae en un cuadro. El recorte rapido no admite un aro que se queda en dos puntos; entonces, el lento."""
    try:
        return shapely.make_valid(shapely.clip_by_rect(g, *zona_.bounds))
    except shapely.errors.GEOSException:
        return shapely.make_valid(g).buffer(0).intersection(zona_)


def tesela(t, F, Z):
    P = lee("parcelas", t) or lee("parcelas", t, os.path.join(AQUI, "prov")) or []
    if not P:
        return None
    cerca = [(t[0] + i, t[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    zona_ = shapely.box(t[0] * L - 40, t[1] * L - 40, t[0] * L + L + 40, t[1] * L + L + 40)      # con cuarenta metros alrededor basta: los contornos traen miles de puntos
    calzada = recorta(unary_union([pol(q["poligono"]) for k in cerca for q in lee("calzadas", k) or []] or [Polygon()]).simplify(.03), zona_)
    calle = unary_union([calzada] + [pol(q["poligono"]) for k in cerca for q in lee("aceras", k) or []]).simplify(.03)
    calle = recorta(calle, zona_).buffer(.35, quad_segs=2)
    paso = calzada.buffer(.25, quad_segs=2)                                           # ninguna tapia cruza la calzada
    E, S, de_molde = {}, supuestas(t), 0
    for k in cerca:
        for e in lee("edificios", k) or []:
            E.setdefault(e["id"][:14], []).append((e, unary_union([pol(p["poligono"]) for p in e["partes"]] or [Polygon()])))
    casas = unary_union([g for l in E.values() for _, g in l] or [Polygon()])
    shapely.prepare(calle)
    fre, vec, dadas_, casas3 = [], [], [], casas.buffer(.3, quad_segs=2)
    for p in P:
        g = shapely.orient_polygons(pol(p["poligono"]))
        mias = E.get(p["id"][:14], [])
        ficha = F.get(p["id"]) or F.get(p["id"][:14]) or {}
        if g.is_empty or g.geom_type != "Polygon":
            continue
        if not mias or g.area > 6000:                                     # un solar o una finca grande: solo lo que se haya medido, y nada mas alrededor
            if ficha.get("frentes"):
                fre += medidos(p, ficha, casas3, paso)
                dadas_ += [LineString(d["linea"]) for d in ficha["frentes"]]
            continue
        r = Azar(p["id"])
        c = np.array(g.exterior.coords)
        lados = []
        for a, b in zip(c[:-1], c[1:]):
            W = math.hypot(*(b - a))
            if W < .3:
                m = [(a + b) / 2]
            else:
                m = [a + (b - a) * k for k in (.2, .5, .8)]
            n = np.array([b[1] - a[1], a[0] - b[0]]) / (W or 1.)          # hacia fuera: el anillo va al contrario del reloj
            fuera = sum(calle.contains(Point(q + n * .9)) for q in m) >= (2 if len(m) > 1 else 1)
            # visto desde la calle, de izquierda a derecha, es el mismo sentido del anillo
            lados.append((fuera, tuple(a.round(2)), tuple(b.round(2))))
        if any(q[0] for q in lados) and not all(q[0] for q in lados):      # empezar donde acaba la calle, para no partir un frente
            while lados[0][0] or not lados[-1][0]:
                lados = lados[1:] + lados[:1]
                if not lados[-1][0] and any(q[0] for q in lados) and not lados[0][0]:
                    break
        casa = unary_union([q[1] for q in mias]).buffer(.45, quad_segs=2)
        n, sup, usadas = 0, S.get(p["id"]) or S.get(p["id"][:14]) if not ficha.get("frentes") else None, set()
        ya = medidos(p, ficha, casas3, paso) if ficha.get("frentes") else []
        fre += ya if p.get("trozo", 1) == 1 else []                      # una finca partida en trozos lleva sus tapias medidas una vez
        tapado = unary_union([LineString(d["linea"]) for d in ficha.get("frentes") or []]).buffer(1.3) if ya else None
        if ya and any(d.get("corrida") for d in ficha["frentes"]):       # la tapia de verdad no va por la raya del Catastro: enfrente de ella, esa raya no lleva nada
            aro = g.exterior
            tapado = unary_union([tapado] + [unary_union([q, *[aro.interpolate(aro.project(Point(q.coords[0]))), aro.interpolate(aro.project(q.interpolate(.5, normalized=True))), aro.interpolate(aro.project(Point(q.coords[-1])))]]).convex_hull.buffer(1.3)
                                             for q in [LineString(d["linea"]) for d in ficha["frentes"] if d.get("corrida")]])
        dadas_ += [LineString(d["linea"]) for d in ficha.get("frentes") or []] if ya else []
        como = next((x for f_ in ya for x in f_["tramos"] if x["que"] == "muro" and x["ancho"] > .8), None)
        de_calle, lineas = une([(a, b) for f, a, b in lados if f]), [LineString(d["linea"]) for d in ficha.get("frentes") or []] if ya else []
        trozos = {}
        if sup:                                                          # los lados, enteros, antes de vestir ninguno
            for a, b in de_calle:
                for q in getattr(LineString([a, b]).difference(casa).difference(paso), "geoms", None) or [LineString([a, b]).difference(casa).difference(paso)]:
                    if not q.is_empty and q.length >= .5:
                        trozos[len(trozos)] = (tuple(np.round(q.coords[0], 2)), tuple(np.round(q.coords[-1], 2)))
            toca = reparte(sup, [trozos[k_] for k_ in range(len(trozos))])
            toca = {trozos[j_]: toca.get(j_) for j_ in trozos}
        for a, b in de_calle:
            ln = LineString([a, b]).difference(casa).difference(paso)                      # donde la casa llega a la calle no hay tapia
            if ya:                                                       # lo que no se ha medido de esa finca: la misma tapia, seguida
                ln = ln.difference(tapado)
                for q in getattr(ln, "geoms", [ln]):
                    if not q.is_empty and q.length > 1. and como:
                        if doble(q, lineas):                             # el Catastro trae dos lados paralelos hacia la misma calle, y uno ya esta medido
                            dobles.append((p["id"][:7], round(q.length, 1)))
                            continue
                        fre.append({"finca": p["id"], "linea": [tuple(np.round(q.coords[0], 2)), tuple(np.round(q.coords[-1], 2))], "tramos": [{**como, "ancho": round(q.length, 3)}], "visto": True, "verde": []})
                continue
            for q in getattr(ln, "geoms", [ln]):
                if q.is_empty or q.length < .5:
                    continue
                k = [tuple(np.round(v, 2)) for v in q.coords]
                k = [k[0], k[-1]]
                W = math.hypot(k[1][0] - k[0][0], k[1][1] - k[0][1])
                pr = prestada(sup, k[0], k[1], usadas, toca.get(tuple(k), -1)) if sup else None
                if pr:
                    v_ = [planta_vista(q_) for q_ in pr[2]]
                    if not v_ and Azar(p["id"] + "verde%d" % n)() < .45:
                        v_ = verdor(Azar(p["id"] + "v%d" % n), W, pr[0], Z, g.area > 330)
                    fre.append({"finca": p["id"], "linea": k, "tramos": pr[0], "visto": False, "de": sup.get("modelo"), "verde": v_, **({"cosas": pr[1]} if pr[1] else {})})
                    n += 1
                    continue
                tr = inventa(Azar(p["id"] + str(n)), W, Z, g.area > 330)
                f_ = {"finca": p["id"], "linea": k, "tramos": tr, "visto": False, "verde": verdor(Azar(p["id"] + "v%d" % n), W, tr, Z, g.area > 330)}
                fre.append(f_)
                n += 1
        vec += [LineString([a, b]) for f, a, b in lados if not f and math.hypot(a[0] - b[0], a[1] - b[1]) > .3]
    # entre vecinos: cada linde una vez, y solo donde no hay casa
    v = unary_union(vec) if vec else MultiLineString()
    v = shapely.set_precision(v, .05).difference(casas.buffer(.25)).difference(paso) if not v.is_empty else v
    if dadas_ and not v.is_empty:                                        # donde hay una tapia medida, no va ademas el linde
        v = v.difference(unary_union(dadas_).buffer(.8, cap_style="flat"))
    ve = []
    obra = [(LineString(f_["linea"]), next((x["base"] for x in f_["tramos"] if x["que"] == "muro" and x.get("base")), None)) for f_ in fre]
    obra = [(a, b) for a, b in obra if b and b.get("color")]
    arbol = shapely.STRtree([a for a, _ in obra]) if obra else None

    def junto(q):                                                         # (color, alto) de la tapia con la que hace esquina
        if arbol is None:
            return None
        k = [(obra[i][0].distance(p_), i) for p_ in (Point(q.coords[0]), Point(q.coords[-1])) for i in arbol.query(p_.buffer(2.5))]
        return (lambda b: (b["color"], float(b.get("alto") or 2)))(obra[min(k)[1]][1]) if k and min(k)[0] < 2.5 else None
    PP, PI = [pol(p["poligono"]) for p in P], [p["id"] for p in P]
    fincas = shapely.STRtree(PP)

    def medianera(q):
        """Lo que dice una ficha de la tapia que la separa de su vecina."""
        ids = [PI[i] for i in fincas.query(q.interpolate(.5, normalized=True).buffer(.4), predicate="intersects")]
        for a in ids:
            for m in (F.get(a) or {}).get("medianeras") or []:
                if any(str(m.get("con") or "") and b.startswith(str(m["con"])) for b in ids if b != a):
                    return m
        return None
    # las lineas se cortan donde cambia la finca de al lado, para que cada medianera sea la suya
    for q in shapely.get_parts(linemerge(v) if v.geom_type == "MultiLineString" else v):
        q = q.simplify(.08)
        if q.length > .8:
            r = Azar("%.0f %.0f" % (q.coords[0][0], q.coords[0][1]))
            de = junto(q)
            md = medianera(q)
            if md:
                ve.append({"linea": [[round(x, 2), round(y, 2)] for x, y in q.coords], "alto": round(float(md.get("alto") or 1.8), 2), "color": md.get("color") or "#efe9dc", "visto": True})
                continue
            ve.append({"linea": [[round(x, 2), round(y, 2)] for x, y in q.coords], "alto": round(de[1] if de and de[1] < 1.4 else r(1.5, 1.95), 2), "color": de[0] if de else r.segun([k for k in Z["tapia"] if k[0] != "#dba88f"])})
    return {"frentes": fre, "vecinos": ve}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    Z, F = dict(ZONA), fichas()
    f = os.path.join(DATOS, "zona.json")
    if os.path.isfile(f):                                                # los colores medidos por quien mira las fotos, con su proporcion
        with open(f, encoding="utf-8") as h:
            z = json.load(h)
        for mio, suyo in (("tapia", "paredes"), ("reja", "rejas"), ("puerta", "puertas_calle")):
            l = [[q["color"], q["parte"]] for q in z.get(suyo) or [] if q.get("color")]
            if l:
                Z[mio] = l
        m = z.get("frentes") or {}                                        # lo contado casa por casa en las calles ya miradas; mitad y mitad con lo de antes, que son otras calles
        for k in ("tapia", "acabado", "reja", "puerta", "remate"):
            if m.get(k):
                a, b = sum(q[1] for q in Z[k]), sum(q[1] for q in m[k])
                Z[k] = [[q[0], q[1] / a] for q in Z[k]] + [[q[0], q[1] / b] for q in m[k]]
        if m.get("encima"):
            nom = {"reja": "reja", "celosia": "calado", "reja_malla": "tela", "lamas": "lamas", "nada": "ciega", "balaustrada": "balaustrada"}
            b, a = sum(q[1] for q in m["encima"]), sum(q[1] for q in TIPOS[False])
            TIPOS[False] = [[q[0], q[1] / a] for q in TIPOS[False]] + [[nom[q[0]], q[1] / b] for q in m["encima"] if q[0] in nom]
        claro = lambda h: min(int(h[i:i + 2], 16) for i in (1, 3, 5)) > 172      # una tapia lisa que no se ha visto va en blanco o crema; los colores de piedra son para la piedra
        Z["tapia"] = [q for q in Z["tapia"] if claro(q[0])]
        for k in ("seto", "buganvilla", "naranjo"):
            if m.get(k) is not None:
                Z[k] = (Z[k] + float(m[k])) / 2
    hay = set()
    for d in (os.path.join(DATOS, "parcelas"), os.path.join(AQUI, "prov", "parcelas")):
        if os.path.isdir(d):
            hay |= {tuple(map(int, n[:-5].split("_"))) for n in os.listdir(d) if n.endswith(".json")}
    pide = [tuple(map(int, a.split("_"))) for a in sys.argv[1:]] or sorted(hay)
    os.makedirs(SALE, exist_ok=True)
    tot = [0, 0, 0]
    for t in pide:
        o = tesela(t, F, Z)
        if o is None:
            continue
        s = json.dumps(o, ensure_ascii=False, separators=(",", ":"))
        p = os.path.join(SALE, "%d_%d.json" % t)
        if not os.path.isfile(p) or open(p, encoding="utf-8").read() != s:
            with open(p + ".nuevo", "w", encoding="utf-8") as h:
                h.write(s)
            os.replace(p + ".nuevo", p)
            tot[2] += 1
        tot[0] += len(o["frentes"])
        tot[1] += len(o["vecinos"])
    print("frentes: %d, lindes: %d, teselas cambiadas: %d de %d, fichas: %d" % (*tot, len(pide), len(F)))
    if dobles:
        print("tapias dobles quitadas:", len(dobles), dobles[:40])


if __name__ == "__main__":
    main()
