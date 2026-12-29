# -*- coding: utf-8 -*-
"""Pide cosas a servicios abiertos, despacio y sin pedir nada dos veces.

    python -I red.py mira  CARPETA URL [URL ...]      sondea: guarda la respuesta (hasta 8 MB) y enseña estado, tipo, tamaño y principio
    python -I red.py baja  DESTINO URL                baja un fichero entero (reanuda si el servidor deja)

Freno: una petición cada 1,5 s como mucho, contando todos los procesos (fichero de turno con cerrojo).
Agente genérico. Todo queda apuntado en peticiones.tsv, al lado de lo bajado.
"""
import hashlib
import os
import re
import sys
import time

import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(os.path.dirname(AQUI), "bajado", "lidar")
PAUSA = 1.5
AGENTE = "mapa-local/1.0"
_s = requests.Session()
_s.headers["User-Agent"] = AGENTE


def turno():
    """Espera a que hayan pasado PAUSA segundos desde la última petición de cualquier proceso mío."""
    os.makedirs(BASE, exist_ok=True)
    cerrojo, marca = os.path.join(BASE, ".cerrojo"), os.path.join(BASE, ".ultima")
    while True:
        try:
            f = os.open(cerrojo, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - os.path.getmtime(cerrojo) > 30:      # quien lo cogió murió a medias
                    os.remove(cerrojo)
            except OSError:
                pass
            time.sleep(0.05)
    try:
        try:
            falta = PAUSA - (time.time() - float(open(marca).read()))
        except (OSError, ValueError):
            falta = 0
        if falta > 0:
            time.sleep(min(falta, PAUSA))
        with open(marca, "w") as g:
            g.write(repr(time.time()))
    finally:
        os.close(f)
        os.remove(cerrojo)


def apunta(url, estado, tam, seg, nota=""):
    with open(os.path.join(BASE, "peticiones.tsv"), "a", encoding="utf-8") as g:
        g.write("\t".join([time.strftime("%Y-%m-%d %H:%M:%S"), str(estado), str(tam), "%.1f" % seg, url, nota]) + "\n")


def pide(url, tope=None, espera=60, **k):
    """GET con freno. Devuelve (estado, cabeceras, bytes). Con tope, corta al llegar a esos bytes."""
    turno()
    t = time.time()
    try:
        with _s.get(url, stream=True, timeout=(15, espera), **k) as r:
            if "Range" in (k.get("headers") or {}) and r.status_code == 200:      # no admite trozos: vendría el fichero entero a memoria
                apunta(url, 200, 0, time.time() - t, "ignora Range; no lo leo")
                return 200, dict(r.headers), b""
            tope = tope or 256 << 20                                              # nunca más de 256 MB en memoria
            trozos, n = [], 0
            for c in r.iter_content(65536):
                trozos.append(c)
                n += len(c)
                if tope and n >= tope:
                    break
            d = b"".join(trozos)
            apunta(url, r.status_code, len(d), time.time() - t, r.headers.get("content-type", ""))
            return r.status_code, dict(r.headers), d
    except requests.RequestException as e:
        apunta(url, "ERROR", 0, time.time() - t, type(e).__name__ + " " + str(e)[:160].replace("\n", " "))
        return None, {}, (type(e).__name__ + ": " + str(e)[:200]).encode()


def nombre(url):
    n = re.sub(r"[^A-Za-z0-9._-]+", "_", re.sub(r"^https?://", "", url))[:90]
    return n + "_" + hashlib.md5(url.encode()).hexdigest()[:6]


def mira(carpeta, urls):
    os.makedirs(carpeta, exist_ok=True)
    for u in urls:
        f = os.path.join(carpeta, nombre(u))
        if os.path.exists(f) and os.path.getsize(f):
            d, linea = open(f, "rb").read(), "YA"
        else:
            e, h, d = pide(u, tope=8 << 20, espera=40)
            linea = "%s %s" % (e, h.get("content-type", h.get("Content-Type", "")))
            if e and h.get("Content-Disposition"):
                linea += " " + h["Content-Disposition"]
            if e == 200 and d:
                open(f, "wb").write(d)
        cab = d[:220].decode("utf-8", "replace")
        print("%-34s %9d  %s\n      %s" % (linea, len(d), u, re.sub(r"\s+", " ", cab)), flush=True)


def baja(destino, url, espera=120, vueltas=6):
    """Fichero entero a disco, con .parcial y Range si el servidor lo admite. Devuelve True si quedó completo."""
    if os.path.exists(destino) and os.path.getsize(destino):
        print("YA", destino, os.path.getsize(destino))
        return True
    os.makedirs(os.path.dirname(os.path.abspath(destino)), exist_ok=True)
    par = destino + ".parcial"
    for v in range(vueltas):
        hay = os.path.getsize(par) if os.path.exists(par) else 0
        turno()
        t = time.time()
        try:
            with _s.get(url, stream=True, timeout=(20, espera), headers={"Range": "bytes=%d-" % hay} if hay else {}) as r:
                if r.status_code not in (200, 206):
                    apunta(url, r.status_code, 0, time.time() - t)
                    print("ESTADO", r.status_code, url, r.text[:200])
                    if r.status_code in (400, 401, 403, 404, 405, 410):
                        return False
                    time.sleep(5)
                    continue
                if r.status_code == 200:
                    hay = 0
                total = hay + int(r.headers.get("content-length") or 0)
                with open(par, "ab" if hay else "wb") as g:
                    for c in r.iter_content(1 << 20):
                        g.write(c)
                n = os.path.getsize(par)
                apunta(url, r.status_code, n, time.time() - t, destino)
                if r.headers.get("content-length") and n < total:
                    print("corto", n, "de", total)
                    continue
                os.replace(par, destino)
                print("BAJADO %.1f MB en %.0f s  %s" % (n / 1e6, time.time() - t, destino), flush=True)
                return True
        except requests.RequestException as e:
            apunta(url, "ERROR", 0, time.time() - t, type(e).__name__)
            print("corte:", type(e).__name__, str(e)[:120], flush=True)
            time.sleep(4)
    return False


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if sys.argv[1] == "mira":
        mira(sys.argv[2], sys.argv[3:])
    elif sys.argv[1] == "baja":
        sys.exit(0 if baja(sys.argv[2], sys.argv[3]) else 1)
