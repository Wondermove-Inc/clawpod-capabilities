"""Reading models and drawings. STEP is not read by Blender: `solidcraft-cli run --in part.step --out part.3mf` (cad-3d skill) keeps parts, names, colours and places."""
import math
import os
import re
import xml.etree.ElementTree as ET
import zipfile
import bpy
from mathutils import Matrix
from nodes import Nodes, shader, source

METRE = {'mm': .001, 'cm': .01, 'm': 1., 'in': .0254, 'ft': .3048, 'micron': 1e-6, 'millimeter': .001, 'centimeter': .01, 'meter': 1., 'inch': .0254, 'foot': .3048}


def _op(name, **kw):
    m, f = name.split('.')
    return getattr(getattr(bpy.ops, m), f)(**kw)


def read(s, path, unit=None):
    ext = os.path.splitext(path)[1].lower()
    path = os.path.abspath(path)
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    before = set(bpy.data.objects)
    own = 1.                                                    # what the file itself says a unit is, in metres
    if ext in ('.stl', '.ply', '.obj'):
        _op({'.stl': 'wm.stl_import', '.ply': 'wm.ply_import', '.obj': 'wm.obj_import'}[ext], filepath=path)
        own = .001 if ext == '.stl' else 1.
    elif ext in ('.glb', '.gltf'):
        _op('import_scene.gltf', filepath=path)
    elif ext == '.fbx':
        _op('wm.fbx_import', filepath=path) if hasattr(bpy.types, 'WM_OT_fbx_import') else _op('import_scene.fbx', filepath=path)
    elif ext in ('.usd', '.usda', '.usdc', '.usdz'):
        _op('wm.usd_import', filepath=path)
    elif ext == '.3mf':
        own = _3mf(s, path)
    elif ext == '.svg':
        s.svg(os.path.basename(path), path, 100, 2)
        return 'mm', 'an SVG has no size: 100 wide; s.svg(name, file, width, depth) takes one'
    elif ext == '.dxf':
        raise ValueError('a DXF is a drawing: outlines = s.dxf(path) gives its lines and closed outlines')
    elif ext == '.blend':
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = src.objects
        for o in dst.objects:
            if o and o.name not in s.scene.objects:
                s.scene.collection.objects.link(o)
    elif ext in ('.step', '.stp', '.iges', '.igs'):
        raise ValueError('Blender does not read STEP/IGES. In your workspace, after the cad-3d skill has installed its program: solidcraft-cli run --in part.step --out part.3mf   One file, every part with its name, colour and place; then s.load("part.3mf").')
    else:
        raise ValueError(f'unknown model file {ext}')
    if unit and str(unit).strip().lower() not in METRE:
        raise ValueError(f'unit {unit!r}: one of mm, cm, m, in, ft')
    k, said = (METRE[str(unit).strip().lower()], 'as you said') if unit else (own, 'said by the file' if ext not in ('.stl', '.obj', '.ply') else 'assumed: the file does not say')
    new = [o for o in bpy.data.objects if o not in before]
    if ext in ('.obj', '.ply') and not unit:                    # these files do not say what they count in
        s.deps()
        if max((max(o.dimensions) for o in new), default=0) > 25:
            k = .001
    k0 = k
    # A file in millimetres lands in the studio at its true size, whatever the studio counts in.
    k = k / s.mm * .001 if s.mm != .001 else k
    s.deps()
    for o in new:
        if o.parent is None and k != 1.:
            o.matrix_world = Matrix.Scale(k, 4) @ o.matrix_world
    for o in new:
        if o.type == 'MESH' and ext in ('.stl', '.obj', '.ply', '.3mf'):
            s._weld(o, 1e-7)
            s._finish(o, 30)
        if o.type == 'MESH' and not any(o.data.materials):
            s.paint(o, 'plastic matt #C9CBCD')
    return next(n for n, m in (('mm', .001), ('cm', .01), ('m', 1.), ('inches', .0254), ('feet', .3048), ('micrometres', 1e-6)) if abs(m - (METRE[str(unit).strip().lower()] if unit else k0)) < m * 1e-6), said


