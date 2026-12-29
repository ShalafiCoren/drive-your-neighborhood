# -*- coding: utf-8 -*-
"""Los letreros con el nombre de cada calle, como los de esta urbanizacion (datos\\zona.json, `letreros_calle`): chapa gris azulada con borde y letras blancas en un poste galvanizado. Los que estan medidos uno a uno (datos\\calles, `letrero_calle`) llevan su sitio, su color y su texto.

    python -I haz_letreros.py

Entra: datos\\red.json, calzadas y aceras. Sale: letreros\\letreros.webp (paginas de 2048 x 2048 una debajo de otra, 4 x 8 chapas cada una), letreros\\nombres.json ({nombre: [pagina, columna, fila]}) y letreros\\<tx>_<ty>.json ([[x, y, rumbo, nombre]…]): una chapa por calle y cruce, en la acera, a lo largo de su calle.
"""
import json
import math
import os
import sys
import unicodedata

import numpy as np
import shapely
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, unary_union

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS, SALE, L = os.path.join(os.path.dirname(AQUI), "datos"), os.path.join(AQUI, "letreros"), 250.
AZUL = (28, 44, 106)
TIPOS = ("calle", "avenida", "ronda", "plaza", "paseo", "camino", "carretera", "travesia", "travesía", "pasaje", "glorieta", "callejon", "callejón", "cuesta", "senda", "vereda", "urbanizacion", "urbanización", "rambla", "bulevar", "plazuela")


def pol(a):
    p = Polygon(a[0], [q for q in a[1:] if len(q) > 2])
    return p if p.is_valid else p.buffer(0)


def lee(capa, t):
    p = os.path.join(DATOS, capa, "%d_%d.json" % t)
    if not os.path.isfile(p):
        return []
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def fuente(alto):
    for n in ("ARIALNB.TTF", "arialbd.ttf"):
        pass
    return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", alto)


def renglon(texto, alto, ancho):
    """Una linea en mayusculas, ensanchada como la rotulacion de aqui, que no pase de `ancho`."""
    f = fuente(160)
    b = f.getbbox(texto)
    w, h = b[2] - b[0], b[3] - b[1]
    im = Image.new("L", (w + 8, h + 8), 0)
    ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), texto, font=f, fill=255)
    capital = f.getbbox("H")
    e = alto / (capital[3] - capital[1])
    x = min(e * 1.28, ancho / w)
    return im.resize((max(1, int(w * x)), max(1, int((h + 8) * e))), Image.LANCZOS), int((capital[1] - b[1] + 4) * e)


def rgb(h):
    return tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))


ESTILO = {"color": "#46505c", "borde": "#f0f0ee", "letra": "#f0f0ee"}


def sucia(im, sem):
    """Los anos al sol: el color no es parejo y chorrea un poco desde el borde."""
    r = np.random.default_rng(sem)
    a = np.asarray(im, float)
    g = np.asarray(Image.fromarray((r.random((6, 10)) * 255).astype("u1")).resize(im.size, Image.BICUBIC), float) / 255 - .5
    c = np.asarray(Image.fromarray((r.random((2, 90)) * 255).astype("u1")).resize(im.size, Image.BICUBIC), float) / 255 - .5
    return Image.fromarray(np.clip(a * (1 + .10 * g + .05 * c)[..., None], 0, 255).astype("u1"))


