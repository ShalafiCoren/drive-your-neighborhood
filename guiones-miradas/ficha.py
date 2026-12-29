# -*- coding: utf-8 -*-
"""Comprueba una ficha y la dibuja debajo de su foto, a la misma escala, para ver de un vistazo si es la misma tapia.

Uso: ficha.py valida REF [REF ...]        errores y avisos (vacio = bien)
     ficha.py mira REF [REF ...] [--junta SALIDA.jpg]     foto arriba, dibujo abajo -> miradas/laminas/<ref>_ficha.jpg
                                          --junta: todas en una sola imagen
"""
import json
import math
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw

import red
from hoja import fuente
from paleta import FLORES, hexa

FICHAS = os.path.join(red.RAIZ, "fichas")
QUE = {"muro", "pilar", "puerta", "cochera", "seto", "casa", "hueco"}
ENCIMA = {"reja", "celosia", "balaustrada", "malla", "brezo", "canizo", "lamas", "cristal", "chapa", "lona", "muro_calado"}
HOJA = {"barrotes", "chapa", "lamas", "mixta", "malla", "madera", "cristal"}
ACABADO = {"liso", "rugoso", "cal", "bloque", "ladrillo", "piedra", "piedra_irregular", "lajas", "azulejo", "mosaico", "aplacado", "hormigon"}
REMATE = {"plano", "piramide", "bola", "tejadillo", "pina", "redondo"}
DIBUJO = {"puntas", "doble", "ondas", "rombos", "horizontal", "lisa", "aspas", "estrella", "circulos"}
MATERIAL = {k for k in json.load(open(os.path.join(red.RAIZ, "materiales.json"), encoding="utf-8")) if k != "_"}
VERDE = {"buganvilla", "seto", "cipres", "hiedra", "enredadera", "jazmin", "adelfa", "hibisco", "naranjo", "limonero", "olivo", "ficus", "pimentero", "parra",
         "platanera", "yuca", "cactus", "pino", "araucaria", "washingtonia", "canaria", "palmito", "pindo", "excelsa", "cica", "cardon", "cheflera", "arbusto", "arbol", "macetas"}
COSAS = {"contador", "farol", "aire", "escalon", "banco", "rotulo"}
PROHIBIDO = ("buzon", "buzón", "alarma", "perro", "matricula", "matrícula", "telefonillo", "vecin", "apellido", "familia", "camara", "cámara", "vigilancia")   # una casa es forma, color y tapia
CUBIERTA = {"teja", "plana", "mixta"}
HUECO = {"ventana", "puerta", "balcon", "cochera", "arco", "porche"}
VERDES = {"seto": "#3d5a2c", "cipres": "#33502c", "hiedra": "#3f6131", "naranjo": "#737c3b", "limonero": "#7c8240", "olivo": "#85876a", "pino": "#5c6447", "ficus": "#3a4534", "washingtonia": "#64803f",
          "canaria": "#55753c", "cactus": "#6e8a55", "platanera": "#7fa03f", "pimentero": "#73815f", "buganvilla": "#76724b",
          "pindo": "#7c8a45", "excelsa": "#4f5f35", "cardon": "#76836a", "cheflera": "#5b6e33"}


def lee(ref):
    return json.load(open(os.path.join(FICHAS, ref + ".json"), encoding="utf-8"))


def base():
    return json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))


