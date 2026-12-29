# -*- coding: utf-8 -*-
"""De las fichas de quien mira (miradas/fichas) a las que lee el juego (datos/fichas), con los colores ya en numeros,
las lineas en metros del mapa y lo que se ve detras de la tapia puesto en su sitio de verdad (se quita la perspectiva).

Lleva los campos que pide «Mundo» (color_pared, zocalo, tejado, delante, huecos de 0 a 1…) y ademas `frentes`, `verde` y `cosas` en metros.

Uso: compila.py            todas
     compila.py REF ...
"""
import copy
import json
import math
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alzado as A
import numpy as np
import red
from ficha import FICHAS, VERDES, base, valida
from paleta import FLORES, hexa

DESTINO = _RAIZ + "/datos/fichas"
# Los nombres que entiende el juego (mundo/haz_teselas.py y mundo/plantas/especies.json). Lo visto se guarda al lado, sin traducir.
ACABA = {"cal": "rugoso", "piedra_irregular": "mamposteria", "lajas": "laja", "mosaico": "azulejo", "aplacado": "losa", "hormigon": "liso"}
ESTILO = {"mixta": "chapa_barrotes", "malla": "barrotes", "madera": "lamas", "cristal": "chapa"}
ENCIMA = {"brezo": "canizo", "chapa": "lamas", "muro_calado": "celosia", "lona": "malla"}
REMATE = {"plano": "losa", "tejadillo": "teja"}
ESPECIE = {"seto": "seto_cipres", "enredadera": "hiedra", "jazmin": "hiedra", "parra": "hiedra", "hibisco": "adelfa", "platanera": "cica", "yuca": "cica", "palmito": "cica", "cactus": "cica",
           "araucaria": "pino", "arbusto": "seto_hoja", "arbol": "pimentero", "macetas": "matojo", "pindo": "datilera", "excelsa": "datilera", "cardon": "cipres", "cheflera": "ficus"}
ARBOL = {"naranjo": "agrio", "limonero": "agrio", "olivo": "olivo", "arbol": "arbol", "yuca": "yuca", "washingtonia": "palmera", "canaria": "palmera", "pino": "pino", "araucaria": "pino",
         "cipres": "cipres", "ficus": "arbol", "pimentero": "arbol", "platanera": "platanera", "palmito": "palmera",
         "pindo": "palmera", "excelsa": "palmera", "cardon": "cactus", "cheflera": "arbol"}          # con tronco: van uno a uno; la familia, para reconocer el mismo visto dos veces
FRUTA = {"naranjo": .04, "limonero": .3}                  # lo corriente aqui en marzo: naranjos casi sin fruta, limoneros con unos cuantos
PLANTA = {"buganvilla": "buganvilla", "washingtonia": "palmera", "canaria": "palmera", "palmito": "palmera", "cipres": "cipres", "seto": "seto", "olivo": "olivo"}


def cambia_de_golpe(d):
    """El nuevo encima del viejo. Si en ese instante lo esta leyendo el que monta el mundo, Windows no deja: se espera un poco y se repite."""
    for i in range(20):
        try:
            return os.replace(d + ".nuevo", d)
        except PermissionError:
            time.sleep(.25)
    os.replace(d + ".nuevo", d)


def colores(o):
    """Cambia los nombres de la paleta por su #rrggbb en todo el objeto."""
    if isinstance(o, dict):
        for k, v in list(o.items()):
            if k in ("color", "color2", "forro", "albardilla", "tejadillo", "remate", "petos", "carpinteria", "persiana", "reja", "rayas", "franja", "follaje", "color_chapa", "canto", "canto_bajo", "pared", "toldo", "toldo_rayas", "balcon", "hastial", "peto", "limatesa") and isinstance(v, str) and k != "remate":
                o[k] = hexa(v)
            elif k == "remate" and isinstance(v, str) and v not in ("plano", "piramide", "bola", "tejadillo", "pina", "redondo"):
                o[k] = hexa(v)
            elif k == "flor" and isinstance(v, str):
                o["color_flor"] = FLORES[v]
            else:
                colores(v)
        if "flor" in o and "color_flor" not in o:
            o["color_flor"] = FLORES[o["flor"]]
    elif isinstance(o, list):
        for v in o:
            colores(v)
    return o


