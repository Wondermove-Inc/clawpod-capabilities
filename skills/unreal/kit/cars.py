"""City Sample cars (Epic, Unreal only) with the automotive Substrate materials: one call, every part on its place, wheels that can turn."""
from .base import *
from .materials import picture
S = "/Game/SubstrateMaterials/Materials/"; C = "/Game/CitySampleVehicles/"
_mats = {}
def mi(name):
    """A material of the automotive pack by the end of its name."""
    if not _mats:
        for a in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path(S[:-1], recursive=True):
            if str(a.asset_class_path.asset_name) == "MaterialInstanceConstant": _mats[str(a.asset_name)] = a
    k = next((v for n, v in _mats.items() if n == name), None) or next((v for n, v in _mats.items() if name.lower() in n.lower() and not n.startswith("MTP_") and "Emissive" not in n), None)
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
