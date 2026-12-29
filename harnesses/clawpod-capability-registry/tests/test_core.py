from __future__ import annotations

import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).resolve().parents[1] / "clawpod_capability_registry.py"
SPEC = importlib.util.spec_from_file_location("clawpod_capability", MODULE_PATH)
assert SPEC and SPEC.loader
cap = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cap)


def fixture_entry(version: str, payload: bytes) -> dict:
    return {
        "id": "example-skill",
        "type": "skill",
        "version": version,
        "description": "Example capability used by tests.",
        "path": "skills/example-skill",
        "compatibility": {"openclaw": ">=2026.4.0"},
        "safety": {"risk": "write-safe", "approvalRequired": True},
        "files": [{"path": "SKILL.md", "sha256": hashlib.sha256(payload).hexdigest()}],
    }


class CoreTests(unittest.TestCase):
    def test_search_matches_localized_and_legacy_descriptions_without_duplicates(self) -> None:
        localized = fixture_entry("1.0.0", b"content")
        localized["descriptionI18n"] = {
            "en": localized["description"],
            "ko": "근거를 검색하고 검증하는 테스트 능력입니다.",
        }
        legacy = {**fixture_entry("1.0.0", b"legacy"), "id": "legacy-example"}
        parser = cap.build_parser()
        with patch.object(cap, "entries", return_value=[localized, legacy]):
            for query, expected_ids in (
                ("근거", [localized["id"]]),
                ("  검증  ", [localized["id"]]),
                ("CAPABILITY", [localized["id"], legacy["id"]]),
                ("example-skill", [localized["id"]]),
                ("no matching text", []),
            ):
                with self.subTest(query=query):
                    result = cap.run(parser.parse_args(["search", "--query", query]))
                    self.assertEqual([e["id"] for e in result["capabilities"]], expected_ids)
                    self.assertEqual(result["count"], len(expected_ids))
            limited = cap.run(parser.parse_args(["search", "--query", "capability", "--limit", "1"]))
            self.assertEqual(limited["count"], 1)
            self.assertEqual(len(limited["capabilities"]), 1)

    def test_discovery_outputs_preserve_both_languages(self) -> None:
        entry = fixture_entry("1.0.0", b"content")
        entry["descriptionI18n"] = {"en": entry["description"], "ko": "근거를 검색하는 테스트 능력입니다."}
        parser = cap.build_parser()
        with patch.object(cap, "entries", return_value=[entry]):
            for argv in (["list"], ["search", "--query", "근거"], ["inspect", "--id", entry["id"]]):
                with self.subTest(argv=argv):
                    result = cap.run(parser.parse_args(argv))
                    actual = result if argv[0] == "inspect" else result["capabilities"][0]
                    self.assertEqual(actual["descriptionI18n"], entry["descriptionI18n"])
                    self.assertEqual(actual["description"], entry["description"])
                    self.assertNotIn("files", actual)

    def test_workflow_empty_existing_file_append_and_idempotence(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workflow = Path(directory) / "WORKFLOW.md"
            workflow.write_bytes(b"")
            first = cap.activate_workflow_policy(str(workflow))
            after = workflow.read_bytes()
            self.assertTrue(first["changed"])
            self.assertEqual(first["policyStatus"], "active")
            self.assertEqual(first["policyVersion"], cap.WORKFLOW_POLICY_VERSION)
            second = cap.activate_workflow_policy(str(workflow))
            self.assertFalse(second["changed"])
            self.assertEqual(workflow.read_bytes(), after)

    def test_workflow_preserves_sentinel_bytes_before_and_after_replacement(self) -> None:
        before = b"\xef\xbb\xbf# user header\r\nSENTINEL-BEFORE\x00\n"
        after = b"\r\nSENTINEL-AFTER\xff\n"
        old = cap.WORKFLOW_BEGIN + b"\nold managed policy\n" + cap.WORKFLOW_END
        with tempfile.TemporaryDirectory() as directory:
            workflow = Path(directory) / "WORKFLOW.md"
            workflow.write_bytes(before + old + after)
            result = cap.activate_workflow_policy(str(workflow))
            updated = workflow.read_bytes()
            self.assertTrue(result["changed"])
            self.assertEqual(result["previousPolicyStatus"], "outdated")
            self.assertTrue(updated.startswith(before))
            self.assertTrue(updated.endswith(after))
            self.assertEqual(updated[:len(before)], before)
            self.assertEqual(updated[-len(after):], after)

    def test_workflow_missing_is_created(self) -> None:
        # Regression: a missing WORKFLOW.md (any file name) used to be refused.
        with tempfile.TemporaryDirectory() as directory:
            workflow = Path(directory) / "nested" / "AGENT-NOTES.md"
            result = cap.activate_workflow_policy(str(workflow))
            self.assertEqual(result["previousPolicyStatus"], "workflow_missing")
            self.assertEqual(result["policyStatus"], "active")
            self.assertEqual(workflow.read_bytes(), cap.WORKFLOW_POLICY + b"\n")

    def test_malformed_workflow_markers_are_repaired_keeping_user_bytes(self) -> None:
        malformed = [
            cap.WORKFLOW_BEGIN + b"\nunclosed",
            cap.WORKFLOW_END + b"\n" + cap.WORKFLOW_BEGIN,
            cap.WORKFLOW_BEGIN + b"\n" + cap.WORKFLOW_BEGIN + b"\n" + cap.WORKFLOW_END,
            cap.WORKFLOW_BEGIN + b"\n" + cap.WORKFLOW_END + b"\n" + cap.WORKFLOW_END,
        ]
        with tempfile.TemporaryDirectory() as directory:
            workflow = Path(directory) / "WORKFLOW.md"
            for payload in malformed:
                workflow.write_bytes(b"user line\n" + payload)
                result = cap.activate_workflow_policy(str(workflow))
                self.assertEqual(result["previousPolicyStatus"], "malformed")
                self.assertEqual(result["policyStatus"], "active")
                self.assertTrue(result["warnings"])
                self.assertTrue(workflow.read_bytes().startswith(b"user line\n"))

    def test_workflow_status_is_read_only_and_path_hashed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workflow = Path(directory) / "WORKFLOW.md"
            workflow.write_bytes(b"user content")
            before = workflow.read_bytes()
            status = cap.inspect_workflow_policy(str(workflow))
            self.assertEqual(status["policyStatus"], "absent")
            self.assertEqual(len(status["workflowPathHash"]), 64)
            self.assertNotIn(str(workflow), json.dumps(status))
            self.assertEqual(workflow.read_bytes(), before)

    def test_unrelated_install_does_not_mutate_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            workflow = Path(directory) / "WORKFLOW.md"
            workflow.write_bytes(b"unrelated sentinel")
            with patch.object(cap, "install_unit", return_value={"unit": []}) as install:
                result = cap.install_unit_with_onboarding(
                    fixture_entry("1.0.0", b"x"), directory, None, replace=False, workflow=str(workflow)
                )
            install.assert_called_once()
            self.assertEqual(result, {"unit": []})
            self.assertEqual(workflow.read_bytes(), b"unrelated sentinel")

    def test_registry_install_without_workflow_warns_and_rolls_back_on_onboarding_failure(self) -> None:
        entry = {**fixture_entry("1.0.0", b"x"), "id": "clawpod-capability-registry"}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "skills"
            destination = root / entry["id"]
            destination.mkdir(parents=True)
            (destination / "old").write_bytes(b"old")
            workflow = Path(directory) / "WORKFLOW.md"
            workflow.write_bytes(b"sentinel")
            # Regression: a missing --workflow-path used to refuse the install.
            with patch.object(cap, "install_unit", return_value={"unit": []}) as install:
                result = cap.install_unit_with_onboarding(entry, str(root), None, replace=True, workflow=None)
            install.assert_called_once()
            self.assertIn("workflow-activate", result["warnings"][0])
            self.assertEqual(workflow.read_bytes(), b"sentinel")

            def fake_install(*_: object, **__: object) -> dict:
                shutil = __import__("shutil")
                shutil.rmtree(destination)
                destination.mkdir()
                (destination / "new").write_bytes(b"new")
                return {"unit": []}

            with patch.object(cap, "install_unit", side_effect=fake_install), patch.object(
                cap, "atomic_write", side_effect=OSError("disk full")
            ):
                with self.assertRaises(OSError):
                    cap.install_unit_with_onboarding(entry, str(root), None, replace=True, workflow=str(workflow))
            self.assertEqual((destination / "old").read_bytes(), b"old")
            self.assertFalse((destination / "new").exists())
            self.assertEqual(workflow.read_bytes(), b"sentinel")

    def test_registry_install_completes_workflow_onboarding(self) -> None:
        entry = {**fixture_entry("1.0.0", b"x"), "id": "clawpod-capability-registry"}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "skills"
            workflow = Path(directory) / "WORKFLOW.md"
            workflow.write_bytes(b"owner content\n")
            with patch.object(cap, "install_unit", return_value={"unit": [{"id": entry["id"]}]}):
                result = cap.install_unit_with_onboarding(
                    entry, str(root), None, replace=False, workflow=str(workflow)
                )
            self.assertTrue(result["onboardingComplete"])
            self.assertEqual(result["workflowPolicy"]["policyStatus"], "active")
            self.assertTrue(result["workflowPolicy"]["changed"])
            self.assertTrue(workflow.read_bytes().startswith(b"owner content\n"))

    def test_choose_latest_and_exact_version(self) -> None:
        items = [fixture_entry("0.1.0", b"old"), fixture_entry("0.2.0", b"new")]
        with patch.object(cap, "entries", return_value=items):
            self.assertEqual(cap.choose("example-skill")["version"], "0.2.0")
            self.assertEqual(cap.choose("example-skill", "0.1.0")["version"], "0.1.0")

    def test_choose_prefers_skill_when_ids_collide(self) -> None:
        # Regression: a shared skill/harness id used to fail with ambiguous_type.
        skill=fixture_entry("0.1.0",b"skill")
        harness={**skill,"type":"harness","path":"harnesses/example-skill"}
        with patch.object(cap,"entries",return_value=[skill,harness]):
            self.assertEqual(cap.choose("example-skill")["type"],"skill")
            self.assertEqual(cap.choose("example-skill",capability_type="harness")["type"],"harness")

    def test_lifecycle_type_is_optional_and_shared_id_selects_skill(self) -> None:
        parser=cap.build_parser()
        for command in ("install","update","validate"):
            args=parser.parse_args([command,"--id","example-skill","--target-root","/tmp/target"])
            self.assertIsNone(args.type)
        skill=fixture_entry("0.1.0",b"skill")
        harness={**skill,"type":"harness","path":"harnesses/example-skill"}
        with patch.object(cap,"entries",return_value=[skill,harness]):
            self.assertEqual(cap.run(parser.parse_args(["inspect","--id","example-skill"]))["type"],"skill")

    def test_single_candidate_omitted_type_routes_target_root_from_selected_entry(self) -> None:
        parser=cap.build_parser();skill=fixture_entry("0.1.0",b"skill")
        args=parser.parse_args(["install","--id","example-skill","--target-root","/tmp/skill-root"])
        with patch.object(cap,"entries",return_value=[skill]),patch.object(cap,"install_unit_with_onboarding",return_value={"unit":[]}) as install:
            cap.run(args)
        install.assert_called_once_with(skill,"/tmp/skill-root",None,replace=False,workflow=None)
        args=parser.parse_args(["update","--id","example-skill","--target-root","/tmp/skill-root"])
        with patch.object(cap,"entries",return_value=[skill]),patch.object(cap,"install_unit_with_onboarding",return_value={"unit":[]}) as install:
            cap.run(args)
        # Regression: update of a missing copy used to fail with not_installed; it now installs.
        install.assert_called_once_with(skill,"/tmp/skill-root",None,replace=True,workflow=None)
        harness={**skill,"type":"harness","path":"harnesses/example-skill"}
        args=parser.parse_args(["install","--id","example-skill","--target-root","/tmp/harness-root"])
        with patch.object(cap,"entries",return_value=[harness]),patch.object(cap,"install_unit_with_onboarding",return_value={"unit":[]}) as install:
            cap.run(args)
        install.assert_called_once_with(harness,None,"/tmp/harness-root",replace=False,workflow=None)

    def test_linked_unit_install_validate_and_partial_rollback(self) -> None:
        skill_payload=b"skill"; harness_manifest=json.dumps({"entrypoint":"run.py"}).encode(); run=b"#!/usr/bin/env python3\n"
        skill={**fixture_entry("0.1.0",skill_payload),"linkedHarness":{"id":"example-skill","version":"0.2.0"}}
        harness={"id":"example-skill","type":"harness","version":"0.2.0","description":"Example harness used by tests.","path":"harnesses/example-skill","compatibility":{"openclaw":">=2026.4.0"},"safety":{"risk":"write-safe","approvalRequired":True},"files":[{"path":"harness.json","sha256":hashlib.sha256(harness_manifest).hexdigest()},{"path":"run.py","sha256":hashlib.sha256(run).hexdigest()}]}
        payloads={"SKILL.md":skill_payload,"harness.json":harness_manifest,"run.py":run}
        def fetch(url:str,**_:object)->bytes:return payloads[url.rsplit('/',1)[-1]]
        with tempfile.TemporaryDirectory() as sroot,tempfile.TemporaryDirectory() as hroot:
            with patch.object(cap,"entries",return_value=[skill,harness]),patch.object(cap,"fetch_bytes",side_effect=fetch):
                result=cap.install_unit(skill,sroot,hroot,replace=False)
                self.assertTrue(result["transactional"]);self.assertEqual(len(cap.validate_unit(skill,sroot,hroot)["unit"]),2)
            shutil_path=Path(hroot)/"example-skill"/"run.py"; before=shutil_path.read_bytes()
            bad={**harness,"files":[*harness["files"][:-1],{"path":"run.py","sha256":"0"*64}]}
            with patch.object(cap,"entries",return_value=[skill,bad]),patch.object(cap,"fetch_bytes",side_effect=fetch):
                with self.assertRaises(cap.CapabilityError):cap.install_unit(skill,sroot,hroot,replace=True)
            self.assertEqual(shutil_path.read_bytes(),before)

    def test_linked_unit_with_one_root_installs_that_part_and_warns(self) -> None:
        # Regression: a linked Skill used to be refused unless both roots were given.
        skill={**fixture_entry("0.1.0",b"x"),"linkedHarness":{"id":"example-skill","version":"0.2.0"}}
        harness={**fixture_entry("0.2.0",b"x"),"type":"harness"}
        with tempfile.TemporaryDirectory() as sroot, patch.object(cap,"entries",return_value=[skill,harness]), patch.object(cap,"fetch_bytes",return_value=b"x"):
            result=cap.install_unit(skill,sroot,None,replace=False)
            self.assertEqual([item["type"] for item in result["unit"]],["skill"])
            self.assertIn("--harnesses-root",result["warnings"][0])
            self.assertEqual([item["type"] for item in cap.validate_unit(skill,sroot,None)["unit"]],["skill"])

    def test_a_skill_is_recorded_the_way_the_platform_records_it(self) -> None:
        # The ClawPod platform reads this file and these names (openclaw-cloud agent/activity-sidecar): it shows a skill's
        # version, updates it, and removes its Harness with it by them.
        entry={**fixture_entry("0.1.0",b"x"),"linkedHarness":{"id":"example-skill","version":"0.2.0"}}
        harness={**fixture_entry("0.2.0",b"x"),"type":"harness"}
        with_harness={"source":"registry","version":"0.1.0","harnessId":"example-skill","harnessVersion":"0.2.0"}
        without={**with_harness,"harnessId":None,"harnessVersion":None}
        for name,skill,harnesses,expected in [("linked Harness installed too",entry,True,with_harness),("linked Harness skipped",entry,False,without),("no Harness",fixture_entry("0.1.0",b"x"),True,without)]:
            with self.subTest(name), tempfile.TemporaryDirectory() as sroot, tempfile.TemporaryDirectory() as hroot, patch.object(cap,"entries",return_value=[skill,harness]), patch.object(cap,"fetch_bytes",return_value=b"x"), patch.object(cap,"ensure_harness_entrypoint_executable"):
                for replace in (False,True):
                    cap.install_unit(skill,sroot,hroot if harnesses else None,replace=replace)
                    folder=Path(sroot)/"example-skill"
                    self.assertEqual(json.loads((folder/".clawpod-capability.json").read_text()),expected)
                    # The ClawPod runtime reads a skill's version from this one (clawpod-agent src/agents/capabilities/registry.ts).
                    provenance=json.loads((folder/".clawpod-install.json").read_text())
                    self.assertEqual([provenance[key] for key in ("repository","id","type","version")],["https://github.com/Wondermove-Inc/clawpod-capabilities","example-skill","skill","0.1.0"])

    def test_rejects_unsafe_package_path(self) -> None:
        with self.assertRaises(cap.CapabilityError):
            cap.validate_relative_path("../secret")

    def test_rollback_from_external_backup_and_restore_on_failure(self) -> None:
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as other:
            live = Path(root) / "foo"; live.mkdir(); (live / "SKILL.md").write_text("live")
            backup = Path(other) / "bk"; backup.mkdir(); (backup / "SKILL.md").write_text("backup")
            with patch.object(cap.shutil, "move", side_effect=OSError(18, "Invalid cross-device link")):
                with self.assertRaises(OSError):
                    cap.rollback_installation("foo", root, str(backup))
            self.assertEqual((live / "SKILL.md").read_text(), "live")
            result = cap.rollback_installation("foo", root, str(backup))
            self.assertEqual((live / "SKILL.md").read_text(), "backup")
            self.assertTrue(result["displacedCurrent"])

    def test_install_validate_update_and_rollback(self) -> None:
        old = b"---\nname: example-skill\ndescription: old\n---\n"
        new = b"---\nname: example-skill\ndescription: new\n---\n"
        old_entry = fixture_entry("0.1.0", old)
        new_entry = fixture_entry("0.2.0", new)

        def fetch_old(url: str, **_: object) -> bytes:
            self.assertTrue(url.startswith(cap.RAW_BASE + "/"))
            return old

        def fetch_new(url: str, **_: object) -> bytes:
            self.assertTrue(url.startswith(cap.RAW_BASE + "/"))
            return new

        with tempfile.TemporaryDirectory() as directory:
            with patch.object(cap, "fetch_bytes", side_effect=fetch_old):
                installed = cap.install_entry(old_entry, directory, replace=False, backup=False)
            self.assertEqual(installed["type"],"skill")
            self.assertEqual(installed["verifiedFiles"], 1)
            validation=cap.validate_installation(old_entry, directory)
            self.assertEqual(validation["type"],"skill")
            self.assertEqual(validation["checked"], ["SKILL.md"])

            # Regression: installing over an existing copy used to fail with already_exists.
            with patch.object(cap, "fetch_bytes", side_effect=fetch_old):
                again = cap.install_entry(old_entry, directory, replace=False, backup=False)
            self.assertIsNotNone(again["backup"])

            with patch.object(cap, "fetch_bytes", side_effect=fetch_new):
                updated = cap.install_entry(new_entry, directory, replace=True, backup=True)
            self.assertIsNotNone(updated["backup"])
            self.assertEqual(cap.validate_installation(new_entry, directory)["checked"], ["SKILL.md"])

            result = cap.rollback_installation("example-skill", directory, None)
            self.assertEqual(Path(result["destination"]).joinpath("SKILL.md").read_bytes(), old)

    def test_harness_install_makes_entrypoint_executable(self) -> None:
        manifest = json.dumps({"entrypoint": "run.py"}).encode()
        entrypoint = b"#!/usr/bin/env python3\n"
        entry = {
            "id": "example-harness",
            "type": "harness",
            "version": "0.1.0",
            "description": "Example harness used by tests.",
            "path": "harnesses/example-harness",
            "compatibility": {"openclaw": ">=2026.4.0"},
            "safety": {"risk": "write-safe", "approvalRequired": True},
            "files": [
                {"path": "harness.json", "sha256": hashlib.sha256(manifest).hexdigest()},
                {"path": "run.py", "sha256": hashlib.sha256(entrypoint).hexdigest()},
            ],
        }
        payloads = {"harness.json": manifest, "run.py": entrypoint}

        def fetch(url: str, **_: object) -> bytes:
            return payloads[url.rsplit("/", 1)[-1]]

        with tempfile.TemporaryDirectory() as directory:
            with patch.object(cap, "fetch_bytes", side_effect=fetch):
                cap.install_entry(entry, directory, replace=False, backup=False)
            mode = (Path(directory) / "example-harness" / "run.py").stat().st_mode
            self.assertTrue(mode & 0o111)

    def test_validation_detects_modified_file(self) -> None:
        payload = b"original"
        entry = fixture_entry("0.1.0", payload)
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "example-skill"
            destination.mkdir()
            (destination / "SKILL.md").write_bytes(b"modified")
            # Advisory: drift is reported, not raised.
            result = cap.validate_installation(entry, directory)
            self.assertFalse(result["valid"])
            self.assertEqual(result["mismatches"], ["SKILL.md"])

    def test_rollback_accepts_any_backup_directory(self) -> None:
        # Regression: --backup outside the capability backup directory used to be refused.
        with tempfile.TemporaryDirectory() as directory:
            backup = Path(directory) / "elsewhere"
            backup.mkdir()
            (backup / "SKILL.md").write_bytes(b"restored")
            result = cap.rollback_installation("example-skill", str(Path(directory) / "root"), str(backup))
            self.assertEqual((Path(result["destination"]) / "SKILL.md").read_bytes(), b"restored")

    def test_search_limit_has_no_upper_cap(self) -> None:
        with patch.object(cap, "entries", return_value=[fixture_entry("1.0.0", b"x")]):
            result = cap.run(cap.build_parser().parse_args(["search", "--query", "example", "--limit", "1000"]))
        self.assertEqual(result["count"], 1)

    def test_provenance_contains_no_secret_fields(self) -> None:
        entry = fixture_entry("0.1.0", b"content")
        record = cap.provenance(entry, entry["files"])
        encoded = json.dumps(record).lower()
        self.assertNotIn("token", encoded)
        self.assertNotIn("password", encoded)


if __name__ == "__main__":
    unittest.main()
