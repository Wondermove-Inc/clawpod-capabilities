from __future__ import annotations

import ast
import math
import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "3d-render"
KIT = SKILL / "kit"


def functions(path: Path, *names: str) -> dict:
    """Single functions of the kit without Blender."""
    import numpy as np

    source, space = path.read_text(encoding="utf-8"), {"np": np, "math": math}
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            exec(ast.get_source_segment(source, node), space)
    return space


class PlacesTests(unittest.TestCase):
    """Farm, buildings, machines, words over pictures. Nothing here starts Blender."""

    def test_calls_named_in_the_pages_exist(self) -> None:
        known = {n.name for p in KIT.glob("*.py") for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        for page in ("technical", "industry", "spaces", "vehicles"):
            text = (SKILL / "references" / f"{page}.md").read_text(encoding="utf-8")
            called = {c for code in re.findall(r"`([^`]+)`", text) for c in re.findall(r"\b([A-Za-z_]+)\(", code)}
            self.assertEqual(called - known, set(), page)

    def test_every_crop_in_the_page_can_be_grown(self) -> None:
        page = (SKILL / "references" / "industry.md").read_text(encoding="utf-8")
        source = (KIT / "farm.py").read_text(encoding="utf-8")
        for kind in re.search(r"`crop\(s, kind\)`: ([^|]+)\|", page).group(1).split(","):
            self.assertIn(f"'{kind.strip()}': lambda", source)

    def test_a_pole_behind_words_is_softened_and_the_rest_stays(self) -> None:
        try:
            import numpy as np
        except ImportError:
            self.skipTest("numpy comes with Blender; not needed here")
        calm = functions(KIT / "callouts.py", "_calm")["_calm"]
        a = np.full((200, 400, 4), .8, "f")
        a[:, 198:202, :3] = .1                                          # a dark pole
        before = a.copy()
        calm(a, .4, .45, .6, .55, 1., .05)                                # words over the middle
        self.assertGreater(float(a[100, 200, 0]), .6)
        self.assertTrue(np.allclose(a[5], before[5]))                    # far above nothing has changed
        even = np.full((200, 400, 4), .5, "f")
        calm(even, -.1, -.1, .5, .3, 1., .05)                             # reaches over the edge of the picture
        self.assertTrue(np.allclose(even, .5, atol=1e-4))


if __name__ == "__main__":
    unittest.main()
