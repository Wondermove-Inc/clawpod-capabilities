"""World: one level with its light, things, cameras and pictures."""
from .base import *
from . import library, materials, shapes
from .materials import material, aged, picture
EV = {"sunny": 14, "overcast": 12.5, "shade": 11.5, "bright room": 8.5, "room": 7.5, "evening room": 5.5, "night street": 1.7, "night": .6}
def solid(): """In an editor just started the meshes of a level are still being built and a ray falls through them: people then stand below the ground. This waits for them."""; unreal.SystemLibrary.execute_console_command(None, "Editor.AsyncAssetCompilationFinishAll")
class World:
    def __init__(self, name, fresh=True):
        self.name, self.dir = name, "/Game/" + safe(name); self.les, self.eas, self.ues = sub(unreal.LevelEditorSubsystem), sub(unreal.EditorActorSubsystem), sub(unreal.UnrealEditorSubsystem)
        path = f"{self.dir}/{safe(name)}"
        if EAL.does_asset_exist(path):          # an open or used level cannot be deleted; it is emptied instead
            self.les.load_level(path); solid()
            if fresh: self.eas.destroy_actors([a for a in self.eas.get_all_level_actors() if not isinstance(a, (unreal.WorldSettings, unreal.Brush))])
        elif not self.les.new_level(path): raise RuntimeError("the level could not be made: " + path)
        if sub(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().split(".")[0] != path: raise RuntimeError("the editor shows another level than " + path)
        breathe(); self.path = path; self._know()
    @classmethod
    def on(cls, name, source):
        """A ready-made set (level of a pack) as the ground for an own scene: a copy, the pack stays as it is."""
        w = cls.__new__(cls); w.name, w.dir = name, "/Game/" + safe(name); w.les, w.eas, w.ues = sub(unreal.LevelEditorSubsystem), sub(unreal.EditorActorSubsystem), sub(unreal.UnrealEditorSubsystem); w.path = f"{w.dir}/{safe(name)}"
        if not EAL.does_asset_exist(w.path): EAL.duplicate_asset(source, w.path); EAL.save_asset(w.path, False)
        w.les.load_level(w.path); solid(); breathe(); w._know(); more = sorted({l for l in map(_level, w.things.values()) if l != w.path})
        if more: print(f"note: only the top level is a copy; these still belong to the pack, what is changed in them is not kept: {more}")
        return w
    def bring(self, folder, looks=None, at=(0, 0, 0), turn=0, name="세트"):
        """Stands the pieces of a finished room or house here that scripts/split_set.py wrote (folder with set.glb, set.json). looks: {name of the file's material: phrase or material}, * at the end for all that begin so; what has none keeps its own colour and picture. Returns set.json: "cameras" are the maker's own views (at, to in cm, lens), good places to begin."""
        folder = os.path.expanduser(folder); d = json.load(open(os.path.join(folder, "set.json"), encoding="utf-8")); dest = f"{KIT}/Sets/{safe(os.path.basename(folder.rstrip('/')))}_{zlib.crc32(open(os.path.join(folder, 'set.glb'), 'rb').read()):08x}"; looks = looks or {}
        if not EAL.does_directory_exist(dest): AT.import_asset_tasks([put(unreal.AssetImportTask(), filename=os.path.join(folder, "set.glb"), destination_path=dest, automated=True, save=True, replace_existing=True)])
        c, s_ = math.cos(math.radians(turn)), math.sin(math.radians(turn)); put_ = lambda q: [at[0] + q[0] * c + q[1] * s_, at[1] + q[0] * s_ - q[1] * c, at[2] + q[2]]; got = {}      # Blender's left is Unreal's right
        for p in EAL.list_assets(dest, recursive=True):
            m = unreal.load_asset(p)
            if isinstance(m, unreal.StaticMesh): got[m.get_name()] = whole(m)
        for q in d["pieces"]:
            m = got.get(q["piece"])
            if not m: print("piece not brought:", q["piece"], q["from"]); continue
            a = self.add(f"{name} {q['piece']}", m, at, turn, folder=name)
            for i, t in enumerate(m.static_materials):
                n = str(t.material_slot_name); v = looks.get(n) or next((x for k, x in looks.items() if k.endswith("*") and n.startswith(k[:-1])), None)
                if v is not None: a.static_mesh_component.set_material(i, material(v))
        for v in d["cameras"]: v["at"], v["to"] = put_(v["at"]), put_(v["to"])
        for v in d["lamps"]: v["at"] = put_(v["at"])
        return d
    def _know(self):
        """What stands in the level, with its look and cameras, so that work on it can go on."""
        self.things = {a.get_actor_label(): a for a in self.eas.get_all_level_actors()}; self.pp = self.things.get("Post"); self.cams = {n: a for n, a in self.things.items() if isinstance(a, unreal.CineCameraActor)}; self.cam = next(reversed(self.cams.values()), None)
    # ---- things ---------------------------------------------------------------------------------------------------
    def add(self, name, what, at=(0, 0, 0), turn=0, scale=1, mat=None, folder=""):
        """An actor of a mesh or a class; the same name replaces the old one."""
        old = self.things.pop(name, None)
        if old and unreal.SystemLibrary.is_valid(old):
            if isinstance(old, unreal.CineCameraActor) != (what is unreal.CineCameraActor): print(f"note: '{name}' was another kind of thing and is gone now")
            self.eas.destroy_actor(old)
        rot = turn if isinstance(turn, unreal.Rotator) else R(yaw=turn)
        a = self.eas.spawn_actor_from_class(what, V(at), rot) if isinstance(what, type) or isinstance(what, unreal.Class) else self.eas.spawn_actor_from_object(what, V(at), rot)
        a.set_actor_label(name); a.set_actor_scale3d(V(scale, scale, scale) if isinstance(scale, (int, float)) else V(scale))
        if folder: a.set_folder_path(folder)
        if mat:
            c = a.static_mesh_component
            for i in range(c.get_num_materials()): c.set_material(i, material(mat))
        self.things[name] = a; return a
    def remove(self, *starts):
        """Takes away everything whose name begins with one of these, cameras too: w.remove("컷", "주인공")."""
        for n in [x for x in self.things if x.startswith(starts)]:
            a = self.things.pop(n); self.cams.pop(n, None); self.cam = self.cam if self.cam != a else next(reversed(self.cams.values()), None)
            if unreal.SystemLibrary.is_valid(a): self.eas.destroy_actor(a)
        return self
    def ground(self, x, y, top=3000, depth=6000):
        """Height of what lies under (x, y) seen from `top`: floor, step, bridge; people and what they wear do not count. None over nothing."""
        skip = [a for a in self.things.values() if unreal.SystemLibrary.is_valid(a) and (isinstance(a, unreal.SkeletalMeshActor) or a.get_attach_parent_actor())]; h = unreal.SystemLibrary.line_trace_single(sub(unreal.UnrealEditorSubsystem).get_editor_world(), V(x, y, top), V(x, y, top - depth), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, skip, unreal.DrawDebugTrace.NONE, True); return h.to_tuple()[4].z if h else None
    # ---- how things are held: every one rests, hangs, is on a wall, or floats on purpose --------------------------
    def _parts(self, name):
        G = [a for n, a in self.things.items() if n == name or f"part:{name}" in map(str, a.tags)]
        if not G: raise ValueError(f"{name}: not in this world")
        B = [a.get_actor_bounds(False) for a in G]; lo = [min(getattr(o, k) - getattr(e, k) for o, e in B) for k in "xyz"]; hi = [max(getattr(o, k) + getattr(e, k) for o, e in B) for k in "xyz"]; return G, lo, hi
    def _hit(self, a, b, G):
        h = unreal.SystemLibrary.line_trace_single(sub(unreal.UnrealEditorSubsystem).get_editor_world(), V(*a), V(*b), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, G, unreal.DrawDebugTrace.NONE, True); h = h.to_tuple() if h else None; return (h[4], h[9]) if h and h[0] else None
    def _foot(self, name):
        """(its actors, cm of air under it (below 0: so deep inside, looked for up to 12 cm), what is under it or None)."""
        G, lo, hi = self._parts(name); o, e = min((a.get_actor_bounds(False) for a in G), key=lambda q: q[0].z - q[1].z); low = lo[2]
        def down(x, y):
            skip = list(G)
            for _ in range(5):      # what itself begins higher stands on us, not we on it
                h = self._hit((x, y, low + 12), (x, y, low - 600), skip)
                if not h or not h[1]: return h
                q, d = h[1].get_actor_bounds(False)
                if q.z - d.z < low + .3: return h
                skip.append(h[1])
        H = [down(o.x + i * e.x, o.y + j * e.y) for i in (-.45, -.2, 0, .2, .45) for j in (-.45, -.2, 0, .2, .45)]
        H = [h for h in H if h]; z = max(H, key=lambda h: h[0].z) if H else None; return G, (low - z[0].z if z else None), z and (z[1].get_actor_label() if z[1] else "")
    def _side(self, name, reach):
        """The nearest thing beside it: (cm of air, direction, what it is) or None."""
        G, lo, hi = self._parts(name); c = [(a + b) / 2 for a, b in zip(lo, hi)]; out = []
        for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            r = (hi[0] - lo[0]) / 2 * abs(x) + (hi[1] - lo[1]) / 2 * abs(y)
            for k in (-.35, 0, .35):
                h = self._hit((c[0], c[1], c[2] + k * (hi[2] - lo[2])), (c[0] + x * (r + reach), c[1] + y * (r + reach), c[2] + k * (hi[2] - lo[2])), G)
                if h: out.append((math.hypot(h[0].x - c[0], h[0].y - c[1]) - r, (x, y), h[1]))
        return min(out, key=lambda q: q[0]) if out else None
    def _shift(self, G, x=0, y=0, z=0): [a.set_actor_location(V(q.x + x, q.y + y, q.z + z), False, False) for a in G for q in [a.get_actor_location()]]
    def _say(self, G, how): [a.set_editor_property("tags", [t for t in a.tags if not str(t).startswith("held:")] + ["held:" + how]) for a in G]      # stays with the level
    def rest(self, *names):
        """Stands or lies on what is under it, however high that is: w.model("vase", …, at=(x, y, 41)); w.rest("vase"). Heights typed by hand leave a gap that everybody sees. From the lowest to the highest: the tray, the books on it, the cup on the books."""
        for n in names:
            G, gap, on = self._foot(n)
            if gap is None: print(f"{n}: nothing under it to stand on"); continue
            self._shift(G, z=-gap); self._say(G, "rests"); abs(gap) > .05 and print(f"{n}: {gap:.1f} cm down, now on {on}" if gap > 0 else f"{n}: was {-gap:.1f} cm inside {on}, now on it")
        return self
    def hang(self, name, cord=None, mat="paint #1B1A19 satin", thick=.6):
        """Hangs from what is above it (a ceiling, a beam): pushed up against it, or with cord=cm so far below it on a cord that is drawn."""
        G, lo, hi = self._parts(name); c = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2); h = self._hit((*c, hi[2] - .3), (*c, hi[2] + 3000), G)
        if not h: print(f"{name}: nothing above it to hang from"); return self
        self._shift(G, z=h[0].z - (cord or 0) - hi[2]); self._say(G, "hangs")
        if cord: self._say([self.cyl(name + " 줄", thick / 2, cord + .3, (*c, h[0].z - cord - .3), mat=mat, edge=0)], "hangs")
        return self
    def mount(self, *names, reach=200):
        """On the wall: pushed against the nearest upright surface within reach cm (a picture, a shelf, a switch, a wall lamp)."""
        for n in names:
            q = self._side(n, reach); G = self._parts(n)[0]
            if not q: print(f"{n}: no wall within {reach} cm"); continue
            self._shift(G, q[1][0] * q[0], q[1][1] * q[0]); self._say(G, "wall")
        return self
    def floats(self, *names):
        """In the air on purpose (a product that levitates, an exploded view, splashing drops, a drone, a balloon, a word in space): held() leaves it alone and says when it touches something by accident."""
        for n in names: self._say(self._parts(n)[0], "floats")
        return self
    def held(self, more=.4):
        """Is everything held as it should be? Prints and returns [(name, what is wrong)]: stands on air, sinks in, hangs from nothing, stands off its wall, should float but touches. Nothing is changed. What nobody declared is judged by itself: it must stand on something or touch something much larger above or beside it. Inner parts of a lamp or a cupboard of a pack may be named too: look at them. Neither does this see what only looks afloat: a table whose legs hide behind a sofa, a lamp mirrored in a window."""
        out = []; big = lambda a: (lambda e: max(e.x, e.y, e.z))(a.get_actor_bounds(False)[1]) if a else 1e9
        for n, a in self.things.items():
            if not isinstance(a, unreal.StaticMeshActor) or any(str(t).startswith("part:") for t in a.tags): continue
            how = next((str(t)[5:] for t in a.tags if str(t).startswith("held:")), None); G, lo, hi = self._parts(n); w, h = max(hi[0] - lo[0], hi[1] - lo[1]), hi[2] - lo[2]
            if not how and (w > 120 or w < 5 or h > 120): continue
            gap, on = self._foot(n)[1:]; c = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2); top = self._hit((*c, hi[2] - .3), (*c, hi[2] + 2.5), G); air = "nothing under it" if gap is None else f"{gap:.1f} cm of air under it, over {on}"
            if how == "rests": bad = f"should stand: {air}" if gap is None or gap > more else f"sinks {-gap:.1f} cm into {on}" if gap < -max(1.0, more) else ""
            elif how == "hangs": bad = "" if top or any(big(x) and k.startswith(n + " 줄") for k, x in self.things.items()) else "should hang: nothing above it holds it"
            elif how == "wall": q = self._side(n, 60); bad = "" if q and q[0] <= max(more, 1.0) else "should be on a wall: " + (f"{q[0]:.1f} cm off {q[2].get_actor_label() if q[2] else ''}" if q else "none within 60 cm")
            elif how == "floats": bad = f"should float: touches {on}" if gap is not None and gap < max(more, .04 * h) else ""
            elif gap is None or not more < gap < 120: bad = ""
            else: q = self._side(n, 2.5); m = 2 * max(map(big, G)); bad = "" if top and big(top[1]) > m or q and q[0] < 2.5 and big(q[2]) > m else air
            if bad: out.append((n, bad)); print(f"{n}: {bad}")
        return out
    def form(self, name, d, at=(0, 0, 0), turn=0, mat="paint #D8D8D4", uv="box", **k): return self.add(name, shapes.keep(d, self.dir + "/Forms", safe(name) + "_" + key(name), uv), at, turn, mat=mat, **k)
    def _same(self, kind, build, *numbers, uv="box"):
        """Equal forms share one mesh."""
        n = kind + "_" + key(kind, [round(float(x), 2) for x in numbers]); return asset(KIT + "/Forms/" + n) or shapes.keep(build(), KIT + "/Forms", n, uv)
    def box(self, name, size, at=(0, 0, 0), turn=0, mat="paint #D8D8D4", edge=.3, **k): return self.add(name, self._same("box", lambda: shapes.cube(size, edge), *size, edge), at, turn, mat=mat, **k)
    def cyl(self, name, r, h, at=(0, 0, 0), mat="paint #D8D8D4", edge=.3, turn=0, **k): return self.add(name, self._same("cyl", lambda: shapes.drum(r, h, edge), r, h, edge), at, turn, mat=mat, **k)
    def sign(self, name, file, size, at, turn=0, nits=150, thick=.4, **k):
        """An image on an upright panel; turn: where it faces (0 = +x, 90 = +y)."""
        return self.add(name, self._same("card", lambda: shapes.card(*size, thick), *size, thick, uv="own"), at, turn, mat=picture(file, nits), **k)
    def model(self, name, asset_name, at=(0, 0, 0), turn=0, scale=1, which=0, mat=None, age="", res="2k", folder=""):
        """A real object of the free library with the middle of its base at `at`. which: variant (see library.pieces). age: words of wear such as 'wet dirty'."""
        parts, c, _ = library.pieces(asset_name, res)[which]; rot = turn if isinstance(turn, unreal.Rotator) else R(yaw=turn); sc = V(scale, scale, scale) if isinstance(scale, (int, float)) else V(scale); off = unreal.MathLibrary.greater_greater_vector_rotator(V(-c[0] * sc.x, -c[1] * sc.y, -c[2] * sc.z), rot); out = []
        for i, m in enumerate(parts):
            a = self.add(name + (f" {i + 1}" if i else ""), m, V(at) + off, rot, sc, mat=mat, folder=folder); out.append(a); i and a.set_editor_property("tags", [f"part:{name}"])
            if age and not mat:
                for j in range(a.static_mesh_component.get_num_materials()): a.static_mesh_component.set_material(j, aged(a.static_mesh_component.get_material(j), age))
        return out
    def place(self, name, what, at=(0, 0, 0), turn=0, scale=1, mats=None, folder=""):
        """A downloaded thing (mesh, list of meshes, or 'folder/mesh name') with the middle of its base at `at`. mats: material phrase for all slots, or {slot number: phrase}."""
        if isinstance(what, str): f, n = what.rsplit("/", 1); what = [m for m in library.meshes_in("/Game/" + f) if m.get_name() == n]
        ms = what if isinstance(what, (list, tuple)) else [what]; bs = [m.get_bounding_box() for m in ms]
        if not ms: raise RuntimeError(f"{name}: no such mesh")
        c = [(min(getattr(b.min, k) for b in bs) + max(getattr(b.max, k) for b in bs)) / 2 for k in "xy"] + [min(b.min.z for b in bs)]
        rot = turn if isinstance(turn, unreal.Rotator) else R(yaw=turn); sc = V(scale, scale, scale) if isinstance(scale, (int, float)) else V(scale); off = unreal.MathLibrary.greater_greater_vector_rotator(V(-c[0] * sc.x, -c[1] * sc.y, -c[2] * sc.z), rot); out = []
        for i, m in enumerate(ms):
            a = self.add(name + (f" {i + 1}" if i else ""), m, V(at) + off, rot, sc, folder=folder); out.append(a); k = a.static_mesh_component
            for j in range(k.get_num_materials()):
                p = mats if isinstance(mats, str) else (mats or {}).get(j)
                if p: k.set_material(j, material(p))
        return out
    def soft(self, name, what, at, turn=0, scale=1, mats=None, soft=.55, dents=(), wave=24, crease=.14):
        """Upholstery out of a pack, made to look used: uneven filling, small creases, dents [(x, y, z, radius, depth)] in the model's own space counted from its middle; cloth then shows its weave at true size."""
        f, n = what.rsplit("/", 1); m = next(x for x in library.meshes_in("/Game/" + f) if x.get_name() == n); b = m.get_bounding_box(); c = ((b.min.x + b.max.x) / 2, (b.min.y + b.max.y) / 2); d = shapes.relax(m, soft, [(c[0] + x, c[1] + y, z, q, e) for x, y, z, q, e in dents], wave, 2, crease)
        k = shapes.keep(d, self.dir + "/Forms", "soft_" + safe(name)); k.set_editor_property("static_materials", m.static_materials); EAL.save_loaded_asset(k); return self.place(name, k, at, turn, scale, mats)
    def rug(self, name, size, at, mat="ms:Plush #B9B1A3 130 rough fabric", height=1.5, turn=0, edge="fabric #8F877A"):
        """A rug of real yarn (size x, y in cm), with backing and a bound edge. Its squares overlap, or their joints show like tiles. The pile shades itself: choose the yarn a good deal lighter than the rug should look."""
        T_ = 50; m = [asset(f"{KIT}/Forms/tufts{i}_{key(height, 4)}") or shapes.keep(shapes.tufts(T_ + 1.6, height=height, seed=i + 1), KIT + "/Forms", f"tufts{i}_{key(height, 4)}", "own", collide=False) for i in range(3)]; nx, ny = round(size[0] / T_), round(size[1] / T_); a = math.radians(turn)
        self.box(name, (nx * T_, ny * T_, .5), at, turn, mat, .1)
        for i in range(nx):
            for j in range(ny):
                x, y = (i - (nx - 1) / 2) * T_, (j - (ny - 1) / 2) * T_; self.add(f"{name} 털{i}.{j}", m[(i * 7 + j * 5) % 3], (at[0] + math.cos(a) * x - math.sin(a) * y, at[1] + math.sin(a) * x + math.cos(a) * y, at[2] + .4), turn + 90 * ((i * 3 + j) % 4), mat=mat, folder=name)
        X, Y = nx * T_ / 2, ny * T_ / 2; self.form(name + " 가장자리", shapes.pipe([(-X, -Y, .7), (X, -Y, .7), (X, Y, .7), (-X, Y, .7), (-X, -Y, .7)], .7, 10), at, turn, edge)
    def size(self, name): o, e = self.things[name].get_actor_bounds(False); return (o.x, o.y, o.z), (2 * e.x, 2 * e.y, 2 * e.z)
    # ---- light ----------------------------------------------------------------------------------------------------
    def post(self, **k):
        if not self.pp: self.pp = self.add("Post", unreal.PostProcessVolume); self.pp.set_editor_property("unbound", True)
        s = self.pp.settings
        for a, b in k.items(): s.set_editor_property("override_b_mega_lights" if a == "mega_lights" else "override_" + a, True); s.set_editor_property(a, b)
        self.pp.set_editor_property("settings", s)
    def expose(self, ev):
        """Fixed exposure like on a camera (EV100): sunny 14, overcast 12.5, bright room 8.5, evening room 5.5, neon street 1.7, moonlight .6."""
        self.ev = EV.get(ev, ev); self.post(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=-float(self.ev))
    def day(self, height=35, turn=60, lux=90000, clouds=False, haze=.0, sky=1.0):
        """Sun by its height above the horizon and compass turn, real sky with it."""
        s = self.add("Sun", unreal.DirectionalLight, (0, 0, 1000), R(-height, turn)).light_component
        put(s, intensity=lux * max(.02, math.sin(math.radians(max(height, 1)))) ** .35, atmosphere_sun_light=True, light_source_angle=.55, use_temperature=False)
        self.add("Atmosphere", unreal.SkyAtmosphere); k = self.add("Sky", unreal.SkyLight, (0, 0, 500)).light_component; put(k, real_time_capture=True, intensity=sky, lower_hemisphere_is_black=False)
        if haze: f = self.add("Haze", unreal.ExponentialHeightFog).component; put(f, fog_density=.02 * haze, volumetric_fog=True)
        if clouds: self.add("Clouds", unreal.VolumetricCloud)
    def sun_at(self, when, lat=37.57, lon=126.98, zone=9, north=0, **k):
        """day() with the sun where it really stands: when "2027-03-21 15:00" (local time), lat and lon of the place (Seoul), zone: hours from GMT, summer time included; north: the yaw of north in this level. Gives (height, compass) and prints sunrise and sunset."""
        n = ([int(x) for x in re.findall(r"\d+", when)] + [0] * 6)[:6]; q = unreal.SunPositionFunctionLibrary.get_sun_position(lat, lon, zone, False, *n); up, az = (q.corrected_elevation + 90) % 180 - 90, q.azimuth      # 5.9 gives the height half a turn too large
        self.day(up, az + 180 + north, **k); print(f"sun {up:.1f} degrees high, compass {az:.1f}, rises {'%d:%02d' % q.sunrise_time.to_tuple()[1:3]}, sets {'%d:%02d' % q.sunset_time.to_tuple()[1:3]}", "- below the horizon: take dome() and hdri()" if up < 0 else ""); return up, az
    def scan(self, name, file, at=(0, 0, 0), turn=0, scale=1.0, tilt=(0, 0), as_shot=True, sharp=1.0):
        """A place or a thing photographed from all sides (Gaussian splats, .ply or .spz, from Polycam, Luma, Scaniverse, Postshot): real hair, leaves and clutter that no model has. It brings its own light: lamps do not change it, it throws no shadow. tilt: (pitch, roll) when it lies askew. as_shot keeps the colours of its photographs through our film look. Unreal 5.9."""
        d = f"{KIT}/Scans/{safe(os.path.splitext(os.path.basename(file))[0])}_{key(os.path.getsize(os.path.expanduser(file)), os.path.getmtime(os.path.expanduser(file)))}"; g = asset(d) or library._import(os.path.expanduser(file), *d.rsplit("/", 1)); a = self.add(name, unreal.GaussianSplatActor, at, R(tilt[0], turn, tilt[1]), scale); c = a.gaussian_splat_component; put(c, asset=g, invert_tone_curve=as_shot, point_scale_factor=float(sharp)); return a
    def unlit(self, lamps=1.0):
        """Takes a finished set's own sun, sky, fog and picture settings out, so that ours count. lamps: share of the strength its lanterns and windows keep. Many sets keep the light in a level of its own that is laid into this one: thrown out by hand it is back the next time the level opens, so such a level is taken off our copy."""
        gone = []; W = sub(unreal.UnrealEditorSubsystem).get_editor_world(); inner = {}; asset_ = unreal.load_asset(self.path); again = EAL.get_metadata_tag(asset_, "unlit") == "1"      # done before: what shines in our own copy now is ours
        for a in unreal.GameplayStatics.get_all_actors_of_class(W, unreal.Actor): inner.setdefault(_level(a), []).append(a)
        for l in unreal.EditorLevelUtils.get_levels(W):
            n = l.get_outermost().get_name(); A = inner.get(n, [])
            if n == self.path or not any(isinstance(a, (unreal.DirectionalLight, unreal.SkyLight, unreal.PostProcessVolume)) for a in A): continue
            if all(isinstance(a, (unreal.Info, unreal.Brush, unreal.DirectionalLight, unreal.ReflectionCapture, unreal.LevelScriptActor)) or _heaven(a) for a in A): unreal.EditorLevelUtils.remove_level_from_world(l); gone.append(n)
            else: print(f"note: {n} holds light and things together; its light comes back when the level is opened anew, so call unlit() then once more")
        for a in unreal.GameplayStatics.get_all_actors_of_class(sub(unreal.UnrealEditorSubsystem).get_editor_world(), unreal.Actor):
            if again and _level(a) == self.path: continue
            if isinstance(a, (unreal.DirectionalLight, unreal.SkyLight, unreal.SkyAtmosphere, unreal.ExponentialHeightFog, unreal.PostProcessVolume, unreal.VolumetricCloud)) or _heaven(a): gone.append(a.get_actor_label()); a.destroy_actor() if hasattr(a, "destroy_actor") else self.eas.destroy_actor(a)
            elif lamps != 1 and isinstance(a, (unreal.PointLight, unreal.SpotLight, unreal.RectLight)): c = a.light_component; put(c, intensity=c.intensity * lamps)
        EAL.set_metadata_tag(asset_, "unlit", "1")
        self._know(); return gone
    def hdri(self, name, lux=None, turn=0, res="4k"):
        t = library.sky(name, res); a = self.add("Sky", unreal.SkyLight, (0, 0, 500)); put(a.light_component, source_type=unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP, cubemap=t, source_cubemap_angle=turn, intensity=lux or 1, lower_hemisphere_is_black=False); return a
    def dome(self, name, power=1, turn=0, tint="#FFFFFF", grey=0, res="4k"):
        """The photographed sky itself, visible behind everything (hdri() only lights). Height fog would paint it over, so fog ends before it. power: how bright it looks, not how much it lights."""
        t = library.sky(name, res); a = self.add("하늘돔", unreal.load_asset("/Engine/BasicShapes/Sphere"), (0, 0, 0), 0, 12000); c = a.static_mesh_component; c.set_material(0, materials.instance("Dome", f"dome_{safe(name)}_{key(res, power, turn, tint, grey)}", tex={"Sky": t}, num={"Power": power, "Turn": turn / 360, "Grey": grey}, col={"Tint": linear(tint)})); put(c, cast_shadow=False, affect_distance_field_lighting=False, visible_in_ray_tracing=False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        for f in self.eas.get_all_level_actors():
            if isinstance(f, unreal.ExponentialHeightFog): put(f.component, fog_cutoff_distance=300000.0)
        return a
    def backdrop(self, name, file, cam, to, horizon=.75, lens=35, power=1, tint="#FFFFFF", far=340000):
        """A painted or photographed picture of sky and far hills, standing 3.4 km behind everything a camera at `cam` looking to `to` sees. horizon: how far down the picture its horizon lies (0 top … 1 bottom). It gives light to nothing: match sun and sky to it."""
        t = library._import(file, KIT + "/Tex", "back_" + key(file, os.path.getsize(file))); yaw = math.atan2(to[1] - cam[1], to[0] - cam[0]); w = far * 36 / lens * 1.45; h = w * t.blueprint_get_size_y() / t.blueprint_get_size_x()
        a = self.add(name, self._same("back", lambda: shapes.card(round(w), round(h)), round(w), round(h), uv="own"), (cam[0] + math.cos(yaw) * far, cam[1] + math.sin(yaw) * far, cam[2] - h * (1 - horizon)), math.degrees(yaw) + 180, mat=materials.instance("Backdrop", "back_" + key(file, os.path.getsize(file), power, tint), {"Colour": t}, {"Power": power}, {"Tint": linear(tint)})); put(a.static_mesh_component, cast_shadow=False, affect_distance_field_lighting=False, visible_in_ray_tracing=False)
        for f in self.eas.get_all_level_actors():
            if isinstance(f, unreal.ExponentialHeightFog): put(f.component, fog_cutoff_distance=300000.0)
        return a
    def panel(self, name, size, at, turn, lumen=4000, kelvin=4000, reach=1500):
        """A soft rectangular light facing along `turn` (Rotator or yaw). reach: cm after which it is gone."""
        c = self.add(name, unreal.RectLight, at, turn).light_component; put(c, intensity_units=unreal.LightUnits.LUMENS, intensity=lumen, source_width=size[0], source_height=size[1], use_temperature=True, temperature=kelvin, attenuation_radius=float(reach)); return c
    def spot(self, name, at, to, lumen=900, kelvin=3000, cone=25, soft=2, reach=1200):
        d = V(to) - V(at); c = self.add(name, unreal.SpotLight, at, unreal.MathLibrary.make_rot_from_x(d)).light_component
        put(c, intensity_units=unreal.LightUnits.LUMENS, intensity=lumen, outer_cone_angle=cone, inner_cone_angle=cone * .55, source_radius=soft, use_temperature=True, temperature=kelvin, attenuation_radius=float(reach)); return c
    def bulb(self, name, at, lumen=800, kelvin=2700, r=3, reach=1200): c = self.add(name, unreal.PointLight, at).light_component; put(c, intensity_units=unreal.LightUnits.LUMENS, intensity=lumen, source_radius=r, use_temperature=True, temperature=kelvin, attenuation_radius=float(reach)); return c
    def look_good(self, quality=2):
        """Post settings of a clean, filmic picture: no crushed blacks, little bloom, good Lumen."""
        self.post(bloom_intensity=.25, vignette_intensity=.15, film_grain_intensity=0, scene_fringe_intensity=0, lumen_final_gather_quality=float(quality), lumen_scene_lighting_quality=float(quality), lumen_scene_detail=float(quality), lumen_reflection_quality=float(quality), lumen_max_reflection_bounces=3, motion_blur_amount=.4, ambient_occlusion_intensity=.4)
    # ---- camera ---------------------------------------------------------------------------------------------------
    def camera(self, name="cam", at=(500, 0, 140), to=(0, 0, 100), lens=28, f=8, focus=None):
        a = self.add(name, unreal.CineCameraActor, at, unreal.MathLibrary.find_look_at_rotation(V(at), V(to))); c = a.get_cine_camera_component()
        put(c, current_focal_length=float(lens), current_aperture=float(f)); fb = c.filmback; put(fb, sensor_width=36.0, sensor_height=20.25); c.set_editor_property("filmback", fb)
        fs = c.focus_settings; put(fs, focus_method=unreal.CameraFocusMethod.MANUAL, manual_focus_distance=float(focus or (V(to) - V(at)).length())); c.set_editor_property("focus_settings", fs); self.cams[name] = a; self.cam = a; return a
    def save(self): self.les.save_current_level(); EAL.save_directory(self.dir, only_if_is_dirty=True)

def whole(mesh):
    """A mesh with a clear part among its materials cannot use Nanite and is then drawn as its coarse stand-in (a car of a million faces with eleven thousand): this gives it back its true form."""
    q = mesh.get_editor_property("nanite_settings")
    if q.enabled and any(s.material_interface and s.material_interface.get_base_material() and s.material_interface.get_base_material().get_editor_property("blend_mode") not in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED) for s in mesh.static_materials): q.enabled = False; sub(unreal.StaticMeshEditorSubsystem).set_nanite_settings(mesh, q, True); EAL.save_loaded_asset(mesh)
    return mesh
