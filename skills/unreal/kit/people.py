"""People, creatures and animals out of a pack, moved by the pack's own motions: which motions there are, how fast a walk really goes, and one clean track per actor in a film."""
from .base import *
from .drive import Keys, Path
def cast(folder):
    """Skeletal meshes of a downloaded folder: name -> (path, height in cm, triangles are the pack's own)."""
    out = {}
    for d in _data(folder, "SkeletalMesh"): m = unreal.load_asset(str(d.package_name)); b = m.get_bounds(); out[m.get_name()] = (m.get_path_name(), round(b.box_extent.z * 2))
    return out
def motions(folder, *words):
    """Animations of a folder: name -> (path, seconds). words: all must occur in the name."""
    out = {}
    for d in _data(folder, "AnimSequence"):
        n = str(d.asset_name)
        if all(x.lower() in n.lower() for x in words): a = unreal.load_asset(str(d.package_name)); out[n] = (a.get_path_name(), round(a.get_play_length(), 2))
    return out
def _data(folder, cls):
    r = unreal.AssetRegistryHelpers.get_asset_registry(); f = folder if folder.startswith("/") else "/Game/" + folder; return [d for d in r.get_assets_by_path(f, recursive=True) if str(d.asset_class_path.asset_name) == cls]
_PART = {      # body part -> what makers call its first and last bone (without side, prefix, underscores), first that exists wins
    "Spine": ("spine01|spine|spine1|chest", "upperchest|spine05|spine04|spine03|spine3|spine2|spine02|chest"), "Neck": ("neck01|neck1|neck", "neck02|neck2|neck01|neck1|neck"), "Head": ("head", "head"),
    "Clavicle": ("clavicle|shoulder|collar|collarbone", "clavicle|shoulder|collar|collarbone"), "Arm": ("upperarm|arm|uparm|shldr", "hand|wrist"), "Leg": ("thigh|upperleg|upleg", "ball|toebase|toe|toes|foot|ankle"),
    **{f: tuple("|".join(p + q for p in (f.lower(), "hand" + f.lower(), (alt or f).lower(), "f" + f.lower()) for q in (("01", "1", "proximal", "") if e == 0 else ("03", "3", "distal", "2", "02"))) for e in (0, 1)) for f, alt in (("Thumb", ""), ("Index", ""), ("Middle", "mid"), ("Ring", ""), ("Pinky", "little"))}}
def _plain(bone):
    """'mixamorig:LeftHandIndex1', 'J_Bip_L_Index1', 'index_01_l', 'Bip001 L Thigh' -> (side, plain name). Skirt, hair and helper bones give None."""
    n = bone.split(":")[-1]
    if re.search(r"(^|_)(sec|adj|end|ik|twist|corrective)(_|$)|twist|_end$|metacarpal|socket|helper", n, re.I): return None
    n = re.sub(r"^(J_Bip|Bip\d*|mixamorig\d*|ValveBiped|Bone|b|def|CC_Base|rig)[_ .-]+(Bip\d*[_ .]+)?", "", n, flags=re.I); side = ""
    for k, pat in (("L", r"^left|^l[_ .]|[_ .]l$|[_ .]left$|(?<=[a-z\d])_?L$"), ("R", r"^right|^r[_ .]|[_ .]r$|[_ .]right$|(?<=[a-z\d])_?R$")):
        q = re.sub(pat, "", n, count=1, flags=re.I if "[a-z" not in pat else 0) if re.search(pat, n) or re.search(pat.split("|(?<=")[0], n, re.I) else n
        if q == n: q = re.sub(pat.split("|(?<=")[0], "", n, count=1, flags=re.I)
        if q != n: n, side = q, k; break
    return side, re.sub(r"^[clr]_|[_ .-]", "", n, flags=re.I).lower()
def chains(bones):
    """Names of a skeleton's bones -> (hip bone, {chain: (first bone, last bone)}). Made for bodies the engine does not know: VRoid, Mixamo, Biped and most hand-made two-legged rigs."""
    have = {}
    for b in bones:
        q = _plain(b)
        if q: have.setdefault(q, b)
    hip = next((have[k] for k in (("", "pelvis"), ("", "hips"), ("", "hip")) if k in have), None); out = {}
    for part, (a, z) in _PART.items():
        for side in (("",) if part in ("Spine", "Neck", "Head") else ("L", "R")):
            f = lambda names: next((have[side, n] for n in names.split("|") if (side, n) in have), None); p, q = f(a), f(z)
            if p and q: out[part + side] = (p, q)
    return hip, out
