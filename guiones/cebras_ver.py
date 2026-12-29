# -*- coding: utf-8 -*-
"""Saca un recorte de cada paso de cebra encontrado, para decir a ojo cuáles lo son. Uso: python -I cebras_ver.py tx0 ty0 tx1 ty1 salida.jpg"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun as c, numpy as np, cv2
cv2.setNumThreads(4)
from recorte import orto
tx0, ty0, tx1, ty1 = [int(v) for v in sys.argv[1:5]]
r = []
for i in range(tx0, tx1 + 1):
    for j in range(ty0, ty1 + 1):
        f = os.path.join(c.DATOS, "marcas", c.nombre(i, j) + ".json")
        for q in c.lee_json(f) if os.path.exists(f) else []:
            if q["tipo"] == "paso_cebra":
                p = np.array(q["poligono"][0]); m = p.mean(0)
                im = cv2.cvtColor(np.array(orto(m[0] - 11, m[1] - 9, m[0] + 11, m[1] + 9, 308)), cv2.COLOR_RGB2BGR)
                pts = np.stack([(p[:, 0] - m[0] + 11) * 14, (m[1] + 9 - p[:, 1]) * 14], 1)
                cv2.polylines(im, [np.round(pts).astype(np.int32)], True, (0, 255, 255), 1)
                cv2.putText(im, "%d: %.0f,%.0f" % (len(r), *m), (4, 15), 0, .5, (0, 0, 0), 3); cv2.putText(im, "%d: %.0f,%.0f" % (len(r), *m), (4, 15), 0, .5, (255, 255, 0), 1); r.append(im)
n = 6
while len(r) % n: r.append(np.zeros_like(r[0]))
cv2.imencode(".jpg", np.vstack([np.hstack(r[k:k + n]) for k in range(0, len(r), n)]), [1, 88])[1].tofile(sys.argv[5]); print(len(r))