def valida(f, b):
    """Lista de errores. Lo que empieza por «aviso» no impide usarla."""
    e = []
    v = b.get(f.get("id"))
    if not v:
        return ["id que no esta en la base: %r" % f.get("id")]

    def color(c, donde):
        if c is None:
            return
        try:
            hexa(c)
        except KeyError as x:
            e.append("%s: %s" % (donde, x.args[0]))

    def dentro(x, s, donde):
        if x is not None and x not in s:
            e.append("%s: %r no es de la lista" % (donde, x))

    def losa(q, donde):
        if isinstance(q, dict):
            color(q.get("color"), donde)
            dentro(q.get("acabado"), ACABADO, donde + ".acabado")
            dentro(q.get("material"), MATERIAL, donde + ".material")
        elif q:
            e.append("%s tiene que ser un objeto" % donde)

    todo = json.dumps(f, ensure_ascii=False).lower()
    for w in PROHIBIDO:
        if w in todo:
            e.append("PRIVACIDAD: la ficha dice %r; fuera" % w)
    if "numero" in f:
        e.append("PRIVACIDAD: el numero de la casa no va en la ficha")
    s = f.get("seguro")
    if not isinstance(s, (int, float)) or not 0 <= s <= 1:
        e.append("falta «seguro» (0 a 1)")
    dentro(f.get("cambio"), {"igual", "retocada", "reformada", "nueva"}, "cambio")
    fr = {q["nombre"]: q for q in v["frentes"]}
    for n, q in (f.get("lados") or {}).items():
        if n not in fr:
            e.append("lado %s: la base no lo tiene (hay %s)" % (n, "".join(sorted(fr))))
        m = q.get("muro") or {}
        color(m.get("color"), "lado " + n)
        losa(m.get("base"), "lado %s.base" % n)
        for w in m["encima"] if isinstance(m.get("encima"), list) else [m["encima"]] if m.get("encima") else []:
            dentro(w.get("que"), ENCIMA, "lado %s.encima" % n)
            color(w.get("color"), "lado %s.encima" % n)
            color(w.get("forro"), "lado %s.encima.forro" % n)
        for g in q.get("verde") or []:
            dentro(g.get("que"), VERDE, "lado %s.verde" % n)
            color(g.get("follaje"), "lado %s.follaje" % n)
    for n, q in (f.get("frentes") or {}).items():
        if n not in fr and not q.get("linea"):
            e.append("frente %s: la base no lo tiene (hay %s)" % (n, "".join(sorted(fr))))
            continue
        if q.get("sin_dato"):
            continue
        L, fin = math.dist(*q["linea"]) if q.get("linea") else fr[n]["largo"], None
        tr = q.get("tramos") or []
        if not tr and not q.get("igual_que") and not any(v.get("frente") == n for v in (f.get("casa") or {}).get("viviendas", [])):
            e.append("frente %s sin tramos" % n)
        for i, t in enumerate(tr):
            d = "%s.tramo %d" % (n, i)
            dentro(t.get("que"), QUE, d)
            if t.get("que") is None or "de" not in t or "a" not in t:
                e.append(d + ": faltan que/de/a")
                continue
            if t["a"] <= t["de"]:
                e.append(d + ": a <= de")
            if fin is not None and abs(t["de"] - fin) > .06:
                e.append("%s: empieza en %.2f y el anterior acaba en %.2f" % (d, t["de"], fin))
            fin = t["a"]
            if t["que"] not in ("hueco", "casa") and not .2 <= (t.get("alto") or 0) <= 7:
                e.append(d + ": alto raro %r" % t.get("alto"))
            color(t.get("color"), d)
            dentro(t.get("acabado"), ACABADO, d + ".acabado")
            dentro(t.get("material"), MATERIAL, d + ".material")
            dentro(t.get("dibujo"), DIBUJO, d + ".dibujo")
            losa(t.get("base"), d + ".base")
            losa(t.get("zocalo"), d + ".zocalo")
            losa(t.get("panel"), d + ".panel")
            en = t.get("encima")
            for w in en if isinstance(en, list) else [en] if en else []:
                dentro(w.get("que"), ENCIMA, d + ".encima")
                color(w.get("color"), d + ".encima")
                color(w.get("forro"), d + ".encima.forro")
                dentro(w.get("dibujo"), DIBUJO, d + ".encima.dibujo")
            if en and not t.get("base"):
                e.append(d + ": lleva «encima» y no «base»")
            if t["que"] in ("puerta", "cochera"):
                dentro(t.get("hoja"), HOJA, d + ".hoja")
                if not t.get("hoja") or not t.get("color"):
                    e.append(d + ": a la puerta le faltan hoja o color")
            elif t["que"] == "muro" and not t.get("color") and not t.get("base"):
                e.append(d + ": muro sin color")
            dentro(t.get("remate"), REMATE, d + ".remate")
            for k in ("color", "tejadillo"):
                color((t.get("portada") or {}).get(k), d + ".portada")
            for k in ("forro", "albardilla", "tejadillo", "color_chapa"):
                if isinstance(t.get(k), str):
                    color(t[k], d + "." + k)
        if tr and fin is not None and (abs(tr[0]["de"]) > 1.6 or abs(fin - L) > 1.8):
            e.append("aviso: frente %s mide %.1f m y los tramos van de %.1f a %.1f" % (n, L, tr[0]["de"], fin))
        for i, g in enumerate(q.get("verde") or []):
            d = "%s.verde %d" % (n, i)
            dentro(g.get("que"), VERDE, d)
            if not all(isinstance(g.get(k), (int, float)) for k in ("x", "ancho", "z0", "z1")):
                e.append(d + ": faltan x, ancho, z0 o z1")
            elif g["z1"] <= g["z0"]:
                e.append(d + ": z1 <= z0")
            dentro(g.get("flor"), set(FLORES), d + ".flor")
            color(g.get("follaje"), d + ".follaje")
            if not 0 <= g.get("flores", 0) <= 1:
                e.append(d + ": flores va de 0 a 1")
        for i, g in enumerate(q.get("cosas") or []):
            d = "%s.cosa %d" % (n, i)
            dentro(g.get("que"), COSAS, d)
            color(g.get("color"), d)
            if "x" not in g or "z" not in g:
                e.append(d + ": faltan x, z")
    faltan = [n for n in fr if fr[n]["da"] and n not in (f.get("frentes") or {}) and n not in (f.get("lados") or {})]
    if faltan:
        e.append("aviso: sin poner los frentes " + ", ".join(faltan))
    c = f.get("casa") or {}
    if not c:
        e.append("falta «casa»")
    if c.get("igual_que") and c["igual_que"] not in b:
        e.append("casa.igual_que apunta a %r, que no existe" % c["igual_que"])
    for k in ("color", "color2", "petos", "carpinteria", "persiana", "reja"):
        if isinstance(c.get(k), str):
            color(c[k], "casa." + k)
    dentro(c.get("acabado"), ACABADO, "casa.acabado")
    cu = c.get("cubierta") or {}
    dentro(cu.get("tipo"), CUBIERTA, "casa.cubierta.tipo")
    color(cu.get("color"), "casa.cubierta")
    color(cu.get("remate"), "casa.cubierta.remate")
    color(cu.get("franja"), "casa.cubierta.franja")
    if not c.get("igual_que") and (not c.get("color") or not cu.get("tipo")):
        e.append("casa: faltan color o cubierta.tipo (o «igual_que»)")
    for i, h in enumerate(c.get("huecos") or []):
        dentro(h.get("que"), HUECO, "casa.hueco %d" % i)
        if not all(isinstance(h.get(k), (int, float)) for k in ("x", "z", "ancho", "alto")):
            e.append("casa.hueco %d: faltan x, z, ancho o alto" % i)
        for k in ("marco", "persiana", "recerco", "color"):
            if isinstance(h.get(k), str):
                color(h[k], "casa.hueco %d.%s" % (i, k))
    color((c.get("pared_verde") or {}).get("color"), "casa.pared_verde")
    for k in ("toldos", "chimeneas"):
        for h in c.get(k) or []:
            color(h.get("color"), "casa." + k)
    return e