class Camaras:
    """Desde donde se vio cada metro de un frente: hace falta para poner en su sitio lo que esta detras de la tapia."""

    def __init__(self, fr, vista=None):
        self.p, self.q = fr["linea"]
        L = math.dist(self.p, self.q)
        self.u = ((self.q[0] - self.p[0]) / L, (self.q[1] - self.p[1]) / L)
        self.n = (self.u[1], -self.u[0])
        self.vista = vista
        if vista is None:
            cand, _, u, _ = A.candidatas(self.p, self.q)
            S = np.arange(-1.0, L + 1.0, .05)
            self.vista = A.desde_donde(cand, S, A.reparte(cand, S), self.p, u) if cand else []

    def sitio(self, x, z, fondo, en=None):
        """(x, z) leidos en la regla de la tapia, de algo que esta `fondo` metros por detras -> x a lo largo, z de verdad, factor de tamano.
        `en`: por que metro del frente se decide desde que mirada se vio (el centro de la cosa, para que sus dos lados salgan de la misma)."""
        if fondo <= .05 or not self.vista:
            return x, z, 1.0
        e = x if en is None else en
        de, a, D, xc, *hc = min(self.vista, key=lambda v: max(v[0] - e, e - v[1], 0))
        hc = hc[0] if hc else A.ALTO_CAMARA
        k = (D + fondo) / D
        return xc + (x - xc) * k, hc + (z - hc) * k, k

    def mapa(self, x, fondo=0.0):
        return [round(self.p[0] + self.u[0] * x - self.n[0] * fondo, 2), round(self.p[1] + self.u[1] * x - self.n[1] * fondo, 2)]


def tramo(t):
    """Un tramo con los nombres del juego: base siempre completa, lo de encima en capas (`luego`) con su alto, y el estilo de la hoja."""
    t = dict(t)
    if t["que"] == "casa":                                  # la pared de la casa ya la levanta el edificio: ahi no va tapia
        return dict(t, que="hueco", casa=True)
    if t["que"] in ("pilar", "muro", "seto"):
        ba = dict(t.get("base") or {"alto": t["alto"], "color": t.get("color"), "acabado": t.get("acabado") or "liso"})
        ba.setdefault("color", t.get("color"))
        ba["visto"] = ba.get("acabado") or t.get("acabado") or "liso"
        ba["acabado"] = ACABA.get(ba["visto"], ba["visto"])
        en = t.pop("encima", None)
        en = [dict(e) for e in (en if isinstance(en, list) else [en])] if en else []
        libre = t["alto"] - ba["alto"]
        sin = [e for e in en if not e.get("alto")]
        for e in sin:
            e["alto"] = max(.1, (libre - sum(q.get("alto") or 0 for q in en if q not in sin)) / len(sin))
        capa = None
        for e in reversed(en):
            e["alto"] = round(e["alto"], 2)
            e["visto"], e["que"] = e["que"], ENCIMA.get(e["que"], e["que"])
            if e.get("forro"):
                e["detras"], e["color_detras"] = "malla", e["forro"]
            if capa:
                e["luego"] = capa
            capa = e
        if capa:
            t["encima"] = capa
        if t["que"] == "seto":
            ba["alto"] = min(ba["alto"], .25)
        if t.get("material") and not ba.get("material"):
            ba["material"] = t["material"]
        if capa and t.get("albardilla"):                    # el remate claro va encima de la obra, no encima de la reja
            ba["albardilla"] = t.pop("albardilla")
        t["base"] = ba
    if t.get("hoja"):
        t["estilo"] = ESTILO.get(t["hoja"], t["hoja"])
        if t["hoja"] == "chapa" and t.get("forro"):
            t["estilo"] = "chapa_barrotes"
    if t["que"] == "pilar":
        t["remate"] = REMATE.get(t.get("remate") or "plano", t.get("remate"))
    return t


