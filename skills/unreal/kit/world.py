"""World: one level with its light, things, cameras and pictures."""
from .base import *
from . import library, materials, shapes
from .materials import material, aged, picture
EV = {"sunny": 14, "overcast": 12.5, "shade": 11.5, "bright room": 8.5, "room": 7.5, "evening room": 5.5, "night street": 1.7, "night": .6}
class World:
    def __init__(self, name, fresh=True):
        self.name, self.dir = name, "/Game/" + safe(name); self.les, self.eas, self.ues = sub(unreal.LevelEditorSubsystem), sub(unreal.EditorActorSubsystem), sub(unreal.UnrealEditorSubsystem)
        path = f"{self.dir}/{safe(name)}"
        if EAL.does_asset_exist(path):          # an open or used level cannot be deleted; it is emptied instead
            self.les.load_level(path)
            if fresh: self.eas.destroy_actors([a for a in self.eas.get_all_level_actors() if not isinstance(a, (unreal.WorldSettings, unreal.Brush))])
        elif not self.les.new_level(path): raise RuntimeError("the level could not be made: " + path)
        if sub(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().split(".")[0] != path: raise RuntimeError("the editor shows another level than " + path)
        breathe(); self.path = path; self._know()
    @classmethod
    def on(cls, name, source):
        """A ready-made set (level of a pack) as the ground for an own scene: a copy, the pack stays as it is."""
        w = cls.__new__(cls); w.name, w.dir = name, "/Game/" + safe(name); w.les, w.eas, w.ues = sub(unreal.LevelEditorSubsystem), sub(unreal.EditorActorSubsystem), sub(unreal.UnrealEditorSubsystem); w.path = f"{w.dir}/{safe(name)}"
        if not EAL.does_asset_exist(w.path): EAL.duplicate_asset(source, w.path); EAL.save_asset(w.path, False)
        w.les.load_level(w.path); breathe(); w._know(); return w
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
            a = self.add(name + (f" {i + 1}" if i else ""), m, V(at) + off, rot, sc, mat=mat, folder=folder); out.append(a)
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
        for a, b in k.items(): s.set_editor_property("override_" + a, True); s.set_editor_property(a, b)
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
    def hdri(self, name, lux=None, turn=0, res="4k"):
        t = library.sky(name, res); a = self.add("Sky", unreal.SkyLight, (0, 0, 500)); put(a.light_component, source_type=unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP, cubemap=t, source_cubemap_angle=turn, intensity=lux or 1, lower_hemisphere_is_black=False); return a
    def dome(self, name, power=1, turn=0, tint="#FFFFFF", grey=0, res="4k"):
        """The photographed sky itself, visible behind everything (hdri() only lights). Height fog would paint it over, so fog ends before it. power: how bright it looks, not how much it lights."""
        t = library.sky(name, res); a = self.add("하늘돔", unreal.load_asset("/Engine/BasicShapes/Sphere"), (0, 0, 0), 0, 12000); c = a.static_mesh_component; c.set_material(0, materials.instance("Dome", f"dome_{safe(name)}_{key(res, power, turn, tint, grey)}", tex={"Sky": t}, num={"Power": power, "Turn": turn / 360, "Grey": grey}, col={"Tint": linear(tint)})); put(c, cast_shadow=False, affect_distance_field_lighting=False, visible_in_ray_tracing=False); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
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
