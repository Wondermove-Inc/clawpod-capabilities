"""Open country: uneven ground that is one mesh, things scattered on it by the hundred, and the air above it (fog, drifting mist, light shafts, effects)."""
import random
from .base import *
from . import library, shapes
from .materials import material
def _n2(ix, iy, seed): h = math.sin(ix * 127.1 + iy * 311.7 + seed * 74.7) * 43758.5453; return h - math.floor(h)
def noise2(x, y, seed=0):
    ix, iy = math.floor(x), math.floor(y); fx, fy = x - ix, y - iy; u, v = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy); a, b, c, d = _n2(ix, iy, seed), _n2(ix + 1, iy, seed), _n2(ix, iy + 1, seed), _n2(ix + 1, iy + 1, seed); return (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v
class Land:
    """size in cm. relief: see below. hills: [(width of a hill, height)], coarse to fine. path: [(x, y), …] kept walkable over `wide` cm. shape(x, y, h): own changes, e.g. a slope or a hollow."""
    def __init__(self, world, name="땅", size=(12000, 12000), at=(0, 0), hills=((4200, 420), (900, 60), (210, 14), (60, 4)), mat="brown_mud_leaves_01 220 wet", path=(), wide=260, shape=None, seed=1, step=60, build=True, relief=None):
        self.w, self.name, self.size, self.at, self.hills, self.path, self.wide, self.shape, self.seed = world, name, size, at, hills, list(path), wide, shape, seed
        if not build: self.a = world.things[name]; return      # only its heights, for more work on a ground that stands
        nx, ny = int(size[0] / step), int(size[1] / step); pos, uv, tri = [], [], []
        for j in range(ny + 1):
            for i in range(nx + 1): x, y = (i / nx - .5) * size[0], (j / ny - .5) * size[1]; pos.append((x, y, self.h(x + at[0], y + at[1]))); uv.append((x / 100, y / 100))
        for j in range(ny):
            for i in range(nx): a = j * (nx + 1) + i; b = a + nx + 1; tri += [(a, b, a + 1), (a + 1, b, b + 1)]
        d = unreal.DynamicMesh(); b = unreal.GeometryScriptSimpleMeshBuffers(); put(b, vertices=[V(*p) for p in pos], uv0=[unreal.Vector2D(*u) for u in uv], triangles=[unreal.IntVector(*t) for t in tri]); unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(d, b, 0); unreal.GeometryScript_Normals.set_per_vertex_normals(d)
        if relief:      # (height texture, size of its tile in cm, height in cm, times each edge is halved): real stones and ruts instead of painted ones
            tex, tile, high, fine = relief; g = unreal.GeometryScriptMeshSelection(); unreal.GeometryScript_MeshSubdivide.apply_pn_tessellation(d, unreal.GeometryScriptPNTessellateOptions(), fine); t = unreal.load_asset(tex) if isinstance(tex, str) else tex
            unreal.GeometryScript_MeshDeformers.apply_displace_from_texture_map(d, t, g, unreal.GeometryScriptDisplaceFromTextureOptions(magnitude=float(high), uv_scale=unreal.Vector2D(100 / tile, 100 / tile), center=.5), unreal.GeometryScriptAdaptiveTessellationOptions(), 0); unreal.GeometryScript_Normals.set_per_vertex_normals(d)
        m = shapes.keep(d, world.dir + "/Forms", safe(name), "own", smooth=True); self.a = world.add(name, m, (at[0], at[1], 0), 0, mat=mat)
    def off_path(self, x, y):
        best = 1e9
        for (ax, ay), (bx, by) in zip(self.path, self.path[1:]): dx, dy = bx - ax, by - ay; t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy))); best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
        return best
    def h(self, x, y):
        z = sum((noise2(x / w, y / w, self.seed + k) - .5) * 2 * a * 1.0 for k, (w, a) in enumerate(self.hills))
        if self.path: k = max(0, min(1, (self.off_path(x, y) - self.wide * .5) / (self.wide * 1.6))); k = k * k * (3 - 2 * k); fine = sum((noise2(x / w, y / w, self.seed + i) - .5) * 2 * a * .5 for i, (w, a) in enumerate(self.hills) if w < 500); z = z * k + fine * (1 - k)
        return self.shape(x, y, z) if self.shape else z
    def on(self, name, what, x, y, turn=0, scale=1, sink=0, tilt=(0, 0), mats=None): return self.w.place(name, what, (x, y, self.h(x, y) - sink), R(tilt[0], turn, tilt[1]), scale, mats)
    def scatter(self, name, meshes, n, area=None, scale=(.7, 1.3), sink=.12, tilt=6, clear=0, avoid=(), clump=0, slope=True, seed=5, folder="뿌린 것", where=None):
        """n copies of static meshes. area: (x0, y0, x1, y1). sink: share of its height in the soil. clear: cm kept free beside the path; avoid: [(x, y, radius)]; clump: 0 even … 1 in groups; where(x, y): only there, e.g. above the water."""
        r = random.Random(seed); ms = [m for m in (meshes if isinstance(meshes, (list, tuple)) else [meshes])]; X, Y = self.at; W, H = self.size; x0, y0, x1, y1 = area or (X - W / 2, Y - H / 2, X + W / 2, Y + H / 2); spots = {i: [] for i in range(len(ms))}; made = tries = 0
        while made < n and tries < n * 40:
            tries += 1; x, y = r.uniform(x0, x1), r.uniform(y0, y1)
            if (self.path and self.off_path(x, y) < clear) or any(math.hypot(x - a, y - b) < c for a, b, c in avoid) or (clump and noise2(x / 700, y / 700, seed) < clump * .75) or (where and not where(x, y)): continue
            i = r.randrange(len(ms)); s = r.uniform(*scale); b = ms[i].get_bounding_box(); q = 40; rot = R(r.uniform(-tilt, tilt), r.uniform(0, 360), r.uniform(-tilt, tilt))
            if slope: g = V(self.h(x - q, y) - self.h(x + q, y), self.h(x, y - q) - self.h(x, y + q), 2 * q); rot = unreal.MathLibrary.compose_rotators(rot, unreal.MathLibrary.make_rot_from_zx(g, V(1, 0, 0)))
            spots[i].append(unreal.Transform(V(x, y, self.h(x, y) - b.min.z * s - (b.max.z - b.min.z) * s * sink), rot, V(s, s, s))); made += 1
        a = self.w.add(name, unreal.Actor, (0, 0, 0), folder=folder); S = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); F = unreal.SubobjectDataBlueprintFunctionLibrary
        for i, t in spots.items():
            if not t: continue
            h, why = S.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=S.k2_gather_subobject_data_for_instance(a)[0], new_class=unreal.InstancedStaticMeshComponent)); c = F.get_associated_object(F.get_data(h)); c.set_static_mesh(ms[i]); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); c.add_instances(t, False, True)
        return made
    def forest(self, name, trees, n, area=None, scale=(.8, 1.15), clear=350, avoid=(), clump=.4, seed=9, gap=260, where=None):
        """Megaplants trees (skeletal Nanite plants) or static ones, one actor each: a few dozen near the camera, the far ones behind fog."""
        r = random.Random(seed); X, Y = self.at; W, H = self.size; x0, y0, x1, y1 = area or (X - W / 2, Y - H / 2, X + W / 2, Y + H / 2); P = []; tries = 0
        while len(P) < n and tries < n * 60:
            tries += 1; x, y = r.uniform(x0, x1), r.uniform(y0, y1)
            if (self.path and self.off_path(x, y) < clear) or any(math.hypot(x - a, y - b) < c for a, b, c in avoid) or any(math.hypot(x - a, y - b) < gap for a, b in P) or (clump and noise2(x / 1300, y / 1300, seed) < clump * .75) or (where and not where(x, y)): continue
            P.append((x, y)); s = r.uniform(*scale); self.w.add(f"{name} {len(P)}", r.choice(trees), (x, y, self.h(x, y) - 12), R(r.uniform(-2, 2), r.uniform(0, 360), r.uniform(-2, 2)), s, folder=name)
        return len(P)
