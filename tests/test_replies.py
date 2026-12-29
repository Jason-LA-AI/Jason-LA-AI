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
