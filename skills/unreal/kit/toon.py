"""Drawn looks: flat steps of light, coloured shadows, ink lines. painted(world, figures) paints the set and draws the figures, as animated films do; change(world, 'comic') draws everything."""
from .base import *
from .materials import Graph, WHITE, NORMAL, instance, E, MP
from . import materials
LOOK = {  # steps: (light 0…1, how lit 0…1); shade: colour of the unlit side; spec: where the highlight begins, ends, strength; line in pixels at 1080p
    "anime":        dict(steps=((0, 0), (.34, 0), (.37, 1), (1, 1)), shade="#8D9AD0", spec=(.93, .95, .5), line=1.6, ink="#2B2440", gi=.45, flat=.85, bump=.2, sat=1.2),
    "film":         dict(steps=((0, 0), (.18, 0), (.28, .55), (.48, .6), (.56, 1), (1, 1)), shade="#8791C6", spec=(.9, .95, .3), line=1.1, ink="#3A2F4A", gi=.7, flat=.3, bump=.6, sat=1.1),
    "comic":        dict(steps=((0, 0), (.44, 0), (.45, 1), (1, 1)), shade="#5B5F8F", spec=(.95, .955, .9), line=2.6, ink="#101018", gi=.3, flat=.75, bump=.2, sat=1.25),
    "picture book": dict(steps=((0, .1), (.25, .25), (.65, .9), (1, 1)), shade="#BBA6BE", spec=(1, 1, 0), line=0, ink="#5A4A3A", gi=.9, flat=.4, bump=.5, sat=1.05)}
def _keys(p): return "(" + ",".join(f"(InterpMode=RCIM_Linear,Time={t:.4f},Value={v:.4f})" for t, v in p) + ")"
def _ramp(points, alpha=1):
    r = unreal.RuntimeCurveLinearColor(); r.import_text("(" + ",".join(f"ColorCurves[{i}]=(Keys={_keys(p)})" for i, p in enumerate([*points, [(0, alpha), (1, alpha)]])) + ")"); return r
def profile(look):
    L = LOOK[look]; path = f"{MAT}/TP_{safe(look)}"; old = asset(path)
    if old: return old
    p = make(path, unreal.ToonProfile, unreal.ToonProfileFactory()); s = p.get_editor_property("settings"); c = linear(L["shade"]); a, b, k = L["spec"]
    put(s, diffuse_ramp=_ramp([[(t, x + (1 - x) * v) for t, v in L["steps"]] for x in (c.r, c.g, c.b)]), diffuse_indirect_scale=L["gi"], specular_indirect_scale=.35, specular_ramp=_ramp([[(0, 0), (a, 0), (min(b, .999), k), (1, k)]] * 3))
    p.set_editor_property("settings", s); EAL.save_loaded_asset(p); return p
def master(look, cut=False):
    """cut: for pictures with holes (hair, lashes, leaves)."""
    name = "M_Toon_" + safe(look) + ("_cut" if cut else ""); m = asset(f"{MAT}/{name}")
    if m: return m
    g = Graph(name, two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED, opacity_mask_clip_value=.5) if cut else Graph(name); L = LOOK[look]
    uv0 = g.node("TextureCoordinate"); size = g.num("Size", 100); uv = g.op("Multiply", uv0, g.op("Divide", g.node("Constant", r=100.0), size))
    c = g.tex("Colour", WHITE, uv); mip = g.node("TextureSampleParameter2D", parameter_name="Colour", texture=unreal.load_asset(WHITE), mip_value_mode=unreal.TextureMipValueMode.TMVM_MIP_BIAS); g.link(uv, mip, "UVs"); g.link(g.node("Constant", r=5.0), mip, "MipBias")
    paint = g.op("LinearInterpolate", (c, "RGB"), (mip, "RGB"), g.num("Flat", L["flat"])); grey = g.op("Desaturation", paint)
    tinted = g.op("Multiply", g.op("Multiply", grey, g.num("TintGain", 1)), g.col("Tint", unreal.LinearColor(1, 1, 1, 1))); base = g.op("LinearInterpolate", paint, tinted, g.num("TintMix", 0))
    vivid = g.node("Desaturation"); g.link(base, vivid); g.link(g.node("Constant", r=1 - L["sat"]), vivid, "Fraction")
    n = g.tex("Normal", NORMAL, uv, "NORMAL"); flat = g.node("Constant3Vector", constant=unreal.LinearColor(0, 0, 1, 0)); nn = g.op("LinearInterpolate", flat, (n, "RGB"), g.num("Bump", L["bump"]))
    t = g.node("SubstrateToonBSDF"); g.link(g.op("Saturate", g.op("Multiply", vivid, g.col("Wash", unreal.LinearColor(1, 1, 1, 1)))), t, "BaseColor"); g.link(g.num("Metal", 0), t, "Metallic"); g.link(g.num("Specular", .5), t, "Specular"); g.link(g.num("Rough", .45), t, "Roughness"); g.link(nn, t, "Normal")
    g.link(g.node("SubstrateToonProfileParameter", parameter_name="Profile", toon_profile=profile(look)), t, "ToonProfile"); g.out(t, "FRONT_MATERIAL"); cut and g.out((c, "A"), "OPACITY_MASK"); m = g.done(); [MEL.set_material_usage(m, getattr(unreal.MaterialUsage, "MATUSAGE_" + u)) for u in ("SKELETAL_MESH", "MORPH_TARGETS")]; EAL.save_loaded_asset(m); return m
