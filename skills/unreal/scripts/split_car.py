"""Splits a car model (.blend, .glb, .fbx, .obj) into body, glass and four wheels for kit.cars.Own. Runs in Blender, scripts inside the file stay off:
blender -b -Y [car.blend] --python split_car.py -- car.glb out/model3 --front=+y --length 469 [--tyre tire] [--glass glass,window] [--up=-y]
Look at the four pictures it writes first: --front is the side the nose points to in Blender (+x -x +y -y), --up y|-y stands a model up that lies on its side. --tyre: a word in the name of the tyre's object or material; everything that lies inside the round of a tyre (rim, disc, bolts) turns with it, callipers stay."""
import argparse, json, math, os, sys
import bpy, numpy as np
from mathutils import Matrix, Vector
a = argparse.ArgumentParser(); a.add_argument("file"); a.add_argument("out"); a.add_argument("--front", default="+y"); a.add_argument("--length", type=float, default=0); a.add_argument("--up", default="z"); a.add_argument("--tyre", default="tire,tyre,pneu,rubber"); a.add_argument("--glass", default="glass,window,windshield"); a.add_argument("--still", default="calliper,caliper,brakepad,brake pad,breakpad"); a.add_argument("--drop", default=""); q = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
words = lambda s: [w.strip().lower() for w in s.split(",") if w.strip()]; has = lambda n, s: any(w in n.lower() for w in words(s))
if not q.file.endswith(".blend"):
    bpy.ops.wm.read_factory_settings(use_empty=True); e = q.file.rsplit(".", 1)[1].lower()
    {"glb": lambda: bpy.ops.import_scene.gltf(filepath=q.file), "gltf": lambda: bpy.ops.import_scene.gltf(filepath=q.file), "fbx": lambda: bpy.ops.import_scene.fbx(filepath=q.file), "obj": lambda: bpy.ops.wm.obj_import(filepath=q.file)}[e]()
S = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); turn = Matrix.Rotation({"z": 0, "y": math.pi / 2, "-y": -math.pi / 2}[q.up], 4, "X"); turn = Matrix.Rotation(math.radians({"+x": 0, "-x": 180, "+y": -90, "-y": 90}[q.front]), 4, "Z") @ turn
def clear(m):      # lenses and covers count as glass whatever they are called
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m and m.node_tree else None; return bool(b) and (b.inputs["Alpha"].default_value < .9 and not b.inputs["Alpha"].is_linked or b.inputs["Transmission Weight"].default_value > .5)
CLEAR = {m.name for m in bpy.data.materials if clear(m)}
new = bpy.data.collections.new("car"); S.collection.children.link(new); src = [o for o in S.objects if o.type in ("MESH", "CURVE", "SURFACE", "FONT") and o.visible_get() and not o.hide_render and not (q.drop and has(o.name, q.drop))]; P = []
for o in src:      # what is really drawn: modifiers and places baked in
    m = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    if len(m.polygons): M = turn @ o.matrix_world; m.transform(M); M.determinant() < 0 and m.flip_normals(); n = bpy.data.objects.new(o.name, m); new.objects.link(n); P.append(n)
[bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name not in new.objects]
co = lambda o: np.array([v.co for v in o.data.vertices]) if len(o.data.vertices) < 50 else (lambda b: (o.data.vertices.foreach_get("co", b), b.reshape(-1, 3))[1])(np.empty(len(o.data.vertices) * 3, np.float32)); box = lambda o: (lambda c: (c.min(0), c.max(0)))(co(o)); names = lambda o: o.name + " " + " ".join(m.name for m in o.data.materials if m)
def pick(L): bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active = L[0]
def apart(o, kind): pick([o]); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.separate(type=kind); bpy.ops.object.mode_set(mode="OBJECT"); return list(bpy.context.selected_objects)
for o in list(P):
    if len(o.data.materials) > 1 and (has(names(o), q.glass) or has(names(o), q.tyre) or has(names(o), q.still) or any(m and m.name in CLEAR for m in o.data.materials)): P.remove(o); P += apart(o, "MATERIAL")
one = lambda o: next((o.data.materials[p.material_index].name for p in o.data.polygons[:1] if o.data.materials and o.data.materials[p.material_index]), ""); lo = np.min([box(o)[0] for o in P], 0); hi = np.max([box(o)[1] for o in P], 0); k = q.length / 100 / (hi - lo)[0] if q.length else 1
T = [o for o in P if has(o.name + " " + one(o), q.tyre)]; quad = lambda c, m: ("F" if c[0] > m[0] else "R") + ("L" if c[1] > m[1] else "R"); mid = (lo + hi) / 2; W = {}
if not T: sys.exit("no tyre found: give --tyre one of " + str(sorted({one(o) for o in P} | {o.name for o in P})[:80]))
for o in T:
    c = co(o)
    for w in ("FL", "FR", "RL", "RR"):
        s = c[((c[:, 0] > mid[0]) == (w[0] == "F")) & ((c[:, 1] > mid[1]) == (w[1] == "L"))]
        if len(s) > 20: b = W.setdefault(w, [s.min(0), s.max(0)]); b[0], b[1] = np.minimum(b[0], s.min(0)), np.maximum(b[1], s.max(0))
