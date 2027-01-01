"""Free material, furniture, plants, rocks and real skies of Poly Haven (CC0). Files are fetched once and kept in the project."""
from .base import *
API = "https://api.polyhaven.com"
_index = {}
def index(kind):
    if kind not in _index:
        p = os.path.join(CACHE, "index", kind + ".json"); fetch(f"{API}/assets?t={kind}", p); _index[kind] = json.load(open(p, encoding="utf-8"))
    return _index[kind]
def find(kind, *words, n=30):
    """find('models', 'chair') find('textures', 'wood', 'floor') find('hdris', 'sunset'): names, best known first."""
    d = index(kind); hit = lambda k, v: all(any(w.lower() in str(x).lower() for x in [k, v.get("name"), *v["categories"], *v.get("tags", [])]) for w in words)
    return sorted((k for k, v in d.items() if hit(k, v)), key=lambda k: -d[k].get("download_count", 0))[:n]
def thumbs(names): return [f"https://cdn.polyhaven.com/asset_img/thumbs/{n}.png?width=256&height=256" for n in names]
def files(name):
    p = os.path.join(CACHE, "index", "f_" + name + ".json"); fetch(f"{API}/files/{name}", p); return json.load(open(p, encoding="utf-8"))
def _import(path, folder, name, kind=None):
    dest = f"{folder}/{name}"
    if asset(dest): return asset(dest)
    t = put(unreal.AssetImportTask(), filename=path, destination_path=folder, destination_name=name, automated=True, save=True, replace_existing=True)
    try: AT.import_asset_tasks([t])
    except RuntimeError:      # an unrelated complaint of a MetaHuman's control board reaches whoever imports next
        if not asset(dest): raise
    a = asset(dest)
    if a and kind == "normal": put(a, compression_settings=unreal.TextureCompressionSettings.TC_NORMALMAP, srgb=False)
    if a and kind == "mask": put(a, compression_settings=unreal.TextureCompressionSettings.TC_MASKS, srgb=False)
    if a and kind: EAL.save_loaded_asset(a)
    return a
def surface(name, res="2k"):
    """(colour, normal, AO/roughness/metal) textures and the real size of one tile in cm."""
    f = files(name); out = []
    for k, kind in (("Diffuse", None), ("nor_dx", "normal"), ("arm", "mask")):
        e = f.get(k) or {}; r = res if res in e else next(iter(e), None)
        if not r: out.append(None); continue
        u = e[r]["jpg"]["url"]; out.append(_import(fetch(u, os.path.join(CACHE, "tex", u.rsplit("/", 1)[1])), KIT + "/Tex", f"{safe(name)}_{k}_{r}", kind))
    size = (index("textures").get(name, {}).get("dimensions") or [2000])[0] / 10
    return (*out, max(20, min(1000, size)))
def sky(name, res="4k"):
    u = files(name)["hdri"][res]["hdr"]["url"]; return _import(fetch(u, os.path.join(CACHE, "sky", u.rsplit("/", 1)[1])), KIT + "/Sky", f"{safe(name)}_{res}")
def model(name, res="2k"):
    """All static meshes of a Poly Haven model."""
    folder = f"{KIT}/Models/{safe(name)}"
    if not EAL.does_directory_exist(folder):
        main = [fetch(*x) for x in _parts(name, res)][0]
        AT.import_asset_tasks([put(unreal.AssetImportTask(), filename=main, destination_path=folder, automated=True, save=True, replace_existing=True)])
    for p in EAL.list_assets(folder, recursive=True):      # leaves come in as coloured glass: the curtain behind shines over them and they throw no shadow. Cut out, they are leaves
        m = unreal.load_asset(p); o = isinstance(m, unreal.MaterialInstanceConstant) and m.get_editor_property("base_property_overrides")
        if o and o.get_editor_property("blend_mode") not in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED) and not re.search("glass|lens|water|liquid|bottle|bulb|crystal|jar|(^|_)ice|shade|plastic|window|flame", m.get_name().lower()): put(o, override_blend_mode=True, blend_mode=unreal.BlendMode.BLEND_MASKED, two_sided=True, override_two_sided=True); put(m, base_property_overrides=o); MEL.set_material_instance_scalar_parameter_value(m, "AlphaMode", 1.0); MEL.update_material_instance(m); EAL.save_loaded_asset(m)
    return meshes_in(folder)
