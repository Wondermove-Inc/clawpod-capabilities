"""Forms at real size with soft edges; every form is a Nanite static mesh with real-size texture coordinates and collision."""
from .base import *
P, M, U, N, B, A = unreal.GeometryScript_Primitives, unreal.GeometryScript_MeshModeling, unreal.GeometryScript_UVs, unreal.GeometryScript_Normals, unreal.GeometryScript_MeshBooleans, unreal.GeometryScript_NewAssetUtils
PO = unreal.GeometryScriptPrimitiveOptions
CENTRE, BASE = unreal.GeometryScriptPrimitiveOriginMode.CENTER, unreal.GeometryScriptPrimitiveOriginMode.BASE
def ccw(p): return p if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) > 0 else p[::-1]
def soften(d, edge):
    if edge > 0: M.apply_mesh_polygroup_bevel(d, unreal.GeometryScriptMeshBevelOptions(bevel_distance=edge, subdivisions=2, round_weight=1.0))
    return d
def cube(size, edge=.3, at=(0, 0, 0), into=None):
    d = into or unreal.DynamicMesh(); return soften(P.append_box(d, PO(), T(at), *map(float, size), origin=BASE), min(edge, min(size) / 3)) if into is None else P.append_box(d, PO(), T(at), *map(float, size), origin=BASE)
def drum(r, h, edge=.3, sides=64): return soften(P.append_cylinder(unreal.DynamicMesh(), PO(), T(), float(r), float(h), radial_steps=sides, height_steps=0, capped=True, origin=BASE), min(edge, r / 3, h / 3))
def turned(profile, sides=72):
    """[(radius, height), ...] turned round the upright axis."""
    return P.append_revolve_path(unreal.DynamicMesh(), PO(), T(), [unreal.Vector2D(*map(float, p)) for p in profile], unreal.GeometryScriptRevolveOptions(hard_normals=True, hard_normal_angle=35), sides, True)
def hoop(section, sides=256):
    """[(radius, height), ...] closed and turned round the upright axis with a hole in the middle: rings, tyres, bracelets, frames. turned() would fill the hole."""
    return P.append_revolve_polygon(unreal.DynamicMesh(), PO(), T(), [unreal.Vector2D(*map(float, p)) for p in ccw(list(section))], unreal.GeometryScriptRevolveOptions(revolve_degrees=360, hard_normals=False), 0.0, sides)
def plate(points, h, edge=.3): return soften(P.append_simple_extrude_polygon(unreal.DynamicMesh(), PO(), T(), [unreal.Vector2D(*map(float, p)) for p in ccw(list(points))], float(h)), edge)
def pipe(path, r=2, sides=16, section=None):
    """A tube, or any section [(x, y)], along points in space."""
    s = section or [(r * math.cos(2 * math.pi * i / sides), r * math.sin(2 * math.pi * i / sides)) for i in range(sides)]; tr = []
    for i, p in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]; tr.append(unreal.Transform(V(p), unreal.MathLibrary.make_rot_from_x(V(*[y - x for x, y in zip(a, b)])), V(1, 1, 1)))
    return P.append_sweep_polygon(unreal.DynamicMesh(), PO(), T(), [unreal.Vector2D(*p) for p in ccw(list(s))], tr, loop=False, capped=True, miter_limit=2.0)
def cut(d, tool, at=(0, 0, 0), turn=0, op="SUBTRACT"): return B.apply_mesh_boolean(d, T(), tool, T(at, turn), getattr(unreal.GeometryScriptBooleanOperation, op), unreal.GeometryScriptMeshBooleanOptions(fill_holes=True, simplify_output=True))
def join(d, other, at=(0, 0, 0), turn=0, scale=1): return unreal.GeometryScript_MeshEdits.append_mesh(d, other, T(at, turn, scale))
def card(w, h, thick=.4):
    """An upright picture facing +x, filled once; its middle bottom is the origin."""
    m = max(w, h); d = P.append_rectangle_xy(unreal.DynamicMesh(), PO(), unreal.Transform(V(thick, 0, h / 2), unreal.MathLibrary.make_rot_from_xy(V(0, -1, 0), V(0, 0, -1)), V(1, 1, 1)), float(w), float(h)); return U.scale_mesh_u_vs(d, 0, unreal.Vector2D(m / w, m / h), unreal.Vector2D(0, 0), unreal.GeometryScriptMeshSelection())
