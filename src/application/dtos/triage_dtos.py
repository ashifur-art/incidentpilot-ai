from uuid import UUID

from pydantic import BaseModel, Field

from domain.enums.incident_enums import IncidentSeverity


class IncidentTriageResponseDTO(BaseModel):
    incident_id: UUID
    summary: str
    root_cause: str
    suggested_severity: IncidentSeverity
    next_steps: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)
