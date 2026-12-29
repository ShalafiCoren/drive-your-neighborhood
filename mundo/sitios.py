# -*- coding: utf-8 -*-
"""Los sitios que cualquiera de aquí reconoce (el avión, las iglesias, las torres…), hechos a mano uno a uno en ..\\sitios\\guiones. Solo los lee; lo escribe barrio-sitios.

haz_teselas.py llama a tres cosas:
    sitios.sobra(ref)                   True si el edificio de esa finca lo levanta un sitio: aquí no se pinta su caja del Catastro
    sitios.pon(M, F, Q, Z, t, G)        mete en las mallas de la tesela t los sitios cuyo centro cae en ella (M de cerca, F de lejos, Q calado, G suelo)
    sitios.siembra(V, Z, t)             después de plantar: quita las plantas que caen dentro de un sitio y pone las suyas
y vieja(t) mira sitios.fecha(t), para rehacer la tesela cuando cambia un sitio.

Cada sitio son dos ficheros en ..\\sitios\\hechos:
    <id>.npz    por clase (casas, lejos, calado, suelo): _P metros del mapa en x, y, y z desde el suelo del sitio; _N, _U, _C, _E, _T
    <id>.json   sitio [x, y]; suelo [x, y] = punto del terreno donde z vale 0; sustituye [refs]; quita [polígonos]; choca [{poligono, alto}]; plantas [[x, y, alto, copa, especie, z]]
"""
import json
import math
import os

import numpy as np
import shapely
from shapely.geometry import Point, Polygon

AQUI = os.path.dirname(os.path.abspath(__file__))
HECHOS = os.environ.get("SITIOS_HECHOS") or os.path.join(os.path.dirname(AQUI), "sitios", "hechos")       # SITIOS_HECHOS: solo para las pruebas de barrio-sitios
L = 250.
_c = {}


def todos():
    """{id: ficha}. Se vuelve a leer solo si ha cambiado algo en la carpeta."""
    if not os.path.isdir(HECHOS):
        return {}
    f = {n: os.path.getmtime(os.path.join(HECHOS, n)) for n in os.listdir(HECHOS) if n.endswith(".json")}
    if _c.get("f") != f:
        l = {}
        for n in sorted(f):
            with open(os.path.join(HECHOS, n), encoding="utf-8") as h:
                l[n[:-5]] = json.load(h)
        _c.update(f=f, l=l, sobra={r for s in l.values() for r in s.get("sustituye") or []})
    return _c["l"]


def tesela_de(s):
    return math.floor(s["sitio"][0] / L), math.floor(s["sitio"][1] / L)


def sobra(ref):
    todos()
    return ref in _c.get("sobra", ())


def sin_tapia(ref):
    """True si la tapia de esa finca la levanta el sitio (o no la hay): `sin_tapia` del sitio, lista de refs. Para tapias.py."""
    r = str(ref)[:14]
    return any(r in (s.get("sin_tapia") or ()) for s in todos().values())


def sin_vecino(linea):
    """True si esa tapia entre vecinos va pegada (a menos de 2,5 m) a lo que levanta un sitio con `sin_tapia`. Para tapias.py."""
    l = shapely.LineString([p[:2] for p in linea])
    for s in todos().values():
        if s.get("sin_tapia") and l.length > 0:
            g = shapely.union_all([Polygon(q["poligono"]).buffer(2.5) for q in s.get("choca") or []])
            if g.intersection(l).length > .6 * l.length:
                return True
    return False


def fecha(t):
    """Cuándo cambió por última vez un sitio que toca la tesela t (0 si no hay)."""
    m = 0
    for i, s in todos().items():
        if tesela_de(s) == tuple(t) or any(_toca(q, t) for q in s.get("quita") or []):
            m = max(m, *(os.path.getmtime(os.path.join(HECHOS, i + e)) for e in (".json", ".npz")))
    return m


def _toca(q, t):
    x, y = [p[0] for p in q], [p[1] for p in q]
    return max(x) > t[0] * L and min(x) < t[0] * L + L and max(y) > t[1] * L and min(y) < t[1] * L + L


def altura(Z, s):
    x, y = s["suelo"]
    return float(np.asarray(Z(np.array([x]), np.array([y]))).ravel()[0])


def carga(i, z=0.):
    """{clase: (P, N, U, C, E, T)} de un sitio, ya a su altura. Vale para quien tenga sus propias mallas (barrio-lejos)."""
    with np.load(os.path.join(HECHOS, i + ".npz")) as d:
        r = {}
        for k in ("casas", "lejos", "calado", "suelo"):
            if k + "_P" in d:
                P = d[k + "_P"].astype(float)
                P[:, 2] += z
                r[k] = (P, *(d[k + "_" + a] for a in "NUCET"))
        return r


def _mete(M, q):
    P, N, U, C, E, T = q
    M.P += [tuple(v) for v in P.tolist()]
    M.N += [tuple(v) for v in N.tolist()]
    M.U += [tuple(v) for v in U.tolist()]
    M.C += [tuple(v) for v in C.tolist()]
    M.E += [tuple(v) for v in E.tolist()]
    M.T += [tuple(v) for v in (T.astype(np.int64) + M.n).tolist()]
    M.n += len(P)


def pon(M, F, Q, Z, t, G=None):
    for i, s in todos().items():
        if tesela_de(s) != tuple(t):
            continue
        for k, q in carga(i, altura(Z, s)).items():
            m = {"casas": M, "lejos": F, "calado": Q, "suelo": G}[k]
            if m is not None:
                _mete(m, q)


def siembra(V, Z, t, especies=None):
    """V: ocho números por planta (x, y, z, alto, ancho, rumbo, especie, tono), en una lista seguida."""
    ver = [s for s in todos().values() if s.get("quita") or s.get("plantas")]
    if not ver:
        return
    if especies is None:
        import verdes
        especies = verdes.ESPECIES
    w = np.array(V, float).reshape(-1, 8)
    for s in ver:
        for q in s.get("quita") or []:
            if len(w) and _toca(q, t):
                w = w[~shapely.contains_xy(Polygon(q).buffer(.2), w[:, 0], w[:, 1])]
    V[:] = w.ravel().tolist()
    for i, s in todos().items():
        l = [p for p in s.get("plantas") or [] if (math.floor(p[0] / L), math.floor(p[1] / L)) == tuple(t)]
        z0 = altura(Z, s) if l else 0.
        for x, y, alto, copa, nombre, *z in l:
            e = especies.get(nombre)
            if e:
                u = math.fmod(abs(math.sin(x * 12.9898 + y * 78.233) * 43758.5453), 1.)
                h = z0 + z[0] if z else float(np.asarray(Z(np.array([x]), np.array([y]))).ravel()[0])
                V += (x, y, h, min(e["max"], max(e["min"], alto)), copa, u * 6.283, e["n"], math.fmod(u * 7.31, 1.))


def dentro(x, y):
    """¿Cae ese punto en un sitio? Para no poner ahí coches, farolas ni gente."""
    p = Point(x, y)
    return any(Polygon(q).contains(p) for s in todos().values() for q in s.get("quita") or [])


def choques():
    """[(polígono, alto)] de todos los sitios, para haz_suelo.py."""
    return [(q["poligono"], q["alto"]) for s in todos().values() for q in s.get("choca") or []]
