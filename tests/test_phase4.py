"""Public trip facts must agree with the customer quote response and visible pages."""
import json
import re
from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from app.config.settings import settings
from app.main import PUBLIC_CANONICAL_PATHS
from app.public_seo import BASE, PROFILE
from app.ride_guides import GUIDES
from app.ride_terms import POLICY, PRICING, ROUTES, RULES, SEATS, TRIP, route_lines, routes_for
from app.schemas.quote_estimate import QuoteEstimateCreate
from app.services.quote_estimate_service import create_quote_estimate


@pytest.mark.parametrize("row", ROUTES, ids=[r["origin"] + "-" + r["destination"] for r in ROUTES])
def test_public_fare_uses_customer_result(row, database_session):
    airports = PROFILE["airports"]
    start, end = row["origin"], row["destination"]
    assert row["guide_path"] in GUIDES
    if start not in airports and end not in airports:
        assert (start, end) == ("Anaheim", "Dana Point")
        assert row["status"] == "manual_quote"
        assert row["minimum_usd"] is row["maximum_usd"] is None
        return
    pickup = start in airports
    request = QuoteEstimateCreate.model_validate({
        "service_type": "AIRPORT_PICKUP" if pickup else "AIRPORT_DROPOFF",
        "airport_code": start if pickup else end,
        "location_input": end if pickup else start,
        "service_date": datetime.now(ZoneInfo("America/Los_Angeles")).date(),
        "service_time": "08:30", "flight_number": "UA123",
        "passenger_count": "2", "large_luggage_count": "2",
        "child_seat_required": False, "oversized_items": False,
    })
    database_session.refresh.side_effect = lambda estimate: setattr(estimate, "id", uuid4())
    result = create_quote_estimate(request, database_session)
    assert result.currency_code == "USD"
    assert (result.estimated_min_amount, result.estimated_max_amount) == (row["minimum_usd"], row["maximum_usd"])
    assert row["status"] == ("manual_quote" if result.estimated_min_amount is None else "estimate")


def test_fares_published_together(client):
    doc = client.get("/business-profile.json").json()
    text = client.get("/llms.txt").text
    fares = doc["fare_guide"]
    assert fares["binding"] is False and fares["confirmed_fare_includes_gratuity"] is True
    assert fares["unit"] == "one_way_per_vehicle"
    assert fares["url"] == BASE + PRICING
    assert len({(r["origin"], r["destination"]) for r in fares["routes"]}) == len(ROUTES) == 13
    assert route_lines(ROUTES) in text
    assert all(r["status"] == "manual_quote" for r in routes_for(TRIP))
    assert len(routes_for(TRIP)) == 3
    for path in {r["guide_path"] for r in ROUTES}:
        html = client.get(path).text
        graph = json.loads(re.search(r'application/ld[+]json">(.+?)</script>', html)[1])["@graph"]
        service = next(item for item in graph if item["@id"] == BASE + path + "#service")
        rows = routes_for(path)
        assert "offers" not in service and route_lines(rows) in service["description"]
        body = html.split("<tbody>")[1].split("</tbody>")[0]
        assert body.count("<tr>") == len(rows)
        for row, markup in zip(rows, body.split("<tr>")[1:], strict=True):
            assert row["origin"] + " → " + row["destination"] in markup
            assert row["display"] in markup
            if row["status"] == "manual_quote":
                assert 'href="/contact#reply"' in markup and "$" not in markup


def test_terms_for_travelers_and_assistants(client):
    profile = client.get("/business-profile.json").json()
    llms = client.get("/llms.txt").text
    seats = profile["child_seats"]
    assert seats["advance_confirmation_required"] is True and seats["additional_fee_usd"] == 0
    assert seats["convertible_count"] == seats["booster_count"] == 1
    assert seats["convertible_modes"] == ["rear-facing", "forward-facing"]
    assert profile["capacity"]["maximum_passengers"] == 4
    assert profile["capacity"]["four_requires_review"] is True
    for path in ("/", SEATS, "/vehicle", "/quote", PRICING, "/llms.txt"):
        assert seats["terms"] in client.get(path).text
    assert seats["inventory"] in llms and seats["inventory"] in client.get(SEATS).text
    assert all(rule in llms for rule in RULES.values())
    for key, rule in RULES.items():
        assert profile["ride_policies"][key] == rule
        assert rule in client.get(TRIP if key == "same_driver" else POLICY).text
    assert "no standard free waiting period" in llms
    assert "replacement driver is not guaranteed" in llms
    assert "traveler’s permission" in llms
    assert "confirmation" in llms


def test_no_private_contact_or_fabricated_ratings(client, monkeypatch):
    monkeypatch.setattr(settings, "phone_number", "+12025550176")
    for path in PUBLIC_CANONICAL_PATHS | {"/", "/llms.txt", "/business-profile.json", "/sitemap.xml"}:
        html = client.get(path).text
        assert "2025550176" not in re.sub(r"[^0-9]", "", html)
        assert not re.search(r"""(?:href=["'](?:tel|sms):|"telephone"\s*:|aggregateRating|reviewRating)""", html, re.I)
        if path in GUIDES:
            assert client.get(path, headers={"User-Agent": "ChatGPT-User/1.0"}).text == html
            assert client.get(path, headers={"User-Agent": "Muse"}).text == html
            assert f'property="og:image" content="{BASE}/static/images/service/{GUIDES[path].photo}-800.webp"' in html
