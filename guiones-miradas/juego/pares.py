# foto de verdad a la izquierda, juego a la derecha. Uso: pares.py SALIDA real1=juego1 real2=juego2 ...
import sys, os
from PIL import Image, ImageDraw, ImageFont
S, P = sys.argv[1], [a.split("=") for a in sys.argv[2:]]
W, H = 960, 754
hoja = Image.new("RGB", (W * 2 + 6, (H + 6) * len(P)))
d = ImageDraw.Draw(hoja); f = ImageFont.truetype("arialbd.ttf", 22)
for i, par in enumerate(P):
    for j, r in enumerate(par):
        if not r or not os.path.isfile(r) or not os.path.getsize(r):
            continue
        im = Image.open(r).convert("RGB")
        k = max(W / im.size[0], H / im.size[1]) if im.size[0] / im.size[1] > 1.6 else min(W / im.size[0], H / im.size[1])
        im = im.resize((round(im.size[0] * k), round(im.size[1] * k)), Image.LANCZOS)
        x = max(0, (im.size[0] - W) // 2); im = im.crop((x, 0, x + W, min(H, im.size[1])))
        hoja.paste(im, (j * (W + 6), i * (H + 6)))
        t = os.path.basename(os.path.dirname(r))[-14:] + " " + os.path.basename(r)[:-4]
        d.text((j * (W + 6) + 8, i * (H + 6) + 6), t, fill="yellow", font=f, stroke_width=3, stroke_fill="black")
hoja.save(S, quality=88); print(S, hoja.size)
