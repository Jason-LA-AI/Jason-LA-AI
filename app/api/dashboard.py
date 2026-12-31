"""Public pages and internal dashboard."""


import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import public_seo
from app.discovery import REPORTED, TAGS, referral
from app.config.settings import settings
from app.ride_guides import GUIDES
from app.ride_terms import routes_for
from app.database.session import get_db_session
from app.models.customer import Customer
from app.models.lead import Lead
from app.models.order import Order
from app.models.quote import Quote
from app.schemas.manual_lead import ManualLeadCreate, ManualLeadStatusUpdate
from app.services.manual_lead_service import (
    create_manual_lead,
    update_manual_lead_status,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]

TEMPLATES_DIRECTORY = PROJECT_ROOT / "templates"

STATIC_DIRECTORY = PROJECT_ROOT / "static"

DISPLAY_TIMEZONE = ZoneInfo("America/Los_Angeles")


templates = Jinja2Templates(
    directory=str(TEMPLATES_DIRECTORY)
)
telegram_username = (settings.telegram_username or "").lstrip("@")
templates.env.globals.update(
    email_address=settings.email_address,
    wechat_id=settings.wechat_id,
    line_id=settings.line_id,
    line_url=settings.line_url,
    telegram_username=telegram_username or None,
    telegram_url=(f"https://t.me/{telegram_username}" if telegram_username else None),
    xiaohongshu_url=settings.xiaohongshu_url,
    facebook_url=settings.facebook_url,
    site_url=public_seo.BASE,
    profile=public_seo.PROFILE,
    graph=public_seo.graph,
    ride_guides=GUIDES,
    reported_channels=REPORTED,
    referral=referral,
)


router = APIRouter()
dashboard_security = HTTPBasic(auto_error=False)


def require_dashboard_auth(
    credentials: HTTPBasicCredentials | None = Depends(dashboard_security),
) -> None:
    """Require configured HTTP Basic credentials for the internal dashboard."""

    expected_username = settings.dashboard_username
    expected_password = settings.dashboard_password

    if not expected_username or not expected_password:
        if settings.is_production:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Dashboard credentials are not configured",
            )
        if not expected_username and not expected_password:
            return

    valid_credentials = bool(
        credentials
        and expected_username
        and expected_password
        and secrets.compare_digest(credentials.username, expected_username)
        and secrets.compare_digest(credentials.password, expected_password)
    )
    if not valid_credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Dashboard authentication required",
            headers={"WWW-Authenticate": 'Basic realm="Jason Dashboard"'},
        )


@router.post("/dashboard/leads", status_code=status.HTTP_201_CREATED, include_in_schema=False)
def create_dashboard_lead(
    payload: ManualLeadCreate,
    _: None = Depends(require_dashboard_auth),
    db_session: Session = Depends(get_db_session),
) -> JSONResponse:
    """Create a manual lead without entering quote or notification flows."""

    try:
        lead = create_manual_lead(db_session, payload)
    except Exception:
        db_session.rollback()
        raise
    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content={"lead_id": str(lead.id), "status": lead.status},
    )


@router.patch("/dashboard/leads/{lead_id}/status", include_in_schema=False)
def update_dashboard_lead_status(
    lead_id: UUID,
    payload: ManualLeadStatusUpdate,
    _: None = Depends(require_dashboard_auth),
    db_session: Session = Depends(get_db_session),
) -> JSONResponse:
    """Immediately persist one lead status change from the dashboard."""

    lead = db_session.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")
    try:
        update_manual_lead_status(db_session, lead, payload.status)
    except Exception:
        db_session.rollback()
        raise
    return JSONResponse(content={"lead_id": str(lead.id), "status": payload.status.value})



@router.get(
    "/",
    tags=["public-page"],
    response_class=HTMLResponse,
    include_in_schema=False,
)
def home(
    request: Request,
) -> HTMLResponse:

    return templates.TemplateResponse(
        request=request,
        name="home.html",
    )



@router.get(
    "/stories",
    tags=["public-page"],
    response_class=HTMLResponse,
    include_in_schema=False,
)
def stories_page(
    request: Request,
) -> HTMLResponse:

    return templates.TemplateResponse(
        request=request,
        name="stories.html",
    )


