"""Invented operating history for BagLoop.

The patterns below are NEVER written into a prompt or into the rules. The agent
can only find them by recalling these records from Hindsight. That is what makes
the memory-off and memory-on answers differ.

Planted patterns:
  1. Green Valley: bags arrive food-stained, so very few are resellable.
  2. Sunrise Residency: clean bags, and Sunday pickups yield the most.
  3. Sharma Bakery: refuses bags printed with a delivery-app logo.
  4. Krishna Boutique: pays the most, but only for medium bags.
  5. Lakshmi Vegetables: buys anything, but pays the least.
"""

SOCIETIES = [
    {"name": "Sunrise Residency", "flats": 180, "bags_waiting": 420},
    {"name": "Green Valley Apartments", "flats": 240, "bags_waiting": 510},
    {"name": "Lake View Enclave", "flats": 120, "bags_waiting": 260},
    {"name": "Mehdipatnam Heights", "flats": 90, "bags_waiting": 150},
]

SHOPS = [
    {"name": "Sharma Bakery", "wants": "small and medium bags"},
    {"name": "Krishna Boutique", "wants": "medium bags with handles"},
    {"name": "Lakshmi Vegetables", "wants": "any size"},
    {"name": "New Modern Kirana", "wants": "large bags"},
]

THIS_WEEK = {
    "week_of": "Monday 21 December 2026",
    "pickup_slots": 3,
    "note": "Three pickup slots this week. Four societies are waiting. Decide where to go and who buys what.",
}

PAST_RECORDS = [
    # --- Green Valley: stained bags, poor yield ---
    "Pickup on 12 October 2026 from Green Valley Apartments: 480 bags collected, only 140 passed inspection as resellable. 340 were oil-stained or wet from food delivery orders and went to scrap at Rs 20 per kg.",
    "Pickup on 26 October 2026 from Green Valley Apartments: 505 bags collected, 160 resellable, 345 stained and scrapped. Sorting took the collector 3 hours, the longest of any society this month.",
    "Pickup on 9 November 2026 from Green Valley Apartments: 520 bags collected, 145 resellable. Collector Ramesh noted again that most Green Valley bags carry food containers, so they come back greasy.",
    "Note from 9 November 2026: Green Valley Apartments has the highest bag count of any society but the lowest share of resellable bags, around 29 percent across three pickups.",

    # --- Sunrise Residency: clean, Sundays best ---
    "Pickup on 13 October 2026 from Sunrise Residency: 300 bags collected, 250 passed inspection. Residents had folded and stacked them in the society collection bin.",
    "Pickup on 20 October 2026 from Sunrise Residency on a Sunday: 410 bags collected, 340 resellable. Sunday pickups at Sunrise bring roughly a third more bags than weekday pickups because residents are at home.",
    "Pickup on 27 October 2026 from Sunrise Residency on a Wednesday: 240 bags collected, 200 resellable. Noticeably fewer bags than the Sunday pickup the week before.",
    "Pickup on 17 November 2026 from Sunrise Residency on a Sunday: 430 bags collected, 355 resellable, 82 percent yield. Best yield of any society so far.",

    # --- Lake View: steady and average ---
    "Pickup on 19 October 2026 from Lake View Enclave: 240 bags collected, 150 resellable, 62 percent yield. Mostly medium bags.",
    "Pickup on 16 November 2026 from Lake View Enclave: 255 bags collected, 160 resellable. Lake View gives a high share of medium bags with intact handles.",

    # --- Mehdipatnam Heights: small but clean ---
    "Pickup on 2 November 2026 from Mehdipatnam Heights: 140 bags collected, 95 resellable. Small society, but the bags are clean. Travel time was 40 minutes each way, the longest trip of the week.",

    # --- Sharma Bakery: refuses printed bags ---
    "Sale on 14 October 2026: offered Sharma Bakery 120 bags, of which 70 were printed with a quick-commerce delivery logo. The owner accepted the 50 plain bags at Rs 3 each and refused all 70 printed ones.",
    "Sale on 28 October 2026: offered Sharma Bakery 90 printed bags. Rejected again. The owner said customers should not see another company's logo on a bakery purchase, and that printed bags look used.",
    "Sale on 11 November 2026: offered Sharma Bakery 140 plain brown bags, all 140 accepted at Rs 3 each, paid the same day. Sharma Bakery has accepted every plain bag offered and refused every printed one.",
    "Note from 11 November 2026: Sharma Bakery buys plain brown bags only. Sending printed bags there wastes a trip and the bags come back.",

    # --- Krishna Boutique: medium only, pays best ---
    "Sale on 15 October 2026: offered Krishna Boutique 100 bags in mixed sizes. The owner took the 60 medium bags at Rs 4 each and returned the 25 small and 15 large ones as unusable for clothing.",
    "Sale on 29 October 2026: offered Krishna Boutique 80 medium bags, all accepted at Rs 4 each. Highest price paid by any buyer so far.",
    "Sale on 18 November 2026: offered Krishna Boutique 40 small bags alongside 50 medium. The 50 medium were accepted at Rs 4, the 40 small refused. Krishna Boutique takes medium bags only, printed or plain.",

    # --- Lakshmi Vegetables: takes anything, pays least ---
    "Sale on 16 October 2026: offered Lakshmi Vegetables 200 mixed bags including stained ones. All 200 accepted at Rs 2 each. The owner does not mind logos or light marks.",
    "Sale on 30 October 2026: offered Lakshmi Vegetables 180 mixed bags, all accepted at Rs 2 each, paid on the spot.",
    "Note from 30 October 2026: Lakshmi Vegetables is the reliable buyer for anything other buyers refuse, but at Rs 2 it is the lowest price. Use it for leftovers, not for medium bags that Krishna Boutique would pay Rs 4 for.",

    # --- New Modern Kirana: large bags, slow payer ---
    "Sale on 17 October 2026: offered New Modern Kirana 90 large bags, 90 accepted at Rs 3 each, but payment arrived 11 days later.",
    "Sale on 19 November 2026: offered New Modern Kirana 70 large bags, accepted at Rs 3 each, payment took 9 days. New Modern Kirana is the only steady buyer for large bags but pays late.",

    # --- Costs and economics ---
    "Cost record for October 2026: each pickup trip costs about Rs 600 in transport and Rs 700 for the collector and sorting, so a trip needs about Rs 1,300 of sales to break even.",
    "Cost record for November 2026: a pickup that yields fewer than about 430 resellable bags does not cover its own trip cost at an average price of Rs 3 per bag.",
    "Note from 20 November 2026: scrap kraft paper fetched Rs 20 per kg this month. At roughly 40 grams a bag, a scrapped bag earns under Rs 1, against Rs 3 to Rs 4 for a resold bag.",
]
