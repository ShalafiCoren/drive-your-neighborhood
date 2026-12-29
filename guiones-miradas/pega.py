# pega.py SALIDA img img ... : varias imagenes, una debajo de otra
import sys
from PIL import Image
l=[Image.open(f) for f in sys.argv[2:]]; r=Image.new('RGB',(max(i.width for i in l),sum(i.height+5 for i in l)),(0,0,0)); y=0
for i in l: r.paste(i,(0,y)); y+=i.height+5
r.save(sys.argv[1]); print(r.size)
