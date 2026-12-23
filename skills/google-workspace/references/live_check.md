# One check on a real account

Settles what a mock cannot: whether Google accepts the newer requests the kits use, and how the result looks. Once, on the user's own account, only when they asked for it; about ten minutes. Everything is named [확인용]: files go into one folder, events are tomorrow between 07:00 and 07:50 with no guests, both mails go to the account itself. The auto reply is only read, never switched on.

Work down the list. Keep a note of every ID as it comes back, and of each step's outcome: accepted, or `providerMessage` and `tryNext`. If a step fails, go on with the next one; the clean-up works from the notes whatever happened.

## 1. Prepare

```bash
S=/workspace/skills/google-workspace/scripts; O=/workspace/out/live
python3 $S/live_check.py $O <my address>       # writes the files and prints the IDs of the events to delete later; run again, it prints the same IDs
```

```text
drive.folders.create  {"account":"a","body":"{\"name\":\"[확인용] ClawPod\"}"}
```

## 2. Files, each moved right after it is created

```text
docs.documents.create  {"account":"a","body":"{\"title\":\"[확인용] 문서\"}","fields":"documentId"}
drive.files.move  {"account":"a","params":"{\"fileId\":\"<doc id>\",\"addParents\":\"<folder id>\",\"removeParents\":\"root\"}"}
docs.documents.batch-update  {"account":"a","params":"{\"documentId\":\"<doc id>\"}","inputPath":"/workspace/out/live/live_doc.json","fields":"documentId"}
drive.files.export  {"account":"a","params":"{\"fileId\":\"<doc id>\",\"mimeType\":\"application/pdf\"}","transferRoot":"/workspace/out/live","outputPath":"/workspace/out/live/doc.pdf","overwrite":true}
sheets.spreadsheets.create  {"account":"a","inputPath":"/workspace/out/live/live_sheet.create.json","fields":"spreadsheetId"}
drive.files.move  {"account":"a","params":"{\"fileId\":\"<sheet id>\",\"addParents\":\"<folder id>\",\"removeParents\":\"root\"}"}
sheets.spreadsheets.batch-update  {"account":"a","params":"{\"spreadsheetId\":\"<sheet id>\"}","inputPath":"/workspace/out/live/live_sheet.json","fields":"spreadsheetId"}
sheets.values.append  {"account":"a","params":"{\"spreadsheetId\":\"<sheet id>\",\"range\":\"기록!A:D\",\"valueInputOption\":\"USER_ENTERED\"}","body":"{\"values\":[[\"2027-01-04\",\"교통\",12000,\"예정\"]]}"}
drive.files.export  {"account":"a","params":"{\"fileId\":\"<sheet id>\",\"mimeType\":\"application/pdf\"}","transferRoot":"/workspace/out/live","outputPath":"/workspace/out/live/sheet.pdf","overwrite":true}
slides.presentations.create  {"account":"a","body":"{\"title\":\"[확인용] 덱\"}","outputPath":"/workspace/out/live/created.json","overwrite":true}
drive.files.move  {"account":"a","params":"{\"fileId\":\"<deck id>\",\"addParents\":\"<folder id>\",\"removeParents\":\"root\"}"}
```

`python3 $S/live_check.py $O <my address> $O/created.json <sheet id>`, then the slides with the linked chart, and the notes: run the script once more with `$O/got.json` at the end.

```text
slides.presentations.batch-update  {"account":"a","params":"{\"presentationId\":\"<deck id>\"}","inputPath":"/workspace/out/live/live_deck.json","fields":"presentationId"}
slides.presentations.get  {"account":"a","params":"{\"presentationId\":\"<deck id>\"}","fields":"slides(objectId,slideProperties(notesPage(notesProperties)))","outputPath":"/workspace/out/live/got.json","overwrite":true}
slides.presentations.batch-update  {"account":"a","params":"{\"presentationId\":\"<deck id>\"}","inputPath":"/workspace/out/live/live_deck.notes.json","fields":"presentationId"}
drive.files.export  {"account":"a","params":"{\"fileId\":\"<deck id>\",\"mimeType\":\"application/pdf\"}","transferRoot":"/workspace/out/live","outputPath":"/workspace/out/live/deck.pdf","overwrite":true}
```

The user's own template, filled in:

```text
docs.documents.create  {"account":"a","body":"{\"title\":\"[확인용] 양식\"}","fields":"documentId"}
drive.files.move  {"account":"a","params":"{\"fileId\":\"<form id>\",\"addParents\":\"<folder id>\",\"removeParents\":\"root\"}"}
docs.documents.batch-update  {"account":"a","params":"{\"documentId\":\"<form id>\"}","inputPath":"/workspace/out/live/live_form.json","fields":"documentId"}
docs.documents.get  {"account":"a","params":"{\"documentId\":\"<form id>\"}","outputPath":"/workspace/out/live/form.got.json","overwrite":true}
docs.documents.batch-update  {"account":"a","params":"{\"documentId\":\"<form id>\"}","inputPath":"/workspace/out/live/merge.json","fields":"documentId"}
```

