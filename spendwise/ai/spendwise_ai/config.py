"""Provider configuration passed to the agent by its host application."""

from dataclasses import dataclass


@dataclass(frozen=True)
class GroqConfig:
    """Groq model, timeout, and estimated token prices; contains no DB secrets."""

    api_key: str = ""
    model: str = "openai/gpt-oss-20b"
    input_cost_per_million: float = 0.075
    output_cost_per_million: float = 0.30
    timeout_seconds: float = 15.0
