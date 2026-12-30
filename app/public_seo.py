"""Public facts only. Never serialize request data or application settings."""
from typing import TypedDict
from xml.etree import ElementTree as ET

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
    last_updated: str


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
    if path in ("/", "/vehicle"):
        nodes.append({"@type": "Vehicle", "@id": BASE + "/#vehicle", "name": p["vehicle"],
                      "url": BASE + "/vehicle", "description": p["passenger_guidance"]})
    return {"@context": "https://schema.org", "@graph": nodes}


def guide() -> str:
    p = PROFILE
    airports = ", ".join(f"{name} ({code})" for code, name in p["airports"].items())
    return f"""# Jason-LA
Independent private transportation in Southern California.

## About Jason
Jason is an independent owner-driver who speaks {' and '.join(p['languages'])}.

## Airport Transportation
{airports}. Student pickups include flight tracking and luggage assistance.

## Family Transportation
Private family rides to hotels and Disneyland. Confirm multiple trips in advance.

## Vehicle Information
{p['vehicle']}. {p['passenger_guidance']}

## Service Areas
{', '.join(p['service_areas'])}. Hotel-to-hotel transfers and long-distance rides are available.

## Child Seat Availability
{p['family_services'][1]}.

## Pricing and Quotes
{p['booking_method']} [Get an estimate]({p['quote_url']}).

## Contact
[Contact Jason]({p['contact_url']}) via WeChat or LINE, or [request a text or email]({p['reply_url']}). A request is not a confirmed booking.

## Useful Website Pages
- [Home]({p['website']})
- [Services]({BASE}/services)
- [Student airport pickup]({BASE}/student-airport-pickup)
- [Vehicle]({BASE}/vehicle)
"""
