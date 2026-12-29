# -*- coding: utf-8 -*-
"""¿Lleva la web algo que diga dónde es, o de quién es la casa? Abre la web ya montada (carpeta o .zip) como la abriría un curioso y falla si encuentra:

  1. una referencia catastral, entera o sus 7 primeros caracteres, en texto o como número
  2. una calle con su número, o un identificador de OpenStreetMap (texto, 4 y 8 bytes)
  3. las coordenadas de verdad: el punto 0,0 y el centro del encargo, en grados, radianes o metros, en texto, en 4 u 8 bytes y en las notas de las fotos (EXIF, XMP…)
  4. la salida de este ordenador, o algo que señale una casa entre las demás: una pieza hecha solo para ella, un nombre, más detalle que sus vecinas

    python -I mira_secretos.py WEB                    WEB = carpeta o zip. Sale 0 si está limpia, 1 si no, 2 si no ha podido mirarla
    python -I mira_secretos.py WEB --prueba           el control: mete cada cosa a propósito en una copia y comprueba que la ve
    python -I mira_secretos.py WEB --desde OTRO.zip   solo lo que cambia respecto a otro zip que ya ha salido limpio (mismo nombre, mismo tamaño y misma suma = ya mirado)
    python -I mira_secretos.py WEB --casas            además, la lista de las casas que destacan (solo con números del mapa del juego)

No depende de quien limpia (llevar_barrio.py) ni de quien lo mira (llevar_mira_barrio.py): los secretos salen de los datos de este ordenador. Los guarda en bajado\\limpio\\secretos.pkl, y
nunca los enseña: dice en qué fichero están y de qué clase son. Python: el de requirements.txt. Nada pasa de 1 GB."""
import gzip
import io
import json
import math
import os
import pickle
import re
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import zipfile
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
CASA = os.path.dirname(os.path.dirname(AQUI))
JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(CASA), "drive-your-tesla"))      # el juego, con su npm install hecho
DATOS, LIMPIO = os.path.join(CASA, "datos"), os.path.join(CASA, "bajado", "limpio")
COFRE = os.path.join(LIMPIO, "secretos.pkl")
RECETA = 5
TEXTO = (".js", ".json", ".css", ".html", ".txt", ".svg", ".md", ".webmanifest", ".xml", ".map", ".mjs")


def llano(t):
    t = unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def lee(f):
    with open(f, encoding="utf-8") as z:
        return json.load(z)


# ---------------------------------------------------------------- los secretos
def cofre(rehaz=False):
    sello = [RECETA] + [os.path.getmtime(q) for q in (os.path.join(CASA, "PLAN.md"), os.path.join(DATOS, "red.json"), os.path.join(DATOS, "origen.json"), os.path.join(DATOS, "inicio.json"))]
    if os.path.exists(COFRE) and not rehaz:
        with open(COFRE, "rb") as z:                                                  # lo escribe este mismo guion
            C = pickle.load(z)
        if C.get("sello") == sello:
            return C
    from pyproj import Transformer
    refs, dirs, calles, osm = set(), set(), set(), set()
    for d in (DATOS, os.path.join(DATOS, "corona")):
        for f in os.listdir(os.path.join(d, "edificios")):
            for e in lee(os.path.join(d, "edificios", f)):
                refs.add(e["id"])
                for q in e["fachadas"]:
                    if q.get("calle"):
                        calles.add(llano(q["calle"]))
                        if q.get("numero"):
                            dirs.add((llano(q["calle"]), str(q["numero"]).lower()))
        for f in os.listdir(os.path.join(d, "parcelas")):
            refs |= {p["id"] for p in lee(os.path.join(d, "parcelas", f))}
    for w in lee(os.path.join(DATOS, "red.json"))["tramos"]:
        osm.add(int(w["osm"]))
        if w.get("nombre"):
            calles.add(llano(w["nombre"]))
    with open(os.path.join(LIMPIO, "osm.pkl"), "rb") as z:                             # lo escribe lee_osm.py, de aquí
        o = pickle.load(z)
    for k in ("vias", "nodos", "relaciones"):
        v = o[k]
        osm |= {int(q) for q in (v if isinstance(v, dict) else [w["id"] for w in v])}
    O = lee(os.path.join(DATOS, "origen.json"))
    a, m = Transformer.from_crs("EPSG:25830", "EPSG:4326", always_xy=True), Transformer.from_crs("EPSG:25830", "EPSG:3857", always_xy=True)
    hay = re.search(r"Centro: (-?[\d.]+), (-?[\d.]+)", open(os.path.join(CASA, "PLAN.md"), encoding="utf-8").read()) or re.search(r"(-?[\d.]+)\s*,\s*(-?[\d.]+)", os.environ.get("CENTRO_ENCARGO", ""))
    la, lo = [float(v) for v in hay.groups()] if hay else a.transform(O["x0"], O["y0"])[::-1]          # sin centro escrito (PLAN.md o CENTRO_ENCARGO="lat, lon"): el punto 0,0
    x, y = Transformer.from_crs("EPSG:4326", "EPSG:25830", always_xy=True).transform(lo, la)
    S = lee(os.path.join(DATOS, "inicio.json"))
    pares = []                                                                        # (nombre, este o longitud, norte o latitud)
    for que, e, n in (("el punto 0,0", O["x0"], O["y0"]), ("el centro del encargo", x, y), ("la salida de aquí", O["x0"] + S["x"], O["y0"] + S["y"])):
        g, w = a.transform(e, n), m.transform(e, n)
        pares += [(que + ", en metros", float(e), float(n)), (que + ", en grados", *g), (que + ", en radianes", math.radians(g[0]), math.radians(g[1])), (que + ", en metros de Google", *w)]
    C = {"sello": sello, "refs": refs, "refs7": np.array(sorted({int(q[:7]) for q in refs if q[:7].isdigit()}), np.int64), "rusticas": {q[:7] for q in refs if not q[:7].isdigit()}, "osm": np.array(sorted(osm), np.int64),
         "calles": calles - {""}, "dirs": dirs, "pares": pares, "sitios": {"salida": (S["x"], S["y"]), "centro": (x - O["x0"], y - O["y0"])}, "zona": (la, lo)}
    with open(COFRE + ".parte", "wb") as z:
        pickle.dump(C, z, protocol=5)
    os.replace(COFRE + ".parte", COFRE)
    return C


