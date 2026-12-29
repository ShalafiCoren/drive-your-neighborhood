# -*- coding: utf-8 -*-
"""Viste las casas que nadie ha mirado con la tapia de una casa vista de su mismo tipo y de un ancho parecido.

De las fichas de verdad (datos/fichas) saca un ropero de tapias enteras: sus pilares, su puerta, su cochera, su celosia, sus plantas. A cada finca del
mapa sin ficha le pone una, estirada a su ancho y a veces del reves. Asi una calle sin mirar parece de aqui, y no un sorteo de piezas.
Nada de esto es verdad de esa casa: cada una lleva `supuesta: true`, `seguro: .3` y de quien es la tapia (`modelo`). En cuanto haya ficha, manda la ficha.

Lo primero, lo que se ve en su propia foto: `casas/vistazo.json` (barrio-casas) apunta la tapia de cada finca con foto del Catastro. Esas no llevan
nada prestado (`de: foto`, `seguro: .55`), y ademas sirven de modelo para las que no tienen foto.

Uso: viste.py      ->  datos/supuestas/<tx>_<ty>.json  [ficha, ficha...] con la misma forma que las de datos/fichas
"""
import collections
import copy
import hashlib
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compila
import red
import tipos_mano

DATOS = os.path.join(os.path.dirname(red.RAIZ), "datos")
SALE = os.path.join(DATOS, "supuestas")
LADO = 250.0

# Las que cualquiera del barrio reconoce: que no salgan dos veces
UNICAS = {"3179312", "3178624", "3178625", "3178626", "3178627", "3178628", "3178623", "3576902", "3279122", "3179306", "3577311"}

HILERA = {"adosada_baja", "adosada_rueda", "adosada_torretas", "duplex_arcos", "duplex_contraventanas", "duplex_frontones", "duplex_80", "duplex_90", "dos_plantas", "dos_plantas_blanca"}
SUELTA = {"chimenea_alta", "casa_grande_blanca", "casa_ochavo", "casa_ventana_azul", "bungalo_piedra", "bungalo_alero", "chalet_90"}


def tipo_de(r, v):
    return tipos_mano.tipo(r, v["ano"], max(v["plantas"] or [1]), v["ocupa"], (v["uso"] or "").split("_", 1)[-1] or None)


def familia(t, w):
    if t == "moderna":
        return "moderna"
    if t in HILERA or (t == "suelta" and w < 14):
        return "hilera"
    if t in SUELTA or t == "suelta":
        return "suelta"
    return None


def ropero(b):
    """Las tapias vistas: [{ref, tipo, familia, ancho, frente, casa}]"""
    s = []
    for n in sorted(os.listdir(os.path.join(DATOS, "fichas"))):
        if not n.endswith(".json") or n[:7] in UNICAS or n[:14] not in b:
            continue
        f = json.load(open(os.path.join(DATOS, "fichas", n), encoding="utf-8"))
        t = tipo_de(f["id"], b[f["id"]])
        for q in f.get("frentes") or []:
            tr = q["tramos"]
            if q.get("supuesto") or len(tr) < 3 or f.get("seguro", 0) < .7:
                continue
            w = tr[-1]["a"] - tr[0]["de"]
            if any(x["que"] == "hueco" for x in tr) or not any(x["que"] in ("puerta", "cochera") for x in tr) or not 4.5 <= w <= 30 or abs(w - q["largo"]) > 2.5:
                continue
            s.append({"ref": f["id"], "tipo": t, "familia": familia(t, w), "ancho": w, "frente": q, "casa": f})
    return s


def principal(r, v, b):
    """El frente de la puerta. En una esquina, el que mira a donde miran los de al lado."""
    da = [f for f in v["frentes"] if f["da"] and f["largo"] >= 3]
    if len(da) < 2:
        return da[0] if da else None

    def rumbo(f):
        (x0, y0), (x1, y1) = f["linea"]
        return math.atan2(y1 - y0, x1 - x0)
    voto = collections.Counter()
    for w in v.get("vecinas") or []:
        for g in [g for g in (b.get(w) or {}).get("frentes", []) if g["da"]][:1]:
            for k, f in enumerate(da):
                if abs(math.sin((rumbo(g) - rumbo(f)) / 2)) < .1 and min(math.dist(p, q) for p in g["linea"] for q in f["linea"]) < 1.5:
                    voto[k] += 1
    if voto:
        return da[voto.most_common(1)[0][0]]
    return min(da, key=lambda f: abs(f["largo"] - (6 if v["ocupa"] < 130 else 20)))


