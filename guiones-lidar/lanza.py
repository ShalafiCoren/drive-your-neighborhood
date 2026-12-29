# -*- coding: utf-8 -*-
"""Corre un guion con este mismo Python, prioridad baja y sin ventana: python -I lanza.py guion.py args..."""
import subprocess
import sys
sys.exit(subprocess.run([sys.executable, "-I"] + sys.argv[1:], stdout=sys.stdout, stderr=sys.stderr, creationflags=0x4000 | 0x08000000).returncode)
