"""Origin request signals, never proof of the client's identity or a booking."""
from datetime import datetime
import logging
import re
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from fastapi import Request

LOG = logging.getLogger("uvicorn.error")
PACIFIC = ZoneInfo("America/Los_Angeles")
DOCUMENTS = frozenset({"/robots.txt", "/sitemap.xml", "/llms.txt", "/business-profile.json"})
CHANNELS = {
    "chatgpt.com": "CHATGPT", "chat.openai.com": "CHATGPT", "claude.ai": "CLAUDE",
    "perplexity.ai": "PERPLEXITY", "gemini.google.com": "GEMINI",
    "copilot.microsoft.com": "COPILOT", "google.com": "GOOGLE", "bing.com": "BING",
    "facebook.com": "FACEBOOK", "m.facebook.com": "FACEBOOK", "l.facebook.com": "FACEBOOK",
    "xiaohongshu.com": "XIAOHONGSHU",
}
TAGS = set(CHANNELS.values()) | {"MUSE", "WECHAT", "LINE", "OTHER", "DIRECT", "UNKNOWN"}
REPORTED = {
    "MUSE": "Muse", "CHATGPT": "ChatGPT", "OTHER_AI": "Another AI assistant",
    "SEARCH": "Web search", "FACEBOOK": "Facebook", "XIAOHONGSHU": "小红书",
    "WECHAT": "WeChat", "REFERRAL": "Friend or family", "OTHER": "Other",
}
# Public UA strings can be spoofed. Never use these for access control.
SIGNALS = {
    "oai-searchbot": ("ai_search", "OPENAI"), "claude-searchbot": ("ai_search", "CLAUDE"),
    "perplexitybot": ("ai_search", "PERPLEXITY"),
    "chatgpt-user": ("assistant", "OPENAI"), "claude-user": ("assistant", "CLAUDE"),
    "perplexity-user": ("assistant", "PERPLEXITY"),
    "gptbot": ("model_crawler", "OPENAI"), "claudebot": ("model_crawler", "CLAUDE"),
    "googlebot": ("search", "GOOGLE"), "bingbot": ("search", "BING"),
    "amazonbot": ("crawler", "AMAZON"), "ccbot": ("crawler", "COMMONCRAWL"),
    "facebookexternalhit": ("preview", "FACEBOOK"),
}
AGENT = re.compile(r"(?<![\w-])(" + "|".join(map(re.escape, SIGNALS)) + r")(?![\w-])", re.I | re.ASCII)


def client_signal(request: Request) -> tuple[str, str]:
    ua = request.headers.get("user-agent", "")[:1024]
    match = AGENT.search(ua)
    if match:
        return SIGNALS[match[1].lower()]
    if re.search(r"bot\b|crawler|spider|python-urllib|python-requests|curl/|headlesschrome", ua, re.I):
        return "automation", "OTHER"
    return "unclassified", "UNKNOWN"


def referral(request: Request) -> tuple[str, str]:
    values = request.query_params.getlist("utm_source")
    if values:
        raw = values[0].lower() if len(values) == 1 else ""
        tag = CHANNELS.get(raw, raw.upper())
        return ("tag", tag) if tag in TAGS else ("tag", "UNKNOWN")
    try:
        host = urlsplit(request.headers.get("referer", "")[:2048]).hostname or ""
    except ValueError:
        return "none", "UNKNOWN"
    host = host.removeprefix("www.")
    if not host or host in {"jason-la.com", request.url.hostname}:
        return "none", "UNKNOWN"
    return "referrer", CHANNELS.get(host, "OTHER")


def record_read(request: Request, status: int) -> None:
    # Caller only passes exact public paths. No raw query, referrer, user agent or IP.
    kind, provider = client_signal(request)
    evidence, source = referral(request)
    LOG.info("jla_read day=%s path=%s status=%s client=%s provider=%s via=%s source=%s",
             datetime.now(PACIFIC).date(), request.url.path, status, kind, provider, evidence, source)


def record_inquiry(request: Request, reported: str, channel: str) -> None:
    kind, _ = client_signal(request)
    LOG.info("jla_reply day=%s client=%s reported=%s channel=%s",
             datetime.now(PACIFIC).date(), kind, reported, channel)
