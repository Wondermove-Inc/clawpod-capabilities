#!/usr/bin/env python3
"""Write a .fig and prove it shows what the .figcraft shows.

usage: python3 check_fig_export.py design.figcraft design.fig

Exports the .fig, opens it again, renders each of its pages to <name>.fig-pages/ (look at them) and
compares the text of every top-level frame with the .figcraft's. When frames differ (the .fig format can lose overrides of an instance nested
in another instance, such as a swapped badge and its label), it writes the .fig again from a copy in
which the outer instances of those frames are detached, and compares again. The .figcraft is never
changed; say in the delivery which frames lost their component links in the .fig.

It also compares each text layer's wordBreak: the .fig can drop `keepAll`, and Korean text that wraps
then breaks mid-word in Figma. Only layers that wrap onto more lines than their explicit line breaks
matter; they are named. Put manual line breaks in them, or tell the user.

Findings are advice, never a gate: exit 0 whenever the .fig was written (differences and WORD BREAK lines
are listed for you to fix or mention); exit 2 only when no .fig could be written.
"""
import json
import re
import subprocess
import sys
import tempfile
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
    script.write_text("".join(json.dumps({"command": "node.get", "params": {"id": i, "depth": 64, "fields": ["name", "characters", "wordBreak", "height", "fontSize", "lineHeight"]}}) + "\n" for i in ids), encoding="utf-8")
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


def differing(design: str, fig: str, tmp: Path) -> tuple[list[tuple[int, str, list[str], list[str]]], list[str], int]:
    """Frames whose text differs; Korean layers that lost keepAll and wrap (named); and those that lost it but never wrap."""
    cli("export", design, "-o", fig)
    want, got = frames(design), frames(fig)
    if [(p, n) for p, _, n in want] != [(p, n) for p, _, n in got]:
        raise RuntimeError(f"the .fig holds other pages or frames: {[(p, n) for p, _, n in got]}")
    pages = Path(fig).with_suffix(".fig-pages")
    pages.mkdir(exist_ok=True)
    for index, page in enumerate(dict.fromkeys(p for p, _, _ in got)):
        cli("render", fig, "-o", str(pages / f"{index + 1:02d}.png"), "--page", page)
    mine = texts(design, [i for _, i, _ in want], tmp)
    theirs = texts(fig, [i for _, i, _ in got], tmp)
    wraps, quiet = [], 0
    for (p, _, n), a, b in zip(want, mine, theirs):
        if len(a) != len(b):
            continue
        for la, lb in zip(a, b):
            text = la["characters"]
            if la.get("wordBreak") == "keepAll" and lb.get("wordBreak") != "keepAll" and re.search("[가-힣]", text):
                if lines(la) > text.count("\n") + 1:
                    wraps.append(f"{p} / {n} / {la.get('name', '')}: {text[:30]!r} ({lines(la)} lines, {text.count(chr(10)) + 1} written)")
                else:
                    quiet += 1
    text_only = [([t["characters"] for t in a], [t["characters"] for t in b]) for a, b in zip(mine, theirs)]
    return [(i, f"{p} / {n}", a, b) for (p, i, n), (a, b) in zip(want, text_only) if a != b], wraps, quiet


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
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    design, fig = sys.argv[1], sys.argv[2]
    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            bad, wraps, quiet = differing(design, fig, tmp)
            if bad:
                detach = outer_instances(design, {mine for mine, *_ in bad}, tmp)
                print(f"{len(bad)} frame(s) lost text in the .fig: {', '.join(name for _, name, *_ in bad)}")
                if detach:
                    copy = str(tmp / "detached.figcraft")
                    script = tmp / "detach.jsonl"
                    script.write_text(json.dumps({"command": "component.detach", "params": {"ids": detach}}) + "\n", encoding="utf-8")
                    cli("run", str(script), "--in", design, "--out", copy)
                    print(f"writing the .fig again with {len(detach)} outer instance(s) detached (the .figcraft keeps them)")
                    bad, wraps, quiet = differing(copy, fig, tmp)
            for _, name, a, b in bad:
                lost = [t for t in a if t not in b] or a
                print(f"  STILL DIFFERS {name}: {lost[:5]}")
            for line in wraps:
                print(f"  WORD BREAK {line}: the .fig drops keepAll, so Figma breaks this Korean text mid-word. "
                      "Put manual line breaks at word boundaries, or tell the user.")
            if quiet:
                print(f"note: {quiet} Korean layer(s) lose keepAll in the .fig but do not wrap beyond their written lines")
            if bad or wraps:
                print(f"{fig} written; the lines above are advisory")
                return 0
    except (RuntimeError, OSError, ValueError, KeyError) as error:
        print(f"NOT CHECKED: {error}")
        return 0 if Path(fig).is_file() else 2
    print(f"{fig}: the text of every frame matches the .figcraft; look at {Path(fig).with_suffix('.fig-pages')}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