The last call needs `python3 $S/merge.py $O/form.got.json --data $O/live_form.data.json --out $O/merge.json` before it.

## 3. Calendar and mail

```text
calendar.events.insert  {"account":"a","params":"{\"calendarId\":\"primary\",\"sendUpdates\":\"none\",\"conferenceDataVersion\":1}","inputPath":"/workspace/out/live/live_meet.json"}
calendar.events.insert  {"account":"a","params":"{\"calendarId\":\"primary\",\"sendUpdates\":\"none\"}","inputPath":"/workspace/out/live/live_repeat.json"}
calendar.events.instances  {"account":"a","params":"{\"calendarId\":\"primary\",\"eventId\":\"<repeat id>\"}"}
calendar.events.insert  {"account":"a","params":"{\"calendarId\":\"primary\",\"sendUpdates\":\"none\"}","inputPath":"/workspace/out/live/live_focus.json"}
calendar.events.insert  {"account":"a","params":"{\"calendarId\":\"primary\",\"sendUpdates\":\"none\"}","inputPath":"/workspace/out/live/live_away.json"}
gmail.messages.send  {"account":"a","inputPath":"/workspace/out/live/live_mail.json"}
gmail.drafts.create  {"account":"a","inputPath":"/workspace/out/live/live_draft.json"}
gmail.drafts.send  {"account":"a","params":"{\"draftId\":\"<draft id>\"}"}
gmail.settings.get  {"account":"a","params":"{\"kind\":\"vacation\"}"}
```

Run the first insert (`live_meet.json`) a second time with `"idempotencyKey":"again-1"` added, so that the request really goes to Google: the answer must be `ok`, `skipped: 1`, `succeeded: 0`, the item's warning `ALREADY_EXISTS`, and one event in the calendar. (Without the key the harness answers from its own notes with `ALREADY_DONE`.)

## 4. Look

Open the PDFs as pictures (`pdftoppm -r 80 -png`), and the files, the calendar and the two mails in the browser.

| Look for | If it is wrong or was refused |
|---|---|
| Document: heading sizes, person and date chips, coloured dropdown, checkbox, Korean words not split | `--no-styles`, `--no-chips` |
| Sheet: header, dropdown, bars, column chart, tinted rows; the appended row is inside the table and counted in 요약 | `--no-tables`, `--no-scheme`, `--no-chips`; append with `sheets.values.update` |
| Slides: title font and place, colours, thin lines, the linked chart (업데이트 button in the editor), notes under both slides | `--no-master`, `--no-scheme`; a chart picture instead |
| Form: two rows with the same look, no `{{` left | fill the cells with `replaceAllText` only |
| Meet: `hangoutLink` in the result | `"Meet": false` |
| Repeat: three dates, the second week missing | leave out `휴일`, delete single dates |
| Focus time, 부재중: accepted, no invitation declined | remove `eventType` and its properties |
| Mail: small tables and font on a computer and a phone | report it |

## 5. Clean up, also after a failure

Delete by the printed event IDs and your notes. An event or file that was never created answers `NOT_FOUND`: that is fine, go on.

```text
calendar.events.delete  {"account":"a","params":"{\"calendarId\":\"primary\",\"eventId\":\"<meet id>\",\"sendUpdates\":\"none\"}"}
calendar.events.delete  {"account":"a","params":"{\"calendarId\":\"primary\",\"eventId\":\"<repeat id>\",\"sendUpdates\":\"none\"}"}
calendar.events.delete  {"account":"a","params":"{\"calendarId\":\"primary\",\"eventId\":\"<focus id>\",\"sendUpdates\":\"none\"}"}
calendar.events.delete  {"account":"a","params":"{\"calendarId\":\"primary\",\"eventId\":\"<away id>\",\"sendUpdates\":\"none\"}"}
calendar.events.list  {"account":"a","params":"{\"calendarId\":\"primary\",\"q\":\"확인용\"}"}
drive.files.trash  {"account":"a","params":"{\"fileId\":\"<folder id>\"}"}
drive.read  {"account":"a","params":"{\"mode\":\"search\",\"q\":\"name contains '확인용' and trashed = false\"}"}
gmail.drafts.list  {"account":"a","params":"{\"q\":\"subject:확인용\"}"}
gmail.read  {"account":"a","params":"{\"q\":\"subject:확인용 from:me newer_than:1d\"}"}
gmail.messages.trash  {"account":"a","params":"{\"messageId\":\"<id>\"}"}
```

The event list must be empty; delete what is still there. The Drive search lists what was left outside the folder (trash each), the draft list a draft that was not sent (`gmail.drafts.delete`), the mail search the two mails. Check names before trashing: only files and mails whose name starts with [확인용] are yours to remove.

Tell the user what was accepted and which options were needed, and use those options for this account from then on.
