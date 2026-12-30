"""Things people operate: walk through a place, look round, change finishes and light with keys, read hints on screen. Made as Blueprints written in the engine's own text form; no compiler needed."""
from .base import *
from .materials import material
DIR = KIT + "/Play"
BT = unreal.BlueprintToolset
def _dsl(): return unreal.BlueprintDslToolset.get_default_object()
def blueprint(name, parent, variables=(), code="", defaults=None):
    """variables: [(name, type as the editor words it)], open for each placed actor. code: Graph DSL events."""
    path = f"{DIR}/{name}"; f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", parent); b = asset(path)
    if b: return b
    b = make(path, unreal.Blueprint, f)
    for v, t in variables: BT.add_variable(b, v, t); unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(b, v, True)
    if code:
        r = _dsl().call_method("Write", (b.get_path_name(), code, "EventGraph")); e = str(r.export_text())
        if "rror" in e: raise RuntimeError(f"{name}: {e[:1500]}")
    BT.compile_blueprint(b)
    for k, v in (defaults or {}).items(): unreal.get_default_object(b.generated_class()).set_editor_property(k, v)
    BT.compile_blueprint(b); EAL.save_loaded_asset(b); got = unreal.get_default_object(b.generated_class())
    for k, v in (defaults or {}).items():
        if str(got.get_editor_property(k)) != str(v) and not isinstance(v, (list, tuple)): raise RuntimeError(f"{name}.{k} did not keep its value")
    return b
def K(name): k = unreal.Key(); k.import_text(name); return k
WALK = """
(event `self.ReceiveBeginPlay`
  (bind pc (`GameplayStatics.GetPlayerController` 0))
  (`WidgetBlueprintLibrary.SetInputMode_GameOnly` pc)
  (set `PlayerController.bShowMouseCursor` pc false))
(event `self.ReceiveTick` (params (DeltaSeconds))
  (bind pc (`GameplayStatics.GetPlayerController` 0))
  (bind (dx dy) (`PlayerController.GetInputMouseDelta` pc))
  (`self.AddControllerYawInput` (* dx 1.1))
  (`self.AddControllerPitchInput` (* dy -1.1))
  (bind rot (`self.GetControlRotation`))
  (bind flat (`KismetMathLibrary.MakeRotator` 0.0 0.0 (.yaw rot)))
  (bind ahead (- (select `bool` (or (`PlayerController.IsInputKeyDown` pc "W") (`PlayerController.IsInputKeyDown` pc "Up")) :`true` 1.0 :`false` 0.0) (select `bool` (or (`PlayerController.IsInputKeyDown` pc "S") (`PlayerController.IsInputKeyDown` pc "Down")) :`true` 1.0 :`false` 0.0)))
  (bind aside (- (select `bool` (or (`PlayerController.IsInputKeyDown` pc "D") (`PlayerController.IsInputKeyDown` pc "Right")) :`true` 1.0 :`false` 0.0) (select `bool` (or (`PlayerController.IsInputKeyDown` pc "A") (`PlayerController.IsInputKeyDown` pc "Left")) :`true` 1.0 :`false` 0.0)))
  (`self.AddMovementInput` (`KismetMathLibrary.GetForwardVector` flat) ahead)
  (`self.AddMovementInput` (`KismetMathLibrary.GetRightVector` flat) aside))
"""
CHOICE = """
(event `Next`
  (if (> (`KismetArrayLibrary.Array_Length` (`self.Looks`)) 0)
    (set `self.At` (mod (+ (`self.At`) 1) (`KismetArrayLibrary.Array_Length` (`self.Looks`))))
    (for part (`self.Parts`)
      (`PrimitiveComponent.SetMaterial` (`Actor.GetComponentByClass` part "/Script/Engine.StaticMeshComponent") (`self.Slot`) (`KismetArrayLibrary.Array_Get` (`self.Looks`) (`self.At`))))))
(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (`PlayerController.WasInputKeyJustPressed` (`GameplayStatics.GetPlayerController` 0) (`self.Press`))
    (`self.Next`)))
"""
MOOD = """
(event `Next`
  (set `self.Second` (not (`self.Second`)))
  (for a (`self.OnlyFirst`) (`Actor.SetActorHiddenInGame` a (`self.Second`)))
  (for b (`self.OnlySecond`) (`Actor.SetActorHiddenInGame` b (not (`self.Second`))))
  (for c (`self.ExposureFirst`) (set `PostProcessVolume.BlendWeight` c (select `bool` (`self.Second`) :`true` 0.0 :`false` 1.0)))
  (for d (`self.ExposureSecond`) (set `PostProcessVolume.BlendWeight` d (select `bool` (`self.Second`) :`true` 1.0 :`false` 0.0))))
(event `self.ReceiveTick` (params (DeltaSeconds))
  (if (`PlayerController.WasInputKeyJustPressed` (`GameplayStatics.GetPlayerController` 0) (`self.Press`))
    (`self.Next`)))
"""