INK = """float2 px = View.ViewSizeAndInvSize.zw * W * View.ViewSizeAndInvSize.y / 1080.0; float2 uv = GetDefaultSceneTextureUV(Parameters, 14);
float d = CalcSceneDepth(uv); float3 n = SceneTextureLookup(uv, 8, false).xyz; float de = 0, ne = 0;
float2 o[4] = {float2(1,0), float2(-1,0), float2(0,1), float2(0,-1)};
for (int i = 0; i < 4; i++) { float2 q = uv + o[i] * px; float dd = CalcSceneDepth(q); de += dd; ne = max(ne, 1 - dot(n, SceneTextureLookup(q, 8, false).xyz)); }
de = abs(de - 4 * d) / max(d, 1);
float ink = max(smoothstep(.012, .03, de), smoothstep(.35, .7, ne)); ink *= saturate(1.25 - d / Far);
if (Only > .5) { float gap = SceneTextureLookup(uv, 13, false).r - d; for (int k = 0; k < 4; k++) { float2 v = uv + o[k] * px; gap = min(gap, SceneTextureLookup(v, 13, false).r - CalcSceneDepth(v)); } ink *= gap < 4 ? 1 : 0; }
return lerp(SceneTextureLookup(uv, 14, false).rgb, Ink.rgb, ink * Strength);"""
def lines(look, only=False):
    """only: ink on things with custom depth (the figures) and none on the painted set."""
    L = LOOK[look]; name = "M_Ink_" + safe(look) + ("_figures" if only else ""); m = asset(f"{MAT}/{name}")
    if m: return m
    g = Graph(name, unreal.MaterialShadingModel.MSM_UNLIT, material_domain=unreal.MaterialDomain.MD_POST_PROCESS, blendable_location=unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    def inp(n): return put(unreal.CustomInput(), input_name=n)
    c = g.node("Custom", code=INK, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, inputs=[inp(x) for x in ("W", "Ink", "Far", "Strength", "Only", "Keep", "Keep2", "Keep3")])
    for n, a in (("W", g.num("Width", L["line"])), ("Ink", g.col("Ink", linear(L["ink"]))), ("Far", g.num("Far", 12000)), ("Strength", g.num("Strength", .92)), ("Only", g.num("Only", 1 if only else 0))): g.link(a, c, n)
    for i, n in ((unreal.SceneTextureId.PPI_WORLD_NORMAL, "Keep"), (unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0, "Keep2"), (unreal.SceneTextureId.PPI_CUSTOM_DEPTH, "Keep3")): g.link((g.node("SceneTexture", scene_texture_id=i), "Color"), c, n)
    g.out(c, "EMISSIVE_COLOR"); MEL.recompile_material(g.m); MEL.get_statistics(g.m); EAL.save_loaded_asset(g.m); return g.m
BRUSH = """float2 px = View.ViewSizeAndInvSize.zw * Size * View.ViewSizeAndInvSize.y / 1080.0; float2 uv = GetDefaultSceneTextureUV(Parameters, 14); float3 own = SceneTextureLookup(uv, 14, false).rgb;
float d = CalcSceneDepth(uv); float cd = SceneTextureLookup(uv, 13, false).r; if (cd < d + 3) return own;
float2 q[8] = {float2(1,.41), float2(.41,1), float2(-.41,1), float2(-1,.41), float2(-1,-.41), float2(-.41,-1), float2(.41,-1), float2(1,-.41)}; float3 sum = 0; float total = 0;
for (int k = 0; k < 8; k++) { float3 m = 0, m2 = 0; float n = 0; float2 a = normalize(q[k]), b = float2(-a.y, a.x);
  for (int i = 0; i < 5; i++) for (int j = -i; j <= i; j++) { if (abs(j) > 2) continue; float2 v = ClampSceneTextureUV(uv + (a * i + b * j * .6) * px, 14); float3 c = SceneTextureLookup(v, 14, false).rgb; m += c; m2 += c * c; n += 1; }
  m /= n; m2 = abs(m2 / n - m * m); float e = min((m2.r + m2.g + m2.b) * 900, 1000); float w = 1 / (1 + e * e * e * e); sum += m * w; total += w; }
float3 r = sum / max(total, 1e-12); float g = dot(r, float3(.3, .59, .11)); r = lerp(g.xxx, r, Vivid); return saturate(r);"""
def brush(size=1.6, vivid=1.25):
    """A post material that turns the photograph into flat brush strokes, as the painted backgrounds of animated films are. Things with custom depth (the figures) stay as they are."""
    m = asset(f"{MAT}/M_Brush")
    if not m:
        g = Graph("M_Brush", unreal.MaterialShadingModel.MSM_UNLIT, material_domain=unreal.MaterialDomain.MD_POST_PROCESS, blendable_location=unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING); names = ("Size", "Vivid", "Keep", "Keep2"); c = g.node("Custom", code=BRUSH, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, inputs=[put(unreal.CustomInput(), input_name=x) for x in names]); g.link(g.num("Size", 1.6), c, "Size"); g.link(g.num("Vivid", 1.25), c, "Vivid")
        for i, n in ((unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0, "Keep"), (unreal.SceneTextureId.PPI_CUSTOM_DEPTH, "Keep2")): g.link((g.node("SceneTexture", scene_texture_id=i), "Color"), c, n)
        g.out(c, "EMISSIVE_COLOR"); MEL.recompile_material(g.m); MEL.get_statistics(g.m); EAL.save_loaded_asset(g.m); m = g.m
    i = make(f"{MAT}/I_Brush_{key(size, vivid)}", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(i, m); MEL.set_material_instance_scalar_parameter_value(i, "Size", float(size)); MEL.set_material_instance_scalar_parameter_value(i, "Vivid", float(vivid)); MEL.update_material_instance(i); EAL.save_loaded_asset(i); return i
def painted(world, figures=(), look="anime", size=1.6, vivid=1.25, line=True, wash="#FFFFFF"):
    """Animated-film picture: the set keeps its real light but is painted with the brush, the figures (names of actors) become cel drawings with ink lines. wash: a thin colour over the figures that ties them to the light of the scene, e.g. #F0D2BC towards evening; white skin in the sun looks cut out without it."""
    n = 0
    for f in figures:
        for c in world.things[f].get_components_by_class(unreal.MeshComponent):
            put(c, render_custom_depth=True)
            for i in range(c.get_num_materials()):
                m = c.get_material(i)
                if m: c.set_material(i, washed(drawn_of(m, look), wash)); n += 1
    L = [brush(size, vivid)] + ([lines(look, True)] if line and LOOK[look]["line"] else []); s = world.pp.settings; s.set_editor_property("weighted_blendables", unreal.WeightedBlendables(array=[unreal.WeightedBlendable(weight=1, object=x) for x in L])); world.pp.set_editor_property("settings", s); world.post(motion_blur_amount=0.0); return n      # drawings do not blur, and blurred ink lines double
def washed(m, colour):
    """The same drawn material under a thin wash of colour."""
    if m.get_name().startswith("W_"): m = m.get_editor_property("parent")      # the last wash comes off first
    if colour.upper() == "#FFFFFF" or not m.get_base_material().get_name().startswith("M_Toon"): return m
    path = f"{MAT}/W_{safe(m.get_name())}_{key(colour, m.get_path_name())}"; w = asset(path)
    if not w: w = make(path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(w, m); MEL.set_material_instance_vector_parameter_value(w, "Wash", linear(colour)); MEL.update_material_instance(w); EAL.save_loaded_asset(w)
    return w
def drawn_of(mat, look):
    """The drawn twin of a photographic material: same picture and colour, other light."""
    path = f"{MAT}/T_{safe(look)}_{safe(mat.get_name())}_{key(mat.get_path_name())}"; old = asset(path)
    if old: return old
    base = mat.get_base_material(); 
    if base.get_editor_property("blend_mode") == unreal.BlendMode.BLEND_TRANSLUCENT or base.get_name().startswith(("M_Glow", "M_Screen", "M_Toon")): return mat
    if base.get_editor_property("shading_model") == unreal.MaterialShadingModel.MSM_UNLIT: return mat      # drawn eyes, glowing signs: already flat
    cut = base.get_editor_property("blend_mode") == unreal.BlendMode.BLEND_MASKED; tex = list(MEL.get_material_used_textures(mat)) if hasattr(MEL, "get_material_used_textures") else []; m = make(path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.set_material_instance_parent(m, master(look, cut))
    if base.get_name() in ("M_Surface", "M_Coat", "M_Cloth"):
        for k in ("Colour", "Normal"): MEL.set_material_instance_texture_parameter_value(m, k, MEL.get_material_instance_texture_parameter_value(mat, k))
        for k in ("Size", "TintGain", "TintMix", "Metal"): MEL.set_material_instance_scalar_parameter_value(m, k, MEL.get_material_instance_scalar_parameter_value(mat, k))
        MEL.set_material_instance_vector_parameter_value(m, "Tint", MEL.get_material_instance_vector_parameter_value(mat, "Tint"))
    else:
        inst = isinstance(mat, unreal.MaterialInstance); P = {str(n): (MEL.get_material_instance_texture_parameter_value(mat, n) if inst else MEL.get_material_default_texture_parameter_value(mat, n)) for n in MEL.get_texture_parameter_names(base)}; names = [(k.lower(), t) for k, t in P.items() if t and t in tex] + [(t.get_name().lower(), t) for t in tex]
        for ours, words in (("Colour", ("diff", "basecol", "base_col", "albedo", "colour", "color", "_bc", "_d", "_b")), ("Normal", ("bump", "normal", "_n"))):
            t = next((t for w in words for k, t in names if w in k and not (ours == "Colour" and any(x in k for x in ("nor", "rough", "metal", "mask", "shade")))), None)
            if t and (ours != "Normal" or t.get_editor_property("compression_settings") == unreal.TextureCompressionSettings.TC_NORMALMAP): MEL.set_material_instance_texture_parameter_value(m, ours, t)
        cols = {str(n).lower(): MEL.get_material_instance_vector_parameter_value(mat, n) for n in MEL.get_vector_parameter_names(base)} if inst else {}
        if not any("diff" in k or "col" in k or "albedo" in k or "base" in k for k, _ in names):
            c = next((v for w in ("base", "albedo", "diff", "tint", "color", "colour") for k, v in cols.items() if w in k), None)
            if c: MEL.set_material_instance_vector_parameter_value(m, "Tint", c); MEL.set_material_instance_scalar_parameter_value(m, "TintMix", 1.0)
    MEL.update_material_instance(m); EAL.save_loaded_asset(m); return m
def change(world, look):
    n = 0
    for a in world.eas.get_all_level_actors():
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            for i in range(c.get_num_materials()):
                m = c.get_material(i)
                if m: c.set_material(i, drawn_of(m, look)); n += 1
    L = LOOK[look]; blend = unreal.WeightedBlendables(array=[unreal.WeightedBlendable(weight=1, object=lines(look))] if L["line"] else []); world.pp.settings; s = world.pp.settings; s.set_editor_property("weighted_blendables", blend); world.pp.set_editor_property("settings", s)
    world.post(bloom_intensity=.5, vignette_intensity=0, ambient_occlusion_intensity=0, lumen_scene_detail=1); return n