# ---------------------------------------------------------------- 1, 2 y 3 en texto
REF = re.compile(r"(?<![0-9A-Za-z])(\d{7}[A-Z]{2}\d{4}[A-Z](?:\d{4}[A-Z]{2})?|\d{5}[A-Z]\d{8}(?:\d{4}[A-Z]{2})?)(?![0-9A-Za-z])", re.I)
CIFRAS = re.compile(r"(?<![\d.])\d{7,11}(?![\d]|\.\d)")
GRADOS = re.compile(r"(?<![\d.])37[.,](?:7[3-9]|8[0-7])\d+(?![\d.])")
LONGI = re.compile(r"(?<![\d.])0?[.,](?:7[2-9]|8[0-7])\d+(?![\d.])")
# El cuadro de un kilómetro del punto 0,0, el cuadro del mapa y el 0,0 con puntos se calculan del cofre, en Mira.
SEXA = re.compile(r"(?<!\d)37\s?(?:°|º|deg|\\u00b0|\s)\s?4\d\s?(?:'|’|′|\s)")
METROS = re.compile(r"(?<![\d.])(\d{6}|\d{7})(?:\.\d+)?(?!\d)")


CALLE = re.compile(r"([^\W\d_]{3,}),?\s{0,2}(?:n[.ºo°]{0,2}|n[uú]m\.?|n[uú]mero)?\s{0,2}(\d{1,3})(?![\d.%])")
VIA = {"calle", "avenida", "avda", "av", "c", "cl", "paseo", "plaza", "ronda", "camino", "carretera", "travesia", "urbanizacion"}
COMUNES = {"playa", "centro", "norte", "oeste", "noche", "linea", "campo", "mayor", "nueva", "marina", "parque", "color", "ancho", "blanco", "verde", "negro", "estrella", "viento", "tierra", "barco", "torre", "puerto"}
CAMPO = re.compile(r'"(numero|número|num_casa|portal|housenumber|addr:housenumber|direccion|dirección|refcat|catastro|referencia_catastral|osm|osm_id|vecinos?|dueñ[oa]|familia|casa_de|hogar|home)"\s*:', re.I)


