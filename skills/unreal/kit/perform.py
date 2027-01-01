"""People who act: they walk at the speed their feet go, take things that the hand really closes round, drink, put them down, and look first with the eyes, then the head, then the shoulders. One Actor() gets a list of things to do; bake() writes one motion for the body and one for the face, play() puts them on the film.
The body comes from motions of real people (borrow() puts any pack on any body); what this adds is that hands, feet and eyes meet the world."""
import random
from .base import *
from .drive import Keys
from .people import borrow, face, human_moves
X_, WORLD, LOCAL = unreal.AnimPoseExtensions, unreal.AnimPoseSpaces.WORLD, unreal.AnimPoseSpaces.LOCAL
FPS = 30
GAITS = {"calm": ("A_WalkFwd_StartToLoop_L", "A_WalkFwd_Loop_L", "A_WalkFwd_End_L"), "short": ("A_WalkFwd_StartToLoop_R", "A_WalkFwd_Loop_R", "A_WalkFwd_End_R")}      # begin, step, halt of one actor, made to follow each other (Fab: "Free Animation Pack - Fantasy Professions & Locomotion")
_F = ("index", "middle", "ring", "pinky")
ARM = lambda s: [f"clavicle_{s}", f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}"]
HAND = lambda s: [f"{f}_{j}_{s}" for f in _F for j in ("metacarpal", "01", "02", "03")] + [f"thumb_0{j}_{s}" for j in (1, 2, 3)]
LEG = lambda s: [f"thigh_{s}", f"calf_{s}", f"foot_{s}", f"ball_{s}"]
SPINE = ["pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head"]
BONES = SPINE + [b for s in "lr" for b in ARM(s) + HAND(s) + LEG(s)]
# ---- small mathematics: quaternions (x, y, z, w) and points as plain tuples, a hundred times quicker here than the engine's own -----------
def qm(a, b): return (a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2])
def qi(a): return (-a[0], -a[1], -a[2], a[3])
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def add(a, b, k=1.0): return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)
def sub_(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def size(a): return math.sqrt(dot(a, a))
def unit(a): n = size(a) or 1.0; return (a[0] / n, a[1] / n, a[2] / n)
def lerp(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))
def qr(q, v): t = cross(q[:3], v); t = (2 * t[0], 2 * t[1], 2 * t[2]); u = cross(q[:3], t); return (v[0] + q[3] * t[0] + u[0], v[1] + q[3] * t[1] + u[1], v[2] + q[3] * t[2] + u[2])
def qn(q): n = math.sqrt(sum(x * x for x in q)) or 1.0; return tuple(x / n for x in q)
def about(axis, deg): s = math.sin(math.radians(deg) / 2); a = unit(axis); return (a[0] * s, a[1] * s, a[2] * s, math.cos(math.radians(deg) / 2))
def slerp(a, b, k):
    d = sum(x * y for x, y in zip(a, b)); b = b if d >= 0 else tuple(-x for x in b); d = min(1.0, abs(d))
    if d > .9995: return qn(tuple(x + (y - x) * k for x, y in zip(a, b)))
    w = math.acos(d); s = math.sin(w); p, q = math.sin((1 - k) * w) / s, math.sin(k * w) / s; return tuple(x * p + y * q for x, y in zip(a, b))
def turn_to(a, b):
    """Shortest turn from direction a to b."""
    a, b = unit(a), unit(b); c = cross(a, b); d = dot(a, b)
    return (0, 0, 1, 0) if d < -.99999 else qn((c[0], c[1], c[2], 1 + d))
def frame(f, n, f2, n2):
    """The turn that carries the pair (along, across) onto (f2, n2)."""
    q = turn_to(f, f2); m = qr(q, n); f2 = unit(f2); m = unit(add(m, f2, -dot(m, f2))); t = unit(add(n2, f2, -dot(n2, f2))); return qm(about(f2, math.degrees(math.atan2(dot(cross(m, t), f2), dot(m, t)))), q)
