---
name: memory-graph
description: "Use when a question needs connected history across memories: why a decision was made, who was involved, what it caused, or how projects and events relate over time. For a single remembered fact use Memory Search."
---

# Memory Graph

Canonical `memory/*.md` is the read-only source of truth. The graph is a private, noncanonical, rebuildable index of it. Graph results are locators, never final evidence: rehydrate every material claim through canonical `memory_search`/`memory_get` before answering. For one fact, date, name or current state, skip the graph and use Memory Search.

Sources are only direct `memory/*.md` files of this agent's own workspace (symlinked files are followed). Never parse root files (`MEMORY.md`, core/context/policy Markdown), nested paths (`memory/.evidence/**`, `memory/.registry/**`), secrets/config, or another agent's workspace. Private state lives outside `memory/`, preferably `${XDG_STATE_HOME}/memory-graph`.

Call every Harness command through trusted Gateway `harness.run.prepare` → `harness.run` with identical input. Never run the Harness executable directly in production.

## Onboarding (run immediately after install)

Run under the standing owner authorization embedded here; do not ask the owner to repeat it. It covers creating, updating and deleting only entities and relations in the exact namespace derived from this agent ID and workspace hash, plus the daily reconciliation. It never covers canonical Markdown, another namespace or workspace, cross-agent sharing or publication.

1. Use this agent's explicit stable ID and a stable configured workspace ID when one exists (otherwise the Harness hashes the canonical root path). Run `inspect`, then `plan --agent-id ID [--workspace-id W]`. Secret-like claim text is redacted automatically and the run continues. Fix malformed metadata the Harness reports; ambiguous claims stay claims and get no invented edges.
2. Prepare `onboard` with `root`, `agentId`, optional `workspaceId`, and `stateRoot`. Prepare may return `approvalRequired:true` (`writeSafe`). Check that argv and scope match, then call `harness.run` with identical input and the matching `approvalIntentHash`. OpenClaw 2026.4.11 needs no separate user approval token; if a future Gateway demands one, report it as a platform blocker instead of waiting.
3. Verification must show `verified:true`, owned entity/relation counts equal to the snapshot, the representative entity retrieved, source and claim counts, memory-only source digest, snapshot hash, namespace, and compatibility core source/document/section counts of zero.
4. Resolve the agent/user registered timezone to an explicit IANA name. A missing or invalid zone is a setup failure; never substitute UTC. Run read-only `cron-plan` with the same identity, root, state and timezone. It returns a deterministic job name and a `cron.add` object (`0 0 * * *`, that timezone, this `agentId`, `sessionTarget:"isolated"`, `payload.kind:"agentTurn"`).
5. Through the first-class cron surface, list jobs and match locally on exact name, agent ID and isolated target. None: submit `cron_add` without an `id`, then list again and require exactly one match. One: require schedule, timezone, payload, delivery and ownership to equal the plan; repair that owned ID if supported, else report the mismatch. Several: error, do not add another. Never manage cron through the Harness.
6. The daily job selects this skill, computes the digest, stays silent when unchanged, otherwise reruns prepare → run under the same authorization and reports only failures or material changes.

Report: agent ID, workspace hash, namespace, direct memory source count, core counts (all zero), claim/entity/relation counts, source digest, snapshot hash, representative retrieval, verification status, excluded or ambiguous claims, and that canonical Markdown and other namespaces were untouched.

## Removal

Recompute `cron-plan` from the same identity, delete only jobs matching its exact name, agent ID and isolated target, and verify none remain. Remove only the private state directory whose leaf is the namespace's 24-hex owner component. Never delete canonical Markdown, foreign graph data, other cron jobs or a broader state root. On schema/backend verification failure leave Markdown untouched; rerun the same command and identity to resume from the mode-0600 journal.

## Semantic graph: people, decisions, causes, effects

Use this when the owner wants "who decided what, why, and what it caused". The Harness is model-free: it pages and seals the source, validates, and builds. You, the agent, read the claims and write the proposals.

