# -*- coding: utf-8 -*-
"""Las fotos libres de Wikimedia Commons de la zona: por rectangulos de 3 km enteros y por categorias de los dos municipios (publicas, sin cuenta).
Sirven para mirar como es un sitio (iglesias, molinos, paseo, base): cada una con su autor y su licencia. No van al juego.

Uso: commons.py indice                         -> miradas/bajado/commons/indice.json  (titulo, sitio, fecha, licencia, autor, categorias, direccion)
     commons.py baja TEXTO [TEXTO…] [mas=40]   baja las que lleven ese texto en el titulo o en una categoria, a 1600 px
"""
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo
import red
from pyproj import Transformer

BAJ = os.path.join(red.RAIZ, "bajado", "commons")
API = "https://commons.wikimedia.org/w/api.php?format=json&action=query&"
T = Transformer.from_crs(4326, 25830, always_xy=True)
CATS = ["San Pedro del Pinatar", "San Javier (Murcia)", "San Javier, Murcia", "Santiago de la Ribera", "Lo Pagán", "Academia General del Aire", "San Javier Air Base", "Murcia-San Javier Airport",
        "Salinas y Arenales de San Pedro del Pinatar", "Regional park of Salinas y Arenales de San Pedro del Pinatar", "Mar Menor"]


def pide(q, nombre):
    c, d = red.baja_json(API + q, os.path.join(BAJ, "pedido", nombre + ".json"))
    return d if isinstance(d, dict) else {}


def indice():
    ti = {}
    for e in range(689, 698, 3):
        for n in range(4183, 4192, 3):
            w, s, o, no = geo.rectangulo_km(e * 1000, n * 1000, (e + 3) * 1000, (n + 3) * 1000)
            d = pide("list=geosearch&gsbbox=%.5f|%.5f|%.5f|%.5f&gslimit=500&gsnamespace=6" % (no, w, s, o), "geo_%d_%d" % (e, n))
            for g in (d.get("query") or {}).get("geosearch") or []:
                x, y = T.transform(g["lon"], g["lat"])
                ti.setdefault(g["title"], {"cats": []})["sitio"] = [round(x - 693000, 1), round(y - 4188000, 1)]
    cola, vistas = [(c, 0) for c in CATS], set()
    while cola:
        c, h = cola.pop(0)
        if c in vistas or len(vistas) > 90:
            continue
        vistas.add(c)
        nom = re.sub(r"[^A-Za-z0-9]+", "_", c)[:70]
        d = pide("list=categorymembers&cmtitle=%s&cmlimit=500&cmtype=file|subcat" % urllib.parse.quote("Category:" + c), "cat_" + nom)
        for g in (d.get("query") or {}).get("categorymembers") or []:
            if g["title"].startswith("Category:"):
                if h < 3 and not re.search(r"People|Personas|maps|Maps|Flags|Coats|births|alumni|aircraft at|squadron|Aves|Birds|Fauna|Flora", g["title"]):
                    cola.append((g["title"][9:], h + 1))
            elif c != "Mar Menor" or h:
                ti.setdefault(g["title"], {"cats": []})["cats"].append(c)
    print(len(vistas), "categorias:", sorted(vistas))
    l = sorted(t for t in ti if re.search(r"\.(jpe?g|png|webp)$", t, re.I))
    for i in range(0, len(l), 40):
        d = pide("prop=imageinfo|coordinates&iiprop=url|extmetadata|size&iiurlwidth=1600&titles=" + urllib.parse.quote("|".join(l[i:i + 40])), "info_%03d_%s" % (i, abs(hash(l[i])) % 10 ** 6))
        for p in ((d.get("query") or {}).get("pages") or {}).values():
            if not p.get("imageinfo"):
                continue
            f = p["imageinfo"][0]
            m = f.get("extmetadata") or {}
            v = lambda k: re.sub(r"<[^>]+>", "", (m.get(k) or {}).get("value") or "").strip()
            q = ti[p["title"]]
            q.update(url=f.get("thumburl") or f["url"], ancho=f.get("width"), alto=f.get("height"), licencia=v("LicenseShortName"), fecha=v("DateTimeOriginal")[:10], dice=v("ImageDescription")[:240])
            if p.get("coordinates") and "sitio" not in q:
                x, y = T.transform(p["coordinates"][0]["lon"], p["coordinates"][0]["lat"])
                q["sitio"] = [round(x - 693000, 1), round(y - 4188000, 1)]
    ti = {k: v for k, v in ti.items() if v.get("url")}
    json.dump(ti, open(os.path.join(BAJ, "indice.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(ti), "fotos")


def baja(textos, tope):
    ti = json.load(open(os.path.join(BAJ, "indice.json"), encoding="utf-8"))
    n = 0
    for t, q in sorted(ti.items()):
        if any(x.lower() in (t + " " + " ".join(q["cats"])).lower() for x in textos) and n < tope:
            d = os.path.join(BAJ, "fotos", re.sub(r'[\\/:*?"<>|]', "_", t[5:]))
            if not os.path.isfile(d):
                red.baja(q["url"], d)
            n += 1
            print(d, q.get("sitio"), q["fecha"], q["licencia"])


if __name__ == "__main__":
    a = [x for x in sys.argv[2:] if not x.startswith("mas=")]
    m = next((int(x[4:]) for x in sys.argv[2:] if x.startswith("mas=")), 40)
    indice() if sys.argv[1] == "indice" else baja(a, m)