def _3mf(s, path):
    z = zipfile.ZipFile(path)
    unit, tag = 'millimeter', lambda e: e.tag.rsplit('}', 1)[-1]
    objs, build, colours = {}, [], {}
    for name in z.namelist():
        if not name.endswith('.model'):
            continue
        root = ET.fromstring(z.read(name))
        unit = root.get('unit', unit)
        for e in root.iter():
            if tag(e) in ('basematerials', 'colorgroup'):
                colours[e.get('id')] = [(m.get('displaycolor') or m.get('color'))[:7] for m in e]
            elif tag(e) == 'object':
                v = [tuple(float(q.get(a)) for a in 'xyz') for q in e.iter() if tag(q) == 'vertex']
                t = [tuple(int(q.get(a)) for a in ('v1', 'v2', 'v3')) for q in e.iter() if tag(q) == 'triangle']
                c = [(q.get('objectid'), q.get('transform')) for q in e.iter() if tag(q) == 'component']
                col = colours.get(e.get('pid'), [None])
                objs[e.get('id')] = (re.sub(r'\s*\([^()]*:\d+\)$', '', e.get('name') or 'part'), v, t, c, col[min(int(e.get('pindex') or 0), len(col) - 1)])
            elif tag(e) == 'item':
                build.append((e.get('objectid'), e.get('transform')))

    def mat(t):
        if not t:
            return Matrix()
        a = [float(x) for x in t.split()]
        return Matrix([[a[0], a[3], a[6], a[9]], [a[1], a[4], a[7], a[10]], [a[2], a[5], a[8], a[11]], [0, 0, 0, 1]])

    def make(i, m):
        name, v, t, comp, col = objs[i]
        if t:
            me = bpy.data.meshes.new(name)
            me.from_pydata(v, [], t)
            me.validate()
            o = bpy.data.objects.new(name, me)
            s.scene.collection.objects.link(o)
            o.matrix_world = m
            if col:
                s.paint(o, 'plastic matt ' + col)
        for j, tr in comp:
            make(j, m @ mat(tr))
    for i, tr in build:
        make(i, mat(tr))
    return METRE[unit]


def dxf(path):
    """Lines of a DXF: [(layer, [(x, y), ...], closed)], in the drawing's units. Blocks are placed, arcs become points."""
    raw = open(path, 'rb').read()
    text = raw.decode('utf-8') if b'\xef\xbb\xbf' == raw[:3] or _utf8(raw) else raw.decode('cp949', 'replace')
    ln = text.replace('\r', '').split('\n')
    pairs = [(int(ln[i]), ln[i + 1].strip()) for i in range(0, len(ln) - 1, 2) if ln[i].strip().lstrip('-').isdigit()]
    ents, blocks, cur, block, sect = [], {}, None, None, None
    for i, (c, v) in enumerate(pairs):
        if c == 0:
            cur = None
            if v == 'SECTION':
                sect = pairs[i + 1][1]
            elif v == 'BLOCK':
                block, cur = [], ['BLOCK', []]
                blocks[id(block)] = (cur, block)
            elif v == 'ENDBLK':
                block = None
            elif sect in ('ENTITIES', 'BLOCKS'):
                cur = [v, []]
                (block if block is not None else ents).append(cur)
        elif cur is not None:
            cur[1].append((c, v))
    named = {next((v for c, v in h[1] if c == 2), ''): (h[1], b) for h, b in blocks.values()}
    out = []

    def arc(cx, cy, rx, a0, a1):
        n = max(4, int(abs(a1 - a0) / math.radians(6)))
        return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + rx * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]

    def run(items, f, depth=0):
        poly = None
        for kind, g in items:
            d, layer = {c: float(v) if 10 <= c <= 59 or 210 <= c <= 239 else v for c, v in g if c not in (100, 330, 102)}, next((v for c, v in g if c == 8), '0')
            if kind == 'LINE':
                out.append((layer, [f(d[10], d[20]), f(d[11], d[21])], False))
            elif kind == 'CIRCLE':
                out.append((layer, [f(*p) for p in arc(d[10], d[20], d[40], 0, 2 * math.pi)[:-1]], True))
            elif kind == 'ARC':
                a, b = math.radians(d[50]), math.radians(d[51])
                out.append((layer, [f(*p) for p in arc(d[10], d[20], d[40], a, b if b > a else b + 2 * math.pi)], False))
            elif kind in ('LWPOLYLINE', 'POLYLINE'):
                pts, bul = [], []
                for c, v in g:
                    if c == 10 and kind == 'LWPOLYLINE':
                        pts.append([float(v), 0])
                        bul.append(0)
                    elif c == 20 and pts:
                        pts[-1][1] = float(v)
                    elif c == 42 and pts:
                        bul[-1] = float(v)
                poly = [layer, pts, bul, int(d.get(70, 0)) & 1]
                if kind == 'LWPOLYLINE':
                    flush(poly, f)
                    poly = None
            elif kind == 'VERTEX' and poly:
                poly[1].append([d[10], d[20]])
                poly[2].append(d.get(42, 0))
            elif kind == 'SEQEND' and poly:
                flush(poly, f)
                poly = None
            elif kind == 'INSERT' and d.get(2) in named and depth < 8:
                h, body = named[d[2]]
                bx, by = (next((float(v) for c, v in h if c == k), 0.) for k in (10, 20))
                r, sx, sy, x, y = math.radians(d.get(50, 0)), d.get(41, 1), d.get(42, 1), d[10], d[20]
                run(body, lambda px, py, f=f: f(x + (px - bx) * sx * math.cos(r) - (py - by) * sy * math.sin(r), y + (px - bx) * sx * math.sin(r) + (py - by) * sy * math.cos(r)), depth + 1)

    def flush(p, f):
        layer, pts, bul, closed = p
        q, n = [], len(pts)
        for i in range(n):
            a, b, k = pts[i], pts[(i + 1) % n], bul[i]
            q.append(tuple(a))
            if k and (closed or i < n - 1):
                t = 4 * math.atan(k)
                L = math.dist(a, b)
                if L > 1e-9:
                    r = L / 2 / math.sin(t / 2)
                    h = r * math.cos(t / 2)
                    cx, cy = (a[0] + b[0]) / 2 - (b[1] - a[1]) / L * h, (a[1] + b[1]) / 2 + (b[0] - a[0]) / L * h
                    a0 = math.atan2(a[1] - cy, a[0] - cx)
                    q += arc(cx, cy, abs(r), a0, a0 + t)[1:-1]
        out.append((layer, [f(*x) for x in q], bool(closed)))
    run(ents, lambda x, y: (x, y))
    return out