@router.get(
    "/gallery",
    tags=["public-page"],
    response_class=HTMLResponse,
    include_in_schema=False,
)
def gallery_page(request: Request) -> HTMLResponse:
    """Render Jason's real service photo gallery."""

    return templates.TemplateResponse(request=request, name="gallery.html")



@router.get(
    "/services",
    tags=["public-page"],
    response_class=HTMLResponse,
    include_in_schema=False,
)
def services_page(
    request: Request,
) -> HTMLResponse:

    return templates.TemplateResponse(
        request=request,
        name="services.html",
    )


@router.get(
    "/private-car-service",
    tags=["public-page"],
    response_class=HTMLResponse,
    include_in_schema=False,
)
def private_car_service_page(request: Request) -> HTMLResponse:
    """Render the Los Angeles private car service landing page."""

    return templates.TemplateResponse(
        request=request,
        name="private_car_service.html",
    )


@router.get(
    "/ont-airport-transportation",
    tags=["public-page"],
    response_class=HTMLResponse,
    include_in_schema=False,
)
def ont_airport_transportation_page(request: Request) -> HTMLResponse:
    """Render the Ontario International Airport transportation landing page."""

    return templates.TemplateResponse(
        request=request,
        name="ont_airport_transportation.html",
    )


@router.get(
    "/student-airport-pickup",
    tags=["public-page"],
    response_class=HTMLResponse,
    include_in_schema=False,
)
def student_airport_pickup_page(request: Request) -> HTMLResponse:
    """Render the international student airport pickup landing page."""

    return templates.TemplateResponse(
        request=request,
        name="student_airport_pickup.html",
    )



@router.get(
    "/quote",
    tags=["public-page"],
    response_class=HTMLResponse,
    include_in_schema=False,
)
def quote_page(
    request: Request,
) -> HTMLResponse:

    return templates.TemplateResponse(
        request=request,
        name="quote.html",
    )


@router.get("/quote/confirmation", response_class=HTMLResponse, include_in_schema=False)
def quote_confirmation_page(request: Request) -> HTMLResponse:
    """Show a durable acknowledgement after a booking request is saved."""
    return templates.TemplateResponse(
        request=request,
        name="quote_confirmation.html",
        context={"reference": request.query_params.get("reference")},
    )


def ride_guide(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="ride_guide.html",
                                      context={"guide": GUIDES[request.url.path],
                                               "route_rows": routes_for(request.url.path)})


for guide_path in GUIDES:
    router.add_api_route(guide_path, ride_guide, methods=["GET"], tags=["public-page"],
                         name=guide_path[1:], response_class=HTMLResponse, include_in_schema=False)


@router.get("/robots.txt", response_class=PlainTextResponse, include_in_schema=False)
def robots() -> str:
    return public_seo.robots()


@router.get("/business-profile.json", include_in_schema=False)
def business_profile():
    return public_seo.PROFILE


@router.get("/llms.txt", response_class=PlainTextResponse, include_in_schema=False)
def llms() -> str:
    return public_seo.guide()


@router.get("/sitemap.xml", include_in_schema=False)
def sitemap() -> Response:
    paths = {route.path for route in router.routes
             if "public-page" in getattr(route, "tags", []) and "{" not in route.path}
    return Response(public_seo.sitemap(paths), media_type="application/xml")


@router.get(
    "/chat",
    response_class=HTMLResponse,
    include_in_schema=False,
)
def chat_page(
    request: Request,
) -> HTMLResponse:

    return templates.TemplateResponse(
        request=request,
        name="chat.html",
    )


@router.get(
    "/contact",
    tags=["public-page"],
    response_class=HTMLResponse,
    include_in_schema=False,
)
def contact_page(
    request: Request,
) -> HTMLResponse:

    response = templates.TemplateResponse(request=request, name="contact.html")
    if request.query_params.get("reply") == "received":
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Robots-Tag"] = "noindex, follow"
    return response



