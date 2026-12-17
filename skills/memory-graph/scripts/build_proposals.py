#!/usr/bin/env python3
"""Turn an agent-written relation list into a memory-graph-extractor-proposals/v1 bundle.

The agent decides WHAT the claims say (spec.json); this script only does the mechanical part:
exact character offsets, deterministic entity IDs, evidence hashes and proposal IDs.
semantic-validate-proposals remains the authority and quarantines anything that does not match.

usage: build_proposals.py PAGES.json SEAL.json SPEC.json > proposals.json
  PAGES.json  {"pages":[...]}  every semantic-extractor-input page, in cursor order
  SEAL.json   the semantic-seal-extraction result
  SPEC.json   [{"claim_id":..,"subject":[Type,text],"predicate":..,"cue":..,"object":[Type,text]},
               {"claim_id":..,"entity":[Type,text]}, ...]
"""
import hashlib, json, re, sys, unicodedata

EXTRACTOR = {"extractor_id": "agent-semantic-inference", "extractor_version": "1.0.0",
             "config_hash": "d255f41e9bf0d0b0e11916901d0116490c05c8ecc0815e0f99ab451dc8deb99b"}


def load(path):
    value = json.load(open(path, encoding="utf-8"))
    return value.get("data", value) if isinstance(value, dict) and "ok" in value else value


def sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def entity_id(entity_type, mention):
    # Same rule as the Harness: NFKC, casefold, ASCII slug, hash fallback for non-ASCII-only text.
    normalized = " ".join(unicodedata.normalize("NFKC", mention).strip().casefold().split())
    if not normalized or len(normalized) > 256:
        raise SystemExit(f"mention must be 1-256 characters after normalization: {mention[:40]!r}")
    decomposed = unicodedata.normalize("NFKD", normalized)
    slug = re.sub(r"[^a-z0-9]+", "-", decomposed.encode("ascii", "ignore").decode()).strip("-")[:64]
    digest = hashlib.sha256(normalized.encode()).hexdigest()[:20]
    if not slug:
        slug = "u-" + digest
    elif any(not c.isascii() and c.isalnum() for c in decomposed):
        slug = slug[:43] + "-u-" + digest
    return entity_type.casefold() + ":" + slug


def main(pages_path, seal_path, spec_path):
    pages = load(pages_path)["pages"]
    rows = {row["claim_id"]: row for page in pages for row in page["claims"]}
    namespace = pages[0]["namespace"]
    proposals = {}

    def add(row, kind, payload, mentions, basis):
        evidence = {"mentions": mentions, "evidence_hash": sha({"claim_content_hash": row["claim_content_hash"], "mentions": mentions})}
        raw = {"kind": kind, "claim_id": row["claim_id"], "source": {k: row[k] for k in ("path", "line_start", "line_end", "source_content_hash", "claim_content_hash")},
               "payload": payload, "basis": basis, "evidence": evidence}
        pid = "proposal:" + sha({"namespace": namespace, "proposal": raw, "extractor": EXTRACTOR})[:40]
        proposals[pid] = {"proposal_id": pid, **raw}

    def span(text, needle, start=0, role="entity"):
        at = text.find(needle, start)
        if at < 0:
            raise SystemExit(f"'{needle}' not found in claim text after offset {start}: {text}")
        return {"role": role, "start": at, "end": at + len(needle), "text": needle}

    def entity(row, typ, text):
        add(row, "entity", {"entity_id": entity_id(typ, text), "type": typ, "temporal": None}, [span(row["claim_text"], text)], "agent: grounded mention")

    for item in load(spec_path):
        row = rows.get(item["claim_id"])
        if not row or not row.get("proposal_eligible"):
            raise SystemExit(f"{item['claim_id']}: unknown or not proposal_eligible")
        text = row["claim_text"]
        if "entity" in item:
            entity(row, *item["entity"])
            continue
        (st, sv), (ot, ov), cue = item["subject"], item["object"], item["cue"]
        s = span(text, sv, role="subject")
        try:  # subject → predicate → object
            p = span(text, cue, s["end"], "predicate"); o = span(text, ov, p["end"], "object")
        except SystemExit:  # Korean verb-final: subject → object → predicate
            o = span(text, ov, s["end"], "object"); p = span(text, cue, o["end"], "predicate")
        entity(row, st, sv); entity(row, ot, ov)
        payload = {"subject": {"entity_id": entity_id(st, sv), "type": st}, "predicate": item["predicate"],
                   "object": {"entity_id": entity_id(ot, ov), "type": ot}, "valid_time": None}
        add(row, "assertion", payload, [s, p, o], f"agent: '{cue}' states {item['predicate']}")

    json.dump({"schema_version": "memory-graph-extractor-proposals/v1", "namespace": namespace,
               "source_snapshot_hash": pages[0]["source_snapshot_hash"], "source_digest": pages[0]["source_digest"],
               "extraction_batch": load(seal_path), "extractor": EXTRACTOR,
               "proposals": [proposals[k] for k in sorted(proposals)]}, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
