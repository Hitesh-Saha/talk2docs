import math
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session as DBSession

from app.core.security import get_current_user
from app.db.database import get_db
from app.models.orm import Chat, Session
from app.schemas.session import SessionCreate, SessionUpdate

session_router = APIRouter()


def _get_owned_session(db: DBSession, session_id: str, user_id: str) -> Session:
    session = (
        db.query(Session)
        .filter(Session.id == session_id, Session.user_id == user_id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


def _serialize_session(session: Session) -> dict:
    return {
        "id": session.id,
        "title": session.title,
        "created_at": session.created_at,
        "archived": session.archived,
    }


@session_router.get("/sessions")
async def get_sessions(
    user_id: str = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    sessions = (
        db.query(Session)
        .filter(Session.user_id == user_id)
        .order_by(Session.created_at.desc())
        .all()
    )
    return [_serialize_session(session) for session in sessions]


@session_router.post("/sessions")
async def create_session(
    data: SessionCreate,
    user_id: str = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    session = Session(
        id=str(uuid.uuid4()),
        user_id=user_id,
        title=data.title or "New Session",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return _serialize_session(session)


@session_router.patch("/sessions/{session_id}")
async def update_session(
    session_id: str,
    data: SessionUpdate,
    user_id: str = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    session = _get_owned_session(db, session_id, user_id)

    if data.title is not None:
        cleaned_title = data.title.strip()
        if not cleaned_title:
            raise HTTPException(status_code=400, detail="Session title cannot be empty")
        session.title = cleaned_title

    if data.archived is not None:
        session.archived = data.archived

    db.commit()
    db.refresh(session)
    return _serialize_session(session)


@session_router.get("/sessions/{session_id}/chats")
async def get_chats(
    session_id: str,
    user_id: str = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    session = _get_owned_session(db, session_id, user_id)
    messages = (
        db.query(Chat)
        .filter(Chat.session_id == session.id)
        .order_by(Chat.created_at.asc())
        .all()
    )
    return [
        {
            "id": msg.id,
            "session_id": msg.session_id,
            "role": msg.role,
            "content": msg.content,
            "citations": msg.citations or [],
            "prompt_tokens": msg.prompt_tokens,
            "completion_tokens": msg.completion_tokens,
            "total_tokens": msg.total_tokens,
            "latency_ms": msg.latency_ms,
            "model": msg.model,
            "provider": msg.provider,
            "created_at": msg.created_at,
        }
        for msg in messages
    ]


@session_router.get("/analytics/usage")
async def get_usage_analytics(
    user_id: str = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    """Aggregate prompt/completion token usage and response latency across the user's sessions."""
    rows = (
        db.query(Chat, Session.title)
        .join(Session, Chat.session_id == Session.id)
        .filter(Session.user_id == user_id, Chat.role == "assistant")
        .order_by(Chat.created_at.asc())
        .all()
    )

    total_prompt = 0
    total_completion = 0
    total_tokens = 0
    latencies: list[int] = []

    cutoff_date = (datetime.now(timezone.utc) - timedelta(days=30)).date()
    daily_buckets: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "latencies": [],
            "responses": 0,
        }
    )
    session_buckets: dict[str, dict[str, Any]] = {}

    for msg, session_title in rows:
        p_tok = msg.prompt_tokens or 0
        c_tok = msg.completion_tokens or 0
        t_tok = msg.total_tokens if msg.total_tokens is not None else (p_tok + c_tok)

        total_prompt += p_tok
        total_completion += c_tok
        total_tokens += t_tok
        if msg.latency_ms is not None:
            latencies.append(msg.latency_ms)

        if msg.created_at:
            dt = msg.created_at
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            day = dt.astimezone(timezone.utc).date()
            if day >= cutoff_date:
                bucket = daily_buckets[day.isoformat()]
                bucket["prompt_tokens"] += p_tok
                bucket["completion_tokens"] += c_tok
                bucket["total_tokens"] += t_tok
                bucket["responses"] += 1
                if msg.latency_ms is not None:
                    bucket["latencies"].append(msg.latency_ms)

        sess = session_buckets.setdefault(
            msg.session_id,
            {
                "session_id": msg.session_id,
                "title": session_title or "Untitled Chat",
                "responses": 0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "latencies": [],
                "last_activity": msg.created_at,
                "model": msg.model,
            },
        )
        sess["responses"] += 1
        sess["prompt_tokens"] += p_tok
        sess["completion_tokens"] += c_tok
        sess["total_tokens"] += t_tok
        if msg.latency_ms is not None:
            sess["latencies"].append(msg.latency_ms)
        if msg.model:
            sess["model"] = msg.model
        if msg.created_at and (sess["last_activity"] is None or msg.created_at > sess["last_activity"]):
            sess["last_activity"] = msg.created_at

    avg_latency_ms = round(sum(latencies) / len(latencies)) if latencies else None
    p95_latency_ms = None
    if latencies:
        sorted_lat = sorted(latencies)
        p95_idx = min(len(sorted_lat) - 1, max(0, math.ceil(0.95 * len(sorted_lat)) - 1))
        p95_latency_ms = sorted_lat[p95_idx]

    daily = [
        {
            "date": day_str,
            "prompt_tokens": data["prompt_tokens"],
            "completion_tokens": data["completion_tokens"],
            "total_tokens": data["total_tokens"],
            "responses": data["responses"],
            "avg_latency_ms": (
                round(sum(data["latencies"]) / len(data["latencies"]))
                if data["latencies"]
                else None
            ),
        }
        for day_str, data in sorted(daily_buckets.items())
    ]

    sessions_list = sorted(
        (
            {
                "session_id": item["session_id"],
                "title": item["title"],
                "responses": item["responses"],
                "prompt_tokens": item["prompt_tokens"],
                "completion_tokens": item["completion_tokens"],
                "total_tokens": item["total_tokens"],
                "avg_latency_ms": (
                    round(sum(item["latencies"]) / len(item["latencies"]))
                    if item["latencies"]
                    else None
                ),
                "model": item["model"],
                "last_activity": item["last_activity"].isoformat() if item["last_activity"] else None,
            }
            for item in session_buckets.values()
        ),
        key=lambda x: x["last_activity"] or "",
        reverse=True,
    )[:15]

    return {
        "summary": {
            "total_responses": len(rows),
            "total_prompt_tokens": total_prompt,
            "total_completion_tokens": total_completion,
            "total_tokens": total_tokens,
            "avg_latency_ms": avg_latency_ms,
            "p95_latency_ms": p95_latency_ms,
        },
        "daily": daily,
        "sessions": sessions_list,
    }


@session_router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    user_id: str = Depends(get_current_user),
    db: DBSession = Depends(get_db),
):
    _get_owned_session(db, session_id, user_id)
    db.query(Chat).filter(Chat.session_id == session_id).delete()
    db.query(Session).filter(Session.id == session_id, Session.user_id == user_id).delete()
    db.commit()
    return {"message": "Session deleted successfully"}
