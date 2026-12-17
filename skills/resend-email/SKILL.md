---
name: resend-email
description: "Use when the user wants email sent through Resend, such as notifications, reports, newsletters, attachments, or per-recipient bulk sends, or a Resend sender connected. For reading a Gmail inbox use google-workspace."
---

# Resend Email

Use only the paired `resend-email` Harness (version 0.1.12). Never construct curl requests.

## Two ways to send

Resend always needs a sender (`from`) and recipients (`to`). Which sender you can use decides who you can reach:

| Mode | `from` | Reaches | When |
|---|---|---|---|
| **Domain** | any address at a domain verified in the user's Resend account (e.g. `notice@example.com`) | anyone | real use |
| **Test** | `onboarding@resend.dev` | only the Resend account owner's own email and test addresses (`delivered@`, `bounced@`, `complained@resend.dev`) | no verified domain yet, or a quick connection check |

Individual sender addresses are never registered; verifying the domain covers every address at it. The Harness checks domain verification before a domain-mode send and skips that check for `onboarding@resend.dev`. `sender.readiness`, `status`, and every send report `sender_mode`. A test-mode send to anyone else fails with `test_recipient_restricted`: tell the user to verify a sending domain in Resend (DNS work happens in Resend; this Harness does not change DNS).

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
3. Report that Resend **accepted** the test for submission; inbox delivery is not confirmed. `onboarding.test` needs a private absolute `--state` path and is idempotent. The state stores only acceptance, message ID, timestamp, sender domain, and a recipient hash. `status --state <path>` reports `installed_but_unconnected`, `connected_not_verified`, or `onboarding_complete`, plus `sender_mode` and `can_send_to_anyone`.

Single send, bulk send, attachments, and any recipient domain are always available. Never ask the owner for send limits, recipient-domain allowlists, or permission toggles.

## Compose

- Start from `templates/transactional-ko.html` and its plain-text twin `transactional-ko.txt`; rules and Korean mail defaults are in `references/compose.md`. Copy both to `/workspace/out/` (`mkdir -p /workspace/out` first) and send both parts with absolute paths: `"htmlFile":"/workspace/out/mail.html","textFile":"/workspace/out/mail.txt"` (relative paths resolve against the harness folder and are rejected). The text part is plain sentences, never Markdown (`**`, `#`, `|` tables).
- `"from":"운영팀 <ops@example.com>"` (a team name the reader knows), and a subject that carries the result: `[운영] 12월 3주차 점검: 가용성 99.97%, 장애 1건 조치 완료`, not `주간 보고`.
- Before every send, run `preview` with `"previewDir":"/workspace/out"`; it writes `/workspace/out/preview.html` (envelope, HTML body, text part). Render it at 600 and 390 px and look: `chromium --headless --screenshot=/workspace/out/p600.png --window-size=600,1400 file:///workspace/out/preview.html`, then `--window-size=390,2400`.

## Sending

1. Pick the sender per the mode table, then run `send` (single) or `bulk.send` (per-recipient) directly — no per-send approval. Report provider IDs, idempotency keys, and `sender_mode`; submission is not delivery.
2. Bulk deduplicates addresses, rejects CC/BCC, bounds rate, and gives each recipient a stable idempotency key; on partial failure retry only the failed recipients with their keys. On 429 wait `retry_after_seconds`; on transport or 5xx errors retry with the same key. `sender_not_ready`, `test_recipient_restricted`, `unauthorized`, and `provider_rejected` need the cause fixed, not a retry. Never report message bodies, attachment bytes, or keys.
