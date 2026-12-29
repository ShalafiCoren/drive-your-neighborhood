# -*- coding: utf-8 -*-
"""Fotos libres de Commons para mirar cómo es algo (no van de textura). python -I commons_mira.py CARPETA N ancho "Category:X" | "busca:texto" ..."""
import json, os, re, sys, time, urllib.parse, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
A = "https://commons.wikimedia.org/w/api.php?format=json&action=query&"
UA = {"User-Agent": "mapa-personal/1.0 (uso privado)"}
def pide(u):
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as r:
                b = r.read()
            if b[:1] == b"{" and b'"error"' in b[:40]:
                time.sleep(4 * (i + 1)); continue
            return b
        except Exception as e:
            print("  otra vez:", str(e)[:100]); time.sleep(3 * (i + 1))
    return b"{}"
sale, n, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
os.makedirs(sale, exist_ok=True)
for q in sys.argv[4:]:
    if q.startswith("busca:"):
        g = "generator=search&gsrnamespace=6&gsrlimit=%d&gsrsearch=%s" % (n, urllib.parse.quote(q[6:]))
    elif q.startswith("File:"):
        g = "titles=" + urllib.parse.quote(q)
    else:
        g = "generator=categorymembers&gcmtype=file&gcmlimit=%d&gcmtitle=%s" % (n, urllib.parse.quote(q))
    d = json.loads(pide(A + g + "&prop=imageinfo&iiprop=url|extmetadata|size&iiurlwidth=%d" % w) or b"{}")
    for p in sorted(((d.get("query") or {}).get("pages") or {}).values(), key=lambda p: p.get("index", 0)):
        i = (p.get("imageinfo") or [None])[0]
        if not i or not re.search(r"\.(jpe?g|png|svg|webp)$", p["title"], re.I):
            continue
        f = re.sub(r"[^A-Za-z0-9]+", "_", p["title"][5:])[:70] + os.path.splitext(i["thumburl"].split("?")[0])[1]
        m = i.get("extmetadata") or {}
        print(f, "|", p["title"][5:], "|", (m.get("LicenseShortName") or {}).get("value"), "|", (m.get("DateTimeOriginal") or {}).get("value", "")[:20])
        r = os.path.join(sale, f)
        if not os.path.exists(r):
            b = pide(i["thumburl"]); open(r, "wb").write(b); time.sleep(.6)