@router.get(
    "/vehicle",
    tags=["public-page"],
    response_class=HTMLResponse,
    include_in_schema=False,
)
def vehicle_page(
    request: Request,
) -> HTMLResponse:

    return templates.TemplateResponse(
        request=request,
        name="vehicle.html",
    )



@router.get(
    "/areas",
    tags=["public-page"],
    response_class=HTMLResponse,
    include_in_schema=False,
)
def areas_page(
    request: Request,
) -> HTMLResponse:

    return templates.TemplateResponse(
        request=request,
        name="areas.html",
    )



@router.get("/dashboard/discovery", response_class=HTMLResponse, include_in_schema=False)
def monthly_sources(
    request: Request,
    month: str | None = None,
    _: None = Depends(require_dashboard_auth),
    db_session: Session = Depends(get_db_session),
) -> HTMLResponse:
    """Group quick replies and manual leads by the month they were received, Pacific time."""
    month = month or datetime.now(DISPLAY_TIMEZONE).strftime("%Y-%m")
    try:
        start = datetime.strptime(month, "%Y-%m").replace(tzinfo=DISPLAY_TIMEZONE)
        if not 2000 <= start.year <= 9998 or start.strftime("%Y-%m") != month:
            raise ValueError
    except ValueError:
        raise HTTPException(status_code=400, detail="Use YYYY-MM.") from None
    end = start.replace(year=start.year + 1, month=1) if start.month == 12 else start.replace(month=start.month + 1)
    fields = Lead.analysis_result
    statement = select(
        Lead.source, fields["reported_source"].astext, fields["discovery_channel"].astext,
        fields["manual_status"].astext,
    ).where(
        Lead.received_at >= start, Lead.received_at < end,
        (Lead.intake_method == "MANUAL") | Lead.idempotency_key.like("reply:%"),
    )
    groups = {}
    for contact, reported, channel, stage in db_session.execute(statement):
        key = (_display_source(contact), REPORTED.get(reported, "Unknown"),
               channel if channel in TAGS else "UNKNOWN")
        metrics = groups.setdefault(key, [0, 0, 0])
        metrics[0] += 1
        metrics[1] += int(stage == "CONFIRMED")
        metrics[2] += int(stage == "COMPLETED")
    return templates.TemplateResponse(
        request=request, name="monthly_sources.html",
        context={"month": month, "groups": sorted(groups.items())},
        headers={"Cache-Control": "private, no-store", "X-Robots-Tag": "noindex, nofollow"},
    )


@router.get(
    "/dashboard",
    response_class=HTMLResponse,
    include_in_schema=False,
)
def dashboard(
    request: Request,
    _: None = Depends(require_dashboard_auth),
    db_session: Session = Depends(get_db_session),
) -> HTMLResponse:
    """Render recent inquiries for Jason review."""

    latest_quote_id = (
        select(Quote.id)
        .join(Order, Quote.order_id == Order.id)
        .where(Order.lead_id == Lead.id)
        .order_by(Quote.version_number.desc())
        .limit(1)
        .correlate(Lead)
        .scalar_subquery()
    )
    statement = (
        select(Lead, Customer, Quote)
        .join(Customer, Lead.customer_id == Customer.id)
        .outerjoin(Quote, Quote.id == latest_quote_id)
        .order_by(Lead.received_at.desc())
        .limit(100)
    )


    if request.query_params.get("view") == "replies":
        statement = statement.where(Lead.idempotency_key.like("reply:%"))
    rows = db_session.execute(statement).all()


    inquiries = [
        _build_inquiry_view(lead, customer, quote)
        for lead, customer, quote in rows
    ]


    response = templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "inquiries": inquiries
        },
    )


    response.headers["Cache-Control"] = "no-store"

    response.headers["X-Robots-Tag"] = "noindex, nofollow"


    return response




