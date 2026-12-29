# -*- coding: utf-8 -*-
"""La foto y, al lado, lo que dice la red en cada cuadro de 2 m. Uso: python -I suelos_verpix.py SALIDA x0 y0 x1 y1 [m/px]"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelos_comun import *
from suelos_pix import CL, DIR
COLP = dict(arb=(0, 130, 0), cul=(90, 240, 60), bar=(200, 150, 90), mat=(140, 120, 20), inv=(255, 255, 255), mal=(90, 0, 140), bal=(0, 90, 255), pat=(235, 70, 70), pin=(0, 60, 60), arm=(0, 180, 180), exp=(255, 200, 180))


def trozo(x0, y0, x1, y1):
    """Probabilidades (uint8) a 2 m del rectángulo."""
    W, H = int((x1 - x0) / 2), int((y1 - y0) / 2)
    r = np.zeros((H, W, len(CL)), np.uint8)
    for e in range(int(np.floor(x0 / 1000)), int(np.ceil(x1 / 1000))):
        for n in range(int(np.floor(y0 / 1000)), int(np.ceil(y1 / 1000))):
            f = os.path.join(DIR, "%d_%d.npy" % (e, n))
            if not os.path.exists(f):
                continue
            q = np.load(f, mmap_mode="r")
            a0, a1 = max(x0, e * 1000), min(x1, e * 1000 + 1000)
            b0, b1 = max(y0, n * 1000), min(y1, n * 1000 + 1000)
            i0, j0 = int((y1 - b1) / 2), int((a0 - x0) / 2)
            s = q[int(((n + 1) * 1000 - b1) / 2):int(((n + 1) * 1000 - b0) / 2), int((a0 - e * 1000) / 2):int((a1 - e * 1000) / 2)]
            r[i0:i0 + s.shape[0], j0:j0 + s.shape[1]] = s
    return r


if __name__ == "__main__":
    x0, y0, x1, y1 = [float(v) for v in sys.argv[2:6]]
    k = float(sys.argv[6]) if len(sys.argv) > 6 else 1.
    im = foto1(x0, y0, x1, y1, k)
    p = trozo(x0, y0, x1, y1)
    b = np.array([COLP[u][::-1] for u in CL], np.uint8)[p.argmax(-1)]
    b = (b * (.35 + .65 * p.max(-1, keepdims=True) / 255.)).astype(np.uint8)
    b = cv2.resize(b, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
    b = cv2.addWeighted(b, .75, im, .25, 0)
    y = 14
    for u in CL:
        cv2.rectangle(b, (5, y - 10), (18, y + 2), COLP[u][::-1], -1)
        cv2.putText(b, u, (22, y + 1), 0, .42, (0, 0, 0), 3)
        cv2.putText(b, u, (22, y + 1), 0, .42, (255, 255, 255), 1)
        y += 16
    print(guarda_img(sys.argv[1] + ".jpg", np.hstack([im, b]), 86))