def ball(r, squash=1, n=28): return turned([(r * math.sin(math.pi * i / n), r * squash * (1 - math.cos(math.pi * i / n))) for i in range(n + 1)], 64)
def brilliant(r=1):
    """A round brilliant with the real cut's 57 facets, girdle at z=0, table up; keep(…, smooth=True), so that every facet stays flat. For materials.solid("#FFFFFF", 300, 2.4) and path tracing."""
    q = lambda R_, i, z: V(R_ * math.cos(i * math.pi / 8), R_ * math.sin(i * math.pi / 8), z); F = []
    for i in range(0, 16, 2):      # table, stars, bezels, upper girdle, girdle, lower girdle, pavilion mains
        t, u, s0, s1, l0, l1 = q(.57, i, .295), q(.57, i + 2, .295), q(.8, i - 1, .179), q(.8, i + 1, .179), q(.25, i - 1, -.692), q(.25, i + 1, -.692); g = [q(1, i + k, 0) for k in range(3)]; h = [q(1, i + k, -.04) for k in range(3)]
        F += [(V(0, 0, .295), t, u), (t, s1, u), (t, s0, g[0]), (t, g[0], s1), (s1, g[0], g[1]), (s1, g[1], g[2]), (g[0], h[0], h[1]), (g[0], h[1], g[1]), (g[1], h[1], h[2]), (g[1], h[2], g[2]), (l1, h[0], h[1]), (l1, h[1], h[2]), (V(0, 0, -.882), l0, h[0]), (V(0, 0, -.882), h[0], l1)]
    v, tr = [], []
    for a, b, c in F: o = (b - a).cross(c - a).dot(a + b + c - V(0, 0, -.6)) > 0; tr.append(unreal.IntVector(len(v), len(v) + 1, len(v) + 2)); v += [p * r for p in ((a, c, b) if o else (a, b, c))]
    f = unreal.GeometryScriptSimpleMeshBuffers(); put(f, vertices=v, triangles=tr, uv0=[unreal.Vector2D(p.x, p.y) for p in v]); d = unreal.DynamicMesh(); unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(d, f, 0); return N.set_per_face_normals(d)
def many(items, edge=.15):
    """Many boxes as one mesh: [((x, y, z), (sx, sy, sz), turn), …]; bottles and cans: ((x, y, z), (radius, height))."""
    d = unreal.DynamicMesh()
    for at, s, *t in items:
        if len(s) == 3: P.append_box(d, PO(), T(at, t[0] if t else 0), *map(float, s), origin=BASE)
        else: r, h = s; P.append_revolve_path(d, PO(), T(at), [unreal.Vector2D(*p) for p in ((r, 0), (r, h * .58), (r * .4, h * .76), (r * .4, h))], unreal.GeometryScriptRevolveOptions(hard_normals=True, hard_normal_angle=40), 14, True)
    return d
