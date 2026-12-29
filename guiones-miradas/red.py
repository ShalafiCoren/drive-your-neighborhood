# -*- coding: utf-8 -*-
"""Pedir cosas a la red, despacio y sin dar pistas.

- Una peticion por segundo como mucho a cada servidor (o lo que diga `pausa`).
- Todo lo bajado se guarda y no se vuelve a pedir.
- Identificador de programa generico.
- Freno de privacidad: si una direccion lleva el punto exacto del encargo, no sale.
"""
import hashlib
import json
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import re
import time
import urllib.parse

import requests

RAIZ = _RAIZ + "/miradas"
AGENTE = "Mozilla/5.0 (compatible; mapa-personal/1.0)"
_ultimo = {}
_ses = requests.Session()
_ses.headers["User-Agent"] = AGENTE
_ses.headers["Accept-Language"] = "es-ES,es;q=0.8"

# El punto del encargo, partido para no dejarlo escrito entero: cualquier numero de la direccion
# que caiga a menos de ~55 m en las dos coordenadas para la peticion.
_LAT, _LON = 37 + 0.816936, -(0 + 0.805141)


def _delata(url):
    texto = urllib.parse.unquote(url)
    nums = [float(n) for n in re.findall(r"-?\d+\.\d{3,}", texto)]
    lat = any(abs(n - _LAT) < 0.0005 for n in nums)
    lon = any(abs(n - _LON) < 0.0006 for n in nums)
    return lat and lon


def baja(url, destino=None, pausa=1.05, datos=None, cabeceras=None, plazo=60, reintentos=3, fuerza=False, valido=None):
    """Devuelve (codigo, bytes, tipo). Guarda en `destino` si se da y el codigo es 200."""
    if _delata(url) or (datos and _delata(str(datos))):
        raise RuntimeError("PRIVACIDAD: la direccion lleva el punto exacto; pide un rectangulo grande")
    if destino and os.path.exists(destino) and os.path.getsize(destino) > 0 and not fuerza:
        with open(destino, "rb") as f:
            return 200, f.read(), "cache"
    host = urllib.parse.urlparse(url).netloc
    for intento in range(reintentos):
        falta = _ultimo.get(host, 0) + pausa - time.monotonic()
        if falta > 0:
            time.sleep(falta)
        try:
            if datos is None:
                r = _ses.get(url, timeout=plazo, headers=cabeceras)
            else:
                r = _ses.post(url, data=datos, timeout=plazo, headers=cabeceras)
            _ultimo[host] = time.monotonic()
        except requests.RequestException as e:
            _ultimo[host] = time.monotonic()
            if intento == reintentos - 1:
                return 0, repr(e).encode("utf-8"), "error"
            time.sleep(3 * (intento + 1))
            continue
        if r.status_code in (429, 500, 502, 503, 504) and intento < reintentos - 1:
            time.sleep(8 * (intento + 1))
            continue
        tipo = r.headers.get("Content-Type", "")
        if r.status_code == 200 and destino and (valido is None or valido(r.content, tipo)):
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            tmp = destino + ".parcial"
            with open(tmp, "wb") as f:
                f.write(r.content)
            os.replace(tmp, destino)
        return r.status_code, r.content, tipo
    return 0, b"", "agotado"


def baja_json(url, destino=None, **k):
    c, b, t = baja(url, destino, **k)
    try:
        return c, json.loads(b.decode("utf-8", "replace"))
    except ValueError:
        return c, b[:400]


def nombre_corto(url):
    return hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]


if __name__ == "__main__":
    # Control del freno: el punto exacto se para y un rectangulo de kilometros pasa.
    for u, espera in ((f"https://x/?ll={_LAT:.6f},{_LON:.6f}", True),
                      (f"https://x/@{_LAT + 0.0002:.6f},{_LON - 0.0003:.6f},18z", True),
                      ("https://x/?bbox=-0.819152,37.800579,-0.784291,37.828234", False),
                      ("https://x/@37.8180,-0.7990,15z", False)):
        print("BIEN" if _delata(u) == espera else "MAL", "para" if espera else "pasa", u)
