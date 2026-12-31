#!/usr/bin/env python3
"""Finds and fetches free 3D models for commercial work from BlenderKit (cars, furniture, products): real makes and shapes that Fab does not have.
python3 free_model.py find "tesla model 3"            name, maker, licence, faces, best first
python3 free_model.py get e829e99d model3.blend       the file and what is known about it (model3.json: name, maker, licence, address)
royalty_free and cc_zero allow commercial use; the design and the name of a real product stay its maker's: for an advert of a real brand use the maker's own file, or ask the user. Then scripts/split_car.py for cars, scripts/split_set.py for rooms, both open the file in Blender with -Y so that nothing inside it runs."""
import json, sys, urllib.parse, urllib.request, uuid
API = "https://www.blenderkit.com/api/v1/search/?"
def ask(url): return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "free-model/1.0"}), timeout=90)
def find(words, n=30):
    """Results of a search, free ones only, best rated first."""
    q = urllib.parse.quote_plus(words) + "+asset_type:model+is_free:true"; r = json.load(ask(f"{API}query={q}&page_size={n}")).get("results", []); return sorted((x for x in r if x.get("isFree")), key=lambda x: -(x.get("score") or 0))
def line(x): p = x.get("dictParameters") or {}; return f"{x['id'][:8]}  {x['name'][:48]:48}  {x['author'].get('fullName', '')[:22]:22}  {x.get('license')}  faces {p.get('faceCount')}"
def get(key, out):
    r = [x for x in json.load(ask(f"{API}query=asset_base_id:{key}" if len(key) > 30 else f"{API}query=id:{key}")).get("results", []) if x["id"].startswith(key)] or [x for w in sys.argv[4:] for x in find(w, 60) if x["id"].startswith(key)]
    if not r: sys.exit("not found again: add the words it was found with, get <id> <file> \"tesla model 3\"")
    x = r[0]; f = next(f for f in x["files"] if f["fileType"] == "blend"); u = f["downloadUrl"]; u = json.load(ask(u + ("&" if "?" in u else "?") + "scene_uuid=" + str(uuid.uuid4())))["filePath"]; b = ask(u).read(); open(out, "wb").write(b)
    json.dump({"name": x["name"], "maker": x["author"].get("fullName"), "licence": x.get("license"), "address": f"https://www.blenderkit.com/asset-gallery-detail/{x.get('assetBaseId', x['id'])}/", "about": x.get("description")}, open(out.rsplit(".", 1)[0] + ".json", "w"), ensure_ascii=False, indent=1); print(f"{out}: {len(b) >> 20} MB,", line(x))
if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("find", "get"): sys.exit(__doc__)
    if sys.argv[1] == "find": print("\n".join(map(line, find(sys.argv[2]))) or "nothing free")
    else: get(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else sys.argv[2] + ".blend")
