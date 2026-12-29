# -*- coding: utf-8 -*-
"""Baja una capa de ArcGIS (FeatureServer) por cuadros de 1 km y la junta en un GeoJSON sin repetidos.

    python -I baja_capa.py CAPA_URL CARPETA SALIDA.geojson E0 N0 E1 N1 CAMPO_ID campo,campo,...

Cada cuadro se pide entero, con páginas, y se guarda. Se cuenta antes cuántas entidades hay y se comprueba que llegan todas.
"""
import json
import os
import sys
import time
from urllib.parse import urlencode

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red                                                                        # noqa: E402


def pide_json(url, params):
    for v in range(5):
        e, h, b = red.pide(url + "?" + urlencode(params), espera=120)
        if e == 200 and b[:1] == b"{":
            d = json.loads(b)
            if "error" not in d:
                return d
            print("   ", d["error"], flush=True)
        else:
            print("   estado", e, b[:120], flush=True)
        time.sleep(4 * (v + 1))
    raise SystemExit("no contesta: " + url)


def main(url, carpeta, salida, e0, n0, e1, n1, campo_id, campos):
    e0, n0, e1, n1 = (int(float(v)) for v in (e0, n0, e1, n1))
    os.makedirs(carpeta, exist_ok=True)
    todo, total, esperadas = {}, 0, 0
    for N in range(n0, n1, 1000):
        for E in range(e0, e1, 1000):
            f = os.path.join(carpeta, "%d_%d.json" % (E // 1000, N // 1000))
            if not os.path.exists(f):
                base = dict(where="1=1", geometry="%d,%d,%d,%d" % (E, N, E + 1000, N + 1000), geometryType="esriGeometryEnvelope", inSR=25830,
                            spatialRel="esriSpatialRelIntersects", f="json")
                n = pide_json(url + "/query", dict(base, returnCountOnly="true"))["count"]
                sale, k = [], 0
                while k < n:
                    d = pide_json(url + "/query", dict(base, outFields=campos, returnGeometry="true", outSR=25830, orderByFields=campo_id,
                                                       resultOffset=k, resultRecordCount=2000, geometryPrecision=2))
                    if not d["features"]:
                        break
                    sale += d["features"]
                    k += len(d["features"])
                if len(sale) != n:
                    print("  OJO %d_%d: esperaba %d y han llegado %d" % (E // 1000, N // 1000, n, len(sale)), flush=True)
                json.dump(dict(n=n, features=sale), open(f, "w", encoding="utf-8"), ensure_ascii=False)
            d = json.load(open(f, encoding="utf-8"))
            esperadas += d["n"]
            total += len(d["features"])
            for x in d["features"]:
                todo[x["attributes"][campo_id]] = x
        print("fila %d: llevo %d entidades distintas" % (N // 1000, len(todo)), flush=True)

    def geo(x):
        g = x.get("geometry") or {}
        if "rings" in g:
            # ArcGIS: exterior horario, huecos antihorario. Se dejan tal cual, agrupando huecos con su exterior por orden.
            pol = []
            for a in g["rings"]:
                s = sum((q[0] - p[0]) * (q[1] + p[1]) for p, q in zip(a, a[1:]))
                (pol.append([a]) if s > 0 or not pol else pol[-1].append(a))
            return dict(type="MultiPolygon", coordinates=pol)
        if "x" in g:
            return dict(type="Point", coordinates=[g["x"], g["y"]])
    fc = dict(type="FeatureCollection", crs=dict(type="name", properties=dict(name="urn:ogc:def:crs:EPSG::25830")),
              features=[dict(type="Feature", properties=x["attributes"], geometry=geo(x)) for x in todo.values()])
    json.dump(fc, open(salida, "w", encoding="utf-8"), ensure_ascii=False)
    print("FIN: %d distintas (%d pedidas, %d esperadas con repetidas en los bordes) -> %s, %.1f MB" % (len(todo), total, esperadas, salida, os.path.getsize(salida) / 1e6))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main(*sys.argv[1:10])
