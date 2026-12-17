import re
from typing import Any, Dict

PROVIDER_CATALOG: Dict[str, Dict[str, Any]] = {
    "google": {
        "id": "google",
        "label": "Google Gemini",
        "key_placeholder": "AIzaSy...",
        "models": [
            {"id": "gemini-4-hydrogen", "label": "Gemini 4 Hydrogen"},
            {"id": "gemini-4-neon", "label": "Gemini 4 Neon"},
            {"id": "gemini-4-carbon", "label": "Gemini 4 Carbon"},
            {"id": "gemini-3.8-flash", "label": "Gemini 3.8 Flash"},
        ],
    },
    "openai": {
        "id": "openai",
        "label": "OpenAI",
        "key_placeholder": "sk-...",
        "models": [
            {"id": "gpt-4o", "label": "GPT-4o"},
            {"id": "gpt-4o-mini", "label": "GPT-4o Mini"},
            {"id": "gpt-4.1", "label": "GPT-4.1"},
            {"id": "gpt-4.1-mini", "label": "GPT-4.1 Mini"},
            {"id": "o3-mini", "label": "o3-mini"},
        ],
    },
    "anthropic": {
        "id": "anthropic",
        "label": "Anthropic",
        "key_placeholder": "sk-ant-...",
        "models": [
            {"id": "claude-sonnet-4-20250514", "label": "Claude Sonnet 4"},
            {"id": "claude-3-7-sonnet-latest", "label": "Claude 3.7 Sonnet"},
            {"id": "claude-3-5-sonnet-latest", "label": "Claude 3.5 Sonnet"},
            {"id": "claude-3-5-haiku-latest", "label": "Claude 3.5 Haiku"},
        ],
    },
}

EMBEDDING_CATALOG: Dict[str, Dict[str, Any]] = {
    "google": {
        "id": "google",
        "label": "Google Gemini",
        "requires_key": True,
        "key_placeholder": "AIzaSy...",
        "models": [
            {"id": "gemini-embedding-2", "label": "Gemini Embedding 2", "dimensions": 768},
            {"id": "gemini-embedding-001", "label": "Gemini Embedding 001", "dimensions": 768},
        ],
    },
    "openai": {
        "id": "openai",
        "label": "OpenAI",
        "requires_key": True,
        "key_placeholder": "sk-...",
        "models": [
            {"id": "text-embedding-3-small", "label": "Text Embedding 3 Small", "dimensions": 1536},
            {"id": "text-embedding-3-large", "label": "Text Embedding 3 Large", "dimensions": 3072},
            {"id": "text-embedding-ada-002", "label": "Text Embedding Ada 002", "dimensions": 1536},
        ],
    },
    "ollama": {
        "id": "ollama",
        "label": "Ollama (Local)",
        "requires_key": False,
        "key_placeholder": "http://localhost:11434",
        "models": [
            {"id": "nomic-embed-text", "label": "Nomic Embed Text", "dimensions": 768},
            {"id": "mxbai-embed-large", "label": "MxBai Embed Large", "dimensions": 1024},
            {"id": "all-minilm", "label": "All-MiniLM", "dimensions": 384},
        ],
    },
}

_PROVIDER_ALIASES = {
    "google": "google",
    "gemini": "google",
    "openai": "openai",
    "anthropic": "anthropic",
    "claude": "anthropic",
    "ollama": "ollama",
}


def canonical_provider(provider: str | None) -> str:
    """Normalize provider names and aliases to canonical lowercase provider IDs."""
    if not provider:
        return "google"
    return _PROVIDER_ALIASES.get(provider.strip().lower(), provider.strip().lower())


def infer_provider_from_model(model: str | None) -> str:
    """Infer chat provider ID from a model identifier when not explicitly stored."""
    if not model:
        return "google"
    m = model.strip().lower()
    if m.startswith(("gpt-", "o1", "o3", "o4")):
        return "openai"
    if m.startswith("claude-"):
        return "anthropic"
    return "google"


def infer_embedding_provider_from_model(model: str | None) -> str:
    """Infer embedding provider ID from an embedding model identifier."""
    if not model:
        return "google"
    m = model.strip().lower()
    if m.startswith("text-embedding-3-") or m == "text-embedding-ada-002":
        return "openai"
    if m in ("nomic-embed-text", "mxbai-embed-large", "all-minilm"):
        return "ollama"
    return "google"


def get_embedding_dimension(provider: str, model: str | None = None) -> int:
    """Return vector dimensionality for the given embedding provider and model."""
    resolved_provider = canonical_provider(provider)
    provider_meta = EMBEDDING_CATALOG.get(resolved_provider)
    if not provider_meta:
        return 768
    target_model = (model or "").strip()
    if target_model:
        for item in provider_meta["models"]:
            if item["id"] == target_model:
                return int(item["dimensions"])
    return int(provider_meta["models"][0]["dimensions"])