def _by_hand(source, target, a, b, r):
    """The same as the engine's own set-up, with the bones paired by their names."""
    got = []
    for mesh, rig in ((source, a), (target, b)):
        c = unreal.IKRigController.get_controller(rig)
        if not c.get_skeletal_mesh(): c.set_skeletal_mesh(mesh)
        names = [str(x) for x in mesh.skeleton.get_reference_pose().get_bone_names()]; hip, ch = chains(names); need = [k for k in ("Spine", "ArmL", "ArmR", "LegL", "LegR") if k not in ch] + ([] if hip else ["hips"])
        if need: raise RuntimeError(f"{mesh.get_name()}: no bones found for {need}. Its bones: {names[:60]}")
        [c.remove_retarget_chain(x.chain_name) for x in list(c.get_retarget_chains())]; c.set_retarget_root(hip); got.append(ch)
        for k, (p, q) in ch.items(): c.add_retarget_chain(k, p, q, "None")
    c = unreal.IKRetargeterController.get_controller(r); S, T_ = unreal.RetargetSourceOrTarget.SOURCE, unreal.RetargetSourceOrTarget.TARGET; c.set_ik_rig(S, a); c.set_ik_rig(T_, b); c.set_preview_mesh(S, source); c.set_preview_mesh(T_, target); c.add_default_ops(); c.assign_ik_rig_to_all_ops(S, a); c.assign_ik_rig_to_all_ops(T_, b); c.auto_map_chains(unreal.AutoMapChainType.EXACT, True)
    c.auto_align_all_bones(T_)
    for i in range(c.get_num_retarget_ops()):
        if "IK" in str(c.get_op_name(i)): c.set_retarget_op_enabled(i, False)      # no goals are set: the plain turning of the bones is what is wanted
    print(f"bones paired by name: {sorted(set(got[0]) & set(got[1]))}")
def borrow(target, source, anims, folder=None):
    """Motions made for one body put on another: borrow(knight mesh, mannequin mesh, [paths]) -> paths of the copies. The engine finds the bones of both itself; two-legged bodies of any pack."""
    L = lambda x: unreal.load_asset(x) if isinstance(x, str) else x; t, s = L(target), L(source); f = folder or f"{KIT}/Motions/{t.get_name()}"; n = f"RTG_{s.get_name()}_{t.get_name()}"; r = asset(f"{f}/{n}"); r = r if r and unreal.IKRetargeterController.get_controller(r).get_num_retarget_ops() else None      # one left empty by a try that failed does not count
    if not r:
        a, b = (make(f"{f}/IK_{x.get_name()}_{k}", unreal.IKRigDefinition, unreal.IKRigDefinitionFactory()) for k, x in (("from", s), ("to", t))); r = make(f"{f}/{n}", unreal.IKRetargeter, unreal.IKRetargetFactory()); 
        try: unreal.IKRetargetBatchOperation.auto_generate_retarget_assets(s, t, a, b, r)
        except Exception as e:
            if "emplate" not in str(e): raise
            a, b, r = make(f"{f}/IK_{s.get_name()}_from", unreal.IKRigDefinition, unreal.IKRigDefinitionFactory()), make(f"{f}/IK_{t.get_name()}_to", unreal.IKRigDefinition, unreal.IKRigDefinitionFactory()), make(f"{f}/{n}", unreal.IKRetargeter, unreal.IKRetargetFactory()); _by_hand(s, t, a, b, r)
        [EAL.save_loaded_asset(x) for x in (a, b, r)]
    todo = [L(x) for x in anims]; new = [x for x in todo if not asset(f"{f}/{x.get_name()}")]
    if new: unreal.IKRetargetBatchOperation.run_batch_retarget_with_results(unreal.IKRetargetBatchOperationInputs(assets_to_retarget=[unreal.AssetRegistryHelpers.create_asset_data(x) for x in new], source_mesh=s, target_mesh=t, ik_retarget_asset=r, target_path=f, include_referenced_assets=False)); EAL.save_directory(f)
    return [f"{f}/{x.get_name()}" for x in todo if asset(f"{f}/{x.get_name()}")]
