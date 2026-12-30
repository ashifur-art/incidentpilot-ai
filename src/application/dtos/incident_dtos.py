from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from domain.enums.incident_enums import IncidentSeverity, IncidentStatus


class IncidentCreateDTO(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    service: str = Field(min_length=2, max_length=100)
    environment: str = Field(min_length=2, max_length=50)
    severity: IncidentSeverity
    error_log: str = ""


class IncidentUpdateDTO(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    severity: IncidentSeverity | None = None
    status: IncidentStatus | None = None
    error_log: str | None = None


class IncidentResponseDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    service: str
    environment: str
    severity: IncidentSeverity
    status: IncidentStatus
    error_log: str
    created_at: datetime
    updated_at: datetime
