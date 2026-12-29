# -*- coding: utf-8 -*-
"""Pasa los tramos de una versión a un vídeo pequeño y dice cuánto queda. No borra nada: los crudos se quitan después a mano, uno a uno.
    python -I aligera.py CARPETA_DE_LA_VERSION"""
import glob
import os
import subprocess
import sys

FF = os.environ.get("FFMPEG", "ffmpeg")
c = sys.argv[1].replace("\\", "/")
for f in sorted(glob.glob(c + "/crudo/*.h264")):
    n = os.path.basename(f)[:-5]
    s = "%s/%s.mp4" % (c, n)
    r = subprocess.run([FF, "-y", "-v", "error", "-threads", "4", "-r", "30", "-i", f, "-vf", "scale=1280:-2:flags=lanczos", "-c:v", "libx264", "-preset", "medium", "-crf", "25", "-pix_fmt", "yuv420p", "-threads", "4", "-movflags", "+faststart", s], capture_output=True, text=True, creationflags=0x4000 | 0x08000000)
    p = subprocess.run([FF, "-v", "error", "-i", s, "-f", "null", "-"], capture_output=True, text=True, creationflags=0x08000000)
    print(n, "%.1f MB -> %.1f MB" % (os.path.getsize(f) / 1e6, os.path.getsize(s) / 1e6), "se lee entero" if p.returncode == 0 and not p.stderr.strip() else "MAL " + p.stderr[:200], r.stderr[:200])
