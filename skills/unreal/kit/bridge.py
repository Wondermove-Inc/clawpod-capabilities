"""Between Unreal and Blender (skill 3d-render), and the picture taken after every layer of work (references/workflow.md)."""
import time
from .base import *
from .world import Shot
LSE = unreal.LevelSequenceEditorBlueprintLibrary
class Layer:
    """One picture of the same camera after each layer of work: tick = Layer(w, cam, "빛").tick -> Saved/out/layers/05_빛.png. Then scripts/layers.py lays before and after side by side. A layer done again under its name replaces its picture."""
    def __init__(self, world, cam, name, size=(1280, 720), folder=None):
        d = folder or OUT + "/layers"; os.makedirs(d, exist_ok=True); have = sorted(x for x in os.listdir(d) if re.match(r"\d\d_.*\.png$", x)); old = next((x for x in have if x[3:-4] == safe(name)), None)
        self.path = f"{d}/{old or '%02d_%s.png' % (len(have) + 1, safe(name))}"; world.save(); self.s = Shot(self.path, cam, *size)
    def tick(self, dt): return self.s.tick(dt)
def model_file(world, name, file, at=(0, 0, 0), turn=0, looks=None, scale=1.0):
    """A thing out of Blender (glb: s.export(thing, "x.glb")) with its own materials, its origin at `at`, true to size: model_file(w, "상품", "~/x.glb", (0, 0, 90), 30). The side that looked to the viewer in Blender (-y) looks along `turn`. looks: {name of a material: phrase}. Returns its parts."""
    f = os.path.expanduser(file); dest = f"{KIT}/Files/{safe(os.path.splitext(os.path.basename(f))[0])}_{key(os.path.getsize(f), os.path.getmtime(f))}"
    if not EAL.does_directory_exist(dest): AT.import_asset_tasks([put(unreal.AssetImportTask(), filename=f, destination_path=dest, automated=True, save=True, replace_existing=True)])
    from .materials import material
    from .world import whole
    out = []; q = R(yaw=turn - 90)
    for m in (unreal.load_asset(p) for p in EAL.list_assets(dest, recursive=True)):
        if not isinstance(m, unreal.StaticMesh): continue
        whole(m); a = world.add(name if not out else f"{name} {len(out)}", m, at, q, scale); out.append(a)
        for i, s in enumerate(m.static_materials):
            w = next((v for k, v in (looks or {}).items() if k in str(s.material_slot_name) or (s.material_interface and k in s.material_interface.get_name())), None)
            if w: a.static_mesh_component.set_material(i, material(w) if isinstance(w, str) else w)
    if not out: raise RuntimeError(f"nothing in {file} could be brought in")
    return out
class sky_picture:
    """The place as it is seen from a point, all round, as light for Blender: tick = sky_picture(w, (0, 0, 150), OUT + "/place.hdr", hide=parts).tick, there s.place_in("place.hdr", turn). hide: the thing itself. It is drawn at the level's own exposure."""
    def __init__(self, world, at, path, size=1024, hide=()):
        self.w, self.p, self.n = world, path, 0; rt = self.rt = unreal.new_object(unreal.TextureRenderTargetCube); rt.set_editor_property("hdr", True); rt.set_editor_property("size_x", size) if hasattr(rt, "size_x") else None
        try: rt.init_auto_format(size)
        except Exception: pass
        a = self.a = world.eas.spawn_actor_from_class(unreal.SceneCaptureCube, V(at)); c = self.c = a.get_component_by_class(unreal.SceneCaptureComponentCube); put(c, texture_target=rt, capture_every_frame=False, capture_on_movement=False, capture_source=unreal.SceneCaptureSource.SCS_FINAL_COLOR_HDR, always_persist_rendering_state=True)
        [c.hide_actor_components(x) for x in hide]
    def tick(self, dt):
        self.n += 1
        if self.n % 3 == 0 and self.n < 60: self.c.capture_scene()      # several times: light that bounces needs a while
        if self.n < 66: return
        t = unreal.AssetExportTask(); put(t, object=self.rt, filename=self.p, automated=True, prompt=False, replace_identical=True, exporter=unreal.RenderTargetCubeExporterHDR()); ok = unreal.Exporter.run_asset_export_task(t); self.a.destroy_actor(); return {"file": self.p, "ok": bool(ok) and os.path.exists(self.p)}
