"""Shared helpers of the kit: assets, folders, numbers. Everything is in centimetres and degrees; x forward, y right, z up."""
import hashlib, json, math, os, re, struct, urllib.request, zlib, unreal

MEL, EAL, AT = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools()
KIT = "/Game/Kit"
SAVED = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
CACHE = os.path.join(SAVED, "unreal-kit", "files"); os.makedirs(CACHE, exist_ok=True)
OUT = os.path.join(SAVED, "out"); os.makedirs(OUT, exist_ok=True)      # pictures and films, fetched from here
MAT = KIT + "/Mat_" + hashlib.sha1(b"".join(open(os.path.join(os.path.dirname(__file__), n), "rb").read() for n in ("materials.py", "toon.py"))).hexdigest()[:6]      # a changed kit makes new materials; levels made before keep theirs
def sub(c): return unreal.get_editor_subsystem(c)
def V(*a): a = a[0] if len(a) == 1 and not isinstance(a[0], (int, float)) else a; return a if isinstance(a, unreal.Vector) else unreal.Vector(*map(float, a))
def R(pitch=0, yaw=0, roll=0): return unreal.Rotator(roll=float(roll), pitch=float(pitch), yaw=float(yaw))
def T(at=(0, 0, 0), turn=0, scale=1): return unreal.Transform(V(at), turn if isinstance(turn, unreal.Rotator) else R(yaw=turn), V(scale, scale, scale) if isinstance(scale, (int, float)) else V(scale))
def put(o, **k):
    for a, b in k.items(): o.set_editor_property(a, b)
    return o
def key(*a): return hashlib.sha1(json.dumps(a, default=str, sort_keys=True).encode()).hexdigest()[:10]
def safe(s): s = re.sub(r"[^0-9A-Za-z_가-힣ㄱ-ㅣ]+", "_", str(s)).strip("_"); return s or "x"
def linear(hexa):
    h = hexa.lstrip("#"); h = "".join(c * 2 for c in h) if len(h) == 3 else h
    f = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return unreal.LinearColor(*[f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)], 1)
def kelvin(k):
    """Colour of a glowing body, linear, brightest channel 1."""
    t = k / 100; c = lambda v: max(0, min(1, v / 255))
    r = 1 if t <= 66 else c(329.7 * (t - 60) ** -.1332); g = c(99.47 * math.log(t) - 161.12) if t <= 66 else c(288.12 * (t - 60) ** -.0755); b = 1 if t >= 66 else 0 if t <= 19 else c(138.52 * math.log(t - 10) - 305.04)
    return unreal.LinearColor(*[v ** 2.2 for v in (r, g, b)], 1)
def make(path, cls, factory):
    """A new asset; an old one of the same name goes first (the engine crashes on nodes for an asset it refused to make)."""
    if EAL.does_asset_exist(path): EAL.delete_asset(path)
    folder, name = path.rsplit("/", 1); a = AT.create_asset(name, folder, cls, factory)
    if not a: raise RuntimeError("could not make " + path)
    return a
def asset(path): return unreal.load_asset(path) if EAL.does_asset_exist(path) else None
def fetch(url, path):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "unreal-kit/1.0"}), timeout=120) as a, open(path + ".part", "wb") as f: f.write(a.read())
        os.replace(path + ".part", path)
    return path
def png(path):
    """(width, height, rows of RGB(A) bytes, channels) of an 8-bit PNG, without any library."""
    d = open(path, "rb").read(); p, z = 8, b""
    while p < len(d):
        n, k = struct.unpack(">I4s", d[p:p + 8])
        if k == b"IHDR": w, h, depth, kind = struct.unpack(">IIBB", d[p + 8:p + 18])
        if k == b"IDAT": z += d[p + 8:p + 8 + n]
        p += n + 12
    c = {0: 1, 2: 3, 4: 2, 6: 4}[kind]; raw = zlib.decompress(z); s = w * c; prev = bytearray(s); rows = []
    for y in range(h):
        f = raw[y * (s + 1)]; r = bytearray(raw[y * (s + 1) + 1:(y + 1) * (s + 1)])
        for i in range(s if f else 0):
            a = r[i - c] if i >= c else 0; b = prev[i]; q = prev[i - c] if i >= c else 0
            if f == 1: v = a
            elif f == 2: v = b
            elif f == 3: v = (a + b) >> 1
            else: e = a + b - q; v = min((abs(e - a), 0, a), (abs(e - b), 1, b), (abs(e - q), 2, q))[2]
            r[i] = (r[i] + v) & 255
        rows.append(r); prev = r
    return w, h, rows, c
def breathe():
    """Frees the memory of scenes no longer open. World() does it at every change of scene; a graphics card that runs out ends the editor."""
    unreal.SystemLibrary.collect_garbage(); w = sub(unreal.UnrealEditorSubsystem).get_editor_world(); [unreal.SystemLibrary.execute_console_command(w, c) for c in ("r.Streaming.PoolSize 2500", "r.RHI.FlushResources", "obj gc")]
