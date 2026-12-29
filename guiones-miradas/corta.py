# -*- coding: utf-8 -*-
"""Fichas en notacion corta -> miradas/fichas/<ref>.json. Un texto por calle, en miradas/calles/<calle>.txt; los campos son los de FICHA.md.

    calle Calle Majahonda
    ## 3178655 .85 igual            finca (los 7 numeros), cuanto me fio, cambio respecto a 2014: igual|retocada|reformada|nueva
    f A                             frente (si no se dice, A)
    e -.35                          donde EMPIEZA la tapia en la regla (si no se dice, en 0). La linde del mapa y la de la foto no caen justo en el mismo sitio
    t .65 pilar 1.15 blanco_roto:rugoso remate=plano
    t 1.4 muro 2.0 base=.55:blanco_roto:rugoso encima=celosia:.5:blanco,reja:negro
    t 3.7 cochera 2.0 negro hoja=mixta hojas=2
    v naranjo 0-2.2 1.9-3.2 f=1.8
    v buganvilla 1-4 1.8-3 f=.2 flor=fucsia denso=.8
    c contador .1 .5 .6x.5 gris
    k blanco:liso teja:teja_marron remate=blanco petos=blanco aguas=paralela
    r 20.6                        detras de `f X`: la regla con la que se leyo empieza 20.6 m antes que este frente (se resta a todo lo suyo)
    L 67.1,-154.7 103.7,-174.0    detras de `f X`: por donde va la tapia de verdad, si no es la linea del Catastro (o un frente que el Catastro no tiene)
    P pino 302.0,-289.8 11.2 12 tronco_libre=6.3  una planta por su sitio en el mapa: alto y copa de verdad (para lo que esta lejos de la tapia y se ha situado con dos miradas, el laser o la aerea)
    o 1.2 2.6 3 verde_oscuro rayas=blanco f=4      toldo: x, z, ancho, color
    q 2 4.2 .6 blanco f=5 forma=torre              chimenea: x, z de arriba, ancho, color
    a 3.4 4.1        antena: x, z de arriba        p 2.2 2.9   parabolica        i 1 3   aire
    h ventana 1.2 .9 1x1.2 f=5 reja marco=blanco persiana=crema baja=.4 recerco=ocre      hueco de la casa (baja: que parte tapa la persiana)
    = 3178654                                      la casa es igual que esa (pon luego solo lo que cambia)
    sin B                                          ese frente no se ve
    lado B muro 2.1 base=1.3:blanco:rugoso encima=reja:gris       la tapia de un callejon, si no es como la de delante (se pone sola hasta la casa)
    lado B v buganvilla 0-6 .9-2.6 f=.2 flores=.05                lo que asoma por ese lado: x, en metros desde la esquina de delante hacia dentro
    V 20.2-24.8 duplex_fronton canto=albero toldo=crema      una casa de una hilera que es toda una sola finca (metros del mapa, no de la foto); los tipos, en miradas/tipos
    m 3178640 1.0 #7a4b47:liso                    la medianera con esa finca, si se ve y no es como la tapia de delante
    n Una frase para quien la construye.

`t`: el primer numero es DONDE ACABA el tramo (empieza donde acabo el anterior; el primero, en 0; si no, «.7-2.3»). Luego que es, alto y color:acabado.
`encima`, de abajo a arriba: que[:alto]:color[:forro].
`base` y el color de un pilar admiten detras el material: base=.5:blanco_roto:rugoso:tirolesa_gruesa (nombres en miradas/materiales.json).
Rejas y puertas: dib=puntas|doble|ondas|rombos|horizontal|lisa (sin decirlo, puntas de lanza), adorno (rombo de volutas en cada pano), celosia=aspas (sin decirlo, estrella),
portada=2.6:blanco:arco:teja_clara (obra que cierra el hueco por encima de la puerta: alto, color, arco|recta, y su tejadillo si lleva), forro_hasta=1.0 (la tela no llega arriba), forro_delante (el seto artificial o la tela va por delante y tapa la reja), color_chapa=#8d99a8. Plantas: flores=.1 (que parte es flor), follaje=#77694a (color de la hoja si no es verde corriente), seca, recortada, podado.
Uso: corta.py FICHERO.txt [REF ...]
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red
from ficha import FICHAS, base, valida

N = re.compile(r"^-?\d*\.?\d+$")


def num(s):
    if not N.match(s):
        raise ValueError("esperaba un numero y pone %r" % s)
    return float(s)


def tramo_de(s):
    a, b = s.rsplit("-", 1)
    return num(a), num(b)


def claves(ps):
    d = {}
    for p in ps:
        k, _, v = p.partition("=")
        d[k] = True if not _ else (num(v) if N.match(v) else v)
    return d


def losa(s):
    p = (s.split(":") + [None, None, None])[:4]
    return {k: v for k, v in (("alto", num(p[0])), ("color", p[1]), ("acabado", p[2]), ("material", p[3])) if v is not None}


def capa(s):
    p = s.split(":")
    d = {"que": p.pop(0)}
    if p and N.match(p[0]):
        d["alto"] = num(p.pop(0))
    if p:
        d["color"] = p.pop(0) or None
    if p and p[0]:
        if p[0] == "rendija":
            d["rendija"] = True
        elif p[0] == "vertical":
            d["vertical"] = True
        else:
            d["forro"] = p[0]
    return d


def un_tramo(ps, de, a):
    """Lo que va detras del ancho en una linea `t`: que, alto, color y lo demas."""
    t = {"de": de, "a": a, "que": ps[0]}
    r = ps[1:]
    if r and N.match(r[0]):
        t["alto"] = num(r.pop(0))
    if r and "=" not in r[0]:
        c = r.pop(0).split(":")
        t["color"] = c[0]
        if len(c) > 1:
            t["acabado"] = c[1]
        if len(c) > 2:
            t["material"] = c[2]
    k = claves(r)
    for z in ("base", "zocalo"):
        if z in k:
            k[z] = losa(str(k[z]))
    if "encima" in k:
        e = [capa(z) for z in k["encima"].split(",")]
        k["encima"] = e if len(e) > 1 else e[0]
    for z, en_ in (("dib", ("reja", "malla")), ("adorno", ("reja",)), ("celosia", ("celosia",)), ("forro_delante", ("reja", "malla"))):      # dibujo de la reja, su adorno, y que celosia es
        if z in k and "encima" in k:
            v = k.pop(z)
            for w_ in k["encima"] if isinstance(k["encima"], list) else [k["encima"]]:
                if w_["que"] in en_:
                    w_[{"dib": "dibujo", "celosia": "dibujo"}.get(z, z)] = v
    if "dib" in k:
        k["dibujo"] = k.pop("dib")
    if "panel" in k:                    # pano de otro color metido en la tapia: panel=1.03-1.74:color
        z, c = k["panel"].split(":", 1)
        k["panel"] = dict(zip(("z0", "z1"), tramo_de(z)), color=c)
    if "hojas" in k:
        k["hojas"] = int(k["hojas"])
    if "portada" in k:
        p = (k["portada"].split(":") + [None] * 3)[:4]
        k["portada"] = {a: v for a, v in (("alto", num(p[0])), ("color", p[1]), ("forma", p[2] or "recta"), ("tejadillo", p[3])) if v}
    t.update(k)
    return t


def una_planta(ps):
    (x0, x1), (z0, z1), k = tramo_de(ps[1]), tramo_de(ps[2]), claves(ps[3:])
    v = {"que": ps[0], "x": x0, "ancho": round(x1 - x0, 2), "z0": z0, "z1": z1, "fondo": k.pop("f", .3)}
    v.update(k)
    return v


def lee(ruta):
    b = base()
    from alzado import junta_calles
    vistas = junta_calles("desde")
    calle, f, fr, sal, mal, empieza = None, None, None, [], [], 0.0

    def ref(s):
        r = [k for k in b if k.startswith(s)]
        if len(r) != 1:
            raise ValueError("%r: hay %d fincas con ese principio" % (s, len(r)))
        return r[0]

    def frente(n="A"):
        nonlocal fr, empieza
        fr = f["frentes"].setdefault(n, {"tramos": [], "verde": [], "cosas": []})
        empieza = 0.0
        v = vistas.get(f["id"] + ":" + n)
        if v:
            fr["vista"] = v

    for i, l in enumerate(open(ruta, encoding="utf-8"), 1):
        l = l.split("#c ")[0].strip()
        if not l:
            continue
        ps = l.split()
        q, ps = ps[0], ps[1:]
        try:
            if q == "calle":
                calle = " ".join(ps)
            elif q == "##":
                f, fr = {"id": ref(ps[0]), "calle": calle, "seguro": num(ps[1]), "cambio": ps[2], "frentes": {}, "casa": {}}, None
                sal.append(f)
            elif q == "f":
                frente(ps[0])
            elif q == "sin":
                for n in ps:
                    f["frentes"][n] = {"sin_dato": True}
            elif q == "n":
                f["nota"] = " ".join(ps)
            elif q == "V":                      # una casa de una hilera que es toda una finca: V 20.2-24.8 duplex_fronton canto=albero toldo=crema
                a, b_ = tramo_de(ps[0])
                k = claves(ps[2:])
                if ":" in str(k.get("toldo", "")):
                    k["toldo"], k["toldo_rayas"] = k["toldo"].split(":")
                if "toldo_x" in k:
                    k["toldo_x"] = [num(v) for v in str(k["toldo_x"]).split("-")]
                f["casa"].setdefault("viviendas", []).append(dict({"de": a, "a": b_, "tipo": ps[1]}, **k))
            elif q == "m":                      # la medianera, si se ve desde la calle y es distinta: m 3178640 1.0 #7a4b47:liso
                c_ = ps[2].split(":")
                f.setdefault("medianeras", []).append({"con": ref(ps[0]), "alto": num(ps[1]), "color": c_[0], "acabado": c_[1] if len(c_) > 1 else "liso"})
            elif q == "=":
                f["casa"]["igual_que"] = ref(ps[0])
            elif q == "lado":
                l_ = f.setdefault("lados", {}).setdefault(ps[0], {})
                if ps[1] == "v":
                    l_.setdefault("verde", []).append(una_planta(ps[2:]))
                else:
                    l_["muro"] = un_tramo(ps[1:], 0.0, 1.0)
            elif q == "e":
                if fr is None:
                    frente()
                empieza = num(ps[0])
            elif q == "r":                                  # la regla con la que se leyo empieza N metros antes que este frente: r 20.6. Se resta a todo lo suyo (y a lo de la casa, si es el primer frente)
                if fr is None:
                    frente()
                fr["regla"] = num(ps[0])
            elif q == "L":                                  # la tapia de verdad no va por la linea del Catastro: L x0,y0 x1,y1 (del mapa, de izquierda a derecha). Vale tambien para un frente que el Catastro no tiene (un chaflan)
                if fr is None:
                    frente()
                fr["linea"] = [[num(t) for t in z.split(",")] for z in ps[:2]]
            elif q == "P":                                  # una planta por su sitio en el mapa y con sus medidas de verdad: P pino 302.0,-289.8 11.2 12 tronco_libre=6.3   (alto, copa)
                if fr is None:
                    frente()
                mx, my = (num(t) for t in ps[1].split(","))
                k = claves(ps[4:])
                fr["verde"].append(dict({"que": ps[0], "mapa": [mx, my], "x": 0, "ancho": num(ps[3]), "z0": k.pop("z0", 0), "z1": num(ps[2])}, **k))
            elif q in "tvc":
                if fr is None:
                    frente()
                if q == "t":
                    de, a = tramo_de(ps[0]) if "-" in ps[0][1:] else (fr["tramos"][-1]["a"] if fr["tramos"] else empieza, num(ps[0]))
                    fr["tramos"].append(un_tramo(ps[1:], de, a))
                elif q == "v":
                    fr["verde"].append(una_planta(ps))
                else:
                    w, h = ps[3].split("x")
                    k = claves(ps[5:])
                    if "texto" in k:                    # rotulo de azulejos en la tapia: texto=AVENIDA_DEL_MIRADOR (solo calles y urbanizaciones, nunca gente)
                        k["texto"] = str(k["texto"]).replace("_", " ")
                    fr["cosas"].append(dict({"que": ps[0], "x": num(ps[1]), "z": num(ps[2]), "ancho": num(w), "alto": num(h), "color": ps[4]}, **k))
            else:
                c = f["casa"]
                if q == "k":
                    r = list(ps)
                    if r and "=" not in r[0]:
                        z = r.pop(0).split(":")
                        if z[0] != "-":
                            c["color"] = z[0]
                        if len(z) > 1:
                            c["acabado"] = z[1]
                    if r and "=" not in r[0]:
                        z = r.pop(0).split(":")
                        c["cubierta"] = {"tipo": z[0]}
                        if len(z) > 1:
                            c["cubierta"]["color"] = z[1]
                    k = claves(r)
                    for z in ("remate", "aguas", "pretil", "franja"):
                        if z in k:
                            c.setdefault("cubierta", {})[z] = k.pop(z)
                    if "zocalo" in k:
                        k["zocalo"] = losa(k["zocalo"])
                    if "pared_verde" in k:                  # pared cubierta de enredadera: pared_verde=.9:#7d6a59:seca
                        z = k["pared_verde"].split(":")
                        k["pared_verde"] = dict({"cubre": num(z[0]), "color": z[1]}, **({"seca": True} if "seca" in z else {}))
                    c.update(k)
                elif q == "h":
                    w, h = ps[3].split("x")
                    k = claves(ps[4:])
                    d = {"que": ps[0], "x": num(ps[1]), "z": num(ps[2]), "ancho": num(w), "alto": num(h)}
                    if "f" in k:
                        d["fondo"] = k.pop("f")
                    c.setdefault("huecos", []).append(dict(d, **k))
                elif q in ("o", "q", "a", "p", "i"):
                    nombres = {"o": ("toldos", "x z ancho color"), "q": ("chimeneas", "x z1 ancho color"), "a": ("antenas", "x z1"), "p": ("parabolicas", "x z"), "i": ("aires", "x z")}[q]
                    d, r = {}, list(ps)
                    for z in nombres[1].split():
                        d[z] = r.pop(0) if z == "color" else num(r.pop(0))
                    k = claves(r)
                    if "f" in k:
                        d["fondo"] = k.pop("f")
                    c.setdefault(nombres[0], []).append(dict(d, **k))
                else:
                    raise ValueError("no se que es %r" % q)
        except (ValueError, IndexError, TypeError, AttributeError) as x:
            mal.append("linea %d: %s   <<%s>>" % (i, x, l[:90]))
    return b, sal, mal


def quita_regla(f):
    """Pasa lo leido en una regla larga (la de toda una calle) a la del propio frente."""
    for k, (n, q) in enumerate(f["frentes"].items()):
        r = q.pop("regla", 0)
        if not r:
            continue
        for t in q.get("tramos", []):
            t["de"], t["a"] = round(t["de"] - r, 3), round(t["a"] - r, 3)
        for w in q.get("verde", []) + q.get("cosas", []):
            if "mapa" not in w:
                w["x"] = round(w["x"] - r, 3)
        if k == 0:
            for z in ("huecos", "toldos", "chimeneas", "antenas", "parabolicas", "aires"):
                for w in f["casa"].get(z, []):
                    w["x"] = round(w["x"] - r, 3)


def main():
    b, fs, mal = lee(sys.argv[1])
    for f in fs:
        quita_regla(f)
    pide = sys.argv[2:]
    os.makedirs(FICHAS, exist_ok=True)
    bien = 0
    for f in fs:
        if pide and not any(f["id"].startswith(a) for a in pide):
            continue
        for q in f["frentes"].values():
            for k in ("verde", "cosas"):
                if k in q and not q[k]:
                    del q[k]
        e = valida(f, b)
        g = [x for x in e if not x.startswith("aviso")]
        for x in e:
            print("  ", f["id"][:7], x)
        if g:
            continue
        d = os.path.join(FICHAS, f["id"] + ".json")
        with open(d + ".nuevo", "w", encoding="utf-8", newline="\n") as h:
            json.dump(f, h, ensure_ascii=False, indent=1)
        os.replace(d + ".nuevo", d)
        bien += 1
    for m in mal:
        print("  NO SE ENTIENDE", m)
    print("%d fichas guardadas de %d" % (bien, len(fs)))


if __name__ == "__main__":
    main()
