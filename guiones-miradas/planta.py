# -*- coding: utf-8 -*-
"""El sitio desde el aire, con regla: la foto aerea (15 cm cerca, 24 cm lejos) con rejilla en metros del mapa, y encima las casas del Catastro con sus plantas.

Uso: planta.py SALIDA X Y RADIO [sin] [px=1300]        sin = sin lineas del Catastro
     planta.py --puntos REF                            escribe las partes de una finca: plantas, alto del laser y sus puntos
"""
import glob
import os
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")).replace("\\", "/")  # la carpeta del proyecto
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import box

import sitios_busca as S
from hoja import fuente

R = _RAIZ
_v = {}


def laser(g):
    """Alto de un trozo: mediana y percentil 95 sobre el suelo (vuelo de 2016 si llega; si no, el de 2009)."""
    import rasterio
    from rasterio.features import geometry_mask
    for f, de in (("alto_1m_2016_2x2km.tif", 2016), ("alto_1m_2016_costa.tif", 2016), ("alto_edificios_2m5_2009_9x9km.tif", 2009)):
        r = _v.setdefault(f, rasterio.open(os.path.join(R, "bajado", "lidar", "listo", f)))
        x0, y0, x1, y1 = g.bounds
        w = r.window(x0 + 693000, y0 + 4188000, x1 + 693000, y1 + 4188000)
        b = r.bounds
        if x0 + 693000 < b.left or x1 + 693000 > b.right or y0 + 4188000 < b.bottom or y1 + 4188000 > b.top:
            continue
        w = w.round_offsets(op="floor").round_lengths(op="ceil")
        a = r.read(1, window=w)
        from shapely.affinity import translate
        m = ~geometry_mask([translate(g.buffer(-.4) if g.buffer(-.4).area > 1 else g, 693000, 4188000)], a.shape, r.window_transform(w), all_touched=False)
        q = a[m & np.isfinite(a) & (a > .5) & (a < 90)]
        if len(q) >= 2:
            return round(float(np.median(q)), 2), round(float(np.percentile(q, 95)), 2), de
    return None


def puntos(ref):
    c = S.catastro()
    e = c["edificios"].get(ref)
    print(S.dice(ref))
    for p in sorted(c["partes"].get(ref, []), key=lambda q: -q["g"].area):
        l = laser(p["g"])
        print("  %s plantas %s bajo %s  %.0f m2  laser %s  %s" % (p["id"][-7:], p["plantas"], p["bajo"], p["g"].area, l, [[round(a, 2), round(b, 2)] for a, b in list(p["g"].exterior.coords)[:-1]]))


def foto(x0, y0, x1, y1, w):
    """El trozo de aerea, a w pixeles de ancho; usa la mejor que haya en cada punto."""
    h = int(w * (y1 - y0) / (x1 - x0))
    X, Y = np.meshgrid(x0 + (np.arange(w) + .5) * (x1 - x0) / w, y1 - (np.arange(h) + .5) * (y1 - y0) / h)
    o, falta, k0 = np.zeros((h, w, 3), np.uint8), np.ones((h, w), bool), None
    for carpeta, lado in (("pnoa500png", 500), ("pnoa500", 500), ("pnoa1000", 1000), ("pnoa_lejos", 3000)):
        for f in glob.glob(os.path.join(R, "bajado", carpeta, "*.*g")):
            try:
                e, n = map(int, os.path.basename(f)[:-4].split("_"))
            except ValueError:
                continue
            a, b = e - 693000, n - 4188000
            ok = falta & (X >= a) & (X < a + lado) & (Y >= b) & (Y < b + lado)
            if not ok.any():
                continue
            im = _v.get(f)
            if im is None:
                im = _v[f] = cv2.imread(f)
            if im is None:
                continue
            k = im.shape[0] / lado
            r = cv2.remap(im, ((X - a) * k - .5).astype(np.float32), ((b + lado - Y) * k - .5).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            o[ok] = r[ok]
            falta &= ~ok
            k0 = k if k0 is None else min(k0, k)
        if not falta.any():
            break
    return Image.fromarray(o[:, :, ::-1]), k0


def main():
    if sys.argv[1] == "--puntos":
        for r in sys.argv[2:]:
            puntos(r)
        return
    sal, x, y, r = sys.argv[1], *[float(v) for v in sys.argv[2:5]]
    w = next((int(a[3:]) for a in sys.argv if a.startswith("px=")), 1300)
    im, k = foto(x - r, y - r, x + r, y + r, w)
    d, z, fu = ImageDraw.Draw(im, "RGBA"), w / (2 * r), fuente(15)
    p = lambda a, b: ((a - x + r) * z, (y + r - b) * z)
    if "sin" not in sys.argv:
        c = S.catastro()
        caja = box(x - r, y - r, x + r, y + r)
        for i in c["_te"].query(caja):
            e = c["_le"][i]
            for q in c["partes"].get(e["ref"], []):
                if q["g"].intersects(caja):
                    d.line([p(*a) for a in q["g"].exterior.coords], fill=(255, 60, 60, 230), width=2)
                    m = q["g"].representative_point()
                    if q["g"].area * z * z > 1500:
                        d.text(p(m.x - 1, m.y), "%s" % q["plantas"], font=fu, fill=(255, 255, 255), stroke_width=2, stroke_fill=(180, 0, 0))
            m = e["g"].representative_point()
            if caja.contains(m):
                q = p(m.x, m.y)
                d.text((q[0] - 26, q[1] + 14), e["ref"][:7], font=fuente(13), fill=(255, 220, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    paso = next(s for s in (1, 2, 5, 10, 20, 50, 100) if 2 * r / s <= 16)
    for v in np.arange(np.ceil((x - r) / paso) * paso, x + r, paso):
        a = p(v, y)[0]
        d.line([a, 0, a, im.height], fill=(255, 255, 0, 60))
        d.text((a + 2, 2), "%g" % v, font=fu, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    for v in np.arange(np.ceil((y - r) / paso) * paso, y + r, paso):
        b = p(x, v)[1]
        d.line([0, b, im.width, b], fill=(0, 255, 255, 60))
        d.text((2, b + 1), "%g" % v, font=fu, fill=(0, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    im.save(sal, quality=92)
    print(sal, im.size, "%.1f px por metro en la foto original" % (k or 0))


if __name__ == "__main__":
    main()
