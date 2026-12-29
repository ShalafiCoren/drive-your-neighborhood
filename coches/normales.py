# -*- coding: utf-8 -*-
"""Las normales buenas de los Tesla aparcados: las del modelo entero del taller de wraps, punto por punto. haz.py las pone en la malla aligerada, que traía las suyas torcidas en las juntas y salía abollada.

    Los modelos enteros (ModelY_High.gltf y Model3_High.gltf) no vienen: son de Tesla, Inc. Su carpeta va en COCHES3D.
    blender --background --factory-startup --python normales.py        # deja obra\\y_normales.npz y obra\\tres_normales.npz
"""
import json, os
import bpy
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); DE = os.environ.get("COCHES3D", os.path.join(AQUI, "coches3d")); OBRA = os.path.join(AQUI, "obra")
FUERA = ("interior", "seat", "steering", "console", "dashboard", "doorcard", "frunk", "trunk_card", "screen", "decor", "handle_int", "display", "pedal", "mirror_int", "speaker", "belt", "visor", "ground", "shadow", "plate", "chargeport", "truck_bed", "floor")
for nom, fich in (("y", "ModelY_High.gltf"), ("tres", "Model3_High.gltf")):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    j = json.load(open(os.path.join(DE, fich), encoding="utf-8"))
    j.pop("animations", None)                                      # con ellas las puertas salen entreabiertas
    for b in j["buffers"]:
        b["uri"] = os.path.relpath(os.path.join(DE, b["uri"]), OBRA).replace("\\", "/")
    quieto = os.path.join(OBRA, nom + "_quieto.gltf")
    with open(quieto, "w", encoding="utf-8") as f:
        json.dump(j, f)
    bpy.ops.import_scene.gltf(filepath=quieto, merge_vertices=False)
    P, N = [], []
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        ruta, q = [], o
        while q:
            ruta.append(q.name.lower())
            q = q.parent
        if any(x in r for r in ruta for x in FUERA):
            continue
        me = o.data
        v = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", v)
        i = np.empty(len(me.loops), "i4"); me.loops.foreach_get("vertex_index", i)
        n = np.empty(len(me.loops) * 3, "f4"); me.corner_normals.foreach_get("vector", n)
        W = np.array(o.matrix_world)
        v, n = v.reshape(-1, 3).astype(float) @ W[:3, :3].T + W[:3, 3], n.reshape(-1, 3).astype(float) @ np.linalg.inv(W[:3, :3])
        me.calc_loop_triangles()
        t = np.empty(len(me.loop_triangles) * 3, "i4"); me.loop_triangles.foreach_get("loops", t)
        P.append(v[i][t]), N.append((n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9))[t])
    P, N = np.concatenate(P), np.concatenate(N)
    if np.ptp(P[:, 0]) > np.ptp(P[:, 1]):
        P, N = np.stack([-P[:, 1], P[:, 0], P[:, 2]], 1), np.stack([-N[:, 1], N[:, 0], N[:, 2]], 1)
    np.savez_compressed(os.path.join(OBRA, nom + "_normales.npz"), P=P.reshape(-1, 3, 3).astype("f4"), N=N.reshape(-1, 3, 3).astype("f4"))      # triángulos sueltos
    print("NORMALES", nom, len(P) // 3, P.min(0).round(3).tolist(), P.max(0).round(3).tolist())
