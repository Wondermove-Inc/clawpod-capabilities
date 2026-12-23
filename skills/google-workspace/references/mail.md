# Mail

`templates/mail.md` holds every text in two tones, 정중 (외부, 윗사람) and 친근 (동료, 아는 거래처). Read one with `show`, not the whole file.

```bash
S=/workspace/skills/google-workspace/scripts/gmail.py
python3 $S list
python3 $S show quote-send                       # 문구와 채울 자리
python3 $S build quote-send --data d.json --to kim@example.com --out /workspace/out/mail.json --attach /workspace/out/견적.pdf
python3 $S build --text my.md --to kim@example.com   # 템플릿이 없는 메일: 첫 줄 "제목: …", 같은 표기
```

| 상황 | 이름 |
|---|---|
| 회의 | `meeting-request` `meeting-notice`(이미 정해진 회의, 착수 회의) `meeting-change` `meeting-cancel` `schedule-poll`(후보 시간) `minutes-share` |
| 요청·재촉 | `material-request` `review-request`(승인) `reminder-soft` `reminder-firm` |
| 거래처 | `introduction` `quote-send` `proposal-send` `delay-notice` `apology` `decline` `customer-reply` `thanks` |
| 채용 | `interview-invite` `offer` `rejection` |
| 알림 | `weekly-report` `announcement` `out-of-office`(자동 응답) `signature` |

`build` writes the request file (HTML and text parts) and an HTML file to look at. Lines starting with `!` come first: what is unknown, a missing recipient, a promised attachment that is not there. Unknown facts are marked 〔확인 필요: …〕 in the mail, and then only the draft call is printed: ask the user or drop the sentence, never fill them in, and build again before sending. Particles follow the word (지연으로, 서울로, Slack을); where the reading of a foreign word is unclear, 을(를) or (으)로 stays and a `!` line lists it: fix it by hand. A value like `2027-01-04` is written 1월 4일(월). Send when the user asked to send; make a draft when they asked for a text to check.

**Writing.** The subject carries the result or the request and the date. First sentence: who and why. One request per mail, with a date. Facts that people look up (time, place, amount) go in the small table. A firm reminder states the date, the effect and the next step, never blame. Rejections give the decision in the second sentence and promise nothing untrue. Office mail looks like a person wrote it: no banner, no card, no button. For a designed mailing use `enterprise-newsletter`.

**Look** at 600 and 390 px: `chromium --headless --screenshot=/workspace/out/m.png --window-size=600,1200 file:///workspace/out/mail.html`.

## Replies, attachments, signature, auto reply

```text
gmail.messages.get  {"account":"a","params":"{\"messageId\":\"<id>\",\"format\":\"metadata\",\"metadataHeaders\":[\"Subject\",\"Message-ID\",\"From\",\"Cc\"]}"}
gmail.drafts.send  {"account":"a","params":"{\"draftId\":\"<id>\"}"}
gmail.settings.send-as.list  {"account":"a"}
gmail.settings.send-as.patch  {"account":"a","params":"{\"sendAsEmail\":\"me@example.com\"}","inputPath":"/workspace/out/signature.json"}
gmail.settings.update  {"account":"a","params":"{\"kind\":\"vacation\"}","inputPath":"/workspace/out/away.json","body":"{\"startTime\":\"1798729200000\",\"endTime\":\"1799074800000\"}"}
```

- **Reply in the thread**: read the original's `threadId` and `Message-ID`, then `build … --thread <threadId> --reply-to-message "<Message-ID>"` with the subject `Re: …`.
- **Signature**: Gmail does not add the saved signature to mail sent by API. Templates end with the name; `signature` sets the one the user sees when writing in Gmail.
- **Auto reply**: `build out-of-office` with `시작일` and `종료일` as `2027-01-01` writes the reply and puts the start and end into the call. With an unfilled place it is written switched off. Turn it off with `{"enableAutoReply":false}`. `restrictToDomain` answers colleagues only.

**Many people**: one mail each, as a list file `[{"compose":…},{"compose":…}]` in one call. If some fail, correct them and run the same file again: whoever already got the mail is skipped for 24 hours (`skipped` in the result and a warning at the top), and an item without a clear answer is not repeated: look in Sent, and send the missing ones as a list of their own with a new key. To send the same list again on purpose add `"idempotencyKey":"again-1"`, a new word each time. A single send is never repeated by itself.

## Labels and filters

`templates/gmail-labels.json` is a small set that follows the work (회신 필요, 기다리는 중, 회의, 결재·비용, 고객, 읽을거리). Create the ones the user wants, list them for their IDs, then add filters. Say what each filter will do before adding one that archives.

```text
gmail.labels.create  {"account":"a","inputPath":"/workspace/skills/google-workspace/templates/gmail-labels.json"}
gmail.labels.list  {"account":"a"}
gmail.settings.filters.create  {"account":"a","body":"{\"criteria\":{\"query\":\"subject:(세금계산서 OR 견적 OR 청구서)\"},\"action\":{\"addLabelIds\":[\"<결재·비용 ID>\"]}}"}
gmail.settings.filters.create  {"account":"a","body":"{\"criteria\":{\"query\":\"filename:ics\"},\"action\":{\"addLabelIds\":[\"<회의 ID>\"]}}"}
gmail.settings.filters.create  {"account":"a","body":"{\"criteria\":{\"from\":\"@customer.example.com\"},\"action\":{\"addLabelIds\":[\"<고객 ID>\"]}}"}
gmail.settings.filters.create  {"account":"a","body":"{\"criteria\":{\"query\":\"list:* AND (구독 OR 뉴스레터)\"},\"action\":{\"addLabelIds\":[\"<읽을거리 ID>\"],\"removeLabelIds\":[\"INBOX\"]}}"}
gmail.messages.batch-modify  {"account":"a","body":"{\"ids\":[\"<id1>\",\"<id2>\"],\"addLabelIds\":[\"<회신 필요 ID>\"]}"}
```

A filter works on new mail only; label old mail with a search and `batch-modify`. Useful searches: `is:unread newer_than:2d`, `from:me older_than:5d -in:chats` (답이 안 온 메일 찾기), `has:attachment filename:pdf`, `subject:견적 after:2026/12/01`.
