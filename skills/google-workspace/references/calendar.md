# Calendar

`scripts/gcal.py` writes a file of events; one `calendar.events.insert` call with `inputPath` creates them all.

| 이름 | 만드는 것 |
|---|---|
| `meeting` | 한 번 하는 회의: `정할 것`, Meet, 회의실 |
| `weekly-meeting` | 매주 회의: 진행 순서, Meet, 회의실, 끝나는 날(`끝`) |
| `one-on-one` | 격주 1:1, 비공개 |
| `interview` | 준비 20분 → 면접 → 평가 모으기 20분. `참석`은 면접관만 |
| `focus-time` | 매주 집중 시간(`끝`이 없으면 지울 때까지), 겹치는 새 초대는 자동 거절 |
| `business-trip` | 출장(종일)과 돌아온 뒤 정산 일정 |
| `vacation` | 부재중 표시, 새 초대 자동 거절 |
| `milestones` | 마감 묶음, 1주 전과 하루 전 오전 9시 알림. 참석자는 `"초대": true`일 때만. `"마일스톤": [["이름","2027-02-05"], …]` |
| `event-day` | 행사 당일: 물품 → 예행 → 접수 → 본 행사 → 철수 → 이틀 뒤 정리 |
| `onboarding-30` | 신입 첫날부터 30일까지 6번 |
| `quarter-review` | 분기 마감 요청 → 초안 → 리뷰 → 공유 → 중간 점검 |

```bash
python3 /workspace/skills/google-workspace/scripts/gcal.py build weekly-meeting --data d.json --out /workspace/out/events.json
```

`d.json`: `날짜` `시작` `분` `이름`, and as known `장소` `참석`(메일 목록) `회의실`(주소) `끝` `휴일`(건너뛸 날) `회의록`(링크 문장) `"Meet": false`, `"반복": false`(되풀이 묶음을 한 번만). It prints every date with its weekday for a last look, then the call. Korean public holidays with their substitute days are built in for 2026-2030: business days, repeats and free slots skip them (a repeat gets `EXDATE`). Add company days off with `휴일`, temporary holidays too; `"공휴일": false` ignores the table.

Colours used: 회의 7 · 1:1 3 · 면접 6 · 집중 8 · 출장 5 · 휴가 10 · 마감 11 · 행사 4 · 교육 9.

- Meet: `conferenceDataVersion:1` in `params` and a `createRequest` in the event; the link comes back in the result (`conferenceData.entryPoints`). Read it there, never write one yourself.
- Focus time and 부재중 exist on the primary calendar of work accounts only and cannot be all-day. If Google refuses them, remove `eventType` and its properties and insert a normal event.
- All-day events end on the day after the last day. Times need `+09:00` and `Asia/Seoul`.
- Reminders are the user's own; guests keep theirs. All-day events remind at 09:00 the day before (900 minutes before midnight).
- **Running it again is safe.** Every event carries an ID made from its title and start. If part of a list failed, correct the data and run the same list: what exists already comes back with `ALREADY_EXISTS`, counted as `skipped`, and is neither doubled nor changed; the warning names fields that differ (use `calendar.events.patch` to change them). A changed start makes a new event and the old one stays: `build` prints its ID when the same output file held it, delete it if it was inserted. Two different meetings with the same title at the same time need different `번호`. To make the same event once more on purpose, or after deleting it, put `"번호": 2` in `d.json`. Events written by hand without an `id` are never repeated automatically; after `AMBIGUOUS_COMMIT` look in the calendar first.
- A room is a guest with its own address (`…@resource.calendar.google.com`); take it from an earlier event in that room or `calendar.calendar-list.list`.

## Find a time everyone has

```text
calendar.freebusy.query  {"account":"a","body":"{\"timeMin\":\"2026-12-22T00:00:00+09:00\",\"timeMax\":\"2026-12-25T00:00:00+09:00\",\"timeZone\":\"Asia/Seoul\",\"items\":[{\"id\":\"primary\"},{\"id\":\"kim@example.com\"},{\"id\":\"lee@example.com\"}]}","outputPath":"/workspace/out/fb.json","overwrite":true}
```
```bash
python3 /workspace/skills/google-workspace/scripts/gcal.py slots --freebusy /workspace/out/fb.json --minutes 30 --hours 09:30-17:30 --holidays 2027-01-15
```

It prints up to three slots, on different days when possible, leaving out lunch, weekends and public holidays. People whose calendar cannot be read are named: ask them with the `schedule-poll` mail, and do not treat them as free. Colleagues inside one company: insert the event. Outsiders: propose the slots by mail and insert after they answer.

## Change or cancel

```text
calendar.events.instances  {"account":"a","params":"{\"calendarId\":\"primary\",\"eventId\":\"<series id>\",\"timeMin\":\"2027-01-12T00:00:00+09:00\",\"timeMax\":\"2027-01-13T00:00:00+09:00\"}"}
calendar.events.patch  {"account":"a","params":"{\"calendarId\":\"primary\",\"eventId\":\"<instance id>\",\"sendUpdates\":\"all\"}","body":"{\"start\":{\"dateTime\":\"2027-01-12T15:00:00+09:00\",\"timeZone\":\"Asia/Seoul\"},\"end\":{\"dateTime\":\"2027-01-12T15:40:00+09:00\",\"timeZone\":\"Asia/Seoul\"}}"}
calendar.events.delete  {"account":"a","params":"{\"calendarId\":\"primary\",\"eventId\":\"<id>\",\"sendUpdates\":\"all\"}"}
```

`patch` replaces lists whole: to add one guest, send the full `attendees` list. For one date of a series use its instance ID, for all of it the series ID.