def chapa(nombre, W=512, H=240, estilo=None, texto=None):
    e = {**ESTILO, **(estilo or {})}
    FONDO, AZUL = rgb(e["color"]), rgb(e["letra"])
    im = Image.new("RGB", (W, H), FONDO)
    d = ImageDraw.Draw(im)
    n = nombre.upper()
    p = n.split(" ", 1)
    if isinstance(texto, str):                                           # «CALLE|NAVALCARNERO»
        texto = [t for t in texto.split("|") if t]
    if texto:
        l = [t.upper() for t in texto][:3]
    elif len(p) > 1 and p[0].lower() in TIPOS:
        l = [p[0], p[1]]
        if len(p[1]) > 15 and " " in p[1]:                               # tres lineas: el corte, por el medio
            w = p[1].split(" ")
            k = min(range(1, len(w)), key=lambda k: abs(len(" ".join(w[:k])) - len(" ".join(w[k:]))))
            l = [p[0] + " " + " ".join(w[:k]), " ".join(w[k:])] if len(p[0]) + len(" ".join(w[:k])) < 17 else [p[0], " ".join(w[:k]), " ".join(w[k:])]
    else:
        l = [n]
    a = {1: 74, 2: 66, 3: 50}[len(l)]
    paso = {1: 0, 2: 100, 3: 72}[len(l)]
    y0 = H / 2 - paso * (len(l) - 1) / 2
    for i, s in enumerate(l):
        t, base = renglon(s, a, W - 76 - (56 if i == 0 else 0))
        x = (W - t.width) / 2 + (28 if i == 0 and len(l) > 1 else 0)
        y = y0 + i * paso - a / 2
        im.paste(Image.new("RGB", t.size, AZUL), (int(x), int(y - base + a * 0)), t)
        if i == 0 and len(l) > 1 and not nombre.startswith("rotulo|"):    # el escudo, de lejos
            sx, sy = int(x) - 46, int(y) + 2
            d.polygon([(sx - 2, sy + 6), (sx + 36, sy + 6), (sx + 36, sy + 39), (sx + 17, sy + 61), (sx - 2, sy + 39)], fill=AZUL)
            d.polygon([(sx, sy + 8), (sx + 34, sy + 8), (sx + 34, sy + 38), (sx + 17, sy + 58), (sx, sy + 38)], fill=(70, 74, 120))
            d.rectangle([sx + 6, sy, sx + 28, sy + 7], fill=(176, 140, 60))
            d.rectangle([sx + 6, sy + 14, sx + 16, sy + 30], fill=(196, 60, 58))
            d.rectangle([sx + 18, sy + 14, sx + 28, sy + 30], fill=(220, 200, 120))
    d.rounded_rectangle([9, 9, W - 10, H - 10], 22, outline=rgb(e["borde"]), width=6)
    return sucia(im, sum(map(ord, nombre)))


