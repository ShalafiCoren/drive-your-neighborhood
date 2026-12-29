# -*- coding: utf-8 -*-
"""Prepara la versión local del barrio: compila su página, junta los datos en una carpeta nueva de listo\\, comprueba en un Chrome sin ventana que carga y se conduce, y solo entonces la pone como la buena.

    python -I publica_barrio.py [--sin-probar]
    python -I publica_barrio.py --otra-vez v20261223-1214      # prueba y pone una ya montada, sin compilar (si fallo por algo de fuera: la tarjeta llena, el equipo cargado)

Esto se queda en este ordenador: no se sube, no se empaqueta y no lo toca lo que monta la versión pública. Los modelos del coche se enlazan con los de la última versión publicada del juego (no ocupan dos veces).
Necesita la carpeta de trabajo del juego original, con herramientas\\publica.py, listo\\ y juego\\node_modules (JUEGOS_DIR; por defecto, rallybench al lado de esta carpeta).
No está en el repositorio drive-your-tesla. Si existe TURNO_PY, antes de probar le pregunta si caben 3000 MiB en la tarjeta.
"""
import json
import os
import re
import shutil
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
BARRIO = os.path.dirname(AQUI)
JUEGOS = os.environ.get("JUEGOS_DIR", os.path.join(os.path.dirname(BARRIO), "rallybench")).replace("\\", "/")
sys.path.insert(0, JUEGOS + "/herramientas")
import publica as P  # noqa: E402

CIUDAD = P.LISTO.replace("\\", "/")
LISTO = P.LISTO = BARRIO + "/listo"
P.REG = BARRIO + "/registros/publica"
HACE_FALTA = re.compile(r"^(assets/(tesla/(?!driver|prueba)|grade/|stage/tex|car/pano|audio/|ciudad/aparcados)|icons/)")


def enlaza(de, a):
    os.makedirs(os.path.dirname(a), exist_ok=True)
    os.link(de, a)


def copia(de, a):
    """Lo que se reescribe en el sitio no se puede enlazar: cambiaria tambien la version publicada."""
    os.makedirs(os.path.dirname(a), exist_ok=True)
    shutil.copyfile(de, a)


def compila(destino):
    conf = P.REG + "/barrio.vite.mjs"
    o = {"root": JUEGOS + "/juego", "base": "./", "configFile": False, "publicDir": False, "cacheDir": P.REG + "/cache", "logLevel": "warn",
         "build": {"outDir": destino, "emptyOutDir": False, "target": "es2023", "assetsDir": "code", "chunkSizeWarningLimit": 4000, "rollupOptions": {"input": JUEGOS + "/juego/calle.html"}}}
    with open(conf, "w", encoding="utf-8") as f:
        f.write("// Lo escribe publica_barrio.py.\nexport default " + json.dumps(o, indent=1) + ";\n")
    c, t = P.normal("compila", 240, "node", JUEGOS + "/juego/node_modules/vite/bin/vite.js", "build", "--config", conf)
    if c or not os.path.isfile(destino + "/calle.html"):
        raise RuntimeError("no compila:\n" + t[-3000:])
    os.replace(destino + "/calle.html", destino + "/index.html")