def encaja(tr, L):
    """De la regla de la vista a la linea de la parcela. Las puertas y los pilares guardan su ancho; lo que sobra o falta se lo reparten los muros."""
    anchos = [t["a"] - t["de"] for t in tr]
    falta, muros = L - (tr[-1]["a"] - tr[0]["de"]), sum(w for w, t in zip(anchos, tr) if t["que"] in ("muro", "seto", "hueco"))
    if muros > 0 and abs(falta) < .45 * muros:
        nuevos = [w * (1 + falta / muros) if t["que"] in ("muro", "seto", "hueco") else w for w, t in zip(anchos, tr)]
    else:
        nuevos = [w * L / (tr[-1]["a"] - tr[0]["de"]) for w in anchos]
    viejo, nuevo = [tr[0]["de"]] + [t["a"] for t in tr], [0.0]
    for w in nuevos:
        nuevo.append(nuevo[-1] + w)

    def pon(x):
        if x <= viejo[0]:
            return round(x - viejo[0], 2)
        if x >= viejo[-1]:
            return round(nuevo[-1] + x - viejo[-1], 2)
        return round(float(np.interp(x, viejo, nuevo)), 2)
    return pon


_edif = {}


def edificio(ref):
    """Los cuerpos con techo de una finca (Catastro)."""
    from shapely.geometry import Polygon
    if not _edif:
        d = os.path.join(os.path.dirname(DESTINO), "edificios")
        for n in os.listdir(d):
            for e in json.load(open(os.path.join(d, n), encoding="utf-8")):
                _edif.setdefault(e["id"][:14], []).extend(Polygon(q["poligono"][0]).buffer(0) for q in e["partes"] if q.get("plantas", 1))
        _edif[""] = []
    return _edif.get(ref) or []


def al_tejado(ref, m, borde=.45):
    """Lo que va sobre el tejado (chimenea, antena, plato) se lee en la foto con la distancia a ojo y cae fuera de la casa: se lleva al punto del tejado mas cercano."""
    from shapely.geometry import Point
    from shapely.ops import nearest_points, unary_union
    g = unary_union(edificio(ref))
    if g.is_empty:
        return m
    d = g.buffer(-borde)
    d = g if d.is_empty else d
    if d.contains(Point(m)):
        return m
    q = nearest_points(d, Point(m))[0]
    return [round(q.x, 2), round(q.y, 2)]


# Lo mas grande que se ve en el barrio (ancho, alto). Si al quitar la perspectiva sale mayor, es que la medida ya venia en metros de verdad.
CABE = {"puerta": (1.35, 2.45), "ventana": (2.7, 1.9), "balcon": (3.2, 2.4), "porton": (3.6, 2.6)}


def casa_en(ref, linea):
    """Que trozos de una linea de la finca son pared de la casa: [(de, a), ...] en metros."""
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    g = edificio(ref)
    if not g:
        return []
    l = LineString(linea)
    r = l.intersection(unary_union(g).buffer(.7))
    s = []
    for q in getattr(r, "geoms", [r]):
        if q.length > 1.5:
            a, b = sorted((l.project(__import__("shapely").Point(q.coords[0])), l.project(__import__("shapely").Point(q.coords[-1]))))
            s.append((a, b))
    return sorted(s)


def planta(w, x0, x1, z0, z1, fo, m):
    """Una planta con los nombres del juego."""
    if w["que"] in FRUTA:
        w = dict({"fruta": FRUTA[w["que"]]}, **w)
    if not w.get("follaje") and w["que"] in VERDES:
        w = dict(w, follaje=VERDES[w["que"]])
    return dict(w, que=ESPECIE.get(w["que"], w["que"]), visto=w["que"], x=round(x0, 2), ancho=round(x1 - x0, 2), z0=round(max(0, z0), 2), z1=round(z1, 2), fondo=fo, dentro=max(.2, fo), sitio=m)