class Mira:
    def __init__(s, C):
        s.C, s.mal, s.dudas = C, [], []
        P = {q[0]: q[1:] for q in C["pares"]}
        s.e0, s.n0 = (float(v) for v in P["el punto 0,0, en metros"])
        s.rE, s.rN = (s.e0 - 5000, s.e0 + 6000), (s.n0 - 6000, s.n0 + 5000)          # el mapa, alrededor del punto 0,0
        ke, kn = str(int(s.e0) // 1000), str(int(s.n0) // 1000)
        lo, hi = str(int(s.rN[0])), str(int(s.rN[1]))
        s.hoja = re.compile(r"(?<!\d)%s\D{1,4}%s\D?%s(?!\d)" % (ke, kn[0], kn[1:]))
        s.cerca = re.compile(r"%s[.,]?%s[%s%s]\d|%s" % (lo[0], lo[1], lo[2], hi[2], ke))
        s.puntos = (("%s[., ]%03d" % (ke, int(s.e0) % 1000), "%s[., ]%s[., ]%03d" % (kn[0], kn[1:], int(s.n0) % 1000)),)
        s.prepara()
        s.s7, s.sosm = set(C["refs7"].tolist()), set(C["osm"].tolist())
        s.dir = {}
        for q, n in C["dirs"]:
            s.dir.setdefault(q, set()).add(n)
        # «calle mostoles» y también «mostoles»: la palabra que la distingue
        s.nombre = {}
        for q in s.dir:
            w = re.sub(r"^(calle|avenida|avda|av|c|paseo|plaza|ronda|camino|carretera|travesia|urbanizacion|pasaje|cl|cr|cm) ", "", q)
            w = re.sub(r"^(de las|de los|de la|del|de|islas|isla) ", "", w)
            if len(w) >= 4:
                s.nombre.setdefault(w, set()).update(s.dir[q])

    def pon(s, donde, que):
        s.mal.append((donde, que))

    def texto(s, donde, t, propio=True):
        """Un texto entero, ya en letras."""
        for m in REF.finditer(t):
            q = m.group(1).upper()
            if q[:14] in s.C["refs"] or q[:7] in s.C["rusticas"] or q[:7].isdigit() and int(q[:7]) in s.s7:
                s.pon(donde, "una referencia catastral")
                break
        n7 = nosm = 0
        for m in CIFRAS.finditer(t):
            v = int(m.group())
            n7 += len(m.group()) == 7 and v in s.s7
            nosm += v in s.sosm
        if not propio:                                                                 # el coche y la ciudad no salen de estos datos: un número suelto de siete cifras casa por azar
            n7 = nosm = 0
        n7 and s.pon(donde, "los 7 primeros números de una referencia catastral (%d veces)" % n7)
        nosm and s.pon(donde, "un número de OpenStreetMap (%d veces)" % nosm)
        for q in s.C["rusticas"]:
            if q in t:
                s.pon(donde, "el principio de una referencia catastral de campo")
                break
        # grados: una latitud de aquí con una longitud de aquí cerca, o con grados y minutos
        for m in GRADOS.finditer(t):
            if LONGI.search(t[max(0, m.start() - 90):m.end() + 90]):
                s.pon(donde, "unas coordenadas de aquí, en grados")
                break
        s.hoja.search(t) and s.pon(donde, "el cuadro de un kilómetro del punto 0,0")
        SEXA.search(t) and s.pon(donde, "unas coordenadas de aquí, en grados y minutos")
        # metros: este y norte de aquí, cerca uno de otro; o el origen, él solo
        M = [(m.start(), float(m.group())) for m in METROS.finditer(t)] if s.cerca.search(t) else []
        E, N = [p for p, v in M if s.rE[0] <= v <= s.rE[1]], [p for p, v in M if s.rN[0] <= v <= s.rN[1]]
        if any(v in (s.e0, s.n0) for _, v in M) or E and N and min(abs(a - b) for a in E[:400] for b in N[:400]) < 200:
            s.pon(donde, "unas coordenadas de aquí, en metros")
        for a, b in s.puntos:
            re.search(r"(?<!\d)%s(?!\d)" % b, t) and s.pon(donde, "el punto 0,0, escrito con puntos")
        for que, (x, y) in s.C["sitios"].items():                                      # en metros del juego: los dos números seguidos
            for d in (2, 1):
                p = r"(?<![\d.])%s0*[^\d\-.]{1,16}%s0*(?!\d)" % (re.escape("%.*f" % (d, x)), re.escape("%.*f" % (d, y)))
                if re.search(p, t):
                    s.pon(donde, "la salida de este ordenador, escrita" if que == "salida" else "el centro del encargo, escrito")
                    break
        for c in CALLE.finditer(t):
            w = llano(t[max(0, c.start() - 60):c.end(1)]).split()
            if any(c.group(2) in s.nombre.get(q, ()) and (k > 1 or len(q) > 4 and q not in COMUNES or w[-2:-1] and w[-2] in VIA) for k in range(1, 7) for q in [" ".join(w[-k:])] if len(w) >= k):
                s.pon(donde, "una calle con su número")
                break
        if donde.endswith((".json", "la cabecera")) and CAMPO.search(t):
            s.pon(donde, "un campo con nombre de dato de una casa («%s»)" % CAMPO.search(t).group(1))

    # ------------------------------------------------------------ números sueltos en los datos
    def prepara(s):
        """Cada lista de números, con una tabla que dice en un paso si un número puede estar."""
        s.L = []
        for que, S in (("los 7 primeros números de una referencia catastral", s.C["refs7"][s.C["refs7"] >= 1000000]), ("un número de OpenStreetMap", s.C["osm"])):
            F = np.unique(S.astype(np.float32).astype(np.int64))
            r = [que]
            for q in (S, F):
                h = np.zeros(1 << 24, bool)
                h[q & 0xffffff] = True
                r += [q, h]
            s.L.append(r)

    @staticmethod
    def cuantos(v, S, H):
        v = v[H[v & 0xffffff]]
        if not len(v):
            return 0
        k = np.searchsorted(S, v)
        k[k == len(S)] = 0
        return int((S[k] == v).sum())

    def muchos(s, v, S, H):
        """Cuántos números distintos de la lista hay, si son más de los que saldrían por azar. El azar se mide con los mismos datos corridos unos pasos, cerca y lejos. Una referencia sola en 4 bytes no se distingue del azar: hacen falta unas cuantas."""
        v = np.unique(v)
        h, n = s.cuantos(v, S, H), len(v)
        if h < 3:
            return 0
        z = [s.cuantos(v + d, S, H) for d in (-5003, -2027, -1013, -419, -263, 137, 263, 419, 1013, 2027, 5003, -400003, -120011, 90001, 370003)]
        p, q = min(max(sum(z) / len(z) / n, .01), .98), h / n
        suma = n * (q * math.log(q / p) + ((1 - q) * math.log((1 - q) / (1 - p)) if q < 1 else 0)) if q > p else 0
        return h if h > 2 * max(z) + 2 and suma > 18 else 0

    def tabla(s, donde, b, dtype):
        """Los secretos como números de 4 y de 8 bytes."""
        paso = (0, 1, 2, 3) if dtype in ("u8", "i8") and len(b) < 4e5 else (0, 2) if dtype in ("u16", "i16", "f16") else (0,)
        for al in paso:
            n = (len(b) - al) // 4
            if n < 1:
                continue
            u = np.frombuffer(b, "<u4", n, al)
            f = np.frombuffer(b, "<f4", n, al)
            for que, S, H, SF, HF in s.L:
                v = u[(u >= S[0]) & (u <= min(S[-1], 2 ** 32 - 1))].astype(np.int64)
                h = s.muchos(v, S, H) if len(v) else 0
                h and s.pon(donde, "%s, en 4 bytes (%d)" % (que, h))
                with np.errstate(invalid="ignore"):
                    g = f[(f >= SF[0]) & (f <= SF[-1])]
                g = g[g == np.round(g)].astype(np.int64)
                h = s.muchos(g, SF, HF) if len(g) > 2 else 0
                h and s.pon(donde, "%s, en 4 bytes con decimales (%d)" % (que, h))
            # parejas de coordenadas, en 4 bytes: los dos números a menos de 8 puestos
            for que, e, y in s.C["pares"]:
                for v, a, c in ((f, np.float32(e), np.float32(y)), (u, *(np.array([round(e), round(y)], np.int64) & 0xffffffff))):
                    if abs(e) < 100 and v is u:
                        continue
                    i, j = np.flatnonzero(v == a), np.flatnonzero(v == c)
                    if len(i) and len(j) and np.abs(i[:, None] - j[None][:, :2000]).min() <= 8:
                        s.pon(donde, "%s, en 4 bytes" % que)
            for que, (x, y) in s.C["sitios"].items():                                  # en metros del juego (4 bytes) y en milímetros
                for v, a, c, r in ((f, x, y, .006), (u.view(np.int32), x * 1000, y * 1000, 6)):
                    with np.errstate(invalid="ignore"):
                        i, j = np.flatnonzero(np.abs(v - a) < r), np.flatnonzero(np.abs(v - c) < r)
                    if len(i) and len(j) and (np.abs(i[:, None] - j[None]) <= 2).any():
                        s.pon(donde, "la salida de este ordenador, en 4 bytes" if que == "salida" else "el centro del encargo, en 4 bytes")
        for al in (range(8) if dtype in ("u8", "i8") and len(b) < 4e5 else (0, 4)):
            n = (len(b) - al) // 8
            if n < 1:
                continue
            i8, f8 = np.frombuffer(b, "<i8", n, al), np.frombuffer(b, "<f8", n, al)
            for que, S, H, _, _ in s.L:
                v = i8[(i8 >= S[0]) & (i8 <= S[-1])]
                h = s.muchos(v, S, H) if len(v) > 2 else 0
                with np.errstate(invalid="ignore"):
                    g = f8[(f8 >= S[0]) & (f8 <= S[-1])]
                g = g[g == np.round(g)].astype(np.int64)
                h = h or (s.cuantos(g, S, H) if len(g) else 0)
                h and s.pon(donde, "%s, en 8 bytes (%d)" % (que, h))
            la, lo = s.C["zona"]
            with np.errstate(invalid="ignore"):                                        # a menos de un kilómetro; en una tabla de decimales de 4 bytes, dos seguidos dan esto por azar
                A, O = np.abs(f8 - la) < .009, np.abs(np.abs(f8) - abs(lo)) < .012
            if dtype not in ("f32", "u32", "i32") and ((A[1:] & O[:-1]).any() or (A[:-1] & O[1:]).any()):
                s.pon(donde, "unas coordenadas de aquí, en grados, en 8 bytes")
            for que, (x, y) in s.C["sitios"].items():
                with np.errstate(invalid="ignore"):
                    a, c = np.abs(f8 - x) < .006, np.abs(f8 - y) < .006
                if (a[1:] & c[:-1]).any() or (a[:-1] & c[1:]).any():
                    s.pon(donde, "la salida de este ordenador, en 8 bytes" if que == "salida" else "el centro del encargo, en 8 bytes")
            for que, e, y in s.C["pares"]:
                with np.errstate(invalid="ignore"):
                    if que.endswith("en grados"):                                      # con cinco cifras también vale: a menos de dos metros
                        a, c = np.abs(f8 - e) < 2e-5, np.abs(f8 - y) < 2e-5
                        if (a[1:] & c[:-1]).any() or (a[:-1] & c[1:]).any():
                            s.pon(donde, "%s, en 8 bytes" % que)
                            continue
                    if (np.abs(f8 - e) < abs(e) * 1e-9).any() or (np.abs(f8 - y) < abs(y) * 1e-9).any() or abs(e) > 1e4 and len(set(np.flatnonzero(i8 == round(e))) & {q + d for q in np.flatnonzero(i8 == round(y)) for d in (-2, -1, 1, 2)}):
                        s.pon(donde, "%s, en 8 bytes" % que)

    # ------------------------------------------------------------ un fichero cualquiera
    def bruto(s, donde, b, dtype="u8", texto=False, propio=True):
        if texto:
            s.texto(donde, b.decode("utf-8", "replace"), propio)
            return
        n = notas(b)
        for q in n:
            s.pon(donde, q)
        if es_imagen(b):
            s.texto(donde, "\n".join(textos_de(b)), propio)                            # lo que se pueda leer dentro, venga donde venga
            return
        s.texto(donde, "\n".join(textos_de(b)), propio)
        if propio:
            s.tabla(donde, b, dtype)


NUCLEO = re.compile(rb"\d{5}|\d[.,]\d{3}|[A-Za-z]{6}")
LIMPIO_ = re.compile(rb"[^\x20-\x7e\xa0-\xc3]+")
DOS = re.compile(rb"(?:[0-9A-Za-z .,]\0){6,}")


def textos_de(b, n=0):
    """Lo que se lee dentro de unos datos, en letras de 1 y de 2 bytes: donde hay cinco números, un decimal o seis letras seguidas, con lo de alrededor."""
    s, fin = [], -1
    for m in NUCLEO.finditer(b):
        if m.start() < fin:
            continue
        a, z = max(0, m.start() - 60), min(len(b), m.end() + 60)
        k = LIMPIO_.split(b[a:m.start()])[-1]                                          # solo lo que va pegado y se puede leer
        s.append((k + LIMPIO_.split(b[m.start():z])[0]).decode("utf-8", "replace"))
        fin = m.end() + 20
    return s + [q.decode("utf-16-le", "replace") for q in DOS.findall(b)]


# ---------------------------------------------------------------- las notas de las fotos
def es_imagen(b):
    return b[:3] == b"\xff\xd8\xff" or b[:8] == b"\x89PNG\r\n\x1a\n" or b[:4] == b"RIFF" and b[8:12] == b"WEBP" or b[4:12] in (b"ftypavif", b"ftypavis", b"ftypheic", b"ftypmif1")


def notas(b):
    """Lo que una imagen lleva además del dibujo. Limpia no lleva nada: ni EXIF, ni XMP, ni comentarios, ni bytes de más al final."""
    sale = []
    if b[:3] == b"\xff\xd8\xff":
        i = 2
        while i + 4 <= len(b) and b[i] == 0xff:
            k = b[i + 1]
            if k == 0xda:
                break
            n = struct.unpack(">H", b[i + 2:i + 4])[0]
            if k == 0xe1 or k in (0xed, 0xfe) or 0xe3 <= k <= 0xec:
                sale.append("una foto con notas (%s)%s" % ({0xe1: "EXIF o XMP", 0xed: "IPTC", 0xfe: "comentario"}.get(k, "APP%d" % (k - 0xe0)), gps(b[i + 4:i + 2 + n])))
            i += 2 + n
        f = b.rfind(b"\xff\xd9")
        if 0 <= f < len(b) - 2:
            sale.append("una foto con %d bytes de más al final" % (len(b) - 2 - f))
    elif b[:8] == b"\x89PNG\r\n\x1a\n":
        i = 8
        while i + 8 <= len(b):
            n, t = struct.unpack(">I4s", b[i:i + 8])
            if t not in (b"IHDR", b"PLTE", b"tRNS", b"IDAT", b"IEND", b"sRGB", b"gAMA", b"cHRM", b"pHYs", b"iCCP", b"bKGD", b"sBIT"):
                sale.append("una foto con notas (%s)%s" % (t.decode("latin-1"), gps(b[i + 8:i + 8 + n])))
            i += 12 + n
            if t == b"IEND" and i < len(b):
                sale.append("una foto con %d bytes de más al final" % (len(b) - i))
                break
    elif b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        i, fin = 12, 8 + struct.unpack("<I", b[4:8])[0]
        while i + 8 <= min(len(b), fin):
            t, n = struct.unpack("<4sI", b[i:i + 8])
            if t in (b"EXIF", b"XMP "):
                sale.append("una foto con notas (%s)%s" % (t.decode().strip(), gps(b[i + 8:i + 8 + n])))
            i += 8 + n + (n & 1)
        if len(b) > fin + 1:
            sale.append("una foto con %d bytes de más al final" % (len(b) - fin))
    elif es_imagen(b):
        cab, i = b"", 0
        while i + 8 <= len(b):                                                         # las cajas de fuera: solo ftyp, meta, mdat y free
            n, t = struct.unpack(">I4s", b[i:i + 8])
            n = len(b) - i if n == 0 else struct.unpack(">Q", b[i + 8:i + 16])[0] if n == 1 else n
            if t not in (b"ftyp", b"meta", b"mdat", b"moov", b"free") or n < 8 or i + n > len(b):
                sale.append("una foto con una caja rara (%s)" % t.decode("latin-1"))
                break
            cab += b[i:i + n] if t in (b"meta", b"free") else b""
            i += n
        if b"Exif" in cab or b"rdf+xml" in cab or b"mime" in cab:
            sale.append("una foto con notas (EXIF o XMP)" + gps(b))
    return sale


def gps(q):
    return ", con el sitio" if b"GPS" in q or b"\x88\x25\0\x04" in q or b"\x25\x88\x04\0" in q else ""


# ---------------------------------------------------------------- abrir la web
class Web:
    def __init__(s, ruta):
        s.ruta, s.zip = ruta, zipfile.ZipFile(ruta) if os.path.isfile(ruta) else None
        s.nombres = [i.filename for i in s.zip.infolist() if not i.is_dir()] if s.zip else sorted(os.path.relpath(os.path.join(d, f), ruta).replace("\\", "/") for d, _, ff in os.walk(ruta) for f in ff)
        s.tmp = None
        self_ = [n for n in s.nombres if n.endswith("index.html")]
        s.raiz = min(self_, key=len)[:-len("index.html")] if self_ else ""

    def __getitem__(s, n):
        if s.zip:
            return s.zip.read(n)
        with open(os.path.join(s.ruta, n), "rb") as z:
            return z.read()

    def fichero(s, n):
        """Una ruta del disco con ese contenido, para quien necesita un fichero."""
        if not s.zip:
            return os.path.join(s.ruta, n)
        s.tmp = s.tmp or tempfile.TemporaryDirectory(prefix="mira_")
        f = os.path.join(s.tmp.name, n.replace("/", "_"))
        if not os.path.exists(f):
            with open(f, "wb") as z:
                z.write(s.zip.read(n))
        return f

    def indice(s):
        """Lo que pide la página: {(mundo, nombre): [trozos]} y todos los ficheros que nombra."""
        t = s[s.raiz + "index.html"].decode("utf-8")
        m = re.search(r'<script id="indice" type="application/json">(.*?)</script>', t, re.S)
        I = json.loads(m.group(1))
        D, C = {}, {}
        for w, v in I["mundos"].items():
            for k, e in v["datos"].items():
                D[w, k] = [s.raiz + q for q in e["t"]]
            C.update({(w, k): s.raiz + q for k, q in v["codigo"].items() if isinstance(q, str)})
        C.update({("", k): s.raiz + q for k, q in I.get("codigo", {}).items() if isinstance(q, str)})
        return D, C


def abre_packs(rutas):
    """Los paquetes, abiertos por node como los abre el navegador: (n.º, tabla, dtype, codec, bytes), de uno en uno."""
    p = subprocess.Popen(["node", os.path.join(AQUI, "abre_packs.mjs"), JUEGO], stdin=subprocess.PIPE, stdout=subprocess.PIPE, creationflags=0x4000 | 0x08000000)
    def dale():                                                                        # aparte: con miles de paquetes, la lista no cabe de una vez en la tubería y se esperarían el uno al otro
        try:
            for r in rutas:
                p.stdin.write(("|".join(r() if callable(r) else r) + "\n").encode())
            p.stdin.close()
        except OSError:
            pass
    threading.Thread(target=dale, daemon=True).start()
    f = p.stdout
    while True:
        h = f.read(4)
        if len(h) < 4:
            break
        i, k, d, q, e = f.read(struct.unpack("<I", h)[0]).decode().split("\t", 4)
        yield int(i), k, d, q, json.loads(e), f.read(struct.unpack("<I", f.read(4))[0])
    if p.wait():
        raise RuntimeError("node no ha podido abrir los paquetes")


# ---------------------------------------------------------------- todo junto
def iguales(W, otro):
    """Los ficheros de este zip que son, byte a byte, los de otro ya mirado."""
    with zipfile.ZipFile(otro) as z:
        v = {i.filename: (i.file_size, i.CRC) for i in z.infolist()}
    return {i.filename for i in W.zip.infolist() if v.get(i.filename) == (i.file_size, i.CRC)}


def mira_web(W, M, casas=None, di=print, ya=frozenset()):
    t0 = time.time()
    D, C = W.indice()
    pide = {f for l in D.values() for f in l} | set(C.values()) | {W.raiz + "index.html"}
    for n in W.nombres:
        M.texto("el nombre de un fichero", n)
        if n not in pide and not (n.endswith(".gz") and n[:-3] in pide):
            M.dudas.append((n, "un fichero que la página no pide: ¿ha quedado de otra vez?"))
    for (w, k), l in D.items():
        M.texto("el índice", k)
    junto = {l[0]: l for l in D.values() if len(l) > 1}
    otros = {f for l in junto.values() for f in l[1:]}
    for n in W.nombres:                                                               # lo que no es un paquete, uno a uno (y lo que va partido en trozos, junto)
        if n in otros or n.endswith(".pack") or n in ya and all(f in ya for f in junto.get(n, ())):
            continue
        b = b"".join(W[f] for f in junto.get(n, [n]))
        if n.endswith(".gz"):
            z = gzip.decompress(b)
            if n[:-3] not in W.nombres:
                M.bruto(n, z, texto=n[:-3].endswith(TEXTO))
            elif z != W[n[:-3]]:
                M.pon(n, "comprimido no dice lo mismo que sin comprimir")
        else:
            M.bruto(n, b, texto=n.endswith(TEXTO), propio=not re.search(r"(^|/)(carrera|ciudad|stage|tesla|wrap|sonido)", n))
    vistos = {}
    for (w, k), l in D.items():
        if l[0].endswith(".pack") and tuple(l) not in vistos and not all(f in ya for f in l):
            vistos[tuple(l)] = k
    di("  textos y fotos: %.0f s" % (time.time() - t0))
    L, abiertos = list(vistos), set()
    for i, k, d, q, e, b in abre_packs([lambda l=l: [W.fichero(f) for f in l] for l in L]):
        que = vistos[L[i]]
        abiertos.add(i)
        if k == "#" and len(abiertos) % 500 == 0:
            di("  … %d de %d paquetes, %.0f s" % (len(abiertos), len(L), time.time() - t0))
        donde = "%s, %s" % (que, {"#": "la cabecera", "!": "no es un paquete", ">": "lo que hay tras la última tabla"}.get(k, "tabla «%s»" % k))
        if k == ">":
            if b.strip(b"\0 "):
                M.pon(donde, "%d bytes que nadie pide" % len(b))
            continue
        if k != "#":
            M.texto(donde, k)
        if k == "#":                                                                   # de la cabecera, lo escrito: lo que ocupa cada tabla no dice nada
            h = json.loads(b)
            b = json.dumps([h.get("meta"), {q: {z: w for z, w in v.items() if z not in ("offset", "bytes", "rawBytes", "count", "stride", "shape", "codec", "dtype")} for q, v in h["arrays"].items()}] + [v for q, v in h.items() if q not in ("meta", "arrays")], ensure_ascii=False).encode()
        M.bruto(donde, b, d, texto=k == "#", propio="barrio" in que or "/" not in que)
        if casas is not None:
            casas.come(que, k, b, e)
    if len(abiertos) != len(L):                                                       # sin haberlos abierto todos no se puede decir que esté limpia
        raise RuntimeError("solo se han abierto %d paquetes de %d" % (len(abiertos), len(L)))
    di("  paquetes: %d, %.0f s" % (len(L), time.time() - t0))
    return D, C


# ---------------------------------------------------------------- el control: cada cosa, metida a propósito
def pack(cab, tablas, cola=b""):
    """Un paquete del juego con estas tablas, sin comprimir."""
    A, q = {}, b""
    for k, (d, b) in tablas.items():
        A[k] = {"dtype": d, "shape": [len(b)], "rawBytes": len(b), "codec": "raw", "offset": len(q), "bytes": len(b)}
        q += b + bytes(-len(b) % 8)
    j = json.dumps({"meta": cab, "arrays": A}, ensure_ascii=False).encode()
    j += b" " * (-(8 + len(j)) % 8)
    return b"VPK1" + struct.pack("<I", len(j)) + j + q + cola


def prueba(W, C):
    """Monta una web pequeña con ficheros de verdad de la grande, comprueba que sale limpia, y mete un secreto cada vez."""
    D, _ = W.indice()
    ver = lambda fin, no=(): next((k for (w, k), l in D.items() if k.endswith(fin) and len(l) == 1 and l[0] not in no), None)
    fich = {k: W[l[0]] for (w, k), l in D.items() if k in ("barrio/suelo/lugares.json", "barrio/suelo/red.json", "barrio/suelo/inicio.json", ver("0_-1.pack"), ver(".avif"), ver(".webp"))}
    cod = W[next(n for n in W.nombres if n.endswith(".js") and "sonido" in n)].decode("utf-8")
    fich["codigo.js"], fich["foto.jpg"], fich["foto.png"] = cod.encode(), next(W[n] for n in W.nombres if n.endswith(".jpg")), next(W[n] for n in W.nombres if n.endswith(".png"))
    npack, ntesela = "p.pack", ver("0_-1.pack")
    r = np.random.default_rng(5)
    base = {"meta": {"lado": 250}, "t": {"xy": ("f32", np.round(r.uniform(-300, 900, 4000), 2).astype("<f4").tobytes()), "i": ("u32", r.integers(0, 60000, 3000).astype("<u4").tobytes()), "b": ("u8", r.integers(0, 256, 9001).astype("u1").tobytes())}}
    refs, r7, osm = sorted(q for q in C["refs"] if q[:7].isdigit() and q[0] != "0"), C["refs7"][C["refs7"] >= 1000000], C["osm"]
    ref, rus = refs[777], next(iter(sorted(C["rusticas"])))
    rusl = next(q for q in sorted(C["refs"]) if q.startswith(rus))
    M0 = Mira(C)
    calle, num = next((q, n) for q in sorted(M0.nombre) for n in sorted(M0.nombre[q]) if q.isalpha() and 5 < len(q) < 12 and n.isdigit() and len(n) == 2)
    P = {q[0]: q[1:] for q in C["pares"]}
    (e, n), (lo, la), (ro, ra), (gx, gy) = [P["el punto 0,0, en " + q] for q in ("metros", "grados", "radianes", "metros de Google")]
    (clo, cla) = P["el centro del encargo, en grados"]
    sx, sy = C["sitios"]["salida"]
    i32 = lambda *v: np.array(v, "<i4").tobytes()
    f32 = lambda *v: np.array(v, "<f4").tobytes()
    f64 = lambda *v: np.array(v, "<f8").tobytes()
    js = lambda t: {"codigo.js": (cod + "\n" + t).encode()}
    def jl(**k):
        d = json.loads(fich["barrio/suelo/lugares.json"])
        d[3].update(k)
        return {"barrio/suelo/lugares.json": json.dumps(d, ensure_ascii=False).encode()}
    def pk(meta=None, cola=b"", **t):
        return {npack: pack({**base["meta"], **(meta or {})}, {**base["t"], **t}, cola)}
    grano = base["t"]["b"][1]
    exif = lambda q: b"Exif\0\0MM\0*\0\0\0\x08" + q
    gpsx = exif(b"\0\x01\x88\x25\0\x04\0\0\0\x01\0\0\0\x1aGPS " + ("%.5f %.5f" % (la, lo)).encode())
    jpg, png, web, avi = fich["foto.jpg"], fich["foto.png"], fich[ver(".webp")], fich[ver(".avif")]
    trozo = lambda t, q: struct.pack(">I", len(q)) + t + q + struct.pack(">I", __import__("zlib").crc32(t + q))
    riff = lambda t, q: (lambda c: b"RIFF" + struct.pack("<I", len(c) + 4) + b"WEBP" + c)(web[12:] + t + struct.pack("<I", len(q)) + q + bytes(len(q) % 2))
    gms = lambda v: "%d° %d' %.1f\"" % (int(abs(v)), int(abs(v) % 1 * 60), abs(v) * 60 % 1 * 60)
    CASOS = [
        ("referencia catastral en un dato", jl(ref=ref), "referencia"), ("referencia de 20 letras en el código", js("//" + ref + "0001AB"), "referencia"), ("en minúsculas", js("//" + ref.lower()), "referencia"),
        ("sus 7 primeros números, en el código", js("x=[1,%s,3]" % ref[:7]), "7 primeros"), ("sus 7 primeros números, como número en un dato", jl(id=int(ref[:7])), "7 primeros"),
        ("referencia de una finca de campo", js("//" + rusl), "referencia"), ("sus 7 primeras letras", js("//" + rus), "referencia"),
        ("referencia en la cabecera de un paquete", pk({"casa": ref}), "referencia"), ("referencia de nombre de una tabla", pk(**{ref: ("u8", grano[:99])}), "referencia"),
        ("referencia en letras dentro de una tabla", pk(b=("u8", grano[:501] + ref.encode() + grano[501:])), "referencia"), ("y en letras de dos bytes", pk(b=("u8", grano[:501] + ref.encode("utf-16-le") + grano[501:])), "referencia"),
        ("40 referencias en 4 bytes", pk(q=("u32", r7[500:540].astype("<u4").tobytes())), "7 primeros"), ("40 en 4 bytes con decimales", pk(q=("f32", r7[500:540].astype("<f4").tobytes())), "7 primeros"),
        ("40 en 8 bytes", pk(q=("i32", r7[500:540].astype("<i8").tobytes())), "7 primeros"), ("una en 8 bytes con decimales, descolocada", pk(b=("u8", grano[:501] + f64(r7[500]) + grano[501:])), "7 primeros"),
        ("calle con número en un dato", jl(nombre="%s %s" % (calle, num)), "calle con su número"), ("calle, nº número en el código", js('a="Calle %s, nº %s"' % (calle.title(), num)), "calle con su número"),
        ("un campo «numero»", jl(numero=int(num)), "un campo"), ("un número de OpenStreetMap en un dato", jl(osm=int(osm[9000])), "OpenStreetMap"), ("en el código", js("x=%d" % osm[9000]), "OpenStreetMap"),
        ("40 de OpenStreetMap en 4 bytes", pk(q=("u32", osm[osm < 2**32][5000:5040].astype("<u4").tobytes())), "OpenStreetMap"), ("40 en 8 bytes", pk(q=("u32", osm[9000:9040].astype("<i8").tobytes())), "OpenStreetMap"), ("uno en 8 bytes con decimales", pk(q=("u32", osm[9000:9001].astype("<f8").tobytes())), "OpenStreetMap"),
        ("el punto 0,0 en metros, en un dato", jl(o=[e, n]), "en metros"), ("en el código", js("x=%d,y=%d" % (e, n)), "en metros"), ("con puntos", js("//%s %s" % tuple("{:,}".format(int(round(v))).replace(",", ".") for v in (e, n))), "0,0"), ("un punto cualquiera en metros", js("x=%.1f,y=%.1f" % (e + 412.3, n - 830.1)), "en metros"), ("el cuadro del kilómetro", js("//%d%s_%d_%d" % (int((lo + 180) // 6) + 1, "CDEFGHJKLMNPQRSTUVWX"[int((la + 80) // 8)], int(e) // 1000, int(n) // 1000)), "cuadro"),
        ("en grados, con 6 cifras", js("//%.6f, %.6f" % (la, lo)), "en grados"), ("con 3 cifras", js("[%.3f,%.3f]" % (lo, la)), "en grados"), ("con coma", js("//%s / %s" % (("%.4f" % la).replace(".", ","), ("%.4f" % lo).replace(".", ","))), "en grados"), ("con grados y minutos", js("//%s N %s W" % (gms(la), gms(lo))), "minutos"), ("el centro del encargo, en grados", jl(c=[round(cla, 5), round(clo, 5)]), "en grados"),
        ("en metros, 8 bytes", pk(q=("f32", f64(e, n))), "8 bytes"), ("en grados, 8 bytes, descolocado", pk(b=("u8", grano[:501] + f64(lo, la) + grano[501:])), "8 bytes"), ("el centro en grados, 8 bytes", pk(q=("f32", f64(round(cla, 5), round(clo, 5)))), "8 bytes"), ("en radianes, 8 bytes", pk(q=("f32", f64(ro, ra))), "8 bytes"), ("en metros de Google, 8 bytes", pk(q=("f32", f64(gx, gy))), "8 bytes"),
        ("en metros, 4 bytes", pk(q=("f32", f32(1, e, n))), "4 bytes"), ("en metros enteros, 4 bytes", pk(q=("i32", i32(1, e, n))), "4 bytes"), ("en grados, 4 bytes", pk(q=("f32", f32(la, lo))), "4 bytes"),
        ("la salida de aquí en un dato", jl(x=sx, y=sy), "salida"), ("en el inicio", {"barrio/suelo/inicio.json": json.dumps({"x": sx, "y": sy, "rumbo": 1}).encode()}, "salida"), ("en 4 bytes", pk(q=("f32", f32(sx, sy, 3))), "salida"), ("en milímetros", pk(q=("i32", i32(round(sx * 1000), round(sy * 1000)))), "salida"), ("en 8 bytes", pk(q=("f32", f64(sx, sy))), "salida"),
        ("EXIF con el sitio, en un jpg", {"foto.jpg": jpg[:2] + b"\xff\xe1" + struct.pack(">H", len(gpsx) + 2) + gpsx + jpg[2:]}, "con el sitio"), ("comentario en un jpg", {"foto.jpg": jpg[:2] + b"\xff\xfe\0\x0ahola que" + jpg[2:]}, "comentario"),
        ("EXIF en un png", {"foto.png": png[:33] + trozo(b"eXIf", gpsx[6:]) + png[33:]}, "eXIf"), ("texto en un png", {"foto.png": png[:33] + trozo(b"tEXt", b"Comment\0hola") + png[33:]}, "tEXt"),
        ("EXIF en un webp", {ver(".webp"): riff(b"EXIF", gpsx[6:])}, "EXIF"), ("XMP en un webp", {ver(".webp"): riff(b"XMP ", b"<x:xmpmeta/>")}, "XMP"), ("notas en un avif", {ver(".avif"): avi + struct.pack(">I", 8 + len(gpsx)) + b"free" + gpsx}, "notas"),
        ("algo pegado al final de una foto", {"foto.jpg": jpg + b"calle"}, "de más"), ("algo pegado al final de un paquete", pk(cola=b"\x07hola\0\0\0"), "nadie pide"),
        ("referencia en el nombre de un fichero", {"casa_%s.json" % ref: b"[]"}, "referencia")]

    class Mini:
        raiz = ""

        def __init__(s, mas):
            s.f = {**fich, npack: pack(base["meta"], base["t"]), **mas}
            s.nombres, s.tmp = ["index.html"] + list(s.f), None

        def indice(s):
            return {("barrio", k): [k] for k in s.f}, {}

        def __getitem__(s, k):
            return b"<html></html>" if k == "index.html" else s.f[k]

        def fichero(s, k):
            s.tmp = s.tmp or tempfile.TemporaryDirectory(prefix="mira_")
            f = os.path.join(s.tmp.name, k.replace("/", "_"))
            with open(f, "wb") as z:
                z.write(s.f[k])
            return f

    M = Mira(C)
    mira_web(Mini({}), M, di=lambda t: 0)
    print("la web pequeña, limpia: %s" % ("sí" if not M.mal else "NO: %s" % M.mal[:4]))
    fallos = bool(M.mal)
    for que, mas, espera in CASOS:
        M.mal = []
        q = Mini(mas)
        q.nombres = ["index.html"] + list(mas)                                         # solo lo que cambia: lo demás ya ha salido limpio
        q.f = mas
        mira_web(q, M, di=lambda t: 0)
        ve = [z for _, z in M.mal if espera.lower() in z.lower()]
        fallos |= not ve
        print("  %-52s %s" % (que, "lo ve" if ve else "NO LO VE  (%s)" % [z for _, z in M.mal][:3]))
    print("%d cosas metidas a propósito; %s" % (len(CASOS), "las ve todas" if not fallos else "FALLA"))
    return fallos


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    t0 = time.time()
    if len(sys.argv) < 2 or not os.path.exists(sys.argv[1]):
        print(__doc__)
        return 2
    C, W = cofre(), Web(sys.argv[1])
    if "--prueba" in sys.argv:
        return 1 if prueba(W, C) else 0
    M, casas = Mira(C), None
    if "--casas" in sys.argv:
        sys.path.insert(0, AQUI)
        import casas_que_destacan
        casas = casas_que_destacan.Casas(DATOS)
    print("%s: %d ficheros" % (os.path.basename(os.path.abspath(sys.argv[1])), len(W.nombres)))
    ya = frozenset()
    if "--desde" in sys.argv:
        ya = iguales(W, sys.argv[sys.argv.index("--desde") + 1])
        print("  ya mirados en el otro: %d; nuevos o cambiados: %d" % (len(ya), len(W.nombres) - len(ya)))
        for n in [n for n in W.nombres if n not in ya][:40]:
            print("    " + n)
    mira_web(W, M, casas, ya=ya)
    if casas:                                                                          # lo que señala una casa sin nombrarla. La lista no se guarda ni se manda: solo sale por aquí
        L, z = casas.cuenta(C["sitios"]["centro"])
        q = z["centro"]
        print("  casas: %d miradas, destacan %d. Alrededor del centro, %d triángulos por metro de fachada; el sitio corriente, %d; tiene más detalle el %.0f %% de los sitios" % (len(z["E"]), len(L), q["detalle"], q["mapa"], q["puesto"]))
        for r in L[:30]:
            print("    (%d, %d) %s" % (r["x"], r["y"], "; ".join(r["por"])))
        if q["puesto"] < 10:
            M.pon("el conjunto", "alrededor del centro hay más detalle que en casi todo el mapa")
        for r in L:
            if r["nota"] >= 3:
                M.pon("una casa en (%d, %d)" % (r["x"], r["y"]), "una casa que destaca mucho más que las demás")
    por = {}
    for d, q in M.mal:
        por.setdefault(re.sub(r" \(\d+( veces)?\)", "", q), []).append(d)
    for q, d in por.items():
        d = list(dict.fromkeys(d))
        print("  SECRETO: %s, en %d sitio%s: %s" % (q, len(d), "s" * (len(d) > 1), "; ".join(d[:4])))
    for d, q in M.dudas[:12]:
        print("  aviso: %s, %s" % (d, q))
    print("%s (%.0f s)" % ("LIMPIA: ni referencias, ni portales, ni coordenadas, ni la salida de aquí" if not por else "NO SE SUBE: lleva %d clases de secreto" % len(por), time.time() - t0))
    return 1 if por else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as x:                                                            # si no ha podido mirarla, tampoco se sube
        import traceback
        traceback.print_exc()
        print("NO SE SUBE: no he podido mirarla (%s)" % type(x).__name__)
        sys.exit(2)