def sanitize_collection_part(value: str) -> str:
    """Sanitize a provider or model string for safe Qdrant collection naming."""
    return re.sub(r"[^a-zA-Z0-9_]+", "_", value.strip()).strip("_").lower()


def normalize_api_keys(raw_keys: Dict[str, Any] | None) -> Dict[str, str]:
    """Normalize stored API keys to canonical lowercase provider IDs."""
    if not isinstance(raw_keys, dict):
        return {}
    normalized: Dict[str, str] = {}
    for key, value in raw_keys.items():
        if not isinstance(value, str):
            continue
        provider = canonical_provider(key)
        stripped = value.strip()
        if stripped:
            normalized[provider] = stripped
    return normalized


def default_models_config() -> dict:
    """Return initial chat and embedding catalog config for a new user profile."""
    return {
        "default_provider": "",
        "default_model": "",
        "available_models": [
            m["id"]
            for provider in PROVIDER_CATALOG.values()
            for m in provider["models"]
        ],
        "embedding_provider": "",
        "embedding_model": "",
        "available_embedding_models": [
            m["id"]
            for provider in EMBEDDING_CATALOG.values()
            for m in provider["models"]
        ],
    }


def normalize_models_config(raw_config: dict | None) -> dict:
    """Ensure `models_config` preserves explicit selections without forcing defaults."""
    config = dict(raw_config or {})
    default_model = str(config.get("default_model") or "").strip()
    raw_provider = config.get("default_provider")
    if raw_provider:
        config["default_provider"] = canonical_provider(raw_provider)
    elif default_model:
        config["default_provider"] = infer_provider_from_model(default_model)
    else:
        config["default_provider"] = ""
    config["default_model"] = default_model

    embedding_model = str(config.get("embedding_model") or "").strip()
    raw_emb_provider = config.get("embedding_provider")
    if raw_emb_provider:
        config["embedding_provider"] = canonical_provider(raw_emb_provider)
    elif embedding_model:
        config["embedding_provider"] = infer_embedding_provider_from_model(embedding_model)
    else:
        config["embedding_provider"] = ""
    config["embedding_model"] = embedding_model
    return config


def resolve_embedding_config(profile: Any) -> tuple[str, str, str, int]:
    """Resolve `(provider, model, api_key, dimensions)` for embeddings from a profile."""
    models_config = getattr(profile, "models_config", None) if profile else None
    if not isinstance(models_config, dict):
        models_config = {}

    model = str(models_config.get("embedding_model") or "").strip()
    if not model:
        raise ValueError(
            "No embedding model configured. Please choose an embedding provider and model in Settings."
        )

    raw_provider = models_config.get("embedding_provider")
    provider = (
        canonical_provider(raw_provider)
        if raw_provider
        else infer_embedding_provider_from_model(model)
    )
    if provider not in EMBEDDING_CATALOG:
        provider = infer_embedding_provider_from_model(model)

    raw_keys = getattr(profile, "api_keys", None) if profile else None
    api_key = normalize_api_keys(raw_keys).get(provider, "")

    provider_meta = EMBEDDING_CATALOG[provider]
    if provider_meta.get("requires_key", True) and not api_key:
        raise ValueError(
            f"No API key configured for {provider_meta['label']} embeddings. Please add it in Settings."
        )

    return provider, model, api_key, get_embedding_dimension(provider, model)


def resolve_chat_llm_config(
    profile: Any,
    provider_override: str | None = None,
    model_override: str | None = None,
) -> tuple[str, str, str]:
    """Resolve `(provider, model, api_key)` for chat generation from a profile."""
    models_config = getattr(profile, "models_config", None) if profile else None
    if not isinstance(models_config, dict):
        models_config = {}

    model = str(model_override or models_config.get("default_model") or "").strip()
    if not model:
        raise ValueError(
            "No chat model configured. Please select a chat provider and model in Settings."
        )

    raw_provider = provider_override or (None if model_override else models_config.get("default_provider"))
    provider = canonical_provider(raw_provider) if raw_provider else infer_provider_from_model(model)
    if provider not in PROVIDER_CATALOG:
        provider = infer_provider_from_model(model)

    raw_keys = getattr(profile, "api_keys", None) if profile else None
    api_key = normalize_api_keys(raw_keys).get(provider, "")

    if not api_key:
        label = PROVIDER_CATALOG.get(provider, {}).get("label", provider.title())
        raise ValueError(f"No API key configured for {label}. Please add it in Settings.")

    return provider, model, api_key
