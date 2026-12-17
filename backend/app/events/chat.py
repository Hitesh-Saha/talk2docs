import json
import logging
import re
import time
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy.orm import Session as DBSession, joinedload

from app.core.socket import get_user_from_socket_cookies, sio
from app.db.database import SessionLocal
from app.db.qdrant import qdrant_client
from app.models.orm import Chat, Document, Session, User
from app.services.llm.catalog import resolve_chat_llm_config, resolve_embedding_config
from app.services.llm.client import stream_response
from app.services.llm.vector_store import search_similar

logger = logging.getLogger(__name__)

# sid -> user_id mapping for connected clients
clients: dict[str, str] = {}


@sio.on("connect")
async def handle_connect(sid: str, environ: dict[str, Any]):
    """Authenticate and register a newly connected Socket.IO client."""
    user_id = get_user_from_socket_cookies(environ)
    logger.info("Socket connection attempt - SID: %s, User ID: %s", sid, user_id)

    if user_id is None:
        logger.warning("Unauthenticated socket connection rejected: %s", sid)
        return False

    clients[sid] = user_id
    logger.info("Client connected: %s (user_id=%s)", sid, user_id)
    return True


@sio.on("disconnect")
async def handle_disconnect(sid: str, reason: str | None = None) -> None:
    """Clean up state when a Socket.IO client disconnects."""
    try:
        user_id = clients.pop(sid, None)
        logger.info("Client disconnected: %s (user_id=%s), reason: %s", sid, user_id, reason)
    except Exception as exc:
        logger.error("Error in disconnect handler for %s: %s", sid, exc)


def _extract_error_message(raw_error: str) -> str:
    """Pull a concise message out of raw SDK/JSON error strings if present."""
    match = re.search(r'"message"\s*:\s*"([^"]+)"', raw_error)
    if match:
        return match.group(1).strip()
    try:
        parsed = json.loads(raw_error)
        if isinstance(parsed, dict):
            nested = parsed.get("error", parsed)
            if isinstance(nested, dict) and isinstance(nested.get("message"), str):
                return nested["message"].strip()
    except Exception:
        pass
    return ""


def _format_llm_error(err: Exception, provider: str | None = None) -> str:
    """Convert raw provider SDK exceptions into a concise, user-friendly message."""
    if isinstance(err, ValueError):
        return str(err)

    raw = str(err)
    lower = raw.lower()
    provider_label = {
        "google": "Google Gemini",
        "openai": "OpenAI",
        "anthropic": "Anthropic",
    }.get(provider or "", "AI provider")

    if any(
        token in lower
        for token in (
            "api_key_invalid",
            "api key not valid",
            "invalid_api_key",
            "incorrect api key",
            "authentication_error",
            "invalid x-api-key",
            "unauthorized",
        )
    ):
        return f"Your {provider_label} API key is invalid. Please update it in Settings and try again."

    if any(token in lower for token in ("resource_exhausted", "rate_limit", "rate limit", "quota", "429")):
        return f"{provider_label} rate limit or quota was exceeded. Please check your billing/quota or try again shortly."

    if any(token in lower for token in ("model_not_found", "not_found", "does not exist", "is not found")):
        return f"The selected model is not available for your {provider_label} account. Please choose another model in Settings."

    extracted = _extract_error_message(raw)
    if extracted:
        return f"{provider_label} error: {extracted}"

    return f"Unable to generate a response from {provider_label}. Please check your model and API key in Settings."


_GREETING_PATTERN = re.compile(
    r"^(hi+|hello+|hey+|yo|hola|namaste|good\s+(morning|afternoon|evening)|"
    r"thanks|thank\s+you|thx|ok|okay|cool|great|bye|goodbye)[!.\s]*$",
    re.IGNORECASE,
)


def _should_skip_rag(message: str) -> bool:
    """Skip vector search for brief greetings or acknowledgements."""
    return bool(_GREETING_PATTERN.match(message.strip()))


_GITHUB_FILE_MARKER_RE = re.compile(r"^---\s+([^\n]+?)\s+---\s*$", re.MULTILINE)


def _extract_citation_file_path(content: str, metadata: dict[str, Any]) -> str | None:
    """Resolve an exact file path or URL from Qdrant metadata or GitHub chunk markers."""
    explicit = metadata.get("file_path") or metadata.get("source")
    if isinstance(explicit, str) and explicit.strip():
        return explicit.strip()

    markers = [m.strip() for m in _GITHUB_FILE_MARKER_RE.findall(content) if m.strip()]
    if markers:
        return ", ".join(dict.fromkeys(markers))
    return None


