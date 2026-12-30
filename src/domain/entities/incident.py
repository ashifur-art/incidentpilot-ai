from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4

from domain.enums.incident_enums import IncidentSeverity, IncidentStatus


@dataclass
class Incident:
    title: str
    service: str
    environment: str
    severity: IncidentSeverity
    error_log: str
    created_by: UUID | None = None
    status: IncidentStatus = IncidentStatus.OPEN
    id: UUID = field(default_factory=uuid4)
    created_at: datetime | None = None
    updated_at: datetime | None = None

    def can_modify(self, user_id: UUID, is_admin: bool) -> bool:
        """Admin can modify any incident; owner can modify their own incident."""
        if is_admin:
            return True
        if self.created_by is None:
            return False
        return self.created_by == user_id
