import json
import re

import pytest
from sqlalchemy.exc import IntegrityError

from app.api import replies
from app.config.settings import settings
from app.main import PUBLIC_CANONICAL_PATHS
from app.public_seo import BASE, PROFILE
from app.ride_guides import GUIDES
from app.schemas.manual_lead import ManualLeadCreate
from app.services.manual_lead_service import create_manual_lead, update_manual_lead_status
from app.schemas.manual_lead import ManualLeadStatus
from scripts.count_public_reads import PATHS, aggregate


@pytest.mark.parametrize("path", GUIDES)
def test_guide(client, path):
    page = client.get(path)
    assert page.status_code == 200
    assert page.text.count("<h1>") == 1
    assert '<html lang="en">' in page.text
    for text in (PROFILE["request_policy"], PROFILE["passenger_guidance"], 'href="/contact#reply"',
                 'href="/quote"', 'href="/vehicle"'):
        assert text in page.text
    for home in ["/", "/vehicle", "/services", "/sitemap.xml", "/llms.txt", "/business-profile.json"]:
        assert path in client.get(home).text
    assert client.get(path + "/", follow_redirects=False).status_code == 308
    assert client.get("/static/images/service/" + GUIDES[path].photo + "-800.webp").status_code == 200
    graph = json.loads(re.search(r'application/ld[+]json">(.+?)</script>', page.text)[1])
    assert any(item.get("@id") == BASE + path + "#service" for item in graph["@graph"])
    for forbidden in ("tel:", "sms:", "1–4 passengers", "1-4 位"):
        assert forbidden not in page.text


def test_guidance(client):
    assert PATHS >= PUBLIC_CANONICAL_PATHS
    for path in ["/", "/contact", "/vehicle", "/llms.txt", "/business-profile.json"]:
        text = client.get(path).text
        assert "1–3" in text and "1–4" not in text and "1-4 位" not in text
    assert client.get("/business-profile.json").json()["reply_url"] == BASE + "/contact#reply"


@pytest.mark.parametrize("ua,signal", [
    ("Mozilla/5.0 (compatible; OAI-SearchBot/1.0)", "ai_search OPENAI"),
    ("Claude-SearchBot/1.0", "ai_search CLAUDE"),
    ("PerplexityBot/1.0", "ai_search PERPLEXITY"),
    ("Claude-User/1.0", "assistant CLAUDE"),
    ("ChatGPT-User/1.0", "assistant OPENAI"),
    ("Perplexity-User/1.0", "assistant PERPLEXITY"),
    ("Googlebot/2.1", "search GOOGLE"), ("bingbot/2.0", "search BING"),
    ("GPTBot/1.0", "model_crawler OPENAI"), ("ClaudeBot/1.0", "model_crawler CLAUDE"),
    ("Mozilla/5.0 Muse", "unclassified UNKNOWN"),
    ("Amazonbot/0.1", "crawler AMAZON"), ("CCBot/2.0", "crawler COMMONCRAWL"),
    ("facebookexternalhit/1.1", "preview FACEBOOK"),
    ("python-urllib/3.14", "automation OTHER"),
])
def test_origin_only(client, caplog, ua, signal):
    with caplog.at_level("INFO", logger="uvicorn.error"):
        result = client.get("/llms.txt?contact=secret987", headers={"User-Agent": ua + " secret987"})
        client.get("/contact?reply=received")
        client.get("/quote/confirmation?reference=secret987")
        client.get("/static/discovery.js")
    assert result.text == client.get("/llms.txt").text
    records = [r.message for r in caplog.records if r.message.startswith("jla_read ")]
    assert len(records) == 1
    assert "secret987" not in records[0] and "source=UNKNOWN" in records[0]
    key, = aggregate(records + ["jla_reply", "unrelated"]).keys()
    assert key[1:5] == ("/llms.txt", "200", *signal.split())


