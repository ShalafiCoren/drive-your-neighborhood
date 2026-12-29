# -*- coding: utf-8 -*-
"""Lo que comparten todos los guiones de datos: el origen, las teselas, dónde va cada cosa y cómo se baja sin pedir dos veces.

El 0,0 es la esquina de un kilómetro UTM entero (EPSG:25830). X este, Y norte, Z arriba, en metros.
A los servidores se les piden rectángulos alineados a kilómetros enteros, nunca un punto.
"""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENCV_FOR_THREADS_NUM"):
    os.environ.setdefault(_k, "4")
import ctypes
ctypes.windll.kernel32.GetCurrentProcess.restype = ctypes.c_void_p
ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(ctypes.windll.kernel32.GetCurrentProcess()), 0x4000)   # prioridad baja: el PC se está usando
import hashlib
import json
import math
import time
import urllib.error
import urllib.request

CASA = _RAIZ
BAJADO = os.path.join(CASA, "bajado")
DATOS = os.path.join(CASA, "datos")
MIRAR = os.path.join(CASA, "comprobar")
EPSG = 25830
E0, N0 = 693000, 4188000                       # el origen: un kilómetro entero
LADO = 250                                     # tesela, en metros
R1 = (692000, 4187000, 694000, 4189000)        # paso 1: 2 x 2 km
R3 = (689000, 4183000, 698000, 4192000)        # el rectángulo entero: 9 x 9 km
QUIEN = "mapa-local/1.0"


def local(e, n):
    return e - E0, n - N0


def tesela(x, y):
    return math.floor(x / LADO), math.floor(y / LADO)


def nombre(i, j):
    return "%d_%d" % (i, j)


# el mapa: las 36 teselas de siempre (-2_-4 a 3_1) y las 14 que llegan hasta el mar. De la rejilla -2_-5 a 5_1 no se hacen estas seis
FUERA = {(-2, -5), (-1, -5), (4, 0), (5, 0), (4, 1), (5, 1)}
VIEJAS = {(i, j) for i in range(-2, 4) for j in range(-4, 2)}


def teselas(tx0, ty0, tx1, ty1):
    return [(i, j) for i in range(tx0, tx1 + 1) for j in range(ty0, ty1 + 1) if (i, j) not in FUERA]


_ultima = {}


def baja(url, destino, datos=None, pausa=1.0, tope=180, cabeceras=None, minimo=1, vale=None, intentos=4, metodo=None):
    """Baja una dirección a un fichero. Si ya está, no la pide. `vale(bytes)` dice si lo que ha llegado sirve."""
    if os.path.exists(destino) and os.path.getsize(destino) >= minimo:
        return destino
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    sitio = url.split("/")[2]
    for v in range(intentos):
        falta = pausa - (time.time() - _ultima.get(sitio, 0))
        if falta > 0:
            time.sleep(falta)
        _ultima[sitio] = time.time()
        try:
            c = {"User-Agent": QUIEN, "Accept": "*/*"}
            c.update(cabeceras or {})
            p = urllib.request.Request(url, data=datos, headers=c, method=metodo)
            with urllib.request.urlopen(p, timeout=tope) as r:
                b = r.read()
            if len(b) < minimo:
                raise ValueError("han llegado %d bytes" % len(b))
            if vale and not vale(b):
                raise ValueError("no sirve: %r" % b[:160])
            with open(destino + ".parte", "wb") as f:
                f.write(b)
            os.replace(destino + ".parte", destino)
            return destino
        except (urllib.error.URLError, ValueError, TimeoutError, ConnectionError, OSError) as e:
            espera = 5 * 3 ** v
            print("   falla (%s) %s -> espero %d s" % (e, url[:110], espera), flush=True)
            if isinstance(e, urllib.error.HTTPError) and e.code in (400, 404, 410):
                return None
            time.sleep(espera)
    return None


def huella(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()[:12]


def guarda_json(ruta, d, **k):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta + ".parte", "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, **k)
    for q in range(80):                                        # si otro lo tiene abierto en ese momento, Windows no deja cambiarlo: se espera
        try:
            return os.replace(ruta + ".parte", ruta)
        except PermissionError:
            if q == 79:
                raise
            time.sleep(.25)


def lee_json(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)
