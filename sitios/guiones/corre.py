# -*- coding: utf-8 -*-
"""Pasa un guion por Blender, de uno en uno: si hay otro en marcha, espera su turno.

    python -I corre.py campus.py foto rapido          (lo que va detrás del guion son sus argumentos)
Sin argumentos: con sombra propia y guardando en ..\\hechos. foto: además, las fotos. rapido: sin sombra (para probar).
"""
import ctypes
import os
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
TURNO = os.path.join(AQUI, "blender.turno")
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"


def vivo(pid):
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    c = ctypes.c_ulong()
    ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(c))
    ctypes.windll.kernel32.CloseHandle(h)
    return c.value == 259


def toma(tope=600):
    t = time.time()
    while True:
        try:
            f = os.open(TURNO, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(f, str(os.getpid()).encode())
            os.close(f)
            return
        except FileExistsError:
            try:
                with open(TURNO) as g:
                    pid = int(g.read() or 0)
                if pid and not vivo(pid):
                    os.remove(TURNO)
                    continue
            except (OSError, ValueError):
                pass
            if time.time() - t > tope:
                sys.exit("CORRE: llevo %d s esperando a otro Blender; déjalo y vuelve a intentarlo" % tope)
            time.sleep(1)


def main():
    guion, arg = os.path.join(AQUI, sys.argv[1]), sys.argv[2:]
    toma()
    try:
        e = dict(os.environ, OPENBLAS_NUM_THREADS="4", PYTHONIOENCODING="utf-8")
        t = time.time()
        r = subprocess.run([BLENDER, "--background", "--factory-startup", "-t", "6", "--python-exit-code", "7", "--python", guion, "--", *arg], cwd=AQUI, env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=0x4000 | 0x08000000)
        s = r.stdout.decode("utf-8", "replace").splitlines()
        for l in [q for q in s if q.strip() and not q.startswith(("Saved", "Time:", "Fra:", "Blender ", "Info:")) and "| Sce" not in q][-40:]:
            print(l)
        print("%.0f s, salida %d" % (time.time() - t, r.returncode))
        return r.returncode
    finally:
        os.remove(TURNO)


if __name__ == "__main__":
    sys.exit(main())
