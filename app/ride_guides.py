"""Single source for visible, indexable ride planning pages."""
from dataclasses import dataclass

from app.ride_terms import (
    BUSINESS, CAPACITY, COAST, EXTRAS, LAX, ONT, POLICY, PRICING, RULES,
    SEAT_FEE, SEAT_STOCK, SEATS, SNA, TRIP,
)


@dataclass(frozen=True)
class Guide:
    label: str
    title: str
    heading: str
    summary: str
    chinese: str
    photo: str
    alt: str
    questions: tuple[tuple[str, str], ...]
    example: str


GUIDES = {
    "/family-airport-transfers": Guide(
        "Family airport rides",
        "Los Angeles Family Airport Transfers with Luggage | Jason-LA",
        "Will our bags and stroller fit?",
        "I drive a Toyota RAV4 Hybrid for private family airport transfers in Los Angeles. "
        "Send me your packing list before you book and I’ll check the space.",
        "家庭接送机建议 1–3 位乘客。请告诉我箱子大小和婴儿车折叠后的尺寸，我会提前核对空间。",
        "family-stroller-luggage",
        "A folded stroller packed with suitcases and a backpack in Jason’s RAV4",
        (
            ("What fit on this ride?",
             "In the photo, I laid the folded stroller across the bags. Its wheels took up space above "
             "a suitcase. A different stroller can change the whole arrangement, even with the same number of bags."),
            ("What should I measure?",
             "Count everyone, including children. List checked bags separately from carry-ons. "
             "For a stroller, send the folded length, width and height including the wheels, in inches or centimeters."),
            ("Which airports do you serve?",
             "I take advance requests for Los Angeles (LAX), John Wayne (SNA), Ontario (ONT), "
             "Long Beach (LGB) and Hollywood Burbank (BUR). Send your flight number and hotel area "
             "so I can check your arrival and return dates separately."),
        ),
        "We’re flying into LAX on [date] at [time]. Two adults and one child, two checked bags, "
        "one backpack and a folded stroller [dimensions]. Can you check the fit for our ride to Anaheim?",
    ),
    "/disneyland-airport-transfers": Guide(
        "Disneyland & Anaheim",
        "LAX, SNA or ONT to Disneyland Hotels | Private Anaheim Rides | Jason-LA",
        "From the airport to your Anaheim hotel",
        "I offer private transfers from LAX, SNA and ONT to hotels near Disneyland. "
        "Flying home from a different airport? Send both flights in one message.",
        "迪士尼周边酒店接送，抵达和返程可以选择不同机场。多段行程可一起发给我，逐段确认。",
        "westin-anaheim-rav4-p42",
        "Jason’s RAV4 at the entrance to The Westin Anaheim Resort",
        (
            ("Can I arrive at SNA and leave from LAX?",
             "Yes, you can ask for both rides together. I’ve driven from John Wayne Airport (SNA) "
             "to The Westin Anaheim Resort and from the hotel to LAX. Give me each flight’s local date "
             "and time. I’ll check my schedule for each leg."),
            ("What if we change hotels?",
             "List the hotel transfer on its own line between the airport rides. Include your preferred "
             "pickup time and any extra stops. I’ll confirm the fare and availability for each ride."),
            ("Where should we meet?",
             "Share your flight number and the full hotel name. Several hotels have similar names. "
             "I’ll confirm a meeting point with you for the specific airport or hotel."),
        ),
        "[Date] SNA arrival [flight and time] to The Westin Anaheim Resort. [Date] hotel to LAX "
        "for [departure time]. Two adults, one child, two suitcases and one stroller. Are both rides available?",
    ),
    SEATS: Guide(
        "Child seats & boosters",
        "Los Angeles Airport Rides with a Child Car Seat or Booster | Jason-LA",
        "Can I request a child seat for our ride?",
        SEAT_FEE + " Tell me what you need for both the airport pickup and the return.",
        "一张可后向或前向使用的儿童座椅，另有一个增高垫。需提前逐程确认，不另收费。照片为空车后排。",
        "02-rear-seats",
        "Rear passenger seats in Jason’s Toyota RAV4",
        (
            ("Which seats can I request?", SEAT_STOCK),
            ("Can we bring our own seat?",
             "Let me know which seats you’ll bring and which you’d like me to provide. "
             "If you need a rear-facing seat, forward-facing seat or booster, say which one so I can check availability."),
            ("What if we need two seats?",
             "List both requests separately, along with the total passenger count and luggage. "
             "I can’t promise two full car seats. Tell me if you’re bringing a second one so we can check the space."),
            ("Do I need to send documents?",
             "No. Start with the seat type and your trip details. Leave out children’s names, "
             "birth dates, identification documents and booking codes."),
        ),
        "We’re traveling from ONT to a hotel near Disneyland on [date]. We need one [seat type] "
        "and have [bags] plus a stroller. Can you confirm the seat and luggage space for both directions?",
    ),
    PRICING: Guide(
        "Fares by route", "Private Airport Transfer Prices | LAX, ONT & SNA | Jason-LA",
        "What will the ride cost?",
        "Compare one-way airport rides to Anaheim, Disneyland, Irvine and Rowland Heights. "
        "Send the hotel name and date for a written total, including gratuity.",
        "美元单程参考价，按车计费。最终确认价含小费。标注 Ask Jason 的路线需单独询价。",
        "westin-anaheim-rav4-p42", "The RAV4 at the entrance to The Westin Anaheim Resort",
        (
            ("What else should I budget for?", EXTRAS),
            ("Do you charge for child seats?", SEAT_FEE),
            ("What if I need several rides?", RULES["same_driver"]),
        ),
        "Two adults, two checked bags. ONT to our Anaheim hotel on [date] at [time], back to ONT on [date]. "
        "Can you confirm both totals and the waiting terms?",
    ),
    SNA: Guide(
        "SNA to Anaheim", "SNA to The Westin Anaheim Resort & Disneyland Hotels | Jason-LA",
        "John Wayne Airport to your Anaheim hotel",
        "Landing at John Wayne Airport (SNA) with a stroller? I can check the luggage space, "
        "child seat and pickup plan for your Anaheim hotel before you fly.",
        "橙县约翰韦恩机场接机到迪士尼周边酒店。请提供酒店全名、航班和推车折叠尺寸，提前确认总价。",
        "westin-anaheim-rav4-p42", "Jason’s RAV4 at The Westin Anaheim Resort on a hotel transfer",
        (
            ("What did a Westin transfer look like?",
             "I drove a family from SNA to The Westin Anaheim Resort. They had a folded stroller as well as bags. "
             "Their flight home left from LAX, so we planned that hotel pickup separately."),
            ("When should we meet after landing?",
             "Share the flight number and let me know if you’re waiting for a gate-checked stroller or checked bags. "
             "We’ll agree on a meeting point for your flight before pickup."),
            ("Can we go straight to Disneyland?",
             "Tell me whether you want the hotel entrance or a park drop-off. If you have luggage, "
             "check whether your hotel can hold it before check-in and include that stop in your request."),
        ),
        "We land at SNA on [date, time, flight] and are staying at The Westin Anaheim Resort. "
        "Two adults, one child, [seat type], [bags] and a stroller [folded size]. Can you confirm the total?",
    ),
    ONT: Guide(
        "ONT to Disneyland", "Ontario Airport (ONT) to Disneyland & Anaheim Hotels | Jason-LA",
        "Ontario Airport to Disneyland",
        "I drive private transfers from Ontario International Airport (ONT) in Southern California "
        "to Anaheim hotels near Disneyland. Send your return flight too if you’d like me to drive both ways.",
        "南加州安大略机场往返迪士尼和 Anaheim 酒店。返程请写明航班起飞时间，往返分别确认。",
        "ont-terminal2-baggage-claim-p42", "Baggage claim at Ontario International Airport, Terminal 2",
        (
            ("Where do we meet at ONT?",
             "Send the airline and flight number first. We’ll confirm the terminal and meeting point together. "
             "The Terminal 2 photo is one example. Your pickup depends on your flight."),
            ("Can you take us back to a different airport?",
             "Yes, request the return separately. For an early hotel departure, give me your flight time, "
             "preferred airport arrival time and the entrance you’ll use with your bags."),
            ("What if we have a stroller and three suitcases?",
             "Send the suitcase sizes and the folded dimensions including wheels. I’ll check the space "
             "with the requested seating arrangement before agreeing to the ride."),
        ),
        "ONT arrival [date, flight, time] to [hotel name] near Disneyland. [Travelers, bags, stroller, seat]. "
        "Return to [airport] on [date] for a [time] flight. Can you drive both legs?",
    ),
    LAX: Guide(
        "LAX to Anaheim", "LAX to Anaheim Hotels & Disneyland | Private SUV Transfers | Jason-LA",
        "LAX to Anaheim and back",
        "I drive private rides between Los Angeles International Airport (LAX) and Anaheim hotels near Disneyland. "
        "You can request a pickup, a return ride or both.",
        "洛杉矶国际机场往返 Anaheim 酒店。请区分落地、出发及希望抵达机场的时间。夜间和节假日逐程确认。",
        "lax-terminal-7-pickup-p42", "A nighttime view of the roadway at LAX Terminal 7",
        (
            ("What if we land late at night?",
             "Use the local arrival date, especially after midnight. Send the flight number and tell me about "
             "checked bags or an international arrival. We’ll agree on the meeting point and waiting terms."),
            ("How do we plan our hotel departure?",
             "I’ve driven from The Westin Anaheim Resort to LAX. For your ride, tell me when you want to arrive "
             "at the airport and whether you need an extra stop. I’ll check the pickup time and fare with you."),
            ("Can you take four of us with luggage?", CAPACITY),
        ),
        "LAX [arrival date, time and flight] to [Anaheim hotel]. Return on [date], aiming to be at LAX by [time]. "
        "We have [bag sizes] and [number of guests]. What would each direction cost?",
    ),
    COAST: Guide(
        "LAX to Monarch Beach", "LAX to Waldorf Astoria Monarch Beach, Dana Point | Jason-LA",
        "From LAX to Monarch Beach",
        "Traveling as a couple to Waldorf Astoria Monarch Beach in Dana Point? "
        "I can check a private airport transfer in my Toyota RAV4 Hybrid and a separate return to LAX.",
        "洛杉矶机场往返 Dana Point 的 Monarch Beach 度假酒店。请确认酒店入口和航班，往返单独报价。",
        "lax-terminal-7-pickup-p42", "The roadway outside Terminal 7 at Los Angeles International Airport",
        (
            ("Where will we meet after landing?",
             "I track the flight number you send me. We’ll agree in writing on a meeting point and waiting terms "
             "for your arrival. If you need help inside the terminal, ask what’s possible before booking."),
            ("Will golf clubs fit with two checked bags?",
             "Measure the travel case including wheels and send the length of your longest item. "
             "I’ll check it against your suitcase sizes and how many passenger seats you need."),
            ("What if we start in Anaheim instead?",
             "Tell me the first hotel, your checkout time and whether you plan to stop on the way to Dana Point. "
             "I’ll quote the hotel transfer separately from your ride to LAX."),
        ),
        "We’re flying into LAX on [date, flight, time] for Waldorf Astoria Monarch Beach. "
        "Two guests with [bag dimensions]. Return [date and target airport arrival]. What is the total each way?",
    ),
    TRIP: Guide(
        "Anaheim & Dana Point", "Same Driver for SNA, Anaheim, Dana Point and LAX | Jason-LA",
        "One driver for three vacation rides",
        "Planning Disneyland followed by a beach stay? Ask me to drive from SNA to Anaheim, "
        "between hotels in Anaheim and Dana Point, and back to LAX.",
        "三段度假路线示例。可一次提交，由 Jason 逐段确认时间、车费和座椅。没有固定套餐价。",
        "westin-anaheim-evening-p42", "Evening lights at the entrance to The Westin Anaheim Resort",
        (
            ("Can we have the same driver for all three rides?", RULES["same_driver"]),
            ("What about the day we switch hotels?",
             "For a transfer from The Westin Anaheim Resort to Waldorf Astoria Monarch Beach in Dana Point, "
             "include checkout time and the earliest time your next hotel can receive luggage. "
             "List any lunch stop separately so I can check the added time."),
            ("Can we request just the last ride?",
             "Yes. For Monarch Beach to LAX, share your resort pickup entrance, departure date and target "
             "airport arrival time. The three stops are a planning example. There’s no fixed package price."),
        ),
        "Day 1, SNA to The Westin Anaheim Resort. Day 4, Anaheim to Monarch Beach. Day 7, Dana Point to LAX. "
        "Dates and times [list]. Same group and bags [details]. Which rides can you confirm, and at what price?",
    ),
    "/seven-day-family-itinerary": Guide(
        "A week with kids", "7-Day Family Ride Plan | Disneyland, Universal & Laguna Beach | Jason-LA",
        "A week in Southern California with kids",
        "Here’s how I’d lay out a seven-day family trip. Send just the rides you need, "
        "even if you only want help on arrival and departure days.",
        "七天家庭行程示例，可只预约其中几段。每段单独报价，不含门票、住宿或全天候用车。",
        "family-stroller-luggage", "A folded stroller and packed bags in the RAV4 cargo area",
        (
            ("Days 1–3 · Anaheim",
             "Start with SNA to your Anaheim hotel. Keep day two for Disneyland and day three flexible. "
             "If you can walk from your hotel, skip the park transfer."),
            ("Days 4–5 · Universal and a rest day",
             "For Universal Studios Hollywood, request the outbound ride and the evening pickup separately. "
             "Share a time for each. Leave the next day open for the pool."),
            ("Days 6–7 · The coast and the airport",
             "For Laguna Beach or a Dana Point hotel, mention if your bags are traveling with you. "
             "List the last ride to LAX separately. I’ll check the seat request again for every date."),
            ("Is the SUV reserved for the whole week?",
             "Only the rides we confirm are reserved. This sample covers transportation planning only. "
             "Arrange hotels and park tickets separately."),
        ),
        "Here are our dates [list]. Please check the two airport rides and a round trip to Universal. "
        "We need [seat type] on each ride. We’ll bring luggage only on the airport rides.",
    ),
    "/senior-airport-transfers": Guide(
        "Traveling with a parent", "Private Airport Rides for Seniors & Companions | Los Angeles | Jason-LA",
        "Planning a ride for a parent?",
        "I can help with bags and coordinate pickup in English or Mandarin. "
        "This private SUV ride is for guests who can get into and out of a regular car seat on their own.",
        "可协助搬行李，乘客需能自行上下车。经乘客同意，可与家属约好上车和抵达通知。不提供医疗转运。",
        "02-rear-seats", "The rear passenger seats of Jason’s Toyota RAV4",
        (
            ("Can my parent travel with a companion?",
             "Yes. Count the companion as a passenger. If the step into an SUV may be difficult, "
             "ask me about the vehicle before booking. I don’t provide lifting, medical transfers or rides seated in a wheelchair."),
            ("What if we’ve arranged airport wheelchair assistance?",
             "Arrange terminal assistance directly with the airline. Tell me where that assistance will end "
             "so we can agree on a vehicle meeting point. For a folding aid, send its folded dimensions with your bag list."),
            ("Can you let me know when they arrive?",
             "With the traveler’s permission we can agree in advance on a pickup or arrival message to a family member. "
             "Leave medical information and identity documents out of your request."),
        ),
        "My parent and I will be at [airport] on [date, flight]. We can both get into an SUV independently. "
        "We have [bags]. Can we agree on a meeting point and a family check-in?",
    ),
    BUSINESS: Guide(
        "Business rides to Irvine", "SNA & LAX to Irvine | Business Airport Transfers | Jason-LA",
        "Your airport ride to Irvine",
        "Traveling alone or with a colleague? I drive from John Wayne Airport (SNA) and LAX "
        "to Irvine offices and hotels by advance appointment.",
        "商务接送请注明办公楼入口、期望到达时间及收据要求。可一次提交多个日期，每次单独确认。",
        "04-rav4-exterior-p42", "Jason’s Toyota RAV4 Hybrid on an airport trip",
        (
            ("Can we stop at the hotel before the office?",
             "Include the hotel and the office entrance in order, plus the time you expect to spend at the hotel. "
             "A two-stop ride needs its own written quote."),
            ("Can I request the same driver each week?",
             "Send a list of travel dates with local times. I’ll tell you which ones I can drive. "
             "One confirmed date doesn’t reserve future weeks."),
            ("What if my company needs a receipt?",
             "Tell me the required receipt format before booking so I can confirm whether I can provide it. "
             "Keep company account numbers, card details and internal travel documents out of the request."),
        ),
        "SNA to [Irvine office area] on [date, flight]. One passenger and a carry-on. "
        "I need to arrive by [time]. Can you confirm availability, total fare and receipt format?",
    ),
    POLICY: Guide(
        "Delays & cancellations", "Flight Delays, Waiting and Cancellation Policy | Jason-LA",
        "If your travel plans change",
        "Keep my confirmation message for the pickup details. If your plans change, "
        "reply in the same conversation as soon as you can.",
        "免费等待时长及超时费用按行程提前书面确认，无统一标准。请尽早联系改期或取消，条件逐单确认。"
        "若我无法出车会尽快通知，不保证有替代司机。",
        "lax-terminal-7-pickup-p42", "Nighttime traffic outside Terminal 7 at LAX",
        (
            ("What if my flight is delayed?", RULES["flight_changes"]),
            ("How long will you wait?", RULES["waiting"]),
            ("How can I change or cancel a ride?", RULES["changes_and_cancellations"]),
            ("What if Jason cannot drive?", RULES["driver_unavailable"]),
            ("What if our group grows?", CAPACITY),
        ),
        "My flight has changed to [flight, new local date and time]. Can you still make the pickup? "
        "Please confirm the meeting point, waiting terms and any fare change.",
    ),
}
