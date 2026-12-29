"""English: an order on its way abroad. Tracking, customs, what to do if it does not arrive."""
from mailkit import Mail

m = Mail("clean", lang="en", sender="Daon Store", brand="#0f6b5c",
         subject="Your order D-10517 has left Seoul", preheader="Expected Friday 8 January. Duties are already paid")
m.title("Your order is on its way", label="Order D-10517")
m.progress(["Confirmed", "Packed", "In transit", "Delivered"], at=3)
m.items([("Linen apron", "Navy / 1", "$32.00"), ("Oak cutting board", "Medium / 1", "$27.50")], [("Subtotal", "$59.50"), ("Shipping and duties", "$18.00"), ("Paid", "$77.50")])
m.facts([("Expected", "Friday 8 January"), ("Carrier", "Hanbit Express, 5820-1140-7716"), ("Customs", "Duties are paid. You should not be charged at the door.")])
m.button("Track your parcel", "https://example.com/track/582011407716")
m.text("Nothing by Wednesday 13 January? Reply to this email and we will send a replacement or refund you, whichever you prefer.")
m.footer("Daon Store, Seoul, South Korea", "[help@example.com](mailto:help@example.com)", why="You are receiving this because you placed an order.")
m.save(from_="Daon Store <order@example.com>", to="customer@example.com", replyTo="help@example.com")