R = {w: ((b[0] + b[1]) / 2, (b[1] - b[0])[2] / 2, (b[1] - b[0])[1] / 2) for w, b in W.items()}
def wheel(l, h):
    for w, (c, r, t) in R.items():
        m = (l + h) / 2
        if math.hypot(m[0] - c[0], m[2] - c[2]) < r * .9 and abs(m[1] - c[1]) < t * 1.4 and (h - l)[0] < r * 2.04 and (h - l)[2] < r * 2.04 and l[0] > c[0] - r * 1.03 and h[0] < c[0] + r * 1.03 and l[2] > c[2] - r * 1.03 and h[2] < c[2] + r * 1.03: return w
G = {}
for o in P:
    l, h = box(o); n = o.name + " " + one(o); g = "glass" if (has(n, q.glass) or one(o) in CLEAR) and not has(n, q.tyre) else None
    if not g and has(n, q.still): g = "body"
    if not g:
        g = wheel(l, h)
        near = any(h[0] > c[0] - r and l[0] < c[0] + r and l[2] < c[2] + r * .6 for c, r, t in R.values())
        if not g and near and (has(n, q.tyre) or (h - l)[1] > (hi - lo)[1] * .5 and h[2] < lo[2] + (hi - lo)[2] * .62 and all(any(math.hypot(x - c[0], z - c[2]) < r * 1.03 for c, r, t in R.values()) for x, z in co(o)[::max(1, len(o.data.vertices) // 300)][:, [0, 2]])):      # one object holds parts of all four wheels
            for x in apart(o, "LOOSE"): l, h = box(x); G.setdefault(wheel(l, h) or "body", []).append(x)
            continue
    G.setdefault(g or "body", []).append(o)
os.makedirs(q.out, exist_ok=True); ground = min((b[0][2] for b in W.values()), default=lo[2]); at = Vector((float(np.mean([c[0] for c, _, _ in R.values()])), float(mid[1]), float(ground))); report = {"length": float((hi - lo)[0] * k * 100), "width": float((hi - lo)[1] * k * 100), "height": float((hi - lo)[2] * k * 100), "slots": {}}
for g, L in G.items():
    pick(L); len(L) > 1 and bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = g; o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-at)); o.matrix_world = Matrix(); n = np.zeros(len(o.data.polygons), int); o.data.polygons.foreach_get("material_index", n); report["slots"][g] = {m.name: int((n == i).sum()) for i, m in enumerate(o.data.materials) if m and (n == i).any()}
    pick([o]); bpy.ops.export_scene.gltf(filepath=os.path.join(q.out, g + ".glb"), use_selection=True, export_format="GLB", export_yup=True, export_animations=False)
json.dump(report, open(os.path.join(q.out, "car.json"), "w"), indent=1, ensure_ascii=False); print("CAR", json.dumps(report, ensure_ascii=False))
W_ = S.world or bpy.data.worlds.new("w"); S.world = W_; W_.use_nodes = True; W_.node_tree.nodes.clear(); b, e = W_.node_tree.nodes.new("ShaderNodeBackground"), W_.node_tree.nodes.new("ShaderNodeOutputWorld"); b.inputs[0].default_value = (.6, .62, .66, 1); W_.node_tree.links.new(b.outputs[0], e.inputs[0]); cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.lens = 50
sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); sun.data.energy = 3; sun.rotation_euler = (.6, .3, 0); S.collection.objects.link(sun); S.render.engine = next(x.identifier for x in type(S.render).bl_rna.properties["engine"].enum_items if "EEVEE" in x.identifier); S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 960, 540, 100; S.render.use_compositing = S.render.use_sequencer = False
for n, p in (("front", (6.5, 4, 1.6)), ("rear", (-6.5, -4, 1.8)), ("side", (.1, 8.5, .9)), ("nose", (8.5, 0, .9))): cam.location = p; cam.rotation_euler = (Vector((.0, 0, .65)) - cam.location).to_track_quat("-Z", "Y").to_euler(); S.render.filepath = os.path.join(os.path.abspath(q.out), n + ".png"); bpy.ops.render.render(write_still=True)