# ------------------------------------------------------------------ dibujo
def oscuro(c, k):
    c = hexa(c).lstrip("#")
    return tuple(max(0, min(255, int(int(c[i:i + 2], 16) * k))) for i in (0, 2, 4))


def tejados(fa, L, D=6.5):
    """De donde a donde se ve cada cuerpo de la casa, en la regla de la tapia."""
    return [(L / 2 + (l["de"] - L / 2) * D / (D + max(0, l["retiro"])), L / 2 + (l["a"] - L / 2) * D / (D + max(0, l["retiro"]))) for l in fa["lados"]]


def cielo(W, H, ppm, z0, z1):
    """Cielo, suelo de los patios hasta el horizonte (la altura del ojo) y acera."""
    im = Image.new("RGB", (W, H), (142, 182, 228))
    d = ImageDraw.Draw(im)
    a, b = int((z1 - 2.08) * ppm), int(z1 * ppm)
    for y in range(a, b):
        k = (y - a) / (b - a)
        d.line([0, y, W, y], fill=tuple(int(u * (1 - k) + v * k) for u, v in zip((214, 208, 197), (188, 176, 158))))
    d.rectangle([0, b, W, H], fill=(186, 176, 164))
    return im


def dibuja(f, frente, L, ppm, z0=-.5, z1=5.2, margen=1.0, fr=None, limites=True, sobre=None, off=0.0, capas=("antenas", "fondo", "detras", "tapia", "delante")):
    """`sobre` y `off`: dibuja encima de otra imagen, corrido `off` metros (para una acera entera, capa a capa)."""
    W, H = int((L + 2 * margen) * ppm), int((z1 - z0) * ppm)
    im = sobre or cielo(W, H, ppm, z0, z1)
    d = ImageDraw.Draw(im, "RGBA")
    X = lambda x: (x + margen + off) * ppm
    Z = lambda z: (z1 - z) * ppm
    az = random.Random(3)
    caja = lambda a, z, b, y, c: d.rectangle([X(a), Z(max(z, y)), X(b), Z(min(z, y))], fill=c if isinstance(c, tuple) else oscuro(c, 1))
    q = (f.get("frentes") or {}).get(frente) or {}
    c = f.get("casa") or {}
    if c.get("igual_que") and not c.get("color"):
        try:
            c = dict(lee(c["igual_que"]).get("casa") or {}, **{k: v for k, v in c.items() if k != "igual_que"})
        except OSError:
            pass
    # la casa, detras, tal como se veria desde la calle
    fa = (fr or {}).get("fachada")
    if "antenas" in capas and c.get("plano") != "casa":          # el mastil baja hasta el tejado, que se pinta despues
        for h in c.get("antenas") or []:
            if not limites and fa and not any(a_ <= h["x"] <= b2 for a_, b2 in tejados(fa, L)):      # la de la casa de detras: en el dibujo suelto quedaria en el aire
                continue
            d.line([X(h["x"]), Z(h.get("z1", 4.5)), X(h["x"]), Z(2.3)], fill=(90, 90, 95), width=max(2, int(.03 * ppm)))
            d.line([X(h["x"] - .25), Z(h.get("z1", 4.5)), X(h["x"] + .3), Z(h.get("z1", 4.5) - .06)], fill=(90, 90, 95), width=max(2, int(.03 * ppm)))
    if fa and c and "fondo" in capas:
        D = 6.5
        for l in sorted(fa["lados"], key=lambda t: -t["retiro"]):
            r = max(0, l["retiro"])
            k = D / (D + r)
            m = L / 2
            a, b_ = m + (l["de"] - m) * k, m + (l["a"] - m) * k
            al = (l["alto"] or 3.3)
            t = 2.08 + (al - 2.08) * k
            s = 2.08 + (0 - 2.08) * k
            caja(a, s, b_, t, c.get("color") or "blanco")
            cu = c.get("cubierta") or {}
            if cu.get("tipo") in ("teja", "mixta") and l["plantas"]:
                caja(a, t, b_, t + .75 * k, cu.get("color") or "teja_marron")
                caja(a, t + .75 * k, b_, t + .75 * k + .06, cu.get("remate") or "blanco")
        if c.get("plano") != "casa":
            for h in c.get("huecos") or []:
                if h.get("frente", "A") == frente:
                    caja(h["x"], h["z"], h["x"] + h["ancho"], h["z"] + h["alto"], (52, 58, 66))
            for h in c.get("chimeneas") or []:
                caja(h["x"], h.get("z1", 4) - 1.1, h["x"] + h.get("ancho", .6), h.get("z1", 4), h.get("color") or "blanco")
            for h in c.get("toldos") or []:
                caja(h["x"], h.get("z", 2.5) - .45, h["x"] + h.get("ancho", 2), h.get("z", 2.5), h.get("color") or "crema")
                for k in range(int(h.get("ancho", 2) / .24)) if h.get("rayas") else ():
                    caja(h["x"] + k * .24 + .12, h.get("z", 2.5) - .45, h["x"] + k * .24 + .24, h.get("z", 2.5), h["rayas"])

    def mata(g):
        col = oscuro(g.get("follaje") or VERDES.get(g["que"], "#4c6b35"), 1)
        a, b_, z, y = g["x"], g["x"] + g["ancho"], g["z0"], g["z1"]
        if g["que"] in ("washingtonia", "canaria", "palmito", "pindo", "excelsa"):
            m = (a + b_) / 2
            d.line([X(m), Z(z), X(m), Z(y - g["ancho"] * .3)], fill=(120, 98, 76), width=max(3, int((.5 if g["que"] == "canaria" else .28) * ppm)))
            for k in range(22):
                t = k / 22 * 6.283
                R = g["ancho"] / 2
                d.line([X(m), Z(y - R * .6), X(m + R * math.cos(t)), Z(y - R * .6 + R * .62 * math.sin(t))], fill=col, width=max(2, int(.07 * ppm)))
            return
        if g["que"] in ("seto", "cipres"):
            caja(a, z, b_, y, col)
        n = int(26 * max(.4, (b_ - a) * (y - z)))
        fl = FLORES.get(g.get("flor") or "")
        for k in range(n * 3):
            x, h = az.uniform(a, b_), az.uniform(z, y)
            r = az.uniform(.05, .17)
            u = az.uniform(.75, 1.25)
            if g["que"] not in ("seto", "cipres"):          # bordes redondeados
                e2 = ((x - (a + b_) / 2) / ((b_ - a) / 2)) ** 2 + ((h - (z + y) / 2) / ((y - z) / 2)) ** 2
                if e2 > 1.15:
                    continue
            if g.get("denso") and az.random() > .35 + .65 * g["denso"]:
                continue
            cc = oscuro(fl, u) if fl and az.random() < g.get("flores", .25) else tuple(min(255, int(v * u)) for v in col)
            d.ellipse([X(x) - r * ppm, Z(h) - r * ppm, X(x) + r * ppm, Z(h) + r * ppm], fill=cc)

    ve = [g for g in q.get("verde") or [] if not g.get("mapa")]          # las que van por su sitio en el mapa no salen en el alzado
    for g in ve if "detras" in capas else ():
        if g.get("fondo", 0) >= .25:
            mata(g)

    def lienzo(a, b_, z, y, que, col, w):
        """Lo que va encima de la base, o la hoja de una puerta."""
        cc = oscuro(col or "gris", 1)
        if w.get("forro") and que != "mixta":
            caja(a, z, b_, y, w["forro"])
            if w.get("forro_delante"):
                return
        if que in ("reja", "barrotes"):
            for k in range(int((b_ - a) / .12) + 1):
                x = a + k * .12
                d.line([X(x), Z(z), X(x), Z(y)], fill=cc, width=max(2, int(.02 * ppm)))
            for t in (z + .04, y - .06):
                d.line([X(a), Z(t), X(b_), Z(t)], fill=cc, width=max(2, int(.035 * ppm)))
        elif que == "celosia":
            caja(a, z, b_, y, (96, 100, 92))
            p = min(.25, y - z)
            for i in range(int((b_ - a) / p) + 1):
                for j in range(int((y - z) / p + .3)):
                    x, t = a + i * p, z + j * p
                    if min(b_, x + p) - x < .06 or min(y, t + p) - t < .06:
                        continue
                    an = max(2, int(.035 * ppm))
                    d.rectangle([X(x), Z(t + p), X(min(b_, x + p)), Z(t)], outline=cc, width=an)
                    for cx, cz, g0 in ((x, t, 270), (x + p, t, 180), (x + p, t + p, 90), (x, t + p, 0)):      # cuatro arcos: queda una estrella
                        d.arc([X(cx - p / 2), Z(cz + p / 2), X(cx + p / 2), Z(cz - p / 2)], g0, g0 + 90, fill=cc, width=an)
            d.rectangle([X(a), Z(y), X(b_), Z(z)], outline=cc, width=max(2, int(.04 * ppm)))
        elif que == "balaustrada":
            caja(a, z, b_, y, (86, 92, 84))
            for k in range(max(1, int((b_ - a) / .22))):
                x = a + (k + .5) * (b_ - a) / max(1, int((b_ - a) / .22))
                d.ellipse([X(x - .07), Z(z + (y - z) * .62), X(x + .07), Z(z + .05)], fill=cc)
                d.rectangle([X(x - .03), Z(y), X(x + .03), Z(z)], fill=cc)
            caja(a, y - .07, b_, y, cc)
            caja(a, z, b_, z + .05, cc)
        elif que == "malla":
            for k in range(int((b_ - a + y - z) / .1)):
                x = a + k * .1
                d.line([X(max(a, x - (y - z))), Z(min(y, z + x - a)), X(min(b_, x)), Z(max(z, z + x - b_))], fill=cc, width=1)
                d.line([X(max(a, x - (y - z))), Z(max(z, y - (x - a))), X(min(b_, x)), Z(min(y, y - (x - b_)))], fill=cc, width=1)
        elif que in ("brezo", "canizo", "madera"):
            caja(a, z, b_, y, cc)
            for k in range(int((b_ - a) / .05)):
                u = az.uniform(.75, 1.15)
                d.line([X(a + k * .05), Z(z), X(a + k * .05), Z(y)], fill=tuple(min(255, int(v * u)) for v in cc), width=2)
        elif que == "lamas":
            caja(a, z, b_, y, tuple(int(v * .55) for v in cc) if w.get("rendija") else cc)
            vert = w.get("vertical")
            n = int(((b_ - a) if vert else (y - z)) / .13)
            for k in range(n + 1):
                if (a if vert else z) + k * .13 > (b_ if vert else y) - .02:
                    continue
                if vert:
                    d.rectangle([X(a + k * .13), Z(y), X(min(b_, a + k * .13 + .10)), Z(z)], fill=cc, outline=tuple(int(v * .7) for v in cc))
                else:
                    d.rectangle([X(a), Z(min(y, z + k * .13 + .10)), X(b_), Z(z + k * .13)], fill=cc, outline=tuple(int(v * .7) for v in cc))
        elif que == "muro_calado":
            caja(a, z, b_, y, cc)
            for h in w.get("ventanas") or [{"x": a + .25, "ancho": b_ - a - .5, "z": z, "alto": y - z - .35}]:
                caja(h["x"], h.get("z", z), h["x"] + h["ancho"], h.get("z", z) + h["alto"], (92, 118, 96))
        elif que == "mixta":
            m = z + (w["chapa"] if w.get("chapa") else (y - z) * .5)
            if w.get("forro_hasta") and w.get("forro"):
                caja(a, m, b_, min(y, w["forro_hasta"]), w["forro"])
            lienzo(a, b_, m, y, "barrotes", col, {} if w.get("forro_hasta") else {"forro": w.get("forro")})
            caja(a, z, b_, m, w.get("color_chapa") or cc)
        else:                                               # chapa, cristal, lona
            caja(a, z, b_, y, cc)
            if que == "cristal":
                d.line([X(a), Z(z), X(b_), Z(y)], fill=(255, 255, 255, 90), width=3)

    def textura(a, b_, z, y, ac, col):
        cc = oscuro(col, 1)
        caja(a, z, b_, y, cc)
        k = tuple(int(v * .86) for v in cc)
        paso = {"bloque": (.4, .2), "ladrillo": (.25, .065), "aplacado": (.6, .3), "azulejo": (.2, .2), "mosaico": (.1, .1), "piedra": (.45, .25)}.get(ac)
        if paso:
            j = 0
            t = z
            while t < y:
                d.line([X(a), Z(t), X(b_), Z(t)], fill=k, width=1)
                x = a + (paso[0] / 2 if j % 2 and ac in ("bloque", "ladrillo", "piedra") else 0)
                while x < b_:
                    d.line([X(x), Z(t), X(x), Z(min(y, t + paso[1]))], fill=k, width=1)
                    x += paso[0]
                t += paso[1]
                j += 1
        elif ac in ("piedra_irregular", "lajas"):
            for _ in range(int(14 * (b_ - a) * (y - z)) + 4):
                x, t = az.uniform(a, b_), az.uniform(z, y)
                r, h = az.uniform(.1, .22), az.uniform(.04, .07) if ac == "lajas" else az.uniform(.08, .16)
                u = az.uniform(.75, 1.15)
                d.rectangle([X(max(a, x - r)), Z(min(y, t + h)), X(min(b_, x + r)), Z(max(z, t - h))], fill=tuple(min(255, int(v * u)) for v in cc), outline=k)

    for t in (q.get("tramos") or []) if "tapia" in capas else ():
        a, b_, al = t["de"], t["a"], t.get("alto") or 0
        que = t["que"]
        if que in ("hueco", "casa"):
            if que == "casa" and c:
                textura(a, b_, 0, 3, c.get("acabado"), c.get("color") or "blanco")
            continue
        if que == "seto":
            mata({"que": "seto", "x": a, "ancho": b_ - a, "z0": 0, "z1": al})
            continue
        if que in ("puerta", "cochera"):
            lado = al - (min(.28, (b_ - a) * .12) if t.get("arco") else 0)      # `alto` es lo mas alto del arco; los lados quedan mas bajos
            lienzo(a, b_, .03, lado, t.get("hoja"), t.get("color"), t)
            cc = oscuro(t.get("color") or "gris", 1)
            if t.get("arco"):
                n = 24
                sube = lambda k: lado + (al - lado) * math.sin(math.pi * k / n)
                if t.get("forro") and not t.get("forro_hasta"):
                    d.polygon([X(a), Z(lado)] + [c for k in range(n + 1) for c in (X(a + (b_ - a) * k / n), Z(sube(k)))] + [X(b_), Z(lado)], fill=oscuro(t["forro"], 1))
                d.line([c for k in range(n + 1) for c in (X(a + (b_ - a) * k / n), Z(sube(k)))], fill=cc, width=max(3, int(.05 * ppm)))
                for k in range(int((b_ - a) / .12)):
                    x = a + k * .12
                    d.line([X(x), Z(lado), X(x), Z(sube(n * (x - a) / (b_ - a)))], fill=cc, width=max(2, int(.02 * ppm)))
            if t.get("portada"):                          # la obra que cierra el hueco por arriba
                p_ = t["portada"]
                caja(a - .02, lado + .02, b_ + .02, p_["alto"], p_.get("color") or "blanco")
                if p_.get("forma") == "arco":
                    d.pieslice([X(a), Z(al + (b_ - a) * .28), X(b_), Z(lado - (b_ - a) * .28)], 180, 360, fill=(120, 126, 118))
                if p_.get("tejadillo"):
                    caja(a - .35, p_["alto"], b_ + .35, p_["alto"] + .2, p_["tejadillo"])
            h = int(t.get("hojas") or (2 if que == "cochera" and b_ - a > 2.2 else 1))
            for k in range(h + 1):
                x = a + (b_ - a) * k / h
                d.line([X(x), Z(.03), X(x), Z(lado if k in (0, h) else al)], fill=tuple(int(v * .8) for v in cc), width=max(3, int(.05 * ppm)))
        else:
            ba = t.get("base")
            col = t.get("color") or (ba or {}).get("color") or "blanco"
            if ba:
                textura(a, b_, 0, ba["alto"], ba.get("acabado") or t.get("acabado"), ba.get("color") or col)
                en = t.get("encima")
                en = en if isinstance(en, list) else [en] if en else []
                z = ba["alto"]
                for i, w in enumerate(en):
                    y = al if i == len(en) - 1 else z + (w.get("alto") or (al - z) / len(en))
                    lienzo(a, b_, z, y, w["que"], w.get("color"), w)
                    z = y
            else:
                textura(a, b_, 0, al, t.get("acabado"), col)
            if que == "pilar":
                d.rectangle([X(a), Z(al), X(b_), Z(0)], outline=tuple(int(v * .8) for v in oscuro(col, 1)), width=2)
        if t.get("panel"):
            caja(a + .05, t["panel"]["z0"], b_ - .05, t["panel"]["z1"], t["panel"]["color"])
        if t.get("zocalo"):
            textura(a, b_, 0, t["zocalo"]["alto"], t["zocalo"].get("acabado"), t["zocalo"].get("color") or "gris")
        if isinstance(t.get("albardilla"), str):
            za = (t.get("base") or {}).get("alto", al) if t.get("encima") else al
            caja(a - .03, za, b_ + .03, za + .06, t["albardilla"])
        if isinstance(t.get("tejadillo"), str):
            d.polygon([X(a - .1), Z(al), X(b_ + .1), Z(al), X(b_ - .02), Z(al + .28), X(a + .02), Z(al + .28)], fill=oscuro(t["tejadillo"], 1))
        re_ = t.get("remate")
        m = (a + b_) / 2
        cr = oscuro(t.get("color") or "blanco", .95)
        if re_ == "piramide":
            d.polygon([X(a - .05), Z(al), X(b_ + .05), Z(al), X(m), Z(al + .25)], fill=cr)
        elif re_ == "redondo":
            d.pieslice([X(a), Z(al + .1), X(b_), Z(al - .1)], 180, 360, fill=oscuro(t.get("color") or "blanco", 1), outline=tuple(int(v * .8) for v in cr))
        elif re_ in ("bola", "pina"):
            d.ellipse([X(m - .11), Z(al + (.24 if re_ == "bola" else .34)), X(m + .11), Z(al)], fill=cr)
        elif re_ == "tejadillo":
            d.polygon([X(a - .1), Z(al), X(b_ + .1), Z(al), X(m), Z(al + .22)], fill=oscuro("teja_naranja", 1))
    for g in (q.get("cosas") or []) if "tapia" in capas else ():
        w, h = g.get("ancho") or {"contador": .5, "farol": .2}.get(g["que"], .3), g.get("alto") or {"contador": .45, "farol": .35}.get(g["que"], .3)
        caja(g["x"], g["z"], g["x"] + w, g["z"] + h, g.get("color") or "gris")
        d.rectangle([X(g["x"]), Z(g["z"] + h), X(g["x"] + w), Z(g["z"])], outline=(60, 60, 60), width=1)
    for g in ve if "delante" in capas else ():
        if g.get("fondo", 0) < .25:
            mata(g)
    for m in range(0, int(L) + 1) if limites else ():
        d.line([X(m), Z(0), X(m), Z(-.08)], fill=(60, 60, 60), width=2)
    for x in (0, L) if limites else ():
        d.line([X(x), 0, X(x), H], fill=(255, 40, 40, 200), width=2)
    return im


