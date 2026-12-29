"""English: an invitation to an online event. What the reader takes home, the time in their zone, one button."""
from mailkit import Mail

m = Mail("bold", lang="en", sender="Paynote", brand="#1b4d8f",
         subject="28 January: how three finance teams halved their invoice errors", preheader="45 minutes online, free. Can't make it? We'll send the recording")
m.title("Cutting invoice\nerrors in half", label="Free webinar, Thursday 28 January", sub="Three finance teams open their own screens and show what they changed.")
m.text("Hello {{name|there}},")
m.event("Webinar: Cutting invoice errors in half", "2027-01-28 17:00", "2027-01-28 17:45", "Online", url="https://example.com/webinar")
m.heading("You will leave with")
m.bullets("the five checks that catch most errors before an invoice goes out", "a spreadsheet that runs them, yours to keep", "answers to your own case in the last 15 minutes")
m.button("Save my seat", "https://example.com/webinar?c={{customer_id}}")
m.text("Can't join live? Register anyway and the recording arrives the next morning.")
m.person("Mina Cho", "Head of Finance Ops, Paynote")
m.footer("Paynote, 00 Achasan-ro, Seongdong-gu, Seoul, South Korea", why="You are receiving this because you agreed to hear about our events.", unsubscribe="mailto:events@example.com?subject=unsubscribe")
m.save(from_="Paynote Events <events@example.com>", recipientsFile="/workspace/out/customers.csv")
