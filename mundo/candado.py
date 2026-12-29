"""Un solo guion a la vez escribiendo en mundo\\suelo y mundo\\cosas: haz_suelo.py y haz_cosas.py lo cogen al empezar.

    import candado
    candado.coge(sale)          # espera hasta cinco minutos si lo tiene otro que sigue vivo; si aquel ya no está, sigue sin esperar

El fichero es `.candado`, con el número del proceso que lo tiene. Lo que cierra de verdad es Windows: el que lo coge lo deja abierto y bloqueado, y el bloqueo se va con su proceso, acabe como acabe. Así no hay candados viejos."""
import msvcrt
import os
import time

LEJOS = 4096                                                      # se bloquea un octeto muy por detrás del número: así los demás pueden leerlo
tengo = {}


def quien(f):
    try:
        fd = os.open(f, os.O_RDONLY | os.O_BINARY)                # sin pedir de más: el octeto bloqueado no se puede leer
        try:
            return os.read(fd, 16).decode("ascii", "replace").strip() or "?"
        finally:
            os.close(fd)
    except OSError:
        return "?"


def coge(sitio, espera=300.0):
    """Coge el candado de una carpeta. Lo suelta el sistema cuando el proceso acaba."""
    f = os.path.join(os.path.abspath(sitio), ".candado")
    if f in tengo:                                                # haz_suelo.py llama a haz_cosas.py: es el mismo proceso
        return
    os.makedirs(os.path.dirname(f), exist_ok=True)
    fd, t0, dicho = os.open(f, os.O_RDWR | os.O_CREAT | os.O_BINARY), time.time(), False
    while True:
        try:
            os.lseek(fd, LEJOS, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            break
        except OSError:
            if time.time() - t0 > espera:
                os.close(fd)
                raise SystemExit("mundo: el proceso %s lleva más de %.0f s escribiendo. No sigo, para no pisarlo." % (quien(f), espera))
            if not dicho:
                print("mundo: escribe el proceso %s; espero a que acabe" % quien(f), flush=True)
                dicho = True
            time.sleep(1)
    os.lseek(fd, 0, os.SEEK_SET)
    os.write(fd, ("%-15d\n" % os.getpid()).encode("ascii"))
    tengo[f] = fd
