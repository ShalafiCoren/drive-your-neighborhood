# -*- coding: utf-8 -*-
"""Una pasada del recorrido con la tarjeta: pide el turno, recorre como usuario normal, suelta el turno y mira que no quede nada abierto.
    python -I tanda.py VERSION RECORRIDO.json CARPETA [segundos=290] [lo que se le quiera pasar a recorre.py]
El turno es de todo el barrio («tu-barrio»): si ya lo tiene otro del barrio, turno.py lo da igual mientras quepa en la tarjeta. Al acabar solo se suelta si el sello sigue siendo el nuestro.
Sin TURNO_PY no se pide turno. Sin COMO_NORMAL_PY, recorre.py se lanza directamente, con el mismo plazo. PY_CHROME es el Python con Playwright."""
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
T, YO = os.environ.get("TURNO_PY", ""), "tu-barrio"           # el guion que reparte la tarjeta por turnos, si lo hay
QUIEN = os.environ.get("TURNO_QUIEN", "")                  # donde ese guion apunta quién tiene el turno
AQUI = os.path.dirname(os.path.abspath(__file__))
PY = os.environ.get("PY_CHROME", sys.executable)
COMO_NORMAL = os.environ.get("COMO_NORMAL_PY", "")      # un guion que lanza la orden como usuario normal y escribe su registro, si lo hay
seg = int(next((a[9:] for a in sys.argv[4:] if a.startswith("segundos=")), 290))
resto = [a for a in sys.argv[4:] if not a.startswith("segundos=") and a != "ya"]
HIJO = 0x08000000


def sello():
    try:
        return open(QUIEN, encoding="utf-8").read().strip()
    except OSError:
        return ""


t0 = time.time()
vez = 1 if "ya" in sys.argv else 0                            # «ya»: con otro Chrome en la tarjeta también se entra, si no pasa de 6,5 GB
while T:
    vez += 1                                                 # la primera vez, con la tarjeta casi vacía; si no hay manera, con 6,5 GB ocupados todavía cabe un Chrome
    r = subprocess.run([sys.executable, "-I", T, "toma", YO, "4", *(["6500"] if vez > 1 else [])], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=HIJO)
    print(r.stdout.strip(), flush=True)
    if r.returncode == 0:
        break
    if time.time() - t0 > 2400:
        print("SIN TURNO en 40 minutos")
        sys.exit(3)
mio, t1 = sello(), time.time()
reg = _RAIZ + "/ojo/pasada.log"
try:
    orden = [PY, "-I", AQUI + "/recorre.py", sys.argv[1], sys.argv[2], sys.argv[3], *resto]
    if COMO_NORMAL:
        x = subprocess.run([sys.executable, "-I", COMO_NORMAL, reg, str(seg), "--", *orden], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=HIJO)
    else:
        x = subprocess.run(orden, capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=HIJO, timeout=seg)
        with open(reg, "w", encoding="utf-8") as f:
            f.write(x.stdout + x.stderr)
finally:
    if not T:
        pass
    elif sello() == mio:
        s = subprocess.run([sys.executable, "-I", T, "suelta", YO], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=HIJO)
        print(s.stdout.strip(), "tras %.0f s" % (time.time() - t1), flush=True)
    else:
        print("el turno ya no llevaba mi sello: no lo suelto (%s)" % sello(), flush=True)
print("sale con", x.returncode, x.stdout.strip()[-300:], x.stderr.strip()[-300:])
log = open(reg, encoding="utf-8", errors="replace").read()
print(log)
perfil = next((l.split(" ", 1)[1] for l in log.splitlines() if l.startswith("perfil ")), "")
if perfil:
    q = subprocess.run(["powershell", "-NoProfile", "-Command", "@(Get-CimInstance Win32_Process -Filter \"Name='chrome.exe'\" | Where-Object { $_.CommandLine -like '*%s*' }).Count" % os.path.basename(perfil)], capture_output=True, text=True, creationflags=HIJO)
    print("procesos míos que quedan:", q.stdout.strip())
