#!/usr/bin/env python3
"""Runs on the user's computer (Mac, Windows, Linux; plain Python 3.8 or newer, or the Python inside Unreal). One project, one editor kept open without a window.

  python3 ue.py find                       Unreal versions, graphics card, free space, whether the project can start
  python3 ue.py new <project folder>       make the project (settings for film quality, plugins)
  python3 ue.py start <project folder>     start the editor in the background; returns at once
  python3 ue.py ready <project folder>     wait until it answers (first start: several minutes)
  python3 ue.py do <project folder> [seconds] < code.py     run code in the editor, print what it printed
  python3 ue.py wait <project folder> [seconds]             go on waiting for an answer that takes long
  python3 ue.py log <project folder>       what the editor is busy with, errors, free space
  python3 ue.py stop <project folder>      quit the editor
"""
import glob, json, os, platform, re, shutil, subprocess, sys, time
SYS = platform.system(); MAC, WIN = SYS == "Darwin", SYS == "Windows"
for s in (sys.stdout, sys.stderr):
    if hasattr(s, "reconfigure"): s.reconfigure(encoding="utf-8", errors="replace")
KIT = os.path.dirname(os.path.abspath(__file__))
PLUGINS = ["PythonScriptPlugin", "EditorScriptingUtilities", "SequencerScripting", "MovieRenderPipeline", "GeometryScripting", "HDRIBackdrop", "SunPosition", "AllToolsets", "PCG", "Fab", "ChaosVehiclesPlugin", "EnhancedInput", "Water", "Volumetrics", "ProceduralVegetationEditor", "HairStrands", "MetaHumanCharacter", "GaussianSplat", "MetaHuman"]
ENGINE = """[/Script/Engine.RendererSettings]
r.Nanite.Foliage=True
r.DynamicGlobalIlluminationMethod=1
r.ReflectionMethod=1
r.Shadow.Virtual.Enable=1
r.GenerateMeshDistanceFields=True
r.RayTracing=True
r.Lumen.HardwareRayTracing=True
r.PathTracing=True
r.SkinCache.CompileShaders=True
r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange=True
r.AllowStaticLighting=False
r.Substrate=True
r.VirtualTextures=True
r.CustomDepth=3
r.Shadow.Virtual.OnePassProjection.MaxLightsPerPixel=32

[/Script/MacTargetPlatform.MacTargetSettings]
-TargetedRHIs=SF_METAL_SM5
+TargetedRHIs=SF_METAL_SM6

[/Script/WindowsTargetPlatform.WindowsTargetSettings]
DefaultGraphicsRHI=DefaultGraphicsRHI_DX12
-D3D12TargetedShaderFormats=PCD3D_SM5
+D3D12TargetedShaderFormats=PCD3D_SM6
"""
def run(*a):
    try: return subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=25).stdout
    except (OSError, subprocess.TimeoutExpired): return ""
def engines():
    """[(version, engine folder)], newest first."""
    roots = [os.environ.get("UE_ROOT", "")] + (glob.glob("/Users/Shared/Epic Games/UE_*") + glob.glob("/Volumes/*/UE_*") + glob.glob("/Volumes/*/*/UE_*") if MAC else [])
    if WIN:
        for d in "CDEFGH": roots += glob.glob(d + ":\\Program Files\\Epic Games\\UE_*") + glob.glob(d + ":\\Epic Games\\UE_*") + glob.glob(d + ":\\UE_*")
        try:
            with open(os.path.join(os.environ.get("ProgramData", "C:\\ProgramData"), "Epic", "UnrealEngineLauncher", "LauncherInstalled.dat"), encoding="utf-8") as f: roots += [x["InstallLocation"] for x in json.load(f)["InstallationList"] if str(x.get("AppName", "")).startswith("UE_")]
        except (OSError, ValueError, KeyError): pass
    if SYS == "Linux": roots += glob.glob(os.path.expanduser("~/Unreal*")) + glob.glob("/opt/unreal*") + glob.glob(os.path.expanduser("~/UE_*"))
    out = {}
    for r in filter(None, roots):
        try:
            with open(os.path.join(r, "Engine", "Build", "Build.version"), encoding="utf-8") as f: v = json.load(f)
            out[os.path.realpath(r)] = (v["MajorVersion"], v["MinorVersion"], v["PatchVersion"])
        except (OSError, ValueError, KeyError): pass
    return sorted(((v, r) for r, v in out.items()), reverse=True)
def editor(root): return os.path.join(root, "Engine", "Binaries", *(("Mac", "UnrealEditor-Cmd") if MAC else ("Win64", "UnrealEditor-Cmd.exe") if WIN else ("Linux", "UnrealEditor-Cmd")))
def free(path):
    while not os.path.exists(path): path = os.path.dirname(path)
    return shutil.disk_usage(path).free / 1e9
def graphics():
    if MAC: return run("sysctl", "-n", "machdep.cpu.brand_string").strip() + f", {int(run('sysctl', '-n', 'hw.memsize') or 0) / 2 ** 30:.0f} GB"
    n = run("nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader").strip()
    return n or (run("powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController).Name").strip() if WIN else run("sh", "-c", "lspci | grep -iE 'vga|3d'").strip())
