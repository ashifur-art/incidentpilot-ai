from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4

from domain.enums.incident_enums import IncidentSeverity, IncidentStatus
from domain.exceptions.incident_exceptions import InvalidIncidentTransitionError


@dataclass
class Incident:
    title: str
    service: str
    environment: str
    severity: IncidentSeverity
    error_log: str = ""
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

    def update_details(
        self,
        *,
        title: str | None = None,
        service: str | None = None,
        environment: str | None = None,
        severity: IncidentSeverity | None = None,
        error_log: str | None = None,
    ) -> None:
        if title is not None:
            self.title = title
        if service is not None:
            self.service = service
        if environment is not None:
            self.environment = environment
        if severity is not None:
            self.severity = severity
        if error_log is not None:
            self.error_log = error_log
        self.updated_at = datetime.now(timezone.utc)

    def transition_status(self, target_status: IncidentStatus) -> None:
        if self.status == IncidentStatus.RESOLVED and target_status != IncidentStatus.RESOLVED:
            raise InvalidIncidentTransitionError(self.status.value, target_status.value)
        self.status = target_status
        self.updated_at = datetime.now(timezone.utc)
