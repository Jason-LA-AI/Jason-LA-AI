"""Reviewed public ride terms. Do not access bookings, settings or the live quote endpoint."""
from typing import TypedDict

PRICING = "/airport-transfer-pricing"
POLICY = "/ride-policies"
TRIP = "/anaheim-dana-point-airport-transfers"
COAST = "/lax-to-dana-point-monarch-beach"
SNA = "/sna-to-anaheim-hotels"
ONT = "/ont-to-disneyland"
LAX = "/lax-to-anaheim-hotels"
BUSINESS = "/irvine-business-airport-transfers"
SEATS = "/airport-car-seats"

SEAT_FEE = "A child seat or booster costs $0 extra when requested and confirmed in advance."
SEAT_STOCK = (
    "I have one convertible car seat (rear-facing or forward-facing) and one booster. "
    "The convertible is a single seat. Ask about availability for each ride."
)
CAPACITY = (
    "Count children as passengers. A party of four needs a seating and luggage check. "
    "I cannot take five or more passengers in this SUV."
)
FARE_NOTE = (
    "One-way estimates in USD per vehicle for two guests with two large bags, based on city or landmark estimates. "
    "The confirmed fare includes gratuity. Your exact address, stops, late hours or holiday date may change the fare."
)
EXTRAS = (
    "Before booking, I’ll confirm the total in writing, including how any taxes, airport fees, parking, "
    "tolls and extra stops apply. Check the waiting terms for your ride, too."
)
RULES = {
    "flight_changes": "I track your flight. Message me about a delay, diversion or new flight number "
                      "so I can check the new time and confirm where to meet. A new time depends on availability.",
    "waiting": "We agree in writing before booking on when waiting starts, what wait is included and any overtime fee. "
               "There is no standard free waiting period or overtime rate.",
    "changes_and_cancellations": "Contact me as early as possible. I confirm rescheduling and cancellation terms "
                                 "in writing for each ride. A new date needs my confirmation.",
    "driver_unavailable": "If I can’t drive, I’ll notify you as soon as possible. A replacement driver is not guaranteed.",
    "same_driver": "I’m Jason, the owner-driver. I drive each leg I confirm. Send all dates together. "
                   "Each leg needs separate confirmation of availability and fare.",
}


class Route(TypedDict):
    origin: str
    destination: str
    minimum_usd: int | None
    maximum_usd: int | None
    status: str
    display: str
    guide_path: str


def _route(origin: str, destination: str, page: str, bounds: tuple[int, int] | None = None) -> Route:
    return {
        "origin": origin, "destination": destination, "guide_path": page,
        "minimum_usd": bounds[0] if bounds else None, "maximum_usd": bounds[1] if bounds else None,
        "status": "estimate" if bounds else "manual_quote",
        "display": f"${bounds[0]}–${bounds[1]}" if bounds else "Ask Jason",
    }


# Directional snapshots, verified against the unmodified customer response in test_phase4.py.
# Missing bounds mean manual confirmation. Never infer them from tips or a reverse leg.
ROUTES = [
    _route("SNA", "Anaheim", SNA),
    _route("ONT", "Disneyland", ONT, (90, 110)),
    _route("Disneyland", "ONT", ONT, (90, 110)),
    _route("ONT", "Anaheim", ONT, (90, 110)),
    _route("Anaheim", "ONT", ONT, (90, 110)),
    _route("LAX", "Anaheim", LAX, (100, 120)),
    _route("Anaheim", "LAX", LAX, (100, 120)),
    _route("Anaheim", "Dana Point", TRIP),
    _route("LAX", "Dana Point", COAST),
    _route("Dana Point", "LAX", COAST),
    _route("LAX", "Irvine", BUSINESS, (125, 155)),
    _route("SNA", "Irvine", BUSINESS),
    _route("LAX", "Rowland Heights", PRICING, (95, 115)),
]


def routes_for(path: str) -> list[Route]:
    if path == PRICING:
        return ROUTES
    if path == TRIP:
        return [r for r in ROUTES if r["guide_path"] in (SNA, TRIP)
                or (r["origin"], r["destination"]) == ("Dana Point", "LAX")]
    return [r for r in ROUTES if r["guide_path"] == path]


def route_lines(rows: list[Route]) -> str:
    return "\n".join(f"- {r['origin']} → {r['destination']}: "
                     + (r["display"] + " estimate" if r["status"] == "estimate" else "written quote required")
                     for r in rows)
