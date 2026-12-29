# -*- coding: utf-8 -*-
"""Hace plantas.pack con todas las especies de especies.py y apunta en especies.json cuales tienen ya modelo.
    python -X utf8 -I haz_plantas.py            # rehace solo las que han cambiado (guarda cada una en _hechas/)
    python -X utf8 -I haz_plantas.py prueba=RUTA/plantas.pack      # lo mismo, sin tocar el del mundo: para la copia de prueba (drive-your-tesla/obra_dia/copia.py)
Tarda unos segundos por planta, en el procesador."""
import hashlib, inspect, json, os, sys, time
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
from concurrent.futures import ProcessPoolExecutor
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, _JUEGO + "/pipeline/lib"]
import pack, planta, especies, mechones  # noqa: E402

GUARDA = os.path.join(AQUI, "_hechas"); os.makedirs(GUARDA, exist_ok=True)
codigo = open(os.path.join(AQUI, "planta.py"), "rb").read()


def firma(f):
    """La receta de una planta: su linea, y todas las funciones de especies.py que usa."""
    vistas, pila, t = set(), [f], codigo
    while pila:
        g = pila.pop(); c = g.__code__
        if c in vistas: continue
        vistas.add(c); t += inspect.getsource(g).encode() if g.__name__ != "<lambda>" else repr((c.co_code, c.co_consts, g.__defaults__)).encode()
        for k in c.co_names + tuple(n for q in c.co_consts if hasattr(q, "co_names") for n in q.co_names):
            h = getattr(especies, k, None)
            if inspect.isfunction(h) and h.__module__ == "especies": pila.append(h)
    return hashlib.sha1(t).hexdigest()[:12]


def una(n, j):
    """Hace una variante, o la saca de _hechas si su receta no ha cambiado."""
    e = especies.LISTA[n]; f = e["hace"][j]; t = time.time(); clave = firma(f) + str(e["celda"]); fich = os.path.join(GUARDA, "%02d_%d.npz" % (n, j))
    if os.path.exists(fich):
        z = np.load(fich, allow_pickle=False)
        if str(z["firma"]) == clave: return dict(hojas=z["hojas"], palos=z["palos"], meta=json.loads(str(z["meta"]))), "guardada"
        z.close()
    q = planta.compila(f(), e["celda"]); np.savez_compressed(fich, hojas=q["hojas"], palos=q["palos"], meta=json.dumps(q["meta"]), firma=clave); return q, "%.1f s" % (time.time() - t)


def baja():
    if sys.platform == "win32": import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)      # prioridad baja


def main():
    baja(); todas = [(n, j) for n, e in especies.LISTA.items() for j in range(len(e["hace"]))]
    with ProcessPoolExecutor(4, initializer=baja) as x: hechas = dict(zip(todas, x.map(una, *zip(*todas))))
    H, K, variantes, esp, nh, nk, t0 = [], [], [], {}, 0, 0, time.time()
    for n, e in especies.LISTA.items():
        esp[n] = []
        for j, f in enumerate(e["hace"]):
            q, nota = hechas[n, j]
            m = q["meta"]; [g.update(first=g["first"] + nh) for g in m["grupos"]]; m.update(especie=n, palos=nk, tinte=e["tinte"], corteza=[planta.color(c).tolist() for c in e["corteza"]], viento=e["viento"], dibujo=e["dibujo"], **({"tonos": e["tonos"][j]} if "tonos" in e else {}), **({"remate": e["remate"][j]} if "remate" in e else {}), **({"brote": e["brote"][j]} if "brote" in e else {}), **{k: e[k] for k in ("lejos", "fino") if k in e}); esp[n].append(len(variantes)); variantes.append(m)
            H.append(q["hojas"]); K.append(q["palos"]); nh += len(q["hojas"]); nk += len(q["palos"]); print("%2d.%d  %6d piezas %5d nudos  alto %.2f a %.2f  radio %.2f  %s" % (n, j, len(q["hojas"]), len(q["palos"]), m["suelo"], m["techo"], m["radio"], nota), flush=True)
    lam, dice, _ = mechones.hace(); prueba = next((x[7:] for x in sys.argv[1:] if x.startswith("prueba=")), ""); b = pack.write_pack(prueba or os.path.join(AQUI, "plantas.pack"), dict(variantes=variantes, especies=esp, mechones=dice), dict(hojas=np.concatenate(H), palos=np.concatenate(K), mechones=lam))
    if prueba: print("%.1f MB, solo para probar: %s" % (b / 1e6, prueba)); return
    p = os.path.join(AQUI, "especies.json"); t = json.load(open(p, encoding="utf-8")); [x.update(modelo=x["n"] in esp) for x in t["especies"]]; json.dump(t, open(p, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print("%.1f MB · %d variantes · %.0f s" % (b / 1e6, len(variantes), time.time() - t0))


if __name__ == "__main__":
    main()
