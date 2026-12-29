"""English: an incident is over. What happened, what it cost the reader, what changes. Send within one business day."""
from mailkit import Mail

m = Mail("alert", lang="en", sender="Paynote", status="Resolved", tone="good",
         subject="[Resolved] Card payments were delayed for 78 minutes on 29 December", preheader="No payment data was lost. Duplicate charges were reversed the same day")
m.title("Card payments are back to normal", label="29 December 2026, 13:22 to 14:40 KST", sub="One of two servers connecting us to card networks stopped, and traffic did not move to the other one.")
m.figures(("78 min", "duration"), ("2,140", "payments delayed"), ("37", "charged twice, all reversed"))
m.timeline([("13:22", "Approvals slow down"), ("13:30", "First notice sent"), ("13:51", "Failed server found"), ("14:10", "70% of payments recovered"), ("14:40", "**All payments normal**")], title="What happened")
m.heading("What we are changing")
m.bullets("Traffic now moves to the healthy server within 10 seconds. Tested on 30 December.", "Status emails will go out within 5 minutes instead of 8.", "We will run this failure as a drill every quarter.")
m.note("You do not need to do anything. If a customer reports a duplicate charge that is still visible after 5 January, reply with the order number.", "good", "For you")
m.button("Read the full report", "https://status.example.com/2026-12-29")
m.footer("Paynote incident team, +82 2-000-0000 (24 hours)", why="Sent to the incident contacts of every affected account.")
m.save(from_="Paynote Incidents <incident@example.com>", recipientsFile="/workspace/out/contacts.csv")
