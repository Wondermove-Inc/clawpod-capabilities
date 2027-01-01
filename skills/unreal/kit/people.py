"""People, creatures and animals out of a pack, moved by the pack's own motions: which motions there are, how fast a walk really goes, and one clean track per actor in a film."""
from .base import *
from .drive import Keys, Path
import random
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
    """Motions made for one body put on another: borrow(knight mesh, mannequin mesh, [paths]) -> paths of the copies. The engine finds the bones of both itself; two-legged bodies of any pack. Every pack has a folder of its own: rigs shared between packs were overwritten by the next one, and the feet of the first then slid."""
    L = lambda x: unreal.load_asset(x) if isinstance(x, str) else x; t, s = L(target), L(source); f = folder or f"{KIT}/Motions/{t.get_name()}/{s.get_name()}_{key(s.get_path_name())[:6]}"; n = f"RTG_{s.get_name()}_{t.get_name()}"; r = asset(f"{f}/{n}"); r = r if r and unreal.IKRetargeterController.get_controller(r).get_num_retarget_ops() else None      # one left empty by a try that failed does not count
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
def still_hair(groom):
    """Hair that keeps its cut: its physics blows it about like a storm at every cut and jump of a film."""
    q = groom.simulation_settings; v = q.get_editor_property("solver_settings"); put(v, enable_simulation=False); put(q, override_settings=True); q.set_editor_property("solver_settings", v); put(groom, simulation_settings=q)
def dye_hair(who, melanin=.85, redness=.25, white=0.0):
    """Hair, brows and beard of a Human, Head or Dressed: melanin 0 white … .4 blond … .7 brown … 1 black. Fair hair turns silver under a strong light from behind."""
    h = getattr(who, "head", who); M = unreal.MaterialEditingLibrary
    for n in [c.get_name() for c in h.a.get_components_by_class(unreal.GroomComponent)]:
        if n in ("Fuzz", "Eyelashes"): continue
        for i in range(h._part(n).get_num_materials()):
            m = h._part(n).get_material(i)
            if not isinstance(m, unreal.MaterialInstanceConstant): continue
            path = f"{MAT}/H_{safe(m.get_name())[:60]}_{key(m.get_path_name(), melanin, redness, white)}"; d = asset(path)
            if not d:
                d = make(path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); M.set_material_instance_parent(d, m)
                for q in [str(x) for x in M.get_scalar_parameter_names(m)]:
                    v = melanin if q in ("hairMelanin", "OmbreMelanin", "RegionMelanin", "HighlightsMelanin") else redness if q in ("hairRedness", "OmbreRedness", "RegionRedness", "HighlightsRedness") else white if q == "WhiteAmount" else None
                    if v is not None: M.set_material_instance_scalar_parameter_value(d, q, float(v))
                M.update_material_instance(d); EAL.save_loaded_asset(d)
            h._part(n).set_material(i, d)
    return who
def _pose(mesh=None):
    """Bone lengths of the given body instead of the skeleton's own; the two can differ by a head."""
    o = unreal.AnimPoseEvaluationOptions(); mesh and put(o, optional_skeletal_mesh=mesh); return o
