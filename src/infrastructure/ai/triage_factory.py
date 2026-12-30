from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from infrastructure.ai.langgraph_triage_adapter import (
    AsyncStructuredLLM,
    LangGraphTriageAdapter,
)


@dataclass(frozen=True)
class TriageSettings:
    provider: str = "rule"
    timeout_seconds: float = 8.0
    failure_threshold: int = 3
    cooldown_seconds: float = 60.0

    @classmethod
    def from_env(cls) -> "TriageSettings":
        return cls(
            provider=os.getenv("TRIAGE_PROVIDER", "rule").strip().lower(),
            timeout_seconds=float(os.getenv("TRIAGE_TIMEOUT_SECONDS", "8.0")),
            failure_threshold=int(os.getenv("TRIAGE_FAILURE_THRESHOLD", "3")),
            cooldown_seconds=float(os.getenv("TRIAGE_COOLDOWN_SECONDS", "60.0")),
        )


def build_triage_service(
    fallback_adapter: Any,
    *,
    llm_client: AsyncStructuredLLM | None = None,
    settings: TriageSettings | None = None,
) -> Any:
    """Return LangGraphTriageAdapter when enabled and LLM client is provided; else fallback."""
    cfg = settings or TriageSettings.from_env()
    if cfg.provider == "langgraph" and llm_client is not None:
        return LangGraphTriageAdapter(
            llm_client=llm_client,
            fallback_adapter=fallback_adapter,
            timeout_seconds=cfg.timeout_seconds,
            failure_threshold=cfg.failure_threshold,
            cooldown_seconds=cfg.cooldown_seconds,
        )
    return fallback_adapter
