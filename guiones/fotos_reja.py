# -*- coding: utf-8 -*-
"""Pone varias fotos de calle en una hoja con regla de píxeles (en píxeles de la foto original), para leer postes y árboles.
Uso: python -I fotos_reja.py salida.jpg x0 y0 x1 y1 escala columnas n1 n2 ..."""
import os, sys
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
cv2.setNumThreads(4)
B = _RAIZ + "/miradas/bajado/kartaview/5759113"
x0, y0, x1, y1 = [int(v) for v in sys.argv[2:6]]; e = float(sys.argv[6]); col = int(sys.argv[7])
r = []
for n in sys.argv[8:]:
    im = cv2.imdecode(np.fromfile(os.path.join(B, "%04d.jpg" % int(n)), np.uint8), 1)[y0:y1, x0:x1]
    im = cv2.resize(im, None, fx=e, fy=e, interpolation=cv2.INTER_AREA)
    for g in range((x0 // 100 + 1) * 100, x1, 100):
        q = int((g - x0) * e); m = g % 500 == 0
        cv2.line(im, (q, 0), (q, 12 if m else 6), (0, 255, 255), 1)
        cv2.line(im, (q, im.shape[0] - (12 if m else 6)), (q, im.shape[0]), (0, 255, 255), 1)
        if m or e > .45: cv2.putText(im, str(g), (q + 2, 12), 0, .4, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(im, str(g), (q + 2, 12), 0, .4, (0, 255, 255), 1, cv2.LINE_AA)
    for g in range((y0 // 100 + 1) * 100, y1, 100):
        q = int((g - y0) * e); cv2.line(im, (0, q), (6, q), (255, 255, 0), 1)
        if g % 200 == 0: cv2.putText(im, str(g), (8, q + 4), 0, .36, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(im, str(g), (8, q + 4), 0, .36, (255, 255, 0), 1, cv2.LINE_AA)
    cv2.putText(im, n, (im.shape[1] - 60, 40), 0, .9, (0, 0, 0), 5, cv2.LINE_AA); cv2.putText(im, n, (im.shape[1] - 60, 40), 0, .9, (255, 255, 255), 2, cv2.LINE_AA)
    r.append(cv2.copyMakeBorder(im, 0, 4, 0, 4, cv2.BORDER_CONSTANT))
while len(r) % col: r.append(np.zeros_like(r[0]))
cv2.imencode(".jpg", np.vstack([np.hstack(r[k:k + col]) for k in range(0, len(r), col)]), [1, 90])[1].tofile(sys.argv[1])
