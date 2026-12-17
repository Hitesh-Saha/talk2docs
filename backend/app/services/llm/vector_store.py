import asyncio
import logging
import re
import uuid
from typing import Any, Dict, List

from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, FieldCondition, Filter, MatchAny, MatchValue, VectorParams

from app.services.llm.catalog import (
    canonical_provider,
    get_embedding_dimension,
    sanitize_collection_part,
)
from app.services.llm.client import get_embeddings_model

logger = logging.getLogger(__name__)

_EMBED_BATCH_SIZE = 50
_MAX_RATE_LIMIT_RETRIES = 6
_RETRY_IN_RE = re.compile(r"retry\s+in\s+([0-9]+(?:\.[0-9]+)?)s", re.IGNORECASE)
_RETRY_DELAY_RE = re.compile(r"retryDelay[\"']?\s*[:=]\s*[\"']?([0-9]+(?:\.[0-9]+)?)s", re.IGNORECASE)


def get_collection_name(
    user_id: str,
    embedding_provider: str,
    embedding_model: str | None = None,
) -> str:
    """Return a Qdrant collection name scoped to user and embedding model.

    Preserves the legacy `user_<id>` name when using Google `gemini-embedding-001`
    so existing indexed documents remain accessible.
    """
    provider = canonical_provider(embedding_provider)
    model = (embedding_model or "").strip()
    if not model:
        raise ValueError("Embedding model must be configured in Settings.")
    if provider == "google" and model == "gemini-embedding-001":
        return f"user_{user_id}"
    return f"user_{user_id}_{sanitize_collection_part(provider)}_{sanitize_collection_part(model)}"


def _ensure_collection(
    qdrant_client: QdrantClient,
    collection_name: str,
    vector_size: int,
) -> None:
    try:
        qdrant_client.get_collection(collection_name)
    except Exception:
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )


def get_vector_store(
    user_id: str,
    api_key: str,
    qdrant_client: QdrantClient,
    embedding_provider: str = "google",
    embedding_model: str | None = None,
) -> QdrantVectorStore:
    """Get or create a Qdrant vector store for a user and embedding configuration."""
    collection_name = get_collection_name(user_id, embedding_provider, embedding_model)
    vector_size = get_embedding_dimension(embedding_provider, embedding_model)
    _ensure_collection(qdrant_client, collection_name, vector_size)

    embeddings = get_embeddings_model(
        api_key=api_key,
        provider=embedding_provider,
        model=embedding_model,
    )
    return QdrantVectorStore(
        client=qdrant_client,
        collection_name=collection_name,
        embedding=embeddings,
    )


def _is_rate_limit_error(exc: Exception) -> bool:
    """Return True for transient RPM/TPM rate-limit errors worth retrying."""
    message = str(exc).lower()
    is_limit = any(
        token in message
        for token in ("429", "resource_exhausted", "rate limit", "ratelimit", "too many requests")
    )
    if not is_limit:
        return False
    # Daily quota exhaustion won't clear within seconds unless a short retry hint is provided.
    if "perday" in message and not _RETRY_IN_RE.search(message) and not _RETRY_DELAY_RE.search(message):
        return False
    return True


def _parse_retry_delay_seconds(exc: Exception, attempt: int) -> float:
    """Extract provider-suggested backoff delay in seconds, with safety buffer."""
    message = str(exc)
    match = _RETRY_IN_RE.search(message) or _RETRY_DELAY_RE.search(message)
    if match:
        parsed = float(match.group(1))
        return max(2.0, min(90.0, parsed + 2.0))
    return min(65.0, 15.0 * (attempt + 1))