def P(folder): f = os.path.abspath(os.path.expanduser(folder)); return dict(root=f, name=re.sub(r"\W+", "", os.path.basename(f), flags=re.A) or "Project", kit=os.path.join(f, "Saved", "unreal-kit"))
def project(p): u = glob.glob(os.path.join(p["root"], "*.uproject")); return u[0] if u else os.path.join(p["root"], p["name"] + ".uproject")
def pid(p):
    """The running editor of this project, if any."""
    try:
        with open(os.path.join(p["kit"], "pid")) as f: n = int(f.read())
    except (OSError, ValueError): return None
    if WIN: return n if f'"{n}"' in run("tasklist", "/FI", f"PID eq {n}", "/FO", "CSV", "/NH") else None
    try: os.kill(n, 0); return n
    except OSError: return None
def find():
    e = engines(); print("graphics:", graphics() or "unknown"); print(f"free on this disk: {free(os.path.expanduser('~')):.0f} GB (the engine takes about 45, a project with real material 10 to 60)")
    if not e: print("Unreal Engine: not found. The user installs it with the Epic Games Launcher (free, needs an Epic account); see references/computer.md"); return 1
    for v, r in e: print("Unreal Engine", ".".join(map(str, v)), r, "" if v >= (5, 8, 0) else "(older than 5.8: drawn looks, the Fab tools and text blueprints are missing)")
    others = run("ps", "-axo", "pid,args") if not WIN else run("tasklist", "/FO", "CSV", "/NH"); n = [l.strip()[:140] for l in others.splitlines() if re.search(r"UnrealEditor(-Cmd)?(\.exe)?[\" ]", l)]
    if n: print("already open:", *n, sep="\n  ")
    return 0
def engine(u, e):
    """The engine a project is made for, or the newest."""
    try:
        with open(u, encoding="utf-8-sig") as f: want = json.load(f).get("EngineAssociation", "")
    except (OSError, ValueError): want = ""
    return next((r for v, r in e if f"{v[0]}.{v[1]}" == want), e[0][1])
def new(folder):
    p = P(folder); e = engines()
    if not e: return find()
    u = project(p); there = {os.path.basename(x)[:-8] for x in glob.glob(os.path.join(glob.escape(engine(u, e)), "Engine", "Plugins", "**", "*.uplugin"), recursive=True)}; wanted = [n for n in PLUGINS if n in there or not there]      # 5.8 has no splats; a name the engine does not know stops it
    if os.path.exists(u):
        with open(u, encoding="utf-8-sig") as f: d = json.load(f)
        have = {x["Name"] for x in d.setdefault("Plugins", [])}; more = [n for n in wanted if n not in have]; d["Plugins"] += [{"Name": n, "Enabled": True} for n in more]
        if more:
            with open(u, "w", encoding="utf-8") as f: json.dump(d, f, indent=1)
        ini = os.path.join(p["root"], "Config", "DefaultEngine.ini"); os.makedirs(os.path.dirname(ini), exist_ok=True); t = ""
        if os.path.exists(ini):
            with open(ini, encoding="utf-8-sig") as f: t = f.read()
        head = ENGINE.split("\n")[0]
        lines = [l for l in ENGINE.split("\n\n")[0].split("\n")[1:] if l and not re.search("(?m)^" + re.escape(l.split("=")[0]) + r"\s*=", t)]      # what the kit counts on and the project does not say; its own choices stay
        if lines:
            more += [l.split("=")[0] for l in lines]; t = t.replace(head, head + "\n" + "\n".join(lines), 1) if head in t else head + "\n" + "\n".join(lines) + "\n\n" + t
            with open(ini, "w", encoding="utf-8") as f: f.write(t)
        print("the project is there already:", u, *(["- switched on, counts after the next start:", *more] if more else []))
    else:
        os.makedirs(os.path.join(p["root"], "Content"), exist_ok=True); os.makedirs(os.path.join(p["root"], "Config"), exist_ok=True); v = e[0][0]
        with open(u, "w", encoding="utf-8") as f: json.dump({"FileVersion": 3, "EngineAssociation": f"{v[0]}.{v[1]}", "Category": "", "Description": "", "Plugins": [{"Name": n, "Enabled": True} for n in wanted]}, f, indent=1)
        with open(os.path.join(p["root"], "Config", "DefaultEngine.ini"), "w", encoding="utf-8") as f: f.write(ENGINE)
        print("made", u)
    return 0
