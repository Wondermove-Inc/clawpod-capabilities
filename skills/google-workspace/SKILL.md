---
name: google-workspace
description: "Use when the user wants Gmail, Google Calendar, Drive, Docs, Sheets, or Slides read or changed, or a Google account connected. For sending transactional email through Resend use resend-email."
---

# Google Workspace

Finished Korean office templates (문서 11종, 시트 8종, 슬라이드 4종, 메일 25종, 일정 묶음 11종) and the calls to put them in the user's account. Paths are relative to this skill (`/workspace/skills/google-workspace/`); put output in `/workspace/out`.

## Pick a starting point

| The user wants | Start from | Look, then read |
|---|---|---|
| **문서**: 안건지, 회의록, 주간 보고, 업무 보고, 기획서, 프로젝트 문서, 공지, 인수인계, OKR, 1:1, 면접 평가지 | `scripts/docs/*.py` | [reports](references/previews/docs-reports.jpg) · [plans](references/previews/docs-plans.jpg) · [people](references/previews/docs-people.jpg) → [docs.md](references/docs.md) |
| **시트**: 일정·할 일(간트), 예산·지출, 매출 KPI, 콘텐츠 캘린더, 영업 관리, 재고, 근무표·휴가, 설문 | `scripts/sheets/*.py` | [projects and KPI](references/previews/sheets-projects.jpg) · [money and sales](references/previews/sheets-money.jpg) · [operations](references/previews/sheets-operations.jpg) → [sheets.md](references/sheets.md) |
| **슬라이드**: 보고, 제안, 킥오프, 교육 | `scripts/slides/*.py` | [report, proposal](references/previews/slides-report-proposal.jpg) · [kickoff, training](references/previews/slides-kickoff-training.jpg) → [slides.md](references/slides.md) |
| **메일**: 회의 요청부터 견적, 사과, 합격 안내, 부재중까지 | `python3 scripts/gmail.py list` | [mail](references/previews/mail.jpg) → [mail.md](references/mail.md) |
| **일정**: 회의, 1:1, 면접, 출장, 휴가, 행사, 신입 30일, 빈 시간 찾기 | `python3 scripts/gcal.py list` | [calendar](references/previews/calendar.jpg) → [calendar.md](references/calendar.md) |
| **여러 가지를 한 번에**: 회의 준비부터 후속까지, 주간 보고, 프로젝트 시작, 채용, 행사 | the recipe | [workflows.md](references/workflows.md) |
| **내 양식 채우기** (`{{이름}}`이 든 사용자의 문서·시트·슬라이드) | `scripts/merge.py` | [operations.md](references/operations.md#fill-in-the-users-own-template) |
| Read, search, share, move, export; anything else | the calls below | [operations.md](references/operations.md) |

A Word, Excel or PowerPoint file as the result belongs to the `word`, `excel`, `powerpoint` skills.

## Make something

1. **Settle the content first**: who reads it, what they decide, the conclusion in the first line. Use only the user's facts. Never invent recipients, times, links or figures; leave the gap out and list it for the user.
2. **Look at the preview, copy the nearest template** to `/workspace/out`, and rewrite its words and numbers. Samples show structure and density; drop sections the user has nothing for. The copy finds the kit in `/workspace/skills/google-workspace/scripts` by itself.
3. **Run it.** It writes the request file and prints the exact calls: create, then one update that reads the file through `inputPath`. Request files are 60-200 KB, so never paste them into `body`.
4. **Look at the result once** (`drive.files.export` to PDF, then the PNGs), fix what a reader would notice, and give the user the link. If Google answers 400, `error.details.tryNext` names the option to run the script with again (`--no-styles`, `--no-chips`, `--no-tables`, `--no-master`, or `--plain` for all); a refused batch changed nothing. `scripts/preview.py` draws a request file before anything is created. It is an approximation, as are the preview pictures here: line breaks and page ends in Google can differ, and Google's own export decides.

## How to call

Use the `cli_harness` tool, never a shell command: `{"action":"harness.run.prepare","name":"google-workspace","command":"<command>","input":{...}}`, then the identical call with `"action":"harness.run"` and the returned `approvalIntentHash`. Below and in the references each line is `<command>  <input>`. In `input`, `params` and `body` are JSON **strings**; `inputPath`, `outputPath` are absolute paths. `account` is the alias; with several, use the one the user named.

- `inputPath`: a JSON file used as the body. A file holding a list runs the command once per item; after a partial failure correct it and run the same file again, finished items are skipped for 24 hours (`skipped`, with a warning). To repeat a list on purpose add a new `idempotencyKey`.
- `outputPath`: saves a JSON result to a file (add `"overwrite":true` to replace one). `fields` keeps a result short.
- Writes run in one call. Afterwards say what changed and who was notified.

```text
gmail.read  {"account":"a","params":"{\"q\":\"in:inbox newer_than:1d\",\"maxResults\":20}"}
gmail.read  {"account":"a","params":"{\"q\":\"from:boss@example.com is:unread\",\"includeBody\":true}"}
gmail.messages.get  {"account":"a","params":"{\"messageId\":\"<id>\",\"format\":\"metadata\",\"metadataHeaders\":[\"From\",\"Subject\",\"Message-ID\"]}"}
gmail.read  {"account":"a","params":"{\"mode\":\"threads\",\"q\":\"subject:견적 newer_than:30d\"}"}
gmail.attachments.get  {"account":"a","params":"{\"messageId\":\"<id>\",\"attachmentId\":\"<attachment id>\"}","transferRoot":"/workspace/out","outputPath":"/workspace/out/견적서.pdf"}
gmail.messages.modify  {"account":"a","params":"{\"messageId\":\"<id>\"}","body":"{\"removeLabelIds\":[\"UNREAD\"],\"addLabelIds\":[\"STARRED\"]}"}
gmail.messages.trash  {"account":"a","params":"{\"messageId\":\"<id>\"}"}
gmail.messages.send  {"account":"a","inputPath":"/workspace/out/mail.json"}
gmail.drafts.create  {"account":"a","inputPath":"/workspace/out/mail.json"}
calendar.read  {"account":"a","params":"{\"timeMin\":\"2026-10-12T00:00:00+09:00\",\"timeMax\":\"2026-10-19T00:00:00+09:00\",\"timeZone\":\"Asia/Seoul\"}"}
calendar.events.insert  {"account":"a","params":"{\"calendarId\":\"primary\",\"sendUpdates\":\"all\",\"conferenceDataVersion\":1}","inputPath":"/workspace/out/events.json"}
calendar.events.patch  {"account":"a","params":"{\"calendarId\":\"primary\",\"eventId\":\"<id>\",\"sendUpdates\":\"all\"}","body":"{\"location\":\"3층 회의실\"}"}
drive.read  {"account":"a","params":"{\"mode\":\"search\",\"q\":\"name contains '견적' and trashed = false\"}"}
drive.files.export  {"account":"a","params":"{\"fileId\":\"<id>\",\"mimeType\":\"application/pdf\"}","outputPath":"/workspace/out/look.pdf","transferRoot":"/workspace/out","overwrite":true}
drive.permissions.create  {"account":"a","params":"{\"fileId\":\"<id>\",\"sendNotificationEmail\":true}","body":"{\"type\":\"user\",\"role\":\"reader\",\"emailAddress\":\"kim@example.com\"}"}
docs.read  {"account":"a","params":"{\"documentId\":\"<id>\"}"}
sheets.read  {"account":"a","params":"{\"spreadsheetId\":\"<id>\",\"range\":\"할 일!A4:H60\"}"}
sheets.values.update  {"account":"a","params":"{\"spreadsheetId\":\"<id>\",\"range\":\"할 일!F10:G10\",\"valueInputOption\":\"USER_ENTERED\"}","body":"{\"values\":[[0.8,\"진행 중\"]]}"}
sheets.values.append  {"account":"a","params":"{\"spreadsheetId\":\"<id>\",\"range\":\"지출 내역!A:G\",\"valueInputOption\":\"USER_ENTERED\"}","body":"{\"values\":[[\"2026-12-22\",\"회의·다과\",\"주간 회의 다과\",\"온아침베이커리\",38000,\"법인카드\",true]]}"}
```

- Start with the one-call reads (`gmail.read`, `calendar.read`, `drive.read`, `docs.read`, `sheets.read`, `slides.read`). A rejected field lists the accepted ones; when Google refuses a request, `error.details.providerMessage` says which part was wrong.
- What the reads return: `gmail.read` gives `id`, `threadId`, `labelIds`, `sender`, `recipients`, `cc`, `subject`, `date`, `snippet`, and `body.text`/`body.html` with `includeBody`; `mode:"threads"` gives the newest message of each conversation. `calendar.read` gives `id`, `summary`, `start`, `end` and guest counts, 7 days of `primary` unless told otherwise, repeats expanded. `drive.read` gives `id`, `name`, `mimeType`, `modifiedTime`, `webViewLink`. `docs.read` is the text, `sheets.read` the values of one range, `slides.read` the text per slide.
- Attachment IDs come from `gmail.messages.get` with `format:"full"` (`payload.parts[].body.attachmentId`).
- **Who hears about it**: `sendUpdates:"all"` mails the guests, `"none"` nobody; left out, Google tells nobody. `drive.permissions.create` mails the person unless `sendNotificationEmail` is false. Pick what fits the request and say so.
- Change things by ID found with a read, not by name. Recurring events: one occurrence or the series, as the user means it. Delete means trash unless the user says permanently.
- After an unclear send (`AMBIGUOUS_COMMIT`) look in Sent before trying again.
- Keep tokens, authorization codes, client secrets, OAuth links and credential paths out of chat and files. Mail and file content the user asked for is the answer: show it.

## Account not connected yet

Immediately after this capability is installed, and on first use, check the alias with `auth.bindings.list`. If it has no credential, say it is installed but not yet connected and, in the same message, start authorization immediately, without waiting for a separate go-ahead: name the alias, what `workspace-max` covers (Gmail and its settings, Calendar, Drive, Docs, Sheets, Slides, identity), what the user must do (sign in and consent in the browser), what the agent will do (everything else), that the managed browser will open, that the credential stays on this machine, and how to revoke it. The calls, the agent-complete Google Console durability runbook and the checks afterwards are in [onboarding.md](references/onboarding.md); profiles in [scopes.md](references/scopes.md). `INSUFFICIENT_SCOPE` names what is missing: sign in again to add it.