def anuncio(dibujo, fondo, franja, ancho, alto):
    """Un anuncio inventado para una valla: dibujo sencillo y una palabra. Se dibuja en grande y se reduce. Los que van de pie salen tumbados (haz_teselas.anuncios les da la vuelta)."""
    de_pie = alto > ancho
    W, H = (int(2048 * ancho / alto), 2048) if de_pie else (2048, int(2048 * alto / ancho))
    im = Image.new("RGB", (W, H), rgb(fondo or "#e9eef2"))
    d = ImageDraw.Draw(im)
    claro = sum(rgb(fondo or "#e9eef2")) > 480
    tinta = (36, 52, 78) if claro else (250, 246, 238)

    def palabra(t, x0, y0, x1, y1, col):
        f = fuente(400)
        b = f.getbbox(t)
        e = min((x1 - x0) / (b[2] - b[0]), (y1 - y0) / (b[3] - b[1]))
        f = fuente(max(8, int(400 * e)))
        b = f.getbbox(t)
        d.text(((x0 + x1 - b[2] - b[0]) / 2, (y0 + y1 - b[3] - b[1]) / 2), t, font=f, fill=col)

    def bola(x, y, r, col):
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)
        d.ellipse([x - r * .62, y - r * .72, x - r * .1, y - r * .3], fill=tuple(min(255, int(q * 1.12) + 12) for q in col))

    if dibujo == "helados":
        for x, cc in ((.63, ((250, 236, 206), (240, 158, 170), (112, 66, 44))), (.86, ((178, 214, 160), (250, 236, 206), (232, 120, 90)))):
            x, r = W * x, H * .15
            for dx, dy, q in ((-.75, 0, 0), (.75, 0, 1), (0, -1.05, 2)):
                bola(x + r * dx, H * .42 + r * dy, r, cc[q])
            bola(x, H * .42 - r * 2.15, r * .24, (196, 30, 44))
            d.polygon([(x - r * 1.95, H * .47), (x + r * 1.95, H * .47), (x + r * .55, H * .80), (x - r * .55, H * .80)], fill=(236, 243, 246))
            d.polygon([(x - r * 1.75, H * .50), (x - r * 1.0, H * .50), (x - r * .25, H * .78), (x - r * .5, H * .78)], fill=(255, 255, 255))
            d.rectangle([x - r * .14, H * .80, x + r * .14, H * .90], fill=(222, 232, 236))
            d.ellipse([x - r * 1.0, H * .885, x + r * 1.0, H * .945], fill=(236, 243, 246))
        palabra("HELADOS", W * .05, H * .22, W * .47, H * .52, tinta)
        palabra("de los de siempre", W * .06, H * .58, W * .46, H * .74, (255, 214, 120))
    elif dibujo == "dentista":
        x, y, r = W / 2, H * .33, W * .27
        bl = (255, 255, 255)
        d.ellipse([x - r * 1.35, y - r * 1.35, x + r * 1.35, y + r * 1.35], fill=(150, 200, 224))
        d.ellipse([x - r * .95, y - r * .85, x + r * .12, y + r * .25], fill=bl)
        d.ellipse([x - r * .12, y - r * .85, x + r * .95, y + r * .25], fill=bl)
        d.rectangle([x - r * .5, y - r * .5, x + r * .5, y + r * .2], fill=bl)
        d.polygon([(x - r * .93, y - r * .25), (x + r * .93, y - r * .25), (x + r * .62, y + r * .95), (x + r * .34, y + r * .95), (x, y + r * .30), (x - r * .34, y + r * .95), (x - r * .62, y + r * .95)], fill=bl)
        d.arc([x - r * .5, y - r * .45, x + r * .5, y + r * .2], 20, 160, fill=(31, 111, 165), width=int(W * .016))
        for k in (-1, 1):
            bola(x + k * r * .32, y - r * .32, r * .08, (31, 80, 120))
        palabra("SONRÍE", W * .08, H * .60, W * .92, H * .72, (31, 111, 165))
        d.rectangle([0, H * .78, W, H], fill=rgb(franja or "#1f6fa5"))
        palabra("DENTISTA", W * .10, H * .84, W * .90, H * .94, (250, 250, 250))
    elif dibujo == "reloj":
        x, y, r = W * .28, H * .5, H * .33
        d.rectangle([x - r * .5, 0, x + r * .5, H], fill=(48, 50, 56))
        d.ellipse([x - r * 1.12, y - r * 1.12, x + r * 1.12, y + r * 1.12], fill=(196, 200, 204))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(24, 34, 56))
        for k in range(12):
            a = math.radians(k * 30)
            d.line([x + math.sin(a) * r * .80, y - math.cos(a) * r * .80, x + math.sin(a) * r * .94, y - math.cos(a) * r * .94], fill=(238, 238, 232), width=int(r * .05))
        for g_, l_, w_ in ((305, .5, .09), (60, .74, .06)):
            a = math.radians(g_)
            d.line([x, y, x + math.sin(a) * r * l_, y - math.cos(a) * r * l_], fill=(238, 238, 232), width=int(r * w_))
        palabra("A TU HORA", W * .56, H * .30, W * .95, H * .50, tinta)
        palabra("relojería", W * .60, H * .56, W * .92, H * .68, (206, 220, 236))
    else:                                                                # «casita» y lo que venga: una casa con su sol
        y = H * .62
        if franja:
            d.rectangle([0, y, W, H], fill=rgb(franja))
        bola(W * .85, H * .20, H * .10, (250, 210, 96))
        d.rectangle([W * .12, H * .34, W * .34, y], fill=(248, 244, 234))
        d.polygon([(W * .09, H * .35), (W * .23, H * .12), (W * .37, H * .35)], fill=(206, 122, 82))
        d.rectangle([W * .20, H * .44, W * .26, y], fill=(96, 70, 52))
        palabra("TU CASA", W * .42, H * .16, W * .78, H * .34, tinta)
        palabra("JUNTO AL MAR", W * .42, H * .39, W * .92, H * .52, tinta)
        palabra("pregunta aquí", W * .25, H * .70, W * .75, H * .88, (90, 60, 60) if franja and sum(rgb(franja)) > 480 else tinta)
    if de_pie:
        im = im.rotate(90, expand=True)
    return sucia(im.resize((512, 240), Image.LANCZOS), sum(map(ord, dibujo or "x")))