def estira(tr, w):
    """Anchos nuevos: puertas y pilares guardan el suyo; los muros se reparten lo que sobra o falta. None si quedarian raros."""
    de = tr[0]["de"]
    a = [t["a"] - t["de"] for t in tr]
    blando = [t["que"] in ("muro", "seto") for t in tr]
    m = sum(x for x, y in zip(a, blando) if y)
    falta = w - sum(a)
    if m < .15 * w:
        k = w / sum(a)
        if not .85 < k < 1.18:
            return None
        n = [x * k for x in a]
    else:
        k = 1 + falta / m
        if not .5 < k < 1.9:
            return None
        n = [x * k if y else x for x, y in zip(a, blando)]
    viejo, nuevo = [0.0], [0.0]
    for x, y in zip(a, n):
        viejo.append(viejo[-1] + x)
        nuevo.append(nuevo[-1] + y)

    def pon(x):
        x -= de
        if x <= 0:
            return x
        if x >= viejo[-1]:
            return nuevo[-1] + x - viejo[-1]
        for i in range(len(a)):
            if x <= viejo[i + 1]:
                return nuevo[i] + (x - viejo[i]) * (n[i] / a[i] if a[i] else 1)
    return pon


def tono(c, k):
    """El mismo color, un pelo mas claro o mas oscuro: dos paredes blancas nunca son el mismo blanco."""
    if not (isinstance(c, str) and c.startswith("#") and len(c) == 7):
        return c
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(int(c[i:i + 2], 16) * k))) for i in (1, 3, 5))


def tine(o, k, solo=("color", "albardilla")):
    if isinstance(o, dict):
        return {a: (tono(b, k) if a in solo else tine(b, k, solo)) for a, b in o.items()}
    if isinstance(o, list):
        return [tine(x, k, solo) for x in o]
    return o


HOJA = {"barrotes", "chapa", "mixta", "lamas", "madera"}
ARBOLES = (("ficus", 3), ("pino", 2), ("olivo", 2), ("arbol", 2), ("morera", 2), ("cheflera", 1))          # «arbol» a secas en el vistazo: lo que hay en los patios de aqui
FONDO = {"seto": .35, "hiedra": .06, "buganvilla": .2, "arbusto": .7, "naranjo": 1.8, "limonero": 1.8, "olivo": 2.2, "palmera": 2.6, "cipres": 1.4, "arbol": 2.4}


def cuantas(v, w):
    """Una finca con varias casas iguales en fila (Catastro: viviendas) lleva una puerta por casa: en cuantos trozos se parte su frente."""
    try:
        n = int(v.get("viviendas") or 1)
    except ValueError:
        return 1
    return n if n > 1 and w > 9 and 3.9 <= w / n <= 11 and max(v["plantas"] or [1]) < 4 else 1


def repite(tr, w, n, espejo):
    """El mismo trozo de tapia n veces seguidas; con espejo, una si y otra no del reves (las puertas quedan de dos en dos, como en los adosados)."""
    s = []
    for i in range(n):
        l = [dict(copy.deepcopy(t), de=w - t["a"], a=w - t["de"]) for t in tr[::-1]] if espejo and i % 2 else copy.deepcopy(tr)
        s += [dict(t, de=round(t["de"] + i * w, 2), a=round(t["a"] + i * w, 2)) for t in l]
    return s


