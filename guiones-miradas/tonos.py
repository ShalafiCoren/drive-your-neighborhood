# tonos.py LAMINA s0 z1 ppm blanco:s0,s1,z0,z1[,p90] nombre:s0,s1,z0,z1 ... : colores leidos en metros sobre una lamina (tiras.py: en la tira de abajo de una hoja de dos, z1 = 2*z1 - z0 + .06)
import sys
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import tono as T, numpy as np
from PIL import Image
L=_RAIZ + '/miradas/laminas/'
a=np.asarray(Image.open(L+sys.argv[1]+'.jpg').convert('RGB')); s0,z1,ppm=map(float,sys.argv[2:5])
def caja(t):
    v=t.split(',')
    x0,x1,za,zb=map(float,v[:4]); q=a[int((z1-zb)*ppm):int((z1-za)*ppm),int((x0-s0)*ppm):int((x1-s0)*ppm)].reshape(-1,3)
    return np.percentile(q,90,axis=0) if v[4:]==['p90'] else np.median(q,0)
c=[t.split(':') for t in sys.argv[5:]]; b=next(caja(v) for n,v in c if n=='blanco')
for n,v in c:
    f=caja(v); print('%-14s foto %s  pared %s'%(n,T.hexa(f),T.hexa(T.srgb(np.minimum(1,T.lineal(f)/T.lineal(b))*T.lineal(np.array(T.CAL,float))))))