def _utf8(b):
    try:
        b.decode('utf-8')
        return True
    except UnicodeDecodeError:
        return False


def export(s, thing, path, size=2048):
    """GLB (web), USDZ (iPhone AR), or STL/OBJ. Grain and prints, which exist only as formulas here, are drawn into pictures first; the scene itself stays as it is."""
    stem, ext = os.path.splitext(os.path.abspath(path))
    ext = {'.gltf': '.glb', '.usd': '.usdz', '.usda': '.usdz', '.usdc': '.usdz'}.get(ext.lower(), ext.lower())      # one file that has everything in it
    if ext not in ('.glb', '.usdz', '.stl', '.obj'):
        raise ValueError(f'export to {ext or path!r}: .glb (web), .usdz (AR on an iPhone), .stl or .obj')
    path = s.own.free(stem + ext, ('.mtl',) if ext == '.obj' else ())
    if os.path.basename(path) != os.path.basename(stem + ext):
        print(f'· {os.path.basename(stem + ext)} was made by somebody else and stays')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc, layer = s.scene, s.layer
    dg, made, mats = s.deps(), [], {}
    for o in s.parts(thing):
        e = o.evaluated_get(dg)
        c = bpy.data.objects.new(o.name + ' web', bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg))
        c.matrix_world = o.matrix_world.copy()
        sc.collection.objects.link(c)
        made.append(c)
    s.deps()
    try:
        for o in layer.objects:
            o.select_set(o in made)
        if ext in ('.stl', '.obj'):
            s._quiet(lambda: _op('wm.stl_export' if ext == '.stl' else 'wm.obj_export', filepath=path, export_selected_objects=True, global_scale=1 / s.mm * (1 if s.mm == .001 else .001)))
            for e in ('.obj', '.mtl') if ext == '.obj' else ('.stl',):
                if os.path.exists(path[:-4] + e):
                    s.own.wrote(path[:-4] + e)
            print(f'· {path}  {os.path.getsize(path) / 1e6:.1f} MB')
            return path
        engine, sc.render.engine = sc.render.engine, 'CYCLES'
        smp, sc.cycles.samples = sc.cycles.samples, 4
        for c in made:
            m = c.active_material
            if m is None or not m.node_tree:
                continue
            p = shader(m)
            printed = any(n.type == 'TEX_IMAGE' for n in m.node_tree.nodes)
            key = (m.name, c.name if p.inputs['Base Color'].is_linked else '')
            if key not in mats:
                w = bpy.data.materials.new(m.name + ' web')
                if not w.node_tree:
                    w.use_nodes = True
                q = shader(w)
                for k in ('Base Color', 'Metallic', 'Roughness', 'IOR', 'Transmission Weight', 'Coat Weight', 'Coat Roughness', 'Emission Color', 'Emission Strength', 'Alpha'):
                    if not p.inputs[k].is_linked:
                        q.inputs[k].default_value = p.inputs[k].default_value
                n = Nodes(w.node_tree)
                if not p.inputs['Base Color'].is_linked and not p.inputs['Emission Color'].is_linked:
                    q.inputs['Roughness'].default_value = _middle(p.inputs['Roughness'])
                    q.inputs['Metallic'].default_value = _middle(p.inputs['Metallic'])
                else:
                    px = size if printed else size // 2
                    layer.objects.active = c
                    uv = c.data.uv_layers.new(name='web')
                    c.data.uv_layers.active = uv
                    for o in layer.objects:
                        o.select_set(o == c)
                    bpy.ops.object.mode_set(mode='EDIT')
                    bpy.ops.mesh.select_all(action='SELECT')
                    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.004)
                    bpy.ops.object.mode_set(mode='OBJECT')
                    out = next(x for x in m.node_tree.nodes if x.type == 'OUTPUT_MATERIAL')
                    was = out.inputs[0].links[0].from_socket
                    vol = out.inputs['Volume'].links[0].from_socket if out.inputs['Volume'].is_linked else None
                    if vol:
                        m.node_tree.links.remove(out.inputs['Volume'].links[0])
                    k = Nodes(m.node_tree)
                    for name, socks in (('Base Color', ('Base Color',)), ('ORM', ('Roughness', 'Metallic')), ('Emission Color', ('Emission Color',))):
                        if not any(p.inputs[z].is_linked for z in socks):
                            continue
                        im = bpy.data.images.new(f'{c.name} {name}', px, px)
                        if name == 'ORM':
                            im.colorspace_settings.name = 'Non-Color'
                            col = k('CombineColor', in0=1., in1=source(p.inputs['Roughness']), in2=source(p.inputs['Metallic'])).outputs[0]
                        else:
                            col = source(p.inputs[name])
                        em = k('Emission', Color=col)
                        m.node_tree.links.new(em.outputs[0], out.inputs[0])
                        t = k('TexImage', image=im)
                        m.node_tree.nodes.active = t
                        s._quiet(lambda: bpy.ops.object.bake(type='EMIT', margin=8, use_clear=True))
                        im.pack()
                        m.node_tree.nodes.remove(t)
                        tx = n('TexImage', image=im)
                        if name == 'ORM':
                            sep = n('SeparateColor', in0=tx.outputs[0])
                            n.put(q, 'Roughness', sep.outputs[1])
                            n.put(q, 'Metallic', sep.outputs[2])
                        else:
                            n.put(q, name, tx.outputs[0])
                    if p.inputs['Emission Strength'].is_linked:
                        q.inputs['Emission Strength'].default_value = 1.
                    m.node_tree.links.new(was, out.inputs[0])
                    if vol:
                        m.node_tree.links.new(vol, out.inputs['Volume'])
                mats[key] = w
            c.data.materials.clear()
            c.data.materials.append(mats[key])
        sc.render.engine, sc.cycles.samples = engine, smp
        for o in layer.objects:
            o.select_set(o in made)
        if ext == '.glb':
            s._quiet(lambda: _op('export_scene.gltf', filepath=path, use_selection=True, export_apply=True, export_animations=False, export_image_format='JPEG'))
        else:
            s._quiet(lambda: _op('wm.usd_export', filepath=path, selected_objects_only=True, export_animation=False))
    finally:
        for c in made:
            bpy.data.objects.remove(c)
    s.own.wrote(path)
    print(f'· {path}  {os.path.getsize(path) / 1e6:.1f} MB')
    return path


def _middle(sock):
    """A single value for an input that is driven by grain: the middle of the range it was given."""
    if not sock.is_linked:
        return sock.default_value
    n = sock.links[0].from_node
    return (n.inputs[3].default_value + n.inputs[4].default_value) / 2 if n.type == 'MAP_RANGE' else .4
