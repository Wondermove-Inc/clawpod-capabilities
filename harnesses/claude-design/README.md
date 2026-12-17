# Claude Design Harness

Deterministic browser-first planning for Claude Design onboarding, auth/browser readiness, exact short/long prompt input, projects, sharing, an advisory layout check, link-first handoff, opt-in native exports, design systems, templates, code sync, destinations, and administration. Version 0.4.7 removes every local block: checks and verifications return their findings as `warnings` and never refuse, `*.apply` and deletes run in one call without `--approve` or a preview digest, and the taste-only layout rules (density, shape count, title drift, font-size count) are gone; 0.4.6 normalises scaled canvases; 0.4.5 added `projects.qa.layout` and `projects.link.verify` (66 commands).

Provider execution defaults to the logged-in `https://claude.ai/design` UI through the desktop/browser capability. The Harness plans actions, emits browser handoffs (`BROWSER_HANDOFF`: the agent performs the step in the browser) and reconciliation sources, and reports evidence about exported artifacts. It never fakes provider success or inspects browser credentials.

## Deliverable: link first, files on request

`projects.link.verify` compares the project/file route (https://claude.ai/design URLs that reference the same project ID, a URL-decoded `file` parameter equal to the active `.dc.html` filename, observed slide count against the expected count, canvas served), reports any difference as a warning, and always renders a Korean or English `handoff_card` with the project link, file link, slide count, grounded source version, and the three self-service export routes. Completion is the recipient opening the link. Native PPTX/PDF export (`projects.export.plan/diagnose/verify`) remains available for explicit file requests only; room artifacts cannot carry binaries.

## Layout check (advisory)

`projects.qa.layout --layout-json <capture> --expected-pages N` evaluates per-slide element geometry captured from the canvas (bbox, font size, scroll/client sizes, parent, shape kind) and always exits 0 with its findings; `pass` is false when a critical finding exists, but nothing is blocked. Critical: `TEXT_OVERFLOW`, `TEXT_OUTSIDE_SHAPE`, `OVERLAP`, `OFF_CANVAS`, `PAGE_COUNT_MISMATCH`. Warning: `MISALIGNED_EDGE` (almost-aligned siblings), `UNEVEN_SPACING`, `FONT_TOO_SMALL`, `EMPTY_SLIDE`. Thresholds: `--min-font-px 14 --tolerance-px 4 --overlap-ratio 0.15`. Alignment and spacing rules compare only peer elements (same kind/tag/class, similar font size) outside diagrams and accept centered pairs; overflow is a defect only when the element clips; overlaps ignore DOM ancestors and inline children. `scripts/capture_layout.py` produces the layout JSON offline from a `.dc.html` export through headless Chromium (local binary or `--docker-image`). The response includes `revision_prompt`, one instruction naming every defect per slide, which can be pasted into `projects.iterate` once to fix obvious real problems.

## Start

Run `onboarding.plan`, `onboarding.preflight`, `onboarding.status`, `auth.contract`, and `auth.status`, then verify the authenticated Design UI with desktop/browser. Reuse an existing session. The user handles only missing sign-in, MFA, or provider consent. MCP endpoint registration, Claude Code OAuth, setup tokens, and user-run CLI commands are not onboarding requirements.

## Optional MCP

`mcp.inspect` is bounded diagnostics. MCP is usable only after a real read-only Claude Design tool smoke returns authorized data. Transport `Connected` does not prove authorization. Claude Code 2.1.229 has a verified interoperability defect where its OAuth `redirect_uri` is rejected by the provider. This defect does not degrade browser readiness and must not trigger repeated OAuth attempts.

## Effects and verification

`*.apply` and deletes run in one call; `*.preview` is optional and, when its `--effect-digest` is passed to apply and differs, apply only warns. `--approve` is accepted and ignored. Browser actions are reconciled against provider state. `projects.export.plan` returns the Share → PDF → Print or Save as PDF workflow and warns on a URL/UI filename mismatch, a slide-count mismatch, or a one-page iframe print. After tool failures, return to the same file, inspect state, run `projects.export.diagnose`, and resume from the last verified step. `projects.export.verify` records MIME, bytes, SHA-256, page count and optional provenance/QA coverage, warning on any mismatch. HTML is active content.

For prompt entry, use `browser.input.plan` with a fresh element ref and its observed tag/role/contenteditable state. Standard fields use `fill`; contenteditables use `type` through 600 characters and a single safe text-node `evaluate` insertion above that threshold. `browser.input.verify` compares the readback and warns on a mismatch. `browser.input.diagnose` distinguishes stale refs and action timeouts without treating a timeout as permission to restart the Gateway.

See `command_contracts.json`, the Skill operations reference, and `TEST.md`.

## File-route recovery

`projects.reenter.plan`, `projects.reenter.verify`, and `projects.file_route.diagnose` are pure JSON planning/evidence commands. They do not click Browser or execute provider work. `provider_failure` is reported after two fresh-list attempts against the exact same generated-result thumbnail fail with 404s; there is no local attempt cap; Browser/CDP failure remains distinct.