def supuesto(ref, g, muro, delante, lado=None):
    """Un lado que no se ha mirado (un callejon, la otra cara de una esquina): la misma tapia que en el frente hasta la casa, nada donde ya esta la
    pared de la casa, y tapia ciega blanca en el patio de atras. `delante`: que punta de la linea toca el frente visto (0 o 1).
    Sale un frente por cada trozo de tapia, con su linea: quien construye corta la linea por la casa y busca su trozo por el centro."""
    (x0, y0), (x1, y1) = g["linea"]
    L = math.dist(*g["linea"])
    casas = casa_en(ref, g["linea"])
    r, x = [], 0.0
    lado = lado or {}
    if lado.get("muro"):
        muro = tramo(lado["muro"])
    u = ((x1 - x0) / L, (y1 - y0) / L)

    def tapia(a, b):
        atras = casas and ((delante == 0 and a >= casas[-1][1] - .1) or (delante == 1 and b <= casas[0][0] + .1))
        if b - a < .3:
            return
        q = {"que": "muro", "alto": 2.0, "color": "#e9e4d9", "acabado": "liso"} if atras or muro is None else {k: copy.deepcopy(v) for k, v in muro.items() if k not in ("de", "a", "ancho", "panel")}
        ve = []
        for w in lado.get("verde") or []:                       # la x va desde la esquina de delante hacia dentro
            s0, s1 = (w["x"], w["x"] + w["ancho"]) if delante == 0 else (L - w["x"] - w["ancho"], L - w["x"])
            s0, s1 = max(a, s0), min(b, s1)
            if s1 - s0 > .3:
                m, fo = (s0 + s1) / 2, float(w.get("fondo", .3))
                ve.append(planta(w, s0 - a, s1 - a, w["z0"], w["z1"], fo, [round(x0 + u[0] * m - u[1] * fo, 2), round(y0 + u[1] * m + u[0] * fo, 2)]))
        en = lambda s: [round(x0 + (x1 - x0) * s / L, 2), round(y0 + (y1 - y0) * s / L, 2)]
        r.append({"nombre": g["nombre"] + ("" if not r else str(len(r) + 1)), "calle": g["calle"], "linea": [en(a), en(b)], "largo": round(b - a, 2),
                  "tramos": [dict(tramo(q) if "base" not in q else q, de=0.0, a=round(b - a, 2), ancho=round(b - a, 2))], "verde": ve, "cosas": [], "supuesto": True})
    for a, b in casas:
        tapia(x, a)
        x = b
    tapia(x, L)
    return r


def heredar(f, todas):
    c = f.get("casa") or {}
    de, vistos = c.get("igual_que"), set()
    while de and de in todas and de not in vistos:
        vistos.add(de)
        o = copy.deepcopy(todas[de].get("casa") or {})
        sig = o.pop("igual_que", None)
        for k, v in o.items():
            if k == "cubierta" and k in c:
                c[k] = dict(v, **c[k])
            else:
                c.setdefault(k, v)
        de = sig
    f["casa"] = c
    return f


