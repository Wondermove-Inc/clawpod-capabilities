#!/usr/bin/env python3
"""Write a .fig and prove it shows what the .figcraft shows.

usage: python3 check_fig_export.py design.figcraft design.fig

Exports the .fig, opens it again, renders each of its pages to <name>.fig-pages/ (look at them) and
compares the text of every top-level frame with the .figcraft's. When frames differ (the .fig format can lose overrides of an instance nested
in another instance, such as a swapped badge and its label), it writes the .fig again from a copy in
which the outer instances of those frames are detached, and compares again. The .figcraft is never
changed; say in the delivery which frames lost their component links in the .fig.

It also compares each text layer's wordBreak: the .fig can drop `keepAll`, and Korean text then wraps
mid-word in Figma. The count is printed; report it, or put manual line breaks in those layers.

exit: 0 the .fig matches, 1 text or wordBreak still differs (the lines are listed), 2 figcraft-cli failed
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


def texts(path: str, ids: list[int], tmp: Path) -> list[list[tuple[str, str]]]:
    """(text, wordBreak) of each frame's layers in order, as the app resolves them (instance overrides included)."""
    script = tmp / "texts.jsonl"
    script.write_text("".join(json.dumps({"command": "node.get", "params": {"id": i, "depth": 64, "fields": ["characters", "wordBreak"]}}) + "\n" for i in ids), encoding="utf-8")
    steps = [json.loads(line) for line in cli("run", str(script), "--in", path, "--out", str(tmp / "texts.figcraft")).splitlines() if line.startswith("{")]

    def walk(node: dict) -> list[tuple[str, str]]:
        own = [(node["characters"], node.get("wordBreak", ""))] if "characters" in node else []
        return own + [t for child in node.get("children", []) for t in walk(child)]

    return [walk(step["result"]) for step in steps]


def differing(design: str, fig: str, tmp: Path) -> tuple[list[tuple[int, str, list[str], list[str]]], int]:
    """Frames whose text differs, and how many Korean layers lost wordBreak keepAll."""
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
    lost_keep_all = sum(1 for a, b in zip(mine, theirs) if len(a) == len(b)
                        for (text, wa), (_, wb) in zip(a, b) if wa == "keepAll" and wb != "keepAll" and re.search("[가-힣]", text))
    text_only = [([t for t, _ in a], [t for t, _ in b]) for a, b in zip(mine, theirs)]
    return [(i, f"{p} / {n}", a, b) for (p, i, n), (a, b) in zip(want, text_only) if a != b], lost_keep_all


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
            bad, syllable = differing(design, fig, tmp)
            if bad:
                detach = outer_instances(design, {mine for mine, *_ in bad}, tmp)
                print(f"{len(bad)} frame(s) lost text in the .fig: {', '.join(name for _, name, *_ in bad)}")
                if detach:
                    copy = str(tmp / "detached.figcraft")
                    script = tmp / "detach.jsonl"
                    script.write_text(json.dumps({"command": "component.detach", "params": {"ids": detach}}) + "\n", encoding="utf-8")
                    cli("run", str(script), "--in", design, "--out", copy)
                    print(f"writing the .fig again with {len(detach)} outer instance(s) detached (the .figcraft keeps them)")
                    bad, syllable = differing(copy, fig, tmp)
            for _, name, a, b in bad:
                lost = [t for t in a if t not in b] or a
                print(f"  STILL DIFFERS {name}: {lost[:5]}")
            if syllable:
                print(f"  WORD BREAK: {syllable} Korean text layer(s) lose wordBreak keepAll in the .fig; where they wrap, "
                      "Figma breaks mid-word. Tell the user, or put manual line breaks in those layers.")
            if bad or syllable:
                return 1
    except (RuntimeError, OSError, ValueError, KeyError) as error:
        print(f"NOT CHECKED: {error}")
        return 2
    print(f"{fig}: the text of every frame matches the .figcraft; look at {Path(fig).with_suffix('.fig-pages')}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