def de_foto(r, v, f, q, al):
    """La tapia que se ve en la foto de esa misma finca, puesta en metros: pilares a los lados de cada hueco, muros entre medias. None si no se ve."""
    t = q.get("tapia") or {}
    if not t.get("se_ve"):
        return None
    w = f["largo"]
    (x0, y0), (x1, y1) = f["linea"]
    u = ((x1 - x0) / w, (y1 - y0) / w)
    n = (u[1], -u[0])
    fr = {"nombre": f["nombre"], "calle": f["calle"], "linea": f["linea"], "largo": w, "tramos": [], "verde": [], "cosas": []}
    W, n_ = w, cuantas(v, w)
    w = W / n_                                                                # el ancho de cada casa
    ba, en, pi = t.get("base") or {}, [dict(e) for e in t.get("encima") or []], t.get("pilares")
    puertas = [k for k in ("puerta", "cochera") if t.get(k)]
    alto = t.get("alto")
    if not alto and (alto == 0 or not (ba or en)) and not puertas:           # sin tapia: el jardin da a la acera
        fr["tramos"] = [{"que": "hueco", "de": 0.0, "a": round(w, 2), "ancho": round(w, 2)}]
    else:
        alto = max(.5, min(2.8, alto or 2.0))
        color, acabado = ba.get("color") or "#f1efe9", ba.get("acabado") or "liso"
        suma = sum(e.get("alto") or .5 for e in en)
        pie = ba.get("alto")
        pie = min(alto, pie if pie is not None else (.0 if en else alto))
        seto = any(p["que"] == "seto" for p in t.get("plantas") or [])
        if en and pie > alto - .15:
            pie = max(.2, alto - min(suma, .7 * alto))
        muro = {"que": "muro", "alto": round(alto, 2), "color": color, "acabado": acabado}
        if en:
            k = (alto - pie) / suma
            muro["base"] = {"alto": round(pie, 2), "color": color, "acabado": acabado}
            muro["encima"] = [dict({"que": e["que"], "color": e.get("color") or "#f1efe9", "alto": round((e.get("alto") or .5) * k, 2)}, **({"forro": t["tela"]} if t.get("tela") and e["que"] in ("reja", "malla") else {})) for e in en]
        elif seto and not ba:                                                # la tapia es el seto
            muro = {"que": "seto", "alto": round(max(.8, max(p.get("alto") or alto for p in t["plantas"] if p["que"] == "seto")), 2), "especie": "seto", "color": color}
        elif seto and pie < alto - .35:                                      # murete con seto: el alto que se apunta es el de los pilares
            muro.update(alto=round(max(.25, pie), 2))
        else:
            muro["alto"] = round(alto if pie > alto - .5 else max(.4, pie), 2)
        poste = max(alto, muro["alto"])
        # los huecos, de izquierda a derecha, sin pisarse ni salirse
        hu = []
        for k in puertas:
            p = t[k]
            a = 1.0 if k == "puerta" else max(2.2, min(p.get("ancho") or 3.0, 5.5, .66 * w))
            c = (p.get("donde") if p.get("donde") is not None and n_ == 1 else (.22 if k == "puerta" else .68)) * w
            hu.append([k, c, a, p])
        hu.sort(key=lambda h: h[1])
        gp = {"plano": .34, "redondo": .4, "piramide": .36, "bola": .38, "teja": .42}.get((pi or {}).get("remate"), .34)
        g = gp if pi else .22
        hu = hu[:1] if sum(h[2] for h in hu) + 4 * g > w else hu
        x = g
        for h in hu:
            h[1] = max(x + h[2] / 2, min(w - g - h[2] / 2, h[1]))
            x = h[1] + h[2] / 2 + g
        for h, z in zip(hu[::-1], [w] + [None] * 3):                          # si el ultimo no cabia, se empujan hacia la izquierda
            if z is None:
                z = tope
            h[1] = min(h[1], z - g - h[2] / 2)
            tope = h[1] - h[2] / 2
        if hu and hu[0][1] - hu[0][2] / 2 < g - .02:
            return None
        k = al.uniform(.97, 1.02)
        ac = acabado if (pi or {}).get("color") in (None, color) else "liso"
        pilar = {"que": "pilar", "alto": round(poste + (.06 if en or seto else .0), 2), "color": (pi or {}).get("color") or color, "acabado": ac, "remate": {"teja": "teja"}.get((pi or {}).get("remate"), (pi or {}).get("remate") or "plano")}
        tr, x = [], 0.0

        def pon(que, a):
            nonlocal x
            if a > .03:
                tr.append(dict(copy.deepcopy(que), de=round(x, 2), a=round(x + a, 2), ancho=round(a, 2)))
                x += a

        def pano(a):                                                          # un trozo de muro, con pilares cada tres metros y pico si los lleva
            if not pi or a < 4.6 or muro["que"] == "seto":
                return pon(muro, a)
            m = max(2, round(a / 3.4))
            b = (a - (m - 1) * gp) / m
            for i in range(m):
                pon(muro, b)
                if i < m - 1:
                    pon(pilar, gp)
        for h in hu:
            ini = h[1] - h[2] / 2
            libre = ini - x
            if libre > 2 * g + .45:
                pon(pilar if pi else muro, g)
                pano(libre - 2 * g)
            elif libre > g + .25:
                pon(muro, libre - g)
            pon(pilar if pi else muro, ini - x)
            p = h[3]
            tipo = p.get("tipo") if p.get("tipo") in HOJA else "barrotes"
            hoja = {"que": h[0], "alto": round(min(2.3, max(1.75, poste - .02)) if h[0] == "puerta" else min(2.4, max(1.6, poste)), 2), "color": p.get("color") or "#1f2022", "hoja": tipo}
            if tipo == "mixta":
                hoja["chapa"] = .42
            if tipo == "lamas" and al.random() < .6:
                hoja["vertical"] = True
            if h[2] > 2.6:
                hoja["hojas"] = 2
            if p.get("portada"):
                hoja["portada"] = {"alto": round(max(hoja["alto"] + .42, 2.45), 2), "color": pilar["color"], "forma": "arco" if p["portada"] == "arco" else "recta"}
                if p["portada"] == "teja":
                    hoja["portada"]["tejadillo"] = al.choice(("#b06c5b", "#b06c5b", "#9b7f69", "#a8503f"))
            pon(hoja, h[2])
        pon(pilar if pi else muro, min(g, w - x))
        if w - x > g + .45:
            pano(w - x - g)
            pon(pilar if pi else muro, w - x)
        elif w - x > .03:
            pon(muro, w - x)
        tr[-1]["a"], tr[-1]["ancho"] = round(w, 2), round(w - tr[-1]["de"], 2)
        if n_ > 1:
            tr = repite(tr, w, n_, al.random() < .7)
        fr["tramos"] = [compila.tramo(tine(z, k) if z["que"] in ("muro", "pilar") else z) for z in tr]
        fr["remate_pilar"] = (pi or {}).get("remate")
        fr.pop("remate_pilar")
    w = W
    es_seto = any(z["que"] == "seto" for z in fr["tramos"])
    for p in (t.get("plantas") or [])[:6]:
        if p["que"] == "seto" and es_seto:
            continue
        que, a, z1 = p["que"], max(.5, min(p.get("ancho") or 1.5, w + 1)), max(.5, min(p.get("alto") or 2, 9))
        c, fo = max(0, min(1, p.get("donde") if p.get("donde") is not None else .5)) * w, FONDO.get(que, 1.0)
        z0 = 0.0
        if que in ("hiedra", "buganvilla"):
            z0 = max(0.0, z1 - max(1.0, .55 * z1)) if a < 3 else max(0, z1 - 1.3)
        elif que == "seto":
            z0 = 0.0 if not ba.get("alto") else min(ba["alto"], z1 - .4)
        elif que in ("naranjo", "limonero", "olivo", "arbol"):
            z1 = max(z1, 2.4)
            a = max(a, 1.6)
            z0 = round(.36 * z1, 2)                                           # la copa; el tronco lo tapa la tapia
        g_ = {"que": que}
        if que == "arbol":
            g_["que"] = al.choices([e for e, _ in ARBOLES], [k_ for _, k_ in ARBOLES])[0]
            g_["visto"] = "arbol"
        if que == "palmera":
            g_["que"] = "canaria" if z1 < 4.5 else al.choice(("washingtonia", "pindo", "canaria"))
        if que in ("naranjo", "limonero"):
            g_["fruta"] = compila.FRUTA[que]
        if p.get("flor") in compila.FLORES:
            g_.update(flor=p["flor"], flores=.35 if que == "buganvilla" else .15, color_flor=compila.FLORES[p["flor"]])
        fr["verde"].append(compila.planta(g_, c - a / 2, c + a / 2, z0, z1, fo, [round(x0 + u[0] * c - n[0] * fo, 2), round(y0 + u[1] * c - n[1] * fo, 2)]))
    s = {"id": r, "de": "foto", "supuesta": True, "vista": True, "seguro": .55, "cambio": "igual", "frentes": [fr]}
    return lados(s, r, v, f)