def compila(f, v, todas):
    f = heredar(copy.deepcopy(f), todas)
    casa = colores(f["casa"])
    s = {"id": f["id"], "de": "calle", "seguro": f.get("seguro"), "nota": f.get("nota"), "cambio": f.get("cambio")}
    if casa.get("color"):
        s["color_pared"] = casa["color"]
    if casa.get("color2"):
        s["color_pared2"], s["donde2"] = casa["color2"], casa.get("donde2")
    if casa.get("hastial") and casa["hastial"] != casa.get("color"):
        s["pinon"] = {"color": casa["hastial"]}          # la pared de los costados que sube hasta la teja, si es de otro color que la fachada
    if casa.get("acabado"):
        s["acabado"] = ACABA.get(casa["acabado"], casa["acabado"])
    if casa.get("zocalo"):
        s["zocalo"] = casa["zocalo"]
    cu = casa.get("cubierta") or {}
    if cu.get("tipo"):
        s["tejado"] = {"plana": "plano"}.get(cu["tipo"], cu["tipo"])
        if cu.get("color"):
            s["color_tejado"] = cu["color"]
        if cu.get("pretil") is not None:
            s["pretil"] = cu["pretil"]
        s["cubierta"] = cu
    for a, b in (("carpinteria", "carpinteria"), ("persiana", "persiana"), ("petos", "petos")):
        if isinstance(casa.get(a), str):
            s[b] = casa[a]
    if casa.get("pared_verde"):
        s["pared_verde"] = casa["pared_verde"]
    if casa.get("placas"):
        s["placas_solares"] = casa["placas"]
    if casa.get("viviendas"):
        s["viviendas"] = casa["viviendas"]
    if f.get("medianeras"):
        s["medianeras"] = colores(copy.deepcopy(f["medianeras"]))
    if casa.get("igual_que"):
        s["fila_de"] = casa["igual_que"]
    s["frentes"] = []
    fr = {q["nombre"]: q for q in v["frentes"]}
    principal = None
    for n, q in sorted((f.get("frentes") or {}).items()):
        if q.get("sin_dato") or (n not in fr and not q.get("linea")):
            continue
        colores(q)
        g = fr.get(n) or {"nombre": n, "calle": f.get("calle"), "linea": q["linea"]}
        cam = Camaras(g, q.get("vista"))
        if q.get("linea"):                                   # la tapia de verdad va por otro sitio
            g = dict(g, linea=q["linea"], largo=round(math.dist(*q["linea"]), 2))
            cam.p, cam.q = g["linea"]
            cam.u = tuple((b - a) / g["largo"] for a, b in zip(cam.p, cam.q))
            cam.n = (cam.u[1], -cam.u[0])
        L = g["largo"]
        tr = q.get("tramos") or []
        # La regla puede ir corrida hasta un metro: se estira para que la tapia dibujada coincida con la linea del Catastro.
        if tr:
            a0, a1 = tr[0]["de"], tr[-1]["a"]
            cerca = abs(a0) < 1.7 and abs(a1 - L) < 1.9
            pon = encaja(tr, L) if cerca else (lambda x: round(x, 2))
        else:
            pon = lambda x: round(x, 2)
        sal = {"nombre": n, "calle": g["calle"], "linea": g["linea"], "largo": L, "tramos": [], "verde": [], "cosas": []}
        if q.get("linea"):
            sal["corrida"] = True                            # no es la linea del Catastro: lo que queda entre las dos es calle (si va mas adentro) o patio (si va mas afuera)
        for t in tr:
            t = dict(t, de=pon(t["de"]), a=pon(t["a"]))
            t["ancho"] = round(t["a"] - t["de"], 2)
            sal["tramos"].append(tramo(t))
            if t["que"] == "seto" and not any(w["que"] == "seto" and w["x"] < t["a"] and w["x"] + w["ancho"] > t["de"] for w in q.get("verde") or []):
                sal["verde"].append({"que": "seto_cipres", "visto": t.get("especie") or "seto", "x": t["de"], "ancho": t["ancho"], "z0": 0, "z1": t["alto"], "fondo": .4, "dentro": .4, "sitio": cam.mapa((t["de"] + t["a"]) / 2, .4)})
        for w in q.get("verde") or []:
            if w.get("mapa"):                                # ya situada en el mapa y con sus medidas de verdad
                m = w["mapa"]
                lx = (m[0] - cam.p[0]) * cam.u[0] + (m[1] - cam.p[1]) * cam.u[1]
                fo = round(-((m[0] - cam.p[0]) * cam.n[0] + (m[1] - cam.p[1]) * cam.n[1]), 2)
                sal["verde"].append(dict(planta({k: v for k, v in w.items() if k != "mapa"}, lx - w["ancho"] / 2, lx + w["ancho"] / 2, w["z0"], w["z1"], fo, m), medida=True))
                continue
            fo = float(w.get("fondo", 0))
            en = w["x"] + w["ancho"] / 2
            if w["que"] in ARBOL:                            # lo de detras sale corrido: el tronco tiene que caer en su parcela
                while fo > .5 and not -.2 <= pon(cam.sitio(en, 1.0, fo, en)[0]) <= L + .2:
                    fo = round(fo - .1, 2)
            x0, z0, _ = cam.sitio(w["x"], w["z0"], fo, en)
            x1, z1, _ = cam.sitio(w["x"] + w["ancho"], w["z1"], fo, en)
            x0, x1 = pon(x0), pon(x1)
            m = cam.mapa((x0 + x1) / 2, fo)
            sal["verde"].append(planta(w, x0, x1, z0, z1, fo, m))
        for w in q.get("cosas") or []:
            sal["cosas"].append(dict(w, x=pon(w["x"])))
        s["frentes"].append(sal)
        if principal is None or (g["calle"] == f.get("calle") and principal["calle"] != f.get("calle")):
            principal = sal
    if principal:
        muro = max((q for q in principal["tramos"] if q["que"] == "muro"), key=lambda q: q["ancho"], default=None)
        for n, g in sorted(fr.items()):
            if n not in {q["nombre"] for q in s["frentes"]} and not (f.get("frentes") or {}).get(n, {}).get("sin_dato") and g["largo"] > 1.5:
                pl = principal["linea"]
                cerca = [min(math.dist(e, w) for w in pl) for e in g["linea"]]
                s["frentes"] += supuesto(f["id"], g, muro, 0 if cerca[0] <= cerca[1] else 1, colores(copy.deepcopy((f.get("lados") or {}).get(n))))
    # La casa: huecos, toldos, chimeneas… en metros de verdad a lo largo de su pared
    fa = next((fr[n]["fachada"] for n in sorted(fr) if fr[n].get("fachada") and (not principal or n == principal["nombre"])), None)
    if principal and fa:
        cam = Camaras(fr[principal["nombre"]], f["frentes"][principal["nombre"]].get("vista"))
        plano = casa.get("plano") == "casa"

        def real(h, z, extra=0.0, mas=0.0):
            if plano:
                return h["x"] + mas + fa["de"], z
            x, zz, _ = cam.sitio(h["x"] + mas, z, float(h.get("fondo", fa["retiro"] + extra)), h["x"] + h.get("ancho", 0) / 2)
            return x, zz

        ancho = max(1.0, max(l["a"] for l in fa["lados"]) - fa["de"])
        hu = []
        for h in casa.get("huecos") or []:
            if h.get("frente", principal["nombre"]) != principal["nombre"]:
                continue
            x0, z0 = real(h, h["z"])
            x1, z1 = real(h, h["z"] + h["alto"], mas=h["ancho"])
            tipo = {"cochera": "porton", "porche": "arco"}.get(h["que"], h["que"])
            if tipo in CABE and (x1 - x0 > CABE[tipo][0] or z1 - z0 > CABE[tipo][1]):
                xc = (x0 + x1) / 2
                x0, x1 = xc - min(h["ancho"], CABE[tipo][0]) / 2, xc + min(h["ancho"], CABE[tipo][0]) / 2
                z1 = min(z1, 2.35 if z0 < 1.6 else z1) if tipo != "balcon" else z1      # el dintel de una planta baja no pasa de ahi
                z0 = z1 - min(h["alto"], CABE[tipo][1])
                if tipo == "puerta" and z0 < 1:                                       # una puerta llega al suelo
                    z0, z1 = 0.0, 2.05
            hu.append(dict(h, planta=1 if z0 > 2.7 else 0, tipo=tipo, x=round(((x0 + x1) / 2 - fa["de"]) / ancho, 3),
                           ancho=round(x1 - x0, 2), alto=round(z1 - z0, 2), z=round(z0, 2), desde=round(x0, 2), sitio=cam.mapa((x0 + x1) / 2, fa["retiro"])))
        for h in hu:                                            # los nombres que lee el juego; lo que no se dice, como el resto de la casa
            for a, b, c in (("marco", "color_marco", "carpinteria"), ("persiana", "color_persiana", "persiana"), ("recerco", "recerco", None)):
                v_ = h.pop(a, None) or (casa.get(c) if c else None)
                if isinstance(v_, str):
                    h[b] = hexa(v_)
            if "baja" in h:
                h["persiana_bajada"] = h.pop("baja")
        s["fachada_calle"] = {"huecos": hu, "linea": fa["linea"], "retiro": fa["retiro"]}
        for k in ("toldos", "chimeneas", "antenas", "aires", "parabolicas"):
            r = []
            for h in casa.get(k) or []:
                x, z = real(h, h.get("z1", h.get("z", 2.6)), 2.5 if k in ("chimeneas", "antenas") else 0)
                fo = float(h.get("fondo", fa["retiro"] + (2.5 if k in ("chimeneas", "antenas") else 0)))
                m = cam.mapa(x + float(h.get("ancho", 0)) / 2, fo)
                if k in ("chimeneas", "antenas", "parabolicas"):
                    m = al_tejado(f["id"], m, .45 if k != "parabolicas" else .2)
                    if any(math.dist(m, q["sitio"]) < .8 for q in r):                  # la misma, vista desde dos paradas
                        continue
                r.append(dict(h, desde=round(x, 2), z=round(z, 2), planta=1 if z > 4 else 0, x=round((x - fa["de"]) / ancho, 3), sitio=m))
            if r:
                s[k] = r
    # El resumen `delante` que ya lee «Mundo»
    if principal and principal["tramos"]:
        muros = [t for t in principal["tramos"] if t["que"] in ("muro", "pilar", "seto")]
        g = max(muros, key=lambda t: t["ancho"], default=None)
        de = {}
        if g:
            ba = g.get("base") or {"alto": g["alto"], "color": g.get("color"), "acabado": g.get("acabado")}
            en = g.get("encima")
            while en and en.get("luego"):
                en = en["luego"]
            de = {"tapia": {"alto": ba["alto"] if g["que"] != "seto" else 0, "color": ba.get("color") or g.get("color"), "acabado": ba.get("acabado")},
                  "encima": {"celosia": "celosia", "malla": "malla", "reja": "reja"}.get(en["que"], "reja" if en["que"] in ("balaustrada", "lamas") else "malla") if en else ("seto" if g["que"] == "seto" else "nada"),
                  "alto_total": g["alto"], "color_reja": (en or {}).get("color")}
        c = next((t for t in principal["tramos"] if t["que"] == "cochera"), None)
        p = next((t for t in principal["tramos"] if t["que"] == "puerta"), None)
        if c:
            de["puerta_coche"] = c.get("color")
        if p:
            de["puerta"] = p.get("color")
        de["plantas"] = sorted({PLANTA.get(w["visto"], w["visto"]) for w in principal["verde"]})
        s["delante"] = de
    # El verde, tambien suelto: `frente` es el puesto de ese frente en la lista `frentes`
    s["verde"] = [dict(w, frente=i) for i, q in enumerate(s["frentes"]) for w in q["verde"]]
    return {k: w for k, w in s.items() if w is not None}


