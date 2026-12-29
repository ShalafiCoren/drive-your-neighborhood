# Mide si la pantalla central y el salpicadero estan apagados. En la 1740 la pantalla da de 28,7 a 31,1 y en la 1802 en negro, 3,0: el corte, a mitad del hueco
import os, sys
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")).replace("\\", "/")  # la carpeta del proyecto
from PIL import Image
J = _RAIZ + '/miradas/laminas/juego/'
mal = tot = 0
for a in sys.argv[1:]:
    p, n = a.split(':')
    for k in range(1, int(n) + 1):
        f = J + (p + '.png' if k == 1 else '%s_%d.png' % (p, k))
        if not os.path.isfile(f): print(p, k, 'FALTA'); continue
        s = Image.open(f).convert('L'); m = lambda b, z: round(sum(s.crop(b).resize(z).getdata()) / (z[0] * z[1]), 1)
        a_, b_ = m((760, 760, 1300, 1070), (54, 31)), m((1400, 740, 1880, 1060), (48, 32)); tot += 1; malo = a_ < 16 or b_ < 70; mal += malo
        print(p, k, 'pantalla', a_, 'salpicadero', b_, 'NEGRO' if malo else 'bien')
print('fotos', tot, 'negras', mal)
