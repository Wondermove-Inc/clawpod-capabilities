#!/usr/bin/env python3
"""Write a .fig that looks like the .figcraft when Figma opens it.

usage: python3 check_fig_export.py design.figcraft design.fig [--no-pages]

The .figcraft is never changed. The copy written as .fig differs from it in three ways, each only where needed:
  - Korean line breaks. The .fig can not hold keepAll, so Figma would break words in the middle. Every Korean layer that
    wraps gets its line breaks written into the text, at the same width.
  - Font names. Figma has Noto Sans KR and Noto Serif KR (Google Fonts), not the "CJK KR" names of this machine: same
    letters, renamed.
  - Lost overrides. When a frame's text differs after re-opening (an instance nested in another instance can lose its
    label), the outer instances of that frame are detached and the .fig is written again. Say so in the delivery.

It then opens the .fig again, compares it with the .figcraft (texts, pictures) and draws its pages to <name>.fig-pages/
(a grid per page, plus one PNG per frame; not with --no-pages): look at them.
Findings are advice, never a gate: exit 0 whenever the .fig was written; exit 2 only when no .fig could be written.
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


def cli(*args: str) -> str:
    run = subprocess.run(["figcraft-cli", *args], capture_output=True, text=True)
    if run.returncode != 0:
        raise RuntimeError(f"figcraft-cli {' '.join(args[:2])}: {(run.stderr or run.stdout).strip()[:300]}")
    return run.stdout


def frames(path: str) -> list[tuple[str, int, str]]:
    """(page name, frame id, frame name) for every top-level frame, in document order."""
    info = json.loads(cli("info", path, "--json"))
    return [(page["name"], frame["id"], frame["name"]) for page in info["pages"] for frame in page.get("frames", [])]


def texts(path: str, ids: list[int], tmp: Path) -> list[list[dict]]:
    """Each frame's text layers in order, as the app resolves them (instance overrides included)."""
    script = tmp / "texts.jsonl"
    script.write_text("".join(json.dumps({"command": "node.get", "params": {"id": i, "depth": 64, "fields": ["name", "characters", "wordBreak", "wrapStyle", "maxLines", "width", "height", "fontSize", "lineHeight", "fontFamily", "fontStyle", "letterSpacing"]}}) + "\n" for i in ids), encoding="utf-8")
    steps = [json.loads(line) for line in cli("run", str(script), "--in", path, "--out", str(tmp / "texts.figcraft")).splitlines() if line.startswith("{")]

    def walk(node: dict) -> list[dict]:
        own = [node] if "characters" in node else []
        return own + [t for child in node.get("children", []) for t in walk(child)]

    return [walk(step["result"]) for step in steps]


def lines(layer: dict) -> int:
    """Rendered line count from the layer's height; an "Auto" line height is about 1.3 x the font size."""
    size = float(layer.get("fontSize") or 0)
    spec = str(layer.get("lineHeight") or "Auto")
    step = size * float(spec[:-1]) / 100 if spec.endswith("%") else float(spec) if re.fullmatch(r"[\d.]+", spec) else size * 1.3
    return round(float(layer.get("height") or 0) / step) if step else 1


def differing(design: str, fig: str, tmp: Path) -> tuple[list[tuple[int, str, list[str], list[str]]], list[str]]:
    """Frames whose text differs, and the Korean layers that still wrap without keepAll (named)."""
    cli("export", design, "-o", fig)
    want, got = frames(design), frames(fig)
    if [(p, n) for p, _, n in want] != [(p, n) for p, _, n in got]:
        raise RuntimeError(f"the .fig holds other pages or frames: {[(p, n) for p, _, n in got]}")
    mine = texts(design, [i for _, i, _ in want], tmp)
    theirs = texts(fig, [i for _, i, _ in got], tmp)
    wraps = []
    for (p, _, n), a, b in zip(want, mine, theirs):
        if len(a) != len(b):
            continue
        for la, lb in zip(a, b):
            text = la["characters"]
            if la.get("wordBreak") == "keepAll" and lb.get("wordBreak") != "keepAll" and re.search("[가-힣]", text):
                if lines(la) > text.count("\n") + 1 and text.count(" "):
                    wraps.append(f"{p} / {n} / {la.get('name', '')}: {text[:30]!r} ({lines(la)} lines, {text.count(chr(10)) + 1} written)")
    text_only = [([t["characters"] for t in a], [t["characters"] for t in b]) for a, b in zip(mine, theirs)]
    return [(i, f"{p} / {n}", a, b) for (p, i, n), (a, b) in zip(want, text_only) if a != b], wraps


