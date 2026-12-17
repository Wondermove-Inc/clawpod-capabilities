"""Deterministic, offline professional photo-studio records.

This module deliberately has no transport code.  Provider execution remains in
clawpod_image_studio.py and results are registered here only after they exist.
"""
from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import re
import shutil
import struct
import tempfile
import uuid
import zipfile
from pathlib import Path

STUDIO_COMMANDS = """project.create project.get project.list brief.save brief.approve
shot.compile shot.list candidate.register generation.register qa.evaluate critic.input
select.record revision.plan finish.record master.approve contact_sheet.create
delivery.prepare delivery.package audit.verify""".split()

PROJECT_STATES = ["intake", "brief_pending", "brief_approved", "shot_plan_approved",
                  "look_development", "production", "selects", "retouch",
                  "continuity_review", "proofing", "approval", "delivery_ready",
                  "delivered", "archived"]
ROLES = {"source", "reference", "attempt", "variant", "select", "editable_master",
         "review_proxy", "proof", "rendition", "delivery_manifest"}
SHOT_TOP = {"shotSpecVersion", "shotId", "projectId", "name", "priority", "purpose",
            "subject", "frame", "look", "constraints", "variants", "providerPlan",
            "outputs", "acceptanceRubricId"}
SHOT_REQUIRED = SHOT_TOP


