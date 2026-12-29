# -*- coding: utf-8 -*-
"""Lo corriente de la zona -> datos/zona.json. Lo que cuenta sale de las fichas que haya; lo demas, de mirar la calle.

Los colores son de pintura (albedo): lo que se pone en el material, no el del pixel de una foto al sol.
Uso: zona.py
"""
import collections
import json
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paleta import PALETA as P

DATOS = _RAIZ + "/datos"
F = os.path.join(DATOS, "fichas")

# Visto en la avenida, Navalcarnero y las Islas (23-dic). Se usa mientras no haya 40 fichas que contar.
A_OJO = {
    "paredes": [["blanco", .46], ["blanco_roto", .18], ["crema", .12], ["vainilla", .06], ["salmon", .06], ["arena", .05], ["albero", .04], ["blanco_sucio", .03]],
    "tejas": [["teja_marron", .55], ["teja_vieja", .15], ["teja_naranja", .15], ["teja_roja", .10], ["teja_clara", .05]],
    "persianas": [["blanco", .6], ["marron", .15], ["gris_claro", .1], ["verde_oscuro", .08], ["madera", .07]],
    "puertas_calle": [["negro", .28], ["blanco", .27], ["verde_oscuro", .14], ["antracita", .12], ["rojo_ingles", .1], ["marron_oscuro", .09]],
    "rejas": [["negro", .4], ["blanco", .3], ["verde_oscuro", .15], ["antracita", .15]],
}


def cuenta():
    """Proporciones sacadas de las fichas ya compiladas (solo lo visto, no lo supuesto)."""
    c = {k: collections.Counter() for k in ("paredes", "tejas", "puertas_calle", "rejas", "altos", "verde", "encima", "acabado", "tapia", "remate", "persianas", "hojas")}
    n, con = 0, collections.Counter()
    for a in sorted(os.listdir(F)) if os.path.isdir(F) else []:
        if not a.endswith(".json"):
            continue
        f = json.load(open(os.path.join(F, a), encoding="utf-8"))
        if f.get("bloque"):                                         # los bloques de pisos no son una casa corriente
            continue
        n += 1
        for h in (f.get("fachada_calle") or {}).get("huecos") or []:
            if h.get("color_persiana"):
                c["persianas"][h["color_persiana"]] += 1
        if f.get("color_pared"):
            c["paredes"][f["color_pared"]] += 1
        if f.get("tejado") == "teja" and f.get("color_tejado"):
            c["tejas"][f["color_tejado"]] += 1
        for fr in f.get("frentes") or []:
            if fr.get("supuesto"):
                continue
            peso = min(1.0, 12.0 / max(fr["largo"], 1.0))           # una residencia de 90 m no cuenta por quince casas
            for t in fr["tramos"]:
                if t["que"] in ("puerta", "cochera"):
                    c["puertas_calle"][t["color"]] += 1
                    c["hojas"]["%s: %s" % (t["que"], t.get("hoja") or "ciega")] += 1
                if t["que"] == "pilar":
                    c["remate"][t.get("remate") or "losa"] += 1
                if t["que"] == "muro":
                    w, ba, e = t["ancho"] * peso, t["base"], t.get("encima")
                    c["altos"][round(t["alto"], 1)] += w
                    c["acabado"][ba["acabado"]] += w
                    c["tapia"][ba["color"]] += w
                    c["encima"]["nada" if not e else "reja_malla" if e["que"] == "reja" and e.get("detras") else e["que"] if e["que"] in ("reja", "celosia", "balaustrada", "malla", "lamas") else "lamas"] += w
                    while e:
                        if e["que"] == "reja" and e.get("color"):
                            c["rejas"][e["color"]] += w
                        e = e.get("luego")
            que = {w["que"] for w in fr["verde"]}
            con["seto"] += bool(que & {"seto_cipres", "seto_hoja"})
            con["buganvilla"] += "buganvilla" in que or "hiedra" in que
            con["naranjo"] += bool(que & {"naranjo", "limonero"})
            con["frentes"] += 1
            for w in fr["verde"]:
                c["verde"][w["visto"]] += 1
    return n, c, con