def spot(anim, second, bone="head", face=90, scale=1, off=(0, 0, 0), mesh=None):
    """Where a part of the body is in a motion: (ahead, right, up) in cm from its feet. Aim and focus close-ups with it; a pose can carry the head half a metre away. off: a point beside the bone in the bone's own axes; on heads of Epic's skeleton (up, ahead, side), so eyes are about (6, 13, ±4)."""
    a = unreal.load_asset(anim) if isinstance(anim, str) else anim; X = unreal.AnimPoseExtensions; L = a.get_play_length(); t = X.get_bone_pose(X.get_anim_pose_at_time(a, second % L if L > .1 else 0, _pose(mesh)), bone, unreal.AnimPoseSpaces.WORLD).transform_location(V(off)); q = math.radians(-face); return ((t.x * math.cos(q) - t.y * math.sin(q)) * scale, (t.x * math.sin(q) + t.y * math.cos(q)) * scale, t.z * scale)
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
    def lit(self, key=(95, -120, 215), rim=(-120, 95, 230), at=170, lumen=700, kelvin=4300, rim_lumen=1200, rim_kelvin=7500, soft=28, fill=0.0, tag="", shine=1.0):
        """The figure's own lamps, as on a film set: they walk along with it and light nothing else (lighting channel 1). Places are (ahead, right, up) in cm from its feet, at: height they aim at. A small key from the side the camera is NOT on gives the face its form; the rim behind parts it from the background. A second call with another tag gives another set, e.g. one per shot (film.show(world.things[…]))."""
        self.c and put(self.c, lighting_channels=unreal.LightingChannels(channel0=True, channel1=True, channel2=False)); out = []; rule = unreal.AttachmentRule.KEEP_RELATIVE; L = lambda p: V(-p[1] / self.scale, p[0] / self.scale, p[2] / self.scale)
        for n, p, lm, k, sz in (("키", key, lumen, kelvin, soft), ("림", rim, rim_lumen, rim_kelvin, soft * 1.6), ("채움", (key[0] * 1.3, -key[1], at), lumen * fill, 6500, soft * 5)):
            if not lm: continue
            q = unreal.MathLibrary.find_look_at_rotation(L(p), L((0, 0, at))); a = self.w.add(f"{self.name} {n}{tag}", unreal.RectLight, (0, 0, 0)); c = a.light_component; a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE); put(c, intensity_units=unreal.LightUnits.LUMENS, intensity=float(lm), source_width=float(sz), source_height=float(sz * 1.3), barn_door_angle=60.0, use_temperature=True, temperature=float(k), attenuation_radius=520.0, volumetric_scattering_intensity=0.0, specular_scale=float(shine if n == "키" else 1), lighting_channels=unreal.LightingChannels(channel0=False, channel1=True, channel2=False))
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
def human(preset="Bruce", name=None, hair=None, beard=None, mustache=None, outfit=None):
    """A MetaHuman of the 29 ready-made people in /MetaHumanCharacter/Optional/Presets (needs MetaHuman Creator Core Data), rigged and with fine skin: path of its blueprint. The rig and the skin come from Epic's service: the first call opens an Epic sign-in page in the user's browser, so tell the user BEFORE; then about 3 minutes, and 2 more to build. outfit: wardrobe item of clothes made for MetaHumans (Fab format "metahuman"; it arrives as /Game/Fab/MetaHuman/WI_…), worn instead of T-shirt and shorts."""
    n = name or "_".join([preset] + [safe(x.rsplit("/", 1)[-1])[-24:] for x in (hair, beard, mustache, outfit) if x]); bp = f"/Game/People/Built/{n}/BP_{n}"
    if EAL.does_asset_exist(bp): return bp
    S = sub(unreal.MetaHumanCharacterEditorSubsystem); p = f"/Game/People/{n}"
    if not EAL.does_asset_exist(p): EAL.duplicate_asset(next((x for x in EAL.list_assets("/Game/People", recursive=False) if x.rsplit(".", 1)[-1] == preset), f"{MH}/Presets/{preset}").split(".")[0], p)      # one that has its rig already saves the way to Epic's service
    c = unreal.load_asset(p)
    for slot, folder, item in (("Hair", "Hair", hair), ("Beard", "Beards", beard), ("Mustache", "Mustaches", mustache), ("Outfits", "", outfit)):
        if item: q = c.internal_collection.try_add_item_from_wardrobe_item(slot, unreal.load_asset(item if item.startswith("/") else f"{MH}/Grooms/Bindings/{folder}/{item}")); c.internal_collection.default_instance.set_single_slot_selection(slot, q)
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
    try: EAL.save_directory("/Game/People", only_if_is_dirty=False)
    except Exception as e: print("saved, with a complaint of the engine about a face control board that films do not use:", str(e)[:120])
    return bp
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
def _between(a, b):
    """Shortest turn from direction a to direction b."""
    a, b = a.normal(), b.normal(); c = a.cross(b); q = unreal.Quat(c.x, c.y, c.z, 1 + a.dot(b)); return q.normalized() if abs(a.dot(b) + 1) > 1e-5 else unreal.Quat(0, 0, 1, 0)