def fog(world, density=.02, falloff=.2, colour="#8FA3B5", height=0, start=0, thick=1.0, anis=.55, reach=12000, second=None):
    """Air that shows light. density .005 thin … .08 dense; falloff .05 high … 1 lies on the ground; thick: how strongly beams show; second: (density, falloff, height)."""
    f = world.add("안개", unreal.ExponentialHeightFog, (0, 0, height)).component; put(f, fog_density=float(density), fog_height_falloff=float(falloff), fog_inscattering_luminance=unreal.LinearColor(0, 0, 0, 1), start_distance=float(start), enable_volumetric_fog=True, volumetric_fog_scattering_distribution=float(anis), volumetric_fog_albedo=_byte(colour), volumetric_fog_extinction_scale=float(thick), volumetric_fog_distance=float(reach), fog_cutoff_distance=300000.0 if "하늘돔" in world.things else 0.0)
    if second: s = f.get_editor_property("second_fog_data"); put(s, fog_density=float(second[0]), fog_height_falloff=float(second[1]), fog_height_offset=float(second[2])); f.set_editor_property("second_fog_data", s)
    return f
def _byte(h): h = h.lstrip("#"); return unreal.Color(r=int(h[:2], 16), g=int(h[2:4], 16), b=int(h[4:6], 16), a=255)
def mist(world, name, at, radius, density=1.0, colour="#C6D2DC", height=.35, glow=None):
    """A bank of mist (radius in cm) lying in a hollow; height: its share of the radius."""
    a = world.add(name, unreal.LocalFogVolume, at, 0, (radius / 500, radius / 500, radius * height / 500), folder="안개"); c = a.get_component_by_class(unreal.LocalFogVolumeComponent); put(c, radial_fog_extinction=float(density), height_fog_extinction=float(density) * .6, height_fog_falloff=300.0, fog_albedo=linear(colour))
    if glow: c.set_editor_property("fog_emissive", linear(glow))
    return a
