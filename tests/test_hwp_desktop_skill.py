from __future__ import annotations

import json
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "hwp-desktop" / "SKILL.md"
DESCRIPTION = 'Use when the user wants an HWP or HWPX (Hancom) document opened, created, edited, saved, or converted to PDF or images. For OCR of scans use clawpod-ocr.'



class HwpDesktopSkillTests(unittest.TestCase):
    def test_description_and_skill_only_surface_are_exact(self) -> None:
        text = SKILL.read_text(encoding="utf-8")
        metadata = json.loads((SKILL.parent / "capability.json").read_text(encoding="utf-8"))
        registry = json.loads((ROOT / "registry" / "index.json").read_text(encoding="utf-8"))
        entry = next(item for item in registry["capabilities"] if item["id"] == "hwp-desktop")
        self.assertIn(f'description: "{DESCRIPTION}"', text)
        self.assertTrue(metadata["description"] == entry["description"] == DESCRIPTION)
        self.assertTrue(len(DESCRIPTION.encode("utf-8")) <= 160)
        self.assertNotIn("Hancom Docs", text)
        self.assertTrue(not (ROOT / "harnesses" / "hwp-desktop").exists())

    def test_routing_composes_desktop_without_colliding_with_ocr_or_web_office(self) -> None:
        contracts = json.loads((ROOT / "tests" / "fixtures" / "routing_contracts.json").read_text(encoding="utf-8"))
        contract = contracts["hwp-desktop"]
        self.assertTrue({"clawpod-ocr"} <= set(contract["adjacent"]))
        positives = " ".join(contract["positive"])
        self.assertTrue(all(phrase in positives for phrase in ("HOP", "Compute", "HWP", "HWPX", "PDF")))
        negatives = " ".join(contract["negative"])
        self.assertTrue(all(phrase in negatives for phrase in ("OCR only", "browser-based office suite", "unrelated native")))

    def test_headless_route_is_default_and_gui_is_only_for_hwp_save(self) -> None:
        text = SKILL.read_text(encoding="utf-8")
        for phrase in (
            "scripts/render.py", "templates/report.hwpx", "scripts/example_report.py", "HwpxDocument.open",
            "pip install -q python-hwpx", "pip install -q rhwp-python",
            "LD_PRELOAD=$(ldconfig -p | awk '/libfreetype.so.6 /{print $NF; exit}')",
            "references/hop-gui.md", "references/korean-document-style.md", "THIRD_PARTY.md",
            ".hwp로 저장", "pdffonts", "clawpod-ocr", "scripts/example_gongmun.py",
        ):
            self.assertIn(phrase, text, phrase)
        for name in ("scripts/render.py", "scripts/example_report.py", "scripts/example_gongmun.py", "scripts/make_template.py", "templates/report.hwpx"):
            self.assertTrue((SKILL.parent / name).is_file(), name)

    def test_no_lease_clipboard_phase_or_approval_ceremony(self) -> None:
        for path in SKILL.parent.rglob("*.md"):
            text = path.read_text(encoding="utf-8")
            for phrase in ("HOP_GUI_BUSY", "logical lease", "CLIPBOARD_PHASE_VIOLATION", "CONTENT_PENDING_PASTE", "approval", "승인"):
                self.assertNotIn(phrase, text, f"{path.name}: {phrase}")

    def test_template_is_a_styled_korean_hwpx(self) -> None:
        with zipfile.ZipFile(SKILL.parent / "templates" / "report.hwpx") as package:
            self.assertTrue(package.read("mimetype") == b"application/hwp+zip")
            header = package.read("Contents/header.xml").decode("utf-8")
        self.assertIn('face="맑은 고딕"', header)
        for style in ("제목", "개요 1", "개조식 1", "개조식 2", "개조식 3", "표 머리글", "표 본문", "표 숫자", "캡션", "기관명", "수신", "공문 제목"):
            self.assertIn(f'name="{style}"', header, style)
        self.assertIn('breakNonLatinWord="KEEP_WORD"', header)

    def test_render_script_preloads_freetype_and_warns_without_korean_text(self) -> None:
        script = (SKILL.parent / "scripts" / "render.py").read_text(encoding="utf-8")
        self.assertTrue("LD_PRELOAD" in script and "os.execve" in script)
        self.assertTrue("replace_font" in script and "Noto Sans CJK KR" in script)
        self.assertIn('print(f"WARNING: {name}.pdf has no Korean text', script)
        self.assertNotIn("sys.exit(f\"FAIL:", script)   # advisory: the PDF is delivered either way
        self.assertIn('"RHWP_PRELOADED"', script)  # sentinel: the FreeType re-exec runs at most once
        self.assertIn('["pdftotext", "-layout"', script)  # .txt keeps table text
        self.assertIn('os.remove(name + ".fonts.hwpx")', script)

    def test_references_cover_gui_lifecycle_features_and_korean_style(self) -> None:
        gui = (SKILL.parent / "references" / "hop-gui.md").read_text(encoding="utf-8")
        for phrase in (
            "실제 메뉴는 화면에서 확인", "/workspace/application/hop", "provenance.json", "--appimage-extract-and-run", ".deb",
            "FUSE/AppImage", "WebKitGTK", "display/D-Bus/AT-SPI", "IME", "computer",
            "New Window", "Open Recent", "merge/split", "formula/block formula", "Header/Footer",
            "equation/create/edit", "group/ungroup", "form mode", "mount.restore",
        ):
            self.assertIn(phrase, gui, phrase)
        self.assertNotRegex(gui, r"\b[0-9a-f]{40}\b")  # no pinned commit facts
        style = (SKILL.parent / "references" / "korean-document-style.md").read_text(encoding="utf-8")
        for phrase in ("## 한국어 문서 기본값", "맑은 고딕", "Noto Sans CJK KR", "A4", "개조식", "다음 문단과 함께", "출처"):
            self.assertIn(phrase, style, phrase)
        licences = (SKILL.parent / "THIRD_PARTY.md").read_text(encoding="utf-8")
        self.assertTrue("rhwp-python" in licences and "MIT" in licences and "python-hwpx" in licences and "Apache-2.0" in licences)

    def test_hwp_refinement_does_not_add_duplicate_skill_or_harness(self) -> None:
        self.assertTrue([path.parent.name for path in (ROOT / "skills").glob("hwp-desktop/SKILL.md")] == ["hwp-desktop"])
        self.assertTrue(not (ROOT / "harnesses" / "hwp-desktop").exists())
        registry = json.loads((ROOT / "registry" / "index.json").read_text(encoding="utf-8"))["capabilities"]
        entries = [entry for entry in registry if entry["id"] == "hwp-desktop"]
        self.assertTrue(len(entries) == 1)
        self.assertTrue(entries[0]["type"] == "skill")


if __name__ == "__main__":
    unittest.main()
