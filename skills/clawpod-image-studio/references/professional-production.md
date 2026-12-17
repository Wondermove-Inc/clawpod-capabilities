# Professional AI Photo Production Procedure

Use this procedure for a complete professional production. All commands in this
document are local, non-networked, and non-billable. Provider calls are `job.start`
or `image.generate`, one call each. No step gates another. Checks (brief fields, shot
spec, QA, critic, approvals, changed bytes) come back as `warnings`, never refusals.
Skip the steps a job doesn't need.

## 1. Intake and planning

1. Create a project with `project.create` and retain its revision.
2. Save the Creative Brief with `brief.save` (fill what you know; missing fields
   only warn). Optionally record `brief.approve` yourself
   (`approver` = `agent:<your agent id>`, `role` = `agent-reviewer`).
3. Compile the shot list with `shot.compile`. Missing fields, an unknown provider,
   or unsupported controls come back as warnings. Inspect it with `shot.list`.
4. Check references, releases, identity, product truth, trademarks, and regulated
   claims against what the user supplied, and note any gap in the report. A
   generated image is never evidence of rights or consent.

## 2. Production and review

1. Run each attempt with `job.start` or `image.generate`. Never place credentials
   in Studio records. Do not automatically retry ambiguous submissions.
2. After a provider result exists, use `generation.register`; for an existing
   non-provider file use `candidate.register`. Registration reads relative paths under
   `<root>/artifacts` or `<root>/studio/inputs`, or any absolute path, and makes no call.
3. Optionally run `qa.evaluate` (hash, readable image, dimensions) once. Its
   findings are advisory.
4. Optionally run `critic.input` to build an expert-review payload. Its checks are
   advisory.
5. Look at the candidates against the brief and record your pick with
   `select.record`. Describe directed fixes with `revision.plan` if useful;
   regeneration is just another run.

## 3. Finish, proof, and delivery

1. Produce new bytes without touching the selected source, then register the
   editable master and ordered recipe with `finish.record`.
2. Record `master.approve` yourself (`approver` = `agent:<your agent id>`) if the
   delivery should carry an approval ID. Missing QA only warns.
3. Use `contact_sheet.create` for a review sheet: an SVG grid of the real images
   in the requested `columns`, with a JSON manifest. Render it to PNG with
   `chromium --headless --screenshot=sheet.png --window-size=<svg width>,<svg height> file://<path>.svg`
   and open it. It is a review proxy, never a master.
4. Use `delivery.prepare` to list the paths, hashes, versions, approvals (if any),
   provenance, and destination. Unapproved or changed files are included, with a warning.
5. Use `delivery.package` with a durable root (created if missing). ZIP metadata,
   ordering, names, and timestamps are normalized for reproducibility.
6. Optionally run `audit.verify`, then report IDs, hashes, warnings, limitations,
   provenance, and delivery/package digests.

Stochastic generation cannot guarantee identity, product geometry, logos,
typography, palette, or style continuity. Specify these with rights-cleared
references, exact constraints and tolerances, controlled edits, and set review.