def lados(s, r, v, f):
    """Los otros lados de la finca, como el de delante."""
    muro = max((q for q in s["frentes"][0]["tramos"] if q["que"] == "muro"), key=lambda q: q["ancho"], default=None)
    for g in v["frentes"]:
        if g["nombre"] != f["nombre"] and g["largo"] > 1.5:
            cerca = [min(math.dist(e, q) for q in f["linea"]) for e in g["linea"]]
            s["frentes"] += compila.supuesto(r, g, muro, 0 if cerca[0] <= cerca[1] else 1, None)
    s["verde"] = [dict(q, frente=i) for i, z in enumerate(s["frentes"]) for q in z["verde"]]
    return s


def viste(r, v, f, m, al):
    """La ficha supuesta de `r` con la tapia del modelo `m` en su frente `f`."""
    W, n_ = f["largo"], cuantas(v, f["largo"])
    w = W / n_
    pon = estira(m["frente"]["tramos"], w)
    if pon is None:
        return None
    reves = al.random() < .5
    k = al.uniform(.95, 1.03)
    X = (lambda x0, x1: (round(w - pon(x1), 2), round(w - pon(x0), 2))) if reves else (lambda x0, x1: (round(pon(x0), 2), round(pon(x1), 2)))
    (x0, y0), (x1, y1) = f["linea"]
    u = ((x1 - x0) / W, (y1 - y0) / W)
    n = (u[1], -u[0])
    fr = {"nombre": f["nombre"], "calle": f["calle"], "linea": f["linea"], "largo": W, "tramos": [], "verde": [], "cosas": []}
    for t in m["frente"]["tramos"]:
        a, z = X(t["de"], t["a"])
        t = tine(copy.deepcopy(t), k) if t["que"] in ("muro", "pilar") else copy.deepcopy(t)
        t.update(de=a, a=z, ancho=round(z - a, 2))
        t.pop("panel", None)
        fr["tramos"].append(t)
    fr["tramos"].sort(key=lambda t: t["de"])
    if n_ > 1:
        fr["tramos"] = repite(fr["tramos"], w, n_, al.random() < .7)
    for g in m["frente"]["verde"]:
        fo = float(g.get("fondo", .3))
        if g.get("medida") or fo > 4 or g["z1"] > 6.5 or al.random() < .15:
            continue
        a, z = X(g["x"], g["x"] + g["ancho"])
        c = (a + z) / 2
        if g["z1"] > 3 and not -.3 < c < w + .3:                    # un arbol, en su parcela
            continue
        e = al.uniform(.88, 1.1)
        fr["verde"].append(dict(g, x=a, ancho=round(z - a, 2), z1=round(g["z0"] + (g["z1"] - g["z0"]) * e, 2), sitio=[round(x0 + u[0] * c - n[0] * fo, 2), round(y0 + u[1] * c - n[1] * fo, 2)]))
    for g in m["frente"]["cosas"]:
        if g["que"] not in ("contador", "escalon"):
            continue
        a, z = X(g["x"], g["x"] + g["ancho"])
        fr["cosas"].append(dict(g, x=a))
    s = {"id": r, "de": "supuesta", "supuesta": True, "modelo": m["ref"], "seguro": .3, "cambio": "igual", "frentes": [fr]}
    if m["tipo"] == tipo_de(r, v):                                  # la casa, solo si es la misma casa
        for q in ("color_pared", "acabado", "tejado", "color_tejado", "cubierta", "petos"):
            if m["casa"].get(q) is not None:
                s[q] = copy.deepcopy(m["casa"][q])
        s["color_pared"] = tono(s.get("color_pared"), k)
    return lados(s, r, v, f)


