"""Makes a finished room or house (.fbx, .glb, .blend, .obj) ready for Unreal: World.bring(). Runs in Blender, scripts inside the file stay off:
blender -b -Y [house.blend] --python split_set.py -- house.fbx out/house [--drop "palm*,*_grass_2"] [--topiary]
Unreal chokes on what 3D programs leave behind: thousands of faces crushed into one point stop the import for hours, thousands of small objects stop the editor. This throws the crushed ones out, joins what shares a material, puts clear things into pieces of their own (--drop: patterns of names of objects or materials to leave out, a poor garden for instance; --topiary: also clipped cones and balls outside the walls, which often wear the material of the stone and cannot be named) and writes set.json: pieces, materials with their colours and pictures, the maker's cameras and lamps."""
import argparse, fnmatch, json, math, os, sys
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector
a = argparse.ArgumentParser(); a.add_argument("file"); a.add_argument("out"); a.add_argument("--drop", default=""); a.add_argument("--topiary", action="store_true"); a.add_argument("--scale", type=float, default=1); q = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
if not q.file.endswith(".blend"):
    bpy.ops.wm.read_factory_settings(use_empty=True); e = q.file.rsplit(".", 1)[1].lower()
    {"glb": lambda: bpy.ops.import_scene.gltf(filepath=q.file), "gltf": lambda: bpy.ops.import_scene.gltf(filepath=q.file), "fbx": lambda: bpy.ops.import_scene.fbx(filepath=q.file), "obj": lambda: bpy.ops.wm.obj_import(filepath=q.file)}[e]()
S = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); drop = [w.lower() for w in q.drop.split(",") if w]; G, gone, K, turned = {}, [], Matrix.Scale(q.scale, 4), 0
cams = [{"name": o.name, "at": list(o.matrix_world.translation * q.scale * 100), "to": list((o.matrix_world @ Vector((0, 0, -1))) * q.scale * 100), "lens": o.data.lens * 36 / o.data.sensor_width} for o in S.objects if o.type == "CAMERA"]; lamps = [{"name": o.name, "kind": o.data.type, "at": list(o.matrix_world.translation * q.scale * 100), "power": o.data.energy, "colour": list(o.data.color)} for o in S.objects if o.type == "LIGHT"]
def topiary(o):
    P = [o.matrix_world @ Vector(c) * q.scale for c in o.bound_box]; d = [max(p[i] for p in P) - min(p[i] for p in P) for i in range(3)]; w = max(d[0], d[1]); return o.type == "MESH" and len(o.data.polygons) > 60 and min(d) > .3 and min(d[0], d[1]) > .7 * w and (d[2] > 2.2 and d[2] > 1.9 * w and .9 < w < 3.6 and not any(abs(abs(n.normal[k]) - 1) < .01 and n.area > .3 for n in o.data.polygons for k in range(2)) or .35 < d[2] < 2.2 and max(d) < 1.35 * min(d) and len(o.data.polygons) > 150)
def outward(m):
    """Turns closed shells that are inside out (every file from a marketplace has some: one tabletop, half the books). On screen they pass, drawn with light rays they are black. A shell inside a larger one of the same object stays: that is the inner wall of a glass."""
    m.calc_loop_triangles(); n = len(m.loop_triangles); t = np.empty(n * 3, np.int32); m.loop_triangles.foreach_get("vertices", t); f = np.empty(n, np.int32); m.loop_triangles.foreach_get("polygon_index", f); c = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", c); c = c.reshape(-1, 3).astype(np.float64)
    _, w = np.unique(c, axis=0, return_inverse=True); w = w.ravel(); N = int(w.max()) + 1; T = w[t].reshape(-1, 3); ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, f, X = T[ok], f[ok], c[t.reshape(-1, 3)[ok]]
    if not len(T): return 0
    L = np.arange(N)
    while True:      # one number for each shell
        K = L.copy(); q_ = L[T].min(1); [np.minimum.at(K, T[:, i], q_) for i in range(3)]; K = K[K]
        if (K == L).all(): break
        L = K
    _, g = np.unique(L[T[:, 0]], return_inverse=True); g = g.ravel(); k = int(g.max()) + 1; E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]).astype(np.int64); a_, b_ = E[:, 0] * N + E[:, 1], E[:, 1] * N + E[:, 0]; u, j, h = np.unique(a_, return_inverse=True, return_counts=True); whole = np.bincount(np.tile(g, 3), ((h[j.ravel()] != 1) | ~np.isin(b_, u)).astype(float), k) == 0
    o = X.reshape(-1, 3).mean(0); V = np.bincount(g, np.einsum("ij,ij->i", X[:, 0] - o, np.cross(X[:, 1] - o, X[:, 2] - o)) / 6, k); lo, hi = np.full((k, 3), 1e9), np.full((k, 3), -1e9); np.minimum.at(lo, g, X.min(1)); np.maximum.at(hi, g, X.max(1))
    bad = [i for i in np.flatnonzero(whole & (V < 0)) if not (whole & (V > 0) & (lo < lo[i]).all(1) & (hi > hi[i]).all(1)).any()]
    Z = np.empty(len(m.loops) * 3, np.float32); m.corner_normals.foreach_get("vector", Z); Z = Z.reshape(-1, 3); ln = np.empty(n * 3, np.int32); m.loop_triangles.foreach_get("loops", ln); D = np.einsum("ij,ij->i", Z[ln.reshape(-1, 3)[ok]].sum(1), np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0])); against = np.bincount(g, D, k) < -.5 * np.bincount(g, np.abs(D), k); bad = sorted({*bad, *np.flatnonzero(against)} - {i for i in np.flatnonzero(whole & (V > 0))})      # the maker's own shading normals say which side is out, also for a sheet
    if bad: custom = m.has_custom_normals; b = bmesh.new(); b.from_mesh(m); b.faces.ensure_lookup_table(); bmesh.ops.reverse_faces(b, faces=[b.faces[i] for i in np.unique(f[np.isin(g, bad)])]); b.to_mesh(m); b.free()
    if bad and custom:      # turning a face turns its shading normals too; where those had been right they must go back
        Z = np.empty(len(m.loops) * 3, np.float32); m.corner_normals.foreach_get("vector", Z); Z = Z.reshape(-1, 3); F = np.empty(len(m.polygons) * 3, np.float32); m.polygons.foreach_get("normal", F); N = np.empty(len(m.polygons), np.int32); m.polygons.foreach_get("loop_total", N); i = np.repeat(np.arange(len(N)), N); wrong = np.bincount(i, np.einsum("ij,ij->i", Z, F.reshape(-1, 3)[i]), len(N)) < 0; Z[wrong[i]] *= -1; m.normals_split_custom_set(Z.tolist())
    return len(bad)
