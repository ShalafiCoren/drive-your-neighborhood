# tiras.py PREFIJO x0,y0;x1,y1 PASO ppm z0:z1 [d] [desde hasta] : alzados seguidos de una linea larga, de PASO metros, con la regla corrida (s desde el principio de la linea), de dos en dos por hoja
import sys,math,os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import alzado as A
from PIL import Image,ImageDraw
from hoja import fuente
pre=sys.argv[1]; p,q=[tuple(float(v) for v in t.split(',')) for t in sys.argv[2].split(';')]; paso,ppm=float(sys.argv[3]),float(sys.argv[4]); z0,z1=[float(v) for v in sys.argv[5].split(':')]
d=float(sys.argv[6]) if len(sys.argv)>6 else 0.; L=math.dist(p,q); u=((q[0]-p[0])/L,(q[1]-p[1])/L); n=(u[1],-u[0])
a0=float(sys.argv[7]) if len(sys.argv)>7 else 0.; a1=float(sys.argv[8]) if len(sys.argv)>8 else L
P=lambda s:(p[0]+u[0]*s+n[0]*d,p[1]+u[1]*s+n[1]*d)
ims=[]; s=a0; fu=fuente(18)
while s<a1-.5:
    e=min(s+paso,a1); im,info=A.alzado(P(s),P(e),z0=z0,z1=z1,margen=0,ppm=ppm,regla=False,cerca=26)
    g=ImageDraw.Draw(im,'RGBA')
    for m in range(math.ceil(s),int(e)+1):
        X=(m-s)*ppm; g.line([X,0,X,im.height],fill=(255,255,0,110 if m%5==0 else 55)); g.text((X+2,im.height-22),str(m),font=fu,fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0))
    for z in range(math.ceil(z0),int(z1)+1):
        Y=(z1-z)*ppm; g.line([0,Y,im.width,Y],fill=(0,255,255,90)); g.text((3,Y-20),str(z),font=fu,fill=(0,255,255),stroke_width=2,stroke_fill=(0,0,0))
    ims.append(im); print(round(s,1),round(e,1),info.get('miradas')); s=e
D=_RAIZ + '/miradas/laminas/'
for i in range(0,len(ims),2):
    t=ims[i:i+2]; o=Image.new('RGB',(max(x.width for x in t),sum(x.height+6 for x in t))); y=0
    for x in t: o.paste(x,(0,y)); y+=x.height+6
    o.save(D+'%s_%d.jpg'%(pre,i//2+1),quality=88); print(D+'%s_%d.jpg'%(pre,i//2+1),o.size)