MODE = """
(event `self.K2_PostLogin` (params (NewPlayer))
  (`PlayerController.ClientSetHUD` NewPlayer (`self.HUDClass`)))
"""
HUD = """
(event `self.ReceiveDrawHUD` (params (SizeX) (SizeY))
  (bind n (`KismetMathLibrary.Conv_IntToDouble` (`KismetArrayLibrary.Array_Length` (`self.Lines`))))
  (bind high (`KismetMathLibrary.Conv_IntToDouble` SizeY))
  (bind step (/ high 27.0))
  (bind top (- (- high (* n step)) (* step 1.2)))
  (bind left (/ (`KismetMathLibrary.Conv_IntToDouble` SizeX) 40.0))
  (`self.DrawRect` (struct :`R` 0.0 :`G` 0.0 :`B` 0.0 :`A` 0.45) (- left step) (- top (* step 0.5)) (* step 11.5) (+ (* n step) step))
  (for (line i) (`self.Lines`)
    (`self.DrawText` line (struct :`R` 1.0 :`G` 1.0 :`B` 1.0 :`A` 1.0) left (+ top (* (`KismetMathLibrary.Conv_IntToDouble` i) step)) "/Engine/EngineFonts/Roboto.Roboto" (/ high 1100.0) false)))
"""
PARTS = dict(BP_Walker=(unreal.Character, (), WALK),
    BP_Choice=(unreal.Actor, (("Parts", "Array of Actor Object Reference"), ("Looks", "Array of MaterialInterface Object Reference"), ("Slot", "Integer"), ("At", "Integer"), ("Press", "Key Structure"), ("Label", "String")), CHOICE),
    BP_Mood=(unreal.Actor, (("OnlyFirst", "Array of Actor Object Reference"), ("OnlySecond", "Array of Actor Object Reference"), ("ExposureFirst", "Array of PostProcessVolume Object Reference"), ("ExposureSecond", "Array of PostProcessVolume Object Reference"), ("Second", "Boolean"), ("Press", "Key Structure"), ("Label", "String")), MOOD))
class Play:
    """p = Play(world, start, turn); p.choice('1', '소파 색', ['소파'], 1, ['fabric #…', …]); p.done()"""
    def __init__(self, w, start=(0, 0, 0), turn=0, speed=170, height=160):
        self.w, self.lines, self.n = w, ["WASD / arrows: walk     mouse: look"], 0; self.b = {k: blueprint(k, *v) for k, v in PARTS.items()}; w.add("출발", unreal.PlayerStart, (start[0], start[1], start[2] + 92), turn); self.speed, self.eye = speed, height
    def choice(self, key_, label, parts, slot, looks):
        """Pressing key_ gives the named things the next of the looks (material phrases or materials) on one material slot."""
        self.n += 1; a = self.w.add(f"고르기 {label}", self.b["BP_Choice"].generated_class(), (0, 0, -500 - self.n)); put(a, Parts=[self.w.things[p] for p in parts], Looks=[material(x) for x in looks], Slot=slot, At=0, Press=K(key_), Label=label); self.lines.append(f"{key_}: {label}"); return a
    def mood(self, key_, label, first, second, post_first=(), post_second=()):
        """Two states of the light: names of actors seen only in the first and only in the second."""
        a = self.w.add(f"분위기 {label}", self.b["BP_Mood"].generated_class(), (0, 0, -600)); g = lambda n: [self.w.things[x] for x in n]; put(a, OnlyFirst=g(first), OnlySecond=g(second), ExposureFirst=g(post_first), ExposureSecond=g(post_second), Press=K(key_), Label=label)
        for x in g(second): x.set_actor_hidden_in_game(True)
        self.lines.append(f"{key_}: {label}"); return a
    def solid(self):
        """Everything that stands on the floor stops the walker: things without collision get one that follows their form."""
        n = 0
        for a in self.w.eas.get_all_level_actors():
            for c in a.get_components_by_class(unreal.StaticMeshComponent):
                m = c.static_mesh
                if not m or c.get_collision_profile_name() == "NoCollision": continue
                b = m.get_editor_property("body_setup")
                if b and unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).get_simple_collision_count(m) + unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).get_convex_collision_count(m) == 0 and b.get_editor_property("collision_trace_flag") != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE: b.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); EAL.save_loaded_asset(m); n += 1
        return n
    def smooth(self, scale=66):
        """Settings for moving about: the film settings are several times too heavy. scale: internal picture size in percent, brought up again by TSR."""
        s = {"r.ScreenPercentage": scale, "r.AntiAliasingMethod": 4, "r.Lumen.ScreenProbeGather.DownsampleFactor": 32, "r.Lumen.Reflections.DownsampleFactor": 2, "r.Lumen.TraceMeshSDFs": 0, "r.Shadow.Virtual.SMRT.RayCountLocal": 4, "r.Shadow.Virtual.SMRT.RayCountDirectional": 6, "r.MotionBlurQuality": 0, "r.VSync": 0}
        for k, v in s.items(): unreal.SystemLibrary.execute_console_command(self.w.ues.get_editor_world(), f"{k} {v}")
        q = {"lumen_final_gather_quality": 1.0, "lumen_scene_lighting_quality": 1.0, "lumen_scene_detail": 1.0, "lumen_reflection_quality": 1.0, "lumen_max_reflection_bounces": 1}
        for a in self.w.eas.get_all_level_actors():
            if isinstance(a, unreal.PostProcessVolume):
                p = a.settings
                for k, v in q.items():
                    if p.get_editor_property("override_" + k): p.set_editor_property(k, v)
                a.set_editor_property("settings", p)
        return s
    def done(self, hints=None):
        name = safe(self.w.name); hud = blueprint(f"BP_Hud_{key(name, hints or self.lines)}", unreal.HUD, (("Lines", "Array of String"),), HUD, {"Lines": hints or self.lines}); d = unreal.get_default_object(self.b["BP_Walker"].generated_class()); m = d.get_editor_property("character_movement"); put(m, max_walk_speed=float(self.speed), max_acceleration=700.0, braking_deceleration_walking=700.0); d.modify(); d.set_editor_property("base_eye_height", float(self.eye - 88)); BT.compile_blueprint(self.b["BP_Walker"]); EAL.save_loaded_asset(self.b["BP_Walker"]); print("pace", unreal.get_default_object(self.b["BP_Walker"].generated_class()).get_editor_property("character_movement").get_editor_property("max_walk_speed"))
        g = blueprint(f"BP_Mode_{key(name, hints or self.lines)}", unreal.GameModeBase, (), MODE, {"default_pawn_class": self.b["BP_Walker"].generated_class(), "hud_class": hud.generated_class()}); ws = self.w.ues.get_editor_world().get_world_settings(); ws.set_editor_property("default_game_mode", g.generated_class()); self.w.save(); return g
