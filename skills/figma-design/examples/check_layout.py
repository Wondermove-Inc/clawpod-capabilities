#!/usr/bin/env python3
"""Find layout defects a render can hide.

  - frames left at 100 x 100 (no sizing was set)
  - text boxes shorter than one line of their text
  - text that runs past its screen or a clipping frame
  - a frame or instance that an auto-layout parent cuts off (content pushed out of a screen)
  - on a slide, poster or other free canvas: words over words, a block that covers words, anything that reaches a slide's footer
    (each line names the frame, the words and their x, y)
  - top-level frames (200 px or more on each side) that overlap each other on a page

Hidden layers are skipped, and so are rotated or flipped layers and anything inside a scrolling frame.
It does not measure text: a fixed box that holds more lines than fit, or a line cut by a
neighbour in another frame, shows only in the render.

usage: python3 check_layout.py design.figcraft [more files...]
exit:  0 always (findings are advice, never a gate; NOT CHECKED just means look by eye), 2 only without arguments

It reads the document through `figcraft-cli convert file out.json`. Layers inside instances are
stored as "mirror" nodes that keep only overrides; their size and page position come from the
app itself (`node.get`, one headless run per file). That JSON is FigCraft's own format and may
change between versions: when the fields this script needs are not there it says NOT CHECKED
and the check is done by eye. A clean result does not replace looking at the
render; it only catches what is easy to miss there.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

BOXES = ("frame", "instance", "component")


class Unreadable(Exception):
    """figcraft-cli could not open the file: not a design file, or damaged."""


def load(path: str) -> dict:
    if not Path(path).is_file():
        raise FileNotFoundError(path)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "doc.json"
        run = subprocess.run(["figcraft-cli", "convert", path, str(out)], capture_output=True, text=True)
        if run.returncode != 0:
            raise Unreadable(run.stderr.strip()[:200] or "figcraft-cli convert failed")
        nodes = {int(k): v for k, v in json.loads(out.read_text(encoding="utf-8"))["nodes"].items()}
        mirrors = [i for i, n in nodes.items() if n.get("mirror")]
        if mirrors:
            nodes = resolve(nodes, measure(path, mirrors, Path(tmp)))
    # The fields every check below depends on. If a version renames them, say so instead of reporting "ok".
    if not any(n.get("type") == "page" for n in nodes.values()):
        raise ValueError("no node of type 'page'")
    layers = [n for n in nodes.values() if n.get("type") != "page"]
    if layers and not all("width" in n and "height" in n and "parent" in n for n in layers):
        raise ValueError("layers without width, height or parent")
    if layers and not any("transform" in n for n in layers):
        raise ValueError("no layer has a transform")
    return nodes


def measure(path: str, ids: list[int], tmp: Path) -> dict:
    """Size and page position of each layer as the app lays it out."""
    script = tmp / "measure.jsonl"
    script.write_text("".join(json.dumps({"command": "node.get", "params": {"id": i, "depth": 0, "fields": ["width", "height", "absoluteBounds"]}}) + "\n" for i in ids), encoding="utf-8")
    run = subprocess.run(["figcraft-cli", "run", str(script), "--in", path, "--out", str(tmp / "measure.figcraft")], capture_output=True, text=True)
    steps = [json.loads(line) for line in run.stdout.splitlines() if line.startswith("{")]
    found = {s["result"]["id"]: s["result"] for s in steps if s.get("ok") and isinstance(s.get("result"), dict) and "id" in s["result"]}
    if run.returncode != 0 or set(found) != set(ids):
        raise ValueError(f"node.get measured {len(found)} of {len(ids)} instance layers")
    return found


def resolve(nodes: dict, measured: dict) -> dict:
    """Give each mirror node its main component's properties, the app's size and its page position."""
    def merged(node_id: int, seen: tuple = ()) -> dict:
        node = nodes[node_id]
        source = node.get("source")
        base = merged(source, seen + (node_id,)) if node.get("mirror") and source in nodes and source not in seen else {}
        out = {**{k: v for k, v in base.items() if k not in ("id", "parent", "children", "page_xy")}, **node}
        if isinstance(out.get("kind"), dict) and out["kind"].get("type"):
            out["type"] = out["kind"]["type"]
        return out

    resolved = {i: merged(i) for i in nodes}
    for i, got in measured.items():
        bounds = got.get("absoluteBounds") or {}
        resolved[i].update(width=got["width"], height=got["height"], page_xy=(bounds["x"], bounds["y"]))
    return resolved


def check(path: str) -> list[str]:
    return scan(load(path))


def scan(nodes: dict) -> list[str]:
    def origin(node_id: int) -> tuple[float, float]:
        x = y = 0.0
        while node_id in nodes and nodes[node_id].get("type") != "page":
            if "page_xy" in nodes[node_id]:  # measured by the app (instance layers)
                return x + nodes[node_id]["page_xy"][0], y + nodes[node_id]["page_xy"][1]
            transform = nodes[node_id].get("transform") or [1, 0, 0, 1, 0, 0]
            x, y = x + transform[4], y + transform[5]
            node_id = nodes[node_id].get("parent")
        return x, y

    def ancestors(node_id: int):
        node_id = nodes[node_id].get("parent")
        while node_id in nodes and nodes[node_id].get("type") != "page":
            yield node_id
            node_id = nodes[node_id].get("parent")

    def label(node_id: int) -> str:
        names = [nodes[i].get("name", "?") for i in [node_id, *ancestors(node_id)]]
        return " < ".join(names[:4])

    def hidden(node_id: int) -> bool:
        return any(nodes[i].get("visible") is False for i in [node_id, *ancestors(node_id)])

    def rotated(node_id: int) -> bool:  # positions below are sums of offsets: only right for layers neither rotated nor flipped
        chain = [nodes[i].get("transform") or [1, 0, 0, 1, 0, 0] for i in [node_id, *ancestors(node_id)]]
        return any(abs(t[1]) > 1e-6 or abs(t[2]) > 1e-6 or t[0] < 0 or t[3] < 0 for t in chain)

    def scrolls(node: dict) -> bool:
        return node.get("overflow") not in (None, "none")

    def outside(node_id: int, frame_id: int) -> bool:
        node, frame = nodes[node_id], nodes[frame_id]
        x, y = origin(node_id)
        fx, fy = origin(frame_id)
        return x + 1 < fx or y + 1 < fy or x + node["width"] > fx + frame["width"] + 1 or y + node["height"] > fy + frame["height"] + 1

    found = []
    for node_id, node in nodes.items():
        kind, width, height = node.get("type"), node.get("width", 0), node.get("height", 0)
        if kind == "page" or hidden(node_id) or rotated(node_id):
            continue
        chain = list(ancestors(node_id))  # nearest ancestor first
        if kind == "frame" and width == 100 and height == 100:
            found.append(f"frame still 100 x 100 (no sizing set?): {label(node_id)}")
        if kind in BOXES and chain:
            parent = nodes[chain[0]]
            flows = (parent.get("layout") or {}).get("mode") in ("horizontal", "vertical", "grid")
            placed = (node.get("child_layout") or {}).get("absolute")
            if flows and not placed and parent.get("clip") and not any(scrolls(nodes[i]) for i in chain) and outside(node_id, chain[0]):
                found.append(f"cut off by its auto-layout parent '{parent.get('name')}': {label(node_id)}")
        if kind != "text":
            continue
        style = node.get("style") or {}
        line = style.get("line_height") or {}
        size = style.get("font_size") or 0
        # An automatic line height depends on the font, but a line is never shorter than its font size.
        line_px = line.get("value", 0) if line.get("unit") == "pixels" else size * line.get("value", 0) / 100 if line.get("unit") == "percent" else size
        trimmed = node.get("leading_trim") not in (None, "none")  # cap-height trim makes the box shorter than the line on purpose
        if line_px and not trimmed and height + 0.5 < line_px:
            found.append(f"text box {height:g} px high, one line needs {line_px:g}: {label(node_id)}")
        for frame_id in chain:
            frame = nodes[frame_id]
            if scrolls(frame):
                break  # inside a scrolling frame, content past the edge is the point
            if not (frame.get("clip") or frame_id == chain[-1]):
                continue
            if not frame.get("width") and not frame.get("height"):
                continue  # a 0 x 0 holder (imported files keep library components in one) is not a screen
            if outside(node_id, frame_id):
                found.append(f"text runs outside '{frame.get('name')}': {label(node_id)}")
                break

    def ink(node_id: int) -> list[tuple[float, float, float, float]]:
        """Where the letters of a text layer are, one x0, y0, x1, y1 per line: its box is often much wider than the words, and a line is taller than its letters."""
        node = nodes[node_id]
        x, y = origin(node_id)
        w, h = node["width"], node["height"]
        size = (node.get("style") or {}).get("font_size") or 12
        lines = str(node.get("characters") or "").split("\n")
        needs = [sum(0.92 if c > "\u1100" else 0.3 if c in " .,:;|!'()" else 0.56 for c in line) * size for line in lines]
        if not any(needs) or max(needs) > w + 2:
            return [(x, y + size * 0.2, x + w, y + h - size * 0.2)]        # unknown or wrapped: the box
        step, align, out = h / len(lines), node.get("align_h") or "left", []
        for i, need in enumerate(needs):
            left = x + ((w - need) / 2 if align == "center" else w - need if align == "right" else 0)
            pad = max(0.0, (step - size * 0.82) / 2)
            out.append((left, y + i * step + pad, left + need, y + (i + 1) * step - pad))
        return out

    def say(node_id: int) -> str:
        x, y = origin(node_id)
        top = list(ancestors(node_id))
        fx, fy = origin(top[-1]) if top else (0, 0)
        words = str(nodes[node_id].get("characters") or nodes[node_id].get("text") or nodes[node_id].get("name")).replace("\n", " ")
        return f"'{words[:24]}' at {x - fx:.0f}, {y - fy:.0f}"

    def screen(node_id: int) -> str:
        return nodes[[node_id, *ancestors(node_id)][-1]].get("name", "?")

    def touch(ps: list, qs: list) -> bool:
        return any(min(p[2], q[2]) - max(p[0], q[0]) > 3 and min(p[3], q[3]) - max(p[1], q[1]) > 3 for p in ps for q in qs)

    def leaves(node_id: int):
        node = nodes[node_id]
        if hidden(node_id) or rotated(node_id):
            return
        if node.get("type") == "text":
            yield node_id
        for child in node.get("children") or []:
            if child in nodes:
                yield from leaves(child)

    def solid(node: dict) -> bool:
        return node.get("type") in (*BOXES, "rectangle") and any(f.get("visible") is not False for f in node.get("fills") or [])

    # Layers placed freely (no auto layout): words over words, and a block drawn over words. Words drawn on top of a plain shape are a composition, not a defect,
    # except for the footer of a slide, which nothing should reach.
    for frame_id, frame in nodes.items():
        kids = [i for i in frame.get("children") or [] if i in nodes and not hidden(i) and not rotated(i)]
        if frame.get("type") not in BOXES or (frame.get("layout") or {}).get("mode") in ("horizontal", "vertical", "grid") or len(kids) > 400:
            continue
        words = {i: list(leaves(i)) for i in kids}
        seen = set()
        for n, a in enumerate(kids):
            for b in kids[n + 1:]:                                     # b is drawn over a
                for t in words[a]:
                    for u in words[b]:
                        if touch(ink(t), ink(u)):
                            found.append(f"words overlap in '{screen(frame_id)}': {say(t)} and {say(u)}")
                whole = [(*origin(b), origin(b)[0] + nodes[b]["width"], origin(b)[1] + nodes[b]["height"])]
                if solid(nodes[b]):
                    for t in words[a]:
                        if touch(ink(t), whole) and (b, t) not in seen:
                            seen.add((b, t))
                            found.append(f"covered in '{screen(frame_id)}': '{nodes[b].get('name')}' lies over {say(t)}")
                if "바닥글" in str(nodes[b].get("name")) and solid(nodes[a]) and frame.get("width", 0) >= 600:
                    box = (*origin(a), origin(a)[0] + nodes[a]["width"], origin(a)[1] + nodes[a]["height"])
                    for t in words[b]:
                        if touch(ink(t), [box]) and box[3] < origin(frame_id)[1] + frame["height"] - 2:      # a ground that runs to the edge is a ground
                            found.append(f"footer in '{screen(frame_id)}': '{nodes[a].get('name')}' reaches {say(t)}")

    for page in (n for n in nodes.values() if n.get("type") == "page"):
        # Screens and sheets only: small top-level frames (stamps on a board, stickers) overlap things on purpose.
        tops = [i for i in page.get("children") or [] if i in nodes and nodes[i].get("type") == "frame" and not hidden(i) and min(nodes[i]["width"], nodes[i]["height"]) >= 200]
        boxes = {i: (*origin(i), nodes[i]["width"], nodes[i]["height"]) for i in tops}
        for n, a in enumerate(tops):
            for b in tops[n + 1:]:
                ax, ay, aw, ah = boxes[a]
                bx, by, bw, bh = boxes[b]
                if min(ax + aw, bx + bw) - max(ax, bx) > 1 and min(ay + ah, by + bh) - max(ay, by) > 1:
                    found.append(f"top-level frames overlap on page '{page.get('name')}': '{nodes[a].get('name')}' and '{nodes[b].get('name')}'")
    return found


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    for path in sys.argv[1:]:
        try:
            found = check(path)
        except FileNotFoundError as error:
            if error.filename == path or str(error) == path:
                print(f"{path}: no such file")
                continue
            print("NOT CHECKED: figcraft-cli is not on PATH: run this where FigCraft is installed")
            return 0
        except Unreadable as error:
            print(f"{path}: NOT CHECKED, figcraft-cli could not read this file ({error})")
            continue
        except Exception as error:  # the document JSON is not a stable interface
            print(f"{path}: NOT CHECKED, this FigCraft version's JSON is not what the script reads ({type(error).__name__}: {error}); check the render by eye")
            continue
        print(f"{path}: {'ok' if not found else str(len(found)) + ' to look at'}")
        for line in found:
            print("  " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
