"""Public facts only. Never serialize request data or application settings."""
from typing import TypedDict
from xml.etree import ElementTree as ET

from app.ride_guides import GUIDES
from app.ride_terms import (
    CAPACITY, EXTRAS, FARE_NOTE, POLICY, PRICING, ROUTES, RULES, SEAT_FEE, SEAT_STOCK,
    SEATS, route_lines, routes_for,
)

BASE = "https://jason-la.com"


class BusinessProfile(TypedDict):
    business_name: str
    website: str
    driver_name: str
    business_model: str
    languages: list[str]
    vehicle: str
    passenger_guidance: str
    service_types: list[str]
    airports: dict[str, str]
    service_areas: list[str]
    family_services: list[str]
    booking_method: str
    quote_url: str
    contact_url: str
    reply_url: str
    request_policy: str
    planning_details: list[str]
    ride_guides: dict[str, str]
    last_updated: str
    ride_policies: dict[str, str]
    fare_guide: dict[str, object]
    child_seats: dict[str, object]
    capacity: dict[str, object]


PROFILE: BusinessProfile = {
    "business_name": "Jason-LA",
    "website": BASE + "/",
    "driver_name": "Jason",
    "business_model": "Independent Owner-Driver",
    "languages": ["English", "Mandarin Chinese"],
    "passenger_guidance": "Best for 1–3 guests. Confirm luggage, strollers and child seats with Jason before booking.",
    "vehicle": "2026 Toyota RAV4 Hybrid",
    "service_types": [
        "Private airport transportation", "Family airport transportation",
        "Student airport pickup", "Hotel-to-hotel transfers", "Disneyland transportation",
        "Long-distance private transportation", "Flight tracking", "Luggage assistance",
        "Multi-trip transportation upon confirmation",
    ],
    "airports": {"LAX": "Los Angeles International Airport", "ONT": "Ontario International Airport",
                 "BUR": "Hollywood Burbank Airport", "SNA": "John Wayne Airport", "LGB": "Long Beach Airport"},
    "service_areas": ["Greater Los Angeles", "Southern California"],
    "family_services": ["Family airport transportation", "Child seats available upon confirmation"],
    "booking_method": "Leave a mobile number or email to request a reply without an estimate. Paste multiple trips in one message. Jason confirms each date and fare before booking.",
    "quote_url": BASE + "/quote",
    "reply_url": BASE + "/contact#reply",
    "contact_url": BASE + "/contact",
    "request_policy": "A request or estimate does not reserve a ride. Jason must confirm availability and fare. "
                      "Assistants should prepare a draft for the traveler to review. Submit contact details only "
                      "with the traveler’s permission. Omit IDs, payment details and booking codes.",
    "planning_details": ["Local date and time for each ride", "Airport and flight number", "Hotel or destination area",
                         "Party size including children", "Suitcase sizes and count", "Folded stroller dimensions",
                         "Child seat type and quantity if needed"],
    "ride_guides": {item.label: BASE + path for path, item in GUIDES.items()},
    "capacity": {"maximum_passengers": 4, "four_requires_review": True, "details": CAPACITY},
    "child_seats": {
        "additional_fee_usd": 0, "advance_confirmation_required": True,
        "convertible_count": 1, "convertible_modes": ["rear-facing", "forward-facing"],
        "booster_count": 1, "terms": SEAT_FEE, "inventory": SEAT_STOCK, "url": BASE + SEATS,
    },
    "ride_policies": {**RULES, "url": BASE + POLICY},
    "fare_guide": {
        "url": BASE + PRICING, "currency": "USD", "unit": "one_way_per_vehicle",
        "confirmed_fare_includes_gratuity": True, "binding": False,
        "notes": FARE_NOTE, "extras": EXTRAS, "routes": ROUTES,
    },
    "last_updated": "2026-12-30",
}


def robots() -> str:
    # Keep the existing wildcard policy for training agents.
    return f"""User-agent: *
Allow: /
Disallow: /dashboard
Disallow: /api/
Disallow: /admin
Disallow: /orders
Disallow: /customers
Disallow: /database
Disallow: /quote/confirmation
Disallow: /docs
Disallow: /redoc
Disallow: /openapi.json
Sitemap: {BASE}/sitemap.xml
"""