def draw(fig: str, got: list[tuple[str, int, str]]) -> Path:
    """Each page as a grid of its frames (01.png, ...) with the single frames in a folder beside it."""
    pages = Path(fig).with_suffix(".fig-pages")
    shutil.rmtree(pages, ignore_errors=True)
    pages.mkdir()
    for index, page in enumerate(dict.fromkeys(p for p, _, _ in got)):
        sheet, folder = pages / f"{index + 1:02d}.png", pages / f"{index + 1:02d}"
        if sum(p == page for p, _, _ in got) > 1 and shutil.which("montage"):
            cli("export", fig, "-o", str(folder), "--page", page)
            subprocess.run(["montage", *map(str, sorted(folder.glob("*.png"))), "-geometry", "480x900>+12+12", "-tile", "4x", "-background", "#8A8D92", str(sheet)], capture_output=True)
        if not sheet.is_file():
            cli("render", fig, "-o", str(sheet), "--page", page)
    return pages


def document(path: str) -> dict[int, dict]:
    with zipfile.ZipFile(path) as z:
        nodes = json.loads(z.read("document.json"))["nodes"]
    return {n["id"]: n for n in (nodes.values() if isinstance(nodes, dict) else nodes)}


def restore(before: str, after: str, tmp: Path) -> list[dict]:
    """Editing a layer of a main component makes the app drop the pictures and fills its instances had of their own. Put them back in `after`."""
    was, now, steps = document(before), document(after), []
    for i, node in was.items():
        lost = {k: node[k] for k in ("fills", "strokes", "effects") if node.get("mirror") and k in node and i in now and now[i].get(k) != node[k]}
        if lost:
            steps.append({"command": "node.set", "params": {"ids": [i], "props": lost}})
    if steps:
        script, copy = tmp / "restore.jsonl", tmp / "restore.figcraft"
        script.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in steps), encoding="utf-8")
        cli("run", str(script), "--in", after, "--out", str(copy))
        shutil.copyfile(copy, after)
    return steps


def pictures(design: str, fig: str) -> str:
    """One line when the .fig holds fewer pictures than the .figcraft."""
    run = subprocess.run(["figcraft-cli", "diff", design, fig, "--json"], capture_output=True, text=True)
    try:
        answer = json.loads(run.stdout)
        a, b = (answer[side]["counts"]["images"] for side in ("a", "b"))
    except (ValueError, KeyError, TypeError):
        return ""
    return f"PICTURES the .figcraft holds {a}, the .fig {b}: compare the two before sending the .fig" if b < a else ""


def break_lines(design: str, out: str, tmp: Path, only: str = "") -> list[dict]:
    """Copy design to out with the line breaks of every wrapping keepAll Korean layer written into its text (only: a pattern the text must hold). Returns the steps that did it."""
    ids = [i for _, i, _ in frames(design)]
    layers = [t for frame in texts(design, ids, tmp) for t in frame] if ids else []
    layers = [t for t in layers if t.get("wordBreak") == "keepAll" and re.search("[가-힣]", t["characters"]) and t.get("maxLines") != 1 and lines(t) > t["characters"].count("\n") + 1 and t["characters"].count(" ")]
    layers = [t for t in layers if re.search(only, t["characters"])]
    if not layers:
        shutil.copyfile(design, out)
        return []

    def face(t: dict) -> tuple:
        return t["fontFamily"], t.get("fontStyle") or "Regular", t["fontSize"], str(t.get("letterSpacing") or 0)

    wanted = sorted({(face(t), w) for t in layers for w in [*t["characters"].split(), "가", "가 가"]}, key=repr)
    steps = [{"command": "node.create", "params": {"type": "text", "text": w, "props": {"fontFamily": f, "fontStyle": s, "fontSize": z, "letterSpacing": float(k) if re.fullmatch(r"-?[\d.]+", k) else k, "textAutoResize": "widthAndHeight"}}, "as": f"w{i}"} for i, ((f, s, z, k), w) in enumerate(wanted)]
    steps += [{"command": "node.get", "params": {"id": {"$ref": f"w{i}"}, "depth": 0, "fields": ["width"]}} for i in range(len(wanted))]
    script = tmp / "words.jsonl"
    script.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in steps) + "\n", encoding="utf-8")
    got = [json.loads(x)["result"] for x in cli("run", str(script), "--out", str(tmp / "words.figcraft")).splitlines() if x.startswith("{")][len(wanted):]
    width = {key: r["width"] for key, r in zip(wanted, got)}

    def wrap(words: list[str], f: tuple, room: float) -> list[list[str]]:
        space, rows, used = width[f, "가 가"] - 2 * width[f, "가"], [], 0.0
        for w in words:
            if rows and used + space + width[f, w] <= room:
                rows[-1].append(w)
                used += space + width[f, w]
            else:
                rows.append([w])
                used = width[f, w]
        return rows

    edits = []
    for t in layers:
        f, room, out_text = face(t), float(t["width"]) + 0.5, []
        for part in t["characters"].split("\n"):
            words = part.split()
            rows = wrap(words, f, room)
            if t.get("wrapStyle") == "balance" and len(rows) > 1:      # the narrowest box that keeps the number of lines
                lo, hi = max(width[f, w] for w in words), room
                for _ in range(12):
                    mid = (lo + hi) / 2
                    lo, hi = (lo, mid) if len(wrap(words, f, mid)) <= len(rows) else (mid, hi)
                rows = wrap(words, f, hi)
            elif len(rows) > 1 and len(rows[-1]) == 1 and len(rows[-2]) > 2:      # no single word on the last line
                rows[-1].insert(0, rows[-2].pop())
            out_text.append("\n".join(" ".join(r) for r in rows))
        new = "\n".join(out_text)
        if new != t["characters"] and new.count("\n") < (t.get("maxLines") or 999):
            edits.append({"command": "node.set", "params": {"ids": [t["id"]], "props": {"characters": new}}})
    script.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in edits) or json.dumps({"command": "page.list", "params": {}}), encoding="utf-8")
    cli("run", str(script), "--in", design, "--out", out)
    return edits + (restore(design, out, tmp) if edits else [])