def _parts(name, res):
    f = files(name); e = f["gltf"]; e = e[res if res in e else next(iter(e))]["gltf"]; d = os.path.join(CACHE, "models", name)
    return [(e["url"], os.path.join(d, name + ".gltf"))] + [(v["url"], os.path.join(d, *[x for x in k.split("/") if x != ".."])) for k, v in e["include"].items()]
def prefetch(models=(), surfaces=(), res="2k"):
    """Download many at once in the background; returns a tick() for the live session. Importing afterwards is quick."""
    import concurrent.futures as cf
    pool = cf.ThreadPoolExecutor(12)
    def surf(n): f = files(n); return [fetch(f[k][res]["jpg"]["url"], os.path.join(CACHE, "tex", f[k][res]["jpg"]["url"].rsplit("/", 1)[1])) for k in ("Diffuse", "nor_dx", "arm") if k in f and res in f[k]]
    def mod(n): return [fetch(*x) for x in _parts(n, res)]
    jobs = {pool.submit(mod, n): n for n in models}; jobs.update({pool.submit(surf, n): n for n in surfaces})
    def tick(dt):
        if all(j.done() for j in jobs): return {"done": len(jobs), "failed": {jobs[j]: str(j.exception())[:120] for j in jobs if j.exception()}}
    return tick
def meshes_in(folder):
    out = [unreal.load_asset(p) for p in EAL.list_assets(folder, recursive=True)]; return [m for m in out if isinstance(m, unreal.StaticMesh)]

_groups = {}
def pieces(name, res="2k"):
    """A download often holds several variants side by side, each of several parts. One entry per variant: (parts, centre of its base, size)."""
    if name in _groups: return _groups[name]
    left = [(m, m.get_bounding_box()) for m in model(name, res)]; out = []
    while left:
        g = [left.pop(0)]; grew = True
        while grew:
            grew = False
            for x in list(left):
                if any(a.min.x < x[1].max.x + 1 and x[1].min.x < a.max.x + 1 and a.min.y < x[1].max.y + 1 and x[1].min.y < a.max.y + 1 for _, a in g): g.append(x); left.remove(x); grew = True
        lo = [min(getattr(b.min, k) for _, b in g) for k in "xyz"]; hi = [max(getattr(b.max, k) for _, b in g) for k in "xyz"]
        out.append(([m for m, _ in g], ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]), tuple(round(h - l) for l, h in zip(lo, hi))))
    _groups[name] = sorted(out, key=lambda x: x[1][0]); return _groups[name]

def scans(*names):
    """Meshes of downloaded Megascans things whose folder starts with one of the names, e.g. scans('Old_Gravestone', 'Mossy_Gravestone'). Always in the same order; the last ones of a plant can be mere cards for far away (m.get_num_triangles(0) < 200)."""
    root = "/Game/Fab/Megascans"; out = [unreal.load_asset(p) for p in sorted(EAL.list_assets(root, recursive=True)) if "/Surfaces/" not in p and any(p[len(root) + 1:].split("/")[1].lower().startswith(n.lower()) for n in names)]
    return [m for m in out if isinstance(m, unreal.StaticMesh)]
SCAN = {}      # real size of one tile in cm, where the store says so; the rest is taken as 200
def scan(name):
    """Colour, normal, AO/roughness/metal of a downloaded Megascans surface whose folder starts with the name, e.g. 'Bardiglio_Marble'."""
    root = "/Game/Fab/Megascans/Surfaces"; t = [unreal.load_asset(p) for p in EAL.list_assets(root, recursive=True) if p[len(root) + 1:].lower().startswith(name.lower())]; t = [x for x in t if isinstance(x, unreal.Texture2D)]
    if not t: raise RuntimeError(f"no downloaded surface called {name}")
    pick = lambda *k: next((x for x in t if x.get_name().endswith(k)), None); a = pick("_ORM", "_ARM", "_OcclusionRoughnessMetallic")
    for x in t:
        if x.get_editor_property("virtual_texture_streaming"): put(x, virtual_texture_streaming=False); EAL.save_loaded_asset(x)
    if a and a.get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_MASKS: put(a, compression_settings=unreal.TextureCompressionSettings.TC_MASKS, srgb=False); EAL.save_loaded_asset(a)
    c = pick("_B", "_BC", "_D", "_BaseColor"); return c, pick("_N", "_Normal"), a, SCAN.get(name, 200)