def prueba_y_pone(v, o, apunta):
    import subprocess
    turno = os.environ.get("TURNO_PY")                                   # en un equipo que reparte la tarjeta por turnos: el guion que dice si cabe
    if turno:
        r = subprocess.run([sys.executable, "-I", turno, "cabe", "3000", "240"], capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            raise RuntimeError("montada pero sin probar: " + (r.stdout or "").strip() + " Repite con --otra-vez " + v)
    P.di("probando en Chrome sin ventana")
    c, t = P.normal("prueba", 240, P.PY_CHROME, "-I", AQUI + "/prueba_barrio.py", v)
    print(t.strip())
    if c:
        raise RuntimeError("no pasa la prueba; sigue la de antes")
    o["probada"] = True
    apunta()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(P.REG, exist_ok=True)
    os.makedirs(LISTO, exist_ok=True)
    if "--otra-vez" in sys.argv:
        v = sys.argv[sys.argv.index("--otra-vez") + 1]
        f_ = LISTO + "/" + v + "/version.json"
        with open(f_, encoding="utf-8") as f:
            o = json.load(f)

        def apunta():
            with open(f_, "w", encoding="utf-8") as f:
                json.dump(o, f, ensure_ascii=False)
        prueba_y_pone(v, o, apunta)
        P.pon(v)
        P.di("lista: ya se abre la", v)
        return 0
    v = time.strftime("v%Y%m%d-%H%M")
    destino = LISTO + "/" + v
    os.makedirs(destino)
    P.di("compilando")
    compila(destino)
    codigo = [os.path.relpath(os.path.join(d, n), destino).replace("\\", "/") for d, _, ff in os.walk(destino) for n in ff]
    with open(CIUDAD + "/actual.txt", encoding="utf-8") as f:
        ciudad = CIUDAD + "/" + f.read().strip()
    fich = {}
    for d, _, ff in os.walk(ciudad):
        for n in ff:
            f = os.path.join(d, n).replace("\\", "/")
            r = f[len(ciudad) + 1:]
            if HACE_FALTA.match(r):
                enlaza(f, destino + "/" + r)
                fich[r] = [os.path.getsize(f), 0, ""]
    sitios = [(BARRIO + "/datos/orto", "barrio/orto")] + [(AQUI + "/" + k, "barrio/" + k) for k in ("teselas", "suelo", "materiales", "letreros", "cosas", "plantas", "cielo", "anillo", "anillo_suelo")]
    for carpeta, a in sitios:
        for n in sorted(os.listdir(carpeta)) if os.path.isdir(carpeta) else ():
            if n.endswith((".pack", ".json", ".jpg", ".webp")) and not n.startswith("hoja") and n not in ("muros_c.webp", "muros_n.webp"):      # las hojas son para mirarlas, y esas dos son de antes
                (enlaza if a in ("barrio/teselas", "barrio/anillo", "barrio/anillo_suelo") else copia)(carpeta + "/" + n, "%s/%s/%s" % (destino, a, n))
                fich["%s/%s" % (a, n)] = [os.path.getsize(carpeta + "/" + n), 0, ""]
    copia(AQUI + "/indice.json", destino + "/barrio/indice.json")
    copia(AQUI + "/cosas_mallas.pack", destino + "/barrio/cosas_mallas.pack")
    fich["barrio/cosas_mallas.pack"] = [0, 0, ""]
    copia(AQUI + "/coches.pack", destino + "/barrio/coches.pack")
    fich["barrio/coches.pack"] = [os.path.getsize(AQUI + "/coches.pack"), 0, ""]
    for k in ("mar.pack", "lejos.pack", "lejos.webp", "gente.pack", "gente_sitios.json", "indice_lejos.json"):
        if os.path.isfile(AQUI + "/" + k):
            copia(AQUI + "/" + k, destino + "/barrio/" + k)
            fich["barrio/" + k] = [os.path.getsize(AQUI + "/" + k), 0, ""]
    fich["barrio/indice.json"] = [0, 0, ""]
    o = {"version": v, "fecha": time.strftime("%Y-%m-%d %H:%M"), "megas": round(sum(q[0] for q in fich.values()) / 1e6, 1), "probada": False, "codigo": codigo, "ficheros": fich}

    def apunta():
        with open(destino + "/version.json", "w", encoding="utf-8") as f:
            json.dump(o, f, ensure_ascii=False)
    apunta()
    P.di("%d ficheros, %.0f MB" % (len(fich), o["megas"]))
    if "--sin-probar" not in sys.argv:
        prueba_y_pone(v, o, apunta)
    P.pon(v)
    P.di("lista: ya se abre la", v)
    for q in P.versiones()[:-3]:
        if q != P.actual():
            P.quita(q)
            P.di("retirada la", q)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as e:
        P.di("NO SE HA PUBLICADO:", e)
        sys.exit(1)
