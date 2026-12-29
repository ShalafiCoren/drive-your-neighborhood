# -*- coding: utf-8 -*-
"""Pasa el GML del Catastro a tablas limpias en metros locales, solo lo que cae en el rectángulo entero.

Sale `bajado\\limpio\\catastro.pkl` con: edificios, partes, otras (piscinas), parcelas, direcciones.
Uso: python -I lee_catastro.py 30035 30036
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pickle
import zipfile
import comun as c
from lxml import etree
import shapely
from shapely.geometry import Polygon, MultiPolygon, Point, box

SALE = "catastro.pkl"
if "--sale" in sys.argv:                                    # un municipio de más, aparte: python -I lee_catastro.py 03142 --sale catastro_03.pkl
    i_ = sys.argv.index("--sale")
    SALE = sys.argv.pop(i_ + 1)
    sys.argv.pop(i_)
X0, Y0, X1, Y1 = c.R3
CAJA = box(X0 - c.E0, Y0 - c.N0, X1 - c.E0, Y1 - c.N0)


def corto(t):
    return t.rsplit("}", 1)[-1]


def anillo(e):
    v = [float(n) for n in (e.text or "").split()]
    return [(v[k] - c.E0, v[k + 1] - c.N0) for k in range(0, len(v) - 1, 2)]


def poligonos(el):
    """Los polígonos de un elemento GML (PolygonPatch o Polygon), con sus agujeros."""
    r = []
    for p in el.iter():
        if corto(p.tag) in ("PolygonPatch", "Polygon") if isinstance(p.tag, str) else False:
            fuera, dentro = None, []
            for h in p:
                if corto(h.tag) not in ("exterior", "interior"):
                    continue
                for q in h.iter():
                    if isinstance(q.tag, str) and corto(q.tag) in ("posList",):
                        a = anillo(q)
                        if len(a) >= 4:
                            if corto(h.tag) == "exterior":
                                fuera = a
                            else:
                                dentro.append(a)
            if fuera:
                g = Polygon(fuera, dentro)
                if not g.is_valid:
                    g = shapely.make_valid(g)
                if g.geom_type == "Polygon":
                    r.append(g)
                elif hasattr(g, "geoms"):
                    r += [x for x in g.geoms if x.geom_type == "Polygon" and x.area > 0.05]
    return r


def texto(el, nombre):
    for p in el.iter():
        if isinstance(p.tag, str) and corto(p.tag) == nombre and p.text and p.text.strip():
            return p.text.strip()
    return None


def cosas(z, fichero, tipos):
    with z.open(fichero) as f:
        for _, el in etree.iterparse(f, events=("end",), huge_tree=True):
            if isinstance(el.tag, str) and corto(el.tag) in tipos:
                yield el
                el.clear()
                while el.getprevious() is not None:
                    del el.getparent()[0]


s = {"edificios": {}, "partes": {}, "otras": [], "parcelas": {}, "direcciones": []}
for mun in sys.argv[1:]:
    z = zipfile.ZipFile(os.path.join(c.BAJADO, "catastro", mun + "_bu.zip"))
    for n in z.namelist():
        b = n.lower()
        if b.endswith("building.gml"):
            for el in cosas(z, n, ("Building",)):
                g = [p for p in poligonos(el) if p.intersects(CAJA)]
                if not g:
                    continue
                ref = texto(el, "localId")
                fecha = texto(el, "beginning")
                enlace = None
                for p in el.iter():
                    if isinstance(p.tag, str) and corto(p.tag) == "documentLink" and p.text:
                        enlace = p.text.strip()
                uso = texto(el, "currentUse")
                s["edificios"][ref] = {"ref": ref, "mun": mun, "ano": int(fecha[:4]) if fecha and fecha[:4].isdigit() else None, "uso": uso, "estado": texto(el, "conditionOfConstruction"),
                                       "viviendas": texto(el, "numberOfDwellings"), "unidades": texto(el, "numberOfBuildingUnits"), "superficie": texto(el, "value"),
                                       "foto": enlace, "g": MultiPolygon(g) if len(g) > 1 else g[0]}
        elif b.endswith("buildingpart.gml"):
            for el in cosas(z, n, ("BuildingPart",)):
                g = [p for p in poligonos(el) if p.intersects(CAJA)]
                if not g:
                    continue
                i = texto(el, "localId")
                a, d = texto(el, "numberOfFloorsAboveGround"), texto(el, "numberOfFloorsBelowGround")
                s["partes"].setdefault(i.split("_")[0], []).append({"id": i, "plantas": int(a or 0), "bajo": int(d or 0), "g": g[0] if len(g) == 1 else MultiPolygon(g)})
        elif b.endswith("otherconstruction.gml"):
            for el in cosas(z, n, ("OtherConstruction",)):
                for p in poligonos(el):
                    if p.intersects(CAJA):
                        s["otras"].append({"id": texto(el, "localId"), "tipo": texto(el, "constructionNature"), "g": p})
    z = zipfile.ZipFile(os.path.join(c.BAJADO, "catastro", mun + "_cp.zip"))
    for n in z.namelist():
        if n.lower().endswith("cadastralparcel.gml"):
            for el in cosas(z, n, ("CadastralParcel",)):
                g = [p for p in poligonos(el) if p.intersects(CAJA)]
                if g:
                    ref = texto(el, "nationalCadastralReference") or texto(el, "localId")
                    s["parcelas"][ref] = {"ref": ref, "mun": mun, "area": float(texto(el, "areaValue") or 0), "num": texto(el, "label"), "g": MultiPolygon(g) if len(g) > 1 else g[0]}
    z = zipfile.ZipFile(os.path.join(c.BAJADO, "catastro", mun + "_ad.zip"))
    vias, dirs = {}, []
    XL = "{http://www.w3.org/1999/xlink}href"
    for n in z.namelist():
        if not n.lower().endswith(".gml"):
            continue
        for el in cosas(z, n, ("Address", "ThoroughfareName")):
            if corto(el.tag) == "ThoroughfareName":
                gid = next((v for k, v in el.attrib.items() if k.endswith("}id") or k == "id"), None)
                vias[gid] = texto(el, "text")
            else:
                pos = texto(el, "pos")
                if not pos:
                    continue
                e, no = [float(v) for v in pos.split()[:2]]
                if not (X0 <= e <= X1 and Y0 <= no <= Y1):
                    continue
                num = None
                for p in el.iter():
                    if isinstance(p.tag, str) and corto(p.tag) == "LocatorDesignator":
                        num = texto(p, "designator") or num
                esp = None
                comp = []
                for p in el.iter():
                    if isinstance(p.tag, str) and corto(p.tag) == "component":
                        comp.append(p.attrib.get(XL, ""))
                    if isinstance(p.tag, str) and corto(p.tag) == "specification":
                        esp = (p.attrib.get(XL, "") or p.text or "").rsplit("/", 1)[-1]
                dirs.append({"id": texto(el, "localId"), "num": num, "comp": comp, "esp": esp, "x": e - c.E0, "y": no - c.N0, "mun": mun})
    for d in dirs:
        d["calle"] = next((vias[k.lstrip("#")] for k in d.pop("comp") if k.lstrip("#") in vias), None)
        s["direcciones"].append(d)
    print(mun, {k: len(v) for k, v in s.items()}, len(vias), "calles", flush=True)

os.makedirs(os.path.join(c.BAJADO, "limpio"), exist_ok=True)
with open(os.path.join(c.BAJADO, "limpio", SALE + ".parte"), "wb") as f:
    pickle.dump(s, f, protocol=5)
os.replace(os.path.join(c.BAJADO, "limpio", SALE + ".parte"), os.path.join(c.BAJADO, "limpio", SALE))
print("ejemplo edificio", next(iter(s["edificios"].values())))
print("ejemplo parte", next(iter(s["partes"].items())))
print("ejemplo parcela", next(iter(s["parcelas"].values())))
print("ejemplo dirección", s["direcciones"][:3])
