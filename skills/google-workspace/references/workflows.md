# Joined jobs

Each recipe is a chain of the templates. Do all steps in one go; stop only for a fact nobody but the user has. Before anything reaches other people (invitation, mail, share) the names, addresses, date and weekday must come from the user or their account. `S` is `/workspace/skills/google-workspace/scripts`.

Links: a new file's address is `https://docs.google.com/document/d/<id>/edit` (`spreadsheets/d/…`, `presentation/d/…`) with the ID from the create call. Meet links come back from the calendar.

## 1. 회의 한 번에: 시간 찾기 → 초대 → 회의록 → 후속 메일

1. **빈 시간**: `calendar.freebusy.query` for everyone, saved to a file, then `python3 S/gcal.py slots --freebusy fb.json --minutes 40`. Take the first slot if the user said "잡아 줘"; show the three if they want to choose.
2. **안건지**: copy `docs/agenda.py`, fill what will be decided, the order with minutes and what to read before. Create and update it; the same document takes the decisions and to-dos in the meeting.
3. **초대**: `gcal.py build meeting` with `정할 것` and `"회의록": "회의록: <address>"`. The insert sends the invitations. **A separate mail comes after this call**: the Meet address exists only in its result (`hangoutLink`, or `conferenceData.entryPoints`), and `meeting-notice` needs it.

```text
calendar.freebusy.query  {"account":"a","body":"{\"timeMin\":\"2027-01-05T00:00:00+09:00\",\"timeMax\":\"2027-01-08T00:00:00+09:00\",\"timeZone\":\"Asia/Seoul\",\"items\":[{\"id\":\"primary\"},{\"id\":\"kim@example.com\"}]}","outputPath":"/workspace/out/fb.json","overwrite":true}
docs.documents.create  {"account":"a","body":"{\"title\":\"[안건] 정기 배송 예산 (1. 5.)\"}","fields":"documentId"}
docs.documents.batch-update  {"account":"a","params":"{\"documentId\":\"<id>\"}","inputPath":"/workspace/out/agenda.json","fields":"documentId"}
drive.permissions.create  {"account":"a","params":"{\"fileId\":\"<id>\",\"sendNotificationEmail\":false}","body":"{\"type\":\"user\",\"role\":\"writer\",\"emailAddress\":\"kim@example.com\"}"}
calendar.events.insert  {"account":"a","params":"{\"calendarId\":\"primary\",\"sendUpdates\":\"all\",\"conferenceDataVersion\":1}","inputPath":"/workspace/out/events.json"}
gmail.messages.send  {"account":"a","inputPath":"/workspace/out/mail.json"}
```

4. **회의 뒤**: write the minutes from the user's notes or recording (결론 first). Put each 할 일 as a row in the project's sheet, then send `minutes-share`.

```text
sheets.values.append  {"account":"a","params":"{\"spreadsheetId\":\"<id>\",\"range\":\"할 일!A:H\",\"valueInputOption\":\"USER_ENTERED\"}","body":"{\"values\":[[\"구축·연동\",\"예산 집행 요청서 올리기\",\"박서연\",\"2027-01-06\",\"2027-01-08\",0,\"예정\",\"1. 5. 회의\"]]}"}
gmail.messages.send  {"account":"a","inputPath":"/workspace/out/mail.json"}
```

## 2. 주간 보고: 캘린더와 시트에서 초안까지

1. `calendar.read` for the week (what was held) and the team's sheet: finished and late rows, and the numbers with last week's for comparison.
2. Choose the one sentence the reader needs. Copy `docs/weekly_report.py`, fill it, create the document. Say where each number came from in the note line.
3. Send `weekly-report` with the link, or leave a draft. Next week copy last week's script and change the facts, so the form stays the same.

```text
calendar.read  {"account":"a","params":"{\"timeMin\":\"2026-12-14T00:00:00+09:00\",\"timeMax\":\"2026-12-19T00:00:00+09:00\",\"timeZone\":\"Asia/Seoul\"}"}
sheets.values.batch-get  {"account":"a","params":"{\"spreadsheetId\":\"<id>\",\"ranges\":[\"할 일!A4:H200\",\"현황!B4:M9\"]}","outputPath":"/workspace/out/week.json","overwrite":true}
docs.documents.create  {"account":"a","body":"{\"title\":\"[주간 보고] 고객지원팀 12월 3주차\"}","fields":"documentId"}
docs.documents.batch-update  {"account":"a","params":"{\"documentId\":\"<id>\"}","inputPath":"/workspace/out/weekly_report.json","fields":"documentId"}
gmail.drafts.create  {"account":"a","inputPath":"/workspace/out/mail.json"}
```