def carry(film, keys, actor, at, t0, t1, swing=3.0, pace=1.9):
    """Something hanging from a hand through a shot: at(t) gives the place of the grip for second t of the shot; it swings a little as it would. The actor's own origin should be its handle."""
    ch = keys.channels(actor); F = film.fps; f0, f1 = round(t0 * F), round(t1 * F); actor.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    for f in [f0 - .5, *range(f0, f1), f1 - .52]: t = f / F; keys.write(ch, max(0, f), at(t - t0), R(math.sin(t * pace * 2) * swing, 20 + math.sin(t * .7) * 8, math.sin(t * pace * 2 + 1.1) * swing * .7), actor.get_actor_label() + str(f0), f == f1 - .52)
def _about(axis, degrees): s = math.sin(math.radians(degrees) / 2); return unreal.Quat(axis.x * s, axis.y * s, axis.z * s, math.cos(math.radians(degrees) / 2))
def reaching(anim, name, hands, fps=30, grip=(), palm=(0, 0, -1), mesh=None):
    """A copy of a motion in which a hand is held somewhere while the rest goes on: a lantern raised, a hand on a wall, on a door, on a mouth. hands = {"r": [(second, ahead, right, up), …]} in cm from the feet (measure with spot(…, "hand_r")); smooth between them; an entry (second, None) means as in the motion. The elbow hangs down and out. grip=("r",) closes the fingers round a handle; palm: where the palm looks (ahead, right, up), None leaves it. For bodies with Epic's bone names."""
    X, W, L = unreal.AnimPoseExtensions, unreal.AnimPoseSpaces.WORLD, unreal.AnimPoseSpaces.LOCAL; src = unreal.load_asset(anim); path = f"{KIT}/Motions/Reaching/{safe(name)}"
    if asset(path): EAL.delete_asset(path)
    b = EAL.duplicate_asset(anim.split(".")[0], path); o = _pose(mesh); n = max(2, int(src.get_play_length() * fps) + 1); poses = [X.get_anim_pose_at_time(src, min(i / fps, src.get_play_length()), o) for i in range(n)]; chest = "spine_04" if "spine_04" in [str(x) for x in X.get_bone_names(poses[0])] else "spine_03"; S0 = X.get_bone_pose(poses[0], chest, W).translation
    ease = lambda u: u * u * u * (u * (6 * u - 15) + 10); fingers = [f"{f}_{j:02d}" for f in ("index", "middle", "ring", "pinky") for j in (1, 2, 3)]
    for side, keys in hands.items():
        U, E_, H = (f"{x}_{side}" for x in ("upperarm", "lowerarm", "hand")); out = {U: [], E_: [], H: []}; pos = {k: [] for k in out}
        def want(t):
            """(weight, point)"""
            k = [(q[0], 0 if q[1] is None else 1, None if q[1] is None else V(-q[2], q[1], q[3])) for q in keys]
            if t <= k[0][0]: return k[0][1], k[0][2]
            for p, q in zip(k, k[1:]):
                if t <= q[0]: u = ease((t - p[0]) / max(1e-3, q[0] - p[0])); return p[1] + (q[1] - p[1]) * u, p[2] + (q[2] - p[2]) * u if p[2] and q[2] else p[2] or q[2]
            return k[-1][1], k[-1][2]
        for i, p in enumerate(poses):
            u, e, h = (X.get_bone_pose(p, x, W) for x in (U, E_, H)); w, g = want(i / fps); par = X.get_bone_pose(p, f"clavicle_{side}", W).rotation
            if w > 0 and g:
                a = u.translation; sway = (X.get_bone_pose(p, chest, W).translation - S0) * .8; t = h.translation + (g + V(sway.x, sway.y, sway.z) - h.translation) * w; l1, l2 = (e.translation - a).length(), (h.translation - e.translation).length(); d = t - a; r = min(max(d.length(), abs(l1 - l2) + 1), (l1 + l2) * .995); d = d.normal(); t = a + d * r
                pole = (e.translation - a).normal() * (1 - w) + V(-.35 if side == "r" else .35, -.25, -1) * w; pole = (pole - d * pole.dot(d)).normal(); c = (l1 * l1 + r * r - l2 * l2) / (2 * l1 * r); el = a + d * (l1 * c) + pole * (l1 * math.sqrt(max(0, 1 - c * c)))
                r1 = _between(e.translation - a, el - a); r2 = _between(r1.rotate_vector(h.translation - e.translation), t - el) * r1; qu, qe, qh = r1 * u.rotation, r2 * e.rotation, r2 * h.rotation
                if palm:      # the forearm carries half of the turn, as in life
                    x = qh.get_axis_x(); y = qh.get_axis_y(); g = V(-palm[1], palm[0], palm[2]); g = g - x * g.dot(x); turn = math.degrees(math.atan2(y.cross(g).dot(x), y.dot(g))) * w; qh = _about(x, turn) * qh; qe = _about(qe.get_axis_x(), turn * .5) * qe
            else: qu, qe, qh = u.rotation, e.rotation, h.rotation
            for k, q, pq in ((U, qu, par), (E_, qe, qu), (H, qh, qe)): out[k].append(pq.inversed() * q); pos[k].append(X.get_bone_pose(p, k, L).translation)
        for k in out:
            if not b.controller.set_bone_track_keys(k, pos[k], out[k], [V(1, 1, 1)] * n): raise RuntimeError(f"{anim}: {k} could not be moved; the motion may have another rate than {fps} pictures a second, give fps=")
        if side in grip:
            for f in fingers:
                k = f"{f}_{side}"
                if k not in [str(x) for x in X.get_bone_names(poses[0])]: continue
                l = [X.get_bone_pose(p, k, L) for p in poses]; q = unreal.Rotator(roll=0, pitch=0, yaw=GRIP[int(f[-1]) - 1]).quaternion(); b.controller.set_bone_track_keys(k, [x.translation for x in l], [l[0].rotation * q] * n, [V(1, 1, 1)] * n)
    EAL.save_loaded_asset(b); return path
