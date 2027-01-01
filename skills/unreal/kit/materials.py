"""Materials by a short phrase: 'oak_veneer_01 90 satin', 'paint #E8E2D6', 'steel brushed', 'fabric #6B7A5E', 'glass', 'light 3000K 800'."""
from .base import *
from . import library
MP, SM = unreal.MaterialProperty, unreal.MaterialShadingModel
def E(name): return getattr(unreal, "MaterialExpression" + name)
class Graph:
    def __init__(self, name, model=SM.MSM_DEFAULT_LIT, **k):
        self.path = f"{MAT}/{name}"; self.m = make(self.path, unreal.Material, unreal.MaterialFactoryNew()); put(self.m, shading_model=model, **k); self.n = 0
    def node(self, cls, **k):
        self.n += 1; return put(MEL.create_material_expression(self.m, E(cls), -300 - 220 * (self.n // 8), 130 * (self.n % 8)), **k)
    def num(self, name, v): return self.node("ScalarParameter", parameter_name=name, default_value=float(v))
    def col(self, name, c): return self.node("VectorParameter", parameter_name=name, default_value=c)
    def tex(self, name, path, uv, kind="COLOR"): 
        t = self.node("TextureSampleParameter2D", parameter_name=name, texture=unreal.load_asset(path), sampler_type=getattr(unreal.MaterialSamplerType, "SAMPLERTYPE_" + kind)); self.link(uv, t, "UVs"); return t
    def link(self, a, b, pin="", out=""): 
        if isinstance(a, tuple): a, out = a
        if not MEL.connect_material_expressions(a, out, b, pin): raise RuntimeError(f"cannot join {a.get_name()}.{out} to {b.get_name()}.{pin}")
        return b
    def op(self, cls, *a, **k):
        n = self.node(cls, **k)
        for x, p in zip(a, {"LinearInterpolate": ("A", "B", "Alpha"), "Power": ("Base", "Exp"), "Fresnel": ("ExponentIn",)}.get(cls, ("A", "B") if len(a) > 1 else ("",))): self.link(x, n, p)
        return n
    def out(self, a, prop):
        a, o = a if isinstance(a, tuple) else (a, "")
        if not MEL.connect_material_property(a, o, getattr(MP, "MP_" + prop)): raise RuntimeError("cannot set " + prop)
    def done(self):
        MEL.recompile_material(self.m)
        for u in ("NANITE", "INSTANCED_STATIC_MESHES", "GEOMETRY_CACHE", "SPLINE_MESH", "SKELETAL_MESH", "CLOTHING"): MEL.set_material_usage(self.m, getattr(unreal.MaterialUsage, "MATUSAGE_" + u))
        try: MEL.get_statistics(self.m)
        except Exception: EAL.delete_loaded_asset(self.m); raise
        EAL.save_loaded_asset(self.m); return self.m

BLACK, GREY, WHITE, NORMAL = "/Engine/EngineResources/Black", "/Engine/EngineResources/GradientTexture0", "/Engine/EngineResources/WhiteSquareTexture", "/Engine/EngineMaterials/FlatNormal"
def white_mask():
    p = os.path.join(CACHE, "white_mask.png")
    if not os.path.exists(p):
        c = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
        open(p, "wb").write(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", 8, 8, 8, 2, 0, 0, 0)) + c(b"IDAT", zlib.compress((b"\0" + b"\xff" * 24) * 8)) + c(b"IEND", b""))
    library._import(p, KIT + "/Tex", "white_mask", "mask"); return KIT + "/Tex/white_mask"
def noise():
    library._import(os.path.join(os.path.dirname(__file__), "data", "noise.png"), KIT + "/Tex", "noise", "mask"); return KIT + "/Tex/noise"
def _surface(g, coat=False):
    """Real pictures at real size, and what time does to them: uneven gloss, dirt from the ground up, water streaks, wetness, puddles. Zero means clean."""
    k = lambda v: g.node("Constant", r=float(v)); mul = lambda a, b: g.op("Multiply", a, b); add = lambda a, b: g.op("Add", a, b); mix = lambda a, b, t: g.op("LinearInterpolate", a, b, t); inv = lambda a: g.op("OneMinus", a); sat = lambda a: g.op("Saturate", a)
    uv0 = g.node("TextureCoordinate"); uv = mul(uv0, g.link(g.op("Divide", g.op("Divide", k(100), g.num("Size", 100)), g.num("Ratio", 1)), g.link(g.op("Divide", k(100), g.num("Size", 100)), g.node("AppendVector"), "A"), "B"))
    c = g.tex("Colour", WHITE, uv); n = g.tex("Normal", NORMAL, uv, "NORMAL"); a = g.tex("ARM", white_mask(), uv, "MASKS")
    pos = g.node("WorldPosition"); up = g.node("VertexNormalWS"); axis = lambda src, **m: g.link(src, g.node("ComponentMask", **{**dict(r=False, g=False, b=False, a=False), **m}))
    flat_uv = lambda size: g.op("Divide", axis(pos, r=True, g=True), k(size)); wall = g.node("AppendVector"); g.link(g.op("Divide", add(axis(pos, r=True), axis(pos, g=True)), k(260)), wall, "A"); g.link(g.op("Divide", mul(axis(pos, b=True), k(-1)), k(420)), wall, "B")
    big = g.tex("Noise", noise(), flat_uv(520), "MASKS"); fine = g.tex("Noise", noise(), mul(uv0, k(.9)), "MASKS"); leak = g.tex("Noise", noise(), wall, "MASKS"); side = inv(sat(g.op("Abs", axis(up, b=True)))); top = sat(axis(up, b=True))
    grey = g.op("Desaturation", (c, "RGB")); base = mix((c, "RGB"), mul(mul(grey, g.num("TintGain", 1)), g.col("Tint", unreal.LinearColor(1, 1, 1, 1))), g.num("TintMix", 0))
    base = mul(base, mix(k(1), add(k(.55), mul((big, "R"), k(.9))), g.num("Vary", 0)))                                                                    # large uneven tone
    low = sat(g.op("Divide", g.op("Subtract", g.num("DirtHeight", 90), axis(pos, b=True)), g.num("DirtFade", 90)))
    dirt = sat(mul(add(mul(low, k(.9)), mul((fine, "A"), k(.22))), g.num("Dirt", 0))); streak = mul(mul(sat(mul(g.op("Subtract", (leak, "B"), k(.38)), k(4))), side), g.num("Leaks", 0))
    base = mul(mix(base, mul(base, g.col("DirtColour", unreal.LinearColor(.22, .19, .15, 1))), dirt), inv(mul(streak, k(.55))))
    rough = add(mix(g.num("RoughLow", 0), g.num("RoughHigh", 1), (a, "G")), mul(g.op("Subtract", (fine, "G"), k(.5)), g.num("Smudge", .12))); rough = mix(rough, k(.85), mul(dirt, k(.6)))
    wet = g.num("Wet", 0); hole = sat(mul(g.op("Subtract", mul(add((big, "R"), add(mul(mul(inv((a, "R")), g.num("AO", 1)), k(.35)), mul(g.op("Subtract", (fine, "R"), k(.5)), k(.22)))), top), inv(mul(g.num("Puddles", 0), k(.72)))), g.num("Edge", 9)))
    soak = sat(add(mul(wet, g.num("Soak", .55)), hole)); g.out(sat(mul(base, inv(mul(soak, g.num("Deep", .55))))), "BASE_COLOR"); g.out(sat(mix(mix(rough, mul(rough, k(.42)), wet), k(.015), hole)), "ROUGHNESS")
    g.out(mul((a, "B"), g.num("Metal", 0)), "METALLIC"); g.out(mix(k(1), (a, "R"), g.num("AO", 1)), "AMBIENT_OCCLUSION"); g.out(g.num("Specular", .5), "SPECULAR")
    flat = g.node("Constant3Vector", constant=unreal.LinearColor(0, 0, 1, 0)); W_ = "/Water/Textures/Normals/T_Water_TilingNormal_Waves_02"; pan = g.node("Panner", speed_x=.02, speed_y=.013); g.link(flat_uv(170), pan, "Coordinate"); calm = mix(flat, (g.tex("Ripples", W_ if EAL.does_asset_exist(W_) else NORMAL, pan, "NORMAL"), "RGB"), g.num("Ripple", 0)); g.out(mix(mix(flat, (n, "RGB"), g.num("Bump", 1)), calm, hole), "NORMAL")      # standing water is never quite a mirror
    if coat: g.out(g.num("Coat", 1), "CUSTOM_DATA0"); g.out(g.num("CoatRough", .03), "CUSTOM_DATA1")
def master(kind):
    m = asset(f"{MAT}/M_{kind}")
    if m: return m
    if kind == "Surface": g = Graph("M_Surface"); _surface(g)
    elif kind == "Coat": g = Graph("M_Coat", SM.MSM_CLEAR_COAT); _surface(g, True)
    elif kind == "Flesh":      # skin of creatures: light goes a little way in and comes out red
        g = Graph("M_Flesh", SM.MSM_SUBSURFACE); _surface(g); g.out(g.col("Blood", unreal.LinearColor(.045, .011, .007, 1)), "SUBSURFACE_COLOR"); g.out(g.num("Thick", .85), "OPACITY")
    elif kind == "Cloth":
        g = Graph("M_Cloth", SM.MSM_CLOTH); _surface(g); g.out(g.col("Fuzz", unreal.LinearColor(.3, .3, .3, 1)), "SUBSURFACE_COLOR"); g.out(g.num("Cloth", .6), "CUSTOM_DATA0")
    elif kind == "Sheer":
        g = Graph("M_Sheer", SM.MSM_TWO_SIDED_FOLIAGE, two_sided=True); uv = g.op("Multiply", g.node("TextureCoordinate"), g.num("Repeat", 1)); n = g.tex("Normal", NORMAL, uv, "NORMAL"); t = g.col("Tint", unreal.LinearColor(.82, .8, .76, 1)); g.out(t, "BASE_COLOR"); g.out(g.op("Multiply", t, g.num("Through", .75)), "SUBSURFACE_COLOR"); g.out(g.node("Constant", r=.85), "ROUGHNESS"); g.out((n, "RGB"), "NORMAL"); g.out(g.node("Constant", r=.2), "SPECULAR")
    elif kind == "Glass":
        g = Graph("M_Glass", SM.MSM_THIN_TRANSLUCENT, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, two_sided=False)
        g.out(g.node("Constant3Vector", constant=unreal.LinearColor(0, 0, 0, 1)), "BASE_COLOR"); g.out(g.num("Rough", .02), "ROUGHNESS"); g.out(g.num("Opacity", .0), "OPACITY"); g.out(g.num("Specular", .5), "SPECULAR")
        g.link(g.col("Tint", unreal.LinearColor(.93, .97, .95, 1)), g.node("ThinTranslucentMaterialOutput"), "TransmittanceColor")
    elif kind == "Solid":      # thick glass, liquids, gems: light bends and takes colour on its way through. Only path tracing draws it so; live it is a pale film
        g = Graph("M_Solid", blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING, refraction_method=unreal.RefractionMode.RM_INDEX_OF_REFRACTION)
        g.out(g.node("Constant3Vector", constant=unreal.LinearColor(0, 0, 0, 1)), "BASE_COLOR"); g.out(g.num("Rough", 0), "ROUGHNESS"); g.out(g.node("Constant", r=0.0), "OPACITY"); g.out(g.num("Bend", 1.5), "REFRACTION"); g.link(g.col("Through", unreal.LinearColor(1, 1, 1, 1)), g.node("AbsorptionMediumMaterialOutput"), "TransmittanceColor")
    elif kind == "Water":      # lakes, rivers, the sea: two sheets of ripples drifting across each other, and depth that swallows light
        g = Graph("M_Water", SM.MSM_SINGLE_LAYER_WATER); xy = g.link(g.node("WorldPosition"), g.node("ComponentMask", r=True, g=True, b=False, a=False)); N = "/Water/Textures/Normals/T_Water_TilingNormal_Waves_02"; N = N if EAL.does_asset_exist(N) else "/Engine/Functions/Engine_MaterialFunctions02/ExampleContent/Textures/water_n"; layer = []
        for i, (k, sx, sy) in enumerate(((1, .011, .006), (.37, -.007, .009))):
            pan = g.node("Panner", speed_x=sx, speed_y=sy); g.link(g.op("Divide", xy, g.op("Multiply", g.num("Size", 900), g.node("Constant", r=float(k)))), pan, "Coordinate"); layer.append((g.tex(f"Waves{i}", N, pan, "NORMAL"), "RGB"))
        sumn = g.op("Add", *layer); flat = g.node("Constant3Vector", constant=unreal.LinearColor(0, 0, 1, 0)); g.out(g.op("Normalize", g.op("LinearInterpolate", flat, sumn, g.num("Waves", .3))), "NORMAL"); g.out(g.node("Constant", r=.0), "BASE_COLOR"); g.out(g.num("Rough", .04), "ROUGHNESS"); g.out(g.node("Constant", r=.5), "SPECULAR"); g.out(g.num("Clear", .0), "OPACITY")
        o = g.node("SingleLayerWaterMaterialOutput"); t = g.col("Tint", linear("#2C4A44")); g.link(g.op("Multiply", t, g.num("Murk", .004)), o, "ScatteringCoefficients"); g.link(g.op("Multiply", g.op("OneMinus", t), g.num("Deep", .012)), o, "AbsorptionCoefficients")
    elif kind == "Dome":      # a photographed sky, seen from everywhere in the same direction
        g = Graph("M_Dome", SM.MSM_UNLIT, two_sided=True); d = g.op("Normalize", g.op("Subtract", g.node("WorldPosition"), g.node("CameraPositionWS"))); r = g.node("RotateAboutAxis"); g.link(g.node("Constant3Vector", constant=unreal.LinearColor(0, 0, 1, 0)), r, "NormalizedRotationAxis"); g.link(g.num("Turn", 0), r, "RotationAngle"); g.link(g.node("Constant3Vector", constant=unreal.LinearColor(0, 0, 0, 0)), r, "PivotPoint"); g.link(d, r, "Position"); t = g.node("TextureSampleParameterCube", parameter_name="Sky", texture=library.sky("kloofendal_overcast_puresky", "1k"), sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); g.link(g.op("Add", d, r), t, "UVs")
        c = g.op("Desaturation", (t, "RGB")); mix = g.op("LinearInterpolate", (t, "RGB"), c, g.num("Grey", 0)); g.out(g.op("Multiply", g.op("Multiply", mix, g.col("Tint", unreal.LinearColor(1, 1, 1, 1))), g.num("Power", 1)), "EMISSIVE_COLOR")
    elif kind == "Backdrop": g = Graph("M_Backdrop", SM.MSM_UNLIT); t = g.tex("Colour", WHITE, g.node("TextureCoordinate")); g.out(g.op("Multiply", g.op("Multiply", (t, "RGB"), g.col("Tint", unreal.LinearColor(1, 1, 1, 1))), g.num("Power", 1)), "EMISSIVE_COLOR")
    elif kind == "Print":      # foil, paint or ink pressed onto a thing: only where the picture is dark
        g = Graph("M_Print", blend_mode=unreal.BlendMode.BLEND_MASKED); t = g.tex("Colour", WHITE, g.node("TextureCoordinate")); g.out(g.op("Multiply", g.op("OneMinus", (t, "R")), g.op("Saturate", g.node("TwoSidedSign"))), "OPACITY_MASK"); g.out(g.col("Tint", unreal.LinearColor(1, 1, 1, 1)), "BASE_COLOR"); g.out(g.num("Metal", 1), "METALLIC"); g.out(g.num("Rough", .25), "ROUGHNESS")      # no back: letters on glass would be mirrored inside it as a red ghost
    elif kind == "Halo":      # a glow without edges on a card: brightest in the middle, nothing at the rim, the card itself is not there
        g = Graph("M_Halo", SM.MSM_UNLIT, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=True); k = lambda v: g.node("Constant", r=float(v)); u = g.op("Multiply", g.op("Subtract", g.node("TextureCoordinate"), k(.5)), k(2)); e = g.op("Saturate", g.op("OneMinus", g.op("DotProduct", u, u)))
        g.out(g.op("Multiply", g.op("Multiply", g.op("Multiply", e, e), g.num("Power", 1)), g.col("Tint", unreal.LinearColor(1, 1, 1, 1))), "EMISSIVE_COLOR"); g.out(k(1), "OPACITY")
    elif kind == "Glow": g = Graph("M_Glow", SM.MSM_UNLIT); g.out(g.op("Multiply", g.col("Tint", unreal.LinearColor(1, 1, 1, 1)), g.num("Power", 10)), "EMISSIVE_COLOR")
    elif kind == "Gobo":      # what a light throws: a picture over its cone
        g = Graph("M_Gobo", SM.MSM_UNLIT, material_domain=unreal.MaterialDomain.MD_LIGHT_FUNCTION, force_compatible_with_light_function_atlas=True); k = lambda v: g.node("Constant", r=float(v)); go = g.node("AppendVector"); g.link(g.num("DriftX", 0), go, "A"); g.link(g.num("DriftY", 0), go, "B")
        uv = g.op("Add", g.op("Add", g.op("Divide", g.op("Subtract", g.node("TextureCoordinate"), k(.5)), g.num("Size", 1)), k(.5)), g.op("Multiply", go, g.node("Time"))); t = g.tex("Pattern", WHITE, uv); g.out(g.op("LinearInterpolate", (t, "R"), k(1), g.num("Soft", 0)), "EMISSIVE_COLOR")
    elif kind == "Screen":
        g = Graph("M_Screen", SM.MSM_DEFAULT_LIT); t = g.tex("Colour", WHITE, g.node("TextureCoordinate")); g.out(g.op("Multiply", (t, "RGB"), g.num("Power", 1)), "EMISSIVE_COLOR"); g.out(g.node("Constant", r=.02), "BASE_COLOR"); g.out(g.node("Constant", r=.15), "ROUGHNESS")
    return g.done()

FINISH = {"floor": (.1, .3), "honed": (.15, .24), "matt": (.75, .95), "satin": (.35, .6), "gloss": (.08, .25), "mirror": (.0, .06), "rough": (.85, 1)}
METAL = {"steel": "#C6C5C3", "iron": "#C4C6C8", "aluminium": "#F5F6F6", "chrome": "#C4C5C5", "brass": "#E6CB85", "gold": "#FFE29B", "copper": "#FAD1C2", "bronze": "#C08A5A", "black": "#3A3A3C", "titanium": "#9A948C"}
AGE = {"chunky": {"Bump": 3.2}, "wet": {"Wet": 1}, "damp": {"Wet": .5}, "puddles": {"Wet": 1, "Puddles": 1}, "drying": {"Wet": .5, "Puddles": .74, "Soak": .75, "Deep": .68, "Edge": 4.5, "Ripple": .05}, "dirty": {"Dirt": .7, "Smudge": .25}, "grimy": {"Dirt": 1, "Leaks": .8, "Smudge": .35}, "streaked": {"Leaks": .8}, "old": {"Dirt": .8, "Leaks": 1, "Vary": 1.1, "Smudge": .35, "DirtHeight": 110, "TintMix": .3, "TintGain": .82}, "clean": {"Smudge": .03, "Dirt": 0, "Vary": 0}}
def instance(kind, name, tex=None, num=None, col=None):
    path = f"{MAT}/I_{name}"
    if asset(path): return asset(path)
    m = make(path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(m, master(kind))
    for k, v in (tex or {}).items():
        if v: MEL.set_material_instance_texture_parameter_value(m, k, v)
    for k, v in (num or {}).items(): MEL.set_material_instance_scalar_parameter_value(m, k, float(v))
    for k, v in (col or {}).items(): MEL.set_material_instance_vector_parameter_value(m, k, v)
    MEL.update_material_instance(m); EAL.save_loaded_asset(m); return m
def material(spec):
    """One phrase -> material. Words: a texture name of the library, #hex, a finish (matt satin gloss mirror rough), a number (cm of one tile), and paint plaster steel brass … lacquer carpaint fabric velvet leather glass water light screen."""
    if not isinstance(spec, str): return spec
    if spec.startswith("/Game") or spec.startswith("/Engine"): return unreal.load_asset(spec)
    w = spec.split(); name = safe(spec)[:40] + "_" + key(spec); hexa = next((x for x in w if x.startswith("#")), None); nums = [float(x) for x in w if re.fullmatch(r"\d+(\.\d+)?", x)]; fin = next((FINISH[x] for x in w if x in FINISH), None)
    tint = {"Tint": linear(hexa), } if hexa else {}
    if "light" in w: k = next((float(x[:-1]) for x in w if re.fullmatch(r"\d+K", x)), 4000); return instance("Glow", name, num={"Power": nums[0] if nums else 20}, col={"Tint": linear(hexa) if hexa else kelvin(k)})
    if "screen" in w: f = spec.split(None, 1)[1]; return instance("Screen", name, tex={"Colour": library._import(f, KIT + "/Tex", "scr_" + key(f))}, num={"Power": 1})
    if "sheer" in w: return instance("Sheer", name, num={"Through": nums[0] if nums else .75}, col=tint)
    if "water" in w: return instance("Water", name, num={"Size": nums[0] if nums else 900, "Waves": .06 if "calm" in w else .6 if "rough" in w else .25}, col=tint)
    if "glass" in w: return instance("Glass", name, num={"Rough": .35 if "frosted" in w else .02, "Specular": .1 if "clear" in w else .5}, col=tint)      # clear: a window by day; the plain one mirrors the lit room, and sofas then hang in the air outside
    metal = next((x for x in w if x in METAL), None); scan = next((x[3:] for x in w if x.startswith("ms:")), None); lib = next((x for x in w if x in library.index("textures")), None)
    n = {"TintMix": 1 if hexa else 0}; t = {}
    if lib or scan:
        c, nrm, arm, size = library.scan(scan) if scan else library.surface(lib); t = {"Colour": c, "Normal": nrm, "ARM": arm}; n.update(Ratio=(c.blueprint_get_size_y() / c.blueprint_get_size_x()) if c else 1, Size=nums[0] if nums else size, Vary=0 if scan else .5, Metal=1 if metal else 0)
        if fin: n.update(RoughLow=fin[0] * .8, RoughHigh=fin[1])
        if hexa: n.update(TintGain=1.8)
    else:
        lo, hi = fin or ((.2, .35) if metal else (.55, .7)); n.update(RoughLow=lo, RoughHigh=(lo + hi) / 2, Size=100, Metal=1 if metal else 0)
        if metal and not hexa: n["TintMix"] = 1; tint = {"Tint": linear(METAL[metal])}
        if metal == "steel" and "brushed" in w: n.update(RoughLow=.28, RoughHigh=.32)
    for word, par in AGE.items():
        if word in w: n.update(par)
    if "carpaint" in w or "lacquer" in w: n.update(RoughLow=.35, RoughHigh=.45, Metal=.6 if "carpaint" in w else 0); return instance("Coat", name, t, n, tint)
    if "fabric" in w or "velvet" in w: tc = tint.get("Tint") or unreal.LinearColor(.4, .4, .4, 1); f = .5 if "velvet" in w else .15; return instance("Cloth", name, t, n, {**tint, "Fuzz": unreal.LinearColor(*[min(1, x * f + .02) for x in (tc.r, tc.g, tc.b)], 1)})
    return instance("Surface", name, t, n, tint)

def picture(file, nits=150, gloss=.25):
    """A lit panel showing an image file: signs, screens, posters (nits=0: lit only by the scene)."""
    t = library._import(file, KIT + "/Tex", "pic_" + safe(os.path.basename(file).rsplit(".", 1)[0]) + "_" + key(file, os.path.getsize(file)))
    if t.get_editor_property("power_of_two_mode") == unreal.TexturePowerOfTwoSetting.NONE: put(t, power_of_two_mode=unreal.TexturePowerOfTwoSetting.STRETCH_TO_POWER_OF_TWO, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP); EAL.save_loaded_asset(t)      # far signs shimmer without smaller copies
    if nits: return instance("Screen", f"pic_{key(file, nits, os.path.getsize(file))}", {"Colour": t}, {"Power": nits})
    return instance("Surface", f"print_{key(file, gloss, os.path.getsize(file))}", {"Colour": t}, {"Size": 100, "RoughLow": gloss, "RoughHigh": gloss + .2, "Vary": .15, "Dirt": .25})
def halo(colour="#FFC27A", power=4):
    """The card behind a bottle that makes its liquid glow, a soft light in the background: for shapes.card(…) with uv="own"."""
    return instance("Halo", f"halo_{key(colour, power)}", num={"Power": power}, col={"Tint": linear(colour)})
def print_(file, colour="#E6CB85", metal=1, rough=.25):
    """Letters and lines pressed onto glass, leather, steel: the dark parts of a black-on-white picture in gold foil (or paint: metal=0). For a card a hair in front of the surface: w.sign's form, shapes.card(…) with uv="own"."""
    t = library._import(file, KIT + "/Tex", "print_" + key(file, os.path.getsize(file))); return instance("Print", f"print_{key(file, colour, metal, rough, os.path.getsize(file))}", {"Colour": t}, {"Metal": metal, "Rough": rough}, {"Tint": linear(colour)})
def solid(colour="#FFFFFF", depth=10, bend=1.5, rough=0):
    """Thick glass, perfume, wine, honey, ice, gems for path-traced pictures. colour: what white light becomes after `depth` cm of it. bend: glass 1.5, water 1.33, diamond 2.4; a liquid that fills a glass from within 1.09, for only the difference bends."""
    c = linear(colour); f = lambda v: max(1e-4, v) ** (100 / depth); return instance("Solid", f"solid_{key(colour, depth, bend, rough)}", num={"Bend": bend, "Rough": rough}, col={"Through": unreal.LinearColor(f(c.r), f(c.g), f(c.b), 1)})
def cloth(file, tint="#5A5048", mix=.5, folds=None, repeat=1):
    """Fabric out of a picture of cloth (photographed or generated, evenly lit, seamless) for a garment with its own texture coordinates. folds: the garment's own normal map, which keeps its creases. Dark and calm wins: patches and pale streaks read as faults from a few metres away."""
    t = library._import(file, KIT + "/Tex", "cloth_" + key(file, os.path.getsize(file))); return instance("Cloth", "cloth_" + key(file, os.path.getsize(file), tint, mix, repeat), {"Colour": t, "Normal": folds}, {"Size": 100 / repeat, "RoughLow": .75, "RoughHigh": .95, "Vary": .2, "Bump": 1.4, "TintMix": mix}, {"Tint": linear(tint)})
def aged(mat, words):
    """An imported material rebuilt on the kit's own surface, so that it can be wet, dirty, streaked like everything around it. Cut-out leaves stay as they are."""
    path = f"{MAT}/A_{safe(mat.get_name())}_{key(mat.get_path_name(), words)}"; old = asset(path)
    if old: return old
    if mat.get_editor_property("blend_mode") != unreal.BlendMode.BLEND_OPAQUE if isinstance(mat, unreal.Material) else mat.get_base_material().get_editor_property("blend_mode") != unreal.BlendMode.BLEND_OPAQUE: return mat
    t = {}; packed = False
    for x in MEL.get_material_used_textures(mat):
        n = x.get_name().lower()
        if "nor" in n: t["Normal"] = x
        elif "arm" in n: t["ARM"] = x
        elif "rough" in n: t["ARM"] = x; packed = True
        elif any(k in n for k in ("diff", "col", "albedo")): t["Colour"] = x
        elif n.endswith("_n"): t["Normal"] = x      # Megascans: T_…_4K_B, _N, _ORM
        elif n.endswith("_orm"): t["ARM"] = x
        elif n.endswith(("_b", "_d", "_bc")): t["Colour"] = x
    if "Colour" not in t: return mat
    for x in t.values():
        if x.get_editor_property("virtual_texture_streaming"): put(x, virtual_texture_streaming=False); EAL.save_loaded_asset(x)      # these come out black in an ordinary sampler
    if "ARM" in t and t["ARM"].get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_MASKS: put(t["ARM"], compression_settings=unreal.TextureCompressionSettings.TC_MASKS, srgb=False); EAL.save_loaded_asset(t["ARM"])
    n = {"Size": 100, "Metal": 1, "Vary": .2, "AO": 0 if packed else 1}
    for w in words.split(): n.update(AGE.get(w, {}))
    c = next((w for w in words.split() if w.startswith("#")), None)      # a colour turns the whole thing towards it; its brightness counts
    if c: n.update(TintMix=.8, TintGain=1)
    flesh = "flesh" in words.split(); flesh and n.update(Metal=0); m = instance("Flesh" if flesh else "Surface", "tmp" + key(path), t, n, {"Tint": linear(c)} if c else None); EAL.rename_asset(m.get_path_name().split(".")[0], path); return asset(path)
