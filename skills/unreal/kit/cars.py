"""City Sample cars (Epic, Unreal only) with the automotive Substrate materials: one call, every part on its place, wheels that can turn."""
from .base import *
from .materials import picture
S = "/Game/SubstrateMaterials/Materials/"; C = "/Game/CitySampleVehicles/"
_mats = {}
def mi(name):
    """A material of the automotive pack by the end of its name."""
    pick = lambda: next((v for n, v in _mats.items() if n == name), None) or next((v for n, v in _mats.items() if name.lower() in n.lower() and not n.startswith("MTP_") and "Emissive" not in n), None); k = pick()
    if not k:      # looked at afresh: the pack may have arrived since
        for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(S[:-1], recursive=True):
            if str(a.asset_class_path.asset_name) == "MaterialInstanceConstant": _mats[str(a.asset_name)] = a
        k = pick()
    if not k: raise RuntimeError("no automotive material " + name)
    return k.get_asset()
def variant(base, name, num=None, col=None):
    """An own version of a pack material with other numbers; the pack stays as it is."""
    path = f"{MAT}/V_{safe(name)}_{key(base, num, col)}"; m = asset(path)
    if not m:
        m = make(path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(m, mi(base))
        for k, v in (num or {}).items(): MEL.set_material_instance_scalar_parameter_value(m, k, float(v))
        for k, v in (col or {}).items(): MEL.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(*v))
        MEL.update_material_instance(m); EAL.save_loaded_asset(m)
    return m