_stride = {}
def stride(anim, foot=None):
    """Centimetres per second at which the feet of a walk made on the spot stay where they are put: how fast the planted foot travels backwards."""
    a = unreal.load_asset(anim) if isinstance(anim, str) else anim; k = (a.get_path_name(), foot)
    if k in _stride: return _stride[k]
    X = unreal.AnimPoseExtensions; L = a.get_play_length(); n = max(12, int(L * 60)); o = unreal.AnimPoseEvaluationOptions(); P = []; have = [str(b) for b in X.get_bone_names(X.get_anim_pose_at_time(a, 0, o))] if not foot else []; foot = foot or next((b for b in have if _plain(b) in (("L", "foot"), ("L", "ankle"))), "foot_l")
    for i in range(n): p = X.get_anim_pose_at_time(a, L * i / n, o); t = X.get_bone_pose(p, foot, unreal.AnimPoseSpaces.WORLD).translation; P.append((t.x, t.y, t.z))
    low = min(p[2] for p in P); high = max(p[2] for p in P); v = []
    for p, q in zip(P, P[1:]):
        if (p[2] + q[2]) / 2 < low + (high - low) * .18: v.append(math.hypot(q[0] - p[0], q[1] - p[1]) * n / L)
    v.sort(); _stride[k] = v[len(v) // 2] if v else 0; return _stride[k]
def spot(anim, second, bone="head", face=90, scale=1, off=(0, 0, 0)):
    """Where a part of the body is in a motion: (ahead, right, up) in cm from its feet. Aim and focus close-ups with it; a pose can carry the head half a metre away. off: a point beside the bone in the bone's own axes; on heads of Epic's skeleton (up, ahead, side), so eyes are about (6, 13, ±4)."""
    a = unreal.load_asset(anim) if isinstance(anim, str) else anim; X = unreal.AnimPoseExtensions; L = a.get_play_length(); t = X.get_bone_pose(X.get_anim_pose_at_time(a, second % L if L > .1 else 0, unreal.AnimPoseEvaluationOptions()), bone, unreal.AnimPoseSpaces.WORLD).transform_location(V(off)); q = math.radians(-face); return ((t.x * math.cos(q) - t.y * math.sin(q)) * scale, (t.x * math.sin(q) + t.y * math.cos(q)) * scale, t.z * scale)
def ahead(at, turn, off):
    """A point given as (ahead, right, up) of something standing at `at` and looking along `turn`."""
    q = math.radians(turn); return (at[0] + off[0] * math.cos(q) - off[1] * math.sin(q), at[1] + off[0] * math.sin(q) + off[1] * math.cos(q), at[2] + off[2])
class Person:
    """One actor. Its feet stand at `at`; most packs look along +y in their own space, so `face` (default 90) is taken off the turn."""
    def __init__(self, world, name, mesh, at=(0, 0, 0), turn=0, scale=1, face=90, idle=None):
        self.w, self.name, self.face = world, name, face; m = unreal.load_asset(mesh) if isinstance(mesh, str) else mesh; self.a = world.add(name, m, at, turn - face, scale, folder="사람"); self.c = self.a.skeletal_mesh_component; self.at, self.turn, self.scale = at, turn, scale
        put(self.c, visibility_based_anim_tick_option=unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
        for k, v in dict(cast_dynamic_shadow=True, cast_inset_shadow=True, forced_lod_model=1).items():
            try: put(self.c, **{k: v})
            except Exception: pass
        if idle: self.pose(idle)
    def moved(self): return self.a      # what the motions drive
    def pose(self, anim, second=0):
        """Shown in stills of the level (a film uses play)."""
        a = unreal.load_asset(anim) if isinstance(anim, str) else anim; self.c.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE); self.c.set_editor_property("animation_data", unreal.SingleAnimationPlayData(anim_to_play=a, saved_looping=False, saved_playing=False, saved_position=float(second))); self.c.set_update_animation_in_editor(True); return self
    def lit(self, key=(95, -120, 215), rim=(-120, 95, 230), at=170, lumen=700, kelvin=4300, rim_lumen=1200, rim_kelvin=7500, soft=28, fill=0.0, tag=""):
        """The figure's own lamps, as on a film set: they walk along with it and light nothing else (lighting channel 1). Places are (ahead, right, up) in cm from its feet, at: height they aim at. A small key from the side the camera is NOT on gives the face its form; the rim behind parts it from the background. A second call with another tag gives another set, e.g. one per shot (film.show(world.things[…]))."""
        self.c and put(self.c, lighting_channels=unreal.LightingChannels(channel0=True, channel1=True, channel2=False)); out = []; rule = unreal.AttachmentRule.KEEP_RELATIVE; L = lambda p: V(-p[1] / self.scale, p[0] / self.scale, p[2] / self.scale)
        for n, p, lm, k, sz in (("키", key, lumen, kelvin, soft), ("림", rim, rim_lumen, rim_kelvin, soft * 1.6), ("채움", (key[0] * 1.3, -key[1], at), lumen * fill, 6500, soft * 5)):
            if not lm: continue
            q = unreal.MathLibrary.find_look_at_rotation(L(p), L((0, 0, at))); a = self.w.add(f"{self.name} {n}{tag}", unreal.RectLight, (0, 0, 0)); c = a.light_component; a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE); put(c, intensity_units=unreal.LightUnits.LUMENS, intensity=float(lm), source_width=float(sz), source_height=float(sz * 1.3), barn_door_angle=60.0, use_temperature=True, temperature=float(k), attenuation_radius=520.0, volumetric_scattering_intensity=0.0, lighting_channels=unreal.LightingChannels(channel0=False, channel1=True, channel2=False))
            a.attach_to_actor(self.a, "", rule, rule, rule, False); a.set_actor_relative_location(L(p), False, False); a.set_actor_relative_rotation(q, False, False); out.append(a)
        return out
    def mats(self, d):
        """{slot number: material phrase or asset}."""
        from .materials import material
        for i, m in d.items(): (self.c or self._part("SkeletalMesh")).set_material(i, material(m) if isinstance(m, str) else m)
        return self
    def play(self, film, parts, blend=.25):
        """parts: [(motion, from second, to second[, {rate: 1, start: 0}]), …] of the film; neighbours are blended over `blend` seconds (not across a cut, so play comes after the shots), motions loop when they are shorter than their time. Everything changes half a frame before a cut, where the open shutter of the new shot begins."""
        F = film.fps; soft = lambda a, b: abs(a - b) < 1e-3 and all(abs(a - c) > .6 / F for c in film.starts); tr = film.bind(self.moved()).add_track(unreal.MovieSceneSkeletalAnimationTrack); tick = lambda s: unreal.FrameNumber(round(s * F * 800))
        for i, (m, t0, t1, *o) in enumerate(parts):
            o = o[0] if o else {}; s = tr.add_section(); a = unreal.load_asset(m) if isinstance(m, str) else m; pre = blend if i and soft(parts[i - 1][2], t0) else 0; late = soft(parts[i + 1][1], t1) if i + 1 < len(parts) else False; s.set_range_seconds(t0 - pre / 2 - .5 / F, t1 + (blend / 2 if late else 0) - .5 / F)
            p = s.get_editor_property("params"); put(p, animation=a, first_loop_start_frame_offset=tick(o.get("start", 0)), force_custom_mode=True, skip_anim_notifiers=True)
            if o.get("rate", 1) != 1: v = p.get_editor_property("play_rate"); v.set_fixed_play_rate(float(o["rate"])) if hasattr(v, "set_fixed_play_rate") else unreal.MovieSceneTimeWarpExtensions.set_fixed_play_rate(v, float(o["rate"])); p.set_editor_property("play_rate", v)
            s.set_editor_property("params", p); s.set_row_index(i % 2)
            if pre: s.set_ease_in_duration(round(pre * F))
        return self
    def go(self, film, keys, points, t0, t1, speed, start=0, ground=None):
        """Along points at the speed of the walk (see stride). ground(x, y): height of uneven land."""
        p = Path([(*q, 0) if len(q) == 2 else q for q in points]); ch = keys.channels(self.a); F = film.fps; f0, f1 = round(t0 * F), round(t1 * F)
        for f in [f0 - .5, *range(f0, f1), f1 - .52]:
            q, h, _, _ = p.at(start + (f / F - t0) * speed, 60); z = ground(q[0], q[1]) if ground else q[2]; keys.write(ch, f, (q[0], q[1], z), R(yaw=h - self.face), self.name, f == f1 - .52)
        return self
    def stand(self, film, keys, at, turn, t0): keys.key(keys.channels(self.a), max(0, round(t0 * film.fps) - .5), (*at, 0, 0, turn - self.face), True); return self
