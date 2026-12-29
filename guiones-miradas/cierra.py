# -*- coding: utf-8 -*-
"""Cerrar fichas: las capturas de la calle se vacian en el momento y su ruta se apunta en SOBRA-YA.txt para que se quiten.

Una captura se vacia cuando todas las casas que se ven en ella tienen ya su ficha y el parte de la calle esta escrito.
De la calle solo queda la ficha: medidas, colores, tipo de puerta y de tapia.

Uso: cierra.py laminas REF ...          vacia las laminas de esas fincas (con ficha)
     cierra.py calle TROZO ...          vacia las capturas de esas calles que ya no hagan falta
     cierra.py ruta RUTA ...            vacia capturas sueltas de miradas/vistas (pruebas)
     cierra.py cuenta                   cuantas capturas con imagen quedan
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import red
from vistas_de import llano

CASA = os.path.dirname(red.RAIZ)
SOBRA = os.path.join(CASA, "SOBRA-YA.txt")
VISTAS = os.path.join(red.RAIZ, "vistas")
LAMINAS = os.path.join(red.RAIZ, "laminas")
FICHAS = os.path.join(red.RAIZ, "fichas")


def vacia(rutas):
    """Deja el fichero en cero bytes (la imagen ya no esta) y apunta su ruta para que lo quite quien limpia."""
    apuntadas = set(open(SOBRA, encoding="utf-8").read().splitlines()) if os.path.exists(SOBRA) else set()
    n = 0
    with open(SOBRA, "a", encoding="utf-8", newline="\n") as s:
        for r in rutas:
            r = os.path.abspath(r)
            if not (r.startswith(VISTAS + os.sep) or r.startswith(LAMINAS + os.sep)) or not os.path.isfile(r):
                continue
            with open(r, "wb"):
                pass
            n += 1
            if r not in apuntadas:
                s.write(r + "\n")
    return n


def con_imagen():
    return [os.path.join(d, f) for raiz in (VISTAS, LAMINAS) for d, _, fs in os.walk(raiz) for f in fs
            if f.lower().endswith((".jpg", ".png")) and os.path.getsize(os.path.join(d, f)) > 0]


def main():
    que, args = sys.argv[1], sys.argv[2:]
    if que == "laminas":
        r = [os.path.join(LAMINAS, f) for f in os.listdir(LAMINAS) if any(f.startswith(a) for a in args)]
        sin = [a for a in args if not any(f.startswith(a) for f in os.listdir(FICHAS))]
        if sin:
            print("no se cierran, les falta la ficha:", sin)
        r = [f for f in r if not any(os.path.basename(f).startswith(a) for a in sin)]
        print(vacia(r), "laminas vaciadas")
    elif que == "ruta":
        r = []
        for a in args:
            r += [os.path.join(d, f) for d, _, fs in os.walk(a) for f in fs if f.lower().endswith((".jpg", ".png"))] if os.path.isdir(a) else [a]
        print(vacia(r), "capturas vaciadas")
    elif que == "calle":
        import alzado as A
        b = json.load(open(os.path.join(red.RAIZ, "base.json"), encoding="utf-8"))
        hechas = {f[:14] for f in os.listdir(FICHAS) if f.endswith(".json")}
        faltan = set()
        for k, v in b.items():
            if v["ocupa"] and k not in hechas:
                for f in v["frentes"]:
                    if f["da"]:
                        faltan |= {c["n"] for c in A.candidatas(*f["linea"], cerca=18)[0]}
        mias = [n for n, v in A.miradas().items() if any(llano(a) in llano(v.get("calle") or "") for a in args)]
        sobra = [n for n in mias if n not in faltan]
        print(vacia([os.path.join(A.PASEO, n + ".jpg") for n in sobra]), "capturas vaciadas;", len(mias) - len(sobra), "siguen haciendo falta para otras casas")
        nom = [llano(a).replace(" ", "") for a in args]
        print(vacia([os.path.join(LAMINAS, f) for f in os.listdir(LAMINAS) if any(f.startswith(p + n + "_") for n in nom for p in ("tira_", "suelo_", "cerca_"))]), "laminas de la calle vaciadas")
        ind = os.path.join(A.PASEO, "miradas.json")
        d = json.load(open(ind, encoding="utf-8"))
        cer = os.path.join(A.PASEO, "cerradas.json")
        c = json.load(open(cer, encoding="utf-8")) if os.path.exists(cer) else {}
        for n in sobra:
            c[n] = d.pop(n)
        json.dump(d, open(ind, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        json.dump(c, open(cer, "w", encoding="utf-8"), ensure_ascii=False, indent=0)      # solo desde donde se miro, sin imagen
    if que == "cuenta" or True:
        print("quedan", len(con_imagen()), "capturas y laminas con imagen")


if __name__ == "__main__":
    main()
