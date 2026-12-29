# -*- coding: utf-8 -*-
"""Busca coches corrientes con licencia libre que se puedan bajar sin cuenta.
    python -I baja.py rutas                         # la lista de Objaverse (qué modelos se pueden bajar de HuggingFace)
    python -I baja.py busca "renault kangoo" ...    # pregunta a la búsqueda pública de Sketchfab y se queda con los que están en Objaverse
    python -I baja.py trae UID nombre               # baja el .glb y apunta autor y licencia en creditos.json
"""
import gzip, json, os, sys, time, urllib.parse, urllib.request
AQUI = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(AQUI, "bajado"); H = {"User-Agent": "Mozilla/5.0 (compatible; mesh-fetch/1.0)"}
sys.stdout.reconfigure(encoding="utf-8")
def pide(u, n=3):
    for k in range(n):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=40) as r: return r.read()
        except Exception as e:
            if k == n - 1: raise
            time.sleep(1.5)
def rutas():
    f = os.path.join(B, "object-paths.json.gz")
    if not os.path.exists(f):
        d = pide("https://huggingface.co/datasets/allenai/objaverse/resolve/main/object-paths.json.gz"); open(f, "wb").write(d)
    return json.loads(gzip.open(f).read())
if __name__ == "__main__":
    q = sys.argv[1]; R = rutas(); print("en objaverse:", len(R)) if q == "rutas" else None
    if q == "busca":
        visto = {}
        for t in sys.argv[2:]:
            u = "https://api.sketchfab.com/v3/search?" + urllib.parse.urlencode(dict(type="models", q=t, downloadable="true", count=24)); n = 0
            for _ in range(4):
                j = json.loads(pide(u))
                for m in j.get("results", []):
                    n += 1; l = (m.get("license") or {}).get("label", "?")
                    if m["uid"] in R and "NonCommercial" not in l: visto[m["uid"]] = (t, m["name"][:60], m.get("faceCount"), l, m["user"]["username"], (m["thumbnails"]["images"] or [{}])[0].get("url"), m.get("likeCount"))
                u = j.get("next")
                if not u: break
            print("==", t, n, "mirados", sum(1 for v in visto.values() if v[0] == t), "valen")
        for k, v in sorted(visto.items(), key=lambda a: (a[1][0], -(a[1][6] or 0))): print(k, *v[:5], v[6])
        json.dump(visto, open(os.path.join(B, "busca.json"), "w", encoding="utf-8"), ensure_ascii=False)
    if q == "trae":
        uid, nom = sys.argv[2:4]; c = os.path.join(B, nom); os.makedirs(c, exist_ok=True); d = pide("https://huggingface.co/datasets/allenai/objaverse/resolve/main/" + R[uid]); open(os.path.join(c, nom + ".glb"), "wb").write(d)
        m = json.loads(pide("https://api.sketchfab.com/v3/models/" + uid)); f = os.path.join(AQUI, "creditos.json"); K = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
        K[nom] = dict(uid=uid, nombre=m["name"], autor=m["user"]["displayName"], usuario=m["user"]["username"], licencia=(m.get("license") or {}).get("label"), de="https://sketchfab.com/3d-models/" + uid, caras=m.get("faceCount")); json.dump(K, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(nom, len(d) // 1024, "KB", K[nom])