## 3. 프로젝트 시작 세트

One folder holding 프로젝트 문서, 일정표, 킥오프 슬라이드, plus the kickoff event and milestones, all in one theme with the same dates and names.

1. Collect: 목표와 성공 숫자, 범위, 사람과 역할, 마일스톤 날짜. Missing ones go to the user as one list.
2. Folder → `docs/project_brief.py` → `sheets/project_tracker.py` → `slides/kickoff.py`; move each into the folder. Use the same `theme=` for all three.
3. Share the folder once instead of each file. Insert the kickoff (`gcal.py build meeting` with the three links in the description) and `milestones`, then send `meeting-notice` with the Meet address from the insert result.

```text
drive.folders.create  {"account":"a","body":"{\"name\":\"그룹웨어 교체\"}"}
sheets.spreadsheets.create  {"account":"a","inputPath":"/workspace/out/project_tracker.create.json","fields":"spreadsheetId"}
sheets.spreadsheets.batch-update  {"account":"a","params":"{\"spreadsheetId\":\"<id>\"}","inputPath":"/workspace/out/project_tracker.json","fields":"spreadsheetId"}
slides.presentations.create  {"account":"a","body":"{\"title\":\"그룹웨어 교체 킥오프\"}","outputPath":"/workspace/out/created.json","overwrite":true}
slides.presentations.batch-update  {"account":"a","params":"{\"presentationId\":\"<id>\"}","inputPath":"/workspace/out/kickoff_deck.json","fields":"presentationId"}
drive.files.move  {"account":"a","params":"{\"fileId\":\"<id>\",\"addParents\":\"<folder id>\",\"removeParents\":\"root\"}"}
drive.permissions.create  {"account":"a","params":"{\"fileId\":\"<folder id>\",\"sendNotificationEmail\":true}","body":"{\"type\":\"user\",\"role\":\"writer\",\"emailAddress\":\"lee@example.com\"}"}
calendar.events.insert  {"account":"a","params":"{\"calendarId\":\"primary\",\"sendUpdates\":\"none\"}","inputPath":"/workspace/out/milestones.json"}
```

## 4. 채용 면접

1. `docs/interview_scorecard.py` once per job with its own four criteria and questions; then `drive.files.copy` per interviewer and candidate, and `merge.py` for the names and time. Share each copy with that interviewer only, so opinions stay independent until 평가 모으기.
2. `gcal.py slots` among the interviewers, then `gcal.py build interview` with `참석` = interviewers. The candidate is not a guest of these events (they show the preparation and evaluation).
3. Mail the candidate `interview-invite`; after the evaluation meeting `offer` or `rejection`. Send results only when the user has decided.

```text
drive.files.copy  {"account":"a","params":"{\"fileId\":\"<scorecard id>\"}","body":"{\"name\":\"[면접 평가] 서지안 - 한지민\",\"parents\":[\"<folder id>\"]}"}
docs.documents.get  {"account":"a","params":"{\"documentId\":\"<copy id>\"}","outputPath":"/workspace/out/got.json","overwrite":true}
docs.documents.batch-update  {"account":"a","params":"{\"documentId\":\"<copy id>\"}","inputPath":"/workspace/out/merge.json","fields":"documentId"}
calendar.events.insert  {"account":"a","params":"{\"calendarId\":\"primary\",\"sendUpdates\":\"all\",\"conferenceDataVersion\":1}","inputPath":"/workspace/out/interview.json"}
gmail.messages.send  {"account":"a","inputPath":"/workspace/out/mail.json"}
```

## 5. 행사 운영

1. `sheets/project_tracker.py` with event stages (기획 → 섭외 → 홍보 → 준비 → 당일 → 정리) and `sheets/budget.py` for the money.
2. `gcal.py build event-day` for the staff; guests get their own invitation by mail (`announcement`, or the `enterprise-newsletter` invitation when it should be designed).
3. The day after: `thanks` to speakers and helpers, `sheets/survey.py` for the answers, `docs/work_report.py` for the result with cost per person and the three changes for next time.

```text
sheets.spreadsheets.create  {"account":"a","inputPath":"/workspace/out/budget.create.json","fields":"spreadsheetId"}
sheets.spreadsheets.batch-update  {"account":"a","params":"{\"spreadsheetId\":\"<id>\"}","inputPath":"/workspace/out/budget.json","fields":"spreadsheetId"}
calendar.events.insert  {"account":"a","params":"{\"calendarId\":\"primary\",\"sendUpdates\":\"all\",\"conferenceDataVersion\":1}","inputPath":"/workspace/out/event-day.json"}
gmail.drafts.create  {"account":"a","inputPath":"/workspace/out/mail.json"}
```