async def add_documents(
    user_id: str,
    documents: List[str],
    metadata: List[Dict[str, Any]],
    api_key: str,
    qdrant_client: QdrantClient,
    embedding_provider: str = "google",
    embedding_model: str | None = None,
) -> List[str]:
    """Index text chunks and metadata into the user's Qdrant vector store."""
    vector_store = get_vector_store(
        user_id,
        api_key,
        qdrant_client,
        embedding_provider=embedding_provider,
        embedding_model=embedding_model,
    )
    ids = [
        str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{user_id}_{metadata[i]['doc_id']}_{i}"))
        for i in range(len(metadata))
    ]
    doc_id = str(metadata[0].get("doc_id")) if metadata and metadata[0].get("doc_id") else None

    added_ids: List[str] = []
    try:
        for start in range(0, len(documents), _EMBED_BATCH_SIZE):
            end = start + _EMBED_BATCH_SIZE
            batch_texts = documents[start:end]
            batch_meta = metadata[start:end]
            batch_ids = ids[start:end]

            for attempt in range(_MAX_RATE_LIMIT_RETRIES + 1):
                try:
                    batch_result = await asyncio.to_thread(
                        vector_store.add_texts,
                        texts=batch_texts,
                        metadatas=batch_meta,
                        ids=batch_ids,
                        batch_size=_EMBED_BATCH_SIZE,
                    )
                    added_ids.extend(str(item_id) for item_id in batch_result)
                    break
                except Exception as exc:
                    if attempt >= _MAX_RATE_LIMIT_RETRIES or not _is_rate_limit_error(exc):
                        raise
                    delay = _parse_retry_delay_seconds(exc, attempt)
                    logger.warning(
                        "Embedding rate limit hit on batch %d-%d for doc %s; retrying in %.1fs (attempt %d/%d)",
                        start,
                        end - 1,
                        doc_id,
                        delay,
                        attempt + 1,
                        _MAX_RATE_LIMIT_RETRIES,
                    )
                    await asyncio.sleep(delay)
        return added_ids
    except Exception:
        # Avoid leaving partial orphaned vectors in Qdrant when ingestion fails mid-batch.
        if added_ids and doc_id:
            try:
                await delete_vectors(user_id=user_id, doc_id=doc_id, qdrant_client=qdrant_client)
            except Exception as cleanup_exc:
                logger.warning("Failed to clean up partial vectors for doc %s: %s", doc_id, cleanup_exc)
        raise


async def search_similar(
    user_id: str,
    query: str,
    api_key: str,
    qdrant_client: QdrantClient,
    k: int = 5,
    embedding_provider: str = "google",
    embedding_model: str | None = None,
    doc_ids: List[str] | None = None,
) -> List[Dict[str, Any]]:
    """Search for similar chunks in the active embedding collection, optionally scoped to `doc_ids`."""
    collection_name = get_collection_name(user_id, embedding_provider, embedding_model)
    try:
        info = qdrant_client.get_collection(collection_name)
        if not info.points_count:
            return []
    except Exception:
        return []

    cleaned_doc_ids = list(dict.fromkeys(str(doc_id).strip() for doc_id in (doc_ids or []) if str(doc_id).strip()))
    query_filter = (
        Filter(
            should=[
                FieldCondition(key="metadata.doc_id", match=MatchAny(any=cleaned_doc_ids)),
                FieldCondition(key="doc_id", match=MatchAny(any=cleaned_doc_ids)),
            ]
        )
        if cleaned_doc_ids
        else None
    )

    embeddings = get_embeddings_model(
        api_key=api_key,
        provider=embedding_provider,
        model=embedding_model,
    )
    vector_store = QdrantVectorStore(
        client=qdrant_client,
        collection_name=collection_name,
        embedding=embeddings,
    )
    results = await vector_store.asimilarity_search_with_score(
        query=query,
        k=k * 2,
        filter=query_filter,
    )
    unique_results: List[Dict[str, Any]] = []
    seen_chunks: set[tuple[str, str]] = set()

    for doc, score in results:
        source_name = str(doc.metadata.get("source_name", "Unknown Source"))
        normalized_content = " ".join(doc.page_content.split())
        dedup_key = (source_name, normalized_content)
        if dedup_key in seen_chunks:
            continue
        seen_chunks.add(dedup_key)
        unique_results.append(
            {
                "content": doc.page_content,
                "metadata": doc.metadata,
                "score": score,
            }
        )
        if len(unique_results) >= k:
            break

    return unique_results


async def delete_vectors(
    user_id: str,
    doc_id: str,
    qdrant_client: QdrantClient,
) -> str:
    """Delete vectors associated with `doc_id` across all of the user's collections."""
    prefix = f"user_{user_id}"
    collections = qdrant_client.get_collections().collections
    user_collections = [
        c.name for c in collections if c.name == prefix or c.name.startswith(f"{prefix}_")
    ]

    filters = (
        Filter(must=[FieldCondition(key="metadata.doc_id", match=MatchValue(value=doc_id))]),
        Filter(must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_id))]),
    )

    for collection_name in user_collections:
        for flt in filters:
            points, _ = qdrant_client.scroll(
                collection_name=collection_name,
                scroll_filter=flt,
                with_payload=False,
                with_vector=False,
                limit=1000,
            )
            point_ids = [point.id for point in points]
            if point_ids:
                qdrant_client.delete(collection_name=collection_name, points_selector=point_ids)

    return "deleted"
