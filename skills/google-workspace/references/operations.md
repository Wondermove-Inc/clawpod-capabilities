# Calls beyond the templates

The manifest is the source of truth for commands: `harness.detail` with the command name shows its fields. All practical Gmail v1, Calendar v3, Drive v3, Docs v1, Sheets v4 and Slides v1 operations exist.

- Command names are lowercase, camelCase parts in kebab-case: `docs.documents.batch-update`, `calendar.calendar-list.list`, `drive.files.empty-trash`.
- Identifiers use the harness's names (`messageId`, `threadId`, `eventId`, `fileId`, `documentId`); a lone `id` is mapped to the one required identifier, `userId` is optional.
- `pageSize` (1-500) at top level or the provider's own `maxResults`/`pageSize` in `params`; next pages with the returned `nextPageToken` as `pageToken`, unchanged query.
- `dryRun:true` is an optional look at a call; it changes nothing at Google.
- `ifMatch` with an ETag avoids overwriting someone else's change where Google supports it.

## Drive: find, organise, share

```text
drive.read  {"account":"a"}
drive.read  {"account":"a","params":"{\"mode\":\"get\",\"fileId\":\"<id>\"}"}
drive.folders.create  {"account":"a","body":"{\"name\":\"2027 상반기 제휴\",\"parents\":[\"<parent id>\"]}"}
drive.files.copy  {"account":"a","params":"{\"fileId\":\"<id>\"}","body":"{\"name\":\"주간 보고 1월 1주차\",\"parents\":[\"<folder id>\"]}"}
drive.files.move  {"account":"a","params":"{\"fileId\":\"<id>\",\"addParents\":\"<folder id>\",\"removeParents\":\"<old folder id>\"}"}
drive.files.trash  {"account":"a","params":"{\"fileId\":\"<id>\"}"}
drive.permissions.list  {"account":"a","params":"{\"fileId\":\"<id>\"}"}
drive.comments.create  {"account":"a","params":"{\"fileId\":\"<id>\"}","body":"{\"content\":\"2쪽 금액 확인 부탁드립니다\"}"}
```

New Docs, Sheets and Slides land in 내 드라이브; move them into the folder afterwards (their old parent is `root`). Roles: `reader`, `commenter`, `writer`. Search syntax in `q`: `name contains '견적'`, `fullText contains '이원화'`, `mimeType='application/vnd.google-apps.folder'`, `modifiedTime > '2026-12-01T00:00:00'`, `'<folder id>' in parents`, always with `trashed = false`.

## Office files and PDF

```text
drive.files.upload  {"account":"a","transferRoot":"/workspace/out","inputPath":"/workspace/out/계약서.docx","params":"{\"uploadType\":\"multipart\"}","body":"{\"name\":\"계약서\",\"mimeType\":\"application/vnd.google-apps.document\",\"parents\":[\"<folder id>\"]}"}
drive.files.upload  {"account":"a","transferRoot":"/workspace/out","inputPath":"/workspace/out/report.pdf","params":"{\"uploadType\":\"multipart\"}","body":"{\"name\":\"보고서.pdf\"}"}
drive.files.export  {"account":"a","params":"{\"fileId\":\"<id>\",\"mimeType\":\"application/vnd.openxmlformats-officedocument.wordprocessingml.document\"}","transferRoot":"/workspace/out","outputPath":"/workspace/out/계약서.docx"}
drive.files.download  {"account":"a","params":"{\"fileId\":\"<id>\"}","transferRoot":"/workspace/out","outputPath":"/workspace/out/원본.xlsx"}
```

- `mimeType` in the body is the Google type to convert into (`…document`, `…spreadsheet`, `…presentation`); left out, the file stays as it is. Markdown and CSV convert too: a quick plain document from Markdown is fine, a finished one comes from the kits.
- Files over 5 MB: `"uploadType":"resumable"` (the default).
- Google files are exported, other files downloaded.
- Before converting an Office file set its font to Noto Sans KR; 맑은 고딕 does not exist in Google's editors. After converting, look at every page: charts may have become pictures, contents tables and headers may need a touch.