def glass(through=.7): return variant("MI_Windshield_VLT_70_Lumen", "glass", col={"Transmittance Tint": (through * .96, through, through * .99, 1)})
def lamp(nits): return variant("MI_LightHousing_On", "lamp", {"Luminance": nits, "Use Dust": 0}) if nits else mi("MI_Aluminum_ReflectorBack_1_Mid")
class Car:
    """Car(world, 'red', kind='06', at, turn, paint='MI_Paint_Solid_Candy_Red', tint=.12). The pack's own materials stay (its lamps have reflectors and lenses); only paint and side glass change. looks: {slot name: material name or material}. Parts hang on one body actor; body moves everything.
    kind: 02 estate, 05 crossover, 06 coupé, 07 saloon, 12 taxi, 13 police. A plate with an own text: plate='12가 3456'-like picture file, or None for a blank one."""
    def __init__(self, w, name, kind="06", at=(0, 0, 0), turn=0, paint="MI_Paint_Metallic_Candy_Blue", looks=None, tint=.12, plate="own"):
        self.w, self.name = w, name; d = f"{C}vehicle{kind}_Car/Mesh/"; have = {p.rsplit("/", 1)[1].split(".")[0]: p for p in EAL.list_assets(d)}; pick = lambda k: next((unreal.load_asset(p) for n, p in have.items() if n.startswith(k)), None)
        self.body = w.add(name, unreal.StaticMeshActor, at, turn); self.parts = [self.body]; bc = self.body.static_mesh_component; bc.set_mobility(unreal.ComponentMobility.MOVABLE); bc.set_static_mesh(unreal.load_asset(d + f"SM_vehCar_vehicle{kind}_No_Wheel")); looks = {"veh_carPaint": paint, **({"veh_window": glass(tint), "veh_windshield": glass(min(.75, tint * 2.2))} if tint else {}), **({} if plate == "own" else {"veh_licensePlate": "MI_Plastic_Black_Satin_OPBR" if plate is None else picture(plate, 0)}), **(looks or {})}
        rule = unreal.AttachmentRule.KEEP_RELATIVE
        def child(n, mesh, off=(0, 0, 0), parent=None):
            a = w.add(f"{name} {n}", unreal.StaticMeshActor, at); k = a.static_mesh_component; k.set_mobility(unreal.ComponentMobility.MOVABLE); k.set_static_mesh(mesh); a.attach_to_actor(parent or self.body, "", rule, rule, rule, False); a.set_actor_relative_location(V(off), False, False); a.set_actor_relative_rotation(R(), False, False); self.parts.append(a); return a
        child("유리", pick("SM_All_Trans")); self.wheels = {}
        for q in ("L", "R"):
            p = pick(f"SM_Brake_Pad_{q}")
            if p: child("브레이크" + q, p)
        for ax in ("Front", "Rear"):
            for q in ("L", "R"):
                m = pick(f"SM_Wheel_{ax}_{q}"); b = m.get_bounding_box(); c = [(getattr(b.min, k) + getattr(b.max, k)) / 2 for k in "xyz"]; hub = w.add(f"{name} 축{ax}{q}", unreal.StaticMeshActor, at); hub.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
                hub.attach_to_actor(self.body, "", rule, rule, rule, False); hub.set_actor_relative_location(V(c), False, False); hub.set_actor_relative_rotation(R(), False, False); child(f"바퀴{ax}{q}", m, [-x for x in c], hub); self.wheels[ax + q] = (hub, c, (b.max.z - b.min.z) / 2)
        self._child = child
        for a in self.parts:
            k = a.static_mesh_component
            for i, s in enumerate(k.static_mesh.static_materials):
                v = looks.get(str(s.material_slot_name))
                if v and v != 'own': k.set_material(i, mi(v) if isinstance(v, str) and not v.startswith("/") else unreal.load_asset(v) if isinstance(v, str) else v)
    def lights(self, front=60000, rear=0, kelvin=5600, bulbs=False, lamps=((196, 62, 66), (-206, 60, 74))):
        """Head lamps and tail lamps switched on: the lit bulb and the beam. lamps: place of the right front and right rear lamp from the car's origin."""
        rule = unreal.AttachmentRule.KEEP_RELATIVE
        for (x, y, z), pw, yaw, warm, tag in ((lamps[0], front, 0, None, "전조등"), (lamps[1], rear, 180, "#FF1408", "미등")):
            if not pw: continue
            for q in (-1, 1):
                l = self.w.add(f"{self.name} {tag}{q}", unreal.SpotLight, (0, 0, 0)); l.attach_to_actor(self.body, "", rule, rule, rule, False); l.set_actor_relative_location(V(x, y * q, z), False, False); l.set_actor_relative_rotation(R(-2.2 if not yaw else 0, yaw + q * 3), False, False); c = l.light_component
                put(c, intensity_units=unreal.LightUnits.CANDELAS, intensity=pw, outer_cone_angle=38 if not yaw else 70, inner_cone_angle=9, source_radius=4, attenuation_radius=9000 if not yaw else 900, use_temperature=not warm, temperature=kelvin); c.set_mobility(unreal.ComponentMobility.MOVABLE)
                if warm: c.set_light_color(linear(warm))
                if not bulbs: continue
                b = self._child(f"{tag}알{q}", self.w._same("ball", lambda: __import__("kit.shapes", fromlist=["ball"]).ball(3.2), 3.2), (x - (3 if not yaw else -3), y * q, z - 3)); from .materials import material
                b.static_mesh_component.set_material(0, material(f"light {int(kelvin)}K {int(pw / 40)}" if not warm else f"light {warm} {int(pw / 8)}"))

