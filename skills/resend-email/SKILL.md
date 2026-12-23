---
name: resend-email
description: "Use when the user wants email sent through Resend, such as notifications, reports, newsletters, attachments, or per-recipient bulk sends, or a Resend sender connected. For reading a Gmail inbox use google-workspace."
---

# Resend Email

Use only the paired `resend-email` Harness (version 0.2.0). Never construct curl requests.

## Two ways to send

Resend always needs a sender (`from`) and recipients (`to`). Which sender you can use decides who you can reach:

| Mode | `from` | Reaches | When |
|---|---|---|---|
| **Domain** | any address at a domain verified in the user's Resend account (e.g. `notice@example.com`) | anyone | real use |
| **Test** | `onboarding@resend.dev` | only the Resend account owner's own email and test addresses (`delivered@`, `bounced@`, `complained@resend.dev`) | no verified domain yet, or a quick connection check |

Individual sender addresses are never registered; verifying the domain covers every address at it. The Harness does not pre-check the domain; Resend decides on each send and its error passes through. `sender.readiness` shows domain status if you want it; `status` and every send report `sender_mode`. A test-mode send to anyone else fails with `test_recipient_restricted`: tell the user to verify a sending domain in Resend (DNS work happens in Resend; this Harness does not change DNS).

## API key

The key reaches the Harness only through `RESEND_API_KEY` environment injection, never as an argument. When the user supplies a key in the Room or a message, route it immediately to owner-only `memory_secret` storage without echoing it, keep only safe pointer metadata, and treat the original message as sensitive. For every credentialed command, pass the same owner-authorized memory-secret pointer to both Gateway calls — `harness.run.prepare`, then `harness.run` with the matching intent hash:

```json
{"secretRefs":{"RESEND_API_KEY":"msp_..."}}
```

Never put the plaintext key in config JSON, arguments, ordinary files, normal memory, reports, prompts, or logs, and never reuse another agent's pointer. Room delivery alone does not mean the key is compromised and does not require revocation; rotate only on provider revocation or another independent compromise signal.

## Onboarding

Right after installation, report **installed but not connected** and run `onboarding`. Once the key is stored:

1. Run `verify`, then `domains.list`.
2. **A verified domain exists:** ask which sender address to use (any address at that domain), then run `onboarding.test` with that sender and the owner's own address.
   **No verified domain:** run `onboarding.test --from onboarding@resend.dev --to delivered@resend.dev` — no question to the user. Report that the account is connected in test mode and can reach only the owner's own address until a domain is verified.
3. Report that Resend **accepted** the test for submission; inbox delivery is not confirmed. `onboarding.test` needs a `--state` path (its folder is created if missing) and is idempotent. The state stores only acceptance, message ID, timestamp, sender domain, and a recipient hash. `status --state <path>` reports `installed_but_unconnected`, `connected_not_verified`, or `onboarding_complete`, plus `sender_mode` and `can_send_to_anyone`.

Single send, bulk send, attachments, and any recipient domain are always available. Never ask the owner for send limits, recipient-domain allowlists, or permission toggles.

## Compose

- Start from `templates/transactional-ko.html` and its plain-text twin `transactional-ko.txt`; rules and Korean mail defaults are in `references/compose.md`. Copy both to `/workspace/out/` (`mkdir -p /workspace/out` first) and send both parts with absolute paths: `"htmlFile":"/workspace/out/mail.html","textFile":"/workspace/out/mail.txt"` (relative paths resolve against the harness folder and are rejected). The text part is plain sentences, never Markdown (`**`, `#`, `|` tables).
- `"from":"운영팀 <ops@example.com>"` (a team name the reader knows), and a subject that carries the result: `[운영] 12월 3주차 점검: 가용성 99.97%, 장애 1건 조치 완료`, not `주간 보고`.
- Optional: `preview` with `"previewDir":"/workspace/out"` writes `/workspace/out/preview.html` (envelope, HTML body, text part) for one quick look; it never has to pass before sending.

## Pictures, attachments, headers

- **Pictures:** in an `htmlFile`, `<img src="images/a.jpg">` relative to that file is attached inline and shown in place; nothing to host. `https://` pictures stay links. Pictures in `srcset` or CSS `url()` are not attached; the harness names them in `warnings`.
- **Attachments:** `"attachment":"/workspace/out/report.pdf"` for one file; `"attachments":"[{\"path\":\"/workspace/out/logo.png\",\"contentId\":\"logo\"},\"https://example.com/guide.pdf\"]"` for several, hosted ones, or a picture you place yourself with `<img src="cid:logo">`. Keys: `path`, `filename`, `contentId`, `contentType`. Resend's limit is 40 MB per mail after Base64.
- **Headers:** `"headers":"{\"List-Unsubscribe\":\"<https://example.com/u>\",\"List-Unsubscribe-Post\":\"List-Unsubscribe=One-Click\"}"`. Add the `-Post` line only when that address accepts a one-click POST; a `<mailto:…>` address needs only the first.

## Personal lists

`bulk.send` sends one mail per person. Give `"recipientsFile":"/workspace/out/list.csv"` (CSV or tab text as Excel saves it, with a header row; JSON; or plain lines such as `kim@example.com,김민수`, whose columns are `{{1}}`, `{{2}}`), or objects in `to`: `"to":"[{\"email\":\"kim@example.com\",\"이름\":\"김민수\"}]"`. The column names become fields in subject, text, HTML and headers: `{{이름}}`, `{{이름|고객}}` with a default for blanks, `{{email}}`. A field inside a web address (`https://example.com/u?name={{이름}}`) is URL-encoded; a header whose field is empty is left out for that person. `"dryRun":true` with `previewDir` shows the first person's mail. With a file, `to` picks rows from it: one row as a test, for example. Someone who got the test is skipped later as `already_sent`.

## Sending

1. Pick the sender per the mode table, then run `send` (single) or `bulk.send` (per-recipient) directly — no per-send approval. Report provider IDs, idempotency keys, `sender_mode`, and any `warnings`; submission is not delivery.
2. Bulk sends one request per person, at most `ratePerSecond` a second (default 8; Resend allows 10 per team unless raised), and waits when Resend answers 429. Repeated and invalid addresses are counted in `warnings`; any CC/BCC is copied onto each message. For more than 100 people `results` lists only `failed` and `unknown`.
3. **To resume, run the same command again**, also after a crash, a timeout, or a corrected list. Everybody already reached is skipped as `already_sent`. Repeat it while `next` is in the report; one run covers about 700 people.
   - `failed`: Resend refused it. Fix the cause (`provider_rejected`, `test_recipient_restricted`, `unauthorized`), then run again.
   - `unknown`: no answer came back and the mail may be out. Running again within 24 hours settles it without a second copy. Later Resend has forgotten its key, so the address is reported as `unknown_expired` and not sent: look it up under Emails in Resend, and only if nothing went out send to it with a new `idempotencyKey`.
   - `not_attempted`: not tried yet.
4. Changing the subject, text, pictures or headers makes it a new mailing that goes to everyone. To send the identical mail again on purpose (a monthly reminder), give a new `idempotencyKey` such as `"reminder-2027-02"`.
5. A single `send` that ends in a timeout or 5xx: run it again unchanged within 24 hours; the same key prevents a second copy. For the same reason an identical mail sent again on purpose within 24 hours needs a new `idempotencyKey`; without one nothing goes out and a warning says so. Never report message bodies, attachment bytes, or keys.