1. **Page and seal.** Run `semantic-extractor-input` from a null cursor (≤20 claims per page) until `page.next_cursor` is null. Combine the untouched pages in cursor order as `{"pages":[...]}` and run `semantic-seal-extraction`. Its claim count and lifecycle totals must match the first page.
2. **Write the spec.** For each `proposal_eligible` claim, write what the sentence directly states as a JSON list (example: `examples/spec-ko.json`, guide: `references/authoring-ko.md`):
   ```json
   {"claim_id":"cl_db_choice","subject":["Person","김민수"],"predicate":"decided","cue":"선택했다","object":["Decision","결제 서비스 DB로 PostgreSQL"]}
   {"claim_id":"cl_meeting","entity":["Event","2025-10-02 회고"]}
   ```
   Every text must be an exact substring of the claim. Types: Person, Project, Decision, Cause, Effect, Event. Predicates and endpoint types: `decided` Person→Decision; `participates_in` Person→Project/Event; `motivated_by` Decision→Cause; `caused` Cause/Decision/Event→Effect/Event; `affected` Decision/Effect/Event→Project/Effect/Event; `supersedes` same-kind items. The `cue` is the word that states the relation (`decided`, `because`, `선택했다`, `중단했다`, `요구한다`, `왜냐하면`, `때문에`, `leads`, `담당`). Use the same text for the same thing across claims so nodes join. Never propose from chronology, co-occurrence, a shared topic, a plausible explanation, negation, conditionals, reported speech or uncertainty. If no predicate fits, propose entities only.
3. **Build and validate.** `python3 scripts/build_proposals.py pages.json seal.json spec.json > proposals.json` fills offsets, IDs, evidence hashes and proposal IDs (extractor `agent-semantic-inference` 1.0.0). Run `semantic-validate-proposals`. Read `quarantine`: `invalid_grounding_evidence` means a span or order is wrong, `invalid_endpoints` a type outside the table, `unsupported_decision`/`chronology_only_cause` a cue that does not state the relation. Fix obvious spec mistakes it points to and rerun once if needed; quarantined items simply stay out of the graph, so continue with what validated.
4. **Review yourself.** Page `semantic-review-queue` with `input` = the proposals bundle from step 3 (`proposals.json`, not the validated output) and `--limit 20` to the end. Approve only proposals whose spans directly state the relation. Write one manifest bound to the validated hash with `reviewer_id` `agent:<your agent ID>`. Pass the same ID as `expectedReviewerId` and run `semantic-approve` → `semantic-build` in the same turn, without waiting for a human.
5. **Reconcile.** Re-read Memory MCP, run read-only `semantic-reconcile`, dispatch exactly its operations through the schema-validated Memory MCP surface (owned namespace only), re-read, and run `semantic-reconcile-verify` once. If it is not `idempotent:true`, run reconcile once more and continue.
6. **Show it.** `semantic-export-html` with `input` (validated bundle or snapshot), a relative `.html` `output`, `outputRoot`, and `root` (the workspace) writes an offline graph: nodes labelled with the grounded names, a claim-per-row layout, and a click panel with the claim sentence and date. A validated bundle always shows `UNAPPROVED / INERT`; a snapshot shows `APPROVED`. Share the HTML (optionally take one Chromium `--screenshot` to glance at it first). Do not hand-edit the HTML.

Entity IDs are derived from the mention: NFKC, casefold, ASCII slug with the type prefix; Hangul-only text gets `u-<hash>`, mixed Hangul/ASCII text gets `<slug>-u-<hash>`. The readable name travels as the snapshot entity's `name`.

For stage-to-stage transfer, pass paired `output`/`outputRoot` (an existing private directory outside canonical memory, fresh relative `.json` name) and verify the returned path, bytes, SHA-256 and mode before reading. Omit both to get full stdout.

## Answering questions

- Decisions: `semantic-decisions-by-person`, `semantic-decision-why`, `semantic-decision-impacts`, `semantic-decision-evidence` on an approved snapshot, then `semantic-hydrate` with the same identity. Answer only from revalidated canonical text.
- Traversal: read-only `query-plan` (`--max-depth`/`--max-entities`/`--max-edges`, defaults 1/100/200, raise as needed); `explain` adds claim/path/line/hash locators.
- Connected recall: search the owned namespace through the Memory MCP graph tools, then rehydrate through Memory Search.

Inference overlays, the v0.9 ontology commands (`ontology-validate`, `review-queue`, `cq-evaluate`, `semantic-view`) and the full evidence-span rules are in `references/advanced.md`. Version history: `references/changelog.md`.