# ---- any other car: a model bought, given by the maker, or free, split by scripts/split_car.py ----
def precise(mesh, solid=True):
    """Full detail for a mesh of a million faces: solid pieces through Nanite (fast shadows) with a stand-in for reflections that keeps a quarter of the faces instead of one in a hundred; clear pieces without Nanite, which cannot draw them."""
    q = mesh.get_editor_property("nanite_settings"); share = .25 if mesh.get_num_triangles(0) > 60000 or (q.enabled and q.fallback_percent_triangles < .99) else 1.0
    if q.enabled == solid and (not solid or abs(q.fallback_percent_triangles - share) < .01): return mesh
    q.enabled = solid
    if solid: q.set_editor_property("fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES); q.set_editor_property("fallback_percent_triangles", share)
    sub(unreal.StaticMeshEditorSubsystem).set_nanite_settings(mesh, q, True); EAL.save_loaded_asset(mesh); return mesh
class Own:
    """Own(world, 'G70', folder, at, turn, looks={…}): a car out of the pieces split_car.py wrote (folder with body.glb, glass.glb, FL FR RL RR.glb). Drives, turns and is filmed like Car.
    looks: {slot name: material, a phrase of material(), or the name of an automotive material}; a slot may be written with * at its end for all that begin so. Slots without a look keep the file's own colour. slots() tells the names, biggest first."""
    def __init__(self, w, name, folder, at=(0, 0, 0), turn=0, looks=None):
        from .materials import material; rule = unreal.AttachmentRule.KEEP_RELATIVE; self.w, self.name, self.looks = w, name, dict(looks or {}); folder = os.path.expanduser(folder); dest = f"{KIT}/Cars/{safe(os.path.basename(folder.rstrip('/')))}_{key(*[os.path.getsize(os.path.join(folder, n)) for n in sorted(os.listdir(folder)) if n.endswith('.glb')])}"; M = {}      # split anew: brought in anew
        for g in ("body", "glass", "FL", "FR", "RL", "RR"):
            f, d = os.path.join(folder, g + ".glb"), f"{dest}/{g}"
            if not os.path.exists(f): continue
            if not EAL.does_directory_exist(d): AT.import_asset_tasks([put(unreal.AssetImportTask(), filename=f, destination_path=d, automated=True, save=True, replace_existing=True)])
            M[g] = next((unreal.load_asset(p) for p in EAL.list_assets(d, recursive=True) if isinstance(unreal.load_asset(p), unreal.StaticMesh)), None)
            if M[g]: precise(M[g], g != "glass")
        self.meshes = M; self.body = w.add(name, unreal.StaticMeshActor, at, turn); self.parts = [self.body]; self.wheels = {}
        def dress(a, m):
            k = a.static_mesh_component; k.set_mobility(unreal.ComponentMobility.MOVABLE); k.set_static_mesh(m)
            for i, s in enumerate(m.static_materials):
                n = str(s.material_slot_name); v = self.looks.get(n) or next((x for q, x in self.looks.items() if q.endswith("*") and n.startswith(q[:-1])), None)
                if v is not None: k.set_material(i, (mi(v) if v.startswith("MI_") else material(v)) if isinstance(v, str) else v)
        def child(n, m, off=(0, 0, 0), parent=None):
            a = w.add(f"{name} {n}", unreal.StaticMeshActor, at); m and dress(a, m); a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE); a.attach_to_actor(parent or self.body, "", rule, rule, rule, False); a.set_actor_relative_location(V(off), False, False); a.set_actor_relative_rotation(R(), False, False); self.parts.append(a); return a
        dress(self.body, M["body"]); self._child = child
        if M.get("glass"): self.glass = child("유리", M["glass"])
        for g in ("FL", "FR", "RL", "RR"):
            if not M.get(g): continue
            b = M[g].get_bounding_box(); c = [(getattr(b.min, k) + getattr(b.max, k)) / 2 for k in "xyz"]; hub = child("축" + g, None, c); child("바퀴" + g, M[g], [-x for x in c], hub); self.wheels[g] = (hub, c, (b.max.z - b.min.z) / 2)
    def slots(self): return {g: [str(s.material_slot_name) for s in m.static_materials] for g, m in self.meshes.items() if m}
    lights = Car.lights
def spray(car, back=-205, wide=78, much=1.0, colour="#D8DDE4"):
    """For a car that drives towards +x (the drops blow along the world's axes). What wet tyres throw up: a low veil and drops behind each rear wheel, carried along by the car. much: .4 damp road … 1.6 standing water."""
    from .land import mist, drift; rule = unreal.AttachmentRule.KEEP_RELATIVE; w = car.w
    for q in (-1, 1):
        for i, (dx, z, r, d) in enumerate(((-10, 22, 62, .9), (-110, 38, 105, .5), (-250, 55, 165, .28))): a = mist(w, f"{car.name} 물안개 {q}{i}", (0, 0, 0), r, d * much, colour, .55); a.attach_to_actor(car.body, "", rule, rule, rule, False); a.set_actor_relative_location(V(back + dx, q * wide, z), False, False)
        a = drift(w, f"{car.name} 물방울 {q}", "spray", (0, 0, 0), (420, 90, 95), n=int(1500 * much), seed=q + 5); a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE); a.attach_to_actor(car.body, "", rule, rule, rule, False); a.set_actor_relative_location(V(back - 190, q * wide, 2), False, False)
