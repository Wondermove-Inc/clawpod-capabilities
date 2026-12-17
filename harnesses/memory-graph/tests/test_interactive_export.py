import copy
import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("semantic_export_v11", ROOT / "semantic_v11.py")
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)
API = {"error": ValueError}


class InteractiveExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def source(self):
        return {"path": "memory/topic.md", "line_start": 2, "line_end": 3,
                "source_content_hash": "a" * 64, "claim_content_hash": "b" * 64}

    def validated(self):
        entities = []
        for i, typ in enumerate(("Person", "Project", "Decision", "Cause", "Effect", "Event")):
            entities.append({"proposal_id": f"p-e-{i}", "kind": "entity", "claim_id": "claim-safe",
                             "source": self.source(), "payload": {"entity_id": f"{typ.lower()}:{i}", "type": typ},
                             "basis": "private rationale for entity", "lifecycle": "candidate"})
        assertions = [{"proposal_id": "p-a", "kind": "assertion", "claim_id": "claim-safe",
                       "source": self.source(), "payload": {"subject": {"entity_id": "decision:2", "type": "Decision"},
                       "predicate": "motivated_by", "object": {"entity_id": "cause:3", "type": "Cause"}},
                       "basis": "private rationale for assertion", "lifecycle": "candidate"}]
        value = {"schema_version": "memory-graph-validated-proposals/v1", "namespace": "n",
                 "entity_proposals": entities, "assertion_proposals": assertions, "quarantine": []}
        value["validated_hash"] = M.sha(value)
        return value

    def snapshot(self):
        source = self.source()
        entities = [{"semantic_id": f"e{i}", "entity_id": f"{typ.lower()}:{i}", "type": typ,
                     "claim_id": "approved-claim", "source": source, "label": "approved/private"}
                    for i, typ in enumerate(("Person", "Project", "Decision", "Cause", "Effect", "Event"))]
        assertions = [{"semantic_id": "a1", "subject": {"entity_id": "decision:2", "type": "Decision"},
                       "predicate": "caused", "object": {"entity_id": "effect:4", "type": "Effect"},
                       "claim_id": "approved-claim", "source": source, "label": "approved/private"}]
        value = {"schema_version": M.SCHEMA_SNAPSHOT, "namespace": "n", "entities": entities,
                 "assertions": assertions, "candidates": [], "quarantine": []}
        value["snapshot_hash"] = M.sha(value)
        return value

    def test_inert_and_approved_are_truthful_offline_interactive_and_deterministic(self):
        for bundle, status in ((self.validated(), "UNAPPROVED / INERT"), (self.snapshot(), "APPROVED")):
            first = self.out / ("inert.html" if status.startswith("UN") else "approved.html")
            second = self.out / ("inert-2.html" if status.startswith("UN") else "approved-2.html")
            one = M.export_html(bundle, first, API)
            two = M.export_html(copy.deepcopy(bundle), second, API)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(one["sha256"], two["sha256"])
            text = first.read_text()
            self.assertIn(status, text)
            self.assertIn('<svg id="stage"', text)
            self.assertIn('marker-end', text)
            for control in ("search", "entity-filter", "relation-filter", "claim-filter", "status-filter"):
                self.assertIn(f'id="{control}"', text)
            for typ in ("Person", "Project", "Decision", "Cause", "Effect", "Event"):
                self.assertIn(f'.{typ}', text)
            self.assertIn("nodeDrag", text)
            self.assertIn("onwheel", text)
            self.assertIn("provenance", text)
            self.assertNotIn("private rationale", text)
            self.assertNotIn("claim-safe", text)
            self.assertNotIn("approved-claim", text)
            self.assertRegex(text, r'cluster-[a-f0-9]{16}')
            self.assertIn("p.onkeydown", text)
            self.assertIn("g.onkeydown", text)
            self.assertIn("updateNode(n.id)", text)
            self.assertNotIn("updateNode(n.id);draw()", text)
            self.assertNotRegex(text, r'(?:https?:)?//')
            self.assertNotRegex(text, r'<(?:script|link|img)[^>]+(?:src|href)=')
            self.assertEqual(one["network_requests"], 0)

    def test_dangling_endpoints_lifecycle_mislabeling_and_secret_redaction(self):
        dangling = self.validated()
        dangling["assertion_proposals"][0]["payload"]["object"]["entity_id"] = "cause:missing"
        dangling["validated_hash"] = M.sha({k: v for k, v in dangling.items() if k != "validated_hash"})
        with self.assertRaises(ValueError):
            M.export_html(dangling, self.out / "dangling.html", API)
        mislabeled = self.snapshot()
        mislabeled["entities"][0]["label"] = "candidate/inert"
        mislabeled["snapshot_hash"] = M.sha({k: v for k, v in mislabeled.items() if k != "snapshot_hash"})
        with self.assertRaises(ValueError):
            M.export_html(mislabeled, self.out / "mislabel.html", API)
        secret = self.validated()
        secret["entity_proposals"][0]["basis"] = "api_key=abcdefghijklmnop"
        secret["entity_proposals"][0]["source"]["path"] = "memory/api_key=abcdefghijklmnop.md"
        secret["validated_hash"] = M.sha({k: v for k, v in secret.items() if k != "validated_hash"})
        M.export_html(secret, self.out / "redacted.html", API)
        text = (self.out / "redacted.html").read_text()
        self.assertIn("[REDACTED]", text)
        self.assertNotIn("abcdefghijklmnop", text)

    def test_candidate_collections_require_arrays_before_combining(self):
        for field in ("entity_proposals", "assertion_proposals"):
            for invalid in (None, {}):
                bundle = self.validated()
                bundle[field] = invalid
                bundle["validated_hash"] = M.sha({k: v for k, v in bundle.items() if k != "validated_hash"})
                with self.assertRaises(ValueError):
                    M.export_html(bundle, self.out / f"invalid-{field}.html", API)

    def korean_validated(self):
        claim = "김민수는 결제 서비스 DB로 PostgreSQL을 선택했다 왜냐하면 트랜잭션 격리 수준과 JSONB 인덱스가 필요했기 때문이다."
        source = {**self.source(), "claim_content_hash": "c" * 64}
        def span(text):
            start = claim.find(text) if text in claim else 0
            return {"start": start, "end": start + len(text), "text": text}
        def entity(i, typ, text):
            return {"proposal_id": f"k-e-{i}", "kind": "entity", "claim_id": "k1", "source": source,
                    "payload": {"entity_id": f"{typ.lower()}:k{i}", "type": typ},
                    "evidence": {"mentions": [{"role": "entity", **span(text)}], "evidence_hash": "d" * 64},
                    "basis": "b", "lifecycle": "candidate"}
        entities = [entity(0, "Person", "김민수"), entity(1, "Decision", "결제 서비스 DB로 PostgreSQL"),
                    entity(2, "Cause", "트랜잭션 격리 수준과 JSONB 인덱스가 필요했기")]
        # Many unrelated nodes force the old ring layout into label collisions.
        entities += [entity(10 + i, typ, f"{typ} 장기 프로젝트 이름이 아주 길게 이어지는 경우 {i}") for i, typ in
                     enumerate(["Person", "Project", "Decision", "Cause", "Effect", "Event"] * 3)]
        assertions = [{"proposal_id": "k-a", "kind": "assertion", "claim_id": "k1", "source": source,
                       "payload": {"subject": {"entity_id": "person:k0", "type": "Person"}, "predicate": "decided",
                                   "object": {"entity_id": "decision:k1", "type": "Decision"}},
                       "evidence": {"mentions": [{"role": "subject", **span("김민수")}, {"role": "predicate", **span("선택했다")},
                                                 {"role": "object", **span("결제 서비스 DB로 PostgreSQL")}], "evidence_hash": "e" * 64},
                       "basis": "b", "lifecycle": "candidate"}]
        value = {"schema_version": "memory-graph-validated-proposals/v1", "namespace": "n",
                 "entity_proposals": entities, "assertion_proposals": assertions, "quarantine": []}
        value["validated_hash"] = M.sha(value)
        return value, claim

    def graph_data(self, path):
        text = path.read_text()
        return json.loads(re.search(r'<script id="graph-data" type="application/json">(.*?)</script>', text, re.S).group(1))

    def test_labels_are_grounded_names_and_panel_shows_claim_and_date(self):
        bundle, claim = self.korean_validated()
        output = self.out / "korean.html"
        M.export_html(bundle, output, API, claims={"c" * 64: {"text": claim, "date": "2025-10-03T00:00:00.000Z"}})
        graph = self.graph_data(output)
        labels = {n["label"] for n in graph["nodes"]}
        self.assertIn("김민수", labels)
        self.assertIn("결제 서비스 DB로 PostgreSQL", labels)
        self.assertFalse([x for x in labels if re.fullmatch(r"(Person|Project|Decision|Cause|Effect|Event|Unknown) \d+", x)])
        person = next(n for n in graph["nodes"] if n["label"] == "김민수")
        self.assertEqual(person["detail"]["claim"], claim)
        self.assertEqual(person["detail"]["date"], "2025-10-03T00:00:00.000Z")
        edge = graph["edges"][0]
        self.assertEqual((edge["detail"]["subject"], edge["detail"]["object"]), ("김민수", "결제 서비스 DB로 PostgreSQL"))
        self.assertEqual(edge["detail"]["claim"], claim)
        self.assertIn('lang="ko"', output.read_text())

    def test_entity_shared_across_claims_renders_once(self):
        # The skill tells agents to reuse one entity (a person, a project) across claims; export must not reject it.
        bundle, _ = self.korean_validated()
        again = json.loads(json.dumps(bundle["entity_proposals"][0]))
        again.update(proposal_id="k-e-0-again", claim_id="k2")
        bundle["entity_proposals"].append(again)
        bundle["assertion_proposals"].append({**json.loads(json.dumps(bundle["assertion_proposals"][0])), "proposal_id": "k-a2", "claim_id": "k2"})
        bundle.pop("validated_hash"); bundle["validated_hash"] = M.sha(bundle)
        output = self.out / "shared.html"
        result = M.export_html(bundle, output, API)
        graph = self.graph_data(output)
        self.assertEqual([n["label"] for n in graph["nodes"]].count("김민수"), 1)
        self.assertEqual(result["node_count"], len(bundle["entity_proposals"]) - 1)
        self.assertEqual(len(graph["edges"]), 2)

    def test_layout_positions_never_overlap_node_label_boxes(self):
        bundle, _ = self.korean_validated()
        output = self.out / "layout.html"
        M.export_html(bundle, output, API)
        boxes = []
        nodes = self.graph_data(output)["nodes"]
        self.assertTrue(any(len(n["lines"]) == 3 for n in nodes))
        for n in nodes:
            width = max([40] + [13 * len(line) for line in n["lines"]])
            boxes.append((n["x"] - width / 2, n["y"] - 20, n["x"] + width / 2, n["y"] + 36 + 16 * (len(n["lines"]) - 1) + 5))
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                self.assertFalse(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3], (a, b))

    def test_gateway_manifest_keeps_canonical_typed_contract(self):
        manifest = json.loads((ROOT / "harness.json").read_text())
        command = manifest["commands"]["semantic-export-html"]
        self.assertEqual(command["safetyClasses"], ["writeSafe"])
        self.assertEqual(set(command["inputSchema"]["required"]), {"input", "output", "outputRoot"})
        self.assertFalse(command["inputSchema"]["additionalProperties"])
        self.assertEqual([x["flag"] for x in command["argMap"][:3]], ["--input", "--output", "--output-root"])


if __name__ == "__main__":
    unittest.main()