class Try:
    """Plays the open level by itself: keys = [(second, 'W', held seconds)], pictures at the given seconds; tick() for the live session."""
    def __init__(self, folder, keys=(), shots=(1, 3), size=(1280, 720), seconds=6): self.d, self.k, self.s, self.size, self.len = folder, list(keys), list(shots), size, seconds; os.makedirs(folder, exist_ok=True); e = unreal.get_default_object(unreal.LevelEditorPlaySettings); [e.set_editor_property(k, v) for k, v in (("new_window_width", size[0]), ("new_window_height", size[1])) if k in dir(e)]; sub(unreal.LevelEditorSubsystem).editor_request_begin_play(); self.t = None; self.fps = []; self.n = 0
    def tick(self, dt):
        w = sub(unreal.UnrealEditorSubsystem).get_game_world()
        if not w: self.n += 1; return "the level did not start" if self.n > 900 else None
        if self.t is None: self.t = 0.0
        self.t += dt; self.fps.append(dt); 
        for x in [x for x in self.k if x[0] <= self.t]: self.k.remove(x); press(w, x[1], x[2] if len(x) > 2 else 0)
        for x in [x for x in self.s if x <= self.t]: self.s.remove(x); self.shoot(w, f"{self.d}/{x}.png")
        if self.t > self.len and not self.s: p = unreal.GameplayStatics.get_player_pawn(w, 0); at = p and [round(v) for v in p.get_actor_location().to_tuple()]; sub(unreal.LevelEditorSubsystem).editor_request_end_play(); f = sorted(self.fps[10:]); return {"at": at, "fps middle": round(1 / f[len(f) // 2]), "fps slow 5%": round(1 / f[int(len(f) * .95)])}
    def shoot(self, w, path):
        r = unreal.SceneCaptureToolset.get_default_object().call_method("CaptureGameViewport", (w, self.size[0])); t = r.export_text(); m = re.search(r'"?([A-Za-z0-9+/]{400,}={0,2})"?', t)
        if not m: raise RuntimeError("no picture data: " + t[:700])
        import base64
        with open(path, "wb") as f: f.write(base64.b64decode(m[1]))
def press(world, name, held=0):
    """A key goes down and up again, as if a person had pressed it; needs no window."""
    e = unreal.InputToolsetEntry(); put(e, key=K(name), value=V(1, 0, 0)); q = unreal.InputToolsetApplyInputRequest(); put(q, entries=[e], duration_seconds=float(held), world=world); return unreal.InputToolset.get_default_object().apply_input(q)
