# -*- coding: utf-8 -*-
"""La gente del barrio, paso 1: baja las personas vestidas de verano, los niños, los dos perros y los movimientos que no tenía la ciudad. Todo de Microsoft Rocketbox (MIT).
    python -I gente_baja.py            # deja todo en tu-barrio/bajado/gente/fuente; vuelve a bajar solo lo que falte
Las texturas llegan en TGA de 12 MB: se reducen al vuelo y solo se guarda la pequeña."""
import concurrent.futures as cf
import io
import json
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
import urllib.request

from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
OBRA = os.path.join(os.path.dirname(AQUI), "bajado", "gente")
ARBOL = _JUEGO + "/registros/gente/arbol.json"
QUIEN = {"Adults": ["Female_Adult_01", "Female_Adult_03", "Female_Adult_08", "Female_Adult_12", "Female_Adult_13", "Female_Adult_17", "Male_Adult_01", "Male_Adult_09", "Male_Adult_11", "Male_Adult_16"],
         "Children": ["Female_Child_01", "Female_Child_02", "Male_Child_01", "Male_Child_02"],
         "Professions": ["Sports_Male_04", "Sports_Female_02", "Business_Female_02", "Sports_Male_01", "Sports_Female_01"]      # de los dos ultimos solo se usan las pantorrillas y los pies, para los que estan en la arena
        }
PERROS = ["Dog_Beagle_01", "Dog_GermanShepard_01"]
QUE = ["walk_slow_01", "walk_slow_02", "walk_stroll_01", "walk_stroll_02", "run_slow_01", "run_slow_02", "crouch_idle", "crouch_gestic", "sit_chair_idle_relaxed_01", "idle_breathe_01", "idle_breathe_02", "gestic_talk_relaxed_01", "gestic_listen_relaxed_01", "hold_bag_idle", "hold_bag_idle_01", "idle_stretch_arms_01", "walk_fast_01"]
LADO = {"body_color": 1024, "head_color": 512, "opacity_color": 512, "body_normal": 512, "head_normal": 256}
BASE = "https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/"


def trae(p):
    for v in range(4):
        try:
            r = urllib.request.Request(BASE + p, headers={"User-Agent": "Mozilla/5.0"})
            return urllib.request.urlopen(r, timeout=120).read()
        except OSError:
            if v == 3:
                raise


def main():
    arbol = {p: s for p, s in json.load(open(ARBOL))}
    d = os.path.join(OBRA, "fuente")
    os.makedirs(d, exist_ok=True)
    T = []
    for g, qs in QUIEN.items():
        for q in qs:
            b = "Assets/Avatars/%s/%s/" % (g, q)
            T.append((b + "Export/%s.fbx" % q, os.path.join(d, q + ".fbx"), 0))
            for p in arbol:
                if p.startswith(b + "Textures/") and p.lower().endswith(".tga"):
                    que = "_".join(p.rsplit(".", 1)[0].lower().rsplit("_", 2)[1:])
                    if que in LADO and "_glasses_" not in p:                  # las gafas tienen su propia lamina «opacity»: pisaba la de los mechones
                        T.append((p, os.path.join(d, "%s_%s.png" % (q, que.replace("_color", ""))), LADO[que]))
    for q in PERROS:
        b = "Assets/Animals/%s/" % q
        T.append((b + "Export/%s.fbx" % q, os.path.join(d, q + ".fbx"), 0))
        for p in arbol:
            if p.startswith(b + "Textures/") and p.lower().endswith(("_color.tga", "_bump.tga")):
                T.append((p, os.path.join(d, "%s_%s.png" % (q, "piel" if "_color" in p else "bulto")), 512))
    for g in "fm":
        for m in QUE:
            for q in ("static", "xy", "xyz"):
                p = "Assets/Animations/all_animations_max_motextr_%s/%s_%s.max.fbx" % (q, g, m)
                if p in arbol:
                    T.append((p, os.path.join(d, "mov_%s_%s.fbx" % (g, m)), 0))
                    break

    def uno(t):
        p, a, lado = t
        if os.path.exists(a):
            return 0
        b = trae(p)
        if lado:
            im = Image.open(io.BytesIO(b))
            im = im.convert("RGBA" if "opacity" in p.lower() else "RGB").resize((lado, lado), Image.LANCZOS)
            im.save(a + ".nuevo", "PNG")
            os.replace(a + ".nuevo", a)
        else:
            assert len(b) == arbol[p], (p, len(b), arbol[p])
            with open(a, "wb") as f:
                f.write(b)
        return len(b)
    with cf.ThreadPoolExecutor(8) as x:
        n = sum(x.map(uno, T))
    print(len(T), "ficheros, %.0f MB bajados" % (n / 1e6))


if __name__ == "__main__":
    main()