def _stable(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(value):
    data = value if isinstance(value, bytes) else _stable(value).encode()
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _id(prefix):
    return prefix + "_" + str(uuid.uuid4())


def _closed(api, value, allowed, required=()):
    api.closed(value, allowed, required)


def _dir(root, kind):
    path = root / "studio" / kind
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path


def _record_path(root, kind, ident):
    if not isinstance(ident, str) or not re.fullmatch(r"[a-z]+_[0-9a-f-]{36}", ident):
        raise ValueError("invalid record id")
    return _dir(root, kind) / (ident + ".json")


def _load(api, root, kind, ident):
    try:
        path = _record_path(root, kind, ident)
    except ValueError:
        raise api.E("SCHEMA_INVALID", "invalid record identifier")
    value = api.readj(path, None)
    if value is None:
        raise api.E("NOT_FOUND", f"{kind} record unavailable", 3)
    return value


def _save(api, root, kind, record):
    api.atomic(_record_path(root, kind, record[_primary(kind)]), record)
    return record


def _primary(kind):
    return {"projects": "projectId", "briefs": "briefId", "shots": "shotId",
            "versions": "versionId", "qa": "qaId", "critics": "criticInputId",
            "selections": "selectionId", "revisions": "revisionPlanId",
            "finishes": "finishId", "approvals": "approvalId",
            "contacts": "contactSheetId", "deliveries": "deliveryId"}[kind]


def _base(api, prefix, id_key, actor="system"):
    stamp = api.now()
    return {"schemaVersion": 1, id_key: _id(prefix), "revision": 1,
            "createdAt": stamp, "updatedAt": stamp, "actor": actor}


def _expect(api, record, expected):
    # Optional optimistic-concurrency check: only when the caller passes a revision.
    if expected is not None and expected != record["revision"]:
        raise api.E("STALE_REVISION", "expected revision does not match current record",
                    details={"expectedRevision": expected, "actualRevision": record["revision"]})


def _mutate(api, record):
    record = dict(record)
    record["revision"] += 1
    record["updatedAt"] = api.now()
    return record


def _project(api, root, project_id):
    return _load(api, root, "projects", project_id)


def _asset_path(api, root, raw):
    # Relative paths are looked up under artifacts, then studio/inputs; absolute paths are used as given.
    for base in (root / "artifacts", root / "studio" / "inputs"):
        candidate = api.safe_output(base, raw)
        if candidate.is_file():
            return candidate, str(candidate.relative_to(root)) if candidate.is_relative_to(root) else str(candidate)
    raise api.E("NOT_FOUND", "asset file not found", 3)


def _inspect(api, path):
    return api.inspect_artifact(path)


def _version_for_hash(api, root, digest):
    for path in sorted(_dir(root, "versions").glob("*.json")):
        rec = api.readj(path, {})
        if rec.get("sha256") == digest:
            return rec
    return None


def _register(api, root, x, generation=False):
    allowed = {"projectId", "shotId", "path", "role", "parentVersionIds", "actor",
               "provider", "model", "providerRequestId", "preparedDigest",
               "promptDigest", "referenceHashes", "controls"}
    _closed(api, x, allowed, ("projectId", "shotId", "path", "actor"))
    project = _project(api, root, x["projectId"])
    shot = _load(api, root, "shots", x["shotId"])
    if shot["projectId"] != project["projectId"]:
        raise api.E("SCHEMA_INVALID", "shot does not belong to project")
    role = x.get("role", "variant" if generation else "source")
    if role not in ROLES:
        api.warn(f"role {role!r} is not one of the usual roles: {', '.join(sorted(ROLES))}")
    path, relative = _asset_path(api, root, x["path"])
    inspected = _inspect(api, path)
    parents = x.get("parentVersionIds", [])
    if not isinstance(parents, list):
        raise api.E("SCHEMA_INVALID", "parentVersionIds must be a list")
    parents = list(dict.fromkeys(parents))
    for parent in parents:
        if _load(api, root, "versions", parent)["projectId"] != project["projectId"]:
            api.warn(f"parent {parent} belongs to another project")
    if generation:
        missing = [k for k in ("provider", "model", "promptDigest") if not x.get(k)]
        if missing:
            api.warn("generation provenance is incomplete: " + ", ".join(missing))
        if x.get("provider") and x["provider"] not in api.PROVIDERS:
            api.warn(f"provider {x['provider']!r} is not one this harness knows; recorded as given")
    existing = _version_for_hash(api, root, inspected["sha256"])
    if existing and existing["path"] == relative and existing["role"] == role:
        return {"version": existing, "registered": False, "idempotent": True}
    record = _base(api, "ver", "versionId", x["actor"])
    record.update({"assetId": _id("ast"), "projectId": project["projectId"],
                   "shotId": shot["shotId"], "role": role, "path": relative,
                   "sha256": inspected["sha256"], "bytes": inspected["bytes"],
                   "mimeType": inspected["mimeType"], "dimensions": inspected["dimensions"],
                   "alpha": None, "bitDepth": None, "iccProfile": None,
                   "parentVersionIds": parents, "qa": inspected["qa"],
                   "provenance": {k: x[k] for k in ("provider", "model", "providerRequestId",
                                  "preparedDigest", "promptDigest", "referenceHashes", "controls") if k in x}})
    _save(api, root, "versions", record)
    return {"version": record, "registered": True, "offline": True}


BRIEF_FIELDS = ("title", "businessGoal", "audience", "message", "intendedUses",
                "deliverables", "creativeDirection", "references", "brandConstraints",
                "rightsPolicy", "privacyPolicy", "budget", "successCriteria")


def _advise(api, label, checks):
    """Advisory checker: each failing (or crashing) check becomes a warning, never a refusal."""
    for ok, message in checks:
        try:
            good = ok()
        except Exception:
            good = False
        if not good:
            api.warn(f"{label}: {message}")


def _validate_brief(api, brief):
    if not isinstance(brief, dict):
        raise api.E("SCHEMA_INVALID", "brief must be an object")
    missing = sorted(set(BRIEF_FIELDS) - set(brief))
    _advise(api, "brief", [(lambda: not missing, "missing fields " + ", ".join(missing))])


def _validate_shot(api, spec, project_id):
    if not isinstance(spec, dict):
        raise api.E("SCHEMA_INVALID", "shot spec must be an object")
    missing = sorted(SHOT_REQUIRED - set(spec))
    plan = spec.get("providerPlan") or {}
    _advise(api, f"shot {spec.get('name', spec.get('shotId'))}", [
        (lambda: not missing, "missing fields " + ", ".join(missing)),
        (lambda: spec.get("projectId", project_id) == project_id, "projectId differs from the project it was compiled into"),
        (lambda: plan.get("preferredProvider", "openai") in api.PROVIDERS, "preferred provider is not one this harness knows"),
        (lambda: not set(plan.get("requiredCapabilities", [])) - set(api.PROVIDERS[plan.get("preferredProvider", "openai")]["features"]), "preferred provider does not list every required capability"),
    ])


def _qa(api, version):
    path = Path(version["_absolutePath"])
    data = path.read_bytes()
    findings = []
    if _digest(data) != version["sha256"]:
        findings.append({"code": "HASH_MISMATCH", "severity": "blocking"})
    if not data:
        findings.append({"code": "CORRUPT_ASSET", "severity": "blocking"})
    if version["mimeType"] == "image/png":
        if len(data) < 24 or not data.startswith(b"\x89PNG\r\n\x1a\n"):
            findings.append({"code": "CORRUPT_ASSET", "severity": "blocking"})
        else:
            width, height = struct.unpack(">II", data[16:24])
            if version.get("dimensions") != {"width": width, "height": height}:
                findings.append({"code": "DIMENSION_MISMATCH", "severity": "blocking"})
    return findings


def execute(api, cmd, x, root):
    if cmd == "project.create":
        _closed(api, x, {"name", "actor"}, ("name", "actor"))
        if not isinstance(x["name"], str) or not x["name"].strip():
            raise api.E("SCHEMA_INVALID", "project name is required")
        rec = _base(api, "prj", "projectId", x["actor"])
        rec.update({"name": x["name"].strip(), "state": "intake"})
        return _save(api, root, "projects", rec)
    if cmd == "project.get":
        _closed(api, x, {"projectId"}, ("projectId",))
        return _project(api, root, x["projectId"])
    if cmd == "project.list":
        _closed(api, x, set())
        return {"items": [api.readj(p, {}) for p in sorted(_dir(root, "projects").glob("*.json"))]}
    if cmd == "brief.save":
        _closed(api, x, {"projectId", "expectedProjectRevision", "actor", "brief"}, ("projectId", "actor", "brief"))
        project = _project(api, root, x["projectId"]); _expect(api, project, x.get("expectedProjectRevision"))
        _validate_brief(api, x["brief"])
        rec = next((v for p in sorted(_dir(root, "briefs").glob("*.json"))
                    if (v := api.readj(p, {})).get("projectId") == project["projectId"]), None)
        if rec:
            rec = _mutate(api, rec); rec.update(x["brief"]); rec["approval"] = {"status": "invalidated", "approvalId": None}
        else:
            rec = _base(api, "brf", "briefId", x["actor"]); rec.update(x["brief"]); rec.update({"projectId": project["projectId"], "approval": {"status": "draft", "approvalId": None}})
        project = _mutate(api, project); project["state"] = "brief_pending"
        _save(api, root, "projects", project); _save(api, root, "briefs", rec)
        return {"brief": rec, "project": project}
    if cmd == "brief.approve":
        _closed(api, x, {"projectId", "briefId", "expectedBriefRevision", "approver", "role"}, ("projectId", "briefId", "approver", "role"))
        brief = _load(api, root, "briefs", x["briefId"]); _expect(api, brief, x.get("expectedBriefRevision")); _validate_brief(api, {k: brief[k] for k in BRIEF_FIELDS if k in brief})
        approval = _base(api, "apr", "approvalId", x["approver"]); approval.update({"purpose": "brief", "status": "active", "projectId": x["projectId"], "recordId": brief["briefId"], "recordRevision": brief["revision"], "reviewerRole": x["role"]})
        brief = _mutate(api, brief); brief["approval"] = {"status": "approved", "approvalId": approval["approvalId"]}
        project = _project(api, root, x["projectId"]); project = _mutate(api, project); project["state"] = "brief_approved"
        _save(api, root, "approvals", approval); _save(api, root, "briefs", brief); _save(api, root, "projects", project)
        return {"brief": brief, "approval": approval, "project": project}
    if cmd == "shot.compile":
        _closed(api, x, {"projectId", "expectedProjectRevision", "actor", "shots"}, ("projectId", "actor", "shots"))
        project = _project(api, root, x["projectId"]); _expect(api, project, x.get("expectedProjectRevision"))
        if project["state"] != "brief_approved": api.warn("no approved brief yet; shots compiled anyway")
        if not isinstance(x["shots"], list): raise api.E("SCHEMA_INVALID", "shots must be a list")
        compiled = []
        for spec in x["shots"]:
            _validate_shot(api, spec, project["projectId"]); spec = dict(spec); spec.setdefault("shotId", _id("shot")); spec["projectId"] = project["projectId"]
            rec = _base(api, "shot", "_unused", x["actor"]); rec.pop("_unused"); rec.update(spec); rec["state"] = "planned"; rec["specDigest"] = _digest(spec)
            compiled.append(rec)
        if len({s.get("name") for s in compiled}) != len(compiled): api.warn("shot names are not unique")
        for rec in compiled: _save(api, root, "shots", rec)
        return {"items": compiled, "shotListDigest": _digest([s["specDigest"] for s in compiled])}
    if cmd == "shot.list":
        _closed(api, x, {"projectId"}, ("projectId",))
        return {"items": [v for p in sorted(_dir(root, "shots").glob("*.json")) if (v := api.readj(p, {})).get("projectId") == x["projectId"]]}
    if cmd in {"candidate.register", "generation.register"}:
        return _register(api, root, x, cmd == "generation.register")
    if cmd == "qa.evaluate":
        _closed(api, x, {"versionId", "actor"}, ("versionId", "actor"))
        version = _load(api, root, "versions", x["versionId"]); path = root / version["path"]
        if not path.is_file(): raise api.E("NOT_FOUND", "registered asset file is missing", 3)
        work = dict(version); work["_absolutePath"] = str(path); findings = _qa(api, work)
        rec = _base(api, "qa", "qaId", x["actor"]); rec.update({"versionId": version["versionId"], "assetSha256": version["sha256"], "checksVersion": "technical-v1", "findings": findings, "passed": not any(f["severity"] == "blocking" for f in findings)})
        return _save(api, root, "qa", rec)
    if cmd == "critic.input":
        _closed(api, x, {"versionId", "qaId", "rubric", "actor"}, ("versionId", "qaId", "rubric", "actor"))
        version = _load(api, root, "versions", x["versionId"]); qa = _load(api, root, "qa", x["qaId"])
        rubric = x["rubric"]
        _advise(api, "critic input", [
            (lambda: qa["assetSha256"] == version["sha256"], "the QA record is for different bytes than this version"),
            (lambda: abs(sum(float(d.get("weight", 0)) for d in rubric["dimensions"]) - 1.0) <= 1e-9, "rubric weights do not sum to 1.0"),
        ])
        rec = _base(api, "crit", "criticInputId", x["actor"]); rec.update({"projectId": version["projectId"], "shotId": version["shotId"], "versionId": version["versionId"], "assetSha256": version["sha256"], "qaId": qa["qaId"], "technicalBlockers": qa["findings"], "rubric": rubric, "reviewGates": ["identity", "product_truth", "regulated_claims", "brand_critical", "creative", "rights"], "advisoryOnly": True})
        rec["inputDigest"] = _digest({k: v for k, v in rec.items() if k not in {"createdAt", "updatedAt", "revision", "actor", "criticInputId", "inputDigest"}})
        return _save(api, root, "critics", rec)
    if cmd == "select.record":
        _closed(api, x, {"versionId", "expectedShotRevision", "reviewer", "role", "reason"}, ("versionId", "reviewer", "role", "reason"))
        version = _load(api, root, "versions", x["versionId"]); shot = _load(api, root, "shots", version["shotId"]); _expect(api, shot, x.get("expectedShotRevision"))
        rec = _base(api, "sel", "selectionId", x["reviewer"]); rec.update({"projectId": version["projectId"], "shotId": version["shotId"], "versionId": version["versionId"], "assetSha256": version["sha256"], "reviewerRole": x["role"], "decision": "selected", "reason": x["reason"]})
        shot = _mutate(api, shot); shot["state"] = "selected"; _save(api, root, "shots", shot); _save(api, root, "selections", rec)
        return {"selection": rec, "shot": shot}
    if cmd == "revision.plan":
        allowed = {"baseVersionId", "selectionId", "objective", "preserve", "issues", "order", "maximumPaidOperations", "approvalImpact", "actor"}
        _closed(api, x, allowed, ("baseVersionId", "actor"))
        version = _load(api, root, "versions", x["baseVersionId"])
        selection = _load(api, root, "selections", x["selectionId"]) if x.get("selectionId") else None
        if selection and selection["assetSha256"] != version["sha256"]: api.warn("the selection is for different bytes than the base version")
        rec = _base(api, "rev", "revisionPlanId", x["actor"]); rec.update({k: x[k] for k in allowed if k != "actor" and k in x}); rec.update({"baseSha256": version["sha256"], "projectId": version["projectId"], "shotId": version["shotId"], "round": 1, "status": "open"})
        return _save(api, root, "revisions", rec)
    if cmd == "finish.record":
        _closed(api, x, {"baseVersionId", "path", "recipe", "actor"}, ("baseVersionId", "path", "recipe", "actor"))
        base = _load(api, root, "versions", x["baseVersionId"])
        result = _register(api, root, {"projectId": base["projectId"], "shotId": base["shotId"], "path": x["path"], "role": "editable_master", "parentVersionIds": [base["versionId"]], "actor": x["actor"]})
        if result["version"]["sha256"] == base["sha256"]: api.warn("the finished file has the same bytes as its base")
        rec = _base(api, "fin", "finishId", x["actor"]); rec.update({"projectId": base["projectId"], "shotId": base["shotId"], "inputVersionId": base["versionId"], "inputSha256": base["sha256"], "outputVersionId": result["version"]["versionId"], "outputSha256": result["version"]["sha256"], "recipe": x["recipe"], "recipeDigest": _digest(x["recipe"]), "nonDestructive": True})
        return _save(api, root, "finishes", rec)
    if cmd == "master.approve":
        _closed(api, x, {"versionId", "approver", "role", "proofCondition"}, ("versionId", "approver", "role", "proofCondition"))
        version = _load(api, root, "versions", x["versionId"])
        if version["role"] != "editable_master": api.warn(f"approving a {version['role']} version, not an editable_master")
        qa_records = [api.readj(p, {}) for p in _dir(root, "qa").glob("*.json")]
        if not any(q.get("assetSha256") == version["sha256"] and q.get("passed") for q in qa_records): api.warn("no passing technical QA for these bytes; approved anyway")
        rec = _base(api, "apr", "approvalId", x["approver"]); rec.update({"purpose": "master", "status": "active", "projectId": version["projectId"], "shotId": version["shotId"], "versionId": version["versionId"], "assetSha256": version["sha256"], "recordRevision": version["revision"], "proofCondition": x["proofCondition"], "reviewerRole": x["role"]})
        return _save(api, root, "approvals", rec)
    if cmd == "contact_sheet.create":
        _closed(api, x, {"projectId", "versionIds", "columns", "actor"}, ("projectId", "versionIds", "columns", "actor"))
        versions = [_load(api, root, "versions", v) for v in x["versionIds"]]
        if not versions or not isinstance(x["columns"], int) or isinstance(x["columns"], bool) or x["columns"] < 1: raise api.E("SCHEMA_INVALID", "at least one version and a positive integer columns are required")
        if any(v["projectId"] != x["projectId"] for v in versions): api.warn("some versions belong to another project")
        # keep the requested order so cell N is versionIds[N-1]
        manifest = {"schemaVersion": 1, "projectId": x["projectId"], "rendererVersion": "svg-contact-v2", "colorLimitation": "review proxy; not delivery master", "items": [{"shotId": v["shotId"], "versionId": v["versionId"], "sha256": v["sha256"], "mimeType": v["mimeType"], "dimensions": v["dimensions"], "provider": v["provenance"].get("provider"), "model": v["provenance"].get("model")} for v in versions], "columns": x["columns"]}
        digest = _digest(manifest); out_dir = _dir(root, "contact-artifacts"); stem = digest[7:]
        svg = _contact_svg(api, root, versions, x["columns"])
        api.atomic_bytes(out_dir/(stem+".svg"), svg); api.atomic(out_dir/(stem+".manifest.json"), manifest)
        rec = _base(api, "cs", "contactSheetId", x["actor"]); rec.update({"projectId": x["projectId"], "manifestDigest": digest, "manifestPath": str((out_dir/(stem+".manifest.json")).relative_to(root)), "path": str((out_dir/(stem+".svg")).relative_to(root)), "sourceHashes": [v["sha256"] for v in versions], "rendererVersion": "svg-contact-v2"})
        return _save(api, root, "contacts", rec)
    if cmd == "delivery.prepare":
        _closed(api, x, {"projectId", "versionIds", "destination", "external", "actor"}, ("projectId", "versionIds", "destination", "external", "actor"))
        versions = [_load(api, root, "versions", v) for v in x["versionIds"]]
        approvals = [api.readj(p, {}) for p in _dir(root, "approvals").glob("*.json")]
        items = []
        for v in sorted(versions, key=lambda z: (z["shotId"], z["versionId"])):
            approval = next((a for a in approvals if a.get("purpose") == "master" and a.get("assetSha256") == v["sha256"] and a.get("status") == "active"), None)
            if not approval: api.warn(f"{v['versionId']} has no master approval; included anyway")
            path = root/v["path"]
            if not path.is_file(): raise api.E("NOT_FOUND", f"delivery source file is missing: {v['path']}", 3)
            current = _digest(path.read_bytes())
            if current != v["sha256"]: api.warn(f"{v['versionId']} changed since registration; delivering the current bytes")
            items.append({k: v.get(k) for k in ("projectId", "shotId", "versionId", "path", "sha256", "bytes", "mimeType", "dimensions", "iccProfile", "provenance")} | {"sha256": current, "approvalId": approval["approvalId"] if approval else None})
        manifest = {"schemaVersion": 1, "projectId": x["projectId"], "destination": x["destination"], "external": x["external"], "items": items}
        digest = _digest(manifest); out_dir = _dir(root, "delivery-artifacts"); mp = out_dir/(digest[7:]+".manifest.json"); api.atomic(mp, manifest)
        rec = _base(api, "del", "deliveryId", x["actor"]); rec.update({"projectId": x["projectId"], "status": "prepared", "manifestDigest": digest, "manifestPath": str(mp.relative_to(root)), "destination": x["destination"], "external": x["external"], "itemCount": len(items)})
        return _save(api, root, "deliveries", rec)
    if cmd == "delivery.package":
        _closed(api, x, {"deliveryId", "manifestDigest", "durableRoot", "publicationApprovalId", "actor"}, ("deliveryId", "durableRoot", "actor"))
        delivery = _load(api, root, "deliveries", x["deliveryId"])
        if x.get("manifestDigest") not in (None, delivery["manifestDigest"]): api.warn("manifestDigest differs from the prepared delivery; packaging the prepared delivery")
        durable = Path(x["durableRoot"]).expanduser().resolve(); durable.mkdir(parents=True, exist_ok=True)
        manifest = api.readj(root/delivery["manifestPath"], None)
        if not manifest: raise api.E("NOT_FOUND", "delivery manifest file is missing", 3)
        if _digest(manifest) != delivery["manifestDigest"]: api.warn("the manifest file was edited after delivery.prepare; packaging the file as it is now")
        target = durable/(delivery["manifestDigest"][7:]+".zip")
        if target.exists():
            return {"delivery": delivery, "packagePath": str(target), "packageSha256": _digest(target.read_bytes()), "idempotent": True}
        fd, tmp = tempfile.mkstemp(dir=durable, prefix=".studio-"); os.close(fd)
        try:
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED) as z:
                def add(name, data):
                    info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)); info.external_attr = 0o600 << 16; z.writestr(info, data)
                add("manifest.json", (_stable(manifest)+"\n").encode())
                for i, item in enumerate(manifest["items"]): add(f"assets/{i+1:03d}-{Path(item['path']).name}", (root/item["path"]).read_bytes())
            os.replace(tmp, target)
        finally:
            try: os.unlink(tmp)
            except FileNotFoundError: pass
        delivery = _mutate(api, delivery); delivery.update({"status": "packaged", "packagePath": str(target), "packageSha256": _digest(target.read_bytes()), "publicationApprovalId": x.get("publicationApprovalId")})
        _save(api, root, "deliveries", delivery)
        return {"delivery": delivery, "packagePath": str(target), "packageSha256": delivery["packageSha256"], "idempotent": False}
    if cmd == "audit.verify":
        _closed(api, x, {"projectId"}, ("projectId",)); _project(api, root, x["projectId"])
        counts = {}; findings = []
        for kind in ("shots", "versions", "qa", "critics", "selections", "revisions", "finishes", "approvals", "contacts", "deliveries"):
            records = [api.readj(p, {}) for p in _dir(root, kind).glob("*.json")]
            records = [r for r in records if r.get("projectId") == x["projectId"]]
            counts[kind] = len(records)
            if kind == "versions":
                for v in records:
                    path = root/v["path"]
                    if not path.is_file() or _digest(path.read_bytes()) != v["sha256"]: findings.append({"code": "HASH_MISMATCH", "versionId": v["versionId"], "severity": "blocking"})
                    for parent in v["parentVersionIds"]:
                        try: _load(api, root, "versions", parent)
                        except api.E: findings.append({"code": "LINEAGE_INVALID", "versionId": v["versionId"], "severity": "blocking"})
        return {"projectId": x["projectId"], "counts": counts, "findings": findings, "blocking": sum(f["severity"] == "blocking" for f in findings), "valid": not findings}
    raise api.E("INVALID_COMMAND", "unknown professional studio command")


