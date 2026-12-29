# hoja_miradas.py SALIDA COLS ANCHO clave clave ... : varias miradas tal cual, en una hoja
import sys
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import alzado as A
from PIL import Image, ImageDraw
from hoja import fuente
v=A.miradas()
sal,cols,w=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
ims=[]
for k in sys.argv[4:]:
    im=Image.open(A.ruta(k)).convert('RGB'); im=im.resize((w,int(im.height*w/im.width)),Image.LANCZOS)
    d=ImageDraw.Draw(im); d.text((8,6),'%s (%.0f,%.0f)'%(k,v[k]['x'],v[k]['y']),font=fuente(26),fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0)); ims.append(im)
h=max(i.height for i in ims); r=(len(ims)+cols-1)//cols
H=Image.new('RGB',(cols*w,r*h))
for i,im in enumerate(ims): H.paste(im,((i%cols)*w,(i//cols)*h))
H.save(sal,quality=85); print(sal,H.size)