def _build_rag_context(search_results: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
    """Format unique retrieved chunks as numbered excerpts and build citation entries."""
    context_parts: list[str] = []
    candidates: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    for result in search_results:
        content = (result.get("content") or "").strip()
        if not content:
            continue
        metadata = result.get("metadata") or {}
        source_name = str(metadata.get("source_name", "Unknown Source"))
        dedup_key = (source_name, " ".join(content.split()))
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        idx = len(candidates) + 1
        context_parts.append(f"[{idx}] Source: {source_name}\n{content}")
        snippet = content[:200] + ("..." if len(content) > 200 else "")
        raw_score = result.get("score")
        candidates.append(
            {
                "source_name": source_name,
                "source_type": metadata.get("source_type"),
                "doc_id": metadata.get("doc_id"),
                "file_path": _extract_citation_file_path(content, metadata),
                "chunk_index": metadata.get("chunk_index"),
                "total_chunks": metadata.get("total_chunks"),
                "score": round(float(raw_score), 4) if raw_score is not None else None,
                "chunk_text": snippet,
                "full_content": content,
            }
        )

    return "\n\n".join(context_parts), candidates


def _extract_used_citations(
    response_text: str,
    candidates: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return only the unique citations actually referenced via `[N]` markers."""
    if not response_text or not candidates:
        return []

    referenced_indices: list[int] = []
    for group in re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", response_text):
        for raw_idx in group.split(","):
            idx = int(raw_idx.strip())
            if 1 <= idx <= len(candidates) and idx not in referenced_indices:
                referenced_indices.append(idx)

    return [candidates[idx - 1] for idx in referenced_indices]


def _msg_dict(msg: Chat) -> dict:
    """Serialize a Chat ORM row to a plain dict for socket emission."""
    return {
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
        "created_at": msg.created_at.isoformat() if msg.created_at else None,
    }


async def _emit_status(sid: str, label: str) -> None:
    """Emit a lightweight current status label while waiting for the first token."""
    await sio.emit("message_status", {"label": label}, to=sid)


@sio.on("send_message")
async def handle_send_message(sid: str, data: dict[str, Any]) -> None:
    """Handle `send_message` by persisting the prompt, running RAG, and streaming the reply.

    Emits (in order):
        message_saved   — the persisted user Chat row
        message_chunk   — zero or more streaming text chunks  {"chunk": "..."}
        message_done    — the persisted assistant Chat row
        message_error   — on any failure                      {"message": "..."}
    """
    message_content = data.get("message", "").strip()
    session_id = data.get("session_id", "").strip()
    provider_override = (data.get("provider") or "").strip() or None
    model_override = (data.get("model") or "").strip() or None
    raw_doc_ids = data.get("doc_ids")
    requested_doc_ids = (
        list(dict.fromkeys(str(doc_id).strip() for doc_id in raw_doc_ids if str(doc_id).strip()))
        if isinstance(raw_doc_ids, list)
        else []
    )

    if not message_content:
        await sio.emit("message_error", {"message": "Message content is required"}, to=sid)
        return
    if not session_id:
        await sio.emit("message_error", {"message": "Session ID is required"}, to=sid)
        return

    user_id = clients.get(sid)
    if user_id is None:
        await sio.emit("message_error", {"message": "Not authenticated"}, to=sid)
        return

    db: DBSession = SessionLocal()
    try:
        chat_session = (
            db.query(Session)
            .filter(Session.id == session_id, Session.user_id == user_id)
            .first()
        )
        if not chat_session:
            await sio.emit("message_error", {"message": "Session not found"}, to=sid)
            return

        user_msg = Chat(
            id=str(uuid4()),
            session_id=session_id,
            role="user",
            content=message_content,
            citations=[],
            created_at=datetime.now(timezone.utc),
        )
        db.add(user_msg)
        db.commit()
        db.refresh(user_msg)
        await sio.emit("message_saved", _msg_dict(user_msg), to=sid)

        turn_started_at = time.perf_counter()

        user = (
            db.query(User)
            .options(joinedload(User.profile))
            .filter(User.id == user_id)
            .first()
        )
        profile = user.profile if user else None

        history_rows = list(
            reversed(
                db.query(Chat)
                .filter(Chat.session_id == session_id)
                .order_by(Chat.created_at.desc())
                .limit(12)
                .all()
            )
        )
        conversation_history = [
            {"role": row.role, "content": row.content}
            for row in history_rows
        ]

        scoped_doc_ids: list[str] | None = None
        should_run_rag = not _should_skip_rag(message_content)
        if should_run_rag and requested_doc_ids:
            matched_rows = (
                db.query(Document.id)
                .filter(
                    Document.user_id == user_id,
                    Document.status == "completed",
                    Document.id.in_(requested_doc_ids),
                )
                .all()
            )
            scoped_doc_ids = [row.id for row in matched_rows]
            has_completed_docs = len(scoped_doc_ids) > 0
        else:
            has_completed_docs = (
                should_run_rag
                and db.query(Document.id)
                .filter(Document.user_id == user_id, Document.status == "completed")
                .first()
                is not None
            )

        if has_completed_docs:
            await _emit_status(
                sid,
                f"Searching {len(scoped_doc_ids)} scoped source(s)…"
                if scoped_doc_ids
                else "Searching documents…",
            )
            try:
                embedding_provider, embedding_model, embedding_api_key, _ = resolve_embedding_config(profile)
                search_results = await search_similar(
                    user_id,
                    message_content,
                    embedding_api_key,
                    qdrant_client,
                    k=4,
                    embedding_provider=embedding_provider,
                    embedding_model=embedding_model,
                    doc_ids=scoped_doc_ids,
                )
            except Exception as search_err:
                logger.warning("Vector search failed (continuing without context): %s", search_err)
                search_results = []
        else:
            search_results = []

        context, candidate_citations = _build_rag_context(search_results)
        system_message = (
            "You are a helpful AI assistant. Use the numbered document excerpts below "
            "only when they are relevant to answering the user's question. "
            "Whenever you use information from an excerpt, cite it inline using its "
            "number such as [1] or [2]. For greetings, general conversation, or answers "
            "that do not rely on the excerpts, respond naturally without adding any [N] "
            "citation markers.\n\n"
            f"Document excerpts:\n{context}"
            if context
            else (
                "You are a helpful AI assistant. Answer the user's question to the best of "
                "your ability. No document context is available right now."
            )
        )

        full_response = ""
        provider = None
        model = None
        llm_failed = False
        usage_stats: dict[str, int] = {}
        try:
            provider, model, chat_api_key = resolve_chat_llm_config(
                profile,
                provider_override=provider_override,
                model_override=model_override,
            )
            await _emit_status(sid, f"Generating response with {model}…")
            async for chunk in stream_response(
                messages=conversation_history,
                api_key=chat_api_key,
                system_message=system_message,
                provider=provider,
                model=model,
                usage_out=usage_stats,
            ):
                full_response += chunk
                await sio.emit("message_chunk", {"chunk": chunk}, to=sid)
        except Exception as llm_err:
            llm_failed = True
            logger.error("LLM streaming failed: %s", llm_err)
            fallback = _format_llm_error(llm_err, provider=provider)
            full_response = fallback
            await sio.emit("message_chunk", {"chunk": fallback}, to=sid)

        latency_ms = max(1, int((time.perf_counter() - turn_started_at) * 1000))
        citations = (
            []
            if llm_failed
            else _extract_used_citations(full_response, candidate_citations)
        )

        assistant_msg = Chat(
            id=str(uuid4()),
            session_id=session_id,
            role="assistant",
            content=full_response,
            citations=citations,
            prompt_tokens=usage_stats.get("prompt_tokens"),
            completion_tokens=usage_stats.get("completion_tokens"),
            total_tokens=usage_stats.get("total_tokens"),
            latency_ms=latency_ms if not llm_failed else None,
            model=model,
            provider=provider,
            created_at=datetime.now(timezone.utc),
        )
        db.add(assistant_msg)
        db.commit()
        db.refresh(assistant_msg)
        await sio.emit("message_done", _msg_dict(assistant_msg), to=sid)

    except Exception as exc:
        logger.exception("Unhandled error in handle_send_message for %s: %s", sid, exc)
        await sio.emit("message_error", {"message": str(exc)}, to=sid)
    finally:
        db.close()