MH = "/MetaHumanCharacter/Optional"; _LOOPS = MH + "/Animation/TemplateAnimations/"
FACES = {"calm": "Technical_Loops/Idle/mhc_mh001_fmn_f_idle", "anger": "Expression_Loops/AngerB/mhc_mh002_fmn_f_facialloop_angry_m_s001", "anger2": "Expression_Loops/AngerA/mhc_mh002_fmn_f_facialloop_angry_f_s001", "fear": "Expression_Loops/FearB/mhc_mh002_fmn_f_facialloop_fear_m_s001", "sad": "Expression_Loops/SadB/mhc_mh002_fmn_f_facialloop_sad_m_s001", "happy": "Expression_Loops/HappyB/ue_mh002_fmn_f_facialloop_happy_m_s001", "surprise": "Expression_Loops/SurpriseB/mhc_mh002_fmn_f_facialloop_surprise_m_s001"}      # acted by real people, 10 s and more
def human_moves():
    """Epic's own captured walks, runs and idles for MetaHuman bodies: name -> path. borrow() puts them on any other body."""
    return {d: p for d, (p, _) in motions(MH + "/Animation").items() if "_f_" not in d and "rom_face" not in d}
def human(preset="Bruce", name=None, hair=None, beard=None, mustache=None):
    """A MetaHuman of the 29 ready-made people in /MetaHumanCharacter/Optional/Presets (needs MetaHuman Creator Core Data), rigged and with fine skin: path of its blueprint. The rig and the skin come from Epic's service: the first call opens an Epic sign-in page in the user's browser, so tell the user BEFORE; then about 3 minutes, and 2 more to build."""
    n = name or preset; bp = f"/Game/People/Built/{n}/BP_{n}"
    if EAL.does_asset_exist(bp): return bp
    S = sub(unreal.MetaHumanCharacterEditorSubsystem); p = f"/Game/People/{n}"
    if not EAL.does_asset_exist(p): EAL.duplicate_asset(f"{MH}/Presets/{preset}", p)
    c = unreal.load_asset(p)
    for slot, folder, item in (("Hair", "Hair", hair), ("Beard", "Beards", beard), ("Mustache", "Mustaches", mustache)):
        if item: q = c.internal_collection.try_add_item_from_wardrobe_item(slot, unreal.load_asset(f"{MH}/Grooms/Bindings/{folder}/{item}")); c.internal_collection.default_instance.try_add_slot_selection(unreal.MetaHumanPipelineSlotSelection(slot_name=slot, selected_item=q))
    if not S.is_object_added_for_editing(c) and not S.try_add_object_to_edit(c): raise RuntimeError(f"{p} is open somewhere else")
    try:
        if not S.can_build_meta_human(c):
            S.request_auto_rigging(character=c, params=put(unreal.MetaHumanCharacterAutoRiggingRequestParams(), blocking=True, report_progress=False, rig_type=unreal.MetaHumanRigType.JOINTS_AND_BLEND_SHAPES)); S.request_texture_sources(character=c, params=put(unreal.MetaHumanCharacterTextureRequestParams(), blocking=True, report_progress=False)); EAL.save_loaded_asset(c)
        if not S.can_build_meta_human(c): raise RuntimeError("Epic's service gave no rig or skin: most likely nobody signed in. Ask the user, then call again")
        try: S.build_meta_human(character=c, params=put(unreal.MetaHumanCharacterEditorBuildParameters(), pipeline_type=unreal.MetaHumanDefaultPipelineType.CINEMATIC, pipeline_quality=unreal.MetaHumanQualityLevel.CINEMATIC, absolute_build_path="/Game/People/Built", common_folder_path="/Game/People/Common", enable_wardrobe_item_validation=False))
        except Exception as e:
            if not EAL.does_asset_exist(bp): raise
            print("built, with a complaint of the engine about an animator's control board that films do not use:", str(e)[:140])
    finally: S.remove_object_to_edit(c)
    EAL.save_directory("/Game/People", only_if_is_dirty=False); return bp