def main():
    n, c, con = cuenta()
    nombre = {v: k for k, v in P.items()}

    def lista(k, m=8):
        if n >= 40 and c[k]:
            t = sum(c[k].values())
            return [{"color": h, "nombre": nombre.get(h), "parte": round(x / t, 2)} for h, x in c[k].most_common(m)]
        return [{"color": P[a], "nombre": a, "parte": b} for a, b in A_OJO.get(k, [])]

    z = {
        "de": "%d fichas" % n if n >= 40 else "a ojo, provisional (hay %d fichas)" % n,
        "colores": "de pintura (albedo), no de foto",
        "paredes": lista("paredes"), "tejas": lista("tejas", 5), "persianas": lista("persianas", 6) if sum(c["persianas"].values()) >= 40 else [{"color": P[a], "nombre": a, "parte": b} for a, b in A_OJO["persianas"]],
        "puertas_calle": lista("puertas_calle"), "rejas": lista("rejas", 6),
        "casa": {"plantas": 1, "alto_alero": 2.7, "alto_cumbrera": 4.0, "retiro": [3, 9], "cubierta": "teja curva; en las hileras, cumbrera paralela a la calle con remate blanco y un murete blanco entre casa y casa",
                 "chimenea": "torre blanca de obra, 0,6 x 0,6 m, 1,2-1,8 m por encima del tejado, boca oscura arriba (casas de las Islas y la avenida)",
                 "antenas": "de tele, en mástil de 1,5-2 m, casi una por casa"},
        "tapia": {"alto": 1.95, "alto_base": 0.95, "grueso": 0.2,
                  "tipos": [
                      {"que": "murete + bloque calado blanco + reja, con pilares y puerta en medio", "parte": .32, "donde": "Navalcarnero, Móstoles, Majadahonda"},
                      {"que": "murete encalado de cantos redondos + seto o brezo por encima", "parte": .28, "donde": "las Islas y la avenida"},
                      {"que": "tapia ciega blanca hasta 2 m", "parte": .16, "donde": "todas"},
                      {"que": "murete + reja con tela verde", "parte": .14, "donde": "hileras"},
                      {"que": "murete + cristal mate o lamas antracita", "parte": .10, "donde": "casas nuevas y reformadas"}]},
        "acera": {
            "avenida_sur": {"baldosa": [.4, .4], "color": "#a9665f", "junta": "#8d5a54", "ancho": 2.0, "bordillo": {"color": "#8f8b84", "alto": .14, "ancho": .12}, "nota": "rosa rojizo; parches de rojo más vivo y de naranja donde se ha reparado"},
            "avenida_norte": {"baldosa": [.2, .2], "color": "#a99c8a", "ancho": 1.6, "nota": "hormigón y baldosa vieja de tacos, color arena, con delantales de cemento en las entradas"},
            "calles": {"baldosa": [.2, .2], "relieve": "pastillas (botones y tiras)", "color": "#a39d92", "ancho": 1.2, "bordillo": {"color": "#8a867e", "alto": .13, "ancho": .12}}},
        "asfalto": {"avenida": "#76757a", "calles": "#83807d", "nota": "gastado, claro; en las calles, con grietas en red, parches más oscuros y tapas de registro"},
        "tierra": "#b08f6b",
        "marcas": {"blanco": "#d9d8d2", "azul_paso": "#3f79c4", "nota": "en la avenida: eje continuo o a trazos y línea de borde; pasos de peatones azules y blancos; isletas cebreadas con hitos verdes"},
        "farolas": {
            "avenida": {"alto": 8.0, "poste": "#7f8286", "forma": "poste troncocónico gris con brazo corto y luminaria plana ovalada que mira a la calzada", "cada": 28, "lado": "acera sur"},
            "calles": {"alto": 6.5, "poste": "#a9adb0", "grueso": [.14, .09], "forma": "poste galvanizado recto, sin brazo; en la punta, una luminaria ovalada y plana de 0,6 x 0,25 m que mira a la calzada", "cada": 28, "lado": "un solo lado, en la acera de las casas"}},
        "postes_cable": {"alto": 7.5, "color": "#5a4a3c", "forma": "poste de madera con cables trenzados negros que cruzan de lado a lado", "donde": "calles viejas"},
        "letreros_calle": {"forma": "placa de chapa 60 x 25 cm sobre poste galvanizado de 2,3 m", "fondo": "#46505c", "letra": "#f0f0ee", "borde": "#f0f0ee", "texto": "«CALLE» arriba y el nombre debajo, en mayúsculas, con el escudo del ayuntamiento a la izquierda de «CALLE»"},
        "contenedores": [{"que": "contenedor gris de ruedas con tapa", "color": "#5d6668", "alto": 1.3, "ancho": 1.35}, {"que": "iglú verde de vidrio", "color": "#5fb35c", "alto": 1.6, "ancho": 1.4}],
        "hitos": {"color": "#1f7a63", "bandas": "#dfe6e2", "alto": .75, "ancho": .2},
        "plantas": [
            {"que": "ficus de acera podado en bola", "donde": "acera sur de la avenida, cada 9-10 m", "alto": 2.6, "copa": 1.8, "tronco": 1.3},
            {"que": "washingtonia", "alto": [6, 14], "donde": "jardines, muy por encima de los tejados"}, {"que": "buganvilla", "flor": ["fucsia", "morada", "roja"], "donde": "sobre las tapias de las hileras"},
            {"que": "seto de ciprés recortado", "alto": [1.6, 2.4], "donde": "las Islas y la avenida"}, {"que": "naranjo y limonero", "alto": 3, "donde": "jardín de delante de las hileras"},
            {"que": "araucaria", "alto": [8, 12]}, {"que": "pino carrasco", "alto": [9, 13], "donde": "los dos pinares junto a la avenida y Majadahonda"}, {"que": "falso pimentero"}, {"que": "olivo"}],
    }
    from ficha import VERDES
    z["follaje"] = dict(VERDES, de="color de la hoja al sol, medido en Majadahonda: todo es mas amarillo y mas gris que un verde de catalogo; las buganvillas, pardas y con poca flor (marzo)")
    if n >= 25:
        # Lo que «Mundo» usa para inventar las tapias que aun no tienen ficha (mundo/haz_frentes.py): [valor, peso]
        pesos = lambda k, m=9: [[v, round(x, 1)] for v, x in c[k].most_common(m)]
        fr = max(1, con["frentes"])
        z["frentes"] = {"tapia": pesos("tapia", 12), "acabado": pesos("acabado"), "encima": pesos("encima"), "reja": pesos("rejas"), "puerta": pesos("puertas_calle"), "remate": pesos("remate"),
                        "seto": round(con["seto"] / fr, 2), "buganvilla": round(con["buganvilla"] / fr, 2), "naranjo": round(con["naranjo"] / fr, 2)}
        t = sum(c["altos"].values())
        z["tapia"]["alto_medido"] = round(sum(k * v for k, v in c["altos"].items()) / t, 2)
        z["tapia"]["encima_medido"] = {k: round(v / t, 2) for k, v in c["encima"].most_common()}
        z["tapia"]["acabado_medido"] = {k: round(v / t, 2) for k, v in c["acabado"].most_common()}
        z["plantas_medido"] = {k: v for k, v in c["verde"].most_common(16)}
        z["hojas_medido"] = {k: v for k, v in c["hojas"].most_common()}
    d = os.path.join(DATOS, "zona.json")
    with open(d + ".nuevo", "w", encoding="utf-8", newline="\n") as h:
        json.dump(z, h, ensure_ascii=False, indent=1)
    os.replace(d + ".nuevo", d)
    print("zona.json:", z["de"])


if __name__ == "__main__":
    main()
