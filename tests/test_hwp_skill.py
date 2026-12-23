from __future__ import annotations

import ast
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "hwp" / "SKILL.md"
DESCRIPTION = 'Use when the user wants an HWP or HWPX (Hancom) document opened, created, edited, saved, or converted to PDF or images. For OCR of scans use clawpod-ocr.'



class HwpSkillTests(unittest.TestCase):
    def test_description_and_skill_only_surface_are_exact(self) -> None:
        text = SKILL.read_text(encoding="utf-8")
        metadata = json.loads((SKILL.parent / "capability.json").read_text(encoding="utf-8"))
        registry = json.loads((ROOT / "registry" / "index.json").read_text(encoding="utf-8"))
        entry = next(item for item in registry["capabilities"] if item["id"] == "hwp")
        self.assertIn(f'description: "{DESCRIPTION}"', text)
        self.assertTrue(metadata["description"] == entry["description"] == DESCRIPTION)
        self.assertTrue(len(DESCRIPTION.encode("utf-8")) <= 160)
        self.assertNotIn("Hancom Docs", text)
        self.assertTrue(not (ROOT / "harnesses" / "hwp").exists())

    def test_routing_does_not_collide_with_ocr_or_web_office(self) -> None:
        contracts = json.loads((ROOT / "tests" / "fixtures" / "routing_contracts.json").read_text(encoding="utf-8"))
        contract = contracts["hwp"]
        self.assertTrue({"clawpod-ocr"} <= set(contract["adjacent"]))
        positives = " ".join(contract["positive"])
        self.assertTrue(all(phrase in positives for phrase in ("HWP", "HWPX", "PDF")))
        negatives = " ".join(contract["negative"])
        self.assertTrue(all(phrase in negatives for phrase in ("OCR only", "browser-based office suite", "unrelated native")))

    def test_skill_routes_name_files_that_exist(self) -> None:
        text = SKILL.read_text(encoding="utf-8")
        for name in (
            "scripts/kit/hwpkit.py", "scripts/edit.py", "scripts/render.mjs", "scripts/install_hop.sh",
            "references/craft.md", "references/kit.md", "references/hop-gui.md", "THIRD_PARTY.md",
        ):
            self.assertIn(name, text, name)
            self.assertTrue((SKILL.parent / name).is_file(), name)
        for sample in sorted((SKILL.parent / "scripts" / "examples").glob("*.py")):
            self.assertIn(f"`{sample.name}`", text)
        for picture in set(re.findall(r"`(?:references/previews/)?(\w+\.jpg)`", text)):
            self.assertTrue((SKILL.parent / "references" / "previews" / picture).is_file(), picture)
        for phrase in ("## 설치 직후", "clawpod-ocr", "hwp-desktop"):
            self.assertIn(phrase, text, phrase)

    def test_python_scripts_parse(self) -> None:
        for path in SKILL.parent.rglob("*.py"):
            ast.parse(path.read_text(encoding="utf-8"), str(path))

    def test_no_lease_clipboard_phase_or_approval_ceremony(self) -> None:
        for path in SKILL.parent.rglob("*.md"):
            text = path.read_text(encoding="utf-8")
            for phrase in ("HOP_GUI_BUSY", "logical lease", "CLIPBOARD_PHASE_VIOLATION", "CONTENT_PENDING_PASTE", "approval", "승인"):
                self.assertNotIn(phrase, text, f"{path.name}: {phrase}")

    def test_kit_breaks_korean_lines_at_word_ends(self) -> None:
        # In files saved by Hancom, breakNonLatinWord="BREAK_WORD" wraps by word and "KEEP_WORD" splits words.
        kit = (SKILL.parent / "scripts" / "kit" / "hwpkit.py").read_text(encoding="utf-8")
        self.assertIn("break_non_latin_word='BREAK_WORD'", kit)
        self.assertIn("px[0] * 75", kit)  # picture size in the unit Hancom writes, else readers crop it

    def test_themes_keep_text_readable(self) -> None:
        kit = (SKILL.parent / "scripts" / "kit" / "hwpkit.py").read_text(encoding="utf-8")

        def light(colour: str) -> float:
            parts = [int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
            linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
            return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

        themes = re.findall(r"accent='(\w{6})', mid='\w{6}', pale='(\w{6})', ink='(\w{6})'", kit)
        self.assertGreaterEqual(len(themes), 5)
        for accent, pale, ink in themes:
            for text, ground in ((accent, "FFFFFF"), (accent, pale), (ink, pale)):
                a, b = sorted((light(text), light(ground)))
                self.assertGreaterEqual((b + 0.05) / (a + 0.05), 4.5, (text, ground))

    def test_installer_is_advisory_and_unpinned(self) -> None:
        script = (SKILL.parent / "scripts" / "install_hop.sh").read_text(encoding="utf-8")
        self.assertIn("releases/latest/download", script)
        self.assertIn("/workspace/application/hop", script)
        self.assertNotRegex(script, r"exit [1-9]")
        self.assertTrue("python-hwpx" in script and "@rhwp/core" in script)

    def test_references_cover_gui_and_licences(self) -> None:
        gui = (SKILL.parent / "references" / "hop-gui.md").read_text(encoding="utf-8")
        for phrase in ("install_hop.sh", "/workspace/application/hop/hop", "다른 이름으로 저장", "PDF 내보내기", "xdotool", "computer"):
            self.assertIn(phrase, gui, phrase)
        licences = (SKILL.parent / "THIRD_PARTY.md").read_text(encoding="utf-8")
        for phrase in ("python-hwpx", "Apache-2.0", "@rhwp/core", "MIT", "HOP"):
            self.assertIn(phrase, licences, phrase)

    def test_hwp_refinement_does_not_add_duplicate_skill_or_harness(self) -> None:
        self.assertTrue([path.parent.name for path in (ROOT / "skills").glob("hwp/SKILL.md")] == ["hwp"])
        self.assertTrue(not (ROOT / "harnesses" / "hwp").exists())
        registry = json.loads((ROOT / "registry" / "index.json").read_text(encoding="utf-8"))["capabilities"]
        entries = [entry for entry in registry if entry["id"] == "hwp"]
        self.assertTrue(len(entries) == 1)
        self.assertTrue(entries[0]["type"] == "skill")


if __name__ == "__main__":
    unittest.main()
