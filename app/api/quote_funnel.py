"""Minimal first-party funnel events; no contact, location, or client IDs."""
import json
import logging

from fastapi import APIRouter, Request, Response

router = APIRouter()
logger = logging.getLogger("uvicorn.error")
EVENTS = {"visit", "estimate", "manual", "quote_submitted", "sms_clicked"}
SOURCES = {"WEBSITE", "FACEBOOK", "XIAOHONGSHU", "GOOGLE", "REFERRAL", "OTHER", "UNKNOWN"}


EVENTS.update({"quote_started", "quote_completed", "contact_clicked", "phone_clicked",
               "email_clicked", "wechat_clicked", "line_clicked"})
SOURCES.update({"CHATGPT", "PERPLEXITY", "GEMINI", "CLAUDE", "COPILOT", "MUSE", "BING", "DIRECT", "WECHAT", "LINE"})


@router.post("", status_code=204)
async def record_event(request: Request):
    raw = bytearray()
    async for chunk in request.stream():
        raw.extend(chunk)
        if len(raw) > 128:
            return Response(status_code=413)
    try:
        body = json.loads(raw)
        valid = (isinstance(body, dict) and set(body) == {"event", "source"}
                 and isinstance(body["event"], str) and body["event"] in EVENTS
                 and isinstance(body["source"], str) and body["source"] in SOURCES)
    except (ValueError, UnicodeError):
        valid = False
    if not valid:
        return Response(status_code=400)
    logger.info("quote_funnel event=%s source=%s", body["event"], body["source"])
    return Response(status_code=204)