def start(folder):
    p = P(folder)
    if pid(p): print("already running, process", pid(p)); return 0
    e = engines()
    if not e: return find()
    u = project(p)
    if not os.path.exists(u): new(folder); u = project(p)
    if free(p["root"]) < 15: print(f"only {free(p['root']):.0f} GB free: the first start alone needs about 10")
    for d in ("in", "out"):
        q = os.path.join(p["kit"], d); os.makedirs(q, exist_ok=True); [os.remove(x) for x in glob.glob(os.path.join(q, "*"))]
    flag = os.path.join(p["kit"], "ready")
    if os.path.exists(flag): os.remove(flag)
    root = engine(u, e); live = os.path.join(KIT, "live.py").replace("\\", "/")
    log = open(os.path.join(p["kit"], "editor.log"), "w", encoding="utf-8"); cmd = [editor(root), u, "-RenderOffscreen", "-unattended", "-nosplash", "-nosound", "-stdout", "-FullStdOutLogOutput", f"-ExecCmds=py {live}"]
    env = {**os.environ, "UNREAL_KIT": KIT}; k = dict(creationflags=0x00000200 | 0x08000000) if WIN else dict(start_new_session=True)
    q = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, cwd=p["root"], **k)
    with open(os.path.join(p["kit"], "pid"), "w") as f: f.write(str(q.pid))
    print("starting, process", q.pid, "- next: ue.py ready", p["root"]); return 0
def tail(p, n=6, pat=None):
    try:
        with open(os.path.join(p["kit"], "editor.log"), "rb") as f: f.seek(0, 2); f.seek(max(0, f.tell() - 400000)); t = f.read().decode("utf-8", "replace").splitlines()
    except OSError: return []
    return [x[:240] for x in t if x.strip() and "statfs" not in x and "Condition failed" not in x and (not pat or re.search(pat, x))][-n:]
def ready(folder, seconds=100):
    p = P(folder); end = time.time() + float(seconds)
    while time.time() < end:
        if os.path.exists(os.path.join(p["kit"], "ready")): print("ready"); return 0
        if not pid(p): print("the editor is not running. Its last lines:", *tail(p, 8), sep="\n  "); return 1
        time.sleep(1)
    print("still starting (the first start prepares thousands of shaders: 3 to 10 minutes). Ask again: ue.py ready", *tail(p, 1), sep="\n  "); return 2
def answer(p, name, seconds):
    out = os.path.join(p["kit"], "out", name + ".json"); end = time.time() + float(seconds)
    while time.time() < end:
        if os.path.exists(out):
            with open(out, encoding="utf-8") as f: d = json.load(f)
            os.remove(out); print(d["out"], end="" if d["out"].endswith("\n") or not d["out"] else "\n"); r = d.get("result"); print("[ok]" if d["ok"] else "[FAILED]", "" if r is None else json.dumps(r, ensure_ascii=False), f"{d['seconds']} s"); return 0 if d["ok"] else 1
        if not pid(p): print("the editor ended while it worked on this (memory, or a crash). Last lines:", *tail(p, 8), sep="\n  "); print("start it again; everything saved is still there"); return 1
        time.sleep(.2)
    print(f"no answer yet after {seconds} s; it goes on working. Wait on: ue.py wait", p["root"], *tail(p, 2), sep="\n  "); return 2
def do(folder, seconds=90):
    p = P(folder)
    if not pid(p): print("no editor is running for this project: ue.py start", p["root"]); return 1
    code = sys.stdin.buffer.read(); name = f"{time.time_ns()}"; d = os.path.join(p["kit"], "in"); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name + ".part"), "wb") as f: f.write(code)
    os.replace(os.path.join(d, name + ".part"), os.path.join(d, name + ".py")); return answer(p, name, seconds)
def wait(folder, seconds=90):
    """The oldest question that has no answer yet, or answers nobody has read."""
    p = P(folder); a = sorted(glob.glob(os.path.join(p["kit"], "out", "*.json"))); b = sorted(glob.glob(os.path.join(p["kit"], "in", "*.py")))
    try:
        with open(os.path.join(p["kit"], "busy")) as f: busy = f.read().strip()
    except OSError: busy = ""
    name = os.path.basename(a[0])[:-5] if a else busy or (os.path.basename(b[0])[:-3] if b else "")
    if not name: print("nothing is waiting for an answer"); return 0
    return answer(p, name, seconds)
def log(folder):
    p = P(folder); print("running" if pid(p) else "not running", f"- {free(p['root']):.0f} GB free"); w = len(glob.glob(os.path.join(p["kit"], "in", "*.py"))); print(w, "waiting"); print("errors:", *tail(p, 6, r"Error:|Fatal|Failed to compile"), sep="\n  "); print("now:", *tail(p, 3), sep="\n  "); return 0
def stop(folder):
    p = P(folder); n = pid(p)
    if not n: print("not running"); return 0
    os.makedirs(os.path.join(p["kit"], "in"), exist_ok=True)
    with open(os.path.join(p["kit"], "in", "0quit.py"), "w") as f: f.write("import unreal\nunreal.SystemLibrary.quit_editor()\n")
    for _ in range(25):
        if not pid(p): print("closed"); return 0
        time.sleep(1)
    subprocess.run(["taskkill", "/PID", str(n), "/T", "/F"], capture_output=True) if WIN else os.kill(n, 9); print("closed by force (it was still busy)"); return 0
if __name__ == "__main__":
    c = {f.__name__: f for f in (find, new, start, ready, do, wait, log, stop)}; a = sys.argv[1:]
    if not a or a[0] not in c: print(__doc__); sys.exit(2)
    try: sys.exit(c[a[0]](*a[1:]))
    except TypeError as e: print(e); print(__doc__); sys.exit(2)
