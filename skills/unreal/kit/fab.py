"""Epic's Fab store from inside the editor: free, commercially licensed things only. Signing in and accepting the Fab EULA are the user's own steps."""
import time
from .base import *
_o = lambda: unreal.FabToolset.get_default_object()
FORMATS = "unreal-engine,glb,gltf,fbx,converted-files"; MEGASCANS = "o-cbf5bbfdb340d6a839b5520cb31328"
def job(make, wait=45):
    """Several calls at once; tick() for the live session. make() -> {name: running call}."""
    J = make(); t = time.time(); out = {}
    def tick(dt):
        if all(v.is_complete for v in J.values()) or time.time() - t > wait:
            for k, v in J.items(): out[k] = json.loads(v.value) if v.is_complete and v.value else {"error": str(v.error or "no answer")}
            return out
    return tick
def search(q, n=16, types="", seller="", free=True, stars=0):
    """Running search. free=False: paid ones too, for an offer to the user."""
    return _o().call_method("SearchFabListings", (q, "relevance", free, FORMATS, n, "", types, "", seller, "", "professional", stars))
def signed_in(): return job(lambda: {"library": owned()}, 20)      # {"library": {"error": "Not signed in…"}} when sign_in() is needed
def sign_in(): return job(lambda: {"sign in": _o().call_method("FabSignIn", ())}, 20)      # opens Epic's page in the user's own browser; the user finishes it there
def owned(q="", n=24): return _o().call_method("SearchFabMyLibrary", (q, "", "", n))
class Offer:
    """What money would buy: the best rated paid listings for each want, with price, licence and preview, ready to be put to the user. tick() for the live session; nothing is bought here."""
    def __init__(self, wants, each=3, stars=4, least=3): self.w = {w: search(w, 16, "3d-model", free=False, stars=stars) for w in wants}; self.n, self.least, self.d, self.t = each, least, None, time.time()
    def tick(self, dt):
        if time.time() - self.t > 50: return {"error": "Fab did not answer in time"}
        if self.d is None:
            if not all(v.is_complete for v in self.w.values()): return
            self.pick = {w: [r for r in json.loads(v.value or "{}").get("results", []) if not r.get("free") and (r.get("ratingCount") or 0) >= self.least and r.get("installOptions")][:self.n] for w, v in self.w.items()}; self.d = {r["listingId"]: details(r["listingId"]) for p in self.pick.values() for r in p}; return
        if not all(v.is_complete for v in self.d.values()): return
        out = {}
        for w, p in self.pick.items():
            for r in p:
                v = json.loads(self.d[r["listingId"]].value or "{}"); L = [{k: l.get(k) for k in ("name", "price", "discountedPrice", "priceCurrency", "free") if l.get(k) is not None} for l in v.get("licenses", [])]
                out.setdefault(w, []).append({"get": (r["listingId"], r["title"], r["installOptions"][0]), "title": r["title"], "seller": r["seller"], "stars": f"{r.get('rating')} ({r.get('ratingCount')})", "licences": L or "price unknown: " + str(self.d[r["listingId"]].error or "no answer")[:120], "url": r["fabUrl"], "preview": r.get("thumbnailUrl"), "contains": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", v.get("description", "")))[:260], "formats": r["assetFormats"][:3], "ai_generated": v.get("aiGenerated")})
        return out
def details(i): return _o().call_method("GetFabListingDetails", (i,))
_DONE = os.path.join(CACHE, "fab.json"); _HOW = os.path.join(CACHE, "fab_how.json"); _LOG = os.path.join(SAVED, "unreal-kit", "editor.log")
def _read(p):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return {}
def got():
    """What this project already has: listing id -> title."""
    return _read(_DONE)
def hollow():
    """Folders of downloaded things whose meshes are empty: that happens to what arrives while a film is being drawn."""
    d = {}
    for x in unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_path("/Game/Fab", recursive=True):
        if str(x.asset_class_path.asset_name) != "StaticMesh": continue      # only these are loaded: a city pack holds gigabytes of pictures
        p = str(x.package_name); q = p.split("/"); d.setdefault("/".join(q[:6 if q[3] == "Megascans" else 4]), []).append(not unreal.load_asset(p).get_num_sections(0))
    return sorted(k for k, v in d.items() if all(v))
def mend():
    """Fetches the hollow ones again and names those it cannot (fetched by hand or long ago: ask for them with Get). Call it when no film is being drawn, then wait for progress() once more."""
    bad = hollow(); have, how, again, lost = got(), _read(_HOW), [], []
    for f in bad:
        n = re.sub(r"[^a-z0-9]", "", f.rsplit("/", 1)[1].lower()); i = next((i for i, (t, _) in sorted(how.items(), key=lambda x: -len(x[1][0])) if n.startswith(re.sub(r"[^a-z0-9]", "", t.lower()))), None)
        if i: EAL.delete_directory(f); have.pop(i, None); again.append((i, *how[i]))
        else: lost.append(f)
    json.dump(have, open(_DONE, "w", encoding="utf-8"), ensure_ascii=False, indent=1); g = getattr(unreal, "_kit_get", None)
    if g: [g.log.pop(x[0], None) for x in again]; g.it = [x for x in g.it if x[0] not in {a[0] for a in again}]; [q.pop(x[0], None) for x in again for q in (g.d, g.run, g.fly, g.file, g.again)]
    if again: Get(again)
    return {"hollow": len(bad), "fetched again": [x[1] for x in again], "not known where from": lost}
class Get:
    """Downloads listings in the background: fab.Get([(listingId, title, install option)]); fab.progress() tells how far it is, other work goes on meanwhile. Only when the professional licence costs nothing; owned=True for what the user has bought and now stands in their library. Picks the 4K file where several qualities exist.
    The shop refuses crowds and its links run out while a big pack is ahead in the queue, so few run at once and what failed is asked for again."""
    def __init__(self, items, prefer=("4k", "high", "raw", "2k", "medium"), at_once=4, owned=False):
        how = _read(_HOW); how.update({i: [t, op] for i, t, op in items}); json.dump(how, open(_HOW, "w", encoding="utf-8"), ensure_ascii=False)
        old = getattr(unreal, "_kit_get", None); self.it = [x for x in (old.left() if old else [])]; have = got(); self.log = {i: "here" for i, *_ in items if i in have}; self.it += [x for x in items if x[0] not in self.log and x[0] not in {y[0] for y in self.it}]
        if old: unreal.unregister_slate_post_tick_callback(old.h)
        self.pf, self.k = prefer, at_once; self.mine = getattr(old, "mine", set()) | ({i for i, *_ in items} if owned else set()); self.d, self.run, self.fly, self.again, self.file = ({k: v for k, v in q.items() if k not in old.log} if old else {} for q in ((old.d, old.run, old.fly, old.again, old.file) if old else ({},) * 5)); self.rest, self.names = 0, {i: t for i, t, *_ in [*items, *self.it]}; self.pos = old.pos if old else os.path.getsize(_LOG) if os.path.exists(_LOG) else 0; self.next = 0; unreal._kit_get = self; self.h = unreal.register_slate_post_tick_callback(self.step)
    def left(self): return [x for x in self.it if x[0] not in self.log]
    def call(self, i, t, op, file=""): self.run[i] = _o().call_method("InstallFabListing", (i, op["assetFormat"], op.get("engineVersion") or "", op.get("distributionMethod") or "", t, file))
    def later(self, i, why):
        self.again[i] = self.again.get(i, 0) + 1; [q.pop(i, None) for q in (self.d, self.run, self.fly, self.file)]; self.rest = time.time() + 15
        if self.again[i] > 6: self.log[i] = "failed: " + str(why)[:160]
    def read(self):
        """The editor's log says what has really arrived. Scans arrive unsaved: without saving they are gone after a restart."""
        try:
            with open(_LOG, "rb") as f: f.seek(self.pos); b = f.read(); self.pos += len(b)
        except OSError: return
        for ok, i in re.findall(r"(workflow completed for asset|Failed to download \w+ Asset|workflow cancelled for asset) ([0-9a-f-]{36})", b.decode("utf-8", "replace")):
            if i not in self.names or i in self.log: continue
            if ok.startswith("workflow completed"): EAL.save_directory("/Game/Fab", only_if_is_dirty=True); self.log[i] = "here"; self.fly.pop(i, None); d = got(); d[i] = self.names[i]; json.dump(d, open(_DONE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            else: self.later(i, "the download broke off")
    def step(self, dt):
        if time.time() < self.next: return
        self.next = time.time() + .5
        try:
            self.read(); left = self.left()
            if not left: unreal.unregister_slate_post_tick_callback(self.h); return
            busy = sum(1 for q in (self.d, self.run) for i, v in q.items() if i not in self.fly and i not in self.log)
            for i, t, op in left:
                if i in self.fly: continue
                if i not in self.d:
                    if busy + len(self.fly) < self.k and time.time() > self.rest: self.d[i] = details(i); busy += 1
                    continue
                d, r = self.d[i], self.run.get(i)
                if not r:
                    if not d.is_complete: continue
                    if not d.value: self.later(i, d.error) if any(k in str(d.error) for k in ("oo many", "Not signed")) else self.log.update({i: str(d.error or "no answer")[:200]}); continue      # mostly: nobody signed in
                    v = json.loads(d.value); free = any(x["licenseId"].endswith("f9") and x.get("free") for x in v.get("licenses", []))
                    if i not in self.mine and (not free or v.get("limitedTimeFree")): self.log[i] = "skipped: the professional licence is not free"; continue
                    self.call(i, t, op); continue
                if not r.is_complete: continue
                if not r.value: self.later(i, r.error) if "oo many" in str(r.error) else self.log.update({i: str(r.error)[:200]}); continue
                a = json.loads(r.value)
                if a["status"] == "choose-file" and i not in self.file: f = a["files"]; b = next((x for p in self.pf for x in f if p in x["fileName"].lower()), f[-1]); self.file[i] = b["fileName"]; self.call(i, t, op, b["fileId"])
                elif "handed" in a["status"]: self.fly[i] = time.time()
                else: self.log[i] = a["status"]
        except Exception as e: unreal.log_warning("fab.Get: " + str(e)[:300])
def progress():
    g = getattr(unreal, "_kit_get", None)
    return {"nothing asked for": 0} if not g else {"here": sum(v == "here" for v in g.log.values()), "coming": [g.names[i] for i in g.fly], "waiting": len(g.left()) - len(g.fly), "not possible": {g.names[i]: v for i, v in g.log.items() if v != "here"}}
