"""Finished pictures and films: a level sequence with real cameras, drawn by Movie Render Queue inside the open editor."""
import sys, time
from .base import *
LSE = unreal.LevelSequenceEditorBlueprintLibrary
class Film:
    """Shots one after the other: film.shot(camera, seconds, path=[(t, at, to), …]) or film.take(…) for a hand-held one; then Render(film, folder)."""
    def __init__(self, world, name="film", fps=30):
        self.w, self.name, self.fps, self.t, self.starts = world, name, fps, 0, []; path = f"{world.dir}/{safe(name)}" + ("_film" if safe(name) == safe(world.name) else "")      # the level itself has that name already
        self.seq = make(path, unreal.LevelSequence, unreal.LevelSequenceFactoryNew()); self.seq.set_display_rate(unreal.FrameRate(fps, 1)); self.seq.set_tick_resolution(unreal.FrameRate(fps * 800, 1)); self.cuts = self.seq.add_track(unreal.MovieSceneCameraCutTrack); self.bound = {}
    def bind(self, actor):
        """An actor or one of its components."""
        k = actor.get_path_name()
        if k not in self.bound: self.bound[k] = self.seq.add_possessable(actor)
        return self.bound[k]
    def shot(self, cam, seconds, path=None):
        """path: [(second, at, to), …] with eased travel between them; without it the camera stands still. Shots last whole frames: a cut inside a frame would show both at once."""
        seconds = max(1, round(seconds * self.fps)) / self.fps; self.starts.append(self.t); self.order = [*getattr(self, "order", []), cam]; f0 = round(self.t * self.fps); f1 = f0 + max(1, round(seconds * self.fps)); b = self.bind(cam); s = self.cuts.add_section(); s.set_range(f0, f1); s.set_camera_binding_id(self.seq.get_binding_id(b))
        if path: 
            tr = b.find_tracks_by_exact_type(unreal.MovieScene3DTransformTrack); tr = tr[0] if tr else b.add_track(unreal.MovieScene3DTransformTrack); sec = tr.add_section(); sec.set_range(f0, f1); ch = sec.get_all_channels(); last = None
            for sec_, at, to in path:
                q = unreal.MathLibrary.find_look_at_rotation(V(at), V(to)); yaw = q.yaw
                if last is not None: yaw += 360 * round((last - yaw) / 360)
                last = yaw
                for c, v in zip(ch[:6], (*at, q.roll, q.pitch, yaw)): c.add_key(unreal.FrameNumber(f0 + round(sec_ * self.fps)), float(v), 0.0, unreal.MovieSceneTimeUnit.DISPLAY_RATE, unreal.MovieSceneKeyInterpolation.AUTO)
        self.t += seconds; self.seq.set_playback_end(round(self.t * self.fps)); return self
    def take(self, cam, seconds, at, to, hand=0.0, focus=None, roll=0, seed=0):
        """A shot with a moving camera: at(t), to(t) and focus(t) give points in the world for second t of the shot (or fixed points). hand: the operator's hand, .5 calm … 3 running. Starts where the last shot ended; returns (first, last second) of the film."""
        from .drive import Keys
        import random
        self.keys = getattr(self, "keys", None) or Keys(self); r = random.Random(seed + len(self.bound)); n = [(r.uniform(.8, 4.2), r.uniform(0, 6)) for _ in range(18)]; w = lambda t, i: sum(math.sin(t * a * 2.1 + b) for a, b in n[i * 3:i * 3 + 3]) / 3; f = lambda g, t: list(g(t)) if callable(g) else list(g)
        t0 = self.t; self.shot(cam, seconds); F = self.fps; f0, f1 = round(t0 * F), round(self.t * F); ch = self.keys.channels(cam); dist = []
        for k in [f0 - .5, *range(f0, f1), f1 - .52]:
            t = k / F - t0; A = [v + w(k / F, i) * hand for i, v in enumerate(f(at, t))]; B = f(to, t); q = unreal.MathLibrary.find_look_at_rotation(V(A), V(B)); q = R(q.pitch + w(k / F, 3) * hand * .16, q.yaw + w(k / F, 4) * hand * .16, (roll(t) if callable(roll) else roll) + w(k / F, 5) * hand * .1); self.keys.write(ch, max(0, k), A, q, cam.get_actor_label() + str(f0), k == f1 - .52); dist.append((k, math.dist(A, f(focus, t) if focus else B)))
        c = cam.get_cine_camera_component(); fs = c.focus_settings; put(fs, focus_method=unreal.CameraFocusMethod.MANUAL, manual_focus_distance=dist[len(dist) // 2][1]); c.set_editor_property("focus_settings", fs)
        b = self.bind(c); tr = b.add_track(unreal.MovieSceneFloatTrack); tr.set_property_name_and_path("ManualFocusDistance", "FocusSettings.ManualFocusDistance"); s = tr.add_section(); s.set_range(f0, f1); [s.get_all_channels()[0].add_key(unreal.FrameNumber(int(k)), float(d), 0.0, unreal.MovieSceneTimeUnit.DISPLAY_RATE, unreal.MovieSceneKeyInterpolation.LINEAR) for k, d in dist[1:-1:3]]
        return t0, self.t
    def flicker(self, light, amount=.3, speed=9, seed=1, level=None):
        """Fire light that lives: call it once all shots are in. level(second) -> share of its strength, e.g. less where the lamp itself is seen close by and would burn out."""
        c = light.light_component if hasattr(light, "light_component") else light; b = self.bind(c); tr = b.add_track(unreal.MovieSceneFloatTrack); tr.set_property_name_and_path("Intensity", "Intensity"); n = round(self.t * self.fps); s = tr.add_section(); s.set_range(0, n); base = c.intensity; h = s.get_all_channels()[0]
        for f in range(0, n, 1 if level else 2): t = f / self.fps * speed; h.add_key(unreal.FrameNumber(f), base * (level(f / self.fps) if level else 1) * (1 + amount * (math.sin(t + seed) * .4 + math.sin(t * 2.3 + seed * 3) * .35 + math.sin(t * 4.1 + seed * 7) * .25)), 0.0, unreal.MovieSceneTimeUnit.DISPLAY_RATE, unreal.MovieSceneKeyInterpolation.LINEAR)
    def burst(self, effect, at, until=None):
        """Lets a Niagara actor (explosion, dust) go off at second `at` of the film."""
        c = effect.get_component_by_class(unreal.NiagaraComponent); c.set_auto_activate(False); b = self.bind(c); s = b.add_track(unreal.MovieSceneNiagaraSystemTrack).add_section(); s.set_range(round(at * self.fps), round((until or self.t) * self.fps))
    def show(self, actor, t0, t1):
        """Only there between two seconds of the film."""
        actor.set_actor_hidden_in_game(t0 > 0)      # else it is there for the first moment of a render, before the film takes hold
        b = self.bind(actor); tr = b.add_track(unreal.MovieSceneVisibilityTrack); s = tr.add_section(); s.set_range(0, max(1, round(self.t * self.fps))); h = s.get_all_channels()[0]; n = lambda t: max(0, round(t * self.fps) - .5); [h.add_key(unreal.FrameNumber(int(n(t))), v, n(t) % 1) for t, v in ((0, t0 <= 0), (t0, True), (t1, False))]
HOW = {"lumen": {}, "hit": {"r.Lumen.Reflections.MaxBounces": 3}, "mega": {"r.MegaLights.NumSamplesPerPixel": 16, "r.MegaLights.DownsampleMode": 0}, "best": {"r.MegaLights.NumSamplesPerPixel": 16, "r.MegaLights.DownsampleMode": 0, "r.Lumen.Reflections.MaxBounces": 3}, "path": {"r.PathTracing.VisibleLights": 2}}
class Render:
    """tick() for the live session; result = files written."""
    def __init__(self, film, folder, size=(1920, 1080), samples=(1, 16), warm=48, path_traced=False, spp=None, start=None, end=None, name="{frame_number}", step=1, how=None, extra=None):
        how = how or ("path" if path_traced else "lumen"); path_traced = how == "path"; film.w.post(mega_lights=how in ("mega", "best"), lumen_ray_lighting_mode=unreal.LumenRayLightingModeOverride.HIT_LIGHTING_FOR_REFLECTIONS if how in ("best", "hit") else unreal.LumenRayLightingModeOverride.DEFAULT)
        if "하늘돔" in film.w.things: put(film.w.things["하늘돔"].static_mesh_component, visible_in_ray_tracing=path_traced, affect_dynamic_indirect_lighting=not path_traced)      # the path tracer sees only what rays see; the dome shows but must not light twice
        self.t0, self.done, self.folder = time.time(), None, folder; os.makedirs(folder, exist_ok=True); [self._frame(c, size) for c in film.w.cams.values() if unreal.SystemLibrary.is_valid(c)]; film.w.save(); EAL.save_loaded_asset(film.seq)
        self.bare = [(c, c.source_texture) for a in film.w.eas.get_all_level_actors() if isinstance(a, unreal.RectLight) for c in [a.light_component] if c.source_texture] if path_traced and sys.platform == "darwin" else []; [put(c, source_texture=None) for c, _ in self.bare]      # on a Mac 5.9's path tracer shows the picture of a lamp as coloured noise
        q = sub(unreal.MoviePipelineQueueSubsystem); queue = q.get_queue(); [queue.delete_job(j) for j in list(queue.get_jobs())]; j = queue.allocate_new_job(unreal.MoviePipelineExecutorJob)
        j.sequence, j.map = unreal.SoftObjectPath(film.seq.get_path_name()), unreal.SoftObjectPath(film.w.path + "." + safe(film.w.name)); c = j.get_configuration(); add = lambda cls: c.find_or_add_setting_by_class(cls)
        o = put(add(unreal.MoviePipelineOutputSetting), output_directory=unreal.DirectoryPath(folder), file_name_format=name, output_resolution=unreal.IntPoint(*size), override_existing_output=True, zero_pad_frame_numbers=5, output_frame_step=step)
        if start is not None: put(o, use_custom_playback_range=True, custom_start_frame=start, custom_end_frame=end)
        add(unreal.MoviePipelineImageSequenceOutput_PNG); add(unreal.MoviePipelineDeferredPass_PathTracer if path_traced else unreal.MoviePipelineDeferredPassBase)
        put(add(unreal.MoviePipelineAntiAliasingSetting), spatial_sample_count=spp or samples[0], temporal_sample_count=samples[1], override_anti_aliasing=True, anti_aliasing_method=unreal.AntiAliasingMethod.AAM_NONE if samples[0] * samples[1] >= 8 or path_traced else unreal.AntiAliasingMethod.AAM_TSR, render_warm_up_count=warm, engine_warm_up_count=warm, use_camera_cut_for_warm_up=False)
        cv = add(unreal.MoviePipelineConsoleVariableSetting)
        for k, v in {"r.Lumen.ScreenProbeGather.DownsampleFactor": 8, "r.ScreenPercentage": 100, "r.DepthOfFieldQuality": 4, "r.BloomQuality": 5, "r.VolumetricFog.GridPixelSize": 4, "r.LightFunctionAtlas.SlotResolution": 512, "r.Shadow.Virtual.SMRT.SamplesPerRayDirectional": 8, "r.Shadow.Virtual.SMRT.RayCountDirectional": 16, "r.Shadow.Virtual.SMRT.RayCountLocal": 16, "r.RayTracing.Nanite.Mode": 1 if path_traced else 0, **HOW[how], **(extra or {})}.items(): cv.add_or_update_console_variable(k, float(v))
        self.ex = unreal.MoviePipelinePIEExecutor(q); self.ex.on_executor_finished_delegate.add_callable_unique(self._end); self.err = []; self.ex.on_executor_errored_delegate.add_callable_unique(self._bad); q.render_queue_with_executor_instance(self.ex)
    @staticmethod
    def _frame(cam, size): c = cam.get_cine_camera_component(); fb = c.filmback; put(fb, sensor_width=36.0 / max(1.0, c.lens_settings.squeeze_factor), sensor_height=36.0 * size[1] / size[0]); c.set_editor_property("filmback", fb)
    def _end(self, ex, ok): self.done = ok; [put(c, source_texture=t) for c, t in self.bare]
    def _bad(self, ex, pipe, fatal, text): self.err.append(str(text))
    def tick(self, dt):
        if self.done is None: return
        f = sorted(set(os.listdir(self.folder))); return {"ok": self.done, "files": f[:3] + (["…"] if len(f) > 3 else []), "count": len(f), "seconds": round(time.time() - self.t0, 1), "errors": self.err}