def effect(world, name, system, at, turn=0, scale=1, **values):
    """A Niagara effect of a pack (path or asset). values: its user parameters, float or colour."""
    s = unreal.load_asset(system) if isinstance(system, str) else system; a = world.add(name, s, at, turn, scale, folder="효과"); c = a.get_component_by_class(unreal.NiagaraComponent)
    for k, v in values.items(): c.set_variable_linear_color("User." + k, linear(v)) if isinstance(v, str) else c.set_variable_float("User." + k, float(v))
    return a
def effects_in(folder):
    from .people import _data
    return {str(d.asset_name): str(d.package_name) for d in _data(folder, "NiagaraSystem")}
DRIFT = {      # what floats in the air: grain in cm, fall in cm/s (x, y, z), sway in cm, light it gives off, colour, lit by the scene (0) or glowing (1)
    "ember": (.55, (35, 10, 70), 26, 90, "#FF7A2A", 1), "ash": (1.1, (28, 12, -34), 30, 1, "#8E8A86", 0), "snow": (.8, (30, 10, -85), 18, 1, "#FFFFFF", 0), "dust": (.22, (6, 3, -2), 14, 1, "#E8E0D0", 0), "spray": (.32, (-1150, 0, 130), 16, 1, "#E8EEF4", 0), "rain": (.07, (60, 0, -820), 0, 1, "#C8D4E0", 0), "petal": (1.6, (55, 20, -48), 40, 1, "#F9C9D6", 0), "firefly": (.5, (8, 5, 3), 60, 60, "#D9FF7A", 1)}