GRIP = (-55, -70, -45)      # how far the three joints of a finger close round a handle, in degrees
def gaze(look, name, eyes=((0, 0, 0),), more=None):
    """A copy of an expression (see FACES) in which the eyes look where we want: eyes = [(second, side -1 left … 1 right of the figure, -1 down … 1 up), …]. The acted loops look about; for a look into the lens use [(0, 0, 0)]. more: small changes laid over the acting, {part of the face: [(second, 0 … 1), …]}, e.g. {"eyewiden": [(2, 0), (2.3, .4)], "browraisein": [(2, 0), (2.4, .35)], "jawopen": …}: over a calm face they tell more than a whole acted fear, which close by looks like a grimace."""
    path = f"{KIT}/Motions/Faces/{safe(name)}"; A = unreal.AnimationLibrary
    if asset(path): EAL.delete_asset(path)
    a = EAL.duplicate_asset(face(look), path); T_ = [float(e[0]) for e in eyes]
    for side in "lr":
        for d, v in (("left", lambda e: max(0, -e[1])), ("right", lambda e: max(0, e[1])), ("up", lambda e: max(0, e[2])), ("down", lambda e: max(0, -e[2]))):
            n = f"ctrl_expressions_eyelook{d}{side}"
            if A.does_curve_exist(a, n, unreal.RawCurveTrackTypes.RCT_FLOAT): A.remove_curve(a, n)
            A.add_curve(a, n, unreal.RawCurveTrackTypes.RCT_FLOAT, False); A.add_float_curve_keys(a, n, T_, [float(v(e)) for e in eyes])
    have = [str(x) for x in A.get_animation_curve_names(a, unreal.RawCurveTrackTypes.RCT_FLOAT)]; low = {h.lower(): h for h in have}
    for part, keys in (more or {}).items():
        for n in [x for x in (f"ctrl_expressions_{part}", f"ctrl_expressions_{part}l", f"ctrl_expressions_{part}r") if x in low] or [f"ctrl_expressions_{part}l", f"ctrl_expressions_{part}r"]:
            base = 0.0
            if n in low: v_ = list(A.get_float_keys(a, low[n])[1]); base = sum(v_) / max(1, len(v_)); A.remove_curve(a, low[n])
            A.add_curve(a, n, unreal.RawCurveTrackTypes.RCT_FLOAT, False); A.add_float_curve_keys(a, n, [float(k[0]) for k in keys], [min(1.0, base + float(k[1])) for k in keys])
    EAL.save_loaded_asset(a); return path
