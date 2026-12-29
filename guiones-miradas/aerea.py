# aerea.py SAL x0,y0 x1,y1 s0:s1 d0:d1 ppm [alto] : la aerea de 2025 girada con esa linea en horizontal, vista desde la calle (la calle, abajo). d + = hacia la calle.
# Las rayas van a d=0 (roja) y cada metro. `alto`: corrige la inclinacion de la foto para lo que este a esa altura (0 = pie, el suelo)
import sys,math,glob,os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image,ImageDraw
from hoja import fuente
R=_RAIZ + "/"
sal=sys.argv[1]; p=[float(v) for v in sys.argv[2].split(',')]; q=[float(v) for v in sys.argv[3].split(',')]
s0,s1=[float(v) for v in sys.argv[4].split(':')]; d0,d1=[float(v) for v in sys.argv[5].split(':')]; ppm=float(sys.argv[6])
L=math.dist(p,q); u=((q[0]-p[0])/L,(q[1]-p[1])/L); n=(u[1],-u[0])
W,H=int((s1-s0)*ppm),int((d1-d0)*ppm)
S_,D_=np.meshgrid(s0+(np.arange(W)+.5)/ppm,d0+(np.arange(H)+.5)/ppm)
X=p[0]+u[0]*S_+n[0]*D_; Y=p[1]+u[1]*S_+n[1]*D_
D=next(d for d in (R+'miradas/bajado/pnoa500png/',R+'bajado/pnoa500png/') if os.path.isdir(d))
o=np.zeros((H,W,3),np.uint8)
for f in glob.glob(D+'*.png'):
    e,m=map(int,os.path.basename(f)[:-4].split('_')); a,b=e-693000,m-4188000
    ok=(X>=a)&(X<a+500)&(Y>=b)&(Y<b+500)
    if not ok.any(): continue
    im=cv2.imread(f); k=im.shape[0]/500
    r=cv2.remap(im,((X-a)*k-.5).astype(np.float32),((b+500-Y)*k-.5).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); o[ok]=r[ok]
im=Image.fromarray(o[:,:,::-1]); g=ImageDraw.Draw(im,'RGBA'); fu=fuente(15)
for d in range(math.ceil(d0),int(d1)+1):
    y=(d-d0)*ppm; g.line([0,y,W,y],fill=(255,40,40,220) if d==0 else (0,255,255,70)); g.text((2,y),str(d),font=fu,fill=(0,255,255),stroke_width=2,stroke_fill=(0,0,0))
for s in range(math.ceil(s0),int(s1)+1):
    x=(s-s0)*ppm; g.line([x,H-10,x,H],fill=(255,255,0,200))
    if s%5==0: g.text((x+2,H-24),str(s),font=fu,fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0))
im.save(sal,quality=92); print(sal,im.size,'px por metro del original: %.1f'%k)
