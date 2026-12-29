# -*- coding: utf-8 -*-
"""Pasa mi taller al mapa: copia cada modulo a mundo\\ de una vez (nunca a medias) y guarda lo que habia en casas\\antes\\<hora>\\.   python -I pon.py [modulo…]"""
import ast, os, shutil, sys, time
sys.stdout.reconfigure(encoding="utf-8")
A = os.path.dirname(os.path.abspath(__file__)); M = os.path.join(os.path.dirname(A), "mundo")
MIOS = ["piezas", "fachadas", "casas", "tapias", "moldes", "torres", "haz_frentes"]
d = os.path.join(A, "antes", time.strftime("%H%M"))
for n in sys.argv[1:] or MIOS:
    f, g = os.path.join(A, "taller", n + ".py"), os.path.join(M, n + ".py")
    s = open(f, encoding="utf-8").read(); ast.parse(s)
    if os.path.isfile(g):
        if open(g, encoding="utf-8").read() == s:
            print(n, "igual"); continue
        os.makedirs(d, exist_ok=True); shutil.copy2(g, os.path.join(d, n + ".py"))
    t = g + ".%d" % os.getpid()
    with open(t, "w", encoding="utf-8", newline="\n") as h:
        h.write(s)
    os.replace(t, g); print(n, "puesto")
