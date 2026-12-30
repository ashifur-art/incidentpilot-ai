from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from infrastructure.ai.langgraph_triage_adapter import LangGraphTriageAdapter
from infrastructure.ai.triage_factory import TriageSettings, build_triage_service


@dataclass
class _DummyFallback:
    name: str = "rule-fallback"


class _DummyLLMClient:
    async def complete_structured(self, prompt: str, schema: Any) -> dict[str, Any]:
        return {"severity": "high", "summary": prompt}


def test_triage_settings_defaults() -> None:
    settings = TriageSettings()
    assert settings.provider == "rule"
    assert settings.timeout_seconds == 8.0
    assert settings.failure_threshold == 3
    assert settings.cooldown_seconds == 60.0


def test_triage_settings_from_env_normalizes_values(monkeypatch: Any) -> None:
    monkeypatch.setenv("TRIAGE_PROVIDER", "  LangGraph  ")
    monkeypatch.setenv("TRIAGE_TIMEOUT_SECONDS", "12.5")
    monkeypatch.setenv("TRIAGE_FAILURE_THRESHOLD", "5")
    monkeypatch.setenv("TRIAGE_COOLDOWN_SECONDS", "120.0")

    settings = TriageSettings.from_env()
    assert settings.provider == "langgraph"
    assert settings.timeout_seconds == 12.5
    assert settings.failure_threshold == 5
    assert settings.cooldown_seconds == 120.0


def test_build_triage_service_defaults_to_fallback() -> None:
    fallback = _DummyFallback()
    service = build_triage_service(fallback, llm_client=_DummyLLMClient())
    assert service is fallback


def test_build_triage_service_falls_back_when_llm_client_missing() -> None:
    fallback = _DummyFallback()
    settings = TriageSettings(provider="langgraph")
    service = build_triage_service(fallback, llm_client=None, settings=settings)
    assert service is fallback


def test_build_triage_service_returns_langgraph_adapter_with_config() -> None:
    fallback = _DummyFallback()
    llm = _DummyLLMClient()
    settings = TriageSettings(
        provider="langgraph",
        timeout_seconds=3.5,
        failure_threshold=2,
        cooldown_seconds=15.0,
    )

    service = build_triage_service(fallback, llm_client=llm, settings=settings)
    assert isinstance(service, LangGraphTriageAdapter)
    assert service._llm is llm
    assert service._fallback is fallback
    assert service._timeout_seconds == 3.5
    assert service._failure_threshold == 2
    assert service._cooldown_seconds == 15.0
