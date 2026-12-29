# Sending the newsletter

## With resend-email

```text
send       {"from":"한결여객 총무팀 <news@example.com>","to":"me@example.com","replyTo":"chongmu@example.com","subject":"[첫차 12월호] …","htmlFile":"/workspace/mynews/out/2027-01/newsletter.html","textFile":"/workspace/mynews/out/2027-01/newsletter.txt"}
bulk.send  {…same, without to…, "recipientsFile":"/workspace/mynews/list.csv"}
```

- Paths are absolute. Always give both `htmlFile` and `textFile`. The preheader is already inside the HTML.
- `send` with several addresses shows them to each other. For a list use `bulk.send`: one mail each, paced for Resend's rate limit.
- Names: columns of the list become fields. Write `{{이름|고객}}님` in the subject or text; the part after `|` is used when the cell is empty.
- To try it on one person first, add `"to":"me@example.com"`; with a list file, `to` picks that row.

## Pictures

| Way | Works | When |
|---|---|---|
| **Inside the mail, with resend-email** | the kit's `images/` files next to `newsletter.html` are attached and shown in place, nothing to host | staff mail and lists up to a few hundred |
| **Hosted** `https://` address (`image_base`) | lighter mail; some company mail asks before loading | lists over about 700 people, or a mailing service |
| **`newsletter.eml`** | shows at once: classic Outlook for Windows opens the file as a new draft, Apple Mail as a message to redirect or send again | a person sends from their own mailbox |
| `data:` in the HTML | Gmail does not show it | never |

To host: upload the `images/` folder somewhere public and permanent (the company's homepage, shop admin or CDN, a public GitHub repository or Pages with the `github` skill), then `Mail(…, image_base="https://cdn.example.com/2027-01")` and run again. File names stay the same. Not Google Drive, Notion, chat links or a quick tunnel: those addresses expire or ask for a sign-in, and the mail stays in inboxes for years.

No place to host: send `newsletter.html` as it is with resend-email. (google-workspace still needs hosted pictures.)

## Mail to customers in Korea

For advertising mail (정보통신망법 제50조):
- people agreed to receive it; the subject starts with `(광고)`
- the footer names the sender with address, phone and mail, and a free, easy way out: `unsubscribe="hello@example.com"` or a link. Take people off the list at once and confirm it to them within 14 days.

News to staff, receipts and service notices that sell nothing do not need this.

For mail to customers add the unsubscribe button Gmail shows beside the sender: `"headers":"{\"List-Unsubscribe\":\"<mailto:hello@example.com?subject=unsubscribe>\"}"`. With a web address that accepts a one-click POST, use `<https://…>` and add `\"List-Unsubscribe-Post\":\"List-Unsubscribe=One-Click\"`; Gmail and Yahoo require that from senders of more than 5,000 mails a day to their users. A personal link can come from the list: `<{{수신거부|mailto:hello@example.com?subject=unsubscribe}}>`; the part after `|` is used for people without one. With resend-email, keep the people who opted out in a file and pass it as `excludeFile`; or use a mailing service (Stibee, Mailchimp, Resend Broadcasts) for large marketing lists: paste the HTML there and use its own unsubscribe tag.

Through Gmail, the `google-workspace` skill takes `compose.html`, `compose.text` and `compose.headers` (the same `List-Unsubscribe`).
