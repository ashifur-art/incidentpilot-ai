from domain.entities.incident import Incident
from domain.enums.incident_enums import IncidentSeverity
from application.interfaces.ai_triage_service import AITriageService, TriageResult


class StructuredRuleTriageAdapter(AITriageService):
    """Deterministic triage adapter for local/CI runs; replaceable by an LLM adapter."""

    async def triage_incident(self, incident: Incident) -> TriageResult:
        log_text = f"{incident.title} {incident.error_log}".lower()

        if any(k in log_text for k in ("deadlock", "oom", "out of memory", "panic", "segfault")):
            suggested = IncidentSeverity.CRITICAL
            root_cause = (
                f"Severe runtime or resource exhaustion detected in '{incident.service}' "
                f"({incident.environment}) based on error log patterns."
            )
            next_steps = [
                f"Check live memory/CPU saturation and recent deploys for {incident.service}.",
                "Roll back the latest release if error rate spikes persist.",
                "Capture heap/thread dump before restarting affected replicas.",
            ]
            confidence = 0.86
        elif any(k in log_text for k in ("timeout", "pool exhausted", "connection refused", "503", "asyncpg")):
            suggested = IncidentSeverity.HIGH
            root_cause = (
                f"Upstream connectivity or connection-pool saturation affecting '{incident.service}'."
            )
            next_steps = [
                "Inspect DB/upstream connection pool metrics and active lock queries.",
                "Verify retry/backoff budgets and circuit-breaker thresholds.",
                "Scale read/connection capacity if queue depth is climbing.",
            ]
            confidence = 0.81
        elif any(k in log_text for k in ("401", "403", "validation", "schema")):
            suggested = IncidentSeverity.MEDIUM
            root_cause = (
                f"Client contract, auth, or payload mismatch observed in '{incident.service}'."
            )
            next_steps = [
                "Compare failing request payloads against recent API schema changes.",
                "Verify JWT/RBAC token rotation and clock skew.",
            ]
            confidence = 0.74
        else:
            suggested = incident.severity
            root_cause = (
                f"Unclassified fault in '{incident.service}' ({incident.environment}); "
                "manual log correlation required."
            )
            next_steps = [
                "Correlate trace IDs across gateway and application logs.",
                "Confirm whether impact is isolated to a single tenant or region.",
            ]
            confidence = 0.62

        summary = (
            f"[{incident.environment.upper()}] {incident.service}: "
            f"suggested severity {suggested.value}."
        )
        return TriageResult(
            summary=summary,
            root_cause=root_cause,
            suggested_severity=suggested,
            next_steps=next_steps,
            confidence=confidence,
        )