def headless(mesh, slot, above, wide=60):
    """A copy of a body without its own head, where head and hands share one material and cannot be hidden by it: removes what belongs to that material slot and lies higher than `above` cm and nearer than `wide` cm to the middle. Going down to the waist (above=95, wide=36) also takes away the chest that would show through a jacket; hands stay."""
    m = unreal.load_asset(mesh) if isinstance(mesh, str) else mesh; path = f"{KIT}/Clothes/{safe(m.get_name())}_headless_{key(slot, above, wide)}"
    if asset(path): return path
    i = next(j for j, x in enumerate(m.materials) if str(x.material_slot_name) == slot); k = EAL.duplicate_asset(m.get_path_name().split(".")[0], path)
    try: return _cut_head(m, k, i, above, wide, path)
    except Exception: EAL.delete_asset(path); raise      # a copy that still has its head must not be taken for finished next time
def _cut_head(m, k, i, above, wide, path):
    A, Q = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshSelection; d = unreal.DynamicMesh(); A.copy_mesh_from_skeletal_mesh(m, d, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    T3 = unreal.GeometryScriptMeshSelectionType.TRIANGLES; pick = lambda r: next(x for x in (r if isinstance(r, tuple) else (r,)) if isinstance(x, unreal.GeometryScriptMeshSelection)); a = pick(Q.select_mesh_elements_by_material_id(d, i, T3)); b = pick(Q.select_mesh_elements_in_box(d, unreal.Box(V(-wide, -60, above), V(wide, 60, 400)), T3))
    both = pick(Q.combine_mesh_selections(a, b, unreal.GeometryScriptCombineSelectionMode.INTERSECTION)); unreal.GeometryScript_MeshEdits.delete_selected_triangles_from_mesh(d, both); q = unreal.GeometryScriptCopyMeshToAssetOptions(); put(q, enable_recompute_normals=False, enable_recompute_tangents=True, emit_transaction=False); A.copy_mesh_to_skeletal_mesh(d, k, q, unreal.GeometryScriptMeshWriteLOD()); EAL.save_loaded_asset(k); return path
def clothe(mesh, garment, name, mat="fabric #2A2622 rough", keep=None, scale=1.0, push=(0, 0, 0), torn=0, seed=2, hem=None, wind=0):
    """A body that wears a garment made as a plain model (cloak, shroud, skirt, scarf): the cloth is laid over the body in its resting pose and follows the nearest bones. keep: material slots of the model that are cloth, when it comes on a dummy; scale and push (ahead, right, up in cm) fit it; torn: cm from the hem upwards that hang in rags; hem: height in cm where the cloth is cut off first, so that legs and stride can be read; wind: cm the hem is blown back behind the body, in folds. A hood or a shroud gives a creature the outline a naked body never has."""
    L = lambda x: unreal.load_asset(x) if isinstance(x, str) else x; m, g = L(mesh), L(garment); path = f"{KIT}/Clothes/{safe(name)}"; A, Mt, Q, Ls = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_Materials, unreal.GeometryScript_MeshQueries, unreal.GeometryScript_List
    if asset(path): EAL.delete_asset(path)
    k = EAL.duplicate_asset(m.get_path_name().split(".")[0], path); body, cloth = unreal.DynamicMesh(), unreal.DynamicMesh(); A.copy_mesh_from_skeletal_mesh(m, body, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD()); A.copy_mesh_from_static_mesh(g, cloth, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    for i in range(len(g.static_materials)):
        if keep is not None and i not in keep: Mt.delete_triangles_by_material_id(cloth, i)
    n = len(m.materials); unreal.GeometryScript_MeshTransforms.transform_mesh(cloth, unreal.Transform(V(-push[1], push[0], push[2]), R(), V(scale, scale, scale) if isinstance(scale, (int, float)) else V(scale))); pick = lambda r, c: next(x for x in (r if isinstance(r, tuple) else (r,)) if isinstance(x, c))
    if torn or hem:
        P = list(Ls.convert_vector_list_to_array(pick(Q.get_all_vertex_positions(cloth, False), unreal.GeometryScriptVectorList))); T_ = list(Ls.convert_triangle_list_to_array(pick(Q.get_all_triangle_indices(cloth, False), unreal.GeometryScriptTriangleList))); low = hem or min(p.z for p in P if p.z or p.x); torn = torn or 1; from .land import noise2; bad = []
        for i, t in enumerate(T_):
            if min(t.x, t.y, t.z) < 0: continue
            p = (P[t.x] + P[t.y] + P[t.z]) / 3; a = math.atan2(p.y, p.x) * 60; h = (p.z - low) / torn
            if hem and h < 0: bad.append(i); continue
            if h < 1 and noise2(a / 7, p.z / 38, seed) * .75 + noise2(a / 2.2, p.z / 60, seed + 4) * .45 > .32 + h * .85: bad.append(i)
        sel = pick(unreal.GeometryScript_MeshSelection.convert_index_array_to_mesh_selection(cloth, bad, unreal.GeometryScriptMeshSelectionType.TRIANGLES), unreal.GeometryScriptMeshSelection); bad and unreal.GeometryScript_MeshEdits.delete_selected_triangles_from_mesh(cloth, sel)
    if wind:      # nothing below the shoulders hangs straight: further back and up the lower and the further from the body
        P = list(Ls.convert_vector_list_to_array(pick(Q.get_all_vertex_positions(cloth, False), unreal.GeometryScriptVectorList))); zs = [p.z for p in P if p.z or p.x]; top, low = min(150.0, max(zs)), min(zs); r = random.Random(seed); f1, f2 = r.uniform(0, 6), r.uniform(0, 6); out = []
        for p in P:
            t = max(0.0, min(1.0, (top - p.z) / max(1.0, top - low))) * max(0.0, min(1.0, (6 - p.y) / 16)); q = t ** 1.6; out.append(V(p.x + wind * .16 * q * math.sin(p.z * .09 + f1), p.y - wind * q * (1 + .22 * math.sin(p.x * .16 + p.z * .05 + f2)), p.z + wind * .42 * q * (1 + .35 * math.sin(p.x * .13 + f1))))
        unreal.GeometryScript_MeshEdits.set_all_mesh_vertex_positions(cloth, Ls.convert_array_to_vector_list(out)); unreal.GeometryScript_Normals.recompute_normals(cloth, unreal.GeometryScriptCalculateNormalsOptions())
    Mt.enable_material_i_ds(cloth); [Mt.remap_material_i_ds(cloth, i, 900) for i in range(len(g.static_materials))]; Mt.remap_material_i_ds(cloth, 900, n); unreal.GeometryScript_BoneWeights.transfer_bone_weights_from_mesh(body, cloth); unreal.GeometryScript_MeshEdits.append_mesh(body, cloth, unreal.Transform())
    from .materials import material
    q = unreal.GeometryScriptCopyMeshToAssetOptions(); put(q, enable_recompute_normals=False, enable_recompute_tangents=True, emit_transaction=False, replace_materials=True, new_materials=[x.material_interface for x in m.materials] + [material(mat)], new_material_slot_names=[x.material_slot_name for x in m.materials] + ["Garment"]); A.copy_mesh_to_skeletal_mesh(body, k, q, unreal.GeometryScriptMeshWriteLOD()); EAL.save_loaded_asset(k); return path
def loosen(mesh, name, parts, seed=3):
    """A copy of a garment that no longer clings to the body: parts = {material slot: {out: cm away from the body, fold: depth of the folds in cm, long: cm added at the hem, move: f(x, y, z) -> (x, y, z) cm, for one place only, e.g. a jacket front that must cover the chest of a MetaHuman's head (y is ahead)}}. Clothes made for games are often painted on; judges see that before anything else. Put it on with h.wear(copy)."""
    m = unreal.load_asset(mesh) if isinstance(mesh, str) else mesh; path = f"{KIT}/Clothes/{safe(name)}"; A, Q, L_ = unreal.GeometryScript_AssetUtils, unreal.GeometryScript_MeshQueries, unreal.GeometryScript_List
    if asset(path): EAL.delete_asset(path)
    k = EAL.duplicate_asset(m.get_path_name().split(".")[0], path); d = unreal.DynamicMesh(); A.copy_mesh_from_skeletal_mesh(m, d, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    vec = lambda r: list(L_.convert_vector_list_to_array(next(x for x in (r if isinstance(r, tuple) else (r,)) if isinstance(x, unreal.GeometryScriptVectorList)))); P = vec(Q.get_all_vertex_positions(d, False)); N = vec(unreal.GeometryScript_Normals.get_mesh_per_vertex_normals(d)); sel = lambda i: next(x for x in unreal.GeometryScript_MeshSelection.select_mesh_elements_by_material_id(d, i, unreal.GeometryScriptMeshSelectionType.VERTICES) if isinstance(x, unreal.GeometryScriptMeshSelection))
    at = {}      # both sides of a seam move as one, or it opens
    for j, p in enumerate(P): at.setdefault((round(p.x, 1), round(p.y, 1), round(p.z, 1)), []).append(j)
    for q in at.values():
        if len(q) > 1: n = V(sum(N[j].x for j in q), sum(N[j].y for j in q), sum(N[j].z for j in q)).normal(); [N.__setitem__(j, n) for j in q]
    r = random.Random(seed); w = [(r.uniform(.8, 1.2), r.uniform(0, 6.3)) for _ in range(9)]
    def crease(p):
        """Sharp ridges, soft valleys, bent by a slower wave: cloth, not water."""
        bend = 1.9 * math.sin(p.x * .11 + p.z * .07 + w[0][1]) + 1.4 * math.sin(p.y * .13 - p.z * .05 + w[1][1]); a = math.sin((p.z * .55 + p.x * .16) * w[2][0] + bend + w[2][1]); b = math.sin((p.z * .31 - p.x * .42 + p.y * .2) * w[3][0] - bend * 1.3 + w[3][1]); return (1 - abs(a)) ** 2 * .65 + (1 - abs(b)) ** 2 * .55 - .3
    for i, o in parts.items():
        s_ = sel(i); ids = list(unreal.GeometryScript_MeshSelection.convert_mesh_selection_to_index_array(d, s_)[1] if isinstance(unreal.GeometryScript_MeshSelection.convert_mesh_selection_to_index_array(d, s_), tuple) else []); ids = [int(x) for x in (ids if ids else [])] or range(len(P)); low = min(P[j].z for j in ids); body = [j for j in ids if abs(P[j].x) < 30]; low = min(P[j].z for j in body) if body else low; far = float(o.get("long", 0)); move = [V(0, 0, 0)] * len(P)
        for j in ids:
            p, n = P[j], N[j]; t = max(0, min(1, 1 - (p.z - low) / 24)) if far and abs(p.x) < 30 else 0; t = t * t * (3 - 2 * t); out = o.get("out", 0.0 if "move" in o else 1.0) * (1 + 1.6 * t) + o.get("fold", 0) * crease(p); m_ = o["move"](p.x, p.y, p.z) if "move" in o else (0, 0, 0); move[j] = V(n.x * out + m_[0], n.y * out + m_[1], n.z * out * .5 - far * t + m_[2])
        unreal.GeometryScript_MeshDeformers.apply_displace_from_per_vertex_vectors(d, s_, L_.convert_array_to_vector_list(move), 1.0)
    unreal.GeometryScript_Normals.recompute_normals(d, unreal.GeometryScriptCalculateNormalsOptions()); q = unreal.GeometryScriptCopyMeshToAssetOptions(); put(q, enable_recompute_normals=False, enable_recompute_tangents=True, emit_transaction=False); A.copy_mesh_to_skeletal_mesh(d, k, q, unreal.GeometryScriptMeshWriteLOD()); EAL.save_loaded_asset(k); return path
class Human(Person):
    """A whole MetaHuman, moving, lit and acting like a Person: h = Human(w, "신사", human("Bruce"), at, turn, shirt="#0B0C10"); h.play(f, [(h.moves("AS_MH_Neutral_Stand_Idle_Loop"), 0, 6)]); h.act(f, [("calm", 0, 6)]). They come in a T-shirt and shorts; for armour or a costume put the Head on the body of a pack."""
    def __init__(self, world, name, bp, at=(0, 0, 0), turn=0, shirt=None, strands=False):
        self.w, self.name, self.face, self.scale, self.at, self.turn, self.c = world, name, 90, 1, at, turn, None; self.a = world.add(name, unreal.load_asset(bp), at, turn - 90, folder="사람")
        for c in self.a.get_components_by_class(unreal.LODSyncComponent): put(c, forced_lod=0)
        for n in [c.get_name() for c in self.a.get_components_by_class(unreal.MeshComponent)]:
            put(self._part(n), lighting_channels=unreal.LightingChannels(channel0=True, channel1=True, channel2=False))
            if isinstance(self._part(n), unreal.GroomComponent): still_hair(self._part(n)); strands or put(self._part(n), use_cards=True)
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
    def wear(self, mesh):
        """Another garment of the same skeleton, e.g. what loosen() made."""
        p = self._part("SkeletalMesh"); p.set_skinned_asset_and_update(unreal.load_asset(mesh)) if hasattr(p, "set_skinned_asset_and_update") else p.set_skeletal_mesh_asset(unreal.load_asset(mesh)); return self
    def moves(self, *names):
        """Epic's captured motions (see human_moves) fitted to this body: one path, or a list. Straight from the folder they belong to another body and do nothing."""
        r = borrow(self._part("Body").get_skeletal_mesh_asset(), "/MetaHumanCharacter/Body/IdentityTemplate/SKM_Body", [human_moves()[n] for n in names]); return r[0] if len(names) == 1 else r
    def spot(self, anim, second, bone="head", off=(0, 0, 0)):
        """spot() measured on this very body."""
        return spot(anim, second, bone, off=off, mesh=self._part("Body").get_skeletal_mesh_asset())
    def reaching(self, anim, name, hands, **k):
        """reaching() for this very body."""
        return reaching(anim, name, hands, mesh=self._part("Body").get_skeletal_mesh_asset(), **k)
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
            if isinstance(self._part(n), unreal.GroomComponent): still_hair(self._part(n)); strands or put(self._part(n), use_cards=True)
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

class Dressed(Person):
    """The clothed body of a pack with a MetaHuman's head, used like a Human: moves(), spot(), reaching(), play(), act(), lit(). Backpack, leather and thick cloth of a good pack beat anything painted on a MetaHuman's own body: h = Dressed(w, "생존자", mesh, human("Orlando"), at, turn, scale=.97, push=(0, 0, 1))."""
    def __init__(self, world, name, mesh, bp, at=(0, 0, 0), turn=0, scale=1, strands=True, head=.95, push=(0, 0, 0), **k): Person.__init__(self, world, name, mesh, at, turn, scale); self.head = Head(self, bp, head, push, strands=strands, **k)
    def moves(self, *names): m = self.c.get_skeletal_mesh_asset(); r = borrow(m, "/MetaHumanCharacter/Body/IdentityTemplate/SKM_Body", [human_moves()[n] for n in names]); return r[0] if len(names) == 1 else r
    def spot(self, anim, second, bone="head", off=(0, 0, 0)): return spot(anim, second, bone, scale=self.scale, off=off, mesh=self.c.get_skeletal_mesh_asset())
    def reaching(self, anim, name, hands, **k): return reaching(anim, name, {s: [(q[0], *[v / self.scale for v in q[1:]]) if q[1] is not None else q for q in v_] for s, v_ in hands.items()}, mesh=self.c.get_skeletal_mesh_asset(), **k)
    def act(self, film, parts, blend=.4): self.head.play(film, parts, blend); return self