def face(look):
    """An acted expression without the actor's neck and head movements, so that it fits a head carried by another body."""
    src = _LOOPS + FACES[look] if look in FACES else look; path = f"{KIT}/Motions/Faces/{safe(src.rsplit('/', 1)[1])}"; a = asset(path)
    if not a: a = EAL.duplicate_asset(src, path); unreal.AnimationLibrary.remove_all_bone_animation(a); EAL.save_loaded_asset(a)
    return path
def turned(anim, name, looks, fps=30):
    """A copy of a motion in which the head turns: looks = [(second, degrees to the side (+ to the figure's right), degrees up), …], smooth between them. A turn of the whole head takes 1.5 to 2 s; the eyes go first (see gaze). For bodies with neck and head bones of Epic's kind."""
    X, W, L = unreal.AnimPoseExtensions, unreal.AnimPoseSpaces.WORLD, unreal.AnimPoseSpaces.LOCAL; a = unreal.load_asset(anim); path = f"{KIT}/Motions/Turned/{safe(name)}"
    if asset(path): EAL.delete_asset(path)
    b = EAL.duplicate_asset(anim if anim.count(".") == 0 else anim.split(".")[0], path); o = unreal.AnimPoseEvaluationOptions(); n = max(2, int(a.get_play_length() * fps) + 1); poses = [X.get_anim_pose_at_time(a, min(i / fps, a.get_play_length()), o) for i in range(n)]; have = [str(q) for q in X.get_bone_names(poses[0])]
    def at(t, k):
        if t <= looks[0][0]: return looks[0][k]
        for p, q in zip(looks, looks[1:]):
            if t <= q[0]: u = (t - p[0]) / max(1e-3, q[0] - p[0]); return p[k] + (q[k] - p[k]) * u * u * u * (u * (6 * u - 15) + 10)
        return looks[-1][k]
    chain = [q for q in ("neck_01", "neck_02", "head") if q in have]
    if "head" not in chain: raise RuntimeError(f"no neck and head bones of Epic's kind in {anim}: {have[:20]}")
    share = {"neck_01": .22, "neck_02": .25, "head": .53} if len(chain) == 3 else {q: 1 / len(chain) for q in chain}
    for bone in chain:
        parent = str(X.get_bone_names(poses[0])[0]) if bone == have[0] else {"neck_02": "neck_01", "head": chain[-2] if len(chain) > 1 else None}.get(bone) or next((q for q in ("spine_05", "spine_04", "spine_03") if q in have), "pelvis"); P, Q, S = [], [], []; lag = {"neck_01": .15, "neck_02": .07}.get(bone, 0)
        for i, p in enumerate(poses): t = i / fps - lag; l = X.get_bone_pose(p, bone, L); w = X.get_bone_pose(p, parent, W).rotation; k = share[bone]; r = unreal.Rotator(roll=-at(t, 2) * k, pitch=0, yaw=at(t, 1) * k).quaternion(); P.append(l.translation); Q.append(w.inversed() * r * w * l.rotation); S.append(l.scale3d)
        if not b.controller.set_bone_track_keys(bone, P, Q, S): raise RuntimeError(f"{anim}: {bone} would not turn; the motion may have another rate than {fps} pictures a second, give fps=")
    EAL.save_loaded_asset(b); return path
