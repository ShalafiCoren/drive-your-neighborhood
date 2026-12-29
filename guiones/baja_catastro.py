# -*- coding: utf-8 -*-
"""Baja del Catastro (INSPIRE) los municipios enteros: edificios, parcelas y direcciones. Uso: python -I baja_catastro.py "SAN JAVIER" "SAN PEDRO DEL PINATAR"
De otra provincia, el número delante: python -I baja_catastro.py --03 "PILAR DE LA HORADADA" """
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import re
import urllib.parse
import zipfile
import comun as c

W = "https://www.catastro.hacienda.gob.es/INSPIRE/"
PR = sys.argv.pop(1)[2:] if len(sys.argv) > 1 and sys.argv[1].startswith("--") else "30"
FEEDS = {"bu": "buildings/30/ES.SDGC.bu.atom_30.xml", "cp": "CadastralParcels/30/ES.SDGC.CP.atom_30.xml", "ad": "Addresses/30/ES.SDGC.ad.atom_30.xml"}
if PR != "30":
    FEEDS = {k: v.replace("/30/", "/%s/" % PR).replace("atom_30", "atom_" + PR) for k, v in FEEDS.items()}
pide = [m.upper() for m in sys.argv[1:]]
for k, f in FEEDS.items():
    d = c.baja(W + f, os.path.join(c.BAJADO, "catastro", ("indice_%s.xml" if PR == "30" else "indice_%%s_%s.xml" % PR) % k), minimo=5000)
    t = open(d, encoding="latin-1").read()
    enlaces = re.findall(r'href="([^"]+\.zip)"', t)
    if not pide:
        print(k, len(enlaces), "municipios")
        for e in enlaces:
            print("   ", e.split("/")[-2])
        continue
    for m in pide:
        for e in enlaces:
            carpeta = urllib.parse.unquote(e.split("/")[-2])
            if carpeta.upper().endswith(m) and carpeta[6:].strip().upper() == m:
                u = re.sub(r"^https?://[^/]+/INSPIRE/", W, e)
                u = urllib.parse.quote(u, safe=":/%")
                z = c.baja(u, os.path.join(c.BAJADO, "catastro", "%s_%s.zip" % (carpeta[:5], k)), minimo=2000, tope=300, vale=lambda b: b[:2] == b"PK")
                if z:
                    with zipfile.ZipFile(z) as q:
                        print(k, carpeta, os.path.getsize(z) >> 10, "KB", [(n.filename, n.file_size >> 10) for n in q.infolist()], flush=True)