Look at a finished file:

```bash
pdftoppm -r 80 -png /workspace/out/look.pdf /workspace/out/look && pdffonts /workspace/out/look.pdf
```

## Fill in the user's own template

The user's document, sheet or deck with `{{자리}}` in it, filled in a copy; their layout stays.

1. Copy it (`drive.files.copy` above), so the original stays empty.
2. Save the copy's content to a file:

```text
docs.documents.get  {"account":"a","params":"{\"documentId\":\"<copy id>\"}","outputPath":"/workspace/out/got.json","overwrite":true}
slides.presentations.get  {"account":"a","params":"{\"presentationId\":\"<copy id>\"}","outputPath":"/workspace/out/got.json","overwrite":true}
sheets.spreadsheets.get  {"account":"a","params":"{\"spreadsheetId\":\"<copy id>\",\"includeGridData\":true}","outputPath":"/workspace/out/got.json","overwrite":true}
```

3. Write `d.json` and run `python3 /workspace/skills/google-workspace/scripts/merge.py /workspace/out/got.json --data d.json --out /workspace/out/merge.json`. It prints the update call, the places it has no value for, and names that do not occur in the template.

```json
{"거래처": "누리로지스틱스", "날짜": "2027. 1. 5.",
 "품목": [{"이름": "택배 상자(중)", "수량": 500, "금액": "310,000"}, {"이름": "테이프", "수량": 50, "금액": "45,000"}],
 "로고": {"image": "https://example.com/logo.png", "width": 120}}
```

- **Rows**: one table row holding `{{품목.이름}}`, `{{품목.수량}}` … grows to the length of the list (tables without merged cells). In a sheet the row is copied with its formulas, fixed numbers and formats, only the marked cells are filled, and a total that ended at that row grows with it. An empty list removes the row (in a sheet it empties the cells).
- **Unknown values**: `null` or a missing key leaves `{{자리}}` in place and is reported; a missing field inside a list becomes an empty cell and is reported. Lines starting with `!` say all of this.
- **Pictures**: `{{로고}}` becomes the image; the address must open without signing in. In Slides the whole shape with that text becomes the picture. Not for Sheets.
- **Many copies** (수료증, 안내문): repeat copy → merge per person; a document's merge file works for every copy, because the positions are the same.
- A template without `{{}}`: replace the words that change with `replaceAllText`, or put the places in with the user once and keep that as the template.

## Watches

`*.watch` commands start and stop Google's notification channels; receiving them needs a webhook or Pub/Sub receiver of your own.

## When something goes wrong

| Code | Do |
|---|---|
| `INVALID_ARGUMENT` | the message lists accepted fields, or `providerMessage` names the wrong request (`requests[12]…`); nothing of that batch was applied. `tryNext` gives the option for the template script |
| `INSUFFICIENT_SCOPE` | sign in again with the missing profile, or switch the API on in the OAuth client's Cloud project ([onboarding.md](onboarding.md)) |
| `ALREADY_DONE`, `ALREADY_EXISTS` (warnings) | an item of a list that an earlier run finished; nothing was done twice. `LIST_ITEMS_SKIPPED` at the top counts them. On purpose again: a new `idempotencyKey` for the list, `번호` for events |
| `AMBIGUOUS_COMMIT`, a timeout on a write | read the state first (보낸편지함, the file, the calendar), then decide |
| Google keeps refusing kit files on this account | [live_check.md](live_check.md), once, when the user agrees |
| `NOT_FOUND` for a file the user can see | wrong account alias, or a shared drive: add `supportsAllDrives` |
| `OUTPUT_NOT_SAVED` (warning) | the call worked; the file existed already: use another path or `overwrite` |