class camera_out:
    """The cameras of a film, picture by picture, for Blender: tick = camera_out(f, OUT + "/camera.json").tick, there s.camera_in("camera.json", at=…, turn=…)."""
    def __init__(self, film, path): self.f, self.p, self.k, self.wait, self.rows, self.n = film, path, 0, 0, [], round(film.t * film.fps); film.w.save(); LSE.open_level_sequence(film.seq)
    def tick(self, dt):
        f = self.f
        if self.k >= self.n: LSE.close_level_sequence(); json.dump({"fps": f.fps, "cuts": [round(s * f.fps) for s in f.starts], "ratio": self.ratio, "frames": self.rows}, open(self.p, "w")); return {"frames": self.n, "file": self.p}
        if not self.wait: LSE.set_current_time(self.k); LSE.force_update(); self.wait = 1; return
        c = f.order[max(i for i, s in enumerate(f.starts) if round(s * f.fps) <= self.k)]; m = c.get_cine_camera_component(); p, q = m.get_world_location(), m.get_world_rotation(); u = unreal.MathLibrary; w, up = u.get_forward_vector(q), u.get_up_vector(q); b = m.filmback; self.ratio = b.sensor_width * m.lens_settings.squeeze_factor / b.sensor_height
        self.rows.append([round(v, 5) for v in (p.x, p.y, p.z, w.x, w.y, w.z, up.x, up.y, up.z, m.current_focal_length * 36 / (b.sensor_width * m.lens_settings.squeeze_factor), m.focus_settings.manual_focus_distance, m.current_aperture)]); self.k += 1; self.wait = 0
def camera_in(film, path, at=(0, 0, 0), turn=0, name="블렌더 카메라"):
    """The camera of a Blender scene (there s.camera_out("camera.json")) films here, cut by cut: the middle of the Blender studio stands at `at`, its front looks along `turn`."""
    d = json.load(open(os.path.expanduser(path), encoding="utf-8")); F = d["frames"]; C = [*d["cuts"], len(F)]; q = math.radians(turn - 90); c, s = math.cos(q), math.sin(q); go = lambda x, y, z, o=(0, 0, 0): [o[0] + x * c - y * s, o[1] + x * s + y * c, o[2] + z]
    for i, (a, b) in enumerate(zip(C, C[1:])):
        row = lambda t, a=a, b=b: F[max(a, min(b - 1, a + round(t * d["fps"])))]; pos = lambda t, r=row: go(*r(t)[:3], at); cam = film.w.camera(f"{name} {i + 1}", lens=F[a][9], f=F[a][11]); t0 = film.t
        film.take(cam, (b - a) / d["fps"], pos, lambda t, r=row, p=pos: [m + n * 300 for m, n in zip(p(t), go(*r(t)[3:6]))], hand=0, focus=lambda t, r=row, p=pos: [m + n * max(5, r(t)[10]) for m, n in zip(p(t), go(*r(t)[3:6]))])
        for k_, n_ in ((12, "SensorHorizontalOffset"), (13, "SensorVerticalOffset")):      # the lens pushed aside, as Blender does it to keep upright lines upright
            if len(F[a]) > 13 and max(abs(r[k_]) for r in F[a:b]) > 1e-3:
                tr = film.bind(cam.get_cine_camera_component()).add_track(unreal.MovieSceneFloatTrack); tr.set_property_name_and_path(n_, "Filmback." + n_); s_ = tr.add_section(); f0 = round(t0 * film.fps); s_.set_range(f0, round(film.t * film.fps))
                for i_ in range(a, b): s_.get_all_channels()[0].add_key(unreal.FrameNumber(f0 + round((i_ - a) * film.fps / d["fps"])), float(F[i_][k_]), 0.0, unreal.MovieSceneTimeUnit.DISPLAY_RATE, unreal.MovieSceneKeyInterpolation.LINEAR)
        if max(r[9] for r in F[a:b]) - min(r[9] for r in F[a:b]) > .05:
            from .moves import lens
            lens(film, cam, t0, film.t, lambda t, r=row: r(t)[9])
    return film