def drift(world, name, kind, at, size, n=900, speed=1, seed=1, grain=1, power=1):
    """Embers, ash, snow, dust, rain, petals or fireflies in a box (size in cm) whose middle bottom is `at`; they come back in at the other side, so a film may last as long as it likes."""
    from .materials import Graph, instance
    g0, fall, sway, glow, hexa, own = DRIFT[kind]; g0 *= grain; r = random.Random(seed); pos, tri, u1, u2 = [], [], [], []
    for _ in range(n):
        p = (r.random(), r.random(), r.random()); c = [(p[0] - .5) * size[0], (p[1] - .5) * size[1], p[2] * size[2]]; s = g0 * r.uniform(.5, 1.5); k = len(pos); q = r.uniform(0, 6.28)
        if kind == "rain": L_ = r.uniform(14, 34); pts = [(math.cos(q) * s, math.sin(q) * s, 0), (-math.cos(q) * s, -math.sin(q) * s, 0), (0, 0, L_)]; t = [(0, 1, 2)]; pts = [(x - z * fall[0] / 820, y, z) for x, y, z in pts]
        else: a, b = q, r.uniform(-1, 1); X = (math.cos(a), math.sin(a), b); Y = (-math.sin(a), math.cos(a), r.uniform(-1, 1)); pts = [tuple(s * (X[i] * u + Y[i] * v) for i in range(3)) for u, v in ((1, 0), (0, 1), (-1, 0), (0, -1))]; t = [(0, 1, 2), (0, 2, 3)]
        pos += [V(*[a + b for a, b in zip(c, x)]) for x in pts]; tri += [unreal.IntVector(k + a, k + b, k + c_) for a, b, c_ in t]; u1 += [unreal.Vector2D(p[0], p[1])] * len(pts); u2 += [unreal.Vector2D(p[2], r.random())] * len(pts)
    d = unreal.DynamicMesh(); b = unreal.GeometryScriptSimpleMeshBuffers(); put(b, vertices=pos, uv0=u1, uv1=u1, uv2=u2, triangles=tri); unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(d, b, 0); m = asset(MAT + "/M_Drift")
    if not m:
        g = Graph("M_Drift", two_sided=True); k = lambda v: g.node("Constant", r=float(v)); mask = lambda s, **c: g.link(s, g.node("ComponentMask", **{**dict(r=False, g=False, b=False, a=False), **c})); a, c = g.node("TextureCoordinate", coordinate_index=1), g.node("TextureCoordinate", coordinate_index=2); p = g.node("AppendVector"); g.link(a, p, "A"); g.link(mask(c, r=True), p, "B"); rnd = mask(c, g=True); T_ = g.node("Time")
        v3 = lambda n_: g.link((g.col(n_, unreal.LinearColor(100, 100, 100, 1)), "RGB"), g.node("ComponentMask", r=True, g=True, b=True, a=False)); box = v3("Box"); go = g.op("Multiply", g.op("Divide", v3("Fall"), box), g.op("Multiply", T_, g.op("Add", k(.7), g.op("Multiply", rnd, k(.6))))); wrapped = g.op("Frac", g.op("Add", g.op("Add", p, go), k(100))); move = g.op("Multiply", g.op("Subtract", wrapped, p), box)
        ph = g.op("Multiply", rnd, k(40)); sw = lambda f: g.op("Sine", g.op("Add", g.op("Multiply", T_, k(f)), ph)); xy = g.node("AppendVector"); g.link(sw(.13), xy, "A"); g.link(sw(.09), xy, "B"); s3 = g.node("AppendVector"); g.link(xy, s3, "A"); g.link(sw(.07), s3, "B"); g.out(g.op("Add", move, g.op("Multiply", s3, g.num("Sway", 20))), "WORLD_POSITION_OFFSET")
        tint = g.col("Tint", unreal.LinearColor(1, 1, 1, 1)); own_ = g.num("Glow", 0); blink = g.op("Add", k(.55), g.op("Multiply", sw(1.7), k(.45))); g.out(g.op("Multiply", g.op("Multiply", tint, g.num("Power", 1)), g.op("Multiply", own_, blink)), "EMISSIVE_COLOR"); g.out(g.op("Multiply", tint, g.op("OneMinus", own_)), "BASE_COLOR"); g.out(k(.8), "ROUGHNESS"); g.done()
    mi = instance("Drift", f"drift_{kind}_{key(size, speed, power)}", num={"Sway": sway, "Power": glow * power, "Glow": own}, col={"Tint": linear(hexa), "Box": unreal.LinearColor(*map(float, size), 1), "Fall": unreal.LinearColor(*[x * speed for x in fall], 1)}); a = world.add(name, shapes.keep(d, world.dir + "/Forms", safe(name), "own", nanite=False, collide=False), at, 0, mat=None, folder="공기"); c = a.static_mesh_component; c.set_material(0, mi); put(c, cast_shadow=False); return a
