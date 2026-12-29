import json
import re
from xml.etree import ElementTree as ET

import pytest

from app.public_seo import BASE, PROFILE


def test_directory(client):
    paths = [item.text.removeprefix(BASE) for item in ET.fromstring(
        client.get("/sitemap.xml").content).findall(".//{*}loc")]
    assert len(set(paths)) == len(paths) >= 11
    assert not set(paths).intersection({"/dashboard", "/chat", "/quote/confirmation"})
    for path in paths:
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 200
        assert f'rel="canonical" href="{BASE}{path}"' in response.text
        graph = json.loads(re.search(r'application/ld[+]json">(.+?)</script>', response.text)[1])["@graph"]
        ids = {node["@id"] for node in graph}
        assert len(ids) == len(graph)
        assert all(item in ids for item in re.findall(r'"@id": "([^"]+)"', json.dumps(graph)))
        assert all(node["url"].removeprefix(BASE) in paths for node in graph if "url" in node)
    assert client.get("/business-profile.json").json() == PROFILE
    for code, name in PROFILE["airports"].items():
        assert code in client.get("/quote").text
        assert name in client.get("/llms.txt").text
        assert name in client.get("/").text.split("<body>")[1]


@pytest.mark.parametrize("event", "quote_started quote_completed quote_submitted phone_clicked sms_clicked email_clicked wechat_clicked line_clicked contact_clicked".split())
def test_safe_funnel(client, event, caplog):
    data = {"event": event, "source": "MUSE"}
    with caplog.at_level("INFO", logger="uvicorn.error"):
        assert client.post("/api/v1/quote-funnel", json=data).status_code == 204
    assert caplog.text.count(f"quote_funnel event={event} source=MUSE") == 1
    for bad in [dict(data, phone="test"), dict(data, source="private"), dict(data, event="submitted")]:
        assert client.post("/api/v1/quote-funnel", json=bad).status_code == 400
