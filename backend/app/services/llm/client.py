from functools import lru_cache
from typing import Any, AsyncGenerator, Dict, List

import httpx
from langchain_anthropic import ChatAnthropic
from langchain_core.embeddings import Embeddings
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from app.services.llm.catalog import (
    canonical_provider,
)


class OllamaEmbeddings(Embeddings):
    """Lightweight LangChain Embeddings wrapper for a local Ollama server."""

    def __init__(self, model: str = "nomic-embed-text", base_url: str = "http://localhost:11434") -> None:
        self.model = model
        self.base_url = (base_url or "http://localhost:11434").rstrip("/")
        self._client = httpx.Client(timeout=60.0)

    def _embed(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        resp = self._client.post(
            f"{self.base_url}/api/embed",
            json={"model": self.model, "input": texts},
        )
        resp.raise_for_status()
        return resp.json()["embeddings"]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return self._embed(texts)

    def embed_query(self, text: str) -> List[float]:
        return self._embed([text])[0]


@lru_cache(maxsize=32)
def _cached_embeddings_model(api_key: str, provider: str, model: str) -> Embeddings:
    if provider == "openai":
        return OpenAIEmbeddings(model=model, api_key=api_key)
    if provider == "ollama":
        return OllamaEmbeddings(
            model=model,
            base_url=api_key or "http://localhost:11434",
        )
    return GoogleGenerativeAIEmbeddings(
        model=model,
        google_api_key=api_key,
        output_dimensionality=768,
    )


def get_embeddings_model(
    api_key: str,
    provider: str,
    model: str | None = None,
) -> Embeddings:
    """Instantiate or reuse the cached LangChain embeddings model for the given config."""
    resolved_provider = canonical_provider(provider)
    resolved_model = (model or "").strip()
    if not resolved_model:
        raise ValueError("Embedding model must be configured in Settings.")
    return _cached_embeddings_model(api_key, resolved_provider, resolved_model)


@lru_cache(maxsize=32)
def _cached_chat_model(
    api_key: str,
    provider: str,
    model: str,
) -> ChatGoogleGenerativeAI | ChatOpenAI | ChatAnthropic:
    if provider == "openai":
        return ChatOpenAI(
            model=model,
            api_key=api_key,
            temperature=0.7,
            stream_usage=True,
        )
    if provider == "anthropic":
        return ChatAnthropic(model=model, api_key=api_key, temperature=0.7)

    google_kwargs: Dict[str, Any] = {
        "model": model,
        "google_api_key": api_key,
        "temperature": 0.7,
    }
    if (
        model.lower().startswith(("gemini-4", "gemini-3.8", "gemini-3-"))
        and "flash-lite" not in model.lower()
    ):
        google_kwargs["thinking_level"] = "low"

    return ChatGoogleGenerativeAI(**google_kwargs)


def get_chat_model(
    api_key: str,
    provider: str,
    model: str | None = None,
) -> ChatGoogleGenerativeAI | ChatOpenAI | ChatAnthropic:
    """Instantiate or reuse the cached LangChain chat model for the given config."""
    resolved_provider = canonical_provider(provider)
    resolved_model = (model or "").strip()
    if not resolved_model:
        raise ValueError("Chat model must be configured in Settings.")
    return _cached_chat_model(api_key, resolved_provider, resolved_model)


def _extract_text(content: Any) -> str:
    """Extract plain text from string or multi-block LangChain chunk content."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                text = item.get("text")
                if isinstance(text, str):
                    parts.append(text)
        return "".join(parts)
    return ""


def _build_langchain_messages(
    messages: List[Dict[str, str]],
    system_message: str | None,
) -> List[BaseMessage]:
    """Convert role/content message dicts into LangChain message objects."""
    result: List[BaseMessage] = []
    if system_message:
        result.append(SystemMessage(content=system_message))

    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        if role == "user":
            result.append(HumanMessage(content=content))
        elif role == "assistant":
            result.append(AIMessage(content=content))

    return result


async def generate_response(
    messages: List[Dict[str, str]],
    api_key: str,
    system_message: str | None = None,
    provider: str = "google",
    model: str | None = None,
) -> str:
    """Generate a complete response (non-streaming) using the configured chat model."""
    chat_model = get_chat_model(api_key=api_key, provider=provider, model=model)
    langchain_messages = _build_langchain_messages(messages, system_message)
    response = await chat_model.ainvoke(langchain_messages)
    return _extract_text(response.content)


def _update_usage_from_chunk(chunk: Any, usage_out: Dict[str, int]) -> None:
    """Merge token usage reported on a streamed LangChain chunk into `usage_out`."""
    usage = getattr(chunk, "usage_metadata", None)
    if not isinstance(usage, dict):
        resp_meta = getattr(chunk, "response_metadata", None)
        if isinstance(resp_meta, dict):
            usage = resp_meta.get("usage") or resp_meta.get("usage_metadata") or resp_meta.get("token_usage")
    if not isinstance(usage, dict):
        return

    prompt_val = usage.get("input_tokens")
    if prompt_val is None:
        prompt_val = usage.get("prompt_tokens")
    completion_val = usage.get("output_tokens")
    if completion_val is None:
        completion_val = usage.get("completion_tokens")
    total_val = usage.get("total_tokens")

    if isinstance(prompt_val, (int, float)) and prompt_val >= 0:
        usage_out["prompt_tokens"] = max(usage_out.get("prompt_tokens", 0), int(prompt_val))
    if isinstance(completion_val, (int, float)) and completion_val >= 0:
        usage_out["completion_tokens"] = max(usage_out.get("completion_tokens", 0), int(completion_val))
    if isinstance(total_val, (int, float)) and total_val >= 0:
        usage_out["total_tokens"] = max(usage_out.get("total_tokens", 0), int(total_val))

    if "prompt_tokens" in usage_out or "completion_tokens" in usage_out:
        summed = usage_out.get("prompt_tokens", 0) + usage_out.get("completion_tokens", 0)
        usage_out["total_tokens"] = max(usage_out.get("total_tokens", 0), summed)


async def stream_response(
    messages: List[Dict[str, str]],
    api_key: str,
    system_message: str | None = None,
    provider: str = "google",
    model: str | None = None,
    usage_out: Dict[str, int] | None = None,
) -> AsyncGenerator[str, None]:
    """Stream response chunks asynchronously and optionally record token usage."""
    chat_model = get_chat_model(api_key=api_key, provider=provider, model=model)
    langchain_messages = _build_langchain_messages(messages, system_message)

    async for chunk in chat_model.astream(langchain_messages):
        if usage_out is not None:
            _update_usage_from_chunk(chunk, usage_out)
        text = _extract_text(chunk.content)
        if text:
            yield text