def junta(sale):
    """El mismo arbol visto desde dos paradas sale en dos fincas vecinas: se queda uno, a medio camino."""
    l = []
    for r, s in sale.items():
        for q in s["frentes"]:
            l += [(r, q, w) for w in q["verde"] if w.get("visto") in ARBOL]
    fuera = 0
    for i, (r, q, w) in enumerate(l):
        for r2, q2, w2 in l[i + 1:]:
            if r2 == r or w.get("fuera") or w2.get("fuera") or ARBOL[w["visto"]] != ARBOL[w2["visto"]] or math.dist(w["sitio"], w2["sitio"]) > max(1.2, .3 * (w["ancho"] + w2["ancho"])):
                continue
            g, m = (w, w2) if (bool(w.get("medida")), w["ancho"]) >= (bool(w2.get("medida")), w2["ancho"]) else (w2, w)
            if not g.get("medida"):
                g["sitio"] = [round((a + b) / 2, 2) for a, b in zip(g["sitio"], m["sitio"])]
                g["z1"] = round(max(g["z1"], m["z1"]), 2)
            m["fuera"] = True
            fuera += 1
    for s in sale.values():
        for q in s["frentes"]:
            q["verde"] = [w for w in q["verde"] if not w.get("fuera")]
        s["verde"] = [dict(w, frente=i) for i, q in enumerate(s["frentes"]) for w in q["verde"]]
    return fuera