@pytest.mark.parametrize("query,referrer,source", [
    ("?utm_source=muse", "", "MUSE"),
    ("?utm_source=MuSe&utm_source=other", "", "UNKNOWN"),
    ("?utm_source=secret987", "", "UNKNOWN"),
    ("", "https://chatgpt.com/c/secret987", "CHATGPT"),
    ("", "https://chatgpt.com.untrusted.example/", "OTHER"),
    ("", "https://[", "UNKNOWN"),
    ("", "https://jason-la.com/", "UNKNOWN"),
])
def test_attribution(client, caplog, query, referrer, source):
    with caplog.at_level("INFO", logger="uvicorn.error"):
        page = client.get("/contact" + query, headers={"referer": referrer})
    assert f'name="channel" value="{source}"' in page.text
    assert "secret987" not in page.text
    assert f"source={source}" in caplog.text
    assert "secret987" not in "".join(r.message for r in caplog.records if r.name == "uvicorn.error")


def test_saved_only(client, database_session, caplog, monkeypatch):
    replies.attempts.cache_clear()
    monkeypatch.setattr(replies, "notify", lambda: None)
    data = dict(website="", name="Example", email="guest@example.org", phone="", travel="",
                message="secret987", channel="GOOGLE", reported="MUSE", consent="yes")
    with caplog.at_level("INFO", logger="uvicorn.error"):
        assert client.post("/request-reply", data=data, follow_redirects=False).status_code == 303
        lead = database_session.add.call_args_list[1].args[0]
        assert lead.source == "WEBSITE"
        assert lead.analysis_result["reported_source"] == "MUSE"
        assert lead.analysis_result["discovery_channel"] == "GOOGLE"
        database_session.commit.side_effect = IntegrityError("", {}, Exception())
        database_session.query.return_value.filter.return_value.first.return_value = (1,)
        data["reported"] = "CHATGPT"
        assert client.post("/request-reply", data=data, follow_redirects=False).status_code == 303
        assert database_session.add.call_args_list[3].args[0].idempotency_key == lead.idempotency_key
        assert client.post("/request-reply", data={"channel": "MUSE"}).status_code == 422
    assert caplog.text.count("jla_reply ") == 1
    assert "reported=MUSE channel=GOOGLE" in caplog.text
    assert "secret987" not in caplog.text and "@example.org" not in caplog.text


def test_manual_wechat(database_session):
    lead = create_manual_lead(database_session, ManualLeadCreate(
        customer_name="Example", wechat="example", source="WECHAT", reported_source="MUSE"))
    assert lead.source == "WECHAT"
    update_manual_lead_status(database_session, lead, ManualLeadStatus.COMPLETED)
    assert lead.analysis_result["reported_source"] == "MUSE"


def test_report(client, database_session):
    database_session.execute.return_value = [
        ("WECHAT", "MUSE", None, "CONFIRMED"), ("WECHAT", "MUSE", None, "COMPLETED"),
        ("WEBSITE", None, "CHATGPT", "NEW"),
    ]
    response = client.get("/dashboard/discovery?month=2026-12")
    assert "no-store" in response.headers["cache-control"] and "noindex" in response.headers["x-robots-tag"]
    assert "WeChat</td><td>Muse</td><td>UNKNOWN</td><td>2</td><td>1</td><td>1" in response.text
    assert "CHATGPT" in response.text
    statement = database_session.execute.call_args.args[0]
    params = statement.compile().params
    dates = sorted(x.isoformat() for x in params.values() if hasattr(x, "isoformat"))
    assert dates == ["2026-12-01T00:00:00-08:00", "2027-01-01T00:00:00-08:00"]
    assert client.get("/dashboard/discovery?month=2026-13").status_code == 400


def test_private(client, monkeypatch, database_session):
    monkeypatch.setattr(settings, "dashboard_username", "test")
    monkeypatch.setattr(settings, "dashboard_password", "example")
    assert client.get("/dashboard/discovery").status_code == 401
    database_session.execute.assert_not_called()
    assert "/dashboard/discovery" not in client.get("/sitemap.xml").text
