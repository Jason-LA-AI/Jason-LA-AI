"""Single source for visible, indexable ride planning pages."""
from dataclasses import dataclass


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
        "westin-anaheim-rav4",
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
    "/airport-car-seats": Guide(
        "Child seats & boosters",
        "Los Angeles Airport Rides with a Child Car Seat or Booster | Jason-LA",
        "Can I request a child seat for our ride?",
        "Yes. Ask about a child car seat or booster when planning your Los Angeles airport ride. "
        "I’ll check the available seat and vehicle space before confirming.",
        "儿童座椅或增高垫需提前确认。请说明需要几张、座椅类型、乘客人数和行李情况。",
        "02-rear-seats",
        "Rear passenger seats in Jason’s Toyota RAV4",
        (
            ("Can we bring our own seat?",
             "Let me know which seats you’ll bring and which you’d like me to provide. "
             "If you need a rear-facing seat, forward-facing seat or booster, say which one so I can check availability."),
            ("What if we need two seats?",
             "List both requests separately, along with the total passenger count and luggage. "
             "I’ll check the seating arrangement for your trip. A second seat is never guaranteed by an online estimate."),
            ("Do I need to send documents?",
             "No. Start with the seat type and your trip details. Leave out children’s names, "
             "birth dates, identification documents and booking codes."),
        ),
        "We’re traveling from ONT to a hotel near Disneyland on [date]. We need one [seat type] "
        "and have [bags] plus a stroller. Can you confirm the seat and luggage space for both directions?",
    ),
}
