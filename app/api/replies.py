"""Quick contact, separate from pricing and reservations."""
from datetime import date, datetime, timezone
from functools import lru_cache
from hashlib import sha256
import logging
import os
import secrets
from ipaddress import ip_address
import re
from threading import Lock
from time import time
from urllib.parse import parse_qsl
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.discovery import REPORTED, TAGS, record_inquiry
from app.database.session import get_db_session
from app.models.customer import Customer
from app.models.lead import Lead
from app.services.telegram_notifier import send_telegram_text

router = APIRouter()
log = logging.getLogger("uvicorn.error")
lock = Lock()


class Reply(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(default="", max_length=100)
    phone: str = Field(default="", max_length=30)
    email: EmailStr | None = None
    travel: date | None = None
    message: str = Field(default="", max_length=4000)
    consent: str = Field(pattern="^yes$")


@lru_cache(maxsize=4096)
def attempts(peer, window):
    return [0]


def rate_peer(request: Request) -> str:
    # Only trust a header overwritten by an authenticated edge rule.
    secret = os.getenv("REPLY_EDGE_SECRET", "")
    supplied = request.headers.get("x-reply-edge", "")
    if len(secret) >= 32 and secrets.compare_digest(secret.encode(), supplied.encode()):
        try:
            return str(ip_address(request.headers.get("cf-connecting-ip", "")))
        except ValueError:
            pass
    return request.client.host if request.client else "unknown"


def notify():
    if settings.telegram_bot_token and settings.telegram_chat_id:
        try:
            send_telegram_text(settings.telegram_chat_id, "New ride inquiry. Review Customer Inquiries in your dashboard.")
        except Exception:
            log.warning("Quick reply alert failed")


def problem(status, message):
    zh = {
        400: "\u8bf7\u68c0\u67e5\u8868\u5355\u683c\u5f0f\u548c\u957f\u5ea6",
        403: "\u8bf7\u4f7f\u7528\u672c\u7ad9\u8868\u5355",
        422: "\u8bf7\u68c0\u67e5\u624b\u673a\u53f7\u6216\u90ae\u7bb1\uff0c\u5e76\u52fe\u9009\u540c\u610f\u56de\u590d",
        429: "\u8bf7\u4e94\u5206\u949f\u540e\u518d\u8bd5",
        503: "\u6682\u65f6\u65e0\u6cd5\u4fdd\u5b58\uff0c\u8bf7\u7a0d\u540e\u518d\u8bd5",
    }
    return HTMLResponse(f'<meta name="viewport" content="width=device-width"><p>{message}</p><p lang="zh">{zh[status]}</p>'
                        '<a href="/contact#reply">Return to contact options &#183; &#36820;&#22238;&#32852;&#31995;&#39029;</a>',
                        status_code=status, headers={"Cache-Control": "no-store"})


async def read_form(request: Request):
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > 60000:
            return None
        raw.extend(chunk)
    return raw


@router.post("/request-reply", include_in_schema=False)
def receive(request: Request, tasks: BackgroundTasks, raw=Depends(read_form),
            db: Session = Depends(get_db_session)):
    if request.headers.get("sec-fetch-site") == "cross-site":
        return problem(403, "Please use the form on our website.")
    if raw is None or not request.headers.get("content-type", "").startswith("application/x-www-form-urlencoded"):
        return problem(400, "Check the form size and format.")
    with lock:
        bucket = attempts(rate_peer(request), int(time() // 300))
        bucket[0] += 1
        if bucket[0] > 15:
            return problem(429, "Please wait five minutes before trying again.")
    try:
        pairs = parse_qsl(raw.decode(), max_num_fields=10, errors="strict")
        data = dict(pairs)
        if len(data) != len(pairs):
            raise ValueError
        if data.pop("website", "") or any("\x00" in v for v in data.values()):
            raise ValueError
        # Attribution must never affect duplicate detection or block a genuine request.
        reported = data.pop("reported", "")
        channel = data.pop("channel", "")
        reported = reported if reported in REPORTED else "UNKNOWN"
        channel = channel if channel in TAGS else "UNKNOWN"
        form = Reply.model_validate(data)
        phone = re.sub(r"[ ().-]", "", form.phone)
        if phone and not re.fullmatch(r"(?:[2-9]\d{9}|1[2-9]\d{9}|\+[1-9]\d{7,14})", phone, re.ASCII):
            raise ValueError
        if not phone and not form.email:
            raise ValueError
    except ValueError:
        return problem(422, "Check your mobile number or email and agree to a reply. Use +country code outside the US.")
    form.phone = phone
    now = datetime.now(timezone.utc)
    key = "reply:" + sha256(f"{int(now.timestamp() // 600)}:{form.model_dump_json()}".encode()).hexdigest()
    customer = Customer(id=uuid4(), source="WEBSITE", display_name=form.name or "Website guest",
                        primary_contact=phone or form.email, primary_contact_type="phone" if phone else "email",
                        phone_number=phone or None, email=form.email)
    lead = Lead(customer_id=customer.id, source="WEBSITE", intake_method="FREE_TEXT",
                status="NEW", received_at=now, next_action="REPLY_TO_GUEST", next_action_owner="JASON",
                idempotency_key=key, route_summary=str(form.travel) if form.travel else None,
                customer_message_summary=form.message, analysis_result={
                    "reported_source": reported, "discovery_channel": channel,
                    "quick_reply": True, "manual_status": "NEW", "consent": "reply_only_v1",
                    "consented_at": now.isoformat()})
    try:
        db.add(customer)
        db.flush()
        db.add(lead)
        db.commit()
    except IntegrityError:
        db.rollback()
        try:
            duplicate = db.query(Lead.id).filter(Lead.idempotency_key == key).first()
        except Exception:
            db.rollback()
            duplicate = None
        if not duplicate:
            return problem(503, "Unable to save. Please try again later.")
    except Exception:
        db.rollback()
        return problem(503, "Unable to save. Please try again later.")
    else:
        tasks.add_task(notify)
        log.info("quick_reply saved")
        record_inquiry(request, reported, channel)
    return RedirectResponse("/contact?reply=received#reply", status_code=303,
                            headers={"Cache-Control": "no-store"})