def rename_fonts(design: str, out: str) -> bool:
    """A copy of the .figcraft whose Korean Noto fonts carry the names Figma knows. False when there is nothing to rename."""
    with zipfile.ZipFile(design) as src:
        if b"CJK KR" not in src.read("document.json"):
            return False
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
            for item in src.infolist():
                data = src.read(item.filename)
                dst.writestr(item.filename, data.replace(b"Noto Sans CJK KR", b"Noto Sans KR").replace(b"Noto Serif CJK KR", b"Noto Serif KR") if item.filename == "document.json" else data)
    return True


def outer_instances(design: str, frame_ids: set[int], tmp: Path) -> list[int]:
    """Outermost instances, inside these frames, that hold another instance."""
    cli("convert", design, str(tmp / "doc.json"))
    nodes = {int(k): v for k, v in json.loads((tmp / "doc.json").read_text(encoding="utf-8"))["nodes"].items()}

    def kind(node: dict) -> str:
        return node["kind"].get("type") if isinstance(node.get("kind"), dict) else node.get("type")

    def chain(node_id: int) -> list[int]:  # ancestors, nearest first
        out, node_id = [], nodes[node_id].get("parent")
        while node_id in nodes:
            out.append(node_id)
            node_id = nodes[node_id].get("parent")
        return out

    found = set()
    for node_id, node in nodes.items():
        up = chain(node_id)
        holders = [a for a in up if kind(nodes[a]) == "instance"]
        if kind(node) == "instance" and holders and frame_ids & set(up):
            found.add(holders[-1])
    return sorted(found)


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--no-pages"]
    if len(args) != 2:
        print(__doc__)
        return 2
    design, fig = args
    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source = str(tmp / "broken.figcraft")
            broken = break_lines(design, source, tmp)
            bad, wraps = differing(source, fig, tmp)
            if bad:
                detach = outer_instances(source, {mine for mine, *_ in bad}, tmp)
                print(f"{len(bad)} frame(s) lost text in the .fig: {', '.join(name for _, name, *_ in bad)}")
                if detach:
                    copy = str(tmp / "detached.figcraft")
                    script = tmp / "detach.jsonl"
                    script.write_text(json.dumps({"command": "component.detach", "params": {"ids": detach}}) + "\n", encoding="utf-8")
                    cli("run", str(script), "--in", source, "--out", copy)
                    print(f"writing the .fig again with {len(detach)} outer instance(s) detached (the .figcraft keeps them)")
                    restore(source, copy, tmp)
                    source = copy
                    bad, wraps = differing(source, fig, tmp)
            pages = None if "--no-pages" in sys.argv else draw(fig, frames(fig))
            texts_changed = sum("characters" in x["params"]["props"] for x in broken)
            if texts_changed:
                print(f"note: wrote the line breaks of {texts_changed} Korean layer(s) into the .fig, so no word is cut in Figma")
            try:
                if rename_fonts(source, str(tmp / "renamed.figcraft")):
                    cli("export", str(tmp / "renamed.figcraft"), "-o", fig)
            except (KeyError, zipfile.BadZipFile, RuntimeError):
                print("note: the .fig keeps the font names Noto Sans CJK KR / Noto Serif CJK KR; in Figma choose Noto Sans KR / Noto Serif KR when it asks for missing fonts")
            for _, name, a, b in bad:
                lost = [t for t in a if t not in b] or a
                print(f"  STILL DIFFERS {name}: {lost[:5]}")
            for line in wraps:
                print(f"  WORD BREAK {line}: Figma may cut a word here. Put a manual line break in this layer.")
            fewer = pictures(design, fig)
            if fewer:
                print(f"  {fewer}")
            if bad or wraps or fewer:
                print(f"{fig} written; the lines above are advisory")
                return 0
    except (RuntimeError, OSError, ValueError, KeyError) as error:
        print(f"NOT CHECKED: {error}")
        return 0 if Path(fig).is_file() else 2
    print(f"{fig}: texts and pictures match the .figcraft" + (f"; look at {pages}/" if pages else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
