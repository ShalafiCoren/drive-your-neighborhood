# -*- coding: utf-8 -*-
"""Junta fotos en una hoja. Uso: python -I hoja.py salida.jpg columnas ancho_de_cada_una foto1 foto2 ..."""
import sys, os, cv2, numpy as np
sal, col, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); fs = sys.argv[4:]
r = []
for f in fs:
    im = cv2.imdecode(np.fromfile(f, np.uint8), 1); im = cv2.resize(im, (w, round(im.shape[0] * w / im.shape[1])), interpolation=cv2.INTER_AREA)
    cv2.putText(im, os.path.basename(f), (8, 24), 0, .7, (0, 0, 0), 4, cv2.LINE_AA); cv2.putText(im, os.path.basename(f), (8, 24), 0, .7, (0, 255, 255), 1, cv2.LINE_AA); r.append(im)
h = max(i.shape[0] for i in r); r = [cv2.copyMakeBorder(i, 0, h - i.shape[0], 0, 0, cv2.BORDER_CONSTANT) for i in r]
while len(r) % col: r.append(np.zeros_like(r[0]))
cv2.imencode(".jpg", np.vstack([np.hstack(r[k:k + col]) for k in range(0, len(r), col)]), [1, 90])[1].tofile(sal)
