from __future__ import annotations

import asyncio
import time
from typing import Any, Protocol, TypedDict

from pydantic import BaseModel, Field

from domain.entities.incident import Incident


class TriageResultDTO(BaseModel):
    summary: str = Field(min_length=1)
    root_cause: str = Field(min_length=1)
    recommended_actions: list[str] = Field(default_factory=list)
    provider: str = "langgraph"


class AsyncStructuredLLM(Protocol):
    async def ainvoke_structured(self, prompt: str) -> TriageResultDTO: ...


class TriageGraphState(TypedDict):
    incident_id: str
    prompt: str
    result: TriageResultDTO | None
    error: str | None


class LangGraphTriageAdapter:
    """Async LangGraph-style triage adapter with timeout, circuit breaker, and rule fallback."""

    def __init__(
        self,
        llm_client: AsyncStructuredLLM,
        fallback_adapter: Any,
        *,
        timeout_seconds: float = 8.0,
        failure_threshold: int = 3,
        cooldown_seconds: float = 60.0,
    ) -> None:
        self._llm = llm_client
        self._fallback = fallback_adapter
        self._timeout_seconds = timeout_seconds
        self._failure_threshold = failure_threshold
        self._cooldown_seconds = cooldown_seconds
        self._consecutive_failures = 0
        self._circuit_open_until = 0.0

    def _is_circuit_open(self) -> bool:
        return time.monotonic() < self._circuit_open_until

    def _record_success(self) -> None:
        self._consecutive_failures = 0
        self._circuit_open_until = 0.0

    def _record_failure(self) -> None:
        self._consecutive_failures += 1
        if self._consecutive_failures >= self._failure_threshold:
            self._circuit_open_until = time.monotonic() + self._cooldown_seconds

    async def _run_graph(self, state: TriageGraphState) -> TriageGraphState:
        try:
            structured = await asyncio.wait_for(
                self._llm.ainvoke_structured(state["prompt"]),
                timeout=self._timeout_seconds,
            )
            state["result"] = TriageResultDTO(
                summary=structured.summary,
                root_cause=structured.root_cause,
                recommended_actions=structured.recommended_actions,
                provider="langgraph-llm",
            )
            return state
        except Exception as exc:
            state["error"] = str(exc)
            return state

    async def triage(self, incident: Incident) -> Any:
        if self._is_circuit_open():
            return await self._fallback.triage(incident)

        prompt = (
            f"Service: {incident.service} | Env: {incident.environment} | "
            f"Severity: {incident.severity.value} | Title: {incident.title}\n"
            f"Error Log:\n{incident.error_log[:2000]}"
        )
        initial_state: TriageGraphState = {
            "incident_id": str(incident.id),
            "prompt": prompt,
            "result": None,
            "error": None,
        }

        final_state = await self._run_graph(initial_state)
        if final_state["result"] is not None:
            self._record_success()
            return final_state["result"]

        self._record_failure()
        return await self._fallback.triage(incident)
