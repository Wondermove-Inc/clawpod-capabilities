"""Runs inside the open Unreal editor. ue.py puts code into Saved/unreal-kit/in; it is run on the editor's own thread and its output goes to out/<name>.json.
Code may define `def tick(dt)`: it is then called every frame until it returns something other than None (renders, downloads, play tests)."""
import contextlib, io, json, os, sys, time, traceback, unreal
ROOT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "unreal-kit"); IN, OUT = ROOT + "/in", ROOT + "/out"
HERE = os.environ.get("UNREAL_KIT") or os.path.dirname(os.path.abspath(__file__))
if os.path.dirname(HERE) not in sys.path: sys.path.insert(0, os.path.dirname(HERE))
HEAD = "from kit import *\n"
state = {"job": None}
def finish(ok):
    j = state["job"]; state["job"] = None; os.makedirs(OUT, exist_ok=True); path = f"{OUT}/{j['name']}"
    with open(path + ".tmp", "w", encoding="utf-8") as f: json.dump({"ok": ok, "out": j["buf"].getvalue(), "result": j.get("result"), "seconds": round(time.time() - j["t"], 1)}, f, ensure_ascii=False, default=str)
    os.replace(path + ".tmp", path + ".json")
    try: os.remove(ROOT + "/busy")
    except OSError: pass
def trace(): return "".join(l for l in traceback.format_exc().splitlines(True) if "live.py" not in l and "contextlib.redirect" not in l and "~~~" not in l)
def step(dt):
    os.makedirs(IN, exist_ok=True)      # importers tidy empty folders away
    j = state["job"]
    if not j:
        names = sorted(x for x in os.listdir(IN) if x.endswith(".py"))
        if not names: return
        path = IN + "/" + names[0]
        with open(path, "rb") as f: raw = f.read()
        os.remove(path); code = next((raw.decode(e) for e in ("utf-8-sig", "utf-16", "cp949") if _reads(raw, e)), raw.decode("utf-8", "replace"))
        with open(ROOT + "/busy", "w") as f: f.write(names[0][:-3])
        for m in [m for m in sys.modules if m == "kit" or m.startswith("kit.")]: del sys.modules[m]      # a changed kit counts at once
        j = state["job"] = {"name": names[0][:-3], "buf": io.StringIO(), "t": time.time(), "env": {"__name__": "__main__", "unreal": unreal}}
        try:
            with contextlib.redirect_stdout(j["buf"]):
                if names[0] != "0quit.py": exec(HEAD, j["env"])
                exec(compile(code, "step", "exec"), j["env"])
        except BaseException: j["buf"].write(trace()); return finish(False)
        if not callable(j["env"].get("tick")): j["result"] = j["env"].get("result"); return finish(True)
        return
    try:
        with contextlib.redirect_stdout(j["buf"]): r = j["env"]["tick"](dt)
    except BaseException: j["buf"].write(trace()); return finish(False)
    if r is not None: j["result"] = r; finish(True)
def _reads(raw, e):
    if e == "utf-16" and raw[:2] not in (b"\xff\xfe", b"\xfe\xff"): return False
    try: raw.decode(e); return True
    except UnicodeError: return False
if hasattr(unreal, "_kit_live"): unreal.unregister_slate_post_tick_callback(unreal._kit_live)
unreal._kit_live = unreal.register_slate_post_tick_callback(step)
unreal.AssetRegistryHelpers.get_asset_registry().wait_for_completion()      # until then downloaded things seem to be missing
os.makedirs(ROOT, exist_ok=True); open(ROOT + "/ready", "w").close(); unreal.log("KIT READY " + ROOT)