def vallas():
    """Las vallas de anuncios vistas: [(nombre en la lamina, dibujo, fondo, franja, ancho, alto)]."""
    s, d = {}, os.path.join(DATOS, "calles")
    for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if n.endswith(".json"):
            with open(os.path.join(d, n), encoding="utf-8") as f:
                j = json.load(f)
            for q in (j.get("cosas") or [] if isinstance(j, dict) else []):
                if q.get("que") == "valla_anuncio":
                    s["anuncio|%s|%s|%s" % (q.get("dibujo"), q.get("fondo"), q.get("franja"))] = (q.get("dibujo"), q.get("fondo"), q.get("franja"), float(q["ancho"]), float(q["alto"]))
    return s


def medidos():
    """Los letreros vistos en su sitio: [{x, y, rumbo (a donde mira), texto, placa, calle}]."""
    s, d = [], os.path.join(DATOS, "calles")
    for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if n.endswith(".json"):
            with open(os.path.join(d, n), encoding="utf-8") as f:
                j = json.load(f)
            s += [{**q, "calle": j.get("calle")} for q in (j.get("cosas") or [] if isinstance(j, dict) else []) if q.get("que") == "letrero_calle" and "x" in q]
    return s


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(SALE, exist_ok=True)
    with open(os.path.join(DATOS, "red.json"), encoding="utf-8") as f:
        R = json.load(f)
    hay = {tuple(map(int, n[:-5].split("_"))) for n in os.listdir(os.path.join(DATOS, "calzadas")) if n.endswith(".json")}
    en = {}
    for t in R["tramos"]:                                                # nombres que no son de calle
        if (t["nombre"] or "").lower() in ("rotonde", "rotonda", "glorieta", "sin nombre"):
            t["nombre"] = ""
    for i, t in enumerate(R["tramos"]):
        for q in (t["a"], t["b"]):
            en.setdefault(q, []).append(t)
    acera, calz = {}, {}

    def zona(d, capa, t):
        if t not in d:
            d[t] = unary_union([pol(q["poligono"]) for i in (-1, 0, 1) for j in (-1, 0, 1) for q in lee(capa, (t[0] + i, t[1] + j))] or [Polygon()])
            shapely.prepare(d[t])
        return d[t]
    sale, nombres, puestos, estilos = {}, {}, [], {}
    sin = lambda q: "".join(c for c in unicodedata.normalize("NFD", (q or "").lower()) if c.isalpha() or c == " ").strip()
    todas = {sin(t["nombre"]): t["nombre"] for t in R["tramos"] if t["nombre"]}
    for q in medidos():
        nombre = todas.get(sin(" ".join(q.get("texto") or [])), todas.get(sin(q["calle"]), q["calle"]))
        estilos[nombre] = (q.get("placa"), q.get("texto"))
        puestos.append((float(q["x"]), float(q["y"]), nombre))
        nombres.setdefault(nombre, len(nombres))
        sale.setdefault((math.floor(q["x"] / L), math.floor(q["y"] / L)), []).append([round(float(q["x"]), 2), round(float(q["y"]), 2), round((float(q.get("rumbo") or 0) - 90) % 360, 1), nombre, round(float(q.get("alto") or 2.65), 2)])
    for n, l in sorted(en.items()):
        x, y = R["nodos"][n]
        t = (math.floor(x / L), math.floor(y / L))
        if t not in hay or len({q["nombre"] for q in l if q["nombre"]}) < 2:
            continue
        A, C = zona(acera, "aceras", t), zona(calz, "calzadas", t)
        for nombre in sorted({q["nombre"] for q in l if q["nombre"]}):
            tr = max((q for q in l if q["nombre"] == nombre), key=lambda q: LineString(q["linea"]).length)
            ln = np.array(tr["linea"], float)
            if tr["b"] == n:
                ln = ln[::-1]
            otra = max([q["ancho"] for q in l if q["nombre"] != nombre] + [6])
            g = LineString(ln)
            if g.length < 8:
                continue
            p = np.array(g.interpolate(min(g.length * .6, otra / 2 + 3.2)).coords[0])
            q = np.array(g.interpolate(min(g.length, otra / 2 + 5.2)).coords[0])
            u = (q - p) / max(1e-6, np.hypot(*(q - p)))
            v = np.array([u[1], -u[0]])                                  # a la derecha de quien sale del cruce
            mejor = None
            for lado in (1, -1):
                for d in np.arange(tr["ancho"] / 2 - .5, tr["ancho"] / 2 + 6, .25):
                    c = p + v * lado * d
                    P = Point(c)
                    if A.contains(P) and C.distance(P) > .30:
                        s = d + (0 if lado == 1 else 1.2)
                        if mejor is None or s < mejor[0]:
                            mejor = (s, c)
                        break
            if mejor is None:
                continue
            c = mejor[1]
            if any(math.hypot(c[0] - a, c[1] - b) < (45 if m == nombre else 1.6) for a, b, m in puestos):
                continue
            puestos.append((c[0], c[1], nombre))
            nombres.setdefault(nombre, len(nombres))
            sale.setdefault((math.floor(c[0] / L), math.floor(c[1] / L)), []).append([round(float(c[0]), 2), round(float(c[1]), 2), round(math.degrees(math.atan2(u[0], u[1])), 1), nombre])
    for f_ in sorted(os.listdir(os.path.join(DATOS, "fichas"))):          # los rotulos de azulejo puestos en una tapia
        with open(os.path.join(DATOS, "fichas", f_), encoding="utf-8") as f:
            for q in [k for d in json.load(f).get("frentes") or [] for k in d.get("cosas") or [] if k.get("que") == "rotulo" and k.get("texto")]:
                n = "rotulo|%s|%s" % (q["texto"], q.get("color"))
                p = q["texto"].split(" ")
                m = min(range(1, len(p)), key=lambda k: abs(len(" ".join(p[:k])) - len(" ".join(p[k:])))) if len(p) > 1 else 1
                estilos[n] = ({"color": q.get("color") or "#2b3350", "borde": q.get("borde") or "#c9b98c", "letra": q.get("letra") or "#e9e2cc"}, [" ".join(k) for k in (p[:m], p[m:]) if k])
                nombres.setdefault(n, len(nombres))
    anuncios = vallas()
    for n in anuncios:
        nombres.setdefault(n, len(nombres))
    pag = max(1, math.ceil(len(nombres) / 32))
    de_sitios = 2                                                        # las dos primeras paginas son de los sitios (tu-barrio\\sitios\\lamina_0.png y lamina_1.png, de 2048 x 2048): su numero no cambia aunque haya mas calles
    im = Image.new("RGB", (2048, 2048 * (pag + de_sitios)), rgb(ESTILO["color"]))
    for k in range(de_sitios):
        f = os.path.join(os.path.dirname(AQUI), "sitios", "lamina_%d.png" % k)
        if os.path.isfile(f):
            im.paste(Image.open(f).convert("RGB").resize((2048, 2048)), (0, 2048 * k))
    sitio = {}
    for n, k in nombres.items():
        c, f, p = k % 4, k % 32 // 4, k // 32
        im.paste(anuncio(*anuncios[n]) if n in anuncios else chapa(n, estilo=estilos.get(n, (None, None))[0], texto=estilos.get(n, (None, None))[1]), (c * 512, (p + de_sitios) * 2048 + f * 256 + 8))
        sitio[n] = [p + de_sitios, c, f]
    im.save(os.path.join(SALE, "letreros.webp"), quality=90, method=4)
    with open(os.path.join(SALE, "nombres.json"), "w", encoding="utf-8") as f:
        json.dump({"paginas": pag + de_sitios, "nombres": sitio}, f, ensure_ascii=False)
    for t in hay:
        with open(os.path.join(SALE, "%d_%d.json" % t), "w", encoding="utf-8") as f:
            json.dump(sale.get(t, []), f, ensure_ascii=False)
    im.crop((0, 2048 * de_sitios, 2048, 2048 * de_sitios + 1024)).resize((1536, 768), Image.LANCZOS).save(os.path.join(SALE, "hoja.jpg"), quality=88)
    print("letreros: %d, calles: %d, paginas: %d" % (sum(map(len, sale.values())), len(nombres), pag))


if __name__ == "__main__":
    main()
