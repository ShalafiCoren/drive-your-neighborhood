# -*- coding: utf-8 -*-
"""mira.py nombre ...: qué trae un .glb bajado: piezas, materiales, triángulos y medidas (sin abrirlo con ningún programa)."""
import json, os, struct, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.stdout.reconfigure(encoding="utf-8")
T = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; K = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
class Glb:
    def __init__(s, f):
        b = open(f, "rb").read(); assert b[:4] == b"glTF"; n = struct.unpack("<I", b[12:16])[0]; s.j = json.loads(b[20:20 + n]); o = 20 + n; s.b = b[o + 8:o + 8 + struct.unpack("<I", b[o:o + 4])[0]]
    def acc(s, i):
        a = s.j["accessors"][i]; k = K[a["type"]]; d = np.dtype(T[a["componentType"]])
        if "bufferView" not in a: return np.zeros((a["count"], k), "f4")
        v = s.j["bufferViews"][a["bufferView"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); p = v.get("byteStride", 0) or d.itemsize * k
        r = np.ndarray((a["count"], k), d, s.b, o, (p, d.itemsize)).copy(); return r / float(np.iinfo(d).max) if a.get("normalized") else r
    def nodos(s):
        """(nombre, matriz en el mundo, malla) de cada nodo con malla."""
        def m(n):
            if "matrix" in n: return np.array(n["matrix"], float).reshape(4, 4).T
            x, y, z, w = n.get("rotation", (0, 0, 0, 1)); R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            M = np.eye(4); M[:3, :3] = R * np.array(n.get("scale", (1, 1, 1))); M[:3, 3] = n.get("translation", (0, 0, 0)); return M
        pila = [(i, np.eye(4), "") for i in s.j["scenes"][s.j.get("scene", 0)]["nodes"]]
        while pila:
            i, M, r = pila.pop(); n = s.j["nodes"][i]; W = M @ m(n); q = r + "/" + n.get("name", str(i))
            if "mesh" in n: yield q, W, s.j["meshes"][n["mesh"]]
            pila += [(c, W, q) for c in n.get("children", ())]
    def tris(s, p):
        i = s.acc(p["indices"]).ravel().astype(np.int64) if "indices" in p else np.arange(s.j["accessors"][p["attributes"]["POSITION"]]["count"]); return i[: len(i) // 3 * 3].reshape(-1, 3)
if __name__ == "__main__":
    for nom in sys.argv[1:]:
        g = Glb(os.path.join(AQUI, "bajado", nom, nom + ".glb")); lo, hi, C, M = np.full(3, 1e9), np.full(3, -1e9), {}, g.j.get("materials", [{}]); N = 0
        for q, W, m in g.nodos():
            for p in m["primitives"]:
                if p.get("mode", 4) != 4: continue
                v = g.acc(p["attributes"]["POSITION"]).astype(float) @ W[:3, :3].T + W[:3, 3]; t = g.tris(p); lo, hi = np.minimum(lo, v[t.ravel()].min(0)), np.maximum(hi, v[t.ravel()].max(0)); k = p.get("material", 0); C.setdefault(k, [0, []]); C[k][0] += len(t); C[k][1].append(q.split("/")[-1][:18]); N += len(t)
        print("==", nom, N, "triangulos; caja", np.round(hi - lo, 3).tolist(), "de", np.round(lo, 2).tolist(), "imagenes", len(g.j.get("images", [])))
        for k, (n, q) in sorted(C.items(), key=lambda a: -a[1][0]):
            m = M[k]; b = m.get("pbrMetallicRoughness", {}); print("  %6d  %-26s" % (n, m.get("name", "?")[:26]), "color", [round(c, 2) for c in b.get("baseColorFactor", [1, 1, 1, 1])], "textura" if "baseColorTexture" in b else "", m.get("alphaMode", ""), "| piezas", len(q), ",".join(sorted(set(q))[:5])[:90])
