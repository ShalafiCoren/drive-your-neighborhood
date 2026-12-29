# -*- coding: utf-8 -*-
"""Comprueba lo escrito en un vistazo.   python -I valida_vistazo.py 000 [001 …]     sin numeros: cuenta lo que hay hecho"""
import json, os, re, sys
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vistazo")
COL = set(re.findall(r"`(\w+)`", open(os.path.join(os.path.dirname(S), "VISTAZO.md"), encoding="utf-8").read().split("## Los colores")[1]))
FLOR = {"fucsia", "morada", "roja", "naranja", "rosa", "blanca", "amarilla"}
IND = json.load(open(os.path.join(S, "indice.json"), encoding="utf-8"))
CASA = {"plantas": int, "pared": COL, "acabado": {"liso", "rugoso", "ladrillo", "piedra", "azulejo"}, "pared2": COL, "donde2": {"planta_alta", "bandas", "pilastras", "recuadros", "frente"}, "recerco": COL, "zocalo": dict,
        "bajo": {"cerrado", "porche", "arcos", "pilares", "garaje", "local"}, "toldo": list, "tejadillo": COL, "alta": str, "peto": {"balaustres", "barrotes", "obra", "cristal"}, "color_peto": COL, "toldo_alto": list,
        "contraventana": COL, "persiana": COL, "reja": COL, "cubierta": {"teja", "plana", "mixta"}, "teja": COL, "frontones": int, "chimeneas": int, "chimenea": {"torre", "corta", "tubo"}, "pergola": COL, "aires": int}
TAPIA = {"se_ve": bool, "alto": (int, float), "base": dict, "encima": list, "tela": COL, "pilares": dict, "puerta": dict, "cochera": dict, "plantas": list}
OBRA = {"liso", "rugoso", "ladrillo", "losa", "laja", "mamposteria", "azulejo", "bloque"}
TIPO, PORT = {"barrotes", "chapa", "mixta", "lamas", "madera"}, {"arco", "recta", "teja"}


def campo(e, v, regla, donde):
    if v is None:
        return
    if isinstance(regla, set):
        if v not in regla:
            e.append("%s: %r no vale" % (donde, v))
    elif not isinstance(v, regla) or isinstance(v, bool) and regla is not bool:
        e.append("%s: %r no es del tipo que toca" % (donde, v))


def mira(q, e):
    d = "foto %s" % q.get("i")
    campo(e, q.get("que"), {"casa", "bloque", "local", "nave", "otro"}, d + " que")
    if q.get("ve") not in (0, 1, 2):
        e.append(d + " ve: 0, 1 o 2")
    c, t = q.get("casa"), q.get("tapia")
    if c:
        e += ["%s casa: sobra %r" % (d, k) for k in c if k not in CASA]
        for k, r in CASA.items():
            campo(e, c.get(k), r, "%s casa.%s" % (d, k))
        for k in ("toldo", "toldo_alto"):
            for x in c.get(k) or []:
                campo(e, x, COL, "%s casa.%s" % (d, k))
        if c.get("zocalo"):
            campo(e, c["zocalo"].get("color"), COL, d + " zocalo.color")
            campo(e, c["zocalo"].get("acabado"), {"liso", "azulejo", "piedra", "ladrillo"}, d + " zocalo.acabado")
        if isinstance(c.get("alta"), str) and set(c["alta"]) - set("vbtag"):
            e.append("%s casa.alta: solo letras v b t a g, no %r" % (d, c["alta"]))
    elif q.get("ve") == 2:
        e.append(d + ": ve 2 y no hay casa")
    if t:
        e += ["%s tapia: sobra %r" % (d, k) for k in t if k not in TAPIA]
        for k, r in TAPIA.items():
            campo(e, t.get(k), r, "%s tapia.%s" % (d, k))
        b = t.get("base")
        if b:
            campo(e, b.get("color"), COL, d + " base.color"); campo(e, b.get("acabado"), OBRA, d + " base.acabado"); campo(e, b.get("alto"), (int, float), d + " base.alto")
        for x in t.get("encima") or []:
            campo(e, x.get("que"), {"celosia", "balaustrada", "reja", "malla", "lamas", "chapa", "cristal", "brezo"}, d + " encima.que"); campo(e, x.get("color"), COL, d + " encima.color")
        if t.get("pilares"):
            campo(e, t["pilares"].get("color"), COL, d + " pilares.color"); campo(e, t["pilares"].get("remate"), {"plano", "redondo", "piramide", "bola", "teja"}, d + " pilares.remate")
        for k in ("puerta", "cochera"):
            x = t.get(k)
            if x:
                campo(e, x.get("tipo"), TIPO, "%s %s.tipo" % (d, k)); campo(e, x.get("color"), COL, "%s %s.color" % (d, k)); campo(e, x.get("portada"), PORT, "%s %s.portada" % (d, k))
                if not isinstance(x.get("donde"), (int, float)) or not 0 <= x["donde"] <= 1:
                    e.append("%s %s.donde: de 0 a 1" % (d, k))
        for x in t.get("plantas") or []:
            campo(e, x.get("que"), {"buganvilla", "hiedra", "seto", "naranjo", "limonero", "palmera", "cipres", "olivo", "arbol", "arbusto"}, d + " plantas.que"); campo(e, x.get("flor"), FLOR, d + " plantas.flor")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        h = [k for k in range(len(IND)) if os.path.isfile(os.path.join(S, "r_%03d.json" % k))]
        print("%d hojas de %d hechas; faltan %s" % (len(h), len(IND), [k for k in range(len(IND)) if k not in h][:40]))
        return 0
    mal = 0
    for n in sys.argv[1:]:
        e = []
        try:
            q = json.load(open(os.path.join(S, "r_%03d.json" % int(n)), encoding="utf-8"))
        except (OSError, ValueError) as x:
            print("hoja %s: no se puede leer (%s)" % (n, x)); mal += 1; continue
        if [x.get("i") for x in q] != list(range(1, len(IND[int(n)]) + 1)):
            e.append("los numeros de foto tienen que ser del 1 al %d, en orden; hay %s" % (len(IND[int(n)]), [x.get("i") for x in q]))
        for x in q:
            mira(x, e)
        print("hoja %s: %s" % (n, "bien" if not e else "\n   ".join(["%d fallos" % len(e)] + e[:30])))
        mal += bool(e)
    return int(mal > 0)


if __name__ == "__main__":
    sys.exit(main())
