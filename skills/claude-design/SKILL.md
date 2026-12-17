---
name: "claude-design"
description: "Use when the user wants a deck, wireframe, or design created, edited, or quality-checked in Claude Design (claude.ai/design) and handed over as a project link or exported to PPTX/PDF. For HTML decks outside Claude Design use frontend-slides."
---

# Claude Design

Work in the logged-in `https://claude.ai/design` UI through Browser. The paired `claude-design` Harness (v0.4.7) supplies deterministic planning, browser/auth readiness contracts, an optional advisory layout check, the link handoff card and, only when a file is explicitly requested, export evidence. Its checks report findings as `warnings` and never refuse. MCP is optional acceleration: use it when a real read-only tool call returns data. Compose with the Compute tool only when the workflow leaves the browser DOM for a native OS dialog or needs native-app visual inspection; never use the Compute tool instead of Browser for ordinary Claude Design DOM work.

The human does only sign-in, MFA, or provider consent when browser authentication is absent. No MCP registration, Claude Code OAuth, setup tokens, or CLI work. Command mapping, preflight, browser input, stale-route recovery, retries, sync, MCP notes and limits: [operations.md](references/operations.md).

## The deliverable is the link, not the file

A finished deck is delivered as a **verified Claude Design link** (project URL + exact `.dc.html` file URL) with a short handoff card that tells the recipient how to export PPTX/PDF/HTML themselves. Exporting from their own account takes seconds and always reflects the latest version; agent-driven native export takes minutes of Browser/Compute automation, cannot be delivered through room artifacts (which carry only markdown/html text), and is the largest source of delay and failed delivery. Run [native-export.md](references/native-export.md) only when the user explicitly asks for a file, and even then send the link card first.

## Steps

1. **Ground.** Before creating or editing, pin the source of truth: target version, canonical commit or document revision, required facts, output names, slide count, and prohibited stale markers. If the source changes mid-design, stop and re-ground before exporting or handing over. A generation message is not proof the deck is current.
2. **Preflight once per session** (`system.version`, `onboarding.*`, `auth.*`), then confirm from a fresh snapshot that the Design UI, the exact project/file URL and the canvas are actually served. Never create duplicate projects; on a stale or 404 route follow the bounded recovery in operations.md.
3. **Brief before prompting.** Write the brief with [quality-gates.md](references/quality-gates.md): one message per slide, a takeaway title, one layout family, a diagram grammar, text budgets and a type scale. Korean decks use the Korean brief example there. A vague prompt produces misaligned, overflowing decks.
4. **Enter the prompt** with `browser.input.plan` → insert → submit. `browser.input.verify` is optional; if it warns of a mismatch, re-insert once when the difference matters.
5. **Edit.** Chat for broad generation, comments for contextual collaboration, direct edit for exact layout or text. Confirm readback per batch of related mutations. Share, publish and role changes run directly with `*.apply`; `*.preview` is optional.
6. **Check (optional, once).** Capture geometry offline from the `.dc.html` with `scripts/capture_layout.py` or live with the Browser `evaluate` snippet, then run `projects.qa.layout --layout-json <file> --expected-pages N`. It always returns; findings are advice.
7. **Fix obvious real problems once.** If the check or a glance at the canvas shows a real defect (overflowing or overlapping text, off-canvas elements, wrong slide count), paste the returned `revision_prompt` (it names slide, element tag and text) into `projects.iterate` on the **same** project once, then deliver. Never "fix" a defect by exporting a different rendering.
8. **Hand over the link.** Run `projects.link.verify` (project ID, project URL, exact file URL, exact UI filename, expected pages, and when known the observed slide count, `--canvas-served`, pinned source version, `--language ko|en`). It always returns a `handoff_card` and lists any mismatch in `warnings`. Send the card in the room message (or as a markdown artifact through `artifact-design`). If the recipient cannot open it, run `projects.share.apply` once with organization scope; never export files as a workaround for access. Details: [link-handoff.md](references/link-handoff.md).
9. **Report** slides, check summary if one was run, grounded source version, and anything left open.

## File mode (only when explicitly requested)

When the user asks for PPTX/PDF/HTML files, first send the link card, then follow [native-export.md](references/native-export.md): independent bounded export per format, `projects.export.plan` for the native PDF workflow, the Compute tool only for the native GTK Save File dialog, `projects.export.verify` to record MIME/bytes/SHA-256/page count, and honest `fallback-rendering` provenance when native export genuinely fails. State plainly where the file is and that room artifacts cannot carry it.

## Completion

Completion is the link card from `projects.link.verify` delivered to the requested channel. Project creation, a generation message, a canvas screenshot, or an export click alone is not completion. Add a limits statement from operations.md.
