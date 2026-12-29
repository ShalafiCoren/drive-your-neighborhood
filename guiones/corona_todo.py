# -*- coding: utf-8 -*-
"""Una corona entera, un paso detrás de otro. Uso: python -I corona_todo.py k [paso,paso…] [procesos]     pasos: calles, marcas, suelo, parcelas, casas, indice
Si se corta, se vuelve a lanzar con los pasos que falten: lo ya escrito vale."""
import os
import subprocess
import sys
import time
AQUI = os.path.dirname(os.path.abspath(__file__))
k = sys.argv[1]
que = sys.argv[2].split(",") if len(sys.argv) > 2 else ["calles", "marcas", "suelo", "parcelas", "casas", "base", "indice"]
n = sys.argv[3] if len(sys.argv) > 3 else "2"
ORDEN = {"calles": ["corona_calles.py", k, n], "marcas": ["corona_marcas.py", k], "suelo": ["corona_suelo.py", k], "parcelas": ["parcelas.py", "--corona", k], "casas": ["corona_casas.py", k], "indice": ["corona_indice.py"], "base": ["base_aerea.py"],
         "teselas": ["corona_calles.py", k, n, "--sin-bandas"]}
for q in que:
    t = time.time()
    r = subprocess.run([sys.executable, "-I", "-u", os.path.join(AQUI, ORDEN[q][0]), *ORDEN[q][1:]], creationflags=0x4000)
    print("== %s: %s en %.0f s" % (q, "bien" if r.returncode == 0 else "FALLA (%d)" % r.returncode, time.time() - t), flush=True)
print("FIN", flush=True)
