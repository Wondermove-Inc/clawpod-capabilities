"""City streets from the City Sample buildings (Epic, Unreal only): whole ready-made houses set along a road, with lanes, kerbs, lamps, traffic and wet asphalt."""
import random
from .base import *
from . import shapes
from .materials import material
H = "/Game/CitySampleBuildings/Building/Library/Kit_Hero_Bldg/LevelInstance/BPP_Bldg_Hero_"
# name: footprint from its origin (x0, y0, x1, y1) and height in metres; origin on the ground
HOUSES = {"Mid_CHG_Long_A01_N1": ((-1562, -10717, 1562, 10813), 110), "Mid_SFE_C01_N1": ((-1314, -5179, 6478, 243), 246), "SFB_N1": ((-5196, -5658, 5196, 5658), 120), "Mid_SFA_Triangle_N1": ((-3634, -2342, 4061, 2053), 70), "CHH_N1": ((-1632, -3261, 2420, 3261), 128), "Mid_NYG_Modern_A01_N1": ((-2808, -3242, 2922, 3242), 152), "CHA_A01_N1": ((-2078, -4373, 2052, 4083), 38), "Tower_CHC_A01_N1": ((-4764, -1056, 2033, 5741), 335)}
class Street:
    """st = Street(world, length=30000, lanes=4); st.row(-1, [names of HOUSES]) left, st.row(1, …) right; st.lamps(); st.shops(…); st.neon(…); the road runs along +x, its middle is y=0."""
    def __init__(self, w, length=30000, lanes=4, walk=420, start=-3000):
        self.w, self.L, self.x0, self.half, self.walk = w, length, start, lanes * 165, walk; self.n = 0; self.road("asphalt_02 420 puddles")
    def road(self, mat):
        w, h, L, x0 = self.w, self.half, self.L, self.x0; w.box("도로", (L, 2 * h, 20), (x0 + L / 2, 0, -20), mat=mat, edge=0)
        for s in (-1, 1):
            self.many(f"경계석{s}", [((x0 + 50 + i * 100, s * (h + 9), -12), (99.2, 18, 27)) for i in range(L // 100)], "concrete_floor_02 wet"); w.box(f"보도{s}", (L, self.walk, 14), (x0 + L / 2, s * (h + 18 + self.walk / 2), 0), mat="concrete_pavers 300 damp", edge=0)
        paint = "paint #C9C4B4 rough damp"; self.many("차선", [((x0 + i * 900 + 150, s * q, 0), (300, 12, .5)) for i in range(L // 900) for s in (-1, 1) for q in ([330] if h > 400 else [])], paint); self.many("중앙선", [((x0 + L / 2, s * 9, 0), (L, 10, .5)) for s in (-1, 1)] if h > 200 else [], "paint #B98A1E rough damp")
    def many(self, name, items, mat): return items and self.w.form(name, shapes.many(items), (0, 0, 0), 0, mat)
    def house(self, name, x, side, back=0, turn=None):
        """One house with its front on the pavement line. side: -1 left (y<0), 1 right. Returns the x where the next may stand."""
        (a, b, c, d), _ = HOUSES[name]; t = turn if turn is not None else (0 if side > 0 else 180); r = math.radians(t); q = [(math.cos(r) * u - math.sin(r) * v, math.sin(r) * u + math.cos(r) * v) for u in (a, c) for v in (b, d)]; X, Y = [p[0] for p in q], [p[1] for p in q]; line = self.half + 18 + self.walk + back
        self.n += 1; o = self.w.eas.spawn_actor_from_object(unreal.load_asset(H + name), V(x - min(X), (line - min(Y)) if side > 0 else (-line - max(Y)), 0), R(yaw=t)); n = f"집{self.n}"; o.set_actor_label(n); self.w.things[n] = o; return x + max(X) - min(X)
    def row(self, side, names, x=None, gap=60, turns=None):
        x = self.x0 if x is None else x
        for i, n in enumerate(names): x = self.house(n, x, side, turn=(turns or {}).get(i)) + gap
        return x
    def lamps(self, every=2600, lumen=16000, kelvin=3300, height=780):
        for i in range(int(self.L / every)):
            for s in (-1, 1):
                x = self.x0 + every * (i + (.5 if s > 0 else 0)); y = s * (self.half + 60); d = shapes.drum(9, height, .5); shapes.join(d, shapes.pipe([(0, 0, height - 10), (0, -s * 60, height + 26), (0, -s * 190, height + 34)], 4.5, 14)); shapes.join(d, shapes.cube((26, 74, 9), 1.5), (0, -s * 215, height + 26)); shapes.join(d, shapes.drum(17, 60, 2))
                m = self.w._same("lamp", lambda: d, height, s); self.w.add(f"가로등{i}{s}", m, (x, y, 13), mat="black steel satin wet"); self.w.box(f"가로등빛판{i}{s}", (20, 60, 1), (x, y - s * 215, height + 37), mat=f"light {kelvin}K 260", edge=.2); self.w.spot(f"가로등빛{i}{s}", (x, y - s * 215, height + 34), (x, y - s * 330, 0), lumen, kelvin, 64, 14)
    def neon(self, name, file, x, side, z, height, colour="#FF4FB4", nits=9, out=True, light=1.0, gap=22):
        """A sign (picture of scripts/neon.py, its own colour) on the house front that also lights the street. out: across the pavement like a flag, seen from along the road; else flat on the wall. z: its lower edge."""
        with open(file, "rb") as f: a, b = struct.unpack(">II", f.read(24)[16:24])
        W = height * a / b; line = self.half + 18 + self.walk; y = side * (line - (W / 2 + gap if out else 9)); w = self.w
        if out: w.sign(name, file, (W, height), (x, y, z), 180, nits); w.sign(name + " 뒤", file, (W, height), (x + 9, y, z), 0, nits); w.box(name + " 틀", (8, W + 6, height + 6), (x + 4.5, y, z - 3), mat="black steel satin wet", edge=.8); w.box(name + " 팔", (5, gap + 6, 5), (x + 4.5, side * (line - gap / 2), z + height * .8), mat="black steel satin wet")
        else: w.box(name + " 판", (10, W + 8, height + 8), (x, side * (line - 3), z - 4), 90, mat="black steel satin wet", edge=.8); w.sign(name, file, (W, height), (x, y, z), 90 if side < 0 else -90, nits)
        c = w.add(name + " 빛", unreal.RectLight, (x - 14 if out else x, y - (0 if out else side * 16), z + height / 2), 180 if out else (90 if side < 0 else -90)).light_component; put(c, intensity_units=unreal.LightUnits.LUMENS, intensity=W * height / 1e4 * nits * 9 * light, source_width=W * .8, source_height=height * .8, light_color=linear(colour).to_f_color(True) if hasattr(unreal.LinearColor, "to_f_color") else _hex(colour), attenuation_radius=1600, volumetric_scattering_intensity=1.5, cast_shadows=False)
    def shops(self, x0, x1, side, seed=1, nits=5, kelvins=(2900, 3400, 4200, 5600), views=()):
        """Ground floor alive: lit frosted shop windows with frames, awnings and shutters between them, light falling on the wet pavement. views: pictures of scripts/neon.py --shop, seen through the glass. For houses whose own ground floor is dark."""
        r = random.Random(seed); w = self.w; line = self.half + 18 + self.walk; x = x0; i = 0; dark = "black steel satin wet"
        while x < x1 - 160:
            W = r.uniform(210, 420); n = f"가게{side}{seed}.{i}"; y = side * (line - 4); H = r.uniform(215, 250); k = r.choice(kelvins); shut = r.random() < .22; i += 1
            if shut: w.form(n + " 셔터", shapes.many([((0, 0, 12 + j * 9), (5, W, 8.4)) for j in range(int(H / 9))]), (x + W / 2, y, 0), 90, "aluminium satin grimy #77797C")
            else:
                v = r.choice(views) if views else None; w.sign(n + " 안", v, (W, H), (x + W / 2, y + side * 1, 30), -90 * side, nits * r.uniform(.8, 1.5)) if v else w.box(n + " 유리", (3, W, H), (x + W / 2, y + side * 2, 30), 90, mat=f"light {k}K {nits * r.uniform(.5, 1.3):.1f}", edge=0); m = max(2, round(W / 95)); w.form(n + " 틀", shapes.many([((0, -W / 2 + W * j / m, 12), (9, 5, H + 24)) for j in range(m + 1)] + [((0, 0, z), (9, W, 6)) for z in (12, 95 if r.random() < .5 else 62, H + 26)] + [((6, -W / 2 + r.uniform(20, W - 20), r.uniform(100, 150)), (1, r.uniform(16, 46), r.uniform(20, 50))) for _ in range(3)]), (x + W / 2, y, 0), 90 if side > 0 else -90, dark)
                c = w.add(n + " 빛", unreal.RectLight, (x + W / 2, y - side * 12, 150), -90 * side).light_component; put(c, intensity_units=unreal.LightUnits.LUMENS, intensity=nits * W * H / 1e4 * 5, source_width=W * .9, source_height=H * .8, use_temperature=True, temperature=float(k), attenuation_radius=900, cast_shadows=False)
            if r.random() < .6: w.box(n + " 차양", (r.uniform(60, 110), W + 20, 5), (x + W / 2, side * (line - 45), H + r.uniform(45, 70)), 90, mat=r.choice(("fabric #5A1218 wet", "fabric #12303A wet", dark)), edge=1)
            x += W + r.uniform(12, 90)
def _hex(h): h = h.lstrip("#"); return unreal.Color(r=int(h[:2], 16), g=int(h[2:4], 16), b=int(h[4:6], 16), a=255)