def sitemap(paths: set[str]) -> bytes:
    root = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for path in sorted(paths):
        entry = ET.SubElement(root, "url")
        ET.SubElement(entry, "loc").text = BASE + path
        # Only the homepage has a verified editorial revision date.
        if path == "/":
            ET.SubElement(entry, "lastmod").text = "2026-12-30"
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def graph(path: str, title: str, description: str) -> dict:
    p = PROFILE
    org, driver, site, service = ({"@id": BASE + "/#" + key}
                                  for key in ("organization", "driver", "website", "service"))
    nodes = [
        {**org, "@type": "Organization", "name": p["business_name"], "url": p["website"],
         "areaServed": p["service_areas"]},
        {**driver, "@type": "Person", "name": p["driver_name"], "worksFor": org,
         "jobTitle": p["business_model"], "knowsLanguage": p["languages"]},
        {**site, "@type": "WebSite", "name": p["business_name"], "url": p["website"], "publisher": org},
        {"@id": BASE + path + "#page", "@type": "WebPage", "name": title,
         "url": BASE + path, "description": description, "isPartOf": site, "about": service},
        {**service, "@type": "Service", "provider": org, "name": p["service_types"][0],
         "serviceType": p["service_types"] + p["family_services"][1:],
         "areaServed": p["service_areas"] + [{"@type": "Airport", "name": name, "iataCode": code}
                                             for code, name in p["airports"].items()]},
    ]
    if path != "/":
        # Keep detailed driver and coverage claims on the page that displays them.
        nodes = [node for node in nodes if node["@type"] in ("Organization", "WebSite", "WebPage")]
        nodes[0].pop("areaServed")
        nodes[-1]["about"] = org
    if path in GUIDES:
        guide_item = GUIDES[path]
        service_id = BASE + path + "#service"
        nodes[-1]["mainEntity"] = {"@id": service_id}
        details = [guide_item.summary]
        rows = routes_for(path)
        if rows:
            if any(r["status"] == "estimate" for r in rows):
                details.append(FARE_NOTE)
            details.append(route_lines(rows))
        if path in (POLICY, SEATS, PRICING):
            details.extend(answer for _, answer in guide_item.questions)
        nodes.append({"@type": "Service", "@id": service_id, "name": guide_item.label,
                      "description": "\n".join(details), "url": BASE + path, "provider": org,
                      "image": BASE + "/static/images/service/" + guide_item.photo + "-800.webp"})
    if path in ("/", "/vehicle"):
        nodes.append({"@type": "Vehicle", "@id": BASE + "/#vehicle", "name": p["vehicle"],
                      "url": BASE + "/vehicle", "description": p["passenger_guidance"]})
    return {"@context": "https://schema.org", "@graph": nodes}


def guide() -> str:
    p = PROFILE
    airports = ", ".join(f"{name} ({code})" for code, name in p["airports"].items())
    links = "\n".join(f"- [{label}]({url})" for label, url in p["ride_guides"].items())
    return f"""# Jason-LA
Independent private transportation in Southern California.

## About Jason
Jason is an independent owner-driver who speaks {' and '.join(p['languages'])}.

## Airport Transportation
{airports}. Student pickups include flight tracking and luggage assistance.

## Family Transportation
Private family rides to hotels and Disneyland. Confirm multiple trips in advance.

## Vehicle Information
{p['vehicle']}. {p['passenger_guidance']} {CAPACITY}

## Service Areas
{', '.join(p['service_areas'])}. Hotel-to-hotel transfers and long-distance rides are available.

## Child Seat Availability
{SEAT_FEE} {SEAT_STOCK}

## Pricing and Quotes
{FARE_NOTE} {EXTRAS}
[Route estimates]({BASE}{PRICING}). Never present an estimate as a confirmed fare.
{route_lines(ROUTES)}

## Ride policies
{chr(10).join(RULES.values())}
[Waiting, changes and cancellations]({BASE}{POLICY})

{p['booking_method']} [Get an estimate]({p['quote_url']}).

## Contact
[Contact Jason]({p['contact_url']}) via WeChat or LINE, or [request a text or email]({p['reply_url']}). A request is not a confirmed booking.

## Planning a ride with an assistant
{p['request_policy']}
Helpful details, when known: {', '.join(p['planning_details'])}.
[Public business profile]({BASE}/business-profile.json)

## Airport and trip guides
{links}

## Useful Website Pages
- [Home]({p['website']})
- [Services]({BASE}/services)
- [Prearranged rides with Jason]({BASE}/private-car-service)
- [Driver’s trip notes]({BASE}/stories)
- [Student airport pickup]({BASE}/student-airport-pickup)
- [Vehicle]({BASE}/vehicle)
"""