def pictured(m): return bool(m.node_tree) and any(n.type == "TEX_IMAGE" and n.image and n.image.has_data for n in m.node_tree.nodes)
def boxed(m):
    """Pattern coordinates in metres from six sides, as the kit's own forms have them: wood and cloth then come in their true size."""
    n = len(m.loops); v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", v); v = v.reshape(-1, 3); i = np.empty(n, np.int32); m.loops.foreach_get("vertex_index", i); f = np.empty(len(m.polygons) * 3, np.float32); m.polygons.foreach_get("normal", f); c = np.empty(len(m.polygons), np.int32); m.polygons.foreach_get("loop_total", c); ax = np.repeat(np.abs(f.reshape(-1, 3)).argmax(1), c); p = v[i]
    uv = np.where((ax == 0)[:, None], p[:, [1, 2]], np.where((ax == 1)[:, None], p[:, [0, 2]], p[:, [0, 1]])); [m.uv_layers.remove(l) for l in list(m.uv_layers)]; m.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel())
for o in [o for o in S.objects if o.type in ("MESH", "CURVE", "SURFACE", "FONT") and o.visible_get() and not o.hide_render]:
    if any(fnmatch.fnmatchcase(n.lower(), w) for w in drop for n in [o.name] + [m.name for m in o.data.materials if m]): continue
    if q.topiary and topiary(o): gone.append((o.name, "topiary")); continue
    m = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); n = len(m.vertices)
    if not n or not len(m.polygons): continue
    M = K @ o.matrix_world; m.transform(M); M.determinant() < 0 and m.flip_normals(); c = np.empty(n * 3, np.float32); m.vertices.foreach_get("co", c); c = c.reshape(-1, 3); s = c.max(0) - c.min(0)
    if n > 200 and (np.sort(s)[1] < 2e-4 or len(np.unique(np.round(c, 4), axis=0)) < n * .02): gone.append((o.name, n)); continue
    turned += outward(m)
    if not any(pictured(x) for x in m.materials if x): boxed(m)
    mats = [x.name if x else "none" for x in m.materials] or ["none"]; big = n > 60000; G.setdefault((o.name,) if big or len(mats) > 1 else ("m", mats[0]), []).append(bpy.data.objects.new(o.name, m))
[bpy.data.objects.remove(o) for o in list(bpy.data.objects) if not any(o in L for L in G.values())]; os.makedirs(q.out, exist_ok=True); P = []
def tone(m):
    b = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None) if m.node_tree else None
    if not b: return {}
    img = lambda k: next((os.path.basename(l.from_node.image.filepath or l.from_node.image.name) for l in m.node_tree.links if l.to_node == b and l.to_socket.name == k and l.from_node.type == "TEX_IMAGE" and l.from_node.image), None); v = lambda k: b.inputs[k].default_value
    return {"colour": [round(x, 3) for x in v("Base Color")[:3]], "rough": round(v("Roughness"), 2), "metal": round(v("Metallic"), 2), "alpha": round(v("Alpha"), 2), "clear": round(v("Transmission Weight"), 2), "picture": img("Base Color")}
for i, (k, L) in enumerate(G.items()):
    bpy.ops.object.select_all(action="DESELECT"); [S.collection.objects.link(o) for o in L]; [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active = L[0]; len(L) > 1 and bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = n = f"p{i:03d}"; c = [Vector(x) for x in o.bound_box]
    P.append({"piece": n, "from": k[0] if k[0] != "m" else k[1], "materials": [m.name if m else "none" for m in o.data.materials], "faces": len(o.data.polygons), "low": [round(min(x[j] for x in c) * 100) for j in range(3)], "high": [round(max(x[j] for x in c) * 100) for j in range(3)]})
bpy.ops.object.select_all(action="SELECT"); bpy.ops.export_scene.gltf(filepath=os.path.join(q.out, "set.glb"), use_selection=True, export_format="GLB", export_yup=True, export_animations=False)
used = {m for p in P for m in p["materials"]}; json.dump({"pieces": P, "materials": {m.name: tone(m) for m in bpy.data.materials if m.name in used}, "cameras": cams, "lamps": lamps, "thrown out": gone}, open(os.path.join(q.out, "set.json"), "w"), indent=1, ensure_ascii=False); print("SET", len(P), "pieces", turned, "shells turned outward", sum(p["faces"] for p in P), "faces", len(used), "materials", len(cams), "cameras; thrown out", gone[:6])
