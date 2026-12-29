# -*- coding: utf-8 -*-
"""Que fotos a pie de calle hay de verdad en la zona. Pregunta por rectangulos grandes (kilometros enteros).

Uso: fuentes.py panoramax|kartaview|commons
"""
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo
import red

BAJ = os.path.join(red.RAIZ, "bajado", "fuentes")
KM = 1000
# Tres rectangulos, todos a kilometros enteros: 2x2 km, 5x5 km y 9x9 km.
RECT = {"2km": (692, 4187, 694, 4189), "5km": (690, 4185, 696, 4191), "9km": (689, 4183, 698, 4192)}


def wsen(nombre):
    x0, y0, x1, y1 = [k * KM for k in RECT[nombre]]
    return geo.rectangulo_km(x0, y0, x1, y1)


def panoramax():
    for r in RECT:
        w, s, e, n = wsen(r)
        url = f"https://api.panoramax.xyz/api/search?bbox={w:.5f},{s:.5f},{e:.5f},{n:.5f}&limit=1000"
        c, d = red.baja_json(url, os.path.join(BAJ, f"panoramax_{r}.json"))
        if not isinstance(d, dict):
            print(r, c, str(d)[:300])
            continue
        fs = d.get("features", [])
        anos = collections.Counter((f["properties"].get("datetime") or "")[:4] for f in fs)
        tipos = collections.Counter(str(f["properties"].get("pers:interior_orientation", {}).get("field_of_view")) for f in fs)
        print("panoramax", r, c, len(fs), dict(anos), dict(tipos))


def kartaview():
    for r in RECT:
        w, s, e, n = wsen(r)
        # API publica antigua (sin cuenta): recorridos dentro de un rectangulo.
        url = "https://api.openstreetcam.org/2.0/photo/?bbTopLeft=%.5f,%.5f&bbBottomRight=%.5f,%.5f&itemsPerPage=500&zoomLevel=18" % (n, w, s, e)
        c, d = red.baja_json(url, os.path.join(BAJ, f"kartaview_{r}.json"))
        if not isinstance(d, dict):
            print(r, c, str(d)[:300])
            continue
        dat = (d.get("result") or {}).get("data") or []
        anos = collections.Counter(str(p.get("shotDate") or p.get("dateAdded"))[:4] for p in dat)
        print("kartaview fotos", r, c, len(dat), dict(anos), d.get("status"))
        c, b, t = red.baja("https://api.openstreetcam.org/1.0/tracks/",
                           os.path.join(BAJ, f"kartaview_tracks_{r}.json"),
                           datos={"bbTopLeft": "%.5f,%.5f" % (n, w), "bbBottomRight": "%.5f,%.5f" % (s, e), "zoom": "15"})
        print("  tracks", c, t, b[:300])


def commons():
    for r in RECT:
        w, s, e, n = wsen(r)
        url = ("https://commons.wikimedia.org/w/api.php?action=query&list=geosearch&gsbbox=%.5f|%.5f|%.5f|%.5f"
               "&gslimit=500&gsnamespace=6&format=json" % (n, w, s, e))
        c, d = red.baja_json(url, os.path.join(BAJ, f"commons_{r}.json"))
        if not isinstance(d, dict) or "query" not in d:
            print(r, c, str(d)[:300])
            continue
        g = d["query"]["geosearch"]
        print("commons", r, c, len(g))
        if r == "9km":
            for x in g:
                print("   ", x["title"])


if __name__ == "__main__":
    for q in sys.argv[1:]:
        globals()[q]()
