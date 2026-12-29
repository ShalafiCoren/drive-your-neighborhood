# -*- coding: utf-8 -*-
"""Levanta unas teselas con el generador que hay en una carpeta, sin escribir en el mapa: dice la huella de cada fichero que habria escrito.

    python -I casas\\compara.py CARPETA tx_ty ...  [--guarda DESTINO]
"""
import hashlib
import importlib
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import sys
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ["BARRIO_DATOS"], os.environ["BARRIO_SALE"] = os.path.join(RAIZ, "datos"), os.path.join(RAIZ, "mundo", "teselas")
sys.stdout.reconfigure(encoding="utf-8")


def main():
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    a = sys.argv[1:]
    des = a[a.index("--guarda") + 1] if "--guarda" in a else None
    if des:
        i = a.index("--guarda")
        a = a[:i] + a[i + 2:]
        os.makedirs(des, exist_ok=True)
    car = os.path.abspath(a[0])
    sys.path[:0] = [car, _JUEGO + "/pipeline/lib", os.path.join(RAIZ, "mundo")]
    # los modulos de la carpeta creen estar en mundo\\: hay ficheros que se leen al lado del programa (a_mano.json, medianas.json…)
    import importlib.util
    for n in ("piezas", "fachadas", "moldes", "torres", "tapias", "casas", "haz_teselas"):
        f = os.path.join(car, n + ".py")
        f = f if os.path.isfile(f) else os.path.join(RAIZ, "mundo", n + ".py")
        if os.path.isfile(f):
            e = importlib.util.spec_from_file_location(n, f)
            m = importlib.util.module_from_spec(e)
            m.__file__ = os.path.join(RAIZ, "mundo", n + ".py")
            sys.modules[n] = m
            e.loader.exec_module(m)
    h = sys.modules["haz_teselas"]
    mios = os.path.join(RAIZ, "casas", "frentes")                         # mis tapias, si las hay, delante de las del mapa
    de0 = sys.modules["piezas"].lee_de
    def lee_de(c, t):
        return de0(mios if os.path.basename(c) == "frentes" and os.path.isfile(os.path.join(mios, "%d_%d.json" % t)) else c, t)
    for m in list(sys.modules.values()):
        if getattr(m, "lee_de", None) is de0:
            m.lee_de = lee_de

    def guarda(f, meta, A):
        q = os.path.join(des or RAIZ, os.path.basename(f)) + ("" if des else ".compara%d" % os.getpid())
        b = h.pack.write_pack(q, meta, A)
        with open(q, "rb") as g:
            print(os.path.basename(f), hashlib.sha256(g.read()).hexdigest()[:20], b, flush=True)
        if not des:
            os.remove(q)
        return b
    h.guarda = guarda
    Z = h.Terreno()
    for t in a[1:]:
        t0 = time.time()
        h.una(tuple(map(int, t.split("_"))), Z)
        print(t, "%.1f s" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