def gaze(look, name, eyes=((0, 0, 0),)):
    """A copy of an expression (see FACES) in which the eyes look where we want: eyes = [(second, side -1 left … 1 right of the figure, -1 down … 1 up), …]. The acted loops look about; for a look into the lens use [(0, 0, 0)]."""
    path = f"{KIT}/Motions/Faces/{safe(name)}"; A = unreal.AnimationLibrary
    if asset(path): EAL.delete_asset(path)
    a = EAL.duplicate_asset(face(look), path); T_ = [float(e[0]) for e in eyes]
    for side in "lr":
        for d, v in (("left", lambda e: max(0, -e[1])), ("right", lambda e: max(0, e[1])), ("up", lambda e: max(0, e[2])), ("down", lambda e: max(0, -e[2]))):
            n = f"ctrl_expressions_eyelook{d}{side}"
            if A.does_curve_exist(a, n, unreal.RawCurveTrackTypes.RCT_FLOAT): A.remove_curve(a, n)
            A.add_curve(a, n, unreal.RawCurveTrackTypes.RCT_FLOAT, False); A.add_float_curve_keys(a, n, T_, [float(v(e)) for e in eyes])
    EAL.save_loaded_asset(a); return path
class Human(Person):
    """A whole MetaHuman, moving, lit and acting like a Person: h = Human(w, "신사", human("Bruce"), at, turn, shirt="#0B0C10"); h.play(f, [(h.moves("AS_MH_Neutral_Stand_Idle_Loop"), 0, 6)]); h.act(f, [("calm", 0, 6)]). They come in a T-shirt and shorts; for armour or a costume put the Head on the body of a pack."""
    def __init__(self, world, name, bp, at=(0, 0, 0), turn=0, shirt=None, strands=False):
        self.w, self.name, self.face, self.scale, self.at, self.turn, self.c = world, name, 90, 1, at, turn, None; self.a = world.add(name, unreal.load_asset(bp), at, turn - 90, folder="사람")
        for c in self.a.get_components_by_class(unreal.LODSyncComponent): put(c, forced_lod=0)
        for n in [c.get_name() for c in self.a.get_components_by_class(unreal.MeshComponent)]:
            put(self._part(n), lighting_channels=unreal.LightingChannels(channel0=True, channel1=True, channel2=False))
            if not strands and isinstance(self._part(n), unreal.GroomComponent): put(self._part(n), use_cards=True)
        if shirt: self.dye("Shirt", shirt)
    def _part(self, n): return next(c for c in self.a.get_components_by_class(unreal.MeshComponent) if c.get_name() == n)
    def moved(self): return self._part("Body")
    def dye(self, part, colour):
        """Shirt or Short(s) in another colour."""
        for i in range(self._part("SkeletalMesh").get_num_materials()):
            m = self._part("SkeletalMesh").get_material(i)
            if part.lower() in m.get_name().lower():
                path = f"{MAT}/D_{safe(m.get_name())}_{key(colour, m.get_path_name())}"; d = asset(path)
                if not d: d = make(path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(d, m); [MEL.set_material_instance_vector_parameter_value(d, q, linear(colour)) for q in MEL.get_vector_parameter_names(m) if "color" in str(q).lower()]; MEL.update_material_instance(d); EAL.save_loaded_asset(d)
                self._part("SkeletalMesh").set_material(i, d)
        return self
    def moves(self, *names):
        """Epic's captured motions (see human_moves) fitted to this body: one path, or a list. Straight from the folder they belong to another body and do nothing."""
        r = borrow(self._part("Body").get_skeletal_mesh_asset(), "/MetaHumanCharacter/Body/IdentityTemplate/SKM_Body", [human_moves()[n] for n in names]); return r[0] if len(names) == 1 else r
    def pose(self, anim, second=0): put(self._part("Body"), animation_mode=unreal.AnimationMode.ANIMATION_SINGLE_NODE); put(self._part("Body"), animation_data=unreal.SingleAnimationPlayData(anim_to_play=unreal.load_asset(anim), saved_looping=False, saved_playing=False, saved_position=float(second))); self._part("Body").set_update_animation_in_editor(True); return self
    def act(self, film, parts, blend=.4):
        """parts: [(expression or path of gaze(…), from second, to second[, {start, rate}]), …]"""
        P = Person.__new__(Person); P.a, P.w, P.c = self._part("Face"), self.w, None; P.play(film, [(m if m.startswith("/") else face(m), *r) for m, *r in parts], blend); return self
class Head:
    """The head of a MetaHuman worn by the body of any pack: h = Head(person, human("Bruce"), hide=("head", "beard", …)). scale and push (ahead, right, up in cm) fit it into hood or collar. hair=False when a hood covers it; strands=True draws every single hair, which glitters in films with a bright light behind. h.play(film, [("anger", 0, 4)]) acts."""
    def __init__(self, person, bp, scale=1.0, push=(0, 0, 0), hide=("head", "face", "eye", "hair", "beard", "teeth", "mouth", "lash", "tear"), hair=True, strands=False, bone="head"):
        self.p, w = person, person.w; inv = self._nothing(); m = person.c.get_skeletal_mesh_asset() if hasattr(person.c, "get_skeletal_mesh_asset") else person.c.skeletal_mesh; self.hidden = []
        for i, x in enumerate(m.materials):
            t = (str(x.material_slot_name) + " " + (x.material_interface.get_name() if x.material_interface else "")).lower()
            if any(k in t for k in hide): person.c.set_material(i, inv); self.hidden.append(str(x.material_slot_name))
        a = self.a = w.add(person.name + " 머리", unreal.load_asset(bp), (0, 0, 0), 0, folder="사람"); f = self._part("Face"); mesh = f.get_skeletal_mesh_asset(); o = unreal.AnimPoseEvaluationOptions(); put(o, optional_skeletal_mesh=mesh); q = unreal.AnimPoseExtensions.get_bone_pose(unreal.AnimPoseExtensions.get_anim_pose_at_time(unreal.load_asset(face("calm")), 0, o), "head", unreal.AnimPoseSpaces.WORLD)
        ML = unreal.MathLibrary; r = ML.invert_transform(unreal.Transform(V(0, 0, 0), q.rotation.rotator(), V(1, 1, 1))).rotation.rotator(); at = ML.greater_greater_vector_rotator(q.translation * (-scale), r) + V(push[2], push[0], push[1])      # in the head bone's own axes: up, ahead, side
        k = unreal.AttachmentRule.KEEP_RELATIVE; a.attach_to_component(person.c, bone, k, k, k, False); a.set_actor_relative_location(at, False, False); a.set_actor_relative_rotation(r, False, False); a.set_actor_relative_scale3d(V(scale, scale, scale) * (1 / person.scale) if person.scale != 1 else V(scale, scale, scale))
        for c in a.get_components_by_class(unreal.LODSyncComponent): put(c, forced_lod=0)
        for n in [c.get_name() for c in a.get_components_by_class(unreal.MeshComponent)]:      # one change makes the engine build all parts anew: each is looked up again before it is touched
            if n in ("Body", "SkeletalMesh") or (not hair and n == "Hair"): put(self._part(n), visible=False); put(self._part(n), hidden_in_game=True)
            else: put(self._part(n), lighting_channels=unreal.LightingChannels(channel0=True, channel1=True, channel2=False))
            if not strands and isinstance(self._part(n), unreal.GroomComponent): put(self._part(n), use_cards=True)
        self.look("calm")
    def _part(self, n): return next(c for c in self.a.get_components_by_class(unreal.MeshComponent) if c.get_name() == n)
    @staticmethod
    def _nothing():
        m = asset(MAT + "/M_Nothing")
        if m: return m
        from .materials import Graph
        g = Graph("M_Nothing", blend_mode=unreal.BlendMode.BLEND_MASKED); g.out(g.node("Constant", r=0.0), "OPACITY_MASK"); m = g.done(); MEL.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH); EAL.save_loaded_asset(m); return m
    def look(self, name, second=1):
        """For stills."""
        put(self._part("Face"), animation_mode=unreal.AnimationMode.ANIMATION_SINGLE_NODE); put(self._part("Face"), animation_data=unreal.SingleAnimationPlayData(anim_to_play=unreal.load_asset(face(name)), saved_looping=False, saved_playing=False, saved_position=float(second))); self._part("Face").set_update_animation_in_editor(True); return self
    def play(self, film, parts, blend=.4):
        """parts: [(expression, from second, to second[, {start, rate}]), …]"""
        P = Person.__new__(Person); P.a, P.w, P.c = self._part("Face"), self.p.w, None; P.play(film, [(m if m.startswith("/") else face(m), *r) for m, *r in parts], blend); return self
