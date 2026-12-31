"""Removed photos must also be inaccessible by their former static URLs."""
import pytest


@pytest.mark.parametrize("stem", ["03-luggage", "05-cargo-space", "08-hotel-dropoff"])
@pytest.mark.parametrize("suffix", [".webp", "-800.webp"])
def test_retired_service_photos(client, stem, suffix):
    filename = stem + suffix
    gallery = client.get("/gallery")
    assert gallery.status_code == 200
    assert filename not in gallery.text
    url = "/static/images/service/" + filename
    for path in (url, url + "?v=old"):
        assert client.get(path, follow_redirects=False).status_code == 404


@pytest.mark.parametrize("stem", [
    "04-rav4-exterior",
    "09-lax-transfer",
    "1313",
    "ont-terminal2-baggage-claim",
    "ont-arrivals-rainbow",
    "10-hotel-waiting",
    "1414",
    "sonesta-hotel-transfer",
    "lax-terminal-7-pickup",
    "westin-anaheim-rav4",
    "westin-anaheim-evening",
])
@pytest.mark.parametrize("suffix", [".webp", "-800.webp"])
def test_privacy_version_replaces_old_public_photo(client, stem, suffix):
    prefix = "/static/images/service/"
    previous = prefix + stem + suffix
    current = prefix + stem + "-p42" + suffix
    for url in (previous, previous + "?v=old"):
        assert client.get(url, follow_redirects=False).status_code == 404

    response = client.get(current, follow_redirects=False)
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/webp"
    assert response.content[:4] == b"RIFF"
    assert response.content[8:12] == b"WEBP"