def smooth(x): x = max(0.0, min(1.0, x)); return x * x * x * (x * (6 * x - 15) + 10)
def yaw_of(v): return math.degrees(math.atan2(v[1], v[0]))
def wrap(a): return (a + 180) % 360 - 180
def flat(q, v, at=(0, 0, 0)): """q: yaw in degrees."""; c, s = math.cos(math.radians(q)), math.sin(math.radians(q)); return (v[0] * c - v[1] * s + at[0], v[0] * s + v[1] * c + at[1], v[2] + at[2])
_P = {}
class Clip:
    """A motion as plain numbers: at(second) -> (place of the hips, {bone: turn in its parent}). The hips carry the way; a walk made on the spot is given its way back from the foot that stands."""
    def __init__(self, path, body, flip=False):
        self.a = unreal.load_asset(path); self.body = body; self.flip = flip; self.long = self.a.get_play_length(); self.name = self.a.get_name(); self.o = unreal.AnimPoseEvaluationOptions(); put(self.o, optional_skeletal_mesh=body.mesh); self.memo = _P.setdefault((path, body.mesh.get_path_name(), flip), {})
    def raw(self, i):
        """Picture i of 30 a second."""
        i = max(0, min(int(self.long * FPS), i))
        if i not in self.memo:
            p = X_.get_anim_pose_at_time(self.a, min(self.long, i / FPS), self.o); q = {}
            for b in self.body.bones: t = X_.get_bone_pose(p, b, WORLD if b == "pelvis" else LOCAL); r = t.rotation; q[b] = (r.x, r.y, r.z, r.w); at = (t.translation.x, t.translation.y, t.translation.z) if b == "pelvis" else at
            if "back" not in self.memo: self.memo.update(back=self._tall(), near=self._wide())
            self.back, self.near = self.memo["back"], self.memo["near"]
            if self.back:
                w = self.body.world(at, q); f = qr(w["pelvis"][1], qr(qi(self.body.ref["pelvis"][1]), (0, 1, 0))); ax = unit(cross((0, 0, 1), (f[0], f[1], 0)))
                for b, u in (("spine_01", .4), ("spine_02", .35), ("spine_03", .25)): par = w[self.body.up[b]][1]; q[b] = qm(qm(qm(qi(par), about(ax, self.back * u)), par), q[b]); w = self.body.world(at, q)
            if self.near:
                w = self.body.world(at, q)
                for s in "lr": u = f"upperarm_{s}"; x = self.near * (1 if s == "r" else -1); par = w[f"clavicle_{s}"][1]; q[u] = qm(qm(qm(qi(par), about((0, 1, 0), x)), par), q[u])
            if "bare" not in self.memo:      # most motions were taken without fingers: the hand then lies as the rig was built
                T = lambda x, b: (lambda g: (g.x, g.y, g.z, g.w))(X_.get_bone_pose(x, b, LOCAL).rotation); far = lambda a, b: 2 * math.degrees(math.acos(min(1.0, abs(dot(a[:3], b[:3]) + a[3] * b[3])))); p2 = X_.get_anim_pose_at_time(self.a, self.long * .6, self.o); bare = self.memo["bare"] = {}
                for s in "lr": B = [b for b in HAND(s) if b in q and "metacarpal" not in b]; off = sum(far(q[b], self.body.rest[b]) for b in B) / max(1, len(B)); bare[s] = off < 9 or off < 18 and max(far(T(p, b), T(p2, b)) for b in B) < 1.5
            for s in "lr":
                if self.memo["bare"][s]: q.update({b: self.body.soft[b] for b in HAND(s) if b in q})
            self.memo[i] = self.body.mirror(at, q) if self.flip else (at, q)
        return self.memo[i]
    def _tall(self):
        """Some actors stand leaning back, and a fuller body makes a barrel of it: degrees to bring the chest over the hips again, measured where the motion rests."""
        L = []
        for t in (0.0, self.long):
            p = X_.get_anim_pose_at_time(self.a, t, self.o); h, n = (X_.get_bone_pose(p, b, WORLD) for b in ("pelvis", "neck_01")); r = h.rotation; f = qr((r.x, r.y, r.z, r.w), qr(qi(self.body.ref["pelvis"][1]), (0, 1, 0))); d = (n.translation.x - h.translation.x, n.translation.y - h.translation.y, n.translation.z - h.translation.z)
            if h.translation.z > 70: L.append(math.degrees(math.atan2(dot(d, unit((f[0], f[1], 0))), d[2])))
        return max(0.0, min(14.0, 1.5 - max(L))) if L else 0.0
    def _wide(self):
        """Arms that hang far off the body come from an actor of another build: degrees to bring them in, 0 when they are right or never hang."""
        D = []
        for i in range(0, int(self.long * FPS), 6):
            p = X_.get_anim_pose_at_time(self.a, min(self.long, i / FPS), self.o)
            for s in "lr":
                h, u, k = (X_.get_bone_pose(p, f"{b}_{s}", WORLD).translation for b in ("hand", "upperarm", "thigh")); hips = X_.get_bone_pose(p, "pelvis", WORLD).translation
                if h.z < u.z - 34 and hips.z > 70: D.append((math.hypot(h.x - hips.x, h.y - hips.y) - math.hypot(k.x - hips.x, k.y - hips.y), u.z - h.z))
        if len(D) < 6: return 0.0
        D.sort(); far, low = D[len(D) // 4]; return -min(24.0, math.degrees(math.asin(max(0.0, min(.9, (far - 19) / max(20, low)))))) if far > 23 else 0.0
    def at(self, t):
        x = max(0.0, min(self.long, t)) * FPS; i = int(x); k = x - i; a = self.raw(i)
        if k < 1e-3 or i + 1 > self.long * FPS: return a
        b = self.raw(i + 1); return lerp(a[0], b[0], k), {n: slerp(a[1][n], b[1][n], k) for n in a[1]}
    def hand(self):
        """The hand that does the work in this motion: the one that leaves the body farther."""
        if "hand" not in self.memo:
            far = {"l": 0.0, "r": 0.0}
            for i in range(0, int(self.long * FPS), 4):
                w = self.body.world(*self.raw(i))
                for s in "lr": far[s] = max(far[s], size(sub_(w[f"hand_{s}"][0], w[f"thigh_{s}"][0])))
            self.memo["hand"] = max(far, key=far.get)
        return self.memo["hand"]
class Body:
    """What a skeleton is made of, and where things are on it."""
    def __init__(self, mesh):
        self.mesh = unreal.load_asset(mesh) if isinstance(mesh, str) else mesh; r = self.mesh.skeleton.get_reference_pose(); have = {str(b) for b in r.get_bone_names()}; self.bones = [b for b in BONES if b in have]; o = unreal.AnimPoseEvaluationOptions(); put(o, optional_skeletal_mesh=self.mesh); self.up = {}; self.bone_at = {}; self.ref = {}
        for b in self.bones: t = X_.get_ref_bone_pose(r, b, WORLD); q = t.rotation; self.ref[b] = ((t.translation.x, t.translation.y, t.translation.z), (q.x, q.y, q.z, q.w))
        P = {"pelvis": None, **{f"spine_0{i}": f"spine_0{i - 1}" if i > 1 else "pelvis" for i in range(1, 6)}, "neck_01": "spine_05", "neck_02": "neck_01", "head": "neck_02"}
        for s in "lr": P.update({f"clavicle_{s}": "spine_05", f"upperarm_{s}": f"clavicle_{s}", f"lowerarm_{s}": f"upperarm_{s}", f"hand_{s}": f"lowerarm_{s}", f"thigh_{s}": "pelvis", f"calf_{s}": f"thigh_{s}", f"foot_{s}": f"calf_{s}", f"ball_{s}": f"foot_{s}", f"thumb_01_{s}": f"hand_{s}", f"thumb_02_{s}": f"thumb_01_{s}", f"thumb_03_{s}": f"thumb_02_{s}", **{f"{f}_metacarpal_{s}": f"hand_{s}" for f in _F}, **{f"{f}_0{j}_{s}": f"{f}_0{j - 1}_{s}" if j > 1 else f"{f}_metacarpal_{s}" for f in _F for j in (1, 2, 3)}})
        self.up = {b: P[b] if P[b] in have or P[b] is None else P[P[b]] for b in self.bones}
    def measure(self, clip):
        """Lengths of the bones as the motions see them."""
        if self.bone_at: return
        a = unreal.load_asset(clip) if isinstance(clip, str) else clip; o = unreal.AnimPoseEvaluationOptions(); put(o, optional_skeletal_mesh=self.mesh); p = X_.get_anim_pose_at_time(a, 0, o)
        for b in self.bones: t = X_.get_bone_pose(p, b, LOCAL).translation; self.bone_at[b] = (t.x, t.y, t.z)
        R_ = self.ref; self.ankle = R_["foot_r"][0][2] - min(R_["ball_r"][0][2], R_["foot_r"][0][2]) + 0.0; self.sole = R_["ball_r"][0][2]; self.face = qr(qi(R_["head"][1]), (0, 1, 0)); self.crown = qr(qi(R_["head"][1]), (0, 0, 1)); self.chest = qr(qi(R_["spine_05"][1]), (0, 1, 0)); self.eye = {}
        for s in "lr":      # the hand's own directions: along the fingers, out of the palm, towards the thumb
            h, m, i, k = (R_[f"{b}_{s}"][0] for b in ("hand", "middle_01", "index_01", "pinky_01")); al = unit(sub_(m, h)); ac = unit(sub_(i, k)); pa = unit(cross(al, ac)) if s == "r" else unit(cross(ac, al)); q = qi(R_[f"hand_{s}"][1]); self.eye[s] = (qr(q, al), qr(q, pa), qr(q, ac), size(sub_(m, h)))
        self.open, self.soft, self.rest = {}, {}, {}; CURL = {"thumb": (4, 10, 8), "index": (16, 24, 12), "middle": (22, 29, 15), "ring": (27, 33, 18), "pinky": (30, 34, 18)}
        for s in "lr":
            al, pa, ac, _ = self.eye[s]; hq = R_[f"hand_{s}"][1]; n, al = qr(hq, pa), qr(hq, al)
            for b in HAND(s):
                if b not in self.bones: continue
                par = R_[self.up[b]][1]; loc = self.rest[b] = qm(qi(par), R_[b][1]); f, j = b.split("_")[:2]
                if j == "01" and f != "thumb": d = sub_(R_[f"{f}_02_{s}"][0], R_[b][0]); d = unit(add(d, n, -dot(d, n))); x = math.degrees(math.atan2(dot(cross(al, d), n), dot(al, d))); loc = qm(qm(qm(qi(par), about(n, -x * .62)), par), loc)      # the rest pose of a rig spreads its fingers, people do not
                self.open[b] = loc; self.soft[b] = qm(loc, about((0, 0, 1), -CURL[f][int(j) - 1])) if j != "metacarpal" else loc
    def world(self, at, turns):
        """{bone: (place, turn)} in the space of the motion."""
        out = {"pelvis": (at, turns["pelvis"])}
        for b in self.bones[1:]: p, q = out[self.up[b]]; out[b] = (add(p, qr(q, self.bone_at[b])), qm(q, turns[b]))
        return out
    def mirror(self, at, turns):
        """The same pose the other way round: what the left hand did, the right one does."""
        w = self.world(at, turns); m = lambda q: (q[0], -q[1], -q[2], q[3]); o = {}; twin = lambda b: b[:-1] + {"l": "r", "r": "l"}[b[-1]] if b.endswith(("_l", "_r")) else b
        for b in self.bones: c = twin(b); o[b] = qm(m(w[c][1]), qm(qi(m(self.ref[c][1])), self.ref[b][1]))
        return (-at[0], at[1], at[2]), {b: o[b] if b == "pelvis" else qm(qi(o[self.up[b]]), o[b]) for b in self.bones}
class Thing:
    """Something a hand can take: an actor whose place and size are known. grip: "side" (the hand goes round it: glasses, bottles, sticks), "handle" (fingers through the handle of a mug, a bag, a lantern; it is found on the side where the thing sticks out, or give handle=(ahead, right, up) from the middle of the thing and wide=its thickness), "top" (fingers from above: small things), "edge" (thumb above, fingers below: books, plates, phones)."""
    def __init__(self, actor, grip="side", wide=None, high=None, handle=None):
        self.a = actor; o, e = actor.get_actor_bounds(False); t = actor.get_actor_transform(); self.at = (t.translation.x, t.translation.y, t.translation.z); q = t.rotation; self.q = (q.x, q.y, q.z, q.w); self.mid = qr(qi(self.q), sub_((o.x, o.y, o.z), self.at)); bb = actor.static_mesh_component.static_mesh.get_bounding_box() if hasattr(actor, "static_mesh_component") else None; z = actor.get_actor_scale3d(); self.half = tuple(abs((getattr(bb.max, k) - getattr(bb.min, k)) * getattr(z, k)) / 2 for k in "xyz") if bb else (e.x, e.y, e.z); self.r = wide / 2 if wide else min(self.half[:2]); self.h = high or self.half[2] * 2; self.grip = grip; self.hold = (0, 0, 0); self.body_r = self.r; self.seen = {}      # seen: where it is at every picture, once the one who carries it is baked
        if grip == "handle":
            if handle is None:      # the longer side of the box, away from the actor's own origin
                b = actor.static_mesh_component.static_mesh.get_bounding_box(); z = actor.get_actor_scale3d(); lo, hi = (b.min.x * z.x, b.min.y * z.y), (b.max.x * z.x, b.max.y * z.y); far = max(((abs(v), k, v) for w in (lo, hi) for k, v in enumerate(w))); k, v = far[1], far[2]; other = abs((lo if v > 0 else hi)[k]); self.mid = (0.0, 0.0, self.mid[2]); self.body_r = other; handle = [0.0, 0.0, 0.0]; handle[k] = math.copysign(other + (abs(v) - other) * .62, v)
            self.hold = tuple(handle); self.r = (wide or 1.7) / 2
    def centre(self): return add(self.at, qr(self.q, self.mid))
    def held(self): """Where the hand closes."""; return add(self.centre(), qr(self.q, self.hold))
def clips_of(h, *names, folders=("/Game",)):
    """Motions by the names of their packs, fitted to this body: borrow() with the right source found by itself."""
    r = unreal.AssetRegistryHelpers.get_asset_registry(); body = h._part("Body").get_skeletal_mesh_asset() if hasattr(h, "_part") else h.c.get_skeletal_mesh_asset(); H = human_moves(); out = []
    global _ALL
    if "_ALL" not in globals() or any(n not in _ALL and n not in H for n in names): _ALL = {str(d.asset_name): str(d.package_name) for f in folders for d in r.get_assets_by_path(f, recursive=True) if str(d.asset_class_path.asset_name) == "AnimSequence" and "/Kit/" not in str(d.package_name) and "/People/" not in str(d.package_name)}
    for n in names:
        if n in H: out.append(h.moves(n)); continue
        if n not in _ALL: raise ValueError(f"{n}: no such motion here. Get a pack first (library.md)")
        p = _ALL[n]; s = unreal.load_asset(p).get_editor_property("skeleton").get_path_name(); k = p.split("/"); C = [str(d.package_name) for f in ("/".join(k[:5]), "/".join(k[:4]), "/".join(k[:3])) for d in r.get_assets_by_path(f, recursive=True) if str(d.asset_class_path.asset_name) == "SkeletalMesh" and unreal.load_asset(str(d.package_name)).skeleton.get_path_name() == s]
        if not C: raise ValueError(f"{n}: its pack brings no body to fit it from")
        out.append(borrow(body, C[0], [p])[0])
    return out[0] if len(names) == 1 else out
KEEP = ("mouthcornerpull", "eyecheekraise", "browraise", "browlateral", "mouthdimple", "eyesquint")
VOICE_MOODS = {"auto": "AUTO_DETECT", "calm": "NEUTRAL", "joy": "HAPPY", "sorrow": "SAD", "anger": "ANGER", "fear": "FEAR", "surprise": "SURPRISE", "disgust": "DISGUST"}
def speech(wav, mood="auto", much=1.0):
    """A recorded voice (.wav, any language) -> how the whole face and head move while saying it: {"long", "face": {part: 30 values a second}, "yaw", "pitch", "roll"}. Epic's own model does it in a second or two, on a Mac too (plugin MetaHuman, switched on by ue.py new)."""
    from . import library
    wav = os.path.expanduser(wav); n = f"voice_{safe(os.path.splitext(os.path.basename(wav))[0])}_{key(os.path.getsize(wav), os.path.getmtime(wav), mood, much)}"; F = KIT + "/Voices"; a = asset(f"{F}/{n}_face")
    if not a:
        s = library._import(wav, F, n); q = make(f"{F}/{n}_perf", unreal.MetaHumanPerformance, unreal.MetaHumanPerformanceFactoryNew()); q.set_editor_property("input_type", unreal.DataInputType.AUDIO); q.set_editor_property("audio", s); o = unreal.AudioDrivenAnimationSolveOverrides(); o.mood = getattr(unreal.AudioDrivenAnimationMood, VOICE_MOODS[mood]); o.mood_intensity = float(much)
        q.set_editor_property("audio_driven_animation_solve_overrides", o); q.set_editor_property("audio_driven_animation_output_controls", unreal.AudioDrivenAnimationOutputControls.FULL_FACE); q.set_editor_property("head_movement_mode", unreal.PerformanceHeadMovementMode.CONTROL_RIG); q.set_blocking_processing(True); e = q.start_pipeline()
        if e != unreal.StartPipelineErrorType.NONE: raise RuntimeError(f"{wav}: no face came out of this voice ({e})")
        k = next((x for x in EAL.list_assets("/Game/People", recursive=True) if "Face_Archetype_Skeleton" in x), None)
        if not k: raise RuntimeError("make a human() first: the face is written for its skeleton")
        x = unreal.MetaHumanPerformanceExportAnimationSettings(); put(x, show_export_dialog=False, package_path=F, asset_name=n + "_face", enable_head_movement=True, export_range=unreal.PerformanceExportRange.WHOLE_SEQUENCE, target_skeleton_or_skeletal_mesh=unreal.load_asset(k)); a = unreal.MetaHumanPerformanceExportUtils.export_animation_sequence(q, x); EAL.save_loaded_asset(a)
    A, R_ = unreal.AnimationLibrary, unreal.RawCurveTrackTypes.RCT_FLOAT; long = a.get_play_length(); m = int(long * FPS) + 1; out = {}
    for c in A.get_animation_curve_names(a, R_):
        T_, v = (list(x) for x in A.get_float_keys(a, c)[:2])
        if not v or max(v) - min(v) < .01 and abs(max(v)) < .03: continue
        y, j = [], 0
        for i in range(m):
            t = i / FPS
            while j + 1 < len(T_) and T_[j + 1] <= t: j += 1
            y.append(v[j] if j + 1 >= len(T_) else v[j] + (v[j + 1] - v[j]) * max(0, min(1, (t - T_[j]) / max(1e-4, T_[j + 1] - T_[j]))))
        out[str(c).lower().replace("ctrl_expressions_", "")] = y
    zero = [0.0] * m; return {"long": long, "low": {k: sorted(v)[len(v) // 3] for k, v in out.items()}, "face": {k: v for k, v in out.items() if not k.startswith(("head", "eyelook", "eyeblink"))}, "yaw": out.get("headyaw", zero), "pitch": out.get("headpitch", zero), "roll": out.get("headroll", zero)}
class Actor:
    """a = Actor(h, at=(x, y, z), turn=90); then in the order of the story: a.stand(2), a.walk(to, …), a.take(cup, …), a.drink(), a.put(at), a.look(at, t0, t1), a.feel("worry", t0) … Each returns the second at which it ends. a.bake(name); a.play(film, t0)."""
    def __init__(self, h, at=(0, 0, 0), turn=0, seed=1):
        self.h, self.turn, self.seed = h, turn, seed; self.at = tuple(map(float, at)); m = h._part("Body").get_skeletal_mesh_asset() if hasattr(h, "_part") else h.c.get_skeletal_mesh_asset(); self.body = Body(m); self.t = 0.0; self.parts, self.grasps, self.looks, self.moods, self.says, self.nods, self.rests, self.sips, self.glances = [], [], [], [], [], [], [], [], []; self.seat = None
    def clip(self, name, hand=None):
        """hand: the one that shall do the work; the motion is turned left to right when its actor used the other."""
        if isinstance(name, Clip): return name
        p = name if name.startswith("/") else clips_of(self.h, name); self.body.measure(p); c = Clip(p, self.body); return Clip(p, self.body, True) if hand and c.hand() != hand else c
    # ---- the body ------------------------------------------------------------------------------------------------------------------------
    def _lay(self, c, long, start=0.0, rate=1.0, at=None, turn=None, blend=.3, loop=False, keep=False):
        """Puts a motion at the end of the line so that it goes on where the last one ends: same place, same way of facing. keep: a reach or a wait, after which he stands and looks as before, whatever the motion did with him."""
        p, q = c.at(start); f = self._faces(p, q)
        if at is None: at, turn = self.at, self.turn if turn is None else turn
        T = wrap((turn if turn is not None else self.turn) - f); o = flat(T, (-p[0], -p[1], 0), (at[0], at[1], self.at[2])); self.parts.append(dict(c=c, t0=self.t, t1=self.t + long, start=start, rate=rate, T=T, o=o, blend=blend if len(self.parts) else 0, loop=loop, lift=0.0)); self.t += long
        if self.seat is not None: self.parts[-1]["lift"] = self.seat - self._part(self.parts[-1], self.parts[-1]["t0"])[0][2]      # on the chair every motion sits as high as the chair
        
        if not keep: e = self._part(self.parts[-1], self.t); self.at = (e[0][0], e[0][1], self.at[2]); self.turn = self._faces(*e)
        return self.t
    def _faces(self, p, q):
        """Where hips and chest look, in degrees."""
        w = self.body.world(p, q); a = qr(w["spine_05"][1], self.body.chest); k = qr(w["pelvis"][1], qr(qi(self.body.ref["pelvis"][1]), (0, 1, 0))); return yaw_of(add(unit((a[0], a[1], 0)), unit((k[0], k[1], 0))))
    def _part(self, s, t):
        """(hips in the world, turns) of one laid motion at second t."""
        c = s["c"]; u = s["start"] + (t - s["t0"]) * s["rate"]; n = 0
        if s["loop"] and u > c.long: n = int(u // c.long); u -= n * c.long
        p, q = c.at(u)
        if n: a, b = c.raw(0)[0], c.raw(10 ** 6)[0]; p = (p[0] + n * (b[0] - a[0]), p[1] + n * (b[1] - a[1]), p[2])
        q = dict(q); p = flat(s["T"], p, s["o"]); p = (p[0], p[1], p[2] + s.get("lift", 0.0)); q["pelvis"] = qm(about((0, 0, 1), s["T"]), q["pelvis"]); k = s.get("k")
        if s.get("calm"):      # a back thrown less far than the actor's
            for b in SPINE[1:]: q[b] = slerp(q[b], c.raw(int(s["start"] * FPS))[1][b], s["calm"] * (1 if b in SPINE[:6] else .75))
        if s.get("more"): e, a, b = s["more"]; y = e * smooth((u - a) / max(.1, b - a)); q["pelvis"] = qm(about((0, 0, 1), y), q["pelvis"])
        if s.get("down"): d = s["down"]; x = smooth((u / c.long - .12) / .55); p = add(p, d, x)
        if k: z = flat(s["T"], c.raw(int(s["start"] * FPS))[0], s["o"]); p = (z[0] + (p[0] - z[0]) * k, z[1] + (p[1] - z[1]) * k, p[2])
        return p, q
    def stand(self, long, clip="AS_MH_Neutral_Stand_Idle_Loop", start=0.0): return self._lay(self.clip(clip), long, start=start, loop=True, blend=.45, keep=True)
    def until(self, t, clip=None):
        """Stands until second t, each in his own way."""
        if self.seat is not None and not clip: clip = "sit_idle_upright_Anim"
        C = (("mhc_mh001_fmn_b_idle", 30), ("A_Idle", 3), ("MOB1_Stand_Relaxed_Idle_v2", 2), ("A_Idle_Break_05", 3)); k = self.seed + len(self.parts); q = C[k % len(C)] if not clip else (clip, 3)
        return self.stand(t - self.t, q[0], start=k * 1.7 % q[1]) if t > self.t + .05 else self.t
    def rest(self, point, t0, t1, hand="l"):
        """Lays the free hand on something flat (a table, a rail) from second t0 to t1. point: where the palm lies."""
        self.rests.append((tuple(map(float, point)), t0, t1, hand)); return self
    def talk(self, wav, t=None, mood="auto", much=1.0, clip="Convo_01_Low_Key_Loop", start=None, tail=.4):
        """say() with the hands of somebody who talks."""
        t = self.t if t is None else t; self.until(t); e = self.say(wav, t, mood, much); e + tail > self.t + .05 and self.stand(e + tail - self.t, clip, start=(self.seed * 2.3) % 9 if start is None else start); return e
    def sit(self, seat, turn, clip="sit_down_chair_Anim", rate=1.15):
        """Sits down from standing. seat: the middle of the seat, a place in the world; turn: where he looks when he sits. Stand before the chair, a step away at most; he turns to it by himself. Then until() sits and waits, rise() gets up."""
        c = self.clip(clip); rot = wrap(self._faces(*c.raw(10 ** 6)) - self._faces(*c.raw(0))); self.face(wrap(turn - rot)); self._lay(c, c.long / rate, rate=rate, turn=wrap(turn - rot), blend=.4); k = self.parts[-1]; p, _ = self._part(k, self.t); k["down"] = (seat[0] - p[0], seat[1] - p[1], seat[2] + 9 - p[2]); self.seat = seat[2] + 9; self.at = (seat[0], seat[1], self.at[2]); return self.t
    def rise(self, rate=1.3):
        """Gets up from where he sits: the sitting down, run backwards."""
        k = next(x for x in reversed(self.parts) if "down" in x); self.seat = None; self.parts.append({**k, "t0": self.t, "t1": self.t + k["c"].long / rate, "start": k["c"].long, "rate": -rate, "blend": .5}); self.t += k["c"].long / rate; p, q = self._part(self.parts[-1], self.t); self.at = (p[0], p[1], self.at[2]); self.turn = self._faces(p, q); return self.t
    def face(self, turn, rate=1.5):
        """Turns on the spot, with real steps, until he looks along turn (degrees in the world)."""
        d = wrap(turn - self.turn)
        if abs(d) < 12: return self.t
        n = min((45, 90, 135, 180), key=lambda x: abs(x - abs(d))); c = self.clip(f"A_Idle{'Rt' if d > 0 else 'Lt'}_{n}_Turn"); D = wrap(self._faces(*c.raw(10 ** 6)) - self._faces(*c.raw(0))); D = D if D * d > 0 or n < 180 else D + math.copysign(360, d); F = [self._faces(*c.raw(i)) for i in range(0, int(c.long * FPS), 3)]; f0, f1 = F[0], self._faces(*c.raw(10 ** 6)); on = next((i * 3 / FPS for i, f in enumerate(F) if abs(wrap(f - f0)) > 4), 0); off = next((i * 3 / FPS for i, f in enumerate(F) if i * 3 / FPS > on and abs(wrap(f - f1)) < 4 and abs(wrap(F[min(len(F) - 1, i + 3)] - f1)) < 5), c.long); s = max(0, on - .15); e = min(c.long, off + .3); want = turn
        self._lay(c, (e - s) / rate, start=s, rate=rate, blend=.35); k = self.parts[-1]; k["more"] = (wrap(d - D), on, off); p, q = self._part(k, self.t); self.at = (p[0], p[1], self.at[2]); self.turn = want; return self.t
    def act(self, clip, start=0.0, end=None, rate=1.0, blend=.3, hand=None): c = self.clip(clip, hand); return self._lay(c, ((end or c.long) - start) / rate, start=start, rate=rate, blend=blend)
    def arrive(self, to, turn=0, loops=1, gait="calm", rate=1.3):
        """Walks to a place and stops there. As the first thing he does he comes from behind, looking along turn, `loops` strides away; later he goes straight from where he is (face() him that way first) and takes as many steps as fit; turn and loops then count for nothing."""
        a, b, c = GAITS[gait]; A, B_, C = (self.clip(x) for x in (a, b, c)); go = lambda q: size(sub_((*q.raw(10 ** 6)[0][:2], 0), (*q.raw(0)[0][:2], 0))); first = not self.parts; d = (math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0)
        if first: self.at = add((*to[:2], self.at[2]), d, -(go(A) + loops * go(B_) + go(C))); self.turn = turn
        else:
            way = sub_((*to[:2], 0), (*self.at[:2], 0)); turn = yaw_of(way); loops = max(0, round((size(way) - go(A) - go(C)) / go(B_))); k = size(way) / (go(A) + loops * go(B_) + go(C))
        e = C.raw(10 ** 6)[0]; stop = next((i for i in range(int(C.long * FPS), 0, -1) if math.dist(C.raw(i)[0][:2], e[:2]) > 2.5), int(C.long * FPS)) / FPS + .12      # no standing about after the last step
        for q, n in ((A, 1), *([(B_, loops)] if loops else []), (C, 1)):
            self._lay(q, (min(C.long, stop) if q is C else q.long * n) / rate - (0 if q is C else 1e-3), rate=rate, turn=turn, loop=n > 1, blend=.15 if q is not A else .3)
            if not first: self.parts[-1]["k"] = k; e = self._part(self.parts[-1], self.t); self.at = (e[0][0], e[0][1], self.at[2])
        return self.t
    def reach(self, clip, hand="r"):
        """(second, place of the wrist, way of facing) where a motion stretches the hand out farthest: there it takes or puts down."""
        c = self.clip(clip, hand); best = None
        for i in range(int(c.long * FPS)):
            p, q = c.raw(i); w = self.body.world(p, q); f = self._faces(*c.raw(0)); h = w[f"hand_{hand}"][0]; d = flat(-f, sub_(h, (c.raw(0)[0][0], c.raw(0)[0][1], 0)))[0]
            if best is None or d > best[0]: best = (d, i / FPS, h)
        return best[1], best[2], f
    def spot_for(self, thing, turn, clip="pick_up_object_table_Anim", hand="r"):
        """Where the feet must stand, looking along turn, so that this motion's own hand arrives at a Thing or a place: near enough for the arm, far enough not to crowd it. walk there first."""
        t, h, f = self.reach(clip, hand); c = self.clip(clip, hand); p, q = c.at(t); w = self.body.world(p, q); T = wrap(turn - f); sh = flat(T, w[f"upperarm_{hand}"][0]); p0 = flat(T, c.at(max(0, t - 1.2))[0])
        goal = self._grasp(thing, hand, add(thing.centre(), (math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0), -60))[0] if isinstance(thing, Thing) else tuple(thing); L = self._arm_long(hand) * .93; dz = goal[2] - sh[2] - self.at[2]; far = max(42.0, math.sqrt(max(0.0, L * L - dz * dz))); d = (math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0); own = flat(T, h); along = min(dot(sub_(own, sh), d), far); side = dot(sub_(own, sh), (-d[1], d[0], 0)); foot = sub_(p0, sh); g = add(add(goal, d, -along), (-d[1], d[0], 0), -side); return (g[0] + foot[0], g[1] + foot[1], self.at[2])
    def _arm_long(self, hand): return size(self.body.bone_at[f"lowerarm_{hand}"]) + size(self.body.bone_at[f"hand_{hand}"])
    def _lean(self, p, w, q, side, goal, k):
        """Bends knees, hips and back as far as the arm is too short: (hips, world)."""
        tw = 15 * smooth((size(sub_(goal, w[f"upperarm_{side}"][0])) / self._arm_long(side) - .68) / .34) * k * (-1 if side == "r" else 1)
        for b, u in (("spine_02", .3), ("spine_03", .35), ("spine_04", .35), ("neck_01", -.5), ("head", -.4)):      # the shoulder goes with the hand, the face stays where it looks
            if abs(tw) > .2: par = w[self.body.up[b]][1]; q[b] = qm(qm(qm(qi(par), about((0, 0, 1), tw * u)), par), q[b])
        w = self.body.world(p, q) if abs(tw) > .2 else w
        over = size(sub_(goal, w[f"upperarm_{side}"][0])) - self._arm_long(side) * .955
        if over <= 0 or k <= 0: return p, w
        drop = min(8.0, max(0.0, w[f"upperarm_{side}"][0][2] - goal[2] - self._arm_long(side) * .72) * .5) * k; p = (p[0], p[1], p[2] - drop); w = self.body.world(p, q)
        d = sub_(goal, w["spine_01"][0]); ax = unit(cross((0, 0, 1), (d[0], d[1], 0))); lo, hi = 0.0, 46.0; base = {b: q[b] for b in ("spine_01", "spine_02", "spine_03", "neck_01", "head")}
        def bend(a):
            for b, u in (("spine_01", .42), ("spine_02", .33), ("spine_03", .25), ("neck_01", -.3), ("head", -.3)): par = v[self.body.up[b]][1]; q[b] = qm(qm(qm(qi(par), about(ax, a * u)), par), base[b]); v.update(self.body.world(w["pelvis"][0], q))
        for _ in range(7): a = (lo + hi) / 2; v = dict(w); bend(a); lo, hi = (a, hi) if size(sub_(goal, v[f"upperarm_{side}"][0])) > self._arm_long(side) * .955 else (lo, a)
        v = dict(w); bend(hi * k); return p, v
    # ---- hands ---------------------------------------------------------------------------------------------------------------------------
    def _pose(self, t):
        """The laid motions at second t, crossfaded: (hips, turns)."""
        i = self._index(t); s = self.parts[i]; p, q = self._part(s, t)
        if i and s["blend"] and t < s["t0"] + s["blend"]: k = smooth((t - s["t0"]) / s["blend"]); a, b = self._part(self.parts[i - 1], t); p = lerp(a, p, k); q = {n: slerp(b[n], q[n], k) for n in q}
        return p, q
    def _grasp(self, thing, hand, shoulder):
        """Where wrist and palm must be round a thing: (place of the wrist, turn of the hand)."""
        al, pa, th, far = self.body.eye[hand]; c = thing.held(); d = unit((c[0] - shoulder[0], c[1] - shoulder[1], 0)); s = 1 if hand == "r" else -1; up = (0, 0, 1)
        if thing.grip == "top": f = unit(add(d, up, -1.1)); n = unit(add(up, d, .9)); n = (-n[0], -n[1], -n[2]); q = frame(al, pa, f, n); return add(add(c, f, -far * 1.55), n, -2.2), q
        if thing.grip == "edge": f = unit(add(d, up, -.12)); q = frame(al, pa, f, up); return add(add(c, d, -far * .9 - min(thing.half[0], thing.half[1]) * .55), up, -thing.h / 2 - 1.6), q      # palm up under it, thumb on top
        f = qr(about(up, 24 * s), d); n = qr(about(up, -90 * s), f); q = frame(al, pa, unit(add(f, up, -.24)), n)      # the fingers go round it, the thumb is up
        return add(add(add(c, n, -(thing.r + 2.3)), f, -far * (.92 if thing.grip == "side" else 1.0)), up, min(1.5, thing.h * .06) if thing.grip == "side" else .6), q
    def _touch(self, thing, p):
        """cm from a point to the skin of a thing (below 0: inside), for a round thing standing up or a box."""
        v = qr(qi(thing.q), sub_(p, thing.held()))
        if thing.grip in ("side", "handle"): return max(math.hypot(v[0], v[1]) - thing.r, abs(v[2]) - thing.h / 2)
        e = [max(0.0, abs(a) - b) for a, b in zip(v, thing.half)]; return size(e) if max(e) > 0 else max(abs(a) - b for a, b in zip(v, thing.half))
    def _close(self, thing, hand, wrist, turn):
        """Closes the fingers joint by joint until they lie on the thing: {bone: turn in its parent}."""
        B = self.body; out = {}; skin = .85; base = {b: B.open[b] for b in HAND(hand) if b in B.bones}
        def tips(chain, loc):
            p, q = wrist, turn; P = []
            for b in chain: p = add(p, qr(q, B.bone_at[b])); q = qm(q, loc[b]); P.append((p, q))
            return P + [(add(p, qr(q, tuple(x * .85 for x in B.bone_at[chain[-1]]))), q)]
        for i, f in enumerate(_F):
            ch = [b for b in (f"{f}_{j}_{hand}" for j in ("metacarpal", "01", "02", "03")) if b in B.bones]; loc = {b: base[b] for b in ch}; J = ch[-3:]; lim = (86, 104, 66)
            for j, b in enumerate(J):
                a = 0.0
                while a < lim[j]:
                    loc[b] = qm(base[b], about((0, 0, 1), -(a + 3))); P = tips(ch, loc); k = len(ch) - 3 + j; seg = [lerp(P[k][0], P[k + 1][0], u) for u in (.45, .75, 1.0)]
                    if min(self._touch(thing, x) for x in seg) < skin: break
                    a += 3
                loc[b] = qm(base[b], about((0, 0, 1), -a))
            out.update(loc)
        ch = [f"thumb_0{j}_{hand}" for j in (1, 2, 3)]; loc = {b: base[b] for b in ch}; best = None      # the thumb comes from the other side: the turn that brings its tip onto the skin opposite the fingers
        goal = add(thing.held(), (0, 0, 1), 2.6 if thing.grip == "handle" else 0.0); far = tips([b for b in (f"middle_{j}_{hand}" for j in ("metacarpal", "01", "02", "03")) if b in B.bones], out)[-1][0]; want = add(goal, unit(sub_(goal, far)), thing.r) if thing.grip in ("side", "handle") else goal
        for x in range(-40, 41, 8):
            for y in range(-50, 51, 10):
                for z in range(-45, 31, 15):
                    loc[ch[0]] = qm(base[ch[0]], qm(about((1, 0, 0), x), about((0, 1, 0), y))); loc[ch[1]] = qm(base[ch[1]], about((0, 0, 1), z)); loc[ch[2]] = qm(base[ch[2]], about((0, 0, 1), z * .8)); P = tips(ch, loc); g = self._touch(thing, P[-1][0]); m = min(self._touch(thing, P[1][0]), self._touch(thing, P[2][0]), self._touch(thing, lerp(P[2][0], P[3][0], .5)))
                    e = abs(g - skin) * 3 + max(0, skin - m) * 6 + size(sub_(P[-1][0], want)) * .35 + (abs(x) + abs(y) + abs(z) * .5) * .02
                    if best is None or e < best[0]: best = (e, dict(loc))
        out.update(best[1]); return out
    def take(self, thing, clip="pick_up_object_table_Anim", hand="r", lead=1.2, rest=None):
        """Reaches for a Thing, closes the hand on it and lifts it. Stand where spot_for() says. Returns the second of the touch."""
        t, _, _ = self.reach(clip, hand); c = self.clip(clip, hand); s = max(0, t - lead); t0 = self.t; self._lay(c, t - s + .4, start=s, blend=.35, keep=True); touch = t0 + t - s; self.until(touch + (rest or 1.6)); p, q = self._pose(touch); w = self.body.world(p, q)
        wr, qh = self._grasp(thing, hand, w[f"upperarm_{hand}"][0]); c0 = thing.centre(); self.grasps.append(dict(thing=thing, grip=thing.grip, hand=hand, on=touch, off=None, rel=(qr(qi(thing.q), sub_(wr, c0)), qm(qi(thing.q), qh)), yaw=self._heading(w, hand), goals=[dict(t=(touch - 9, touch, touch + .35, touch + 1.35), at=lambda t, c0=c0, q0=thing.q: (c0, q0))], fingers=self._close(thing, hand, wr, qh), lead=lead)); self.grasps[-1]["goals"].append(dict(t=(touch + .25, touch + 1.6, 1e8, 1e9), chest=True)); self.looks.append((touch - .75, thing)); return touch
    def _heading(self, w, hand): f = qr(w["spine_05"][1], self.body.chest); return yaw_of(f)      # by the chest: a hand that hangs points nowhere
    def _held(self, hand=None): return next((g for g in reversed(self.grasps) if g["off"] is None and (hand is None or g["hand"] == hand)), None)
    def drink(self, clip="drink_from_cup_Anim", start=.2, tilt=(18, 52), sips=1.3, over=None, hand=None):
        """Brings what the hand holds to the lips, tilts it, and lowers it again. over: whom he looks at over the rim."""
        g = self._held(hand); hand = g["hand"]; c = self.clip(clip, hand); best = min((size(sub_(*(lambda w: (w[f"hand_{hand}"][0], w["head"][0]))(self.body.world(*c.raw(i))))), i / FPS) for i in range(int(c.long * FPS)))[1]; t0 = self.t; self._lay(c, c.long - start, start=start, blend=.45, keep=True); self.parts[-1]["calm"] = .6; m = t0 + best - start
        g["goals"].append(dict(t=(m - .9, m - .25, m + sips, m + sips + .9), lips=True, tilt=(tilt, m - .25, m + sips))); self.looks += [(m - 1.3, g["thing"]), (m + .1, over)]; self.sips.append(m + sips); return m
    def put(self, at, clip="pick_up_object_table_Anim", lead=1.5, rest=1.3, hand=None):
        """Sets what the hand holds down at a place (where its bottom middle stands) and lets go."""
        g = self._held(hand); th = g["thing"]; t, _, _ = self.reach(clip, g["hand"]); c = self.clip(clip, g["hand"]); s = max(0, t - lead); t0 = self.t; self._lay(c, t - s + .4, start=s, blend=.5, keep=True); m = t0 + t - s; self.until(m + rest); c1 = (at[0], at[1], at[2] + th.h / 2)
        g["goals"].append(dict(t=(m - .75, m, m + 99, m + 100), at=lambda t, c1=c1, q0=th.q: (c1, q0))); g["off"] = m + .1; self.looks.append((m - .9, c1)); th.at = sub_(c1, qr(th.q, th.mid)); return m
    def give(self, other, at=None, grip=None, clip="pick_up_object_table_Anim", lead=1.3, rest=1.4, hand=None):
        """Holds out what he has to another Actor, who takes it at the same moment: both must have come to the same second and stand about a metre apart, face to face. grip="side": the other one takes it round its body though the giver holds the handle. Returns that second. Bake the giver first."""
        g = self._held(hand); th = g["thing"]; t, _, _ = self.reach(clip, g["hand"]); c = self.clip(clip, g["hand"]); s = max(0, t - lead); start = max(self.t, other.t)
        for a in (self, other):
            if start > a.t + .05: a.stand(start - a.t)
        m = start + lead; mid = at or tuple((x + y) / 2 for x, y in zip(self.at, other.at)); c1 = (mid[0], mid[1], self.at[2] + 112); self._lay(c, lead + .3, start=s, blend=.45, keep=True); self.until(m + rest); d = unit(sub_((*other.at[:2], 0), (*self.at[:2], 0)))
        g["goals"].append(dict(t=(m - .9, m, m + 99, m + 100), at=lambda t, c1=c1, q0=th.q: (c1, q0))); g["off"] = m + .22; self.looks += [(m - 1.0, c1), (m - .1, other)]; old = th.at; th.at = sub_(c1, qr(th.q, th.mid)); ohand = g["hand"]      # his right to the other's right: they meet across
        oc = other.clip(clip, ohand); ot, _, _ = other.reach(clip, ohand); os_ = max(0, ot - lead); other._lay(oc, lead + .3, start=os_, blend=.45, keep=True); other.until(m + rest); p, q = other._pose(m); w = other.body.world(p, q); mine = (th.grip, th.r, th.hold); th.grip, th.r, th.hold = (grip, th.body_r, (0, 0, 0)) if grip == "side" else mine; wr, qh = other._grasp(th, ohand, w[f"upperarm_{ohand}"][0]); c0 = c1
        other.grasps.append(dict(thing=th, grip=th.grip, hand=ohand, on=m, off=None, rel=(qr(qi(th.q), sub_(wr, c0)), qm(qi(th.q), qh)), yaw=other._heading(w, ohand), goals=[dict(t=(m - 9, m, m + .3, m + 1.2), at=lambda t, c0=c0, q0=th.q: (c0, q0))], fingers=other._close(th, ohand, wr, qh), lead=lead, given=True)); other.grasps[-1]["goals"].append(dict(t=(m + .35, m + 1.6, 1e8, 1e9), chest=True)); g["gone"] = True; other.looks += [(m - .8, th), (m + .5, self)]; th.at = old; th.grip, th.r, th.hold = mine; return m
    def _thing_at(self, g, t, w):
        """(middle, turn) of a held thing at second t, from where the motion would carry the hand and from what it is wanted for."""
        th, hand = g["thing"], g["hand"]; q = qm(about((0, 0, 1), wrap(self._heading(w, hand) - g["yaw"]) * min(1, max(0, (t - g["on"]) / .6))), th.q); c = sub_(w[f"hand_{hand}"][0], qr(q, g["rel"][0]))
        for o in g["goals"]:
            a, b, d, e = o["t"]; k = smooth((t - a) / (b - a)) if t < b else 1 - smooth((t - d) / (e - d)) if t > d else 1.0
            if k <= 0: continue
            if o.get("lips"):
                (lo, hi), m0, m1 = o["tilt"]; hp, hq = w["head"]; f = qr(hq, self.body.face); u = qr(hq, self.body.crown); lip = add(add(hp, f, 12.6), u, .2); d_ = unit((f[0], f[1], 0)); x = lo + (hi - lo) * smooth((t - m0) / max(.1, (m1 - m0) * .6)); ax = unit(cross((0, 0, 1), d_)); tl = about(ax, -x); q1 = qm(tl, qm(about((0, 0, 1), (-42 if hand == "r" else 42) * (.35 if g["grip"] == "handle" else 1)), q)); up = qr(tl, (0, 0, 1)); side = unit(qr(tl, (-d_[0], -d_[1], 0))); c1 = add(add(lip, up, -th.h / 2), side, -th.body_r * .92)
            elif o.get("chest"): ch, cq = w["spine_05"]; f = qr(cq, self.body.chest); f = unit((f[0], f[1], 0)); s = 1 if hand == "r" else -1; c1 = add(add(add(ch, f, 34), (-f[1] * s, f[0] * s, 0), 13), (0, 0, 1), -16); q1 = q; k *= .93 - .28 * min(1.0, self._pace(t) / 60); c1 = add(add(c1, (0, 0, 1), (self._raw[max(0, int(t * FPS) - 4)][0][2] - self._hip) * 1.7), unit(cross((0, 0, 1), f)), 1.1 * math.sin(t * 5.1 + self.seed) * min(1.0, self._pace(t) / 60))
            else: c1, q1 = o["at"](t)
            c, q = lerp(c, c1, k), slerp(q, q1, k)
        return c, q
    def _arm(self, w, q, side, goal, turn, k):
        """Bends one arm so that the wrist comes to goal with the hand turned so; k: how much."""
        U, E, H = (f"{b}_{side}" for b in ("upperarm", "lowerarm", "hand")); a, e, h = (w[b][0] for b in (U, E, H)); g = lerp(h, goal, k); l1, l2 = size(sub_(e, a)), size(sub_(h, e)); d = sub_(g, a); r = size(d); over = r - (l1 + l2) * .985
        if over > 0: sh = f"clavicle_{side}"; p0 = w[sh][0]; tq = turn_to(sub_(a, p0), add(sub_(a, p0), unit(d), min(7, over * 1.1))); w[sh] = (p0, qm(tq, w[sh][1])); q[sh] = qm(qi(w[self.body.up[sh]][1]), w[sh][1]); a = add(p0, qr(tq, sub_(a, p0))); e = add(p0, qr(tq, sub_(e, p0))); h = add(p0, qr(tq, sub_(h, p0))); w[U], w[E], w[H] = (a, qm(tq, w[U][1])), (e, qm(tq, w[E][1])), (h, qm(tq, w[H][1])); d = sub_(g, a); r = size(d)
        r = min(max(r, abs(l1 - l2) + 1), (l1 + l2) * .995); d = unit(d); g = add(a, d, r); pole = unit(sub_(e, a)); cf = qr(w["spine_05"][1], self.body.chest); out = unit(cross((0, 0, 1), cf)); pole = add(pole, unit(add(add((0, 0, -1), out, .42 if side == "r" else -.42), cf, -.25)), 2.2 * k); pole = unit(add(pole, d, -dot(pole, d))); co = (l1 * l1 + r * r - l2 * l2) / (2 * l1 * r); el = add(add(a, d, l1 * co), pole, l1 * math.sqrt(max(0, 1 - co * co)))
        r1 = turn_to(sub_(e, a), sub_(el, a)); r2 = qm(turn_to(qr(r1, sub_(h, e)), sub_(g, el)), r1); qu, qe, qh = qm(r1, w[U][1]), qm(r2, w[E][1]), qm(r2, w[H][1]); full = slerp(w[H][1], turn, k); rest = qm(full, qi(qh)); ax = unit(sub_(g, el)); tw = 2 * math.degrees(math.atan2(dot(rest[:3], ax), rest[3])); tw = wrap(tw); qe = qm(about(ax, tw * .5), qe)
        w[U], w[E], w[H] = (a, qu), (el, qe), (g, full); up = self.body.up; q[U], q[E], q[H] = qm(qi(w[up[U]][1]), qu), qm(qi(qu), qe), qm(qi(qe), full)
    def _leg(self, w, q, side, goal, turn):
        """Bends one leg so that the ankle comes to goal; the foot keeps its turn."""
        T, C, F = (f"{b}_{side}" for b in ("thigh", "calf", "foot")); a, e, h = (w[b][0] for b in (T, C, F)); l1, l2 = size(sub_(e, a)), size(sub_(h, e)); d = sub_(goal, a); r = min(max(size(d), 5), (l1 + l2) * .999); d = unit(d); g = add(a, d, r); pole = add(sub_(e, a), d, -dot(sub_(e, a), d)); pole = unit(pole) if size(pole) > .2 else qr(w["pelvis"][1], qr(qi(self.body.ref["pelvis"][1]), (0, 1, 0))); co = max(-1, min(1, (l1 * l1 + r * r - l2 * l2) / (2 * l1 * r))); el = add(add(a, d, l1 * co), pole, l1 * math.sqrt(max(0, 1 - co * co)))
        r1 = turn_to(sub_(e, a), sub_(el, a)); r2 = qm(turn_to(qr(r1, sub_(h, e)), sub_(g, el)), r1); qt, qc = qm(r1, w[T][1]), qm(r2, w[C][1]); q[T], q[C], q[F] = qm(qi(w["pelvis"][1]), qt), qm(qi(qt), qc), qm(qi(qc), turn)
    # ---- eyes, head, face ------------------------------------------------------------------------------------------------------------------
    def look(self, at, t=None): """From second t on he looks at a point, a Thing, another Actor, something that moves (a function of the second), or, with None, wherever the motion looks."""; self.looks.append((self.t if t is None else t, at)); return self
    def feel(self, mood, t=None, much=1.0, over=.8): """What the face shows from second t on: MOODS of kit.acting ("worry", "tender", "joy" …)."""; self.moods.append((self.t if t is None else t, mood, much, over)); return self
    def say(self, wav, t=None, mood="auto", much=1.0):
        """Speaks a recorded voice: lips, brows, cheeks and head follow it. Lay a motion for the body under it (stand, act). Returns the second at which he falls silent; finish.py --voice puts the sound on."""
        q = speech(wav, mood, much); t = self.t if t is None else t; self.says.append((t, q, os.path.expanduser(wav))); r = random.Random(self.seed + len(self.says) * 5); x = t + q["long"] * r.uniform(.12, .3)
        while x < t + q["long"] - 1.1: self.glances.append((x, r.uniform(.45, .85), r.choice((-1, 1)) * r.uniform(9, 17), r.uniform(-7, 4))); x += r.uniform(2.0, 3.6)      # who speaks looks away to think, who listens does not
        return t + q["long"]
    def listen(self, t0, t1, much=1.0):
        """Small nods of somebody who follows what is said, at uneven times."""
        r = random.Random(self.seed + int(t0 * 10)); t = t0 + r.uniform(.5, 1.1)
        while t < t1 - .4: self.nods.append((t, r.uniform(3.5, 7.5) * much, r.uniform(.45, .7))); t += r.choice((r.uniform(.5, .8), r.uniform(1.4, 2.8)))
        return self
    def _speaks(self, t):
        for t0, q, _ in self.says:
            if t0 <= t < t0 + q["long"]: i = min(len(q["yaw"]) - 1, int((t - t0) * FPS)); return q, i, min(1.0, (t - t0) / .15, (t0 + q["long"] - t) / .25)
        return None
    def _seen(self, at, t):
        if at is None: return None
        if isinstance(at, Thing): i = round(t * FPS); return at.seen.get(i) or at.seen.get(max((x for x in at.seen if x < i), default=None)) or at.centre()
        if isinstance(at, Actor): return at.eyes_at(t)
        return tuple(at(t)) if callable(at) else tuple(at)
    def eyes_at(self, t):
        if hasattr(self, "_eyes"): i = max(0, min(len(self._eyes) - 1, round(t * FPS))); return self._eyes[i]
        p, q = self._pose(max(0, min(self.t - 1e-3, t))); w = self.body.world(p, q); return self._eye(w)
    def at_way(self, t): """Where he stands at second t, after bake()."""; i = max(0, min(len(self.way) - 1, round(t * FPS))); return (*self.way[i], self.at[2])
    def _eye(self, w): p, q = w["head"]; return add(add(p, qr(q, self.body.face), 11.0), qr(q, self.body.crown), 6.5)
    def bake(self, name):
        """Works the whole part out, picture by picture, and keeps it: a motion for the body, one for the face, the way of the actor, the way of each thing."""
        B = self.body; n = max(2, int(round(self.t * FPS)) + 1) + 15; r = random.Random(self.seed); self.looks.sort(key=lambda x: x[0]); self.near = []; self.frames, self.way, self._eyes, self.things = [], [], [], {id(g["thing"]): (g["thing"], []) for g in self.grasps}; raw = []; [g["thing"].seen.clear() for g in self.grasps if not g.get("given")]
        for i in range(n): p, q = self._pose(min(self.t - 1e-4, i / FPS)); raw.append((p, dict(q), B.world(p, q)))
        self._hip = sum(x[0][2] for x in raw) / n; self._raw = raw; pins = {s: self._stands(raw, s) for s in "lr"}; self._steps(pins, n); self._floor(pins, raw); st = dict(hy=0.0, hv=0.0, hp=0.0, pv=0.0, cy=0.0, cv=0.0, k=0.0); eyes = []; drift = (0.0, 0.0); nextd = .5; lastat = object(); self.turns = []
        for i, (p, q, w) in enumerate(raw):
            t = i / FPS; p, w = self._alive(t, i, p, q, w, pins)
            at = next((a for s, a in reversed(self.looks) if t >= s), None); goal = self._seen(at, t)      # eyes first, the head after them, the shoulders last
            f = qr(w["head"][1], B.face); e = self._eye(w); hy, hp = yaw_of(f), math.degrees(math.asin(max(-1, min(1, f[2])))); ch = yaw_of(qr(w["spine_05"][1], B.chest)); wy = wp = 0.0
            if goal: d = unit(sub_(goal, e)); wy = wrap(yaw_of(d) - hy); wp = math.degrees(math.asin(d[2])) - hp; wy = -wy if abs(wy) > 150 and wy * st["hy"] < 0 else wy; wy = max(-95, min(95, wy)); wp = max(-50, min(45, wp))
            gl = next((g for g in self.glances if g[0] <= t < g[0] + g[1]), None)
            if gl and goal: wy += gl[2] * .5; wp += gl[3] * .5
            far = abs(wy - st["hy"]); share = .88 if abs(wy) > 24 else .62; gy, gp = (wy * share, wp * .7) if goal else (0.0, 0.0)
            for a, v, g, speed in (("hy", "hv", gy, 7.5), ("hp", "pv", gp, 7.0), ("cy", "cv", gy * .34, 4.2)): acc = speed * speed * (g - st[a]) - 2 * speed * st[v]; st[v] += acc / FPS; st[a] += st[v] / FPS
            v = self._speaks(t); vy, vp = (v[0]["yaw"][v[1]] * v[2] * .8, v[0]["pitch"][v[1]] * v[2] * .8) if v else (0.0, 0.0)
            vp -= sum(a * math.sin(math.pi * (t - s) / d) for s, a, d in self.nods if s < t < s + d)
            if max(abs(st["hy"] + vy), abs(st["hp"] + vp), abs(st["cy"])) > .05: self._turn_head(w, q, st["hy"] + vy, st["hp"] + vp, st["cy"] + vy * .8, vp * .5); w = B.world(p, q)
            breath = math.sin(t * 2 * math.pi * .24 + self.seed) * 1.0; q["spine_04"] = qm(q["spine_04"], qi(slerp((0, 0, 0, 1), about(qr(qi(w["spine_04"][1]), cross((0, 0, 1), unit(qr(w["spine_05"][1], B.chest)))), breath), 1))); w = B.world(p, q)
            p, w = self._rest(t, p, q, w, True)
            for g in self.grasps:
                hand = g["hand"]; on, off = g["on"], g["off"] if g["off"] is not None else 1e9; k = smooth((t - (on - g["lead"] * .75)) / (g["lead"] * .7)) if t < on else 1 - smooth((t - off - .05) / .6) if t > off else 1.0
                if t < on - g["lead"] or t > off + 1: 
                    if t > off: self.things[id(g["thing"])][1].append((i, *self._last[id(g["thing"])]))
                    continue
                hold = t if t <= off else off; c, tq = self._thing_at(g, hold if t > off else t, w) if t >= on else g["goals"][0]["at"](t)
                if t > off: c, tq = self._last[id(g["thing"])]
                wr, qh = add(c, qr(tq, g["rel"][0])), qm(tq, g["rel"][1])
                if t > off or t < on: back = smooth((t - off) / .35) if t > off else 1 - smooth((t - on + .45) / .42); al, pa, _, _ = B.eye[hand]; wr = add(add(wr, qr(qh, pa), -back * 4.5), (0, 0, 1), back * (1.5 if t < on else 2.5))      # it comes from the side and leaves the way it came, not through the thing
                p, w = self._lean(p, w, q, hand, wr, k); self._arm(w, q, hand, wr, qh, k); g["thing"].seen[i] = c
                shut = None if t > off else {f: smooth((t - (on - .16 + .03 * i)) / .22) for i, f in enumerate(("pinky", "ring", "middle", "index", "thumb"))}; late = 0.0 if t <= off else 1 - smooth((t - off + .06) / .3); ready = smooth((t - (on - .75)) / .45) if t <= off else 1 - smooth((t - off - .25) / .5)
                for b, v in g["fingers"].items(): openq = slerp(B.open[b], v, .14 if "thumb" not in b else .3); q[b] = slerp(slerp(q[b], openq, ready), v, late if shut is None else shut[b.split("_")[0]])
                if t >= on: self._last = {**getattr(self, "_last", {}), id(g["thing"]): (c, tq)}; self.things[id(g["thing"])][1].append((i, c, tq))
            p, w = self._rest(t, p, q, B.world(p, q), False)
            w = B.world(p, q)
            for s in "lr":
                x = pins[s][i]
                if x: fp, fq = w[f"foot_{s}"]; self._leg(w, q, s, lerp(fp, x[0], x[1]), slerp(fq, x[2], x[1]))
            w = B.world(p, q); e = self._eye(w); self._eyes.append(e); hq = qi(w["head"][1]); look = (0.0, 0.0)      # what the head leaves, the eyes do
            if at is not lastat: lastat = at; nextd = t + r.uniform(.5, 1.1); drift = (0.0, 0.0); self.turns.append((t, far))
            if t > nextd: drift = (r.uniform(-2.2, 2.2), r.uniform(-1.6, 1.4)); nextd = t + r.uniform(.35, 1.6)
            if goal: d = qr(hq, unit(sub_(goal, e))); fx, cz = dot(d, B.face), dot(d, B.crown); rt = dot(d, unit(cross(B.crown, B.face))); look = (math.degrees(math.atan2(rt, fx)), math.degrees(math.asin(max(-1, min(1, cz)))))
            look = (look[0] + drift[0] + (gl[2] * .8 if gl else 0), look[1] + drift[1] + (gl[3] * .8 if gl else 0)); o = eyes[-1] if eyes else look; k = .62; eyes.append((o[0] + (look[0] - o[0]) * k, o[1] + (look[1] - o[1]) * k)); self.near.append(math.degrees(math.atan(3.1 / max(18.0, size(sub_(goal, e))))) + 1.4 if goal else 1.8); self.frames.append((p, q)); self.way.append((p[0], p[1]))
        self.eyes = eyes; self._face = [self._faces(p, q) for p, q in self.frames]; self.name = safe(f"{self.h.name}_{name}"); self._write(); self._write_face(); return self
    def _rest(self, t, p, q, w, lean):
        """The hands that lie on something: once with the body's leaning, once more after the other hand has had its way."""
        B = self.body
        for c, t0, t1, hand in self.rests:
            k = min(smooth((t - t0 + .7) / .7), 1 - smooth((t - t1) / .7))
            if k <= 0: continue
            al, pa, _, far = B.eye[hand]; a = w[f"upperarm_{hand}"][0]; d = unit((c[0] - a[0], c[1] - a[1], 0)); qh = frame(al, pa, unit(add(d, (0, 0, 1), -.12)), (0, 0, -1)); g = add(add(c, d, -far * .8), (0, 0, 1), 3.4)
            if lean: p, w = self._lean(p, w, q, hand, g, k * .6)
            self._arm(w, q, hand, add(g, (0, 0, 1), 5 * (1 - k)), qh, k)
            for b in HAND(hand):
                if b in q: q[b] = slerp(q[b], slerp(B.open[b], B.soft[b], .45), k)
            w = B.world(p, q)
        return p, w
    def _pace(self, t): i = max(1, min(len(self._raw) - 1, int(t * FPS))); return math.dist(self._raw[i][0][:2], self._raw[i - 1][0][:2]) * FPS
    def _alive(self, t, i, p, q, w, pins):
        """Nobody stands like a post: he breathes into the shoulders and every few seconds lets his weight sink onto the other leg. Only while both feet stand; the legs follow."""
        if i == 0:
            r = random.Random(self.seed + 31); self._shift = [(0.0, 0.0)]; x = r.choice((-1, 1))
            while self._shift[-1][0] < self.t: x = -x; self._shift.append((self._shift[-1][0] + r.uniform(2.2, 4.6), x * r.uniform(.45, 1.0)))
            self._still = 0.0
        on = min((pins[s][i][1] if pins[s][i] else 0.0) for s in "lr"); self._still += (on - self._still) * (.09 if on > self._still else .3); k = self._still; br = math.sin(t * 2 * math.pi * .24 + self.seed - .5)
        for s, g in (("l", 1), ("r", -1)): c = f"clavicle_{s}"; par = w["spine_05"][1]; f = qr(par, self.body.chest); q[c] = qm(qm(qm(qi(par), about(f, g * br * .9)), par), q[c])
        if k > .02:
            j = max(n for n, (a, _) in enumerate(self._shift) if a <= t); x = self._shift[j - 1][1] + (self._shift[j][1] - self._shift[j - 1][1]) * smooth((t - self._shift[j][0]) / 1.1) if j else 0.0; f = qr(w["pelvis"][1], qr(qi(self.body.ref["pelvis"][1]), (0, 1, 0))); f = unit((f[0], f[1], 0)); side = (-f[1], f[0], 0); p = add(add(p, side, 4.6 * x * k), (0, 0, 1), -.9 * abs(x) * k)
            par = w["pelvis"][1]; tilt = about(f, -2.6 * x * k); q["pelvis"] = qm(tilt, q["pelvis"]); q["spine_02"] = qm(qm(qm(qi(w["spine_01"][1]), about(f, 3.6 * x * k)), w["spine_01"][1]), q["spine_02"])
        return p, self.body.world(p, q)
    def _turn_head(self, w, q, yaw, pitch, chest, bow=0.0):
        """Lays a turn over neck and head, a little of it over the shoulders."""
        f = qr(w["head"][1], self.body.face); side = unit(cross((0, 0, 1), (f[0], f[1], 0))); T = (0, 0, 0, 1); share = {"spine_03": (.3, 0, 0), "spine_04": (.3, 0, 0), "spine_05": (.4, 0, .06), "neck_01": (0, .27, .22), "neck_02": (0, .25, .24), "head": (0, .48, .48)}
        for b in ("spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head"):
            if b not in self.body.bones: continue
            c, y, p = share[b]; par = w[self.body.up[b]][1]; add_ = qm(about((0, 0, 1), chest * c + (yaw - chest) * y), about(side, -pitch * p - (bow * .33 if b.startswith("spine") else 0))); g = qm(qm(T, par), q[b]); q[b] = qm(qi(qm(T, par)), qm(add_, g)); T = qm(qm(qm(T, par), q[b]), qi(qm(par, qm(qi(par), w[b][1]))))      # everything above turns with it
    def _stands(self, raw, s):
        """Where a foot stands still it is nailed: [None or (place, how much, turn)] for each picture."""
        b = f"ball_{s}"; n = len(raw); P = [x[2][b][0] for x in raw]; low = sorted(p[2] for p in P)[max(0, n // 20)]; on = [P[i][2] < low + 3.2 and math.hypot(P[min(n - 1, i + 1)][0] - P[max(0, i - 1)][0], P[min(n - 1, i + 1)][1] - P[max(0, i - 1)][1]) * FPS / 2 < 32 for i in range(n)]; out = [None] * n; i = 0
        while i < n:
            if not on[i]: i += 1; continue
            j = i
            while j + 1 < n and on[j + 1] and math.hypot(P[j + 1][0] - P[i][0], P[j + 1][1] - P[i][1]) < 9: j += 1
            if j - i >= 3:
                m = (i + j) // 2; fp = raw[m][2][f"foot_{s}"][0]; fq = raw[m][2][f"foot_{s}"][1]
                for k in range(max(0, i - 2), min(n, j + 3)): e = min(1.0, (k - i + 3) / 4, (j - k + 3) / 4); lift = raw[k][2][f"foot_{s}"][0][2]; out[k] = ((fp[0], fp[1], lift), e, raw[k][2][f"foot_{s}"][1])
            i = j + 1
        return out
    def _index(self, t): return next((i for i, s in enumerate(self.parts) if t < s["t1"] - 1e-6), len(self.parts) - 1)
    def _raised(self, t):
        """cm by which the hips were lifted or lowered onto a seat."""
        i = self._index(t); s = self.parts[i]; up = lambda s: s["lift"] + (s["down"][2] * smooth(((s["start"] + (t - s["t0"]) * s["rate"]) / s["c"].long - .12) / .55) if "down" in s else 0.0)
        return up(s) if not i or not s["blend"] or t >= s["t0"] + s["blend"] else up(self.parts[i - 1]) + (up(s) - up(self.parts[i - 1])) * smooth((t - s["t0"]) / s["blend"])
    def _floor(self, pins, raw):
        """A chair is never as high as the one the actor had: the hips go to it, the feet stay on the floor."""
        low = {}
        for i, (_, _, w) in enumerate(raw): k = self._index(i / FPS); low[k] = min(low.get(k, 1e9), w["ball_l"][0][2], w["ball_r"][0][2])
        for i, (_, _, w) in enumerate(raw):
            k = self._index(i / FPS); z = self._raised(min(self.t - 1e-4, i / FPS)); z = low[k] - self.at[2] - 1.0 if "down" not in self.parts[k] and abs(z) > .2 else z      # a motion made for sitting may hang in the air by itself
            if abs(z) > .2:
                for s in "lr": x = pins[s][i]; p, q = w[f"foot_{s}"]; pins[s][i] = ((*(lerp(p, x[0], x[1]) if x else p)[:2], p[2] - z), 1.0, x[2] if x else q)
    def _steps(self, pins, n):
        """Where one motion goes over into the next and the feet do not stand on the same spot, he shifts them as people do: one foot after the other, a little off the floor."""
        B = self.body
        for a, b in zip(self.parts, self.parts[1:]):
            if not b["blend"]: continue
            t0 = b["t0"]; long = max(.6, b["blend"]); A, C = B.world(*self._part(a, t0)), B.world(*self._part(b, min(b["t1"], t0 + long))); D = B.world(*self._part(b, t0)); d = {s: math.dist(A[f"foot_{s}"][0][:2], C[f"foot_{s}"][0][:2]) for s in "lr"}
            if any(w[f"ball_{s}"][0][2] > self.at[2] + 5 for w in (A, C, D) for s in "lr") or max(d.values()) < 2.5 or max(d.values()) > 45: continue      # in the middle of a walk the legs do it themselves
            first = max("lr", key=d.get)
            for s in "lr":
                u0 = 0.0 if s == first else .48; p0, p1 = A[f"foot_{s}"], C[f"foot_{s}"]
                for i in range(max(0, int(t0 * FPS)), min(n, int((t0 + long) * FPS) + 1)): x = smooth(((i / FPS - t0) / long - u0) / .52); g = lerp(p0[0], p1[0], x); pins[s][i] = ((g[0], g[1], g[2] + math.sin(math.pi * x) * min(5.0, .8 + d[s] * .3)), 1.0, slerp(p0[1], p1[1], x))
    def _write(self):
        path = f"{KIT}/Motions/Acted/{self.name}"; asset(path) and EAL.delete_asset(path); a = EAL.duplicate_asset(clips_of(self.h, "AS_MH_Neutral_Stand_Idle_Loop"), path); c = a.controller; n = len(self.frames); c.open_bracket("acted"); c.set_frame_rate(unreal.FrameRate(FPS, 1)); c.set_number_of_frames(unreal.FrameNumber(n - 1)); c.remove_all_bone_tracks(); z0 = 0.0
        for b in self.body.bones:
            l = self.body.bone_at[b]; Q = []; last = None
            for p, q in self.frames:
                v = q[b]
                if last and sum(x * y for x, y in zip(v, last)) < 0: v = tuple(-x for x in v)
                last = v; Q.append(unreal.Quat(*v))
            P = [unreal.Vector(0, 0, p[2] - self.at[2]) for p, _ in self.frames] if b == "pelvis" else [unreal.Vector(*l)] * n; c.add_bone_curve(b)
            if not c.set_bone_track_keys(b, P, Q, [unreal.Vector(1, 1, 1)] * n): raise RuntimeError(f"{b} could not be written")
        c.close_bracket(); EAL.save_loaded_asset(a); self.motion = path
    def _write_face(self):
        from .acting import MOODS
        A, FL = unreal.AnimationLibrary, unreal.RawCurveTrackTypes.RCT_FLOAT; path = f"{KIT}/Motions/Faces/{self.name}_face"; asset(path) and EAL.delete_asset(path); a = EAL.duplicate_asset(face("calm"), path); n = len(self.frames); c = a.controller; T_ = [i / FPS for i in range(n)]; r = random.Random(self.seed + 7)
        if a.get_play_length() < T_[-1]: c.set_number_of_frames(unreal.FrameNumber(int((T_[-1] + .1) * A.get_num_frames(a) / a.get_play_length()) + 2))
        low = {str(x).lower(): str(x) for x in A.get_animation_curve_names(a, FL)}; C = {}
        for s, g in (("l", 1), ("r", -1)): Y_ = [y + g * v for (y, _), v in zip(self.eyes, self.near)]; C[f"eyelookleft{s}"] = [max(0, -y) / 38 for y in Y_]; C[f"eyelookright{s}"] = [max(0, y) / 38 for y in Y_]; C[f"eyelookup{s}"] = [max(0, p) / 30 for _, p in self.eyes]; C[f"eyelookdown{s}"] = [max(0, -p) / 30 for _, p in self.eyes]
        B = [0.0] * n; marks = [t + .04 for t, far in self.turns if far > 14]; t = r.uniform(.8, 2)      # he blinks when the look jumps, and now and then
        while t < T_[-1]: (all(abs(t - m) > .9 for m in marks)) and marks.append(t); t += r.uniform(1.8, 5.2)
        for m in marks:
            for i in range(max(0, int((m - .1) * FPS)), min(n, int((m + .28) * FPS) + 1)): x = i / FPS - m; B[i] = max(B[i], smooth((x + .08) / .08) if x < 0 else 1.0 if x < .04 else 1 - smooth((x - .04) / .2))
        lids = [max(0, -p) / 30 * .32 for _, p in self.eyes]; C["eyeblinkl"] = C["eyeblinkr"] = [max(b, l) for b, l in zip(B, lids)]
        M = {}
        for j, (t0, mood, much, over) in enumerate(sorted(self.moods)):
            for part in {*M, *MOODS[mood]}:
                v = MOODS[mood].get(part, 0) * much; cur = M.setdefault(part, [0.0] * n); i0 = min(n - 1, max(0, int(t0 * FPS))); a0 = cur[i0]; late = r.uniform(0, .18)
                for i in range(i0, n): cur[i] = a0 + (v - a0) * smooth((i / FPS - t0 - late) / over)
        for part, v in M.items(): sides = [f"{part}{s}" for s in "lr"]; sides = sides if f"ctrl_expressions_{sides[0]}" in low else [part]; [C.__setitem__(x, [q * (1.0 if x.endswith("r") else .86) for q in v]) for x in sides]
        for t in self.sips:      # what a mouthful does to a face
            for part, x0, up_, dn, v in (("mouthlipspressl", .25, .2, .5, .5), ("mouthlipspressr", .25, .2, .5, .5), ("browraiseouterl", .5, .35, .8, .3), ("browraiseouterr", .5, .35, .8, .34), ("eyeblinkl", .45, .12, .22, 1.0), ("eyeblinkr", .45, .12, .22, 1.0)):
                cur = C.setdefault(part, [0.0] * n)
                for i in range(max(0, int((t + x0) * FPS)), min(n, int((t + x0 + up_ + dn) * FPS))): u = i / FPS - t - x0; cur[i] = max(cur[i], v * (smooth(u / up_) if u < up_ else 1 - smooth((u - up_) / dn)))
        talk = [0.0] * n
        for t0, sp, _ in self.says:
            for i in range(max(0, int(t0 * FPS)), min(n, int((t0 + sp["long"]) * FPS))):
                u = i / FPS - t0; k = min(1.0, u / .15, (sp["long"] - u) / .25); talk[i] = max(talk[i], k)
                for part, v in sp["face"].items(): cur = C.setdefault(part, [0.0] * n); y = v[min(len(v) - 1, int(u * FPS))]; y = max(0.0, y - sp["low"].get(part, 0)) * 1.25 if part.startswith("browraise") else max(y, .7 * sp["face"].get("mouthcornerpull" + part[-1], [0])[min(len(v) - 1, int(u * FPS))]) if part.startswith("eyecheekraise") else y; cur[i] = max(cur[i] * (1 - .6 * k), y * (min(1.0, u / .15) if part.startswith(KEEP) else k))
            for part, v in sp["face"].items():      # a smile does not switch off with the last word
                if part.startswith(KEEP):
                    a0, i1 = max(0.0, v[-1] - sp["low"].get(part, 0)) if part.startswith("browraise") else v[-1], int((t0 + sp["long"]) * FPS); cur = C[part]
                    for i in range(max(0, i1), min(n, i1 + int(1.9 * FPS))): cur[i] = max(cur[i], a0 * (1 - smooth((i - i1) / FPS / 1.8)))
        c.open_bracket("face")
        for part, v in C.items():
            k = f"ctrl_expressions_{part}"; base = [0.0] * n
            if k in low:
                if part not in ("eyeblinkl", "eyeblinkr") and not part.startswith("eyelook"): X, Y = A.get_float_keys(a, low[k]); Y = list(Y); base = [Y[min(len(Y) - 1, int(i / n * len(Y)))] * (1 - talk[i]) for i in range(n)] if Y else base
                A.remove_curve(a, low[k])
            name = low.get(k, k); A.add_curve(a, name, FL, False); A.add_float_curve_keys(a, name, T_, [max(0.0, min(1.0, x + y)) for x, y in zip(v, base)])
        c.close_bracket(); EAL.save_loaded_asset(a); self.faced = path
    def who(self, tall=None):
        """For genre(), cine(), survey(): where he is, where he looks, where his eyes are, second by second of the story: play(film) then starts with the film. After bake()."""
        from .cine import Who
        i = lambda t: max(0, min(len(self.way) - 1, round(t * FPS))); return Who(self.at_way, lambda t: self._face[i(t)], tall or (self._eyes[0][2] - self.at[2]) * 1.06, self.eyes_at)
    def check(self):
        """Measures what the eye would notice and says it: feet that slide, a hand that does not touch what it holds, eyes that miss what they look at, a body that bends too far. Only words: nothing is stopped."""
        B = self.body; W = [B.world((p[0], p[1], p[2]), q) for p, q in self.frames]; out = {}; V = [min(math.hypot(a[f"ball_{s}"][0][0] - b[f"ball_{s}"][0][0], a[f"ball_{s}"][0][1] - b[f"ball_{s}"][0][1]) * FPS for s in "lr") for a, b in zip(W, W[1:])]; i = max(range(len(V)), key=lambda i: sum(V[i:i + 3])); slip = sum(V[i:i + 3]) / len(V[i:i + 3])      # one foot always stands still, whatever the other does
        out["standing foot slides"] = f"{slip:.0f} cm a second at {i / FPS:.1f} s"; low = min(w[f"ball_{s}"][0][2] for w in W for s in "lr") - self.at[2]; out["lowest foot, cm"] = round(low, 1); jump = max((math.degrees(2 * math.acos(min(1.0, abs(sum(x * y for x, y in zip(a[b][1], c[b][1])))))) * FPS, b, round(i / FPS, 1)) for i, (a, c) in enumerate(zip(W, W[1:])) for b in ("spine_05", "head", "hand_l", "hand_r", "foot_l", "foot_r")); out["fastest turn of a joint"] = f"{jump[1]} {jump[0]:.0f} degrees a second at {jump[2]} s"
        for g in self.grasps:
            K = {i: (c, q) for i, c, q in self.things[id(g["thing"])][1]}; gap = [size(sub_(W[i][f"hand_{g['hand']}"][0], add(c, qr(q, g["rel"][0])))) for i, (c, q) in K.items() if g["on"] * FPS <= i <= (g["off"] or 1e9) * FPS and i < len(W)]; out[f"hand from {g['thing'].a.get_actor_label()}, cm at worst"] = round(max(gap), 1) if gap else None
        bend = max((math.degrees(math.acos(max(-1, min(1, unit(sub_(w["neck_01"][0], w["pelvis"][0]))[2])))), round(i / FPS, 1)) for i, w in enumerate(W)); out["deepest bend"] = f"{bend[0]:.0f} degrees at {bend[1]} s"; print(self.h.name, out)
        if slip > 45: print("  a foot slides: give arrive() another number of steps, or take a slower gait")
        if any("hand from" in k and v and v > 2 for k, v in out.items()): print("  the hand does not reach what it holds: stand where spot_for() says, or nearer")
        return out
    def play(self, film, at=0.0, until=None, start=0.0):
        """Puts the part on the film: its second `start` falls on second `at` of the film. Call it after the shots; cuts may fall anywhere, the action runs through."""
        end = min(until if until is not None else film.t, at + self.t - start); k = film.keys = getattr(film, "keys", None) or Keys(film); ch = k.channels(self.h.a); F = film.fps; f0, f1 = round(at * F), round(end * F)
        def where(t): x = max(0, min(len(self.way) - 1.001, (t - at + start) * FPS)); i = int(x); a, b = self.way[i], self.way[min(len(self.way) - 1, i + 1)]; return lerp(a, b, x - i)
        for f in [f0 - .5, *range(f0, f1), f1 - .52]: p = where(f / F); k.write(ch, max(0, f), (p[0], p[1], self.at[2]), R(0), self.h.name + str(f0), f == f1 - .52)
        e1 = end + .3 * (end >= film.t - 1e-3); self.h.play(film, [(self.motion, at, e1, {"start": start})]); self.h.act(film, [(self.faced, at, e1, {"start": start})])      # the shutter of the last picture stays open a little
        for th, K in self.things.values():
            G = [g for g in self.grasps if g["thing"] is th]; given, gone = G[0].get("given"), G[-1].get("gone"); cht = k.channels(th.a); th.a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE); D = {i: (c, q) for i, c, q in K}; first, last = min(D), max(D)
            for f in [f0 - .5, *range(f0, f1), f1 - .52]:
                x = (f / F - at + start) * FPS; i = int(x); u = x - i
                if given and x < G[0]["on"] * FPS or gone and x >= G[-1]["on"] * FPS and x > (G[-1]["off"] - .22) * FPS: continue
                if x <= first: c, q = D[first]
                elif x >= last: c, q = D[last]
                else: (c0, q0), (c1, q1) = D[i], D.get(i + 1, D[i]); c, q = lerp(c0, c1, u), slerp(q0, q1, u)
                p = sub_(c, qr(q, th.mid)); e = unreal.Quat(*q).rotator(); k.write(cht, max(0, f), p, e, th.a.get_actor_label() + str(f0), f == f1 - .52)
        return self