def mira(ref, b, ancho=1500):
    """Foto arriba y dibujo abajo, para cada frente."""
    import alzado as A
    f = lee(ref)
    v = b[ref]
    trozos = []
    for fr in v["frentes"]:
        q = (f.get("frentes") or {}).get(fr["nombre"])
        if not fr["da"] or not q or q.get("sin_dato"):
            continue
        linea = q.get("linea") or fr["linea"]     # la tapia de verdad, si se ha medido: si no, la foto sale corrida
        L = math.dist(*linea)
        ppm = min(100, ancho / (L + 2))
        foto, info = A.alzado(*linea, ppm=ppm)
        dib = dibuja(f, fr["nombre"], L, ppm, fr=fr)
        w = max(dib.width, foto.width if foto else 0)
        r = Image.new("RGB", (w, (foto.height if foto else 0) + dib.height + 30), (20, 20, 20))
        ImageDraw.Draw(r).text((4, 4), "%s %s %s" % (ref[:7], fr["nombre"], f.get("calle", "")), font=fuente(19), fill=(255, 235, 130))
        if foto:
            r.paste(foto, (0, 28))
        r.paste(dib, (0, 30 + (foto.height if foto else 0)))
        trozos.append(r)
    return trozos


def junta(tr, salida, ancho=2300):
    filas, fila, w = [], [], 0
    for t in tr:
        if fila and w + t.width + 8 > ancho:
            filas.append(fila)
            fila, w = [], 0
        fila.append(t)
        w += t.width + 8
    if fila:
        filas.append(fila)
    W = max(sum(t.width + 8 for t in q) for q in filas)
    H = sum(max(t.height for t in q) + 8 for q in filas)
    im = Image.new("RGB", (W, H), (20, 20, 20))
    y = 0
    for q in filas:
        x = 0
        for t in q:
            im.paste(t, (x, y))
            x += t.width + 8
        y += max(t.height for t in q) + 8
    im.save(salida, quality=87)
    return im.size


if __name__ == "__main__":
    b = base()
    args = sys.argv[2:]
    sal = None
    if "--junta" in args:
        i = args.index("--junta")
        sal = args[i + 1]
        args = args[:i] + args[i + 2:]
    refs = [k for a in args for k in b if k.startswith(a)]
    tr = []
    for r in refs:
        try:
            f = lee(r)
        except (OSError, ValueError) as x:
            print(r, "NO SE LEE:", x)
            continue
        e = valida(f, b)
        print(r, "bien" if not e else "")
        for q in e:
            print("   ", q)
        if sys.argv[1] == "mira":
            t = mira(r, b)
            if sal:
                tr += t
            elif t:
                junta(t, os.path.join(red.RAIZ, "laminas", r + "_ficha.jpg"))
    if sal and tr:
        print(sal, junta(tr, sal))
