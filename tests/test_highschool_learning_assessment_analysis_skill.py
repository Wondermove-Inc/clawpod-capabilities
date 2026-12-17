from __future__ import annotations

import importlib.util
import json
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

    def test_weak_rows_rank_by_loss_relative_to_full_score(self) -> None:
        data = json.loads((EXAMPLES / "sample-g1-oct.json").read_text(encoding="utf-8"))
        rows = build_deck.Deck(data).weak_rows()
        ratios = [r["l"] / r["s"]["full"] for r in rows]
        self.assertEqual(ratios, sorted(ratios, reverse=True))
        names = [r["s"]["name"] for r in rows]
        self.assertLess(names.index("통합사회"), names.index("영어"))  # −6/50 outranks −8/100


if __name__ == "__main__":
    unittest.main()
