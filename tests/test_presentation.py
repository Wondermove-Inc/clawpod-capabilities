"""What the skill library shows: validation, generation, and staying out of the installed package."""
from __future__ import annotations

import base64
import copy
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("presentation_sync", ROOT / "scripts/sync_registry.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


def webp(width: int = 512, height: int = 512, extra: int = 0, codec: bytes = b"VP8 ") -> bytes:
    """A WebP as far as its header goes, which is all the generator reads."""
    return b"RIFF" + b"\0" * 4 + b"WEBP" + codec + b"\0" * 10 + struct.pack("<HH", width, height) + b"\0" * extra


ICON = webp()
PRESENTATION = {
    "category": "documents",
    "name": {"en": "Word", "ko": "Word"},
    "summary": {"en": "Writes and edits reports", "ko": "보고서를 쓰고 고쳐요"},
    "examples": {"en": ["Turn these notes into a report"], "ko": ["회의 내용을 보고서로 써 줘"]},
    "about": {"en": "Creates and edits Word documents.", "ko": "Word 문서를 만들고 고쳐요."},
}


class PresentationTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.package = self.root / "skills/word"
        self.package.mkdir(parents=True)
        (self.root / "harnesses").mkdir()
        self.icon = self.package / "icon.webp"
        (self.package / "SKILL.md").write_text("---\nname: word\ndescription: Use when a Word document is needed.\n---\n")
        self.write()

    def write(self, presentation: object = None, icon: bytes | None = None) -> None:
        metadata = {
            "schemaVersion": 1, "version": "1.0.0", "description": "Use when a Word document is needed.",
            "compatibility": {"openclaw": ">=2026.4.0"}, "safety": {"risk": "read-only", "approvalRequired": False},
        }
        if presentation is not None:
            metadata["presentation"] = presentation
        (self.package / "capability.json").write_text(json.dumps(metadata))
        self.icon.unlink(missing_ok=True)
        if icon is not None:
            self.icon.write_bytes(icon)

    def rejects(self, presentation: object, icon: bytes | None) -> None:
        self.write(presentation, icon)
        with self.assertRaises(sync.SyncError):
            sync.generate_presentations(self.root)

    def test_presentation_and_icon_leave_the_index_unchanged(self) -> None:
        before = sync.render_registry(sync.generate_registry(self.root))
        self.write(PRESENTATION, ICON)
        self.assertEqual(sync.render_registry(sync.generate_registry(self.root)), before)
        self.assertEqual(sync.generate_presentations(self.root)["skills"], {"word": {**PRESENTATION, "icon": "data:image/webp;base64," + base64.b64encode(ICON).decode()}})

    def test_a_skill_without_a_presentation_is_left_out(self) -> None:
        self.assertEqual(sync.generate_presentations(self.root)["skills"], {})

    def test_the_icon_may_come_later_but_never_alone(self) -> None:
        self.write(PRESENTATION)
        self.assertEqual(sync.generate_presentations(self.root)["skills"], {"word": PRESENTATION})
        self.rejects(None, ICON)

    def test_at_most_two_skills_have_a_banner(self) -> None:
        featured = {**PRESENTATION, "feature": {"label": {"en": "New", "ko": "새로 나온 스킬"}, "headline": {"en": "Reports", "ko": "보고서"}}}
        self.write(featured)
        source = (self.package / "capability.json").read_text()
        for count, name in enumerate(("excel", "pdf"), start=2):
            other = self.root / "skills" / name
            other.mkdir()
            (other / "capability.json").write_text(source)
            if count == 2:
                self.assertEqual(len(sync.generate_presentations(self.root)["skills"]), 2)
        with self.assertRaisesRegex(sync.SyncError, "at most 2"):
            sync.generate_presentations(self.root)

    def test_rejects_invalid_presentations(self) -> None:
        changes = {
            "unknown category": {"category": "other"},
            "unknown field": {"output": {"en": "DOCX", "ko": "DOCX"}},
            "missing language": {"name": {"en": "Word"}},
            "empty text": {"summary": {"en": "", "ko": "요약"}},
            "surrounding space": {"summary": {"en": " Writes", "ko": "요약"}},
            "two lines": {"about": {"en": "One\ntwo", "ko": "하나"}},
            "too long": {"name": {"en": "W" * 41, "ko": "Word"}},
            "no examples": {"examples": {"en": [], "ko": []}},
            "uneven examples": {"examples": {"en": ["One", "Two"], "ko": ["하나"]}},
            "four examples": {"examples": {"en": ["a"] * 4, "ko": ["가"] * 4}},
            "banner without a headline": {"feature": {"label": {"en": "New", "ko": "새로"}}},
            "example is not text": {"examples": {"en": [1], "ko": ["하나"]}},
        }
        for name, change in changes.items():
            with self.subTest(name):
                self.rejects({**copy.deepcopy(PRESENTATION), **change}, ICON)
        for field in PRESENTATION:
            with self.subTest(missing=field):
                self.rejects({key: value for key, value in PRESENTATION.items() if key != field}, ICON)

    def test_rejects_icons_the_library_cannot_show_well(self) -> None:
        icons = {
            "not a WebP": b"\x89PNG\r\n\x1a\n" + b"\0" * 40,
            "lossless": webp(codec=b"VP8L"),
            "empty": b"",
            "cut off": ICON[:20],
            "not square": webp(512, 256),
            "another size": webp(256, 256),
            "too large to travel in the list": webp(extra=sync.ICON_MAX_BYTES),
        }
        for name, icon in icons.items():
            with self.subTest(name):
                self.rejects(PRESENTATION, icon)

    def test_a_linked_harness_has_its_skills_name(self) -> None:
        for name in ("word", "other"):
            harness = self.root / "harnesses" / name
            harness.mkdir()
            metadata = json.loads((self.package / "capability.json").read_text())
            metadata.pop("linkedHarness", None)
            (harness / "capability.json").write_text(json.dumps(metadata))
            (harness / "run").write_text("")
            (harness / "harness.json").write_text(json.dumps({"name": name, "version": "1.0.0", "entrypoint": "run"}))
        path = self.package / "capability.json"
        path.write_text(json.dumps({**json.loads(path.read_text()), "linkedHarness": {"id": "word", "version": "1.0.0"}}))
        sync.generate_registry(self.root)
        path.write_text(json.dumps({**json.loads(path.read_text()), "linkedHarness": {"id": "other", "version": "1.0.0"}}))
        with self.assertRaisesRegex(sync.SyncError, "has its skill's name"):
            sync.generate_registry(self.root)

    def test_harnesses_have_no_presentation(self) -> None:
        self.write(PRESENTATION, ICON)
        harness = self.root / "harnesses/word"
        harness.mkdir()
        (harness / "capability.json").write_text((self.package / "capability.json").read_text())
        (harness / "run").write_text("")
        (harness / "harness.json").write_text(json.dumps({"name": "word", "version": "1.0.0", "entrypoint": "run"}))
        with self.assertRaisesRegex(sync.SyncError, "only for skills"):
            sync.generate_registry(self.root)

    def test_every_skill_says_what_people_can_ask_for(self) -> None:
        described = sync.generate_presentations(ROOT)["skills"]
        self.assertEqual(sorted(described), [path.name for path in sync.package_directories(ROOT, "skills")])


if __name__ == "__main__":
    unittest.main()
