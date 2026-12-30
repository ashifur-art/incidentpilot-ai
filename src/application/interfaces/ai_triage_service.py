from abc import ABC, abstractmethod
from dataclasses import dataclass

from domain.entities.incident import Incident
from domain.enums.incident_enums import IncidentSeverity


@dataclass(frozen=True)
class TriageResult:
    summary: str
    root_cause: str
    suggested_severity: IncidentSeverity
    next_steps: list[str]
    confidence: float


class AITriageService(ABC):
    @abstractmethod
    async def triage_incident(self, incident: Incident) -> TriageResult:
        """Analyze an incident and return structured triage guidance."""
        raise NotImplementedError
