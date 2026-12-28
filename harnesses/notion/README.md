# notion Harness

Stdlib-only typed wrapper for the official Notion REST API. `Notion-Version` is 2026-12-01 unless `apiVersion` names another.

## Any call: `api.request`

`method` and `path` (relative to `/v1`), with `query` and `body` as JSON strings: `{"method":"GET","path":"/views","query":"{\"database_id\":\"DATABASE_ID\"}","allPages":true}`. `allPages` follows the cursor of `GET` lists, `/search` and `.../query`. `preview` shows the request without sending it. Every command that takes `body` also takes `bodyPath`, the absolute path of a JSON file.

## Many steps in one call: `api.run`

`planPath` is an absolute path of a JSON file. The steps run in order:

```json
{"steps": [
  {"name": "logo", "upload": "/work/logo.png"},
  {"name": "db", "method": "POST", "path": "/databases", "body": {"parent": {"type": "page_id", "page_id": "PAGE_ID"},
    "title": [{"text": {"content": "Tasks"}}], "initial_data_source": {"properties": {"Name": {"title": {}}, "Status": {"status": {}}}}}},
  {"name": "board", "method": "POST", "path": "/views", "body": {"database_id": "${db.id}", "data_source_id": "${db.data_sources.0.id}", "name": "Board", "type": "board"}},
  {"name": "row", "method": "POST", "path": "/pages", "body": {"parent": {"data_source_id": "${db.data_sources.0.id}"},
    "icon": {"type": "file_upload", "file_upload": {"id": "${logo.id}"}}, "properties": {"Name": {"title": [{"text": {"content": "First task"}}]}}}}
]}
```

- A step has `name`, `method`, `path`, and optionally `query` and one of `body`, `bodyPath` (a JSON file) or `upload` (a file). Without `name` a step is called by its position, from `0`.
- `${name.some.path.0.id}` anywhere in `path`, `query` or the body (also from `bodyPath`, also in keys) is taken from the answer of an earlier step. A string that is only the placeholder keeps the type of the value. `$${...}` sends a literal `${...}`. Environment variables are not available. An unknown step name stops the run before anything is sent, an unknown path before its step is sent.
- `preview` lists the steps and checks files and placeholders without sending anything.
- Progress and the full answers are kept in `<planPath>.state.json`. The same call again goes on after the last finished step and makes nothing twice. It also stops with `complete: false` about 80 seconds into a call: repeat it until `complete` is `true`.
- When a finished step was edited, removed or renamed, the call stops and says so; delete the state file to make everything anew.
- When a write was sent and its answer never came, the step is `unknown` and is not sent again by itself. `data.next` says how to go on: remove its entry from the state file if nothing was made, or set `status` to `done` and `answer` to the object if it was.
- `upload` creates the file upload, sends it (above 20 MiB in parts of 10 MiB, then completes it) and answers with the `file_upload` object; attach it within an hour. An interrupted upload goes on after the last part sent.

## What API 2026-12-01 changes

- `data_source.query` asks for every property by itself: it reads the schema first and names them all. `filterProperties` (a JSON array of names or IDs) asks for fewer and is faster.
- `search.query` returns only the title of each page, because its results come from many data sources and Notion has no "all". Name what you need in `filterProperties` (names a page lacks are skipped), or read the page with `page.retrieve`.
- Markdown is Notion-flavored Markdown (`v2`). `replace_content_range` is gone; use `update_content`, and `position` with `after_content` or `before_content` instead of `after`.

A write is sent again only after 429 or 529, where Notion did nothing. `Retry-After` is honoured as long as it fits into the call (110 seconds); otherwise the error carries it in `retry.retry_after_seconds`.

## Setup

The current Gateway accepts structured values through scalar JSON-string fields. Full object/array contracts remain in `command_contracts.json`; `notion.py` parses and revalidates each JSON string. Regenerate both layers with `python3 scripts/update_notion_transport.py` from the repository root.

1. Run read-only `onboard.plan` without credentials.
2. Pick an `outputRoot` (created if missing; a shared root only warns; symlinks are followed) and a one-component `session`/`stateName`. State is atomic, mode 0600, revisioned, redacted, and resumable.
3. Run read-only `onboard.desktop.task`, resolve its approved placeholders, and pass it to the desktop layer. Verify between actions; stop only for login/MFA, CAPTCHA, UI drift, and `secret_capture_required`; the agent submits the final permission/root confirmation itself (`submit_permission`, no approval wait). The owner agent stores the token through protected secret handling; the harness never scrapes or persists it.
4. Inject `NOTION_TOKEN` only at runtime, run `auth.onboarding.verify` with typed roots, confirm workspace identity, and read each root.
5. Writes run in one call and are read back by exact retrieve (a failed or mismatched readback is a warning; the result stays ok); `--preview` is an optional dry run and `--confirm` is accepted but no longer needed. `allowedRoots` is advisory: an outside target adds a warning and is still sent. Payload, pagination, depth, and upload sizes are not capped locally; Notion's own limit errors pass through. A non-TLS `--base-url` only warns.

Fixtures under `tests/fixtures` are deterministic adapter contracts and do not contact Notion. See `../../docs/notion-contract.md` for coverage, recovery, revocation, and residual limits.

Per-run Gateway credential contract: select owner-authorized pointers and pass the identical `secretRefs` environment-name map to prepare and run. Expected environment: `NOTION_TOKEN`. The shared Harness stores no pointer/provider binding; without the credential a Notion call returns a clear credential error.