if __name__ == "__main__":
    b = base()
    todas = {}
    for n in sorted(os.listdir(FICHAS)):
        if n.endswith(".json"):
            try:
                f = json.load(open(os.path.join(FICHAS, n), encoding="utf-8"))
                todas[f["id"]] = f
            except (ValueError, KeyError) as x:
                print(n, "NO SE LEE", x)
    refs = [k for a in sys.argv[1:] for k in todas if k.startswith(a)] or list(todas)
    os.makedirs(DESTINO, exist_ok=True)
    sale = {}
    for r in todas:
        e = [x for x in valida(todas[r], b) if not x.startswith("aviso")]
        if e:
            print(r, "se queda fuera:", e[:3])
            continue
        sale[r] = compila(todas[r], b[r], todas)
    print("arboles repetidos entre vecinas:", junta(sale))
    bien = 0
    for r in refs:
        if r not in sale:
            continue
        d = os.path.join(DESTINO, r + ".json")
        with open(d + ".nuevo", "w", encoding="utf-8", newline="\n") as h:
            json.dump(sale[r], h, ensure_ascii=False)
        cambia_de_golpe(d)
        bien += 1
    # Los bloques grandes de lejos no llevan ficha de tapia: solo como son sus fachadas (campo `bloque`, a mano en miradas/bloques.json).
    grandes = os.path.join(red.RAIZ, "bloques.json")
    for r, g in (json.load(open(grandes, encoding="utf-8")) if os.path.exists(grandes) else {}).items():
        x = dict(sale.get(r) or {"id": r, "de": "foto", "frentes": []}, **{k: v for k, v in g.items() if r not in sale or k == "bloque"})
        x.setdefault("color_pared", g["bloque"]["pared"])
        d = os.path.join(DESTINO, r + ".json")
        with open(d + ".nuevo", "w", encoding="utf-8", newline="\n") as h:
            json.dump(x, h, ensure_ascii=False)
        cambia_de_golpe(d)
    m = json.load(open(os.path.join(red.RAIZ, "materiales.json"), encoding="utf-8"))
    moldes = os.path.join(os.path.dirname(FICHAS), "tipos_casa.json")          # los moldes de las hileras, medidos a mano con el laser
    if os.path.exists(moldes):
        with open(moldes, encoding="utf-8") as h, open(os.path.join(os.path.dirname(DESTINO), "tipos_casa.json"), "w", encoding="utf-8", newline="\n") as j:
            json.dump(json.load(h), j, ensure_ascii=False, indent=1)
    with open(os.path.join(os.path.dirname(DESTINO), "materiales_vistos.json"), "w", encoding="utf-8", newline="\n") as h:
        json.dump(m, h, ensure_ascii=False, indent=1)
    print(bien, "de", len(refs), "fichas pasadas a datos/fichas")
