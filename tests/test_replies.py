import pytest
from app.api import replies
from app.models.customer import Customer
from app.models.lead import Lead
from sqlalchemy.exc import IntegrityError


@pytest.fixture(autouse=True)
def reset():
    replies.attempts.cache_clear()


@pytest.mark.parametrize("fields", [{"phone": "626-555-0100"}, {"email": "guest@example.org"},
                                   {"phone": "+16265550100", "email": "guest@example.org"}])
def test_reply(client, database_session, fields):
    response = client.post("/request-reply", data={**fields, "consent": "yes",
                           "travel": "2027-06-20", "message": "<script>test</script>"})
    assert "Your request was received" in response.text
    customer, lead = [call.args[0] for call in database_session.add.call_args_list]
    assert isinstance(customer, Customer) and isinstance(lead, Lead)
    assert lead.status == "NEW" and lead.customer_id == customer.id
    assert customer.primary_contact_type == ("phone" if "phone" in fields else "email")
    database_session.commit.assert_called_once()
    database_session.execute.return_value.all.return_value = [(lead, customer, None)]
    html = client.get("/dashboard?view=replies").text
    assert "Reply requested" in html and "&lt;script&gt;" in html
    assert customer.primary_contact in html


@pytest.mark.parametrize("fields", [{"consent":"yes"}, {"phone":"6265550100"},
                                    {"email":"no", "consent":"yes"}, {"phone":"123", "consent":"yes"},
                                    {"phone":"6265550100", "consent":"yes", "message":"x"*4001}])
def test_invalid(client, database_session, fields):
    assert client.post("/request-reply", data=fields).status_code == 422
    database_session.add.assert_not_called()


def test_failure(client, database_session):
    database_session.commit.side_effect = RuntimeError()
    result = client.post("/request-reply", data={"phone":"6265550100", "consent":"yes"})
    assert result.status_code == 503
    database_session.rollback.assert_called_once()


def test_duplicate(client, database_session, monkeypatch):
    alerts = []
    monkeypatch.setattr(replies, "notify", lambda: alerts.append(True))
    data = {"phone":"6265550100", "consent":"yes"}
    client.post("/request-reply", data=data)
    database_session.commit.side_effect = IntegrityError("", {}, Exception())
    database_session.query.return_value.filter.return_value.first.return_value = (1,)
    assert client.post("/request-reply", data=data).status_code == 200
    assert len(alerts) == 1


def test_public(client):
    for path in ("/", "/contact", "/quote", "/quote/confirmation"):
        html = client.get(path).text
        assert 'href="tel:' not in html and 'href="sms:' not in html
        if path in ("/", "/contact"):
            assert 'action="/request-reply"' in html


def test_edge_limit(client, monkeypatch, database_session):
    monkeypatch.setenv("REPLY_EDGE_SECRET", "a" * 40)
    for i in range(16):
        headers = {"cf-connecting-ip": f"192.0.2.{i}", "x-forwarded-for": f"192.0.2.{i}"}
        result = client.post("/request-reply", data={"consent": "yes"}, headers=headers)
        assert result.status_code == (422 if i < 15 else 429)
    headers["x-reply-edge"] = "a" * 40
    for i in range(16):
        result = client.post("/request-reply", data={"consent": "yes"}, headers=headers)
        assert result.status_code == (422 if i < 15 else 429)
    headers["cf-connecting-ip"] = "192.0.2.200"
    assert client.post("/request-reply", data={"consent": "yes"}, headers=headers).status_code == 422
    database_session.add.assert_not_called()


def test_form_privacy(client, database_session):
    for body in ["phone=2025550100&phone=2025550101&consent=yes", "name=%00&consent=yes&phone=2025550100",
                 "website=spam&phone=2025550100&consent=yes", "message=" + "a"*60001]:
        result = client.post("/request-reply", content=body,
                             headers={"content-type": "application/x-www-form-urlencoded"})
        assert result.status_code in (400, 422)
        assert "202555" not in result.text and result.headers["cache-control"] == "no-store"
    assert client.post("/request-reply", data={"phone": "2025550100", "consent": "yes"},
                       headers={"sec-fetch-site": "cross-site"}).status_code == 403
    database_session.add.assert_not_called()


def test_trap_is_hidden_and_rejected(client, database_session):
    for path in ("/", "/contact"):
        html = client.get(path).text
        assert '<input type="hidden" hidden name="website"' in html
        assert 'input:not([type=checkbox]):not([hidden])' in html
    response = client.post("/request-reply", data={
        "email": "guest@example.org", "consent": "yes", "website": "spam"
    })
    assert response.status_code == 422
    database_session.add.assert_not_called()


def test_group_size_guidance(client):
    profile = client.get("/business-profile.json").json()
    assert "Best for 1–3 guests" in profile["passenger_guidance"]
    assert profile["passenger_guidance"] in client.get("/llms.txt").text
    assert "best for 1–3 guests" in client.get("/").text


def test_airport_photo_privacy(client):
    prefix = "/static/images/service/"
    for stem in ("01-airport-pickup", "06-ont-pickup", "07-welcome-sign",
                 "1212", "1515", "costco-shopping-sunset"):
        for suffix in (".webp", "-800.webp"):
            assert client.get(prefix + stem + suffix).status_code == 404
        for page in ("/", "/gallery", "/contact", "/vehicle", "/stories", "/private-car-service"):
            assert prefix + stem not in client.get(page).text
    for stem in ("04-rav4-exterior-p42", "ont-terminal2-baggage-claim-p42", "ont-arrivals-rainbow-p42"):
        for suffix in (".webp", "-800.webp"):
            assert client.get(prefix + stem + suffix).status_code == 200
    assert client.get("/").text.count("westin-anaheim-rav4-p42.webp") >= 3


def test_real_trip_photographs(client):
    home = client.get("/").text
    gallery = client.get("/gallery").text
    for stem in ("westin-anaheim-rav4-p42", "westin-anaheim-evening-p42",
                 "lax-terminal-7-pickup-p42", "family-stroller-luggage"):
        assert stem in home and stem in gallery
        for suffix in (".webp", "-800.webp"):
            response = client.get("/static/images/service/" + stem + suffix)
            assert response.status_code == 200
            data = response.content
            assert data[8:12] == b"WEBP"
            assert b"EXIF" not in data and b"XMP " not in data
    assert "Will the stroller fit?" in home
    assert "Private hotel transfers in Anaheim" in home
