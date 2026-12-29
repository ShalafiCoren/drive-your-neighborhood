"""hoja.py SALIDA uid ...: las miniaturas grandes de unos modelos, con su número, nombre y caras."""
import io, json, sys, urllib.request
from PIL import Image, ImageDraw
sal=sys.argv[1]; L=sys.argv[2:]; W,H=480,290; n=4; J=Image.new('RGB',(n*W,(len(L)+n-1)//n*H)); d=ImageDraw.Draw(J); g=lambda u: urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=20).read()
for i,k in enumerate(L):
    try:
        m=json.loads(g('https://api.sketchfab.com/v3/models/'+k)); t=min(m['thumbnails']['images'],key=lambda q:abs(q['width']-720)); im=Image.open(io.BytesIO(g(t['url']))).convert('RGB'); im.thumbnail((W,H)); J.paste(im,((i%n)*W,i//n*H)); s='%s %s %s %s'%(k[:6],m['name'][:36],m.get('faceCount'),(m.get('license') or {}).get('label'))
    except Exception as e: s='%s %s'%(k[:6],e)
    d.rectangle([(i%n)*W,i//n*H,(i%n)*W+W,i//n*H+12],fill=(0,0,0)); d.text(((i%n)*W+2,i//n*H),s.encode('latin1','replace').decode('latin1'),fill=(255,255,0))
J.save(sal); print(J.size)