def _build_inquiry_view(
    lead: Lead,
    customer: Customer,
    quote: Quote | None = None,
) -> dict[str, str]:

    analysis = (
        lead.analysis_result
        if isinstance(lead.analysis_result, dict)
        else {}
    )


    extracted = analysis.get(
        "extracted_information",
        {},
    )


    if not isinstance(extracted, dict):
        extracted = {}


    return {

        "quick": analysis.get("quick_reply") is True,
        "reported": REPORTED.get(str(analysis.get("reported_source")), ""),
        "channel": analysis.get("discovery_channel", ""),
        "notes": lead.customer_message_summary if analysis.get("quick_reply") else "",
        "reply_email": customer.email if analysis.get("quick_reply") and customer.phone_number else "",
        "lead_id": str(lead.id),

        "source": _display_source(
            lead.source or customer.source
        ),

        "customer_name": customer.display_name or "Unknown",

        "contact": _display_customer_contact(customer),

        "status": _dashboard_status(lead, analysis),

        "route": lead.route_summary or "Not provided",

        "suggested_price": _display_money(
            quote.suggested_amount if quote else None,
            quote.currency_code if quote else None,
            missing="Not estimated" if quote is None else "Manual review required",
        ),

        "price_range": _display_price_range(quote),

        "pricing_source": (
            quote.pricing_source or "Not provided" if quote else "Not estimated"
        ),

        "pricing_details": _pricing_details(quote),

        "language": str(
            analysis.get("detected_language")
            or customer.preferred_language
            or "Unknown"
        ),

        "inquiry_type": str(
            analysis.get("inquiry_type")
            or _display_intent(lead.intent)
        ),

        "airport": _display_value(
            extracted.get("airport")
        ),

        "destination": _display_value(
            extracted.get("destination")
        ),

        "risk_level": str(
            analysis.get("risk_level")
            or lead.risk_level
            or "Unknown"
        ),

        "recommended_action": str(
            analysis.get("recommended_action")
            or lead.next_action
            or "Review inquiry"
        ),

        "received_time": _format_received_at(
            lead.received_at
        ),

    }



def _display_customer_contact(customer: Customer) -> str:
    """Give chat-channel contacts an explicit, actionable dashboard label."""

    contact = customer.primary_contact or "Not provided"
    if customer.preferred_contact_method == "LINE":
        return f"LINE: {contact}"
    if customer.preferred_contact_method == "WECHAT":
        return f"WeChat: {contact}"
    return contact


def _display_source(
    source: str | None,
) -> str:

    return {

        "XIAOHONGSHU": "Xiaohongshu",

        "FACEBOOK": "Facebook",

        "WEBSITE": "Website",

        "GOOGLE": "Google Search",

        "GOOGLE_WEBSITE": "Website",

        "REFERRAL": "Referral",

        "OTHER": "Other",

        "UNKNOWN": "Unknown",

        "PHONE": "Phone",

        "WECHAT": "WeChat",

    }.get(
        source or "UNKNOWN",
        source or "Unknown",
    )



def _display_intent(
    intent: str | None,
) -> str:

    return {

        "AIRPORT_PICKUP": "airport pickup",

        "AIRPORT_DROPOFF": "airport dropoff",

        "PRIVATE_TRANSPORTATION": "private transportation",

        "LONG_DISTANCE": "long distance",

    }.get(
        intent or "",
        "unknown",
    )


def _dashboard_status(lead: Lead, analysis: dict[str, Any]) -> str:
    manual_status = analysis.get("manual_status")
    if manual_status in {"NEW", "QUOTED", "WAITING", "CONFIRMED", "COMPLETED", "LOST"}:
        return str(manual_status)
    return {
        "NEW": "NEW",
        "QUOTED": "QUOTED",
        "AWAITING_DETAILS": "WAITING",
        "PENDING_JASON": "WAITING",
        "FOLLOW_UP": "WAITING",
        "CONVERTED": "CONFIRMED",
        "LOST": "LOST",
        "UNAVAILABLE": "LOST",
    }.get(lead.status, "NEW")



def _display_value(
    value: Any,
) -> str:

    if value is None or value == "":
        return "Not provided"

    return str(value)


def _display_money(value: Any, currency: str | None, *, missing: str) -> str:
    if value is None:
        return missing
    return f"{currency or 'USD'} {value:,.2f}"


def _display_price_range(quote: Quote | None) -> str:
    if quote is None:
        return "Not estimated"
    if quote.suggested_min_amount is None or quote.suggested_max_amount is None:
        return "Manual review required"
    currency = quote.currency_code or "USD"
    return (
        f"{currency} {quote.suggested_min_amount:,.2f}–"
        f"{quote.suggested_max_amount:,.2f}"
    )


