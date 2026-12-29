# -*- coding: utf-8 -*-
"""Mi copia del sombreador del barrio con los cambios que pido (casas\\barrio.wgsl).  python -I sombreador.py  [--quita]
Cada cambio es (de, a, por que): si `de` ya no esta en el del jefe, lo dice y no hace nada."""
import os, sys
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
_JUEGO = os.environ.get("JUEGO_DIR", os.path.join(os.path.dirname(_RAIZ), "drive-your-tesla")).replace("\\", "/")  # el juego, en su repositorio
sys.stdout.reconfigure(encoding="utf-8")
A = os.path.dirname(os.path.abspath(__file__))
O = _JUEGO + "/src/barrio/wgsl/barrio.wgsl"
CAMBIOS = [
    # 1. La cal: en una foto a tres metros el blanco varia 2 niveles de 255; aqui salian 10, a manchas. Se deja el relieve y casi nada de color
    ("a *= mix(vec3f(1), o.a * 2, cerca * select(.28, 1.0, bruto)); s.normal = o.n; }", "a *= mix(vec3f(1), o.a * 2, cerca * select(.05, 1.0, bruto)); s.normal = o.n; }", "encalado sin manchas"),
    ("a *= .975 + .035 * n1.x + .015 * n2.y; let abajo", "a *= .990 + .014 * n1.x + .004 * n2.y; let abajo", "encalado sin manchas"),
    ("a *= 1 - .065 * smoothstep(.50, .86, ch.x) * smoothstep(.40, .68, n1.y);", "a *= 1 - .030 * smoothstep(.50, .86, ch.x) * smoothstep(.40, .68, n1.y);", "chorretones mas flojos"),
    ("abajo * sat(.22 + .85 * n1.y - .25 * n2.x)); a *= 1 - .07 * smoothstep(.55, .9, n1.z); }", "abajo * sat(.06 + .55 * n1.y - .20 * n2.x)); a *= 1 - .025 * smoothstep(.55, .9, n1.z); }", "salpicado del pie, mas flojo"),
    # 2. Gotele y tirolesa: el relieve si, el color no
    ("let o = obra(capa, m, i.uv + vec2f(sem * 37, 0), dux, duy, px, py, a, geo, 1); a = o.a * (.90 + .14 * n1.x + .06 * n2.y);", "let gotele = mat == VISTO && i.ex.z == 0u; let o = obra(capa, m, i.uv + vec2f(sem * 37, 0), dux, duy, px, py, a, geo, select(1.0, .45, gotele)); a = o.a * (.90 + .14 * n1.x + .06 * n2.y); if (gotele) { a = mix(visto_en_foto(i.col.rgb, geo) * (.965 + .02 * n1.x), a, .16); }", "gotele sin camuflaje"),
    # 3. La teja: pareja, con manchas grandes y suaves, no pieza a pieza
    ("if (mat == TEJA) { a *= mix(mix(.50, 1.46, smoothstep(.2, .7, o.h)), 1.0, smoothstep(.05, .20, ancho)); }", "if (mat == TEJA) { a = mix(a, teja(i.col.rgb) * (.86 + .20 * n1.x), select(.62, .2, i.ex.z == 1u)); let li = textureSampleGrad(ruido, fina, i.uv / 21.0 + sem * 11, 0, dux / 21.0, duy / 21.0); a *= .84 + .30 * li.x; a = mix(a, lum(a) * vec3f(1.10, 1.0, .80), .30 * smoothstep(.45, .8, li.y)); a *= mix(mix(.56, 1.36, smoothstep(.2, .7, o.h)), 1.0, smoothstep(.05, .20, ancho)); }", "teja pareja con liquen"),
    # 4. Los toldos: rayas pintadas (marca = ancho en centimetros) y tela que deja pasar algo de luz. Asi un toldo son 6 caras y no 120
    ("else if (mat == HIERRO) { s.rough = .5; s.f0 = .04; }", "else if (mat == HIERRO) { s.rough = .5; s.f0 = .04; }\n  else if (mat == TELA) { if (i.ex.z > 0u) { let b = f32(i.ex.z) * .02; a = mix(a, vec3f(.80, .78, .71), raya(i.uv.x / b, .5, ancho / b)); } a *= .97 + .05 * n1.x; s.rough = .92; s.f0 = .02; s.trans = .30; }", "toldos a rayas"),
]
s = open(O, encoding="utf-8").read()
if "--quita" in sys.argv:
    open(os.path.join(A, "barrio.wgsl"), "w", encoding="utf-8", newline="\n").write(s); print("como el del jefe"); sys.exit()
for de, a, por in CAMBIOS:
    if s.count(de) != 1:
        print("NO CASA (%d):" % s.count(de), por, "|", de[:90]); sys.exit(1)
    s = s.replace(de, a)
open(os.path.join(A, "barrio.wgsl"), "w", encoding="utf-8", newline="\n").write(s)
print(len(CAMBIOS), "cambios puestos")
