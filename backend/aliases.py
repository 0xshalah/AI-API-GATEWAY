"""Default model alias routing table.

Mappings can be overridden in MongoDB (collection: `model_aliases`).
The provider field references env-var keys (OPENROUTER_API_KEY, etc).
Keys themselves never leave the backend.
"""

DEFAULT_ALIASES = [
    {
        "alias": "cheap",
        "description": "Small/fast model for trivial tasks.",
        "provider": "openrouter",
        "provider_model": "meta-llama/llama-3.1-8b-instruct",
        "fallback_provider": "openai",
        "fallback_model": "gpt-4o-mini",
        "enabled": True,
    },
    {
        "alias": "coding-fast",
        "description": "Fast coding-focused model.",
        "provider": "openrouter",
        "provider_model": "qwen/qwen3-coder",
        "fallback_provider": "openai",
        "fallback_model": "gpt-4.1-mini",
        "enabled": True,
    },
    {
        "alias": "reasoning",
        "description": "Stronger reasoning model.",
        "provider": "openrouter",
        "provider_model": "anthropic/claude-3.5-sonnet",
        "fallback_provider": "openai",
        "fallback_model": "gpt-4.1",
        "enabled": True,
    },
    {
        "alias": "long-context",
        "description": "Long context window model.",
        "provider": "openrouter",
        "provider_model": "google/gemini-2.5-pro",
        "fallback_provider": "openai",
        "fallback_model": "gpt-4.1",
        "enabled": True,
    },
]


def get_provider_config_static(provider_id: str) -> dict | None:
    for p in PROVIDERS:
        if p["id"] == provider_id:
            return p
    return None


PROVIDERS = [
    {
        "id": "openrouter",
        "name": "OpenRouter",
        "env_var": "OPENROUTER_API_KEY",
        "base_url": "https://openrouter.ai/api/v1",
        "adapter": "openai_compatible",
    },
    {
        "id": "openai",
        "name": "OpenAI",
        "env_var": "OPENAI_API_KEY",
        "base_url": "https://api.openai.com/v1",
        "adapter": "openai_compatible",
    },
    {
        "id": "groq",
        "name": "Groq",
        "env_var": "GROQ_API_KEY",
        "base_url": "https://api.groq.com/openai/v1",
        "adapter": "openai_compatible",
    },
    {
        "id": "gemini",
        "name": "Google Gemini",
        "env_var": "GEMINI_API_KEY",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "adapter": "openai_compatible",
    },
    {
        "id": "anthropic",
        "name": "Anthropic",
        "env_var": "ANTHROPIC_API_KEY",
        "base_url": "https://api.anthropic.com/v1",
        "adapter": "anthropic_native",  # structure only; not active
    },
]

