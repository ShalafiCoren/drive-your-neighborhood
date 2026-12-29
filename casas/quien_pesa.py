# -*- coding: utf-8 -*-
"""Quien gasta los vertices de una tesela: por funcion (la de mas adentro) y por material.   python -I casas\\quien_pesa.py CARPETA tx_ty ..."""
import collections, importlib.util, os, sys
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ["BARRIO_DATOS"], os.environ["BARRIO_SALE"] = os.path.join(RAIZ, "datos"), os.path.join(RAIZ, "mundo", "teselas")
sys.stdout.reconfigure(encoding="utf-8")
car = os.path.abspath(sys.argv[1])
sys.path[:0] = [car, _JUEGO + "/pipeline/lib", os.path.join(RAIZ, "mundo")]
for n in ("piezas", "fachadas", "moldes", "torres", "tapias", "casas", "haz_teselas"):
    f = os.path.join(car, n + ".py")
    f = f if os.path.isfile(f) else os.path.join(RAIZ, "mundo", n + ".py")
    if os.path.isfile(f):
        e = importlib.util.spec_from_file_location(n, f)
        m = importlib.util.module_from_spec(e)
        m.__file__ = os.path.join(RAIZ, "mundo", n + ".py")
        sys.modules[n] = m
        e.loader.exec_module(m)
h, piezas = sys.modules["haz_teselas"], sys.modules["piezas"]
G = collections.Counter()
MA = collections.Counter()
quad0, tris0 = piezas.Malla.quad, piezas.Malla.tris
AJENAS = {"_plano", "_tira", "_tapa", "quad", "tris", "caja", "prisma", "pano", "plano", "torneado", "bloque", "plancha", "<lambda>", "<listcomp>", "cara", "lomo"}


def dueno():
    f = sys._getframe(2)
    while f and f.f_code.co_name in AJENAS:
        f = f.f_back
    return f.f_code.co_name if f else "?"


def quad(self, a, b, c, d, uv, col, mat, *k, **kk):
    G[dueno()] += 4; MA[mat] += 4
    return quad0(self, a, b, c, d, uv, col, mat, *k, **kk)


def tris(self, P, T, n, uv, col, mat, *k, **kk):
    G[dueno()] += len(P); MA[mat] += len(P)
    return tris0(self, P, T, n, uv, col, mat, *k, **kk)


piezas.Malla.quad, piezas.Malla.tris = quad, tris
h.guarda = lambda f, meta, A: sum(v.nbytes for v in A.values())
Z = h.Terreno()
NOM = {getattr(piezas, k): k for k in "ENLUCIDO LISO CRISTAL TEJA AZOTEA PERSIANA MADERA HIERRO HORMIGON LADRILLO PIEDRA HOJA TELA MAMPUESTO LAJA BLOQUE LETRERO APLACADO VISTO TABLAS REJA CELOSIA BALAUSTRE MALLA CANIZO LAMAS CHAPA CHAPA_REJA ADORNO".split()}
for t in sys.argv[2:]:
    G.clear(); MA.clear()
    h.una(tuple(map(int, t.split("_"))), Z)
    tot = sum(G.values())
    print("== %s: %d vertices, %.1f MB" % (t, tot, tot * 32 / 1e6))
    print("   por funcion:", ", ".join("%s %.0f%%" % (k, 100 * v / tot) for k, v in G.most_common(16)))
    print("   por material:", ", ".join("%s %.0f%%" % (NOM.get(k, k), 100 * v / tot) for k, v in MA.most_common(14)))