def _pricing_details(quote: Quote | None) -> str:
    """Surface stored V1 audit factors for Jason without a schema change."""

    if quote is None or not isinstance(quote.additional_fee_factors, dict):
        return "Not available"
    factors = quote.additional_fee_factors
    if factors.get("is_fixed_fare"):
        return " · ".join((
            "APPROVED FIXED ROUTE FARE",
            f"Route: {factors.get('approved_route', 'Not available')}",
            f"Direction: {factors.get('approved_direction', 'Not available')}",
            f"Fare: ${factors.get('approved_fixed_amount', 'Not available')}",
            f"Closed-loop mileage: {factors.get('total_road_miles', 'Not available')} mi",
            f"Pricing source: {quote.pricing_source or 'Not available'}",
        ))
    if factors.get("exact_address_route"):
        return " · ".join(
            (
                "APPROVED LONG-DISTANCE RANGE · EXACT ADDRESS ROUTE" if factors.get("approved_long_distance_range") else "EXACT ADDRESS ROUTE",
                *( (f"Route: {factors.get('approved_route', 'Not available')}", f"Direction: {factors.get('approved_direction', 'Not available')}") if factors.get("approved_long_distance_range") else () ),
                f"Exact address: {factors.get('normalized_address', 'Not available')}",
                f"City: {factors.get('geocoded_city', 'Not available')}",
                f"Geocode source: {factors.get('geocode_source', 'Not available')}",
                f"Route source: {factors.get('route_source', 'Not available')}",
                f"Leg 1: {factors.get('leg_1_road_miles', 'Not available')} mi",
                f"Leg 2: {factors.get('leg_2_road_miles', 'Not available')} mi",
                f"Leg 3: {factors.get('leg_3_road_miles', 'Not available')} mi",
                f"Closed-loop mileage: {factors.get('total_road_miles', 'Not available')} mi",
                f"Customer range: {factors.get('customer_range') or factors.get('approved_customer_range', 'Not available')}",
                f"Pricing source: {quote.pricing_source or 'Not available'}",
            )
        )
    if factors.get("approved_long_distance_range"):
        return " · ".join(
            (
                "APPROVED LONG-DISTANCE RANGE",
                f"Route: {factors.get('approved_route', 'Not available')}",
                f"Direction: {factors.get('approved_direction', 'Not available')}",
                f"Closed-loop mileage: {factors.get('total_road_miles', 'Not available')} mi",
                f"Approved customer range: {factors.get('approved_customer_range', 'Not available')}",
                f"Pricing source: {quote.pricing_source or 'Not available'}",
            )
        )
    if factors.get("not_for_quoting"):
        return " · ".join(
            (
                "LONG_DISTANCE_REVIEW_REQUIRED",
                f"Closed-loop mileage: {factors.get('total_road_miles', 'Not available')} mi",
                "Pricing V1 diagnostic only: "
                f"${factors.get('raw_model_min', 'Not available')}–"
                f"${factors.get('raw_model_max', 'Not available')}",
                "Do not use automatic fare.",
                "Jason must review manually.",
            )
        )
    values = (
        ("Miles", factors.get("total_road_miles")),
        ("Raw midpoint", factors.get("raw_midpoint")),
        ("Rounded midpoint", factors.get("rounded_midpoint")),
        ("Raw V1 range", factors.get("raw_customer_range")),
        ("Range", factors.get("customer_range")),
        ("ONT minimum applied", "YES" if factors.get("ont_minimum_applied") else "NO"),
        ("Route source", factors.get("location_source")),
    )
    return " · ".join(f"{label}: {value}" for label, value in values if value is not None) or "Not available"



def _format_received_at(
    received_at: datetime,
) -> str:

    value = received_at


    if value.tzinfo is None:

        value = value.replace(
            tzinfo=timezone.utc
        )


    return value.astimezone(
        DISPLAY_TIMEZONE
    ).strftime(
        "%b %d, %Y %I:%M %p %Z"
    )
