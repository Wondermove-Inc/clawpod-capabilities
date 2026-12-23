---
name: enterprise-newsletter
description: "Use when the user wants an email newsletter written and designed: staff news, CEO letter, executive briefing, customer or shop mail, launch, event invitation, research digest, release notes, or donor update. To send it use resend-email."
---

# Newsletter

Ten finished Korean newsletters and a small Python kit. Copy the template that fits, replace its words, run it: you get the HTML, the plain-text version, an `.eml`, and pictures of how it looks on a desktop, a phone, in dark mode and with images off. The HTML is built for Outlook, Gmail and Apple Mail, phones and dark mode with the usual e-mail techniques, and stays readable where a mail program drops styles or pictures. It has been looked at in Chromium only, not inside Outlook, Gmail, Naver or Daum: for an important mailing send yourself one first.

**What to read:** this page, [references/kit.md](references/kit.md) and the one template you chose. Add [references/craft.md](references/craft.md) when you have to find the story, headline or subject line yourself. [references/sending.md](references/sending.md) when it is going out.

## Choose a template

Look at [all ten at a glance](references/previews/all.jpg), then at the one you pick (`references/previews/<name>.jpg`, text version `<name>.txt`).

| Template | Who reads it | Why it is sent | Usual rhythm | Tone, length |
|---|---|---|---|---|
| `staff` | 직원 모두 | 사람 이야기와 마감 소식을 함께 | 매월 | 다정한 존댓말, 3~4분 |
| `letter` | 직원, 고객, 주주 | 대표나 기관장이 직접 말한다 | 분기, 연말, 큰일이 있을 때 | 한 사람의 목소리, 2분 |
| `briefing` | 경영진, 팀장 | 결정을 받거나 상황을 알린다 | 매주, 필요할 때 | 결론부터, 1~2분 |
| `shop` | 고객 | 제철 상품, 매장 소식 | 격주 | 가볍고 구체적, 1~2분 |
| `launch` | 고객, 사전 신청자 | 새 제품 하나를 보여 준다 | 출시할 때 | 짧은 문장, 큰 그림, 1분 |
| `invite` | 참가 후보 | 행사, 세미나, 전시 신청을 받는다 | 행사 3~5주 전 | 포스터처럼, 1분 |
| `digest` | 업계 사람, 연구자, 구독자 | 자료를 읽고 뜻을 풀어 준다 | 매주, 매월 | 차분한 기사체, 3분, 출처 번호 |
| `release` | 서비스 사용자, 관리자 | 달라진 기능, 고친 문제 | 업데이트할 때 | 쉬운 설명, 1~2분 |
| `public` | 주민, 학부모, 환자 | 날짜, 장소, 준비물을 알린다 | 매월 | 큰 글자, 짧은 문장, 2분 |
| `donor` | 후원자, 회원 | 돈이 한 일을 보고하고 감사한다 | 계절마다 | 담담하고 정직하게, 2분 |

No exact match: take the closest reader, not the closest industry. 채용 소식 = `invite` or `staff`; 학교 가정통신문 = `public`; 주주 서한 = `letter`.

## Steps

1. **Reader and point.** One line: who opens this, on what, and what should they know or do afterwards. Pick the lead story from the user's material; the rest gets shorter or goes.
2. **Decide the look for this subject, not the sample's.** Three choices: template (order of blocks), theme and brand colour, and one visual idea taken from the subject itself. In the samples the seminar about boxes opens with an unfolded box, the lamp's page gets darker by the hour, and each tree in the picture stands for 100 planted trees. Ask what your subject looks like, moves like or is measured in. Swap, drop and reorder blocks freely.
3. **Write.** Copy the folder, rename the template, replace every sentence, number, name and link with the user's. Give a block only what the user really has: empty fields and blocks leave no trace, and a title without content disappears.
4. **Run it and look** at `preview/all.png` once, then at `phone.png` if something seems off. Fix what a reader would notice.
5. **Deliver** `newsletter.html`, `.txt` and the desktop and phone pictures, with two or three subject lines to choose from, and list what the user still has to fill in or confirm: the "to fill" lines of the report, facts that were missing, and every address you completed yourself. The pictures live in `images/` beside the HTML, so hand over the whole folder and keep the file name; the `.eml` is complete on its own. No recipient list is needed for any of this.

```bash
cp -r THIS_SKILL_FOLDER/templates mynews && cd mynews      # in your workspace
cp staff.py 2027-01.py                                     # edit this one
python3 2027-01.py                                         # writes out/2027-01/; --out FOLDER for another place
```

```python
from kit import Mail
m = Mail("staff", subject="…", preheader="…", brand="#0f6b4c")   # brand: the user's colour, or leave it out
m.masthead("첫차", issue="2026년 12월호", date="12. 23.")
m.hero("제목 첫 줄\n둘째 줄", image="photo.jpg", alt="사진 설명", text="…")
m.section("날짜가 있는 소식")
m.dates([("1. 8. 금", "연말정산 서류 제출", "총무팀에 냅니다.")])
m.footer("총무팀", ["chongmu@example.com"])
m.save()
```

## Facts and links

- Use only what the user gave you or what you looked up and can cite. Leave a gap out and mention it in your reply; do not fill it with a plausible name, quote, number or date.
- What the kit cannot draw (a word instead of a number, a missing value, a day that does not exist) still appears as text and is listed under "note" in the report. Read those lines.
- `sources` is for research mail; `[1]` in the text links to the first one. A newsletter made from the user's own notes needs none.
- If the user gave only a pattern (`https://modak.example/…`), you may choose sensible paths; list each one under "to confirm" in your reply.
- A link the user did not give is left empty (`""`): the kit drops that button or link and lists it under "to fill". A reply request can use the team's own address with `mailto:`.

## Pictures

- **The user's photos** first. Give the file, a `ratio` and a `focus` (`north`, `east`…); the kit crops, doubles the pixels for sharp screens and compresses. One large photo beats five small ones. Under about 1 MB for the whole mail.
- **Drawings** you make as SVG: pass the `.svg` and the kit turns it into a picture. `{{brand}}`, `{{on}}`, `{{ink}}`, `{{tint}}`, `{{deep}}` in the file follow the mail's colours. A few flat shapes with one clear idea; see `templates/art/`.
- **Generated pictures** with the clawpod-image-studio skill when it is available. Never a made-up photo of a real person, product or place.
- **No picture** is a good choice too: `letter`, `briefing`, `digest` and `public` have none. Never leave a grey box or a stock photo that says nothing.
- Write `alt` as a sentence that can stand in for the picture, and keep dates, prices and links out of pictures: many company mail programs hide images until the reader clicks.

## Sending

This skill makes the mail; the `resend-email` skill sends it. [references/sending.md](references/sending.md) has the exact fields, personal greetings, pictures, and what mail to customers needs in Korea. The `.eml` opens as a ready draft with pictures in Outlook for Windows (classic), for people who send from their own mailbox.

_Modified by Wondermove for ClawPod: 0.4.0 replaces the earlier render/release harness and fixed JSON contract with this kit, ten templates and guides. Sample photos are CC0 (`templates/photos/LICENSES.txt`)._