def _heaven(a): return "Sky_Sphere" in a.get_name() or any(x in type(a).__name__ for x in ("AtmosphericFog", "HDRIBackdrop"))      # a pack's own ball of sky hides ours
def _level(a): return a.get_level().get_outermost().get_name()
def maps_in(folder):
    """The levels of a downloaded pack, biggest first: name -> path. A finished set is worth more than any room built by hand."""
    r = unreal.AssetRegistryHelpers.get_asset_registry(); f = folder if folder.startswith("/") else "/Game/" + folder; d = [str(x.package_name) for x in r.get_assets_by_path(f, recursive=True) if str(x.asset_class_path.asset_name) == "World"]
    size = lambda p: os.path.getsize(q) if os.path.exists(q := unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()) + p[6:] + ".umap") else 0
    out = {}; [out.setdefault(p.rsplit("/", 1)[1], p) for p in sorted(d, key=size, reverse=True)]; return out
def scout(world, n=24, eye=165, area=None, seed=1, size=(640, 360), folder=None, ev=None):
    """Looks for places to film in a finished set: the maker's own cameras first, then people's-eye views where there is open ground and something to see. Writes n small pictures and views.json, {file: (at, to)}. Look at them on one sheet, take the best two or three and go on by hand. tick() for the live session."""
    import random
    r = random.Random(seed); SL = unreal.SystemLibrary; W = sub(unreal.UnrealEditorSubsystem).get_editor_world(); views = []; folder = folder or OUT + "/scout_" + safe(world.name); os.makedirs(folder, exist_ok=True); [os.remove(os.path.join(folder, x)) for x in os.listdir(folder) if re.fullmatch(r"scout_\d+\.png|views\.json", x)]
    def ray(a, b):
        h = SL.line_trace_single(W, V(a), V(b), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True); return h.to_tuple() if h and h.to_tuple()[0] else None
    for a in world.eas.get_all_level_actors():
        if isinstance(a, unreal.CameraActor) and a.get_actor_label() != "훑기": p, f = a.get_actor_location(), a.get_actor_forward_vector(); views.append(((p.x, p.y, p.z), (p.x + f.x * 800, p.y + f.y * 800, p.z + f.z * 800)))
    views = views[:n // 2]
    near = []
    if not area:
        P = [a.get_actor_bounds(False) for a in world.eas.get_all_level_actors() if isinstance(a, unreal.StaticMeshActor)]; P = [(o, e) for o, e in P if 20 < max(e.x, e.y, e.z) < 4000]; near = P; X, Y = sorted(o.x for o, _ in P), sorted(o.y for o, _ in P); q = lambda L, k: L[min(len(L) - 1, int(len(L) * k))]; area = (q(X, .1), q(Y, .1), q(X, .9), q(Y, .9), max(o.z + e.z for o, e in P)) if P else (-3000, -3000, 3000, 3000, 3000)
    x0, y0, x1, y1, *top = area; top = top[0] + 200 if top else 5000; tries = 0
    while len(views) < n and tries < n * 60:
        tries += 1; x, y, hi = r.uniform(x0, x1), r.uniform(y0, y1), top
        if near and tries % 3: o, e = r.choice(near); x, y, hi = o.x + r.uniform(-1.5, 1.5) * e.x, o.y + r.uniform(-1.5, 1.5) * e.y, o.z + r.uniform(0, 400)      # beside something: also finds caves and rooms, which have a roof
        g = ray((x, y, hi), (x, y, hi - (60000 if hi == top else 1500)))
        if not g: continue
        p = g[4]; e = (x, y, p.z + eye); best = None      # the direction with the deepest view that still ends at something
        if ray((x, y, p.z + 20), (x, y, p.z + eye + 60)): continue
        for k in range(12):
            t = k * math.pi / 6 + r.uniform(0, .5); h = ray(e, (x + math.cos(t) * 9000, y + math.sin(t) * 9000, e[2])); d = math.dist(e, (h[4].x, h[4].y, h[4].z)) if h else 0
            if d > 700 and (not best or d > best[0]): best = (d, t)
        if best: t = best[1]; views.append((e, (x + math.cos(t) * 800, y + math.sin(t) * 800, e[2] + r.uniform(-60, 90))))
    cam = world.camera("훑기", lens=24, f=11); todo, out, now, was = list(enumerate(views)), {}, [None], world.cam
    def tick(dt):
        if now[0] is None:
            if not todo: world.remove("훑기"); json.dump(out, open(folder + "/views.json", "w")); return {"pictures": len(out), "folder": folder}
            i, (a, b) = todo.pop(0); cam.set_actor_location_and_rotation(V(a), unreal.MathLibrary.find_look_at_rotation(V(a), V(b)), False, False); out[f"scout_{i:02d}.png"] = (tuple(round(v) for v in a), tuple(round(v) for v in b)); now[0] = Shot(f"{folder}/scout_{i:02d}.png", cam, *size, settle=14)
        if now[0].tick(dt): now[0] = None
    return tick
class Shot:
    """A picture of the open level: give tick() to the live session."""
    def __init__(self, path, cam, width=1280, height=720, settle=45):
        self.p, self.cam, self.w, self.h, self.n, self.settle, self.t = path, cam, width, height, 0, settle, None
        if os.path.exists(path): os.remove(path)
        sub(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(cam.get_actor_location(), cam.get_actor_rotation())
    def tick(self, dt):
        self.n += 1
        if self.n < self.settle: return
        if not self.t:
            self.t = unreal.AutomationLibrary.take_high_res_screenshot(self.w, self.h, self.p, self.cam, force_game_view=True)
        if self.t.is_task_done() and os.path.exists(self.p): return self.p
        if self.n > self.settle + 4000: raise RuntimeError("no picture came")
class Shots:
    """Several cameras of the open level, one picture each: Shots({'/tmp/a.png': cam1, …}, 1280, 536).tick"""
    def __init__(self, pics, width=1280, height=720, settle=30): self.q, self.k, self.now, self.done = list(pics.items()), (width, height, settle), None, []
    def tick(self, dt):
        if not self.now:
            if not self.q: return self.done
            self.now = Shot(*self.q.pop(0), *self.k)
        r = self.now.tick(dt)
        if r: self.done.append(r); self.now = None