def keep(d, folder, name, uv="box", nanite=True, collide=True, smooth=False):
    """Dynamic mesh -> saved static mesh. Boxes map texture at true size: 1 unit of UV = 1 metre."""
    sel = unreal.GeometryScriptMeshSelection()
    if not smooth: N.compute_split_normals(d, unreal.GeometryScriptSplitNormalsOptions(split_by_opening_angle=True, opening_angle_deg=30, split_by_face_group=False), unreal.GeometryScriptCalculateNormalsOptions())
    if uv == "box": U.set_mesh_u_vs_from_box_projection(d, 0, unreal.Transform(V(0, 0, 0), R(), V(100, 100, 100)), sel)
    path = f"{folder}/{name}"
    if asset(path): EAL.delete_asset(path)
    o = unreal.GeometryScriptCreateNewStaticMeshAssetOptions(enable_recompute_normals=False, enable_recompute_tangents=True, enable_collision=collide, collision_mode=unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    if nanite: o.set_editor_property("nanite_settings", unreal.MeshNaniteSettings(enabled=True))
    m = A.create_new_static_mesh_asset_from_mesh(d, path, o); m = m[0] if isinstance(m, tuple) else m
    if not m or not EAL.save_loaded_asset(m, False): raise RuntimeError("the form could not be saved: " + path)      # unsaved forms are gone after a restart
    return m

def tiled(nx, ny, tile, joint=.25, h=2, seed=1):
    """A floor of single slabs, each showing another part of the stone."""
    import random
    r = random.Random(seed); d = unreal.DynamicMesh(); tx, ty = tile
    for i in range(nx):
        for j in range(ny):
            c = soften(P.append_box(unreal.DynamicMesh(), PO(), T(), tx - joint, ty - joint, float(h), origin=BASE), .12); U.set_mesh_u_vs_from_box_projection(c, 0, unreal.Transform(V(r.uniform(-500, 500), r.uniform(-500, 500), 0), R(yaw=r.choice((0, 180))), V(100, 100, 100)), unreal.GeometryScriptMeshSelection())
            unreal.GeometryScript_MeshEdits.append_mesh(d, c, T(((i - (nx - 1) / 2) * tx, (j - (ny - 1) / 2) * ty, 0)))
    return d
def drape(width, height, folds=9, depth=5, seed=1, thick=.15):
    """A hanging curtain with uneven folds; runs along y, hangs from its top at z=height."""
    import random
    r = random.Random(seed); a = [r.uniform(.6, 1.15) for _ in range(folds + 2)]; w = [r.uniform(.8, 1.25) for _ in range(folds + 1)]; k = sum(w); pts = []; y = -width / 2; n = 12
    for i in range(folds):
        L = width * w[i] / k
        for q in range(n): t = q / n; pts.append((math.sin(2 * math.pi * t) * depth * (a[i] * (1 - t) + a[i + 1] * t), y + L * t + math.sin(4 * math.pi * t) * L * .06))
        y += L
    return P.append_simple_extrude_polygon(unreal.DynamicMesh(), PO(), T(), [unreal.Vector2D(*p) for p in ccw(pts + [(x - thick, yy) for x, yy in pts[::-1]])], float(height), height_steps=1)
def tufts(size=50, gap=.75, height=1.5, seed=1, blades=5):
    """A square of rug with real pile: every tuft a few bent yarn ends. Lay tiles side by side (see World.rug)."""
    import random
    r = random.Random(seed); pos, tri = [], []; n = int(size / gap)
    for i in range(n):
        for j in range(n):
            x, y = (i + .5) * gap - size / 2 + r.uniform(-.25, .25) * gap, (j + .5) * gap - size / 2 + r.uniform(-.25, .25) * gap; lean = r.uniform(-.16, .16)      # a pattern here would show where the squares meet
            for b in range(blades):
                a = r.uniform(0, 6.283); w = r.uniform(.13, .2); h = height * r.uniform(.72, 1.1); dx, dy = math.cos(a) * w, math.sin(a) * w; ox, oy = r.uniform(-.3, .3) * gap, r.uniform(-.3, .3) * gap; bx, by = math.cos(a + 1.57) * h * .35 + lean * h, math.sin(a + 1.57) * h * .35; k = len(pos)
                pos += [(x + ox - dx, y + oy - dy, 0), (x + ox + dx, y + oy + dy, 0), (x + ox - dx * .9 + bx * .35, y + oy - dy * .9 + by * .35, h * .6), (x + ox + dx * .9 + bx * .35, y + oy + dy * .9 + by * .35, h * .6), (x + ox + bx, y + oy + by, h)]
                tri += [(k, k + 1, k + 2), (k + 1, k + 3, k + 2), (k + 2, k + 3, k + 4), (k, k + 2, k + 1), (k + 1, k + 2, k + 3), (k + 2, k + 4, k + 3)]
    d = unreal.DynamicMesh(); b = unreal.GeometryScriptSimpleMeshBuffers(); b.set_editor_property("vertices", [V(*p) for p in pos]); b.set_editor_property("uv0", [unreal.Vector2D(p[0] / 100, p[1] / 100) for p in pos]); b.set_editor_property("normals", [unreal.MathLibrary.normal(V(0, 0, 1)) for _ in pos]); b.set_editor_property("triangles", [unreal.IntVector(*t) for t in tri])
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(d, b, 0); return d
def relax(mesh, soft=.8, dents=(), wave=22, seed=2, crease=.14):
    """A copy of a too perfect upholstered form with the small unevenness of real filling, and dents [(x, y, z, radius, depth)] where something rests."""
    d = unreal.DynamicMesh(); r = unreal.GeometryScript_AssetUtils.copy_mesh_from_static_mesh_v2(mesh, d, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD(), False) if hasattr(unreal.GeometryScript_AssetUtils, "copy_mesh_from_static_mesh_v2") else unreal.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(mesh, d, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    n = unreal.GeometryScriptPerlinNoiseOptions(); l = n.get_editor_property("base_layer"); put(l, magnitude=soft, frequency=1 / wave, random_seed=seed); n.set_editor_property("base_layer", l); n.set_editor_property("apply_along_normal", True); s = unreal.GeometryScriptMeshSelection(); unreal.GeometryScript_MeshDeformers.apply_perlin_noise_to_mesh(d, s, n)
    if crease:
        if unreal.GeometryScript_MeshQueries.get_num_triangle_i_ds(d) < 90000: unreal.GeometryScript_MeshSubdivide.apply_pn_tessellation(d, unreal.GeometryScriptPNTessellateOptions(), 1)
        l = n.get_editor_property("base_layer"); put(l, magnitude=crease, frequency=1 / 5.5, random_seed=seed + 7); n.set_editor_property("base_layer", l); unreal.GeometryScript_MeshDeformers.apply_perlin_noise_to_mesh(d, s, n)
    if dents:
        q = unreal.GeometryScript_MeshQueries.get_all_vertex_positions(d, False); vl = next(x for x in (q if isinstance(q, tuple) else (q,)) if isinstance(x, unreal.GeometryScriptVectorList)); P_ = list(unreal.GeometryScript_List.convert_vector_list_to_array(vl)); out = []
        for p in P_:
            z = p.z
            for x, y, zz, rad, dep in dents:
                q = math.dist((p.x, p.y, p.z), (x, y, zz)) / rad
                if q < 1: z -= dep * (1 - q * q) ** 2
            out.append(V(p.x, p.y, z))
        unreal.GeometryScript_MeshEdits.set_all_mesh_vertex_positions(d, unreal.GeometryScript_List.convert_array_to_vector_list(out))
    return d

def slab(size, shift=(0, 0), edge=.12):
    """An upright panel (thickness, width, height) cut from another part of the stone than its neighbour: shift in metres."""
    d = soften(P.append_box(unreal.DynamicMesh(), PO(), T(), *map(float, size), origin=BASE), edge); U.set_mesh_u_vs_from_box_projection(d, 0, unreal.Transform(V(0, shift[0] * 100, shift[1] * 100), R(), V(100, 100, 100)), unreal.GeometryScriptMeshSelection()); return d
