"""English: after a sales call. What was agreed, who does what, one question left."""
from mailkit import Mail

m = Mail("plain", lang="en",
         subject="Pilot from 20 January: what we agreed and what I need from you", preheader="Three decisions, two dates, one open question")
m.text("Hi Marcus,", "Thanks for your time today. Here is what I took away. Tell me if anything looks different from your side.")
m.heading("Agreed")
m.bullets("Your billing team of five runs a **four-week pilot from Wednesday 20 January**.", "We start with 30 of your 140 accounts.", "If month-end closes within a day, we move to an annual contract at the price we discussed.")
m.table(["Next step", "Owner", "By"], [["Send the 30-account spreadsheet", "Marcus", "Fri 8 Jan"], ["Match your invoice layout", "Jian", "Wed 13 Jan"], ["30-minute team training", "Jian", "Tue 19 Jan"]])
m.text("**Still open:** should invoices post to your ledger automatically during the pilot? I will send a one-page comparison by Wednesday so you can ask your finance team.")
m.person("Jian Seo", "Paynote", "+82 2-000-0000", "[jian@example.com](mailto:jian@example.com)")
m.save(from_="Jian Seo <jian@example.com>", to="marcus@example.com")
