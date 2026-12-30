from __future__ import annotations

import asyncio
import pytest

from domain.entities.incident import Incident
from domain.enums.incident_enums import IncidentSeverity
from infrastructure.ai.langgraph_triage_adapter import (
    LangGraphTriageAdapter,
    TriageResultDTO,
)


class FakeLLM:
    def __init__(self, behaviors: list[object]) -> None:
        self._behaviors = list(behaviors)
        self.calls = 0

    async def ainvoke_structured(self, prompt: str) -> TriageResultDTO:
        self.calls += 1
        item = self._behaviors.pop(0) if self._behaviors else TriageResultDTO(
            summary="LLM summary",
            root_cause="LLM root cause",
            recommended_actions=["Check logs"],
        )
        if isinstance(item, BaseException):
            raise item
        if isinstance(item, float):
            await asyncio.sleep(item)
        return item


class FakeFallback:
    def __init__(self) -> None:
        self.calls = 0

    async def triage(self, incident: Incident) -> dict[str, str]:
        self.calls += 1
        return {"provider": "rule-fallback", "incident_id": str(incident.id)}


def _make_incident() -> Incident:
    return Incident(
        title="DB pool exhausted",
        service="billing-api",
        environment="prod",
        severity=IncidentSeverity.HIGH,
        error_log="asyncpg timeout",
    )


@pytest.mark.asyncio
async def test_langgraph_triage_happy_path() -> None:
    llm = FakeLLM([
        TriageResultDTO(
            summary="Pool saturation",
            root_cause="Connection leak",
            recommended_actions=["Restart pool", "Inspect queries"],
        )
    ])
    fallback = FakeFallback()
    adapter = LangGraphTriageAdapter(llm, fallback, timeout_seconds=1.0)

    res = await adapter.triage(_make_incident())
    assert isinstance(res, TriageResultDTO)
    assert res.provider == "langgraph-llm"
    assert llm.calls == 1
    assert fallback.calls == 0


@pytest.mark.asyncio
async def test_langgraph_triage_timeout_falls_back() -> None:
    llm = FakeLLM([0.2])
    fallback = FakeFallback()
    adapter = LangGraphTriageAdapter(llm, fallback, timeout_seconds=0.05, failure_threshold=3)

    res = await adapter.triage(_make_incident())
    assert res["provider"] == "rule-fallback"
    assert fallback.calls == 1


@pytest.mark.asyncio
async def test_langgraph_circuit_breaker_opens_after_threshold() -> None:
    llm = FakeLLM([RuntimeError("down"), RuntimeError("down"), RuntimeError("down")])
    fallback = FakeFallback()
    adapter = LangGraphTriageAdapter(
        llm,
        fallback,
        timeout_seconds=0.5,
        failure_threshold=2,
        cooldown_seconds=60.0,
    )

    inc = _make_incident()
    r1 = await adapter.triage(inc)
    r2 = await adapter.triage(inc)
    assert r1["provider"] == "rule-fallback"
    assert r2["provider"] == "rule-fallback"
    assert llm.calls == 2

    # Circuit should now be open; LLM should NOT be called on the 3rd attempt
    r3 = await adapter.triage(inc)
    assert r3["provider"] == "rule-fallback"
    assert llm.calls == 2
    assert fallback.calls == 3