def main():
    b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
    tes = {tuple(t) for t in json.load(open(os.path.join(os.path.dirname(red.RAIZ), "mundo", "indice.json"), encoding="utf-8"))["teselas"]}
    ya = {n[:14] for n in os.listdir(os.path.join(DATOS, "fichas"))}
    R = ropero(b)
    VI = os.path.join(os.path.dirname(red.RAIZ), "casas", "vistazo.json")
    VI = json.load(open(VI, encoding="utf-8")) if os.path.isfile(VI) else {}
    faltan, por = [], collections.Counter()
    for r, v in b.items():
        if r in ya or not v["ocupa"] or not v["frentes"]:
            continue
        x, y = v["frentes"][0]["linea"][0]
        t = (int(x // LADO), int(y // LADO))
        if t not in tes:
            continue
        f = principal(r, v, b)
        fam = familia(tipo_de(r, v), f["largo"]) if f else None
        if not fam or not 4.2 <= f["largo"] / cuantas(v, f["largo"]) <= 36:
            por["sin vestir: " + (tipo_de(r, v) if f else "sin frente")] += 1
            continue
        if (f.get("fachada") or {}).get("retiro", 9) < 1.2:          # la casa da a la acera: no hay tapia que poner
            por["sin vestir: la casa da a la acera"] += 1
            continue
        faltan.append((r[:5], f["linea"][0], r, v, f, fam, t))
    faltan.sort(key=lambda q: (q[0], round(math.atan2(q[4]["linea"][1][1] - q[4]["linea"][0][1], q[4]["linea"][1][0] - q[4]["linea"][0][0]), 1), q[1]))
    sale, ult, usos = collections.defaultdict(list), collections.deque(maxlen=9), collections.Counter()
    hechas = {}
    for man, _, r, v, f, fam, t in faltan:                             # primero, las que se ven en su foto
        s = de_foto(r, v, f, VI[r], random.Random(int(hashlib.md5((r + "foto").encode()).hexdigest()[:12], 16))) if r in VI else None
        if s:
            hechas[r] = s
            tr = s["frentes"][0]["tramos"]
            if len(tr) > 2 and any(q["que"] in ("puerta", "cochera") for q in tr) and r[:7] not in UNICAS:
                R.append({"ref": r, "tipo": tipo_de(r, v), "familia": fam, "ancho": f["largo"], "frente": s["frentes"][0], "casa": {}}) if cuantas(v, f["largo"]) == 1 else None
    print("ropero:", len(R), collections.Counter(m["familia"] for m in R))
    for man, _, r, v, f, fam, t in faltan:
        if r in hechas:
            sale[t].append(hechas[r])
            por["de su foto"] += 1
            continue
        al = random.Random(int(hashlib.md5(r.encode()).hexdigest()[:12], 16))
        w, ti = f["largo"] / cuantas(v, f["largo"]), tipo_de(r, v)
        c = []
        for m in R:
            otra = m["familia"] != fam
            if otra and not (fam == "moderna" and m["familia"] == "suelta" or fam == "suelta" and w < 15 and m["familia"] == "hilera" or fam == "hilera" and w > 9 and m["familia"] == "suelta"):
                continue
            # en las hileras el ancho manda (todas miden casi igual); en las sueltas, que no se repita la de al lado
            p = math.exp(-((m["ancho"] - w) / ((.1 if w < 9 else .3) * w + .35)) ** 2) * (3 if m["tipo"] == ti and w < 9 else 1) * (.002 if m["ref"] in ult else 1) / (1 + .3 * usos[m["ref"]]) * (4 if m["ref"][:5] == man else 1)      # las de la misma manzana se parecen
            if otra:
                p *= .3
            c.append((p * al.uniform(.3, 1) + 1e-9 / (1 + abs(m["ancho"] - w)), m["ref"], m))
        s = None
        for p, _, m in sorted(c, key=lambda q: (-q[0], q[1]))[:30]:
            s = viste(r, v, f, m, al)
            if s:
                break
        if not s:
            por["sin vestir: ninguna le vale"] += 1
            continue
        ult.append(s["modelo"])
        usos[s["modelo"]] += 1
        sale[t].append(s)
        por["vestidas: " + fam] += 1
    os.makedirs(SALE, exist_ok=True)
    for t in tes:
        d = os.path.join(SALE, "%d_%d.json" % t)
        with open(d + ".nuevo", "w", encoding="utf-8", newline="\n") as h:
            json.dump(sale.get(t, []), h, ensure_ascii=False)
        compila.cambia_de_golpe(d)
    for k, n in sorted(por.items()):
        print("  %-44s %5d" % (k, n))
    print("la que mas se repite:", usos.most_common(3))


if __name__ == "__main__":
    main()
