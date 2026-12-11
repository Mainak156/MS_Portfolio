"""FastAPI application for the portfolio storefront and RAG concierge."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from openai import OpenAI
from pydantic import BaseModel, Field, field_validator
from starlette.concurrency import iterate_in_threadpool

from app.config import settings
from app.catalog_search import filter_catalog
from app.data_loader import get_profile_data
from app.email_service import (
    send_owner_notification_email,
    send_welcome_email,
)
from app.models import ArchiveEntry, CatalogItem, ProfileData
from app.pdf_export import generate_tailored_pdf
from app.rag_engine import PortfolioRAGEngine
from app.visitor_store import (
    init_visitor_db,
    list_visitors,
    log_visitor_event,
    log_visitor_events,
    register_or_update_visitor,
    verify_session,
)


logger = logging.getLogger(__name__)
project_root = Path(__file__).resolve().parent.parent


class ChatRequest(BaseModel):
    query: str = Field(min_length=1)
    persona: Literal["recruiter", "engineering_manager", "quick_overview"] = (
        "recruiter"
    )
    history: list[dict[str, str]] = Field(default_factory=list)
    top_k: int = Field(default=5, ge=1, le=20)
    active_item_id: str = ""


class CheckoutRequest(BaseModel):
    item_ids: list[str] = Field(default_factory=list)
    role_title: str = ""
    company_name: str = ""
    custom_note: str = ""
    generate_ai_pitch: bool = False


class VisitorLoginRequest(BaseModel):
    name: str
    contact: str
    organization: str
    visitor_role: str
    session_token: str = ""

    @field_validator("name", "contact", "organization", "visitor_role")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if not normalized:
            raise ValueError("This field is required.")
        return normalized


class VisitorEventRequest(BaseModel):
    event_type: Literal["inspect_item", "ask_ai", "pdf_checkout"]
    detail: str = ""


class TelemetryEventRequest(BaseModel):
    event_type: str = Field(min_length=1)
    event_detail: Any = Field(default_factory=dict)


class TelemetryBatchRequest(BaseModel):
    events: list[TelemetryEventRequest] = Field(min_length=1, max_length=100)


def _catalog_groups(
    profile: ProfileData,
) -> tuple[list[CatalogItem], list[CatalogItem], list[ArchiveEntry]]:
    return (
        profile.featured_items,
        profile.secondary_items,
        profile.archive_entries,
    )


def _skills_grouped(profile: ProfileData) -> dict[str, list[str]]:
    return profile.skills_grouped


def _status_message(status: dict[str, Any]) -> str:
    if status.get("configured") is False:
        return "AI concierge unavailable: NVIDIA_API_KEY is not configured."
    if status.get("ready"):
        return "AI concierge is ready."
    return "AI concierge is temporarily unavailable."


def _safe_status(error: Exception | None = None) -> dict[str, Any]:
    status: dict[str, Any] = {
        "configured": bool(settings.nvidia_api_key.strip()),
        "ready": False,
    }
    if error is not None:
        status["error"] = str(error)
    status["message"] = _status_message(status)
    return status


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    application.state.visitor_store_error = None
    try:
        init_visitor_db()
    except Exception as exc:
        application.state.visitor_store_error = str(exc)
        logger.exception("Visitor database initialization failed; continuing startup.")

    profile = get_profile_data()
    application.state.profile = profile
    application.state.rag_engine = None
    application.state.rag_status = _safe_status()

    try:
        engine = PortfolioRAGEngine()
        application.state.rag_engine = engine
        index_result = engine.index_knowledge_base()
        application.state.rag_status = {
            "configured": True,
            "ready": True,
            "message": "AI concierge is ready.",
            "index": index_result,
        }
    except Exception as exc:
        application.state.rag_status = _safe_status(exc)

    yield


app = FastAPI(title=settings.app_title, lifespan=lifespan)
templates = Jinja2Templates(directory=project_root / "templates")

static_dir = project_root / "static"
static_dir.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


def _visitor_token(request: Request) -> str:
    header_token = request.headers.get("X-Visitor-Token", "").strip()
    return header_token or request.cookies.get("visitor_token", "").strip()


def _require_visitor(request: Request) -> dict[str, Any]:
    visitor = verify_session(_visitor_token(request))
    if visitor is None:
        raise HTTPException(status_code=401, detail="Visitor sign-in required.")
    return visitor


def _request_is_https(request: Request) -> bool:
    forwarded_proto = (
        request.headers.get("x-forwarded-proto", "")
        .split(",", 1)[0]
        .strip()
        .lower()
    )
    return request.url.scheme == "https" or forwarded_proto == "https"


@app.post("/api/visitors")
@app.post("/api/visitor/login")
async def visitor_login(
    request: Request,
    payload: VisitorLoginRequest,
    background_tasks: BackgroundTasks,
) -> JSONResponse:
    visitor = register_or_update_visitor(
        name=payload.name,
        contact=payload.contact,
        organization=payload.organization,
        visitor_role=payload.visitor_role,
        session_token=payload.session_token,
    )
    send_welcome = visitor.pop("_welcome_email_needed", False)
    if send_welcome:
        background_tasks.add_task(send_welcome_email, visitor)
    background_tasks.add_task(send_owner_notification_email, visitor)
    response = JSONResponse(
        {
            "visitor": {
                key: value
                for key, value in visitor.items()
                if key != "session_token"
            },
            "session_token": visitor["session_token"],
        }
    )
    response.set_cookie(
        key="visitor_token",
        value=visitor["session_token"],
        httponly=True,
        secure=_request_is_https(request),
        samesite="lax",
        max_age=60 * 60 * 24 * 365,
        path="/",
    )
    return response


@app.get("/api/visitor/me")
async def visitor_me(request: Request) -> dict[str, Any]:
    visitor = verify_session(_visitor_token(request))
    return {"authenticated": visitor is not None, "visitor": visitor}


@app.post("/api/visitor/event")
async def visitor_event(
    request: Request,
    payload: VisitorEventRequest,
) -> dict[str, Any]:
    visitor = _require_visitor(request)
    log_visitor_event(
        visitor["session_token"],
        payload.event_type,
        payload.detail,
    )
    return {"recorded": True}


@app.post("/api/events")
async def telemetry_events(
    request: Request,
    payload: TelemetryBatchRequest,
) -> dict[str, Any]:
    visitor = _require_visitor(request)
    log_visitor_events(
        visitor["session_token"],
        [
            {
                "event_type": event.event_type,
                "event_detail": event.event_detail,
            }
            for event in payload.events
        ],
    )
    return {"recorded": len(payload.events)}


@app.get("/api/admin/visitors")
async def admin_visitors(
    request: Request,
    key: str | None = Query(default=None),
    event_type: str | None = Query(default=None),
) -> dict[str, Any]:
    admin_key = settings.admin_key.strip()
    if admin_key:
        if key != admin_key:
            raise HTTPException(status_code=403, detail="Admin key is invalid.")
    elif request.client is None or request.client.host != "127.0.0.1":
        raise HTTPException(
            status_code=403,
            detail="Admin access is limited to localhost.",
        )
    return {"visitors": list_visitors(event_type)}


@app.get("/")
async def index(request: Request) -> Any:
    profile: ProfileData = request.app.state.profile
    featured, secondary, archive = _catalog_groups(profile)
    education_items = [
        item for item in secondary if item.category == "education"
    ]
    secondary_items = [
        item for item in secondary if item.category != "education"
    ]
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "request": request,
            "profile": profile,
            "featured_items": featured,
            "secondary_items": secondary_items,
            "education_items": education_items,
            "archive_entries": archive,
            "skills_grouped": _skills_grouped(profile),
            "rag_status": request.app.state.rag_status,
        },
    )


@app.get("/api/catalog")
async def catalog(
    request: Request,
    domain: str | None = Query(default=None),
    category: str | None = Query(default=None),
    q: str | None = Query(default=None),
) -> dict[str, Any]:
    profile: ProfileData = request.app.state.profile
    featured, secondary, archive = filter_catalog(
        profile,
        domain,
        category,
        q,
    )
    return {
        "featured_items": [item.model_dump() for item in featured],
        "secondary_items": [item.model_dump() for item in secondary],
        "archive_entries": [entry.model_dump() for entry in archive],
        "skills_grouped": profile.skills_grouped,
    }


def _require_engine(request: Request) -> PortfolioRAGEngine:
    engine = request.app.state.rag_engine
    if engine is None:
        raise HTTPException(
            status_code=503,
            detail=request.app.state.rag_status.get(
                "message",
                "AI concierge is unavailable.",
            ),
        )
    return engine


def _prepend_active_context(
    profile: ProfileData,
    query: str,
    active_item_id: str,
) -> str:
    if not active_item_id:
        return query
    item = next(
        (
            catalog_item
            for catalog_item in profile.all_catalog_items()
            if catalog_item.id == active_item_id
        ),
        None,
    )
    if item is None:
        return query
    context = (
        f"Focused item: {item.title}. "
        f"Subtitle: {item.subtitle}. "
        f"Summary: {item.summary}"
    )
    return f"{context}\n\nUser question: {query}"


@app.post("/api/chat")
async def chat(request: Request, payload: ChatRequest) -> dict[str, Any]:
    visitor = _require_visitor(request)
    log_visitor_event(visitor["session_token"], "ask_ai", payload.query)
    engine = _require_engine(request)
    profile: ProfileData = request.app.state.profile
    query = _prepend_active_context(
        profile,
        payload.query,
        payload.active_item_id,
    )
    try:
        return engine.answer_question(
            query=query,
            persona=payload.persona,
            history=payload.history,
            top_k=payload.top_k,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"AI concierge failed: {exc}",
        ) from exc


@app.post("/api/chat/stream")
async def chat_stream(request: Request, payload: ChatRequest) -> StreamingResponse:
    visitor = _require_visitor(request)
    log_visitor_event(visitor["session_token"], "ask_ai", payload.query)
    engine = request.app.state.rag_engine
    profile: ProfileData = request.app.state.profile
    query = _prepend_active_context(
        profile,
        payload.query,
        payload.active_item_id,
    )

    async def event_stream() -> AsyncIterator[str]:
        async def client_disconnected() -> bool:
            try:
                return await request.is_disconnected()
            except (asyncio.CancelledError, GeneratorExit):
                return True

        try:
            if await client_disconnected():
                return
            if engine is None:
                yield (
                    "data: "
                    + json.dumps(
                        {
                            "error": request.app.state.rag_status.get(
                                "message",
                                "AI concierge is unavailable.",
                            )
                        }
                    )
                    + "\n\n"
                )
                yield "data: [DONE]\n\n"
                return

            sources = engine.retrieve(query=query, top_k=payload.top_k)
            if await client_disconnected():
                return
            yield (
                "data: "
                + json.dumps(
                    {
                        "sources": [
                            {
                                "id": source["id"],
                                "title": source["metadata"].get(
                                    "title",
                                    source["id"],
                                ),
                                "score": source["score"],
                            }
                            for source in sources
                        ]
                    }
                )
                + "\n\n"
            )
            async for chunk in iterate_in_threadpool(
                engine.stream_answer(
                    query=query,
                    persona=payload.persona,
                    history=payload.history,
                    top_k=payload.top_k,
                )
            ):
                if await client_disconnected():
                    return
                yield f"data: {json.dumps({'delta': chunk})}\n\n"
        except (asyncio.CancelledError, GeneratorExit):
            return
        except Exception as exc:
            if await client_disconnected():
                return
            yield (
                "data: "
                + json.dumps({"error": f"AI concierge failed: {exc}"})
                + "\n\n"
            )

        if await client_disconnected():
            return
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


def _selected_catalog_items(
    profile: ProfileData,
    item_ids: list[str],
) -> list[CatalogItem]:
    all_items = profile.all_catalog_items()
    if not item_ids:
        return profile.featured_items[:3]
    requested = set(item_ids)
    return [item for item in all_items if item.id in requested]


def _generate_pitch(
    selected_items: list[CatalogItem],
    role_title: str,
    company_name: str,
    custom_note: str,
) -> str:
    if not settings.nvidia_api_key.strip():
        return ""
    client = OpenAI(
        api_key=settings.nvidia_api_key,
        base_url=settings.nvidia_base_url,
    )
    target = " ".join(
        part for part in (role_title.strip(), company_name.strip()) if part
    )
    item_titles = ", ".join(item.title for item in selected_items)
    prompt = (
        "Write a concise, factual 2-3 sentence fit pitch for a candidate "
        "targeting this role/company. Use only the supplied portfolio items. "
        f"Target: {target or 'the target role'}\n"
        f"Portfolio items: {item_titles}\n"
        f"Requested emphasis: {custom_note.strip() or 'No extra emphasis.'}\n"
        "Do not invent metrics or claims."
    )
    response = client.chat.completions.create(
        model=settings.nvidia_chat_model,
        messages=[{"role": "user", "content": prompt}],
        stream=False,
    )
    return response.choices[0].message.content or ""


@app.post("/api/checkout/pdf")
async def checkout_pdf(
    request: Request,
    payload: CheckoutRequest,
) -> FileResponse:
    visitor = _require_visitor(request)
    log_visitor_event(
        visitor["session_token"],
        "pdf_checkout",
        json.dumps(
            {
                "item_ids": payload.item_ids,
                "role_title": payload.role_title,
                "company_name": payload.company_name,
            }
        ),
    )
    profile: ProfileData = request.app.state.profile
    selected = _selected_catalog_items(profile, payload.item_ids)
    if payload.item_ids and not selected:
        raise HTTPException(
            status_code=400,
            detail="No matching catalog items were found for item_ids.",
        )
    ai_summary = ""
    if payload.generate_ai_pitch:
        try:
            ai_summary = _generate_pitch(
                selected,
                payload.role_title,
                payload.company_name,
                payload.custom_note,
            )
        except Exception as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Could not generate AI pitch: {exc}",
            ) from exc

    try:
        output_path = generate_tailored_pdf(
            profile,
            selected,
            role_title=payload.role_title,
            company_name=payload.company_name,
            custom_note=payload.custom_note,
            ai_summary=ai_summary,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not generate PDF: {exc}",
        ) from exc

    return FileResponse(
        path=output_path,
        media_type="application/pdf",
        filename=output_path.name,
    )


@app.post("/api/reindex")
async def reindex(
    request: Request,
) -> dict[str, Any]:
    engine = _require_engine(request)
    try:
        index_result = engine.index_knowledge_base(force_reindex=True)
        status = {
            "configured": True,
            "ready": True,
            "message": "AI concierge is ready.",
            "index": index_result,
        }
        request.app.state.rag_status = status
        return status
    except Exception as exc:
        status = _safe_status(exc)
        request.app.state.rag_status = status
        raise HTTPException(
            status_code=502,
            detail=f"Reindex failed: {exc}",
        ) from exc


def attach_storefront_routes(gradio_app: FastAPI) -> FastAPI:
    """Prepend storefront routes to a Gradio ASGI app."""
    gradio_app.router.routes[:0] = app.router.routes
    return gradio_app