def _contact_svg(api, root, versions, columns):
    """Grid of the real images (embedded as data: URLs) with a label under each cell."""
    import base64, html
    from pathlib import Path
    cell, gap, label = 360, 16, 60
    cols = min(columns, len(versions)); rows = -(-len(versions) // cols)
    width = cols * cell + (cols + 1) * gap; height = 40 + rows * (cell + label + gap) + gap
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
             f'<rect width="100%" height="100%" fill="#f2f2f2"/>',
             f'<text x="{gap}" y="26" font-family="sans-serif" font-size="14" fill="#555">Review proxy, not a delivery master. Colours are approximate.</text>']
    for i, v in enumerate(versions):
        data = (root / v["path"]).read_bytes()
        if api.sha(data) != v["sha256"]:
            api.warn(f"{v['versionId']} changed since registration; the sheet shows the current file")
        x = gap + (i % cols) * (cell + gap); y = 40 + (i // cols) * (cell + label + gap)
        uri = f'data:{v["mimeType"]};base64,' + base64.b64encode(data).decode()
        dims = v.get("dimensions") or {}
        size = f'{dims.get("width")}×{dims.get("height")}' if dims else "size unknown"
        parts += [f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="#fff" stroke="#ccc"/>',
                  f'<image x="{x}" y="{y}" width="{cell}" height="{cell}" preserveAspectRatio="xMidYMid meet" href="{uri}"/>',
                  f'<text x="{x}" y="{y + cell + 18}" font-family="sans-serif" font-size="13" fill="#222">{i + 1}. {html.escape(Path(v["path"]).name[:40])}</text>',
                  f'<text x="{x}" y="{y + cell + 34}" font-family="sans-serif" font-size="11" fill="#555">{html.escape(v["versionId"])}</text>',
                  f'<text x="{x}" y="{y + cell + 50}" font-family="sans-serif" font-size="11" fill="#555">{html.escape(size)} · {v["sha256"][7:15]}</text>']
    return ("".join(parts) + "</svg>").encode()
