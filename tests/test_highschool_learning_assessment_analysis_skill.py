from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/highschool-learning-assessment-analysis/scripts"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module


qa, build_deck = load("qa"), load("build_deck")
EXAMPLES = SCRIPTS.parent / "examples"


class HighschoolQaTests(unittest.TestCase):
    def test_leftovers_match_whole_numbers_only(self) -> None:
        self.assertFalse(qa.leftover("1/225", "국어 석차 11/225"))   # was a false failure
        self.assertTrue(qa.leftover("1/225", "석차 1/225 상위"))
        self.assertFalse(qa.leftover("96.37", "196.375"))
        self.assertTrue(qa.leftover("홍길동", "학생 홍길동"))

    def test_headline_numbers_must_match_targets(self) -> None:
        data = json.loads((EXAMPLES / "sample-g1-oct.json").read_text(encoding="utf-8"))
        self.assertEqual(qa.target_warnings(data), [])
        data["slides"]["next"]["headline"] = "다음 목표: 수학 3등급, 영어 80점 이상"
        warnings = qa.target_warnings(data)
        self.assertEqual(len(warnings), 2, warnings)

    def test_weak_rows_rank_whole_subjects_by_loss_over_full_score(self) -> None:
        data = json.loads((EXAMPLES / "sample-g1-oct.json").read_text(encoding="utf-8"))
        deck = build_deck.Deck(data)
        rows = deck.weak_rows()
        # one unit for every row: the whole subject's loss divided by its full score
        for r in rows:
            self.assertEqual(r["l"], r["s"]["full"] - r["s"]["raw"])
            self.assertAlmostEqual(r["ratio"], r["l"] / r["s"]["full"])
        self.assertEqual([r["ratio"] for r in rows], sorted((r["ratio"] for r in rows), reverse=True))
        deck.weak(); html = deck.slides[-1]
        # bar width is proportional to the printed percentage
        pairs = re.findall(r"<em>(\d+)%</em><i style=\"width:([\d.]+)px\"", html)
        self.assertEqual(len(pairs), len(rows))
        top_pct, top_w = map(float, pairs[0])
        for p, w in pairs:
            self.assertAlmostEqual(float(w) / top_w, float(p) / top_pct, delta=0.03)
    def test_qa_findings_are_advisory(self) -> None:
        data = json.loads((EXAMPLES / "sample-g1-oct.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, str(SCRIPTS / "build_deck.py"), str(EXAMPLES / "sample-g1-oct.json"), tmp], check=True, capture_output=True)
            data.setdefault("qa", {})["must_not_contain"] = ["보완"]   # seeded finding: a word every deck has
            seeded = Path(tmp) / "data.json"
            seeded.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            run = subprocess.run([sys.executable, str(SCRIPTS / "qa.py"), str(seeded), tmp, "--no-pdf"], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        report = json.loads(run.stdout)
        self.assertFalse(report["ok"])
        self.assertEqual(report["checks"]["leftovers"]["fails"], ["보완"])

if __name__ == "__main__":
    unittest.main()
