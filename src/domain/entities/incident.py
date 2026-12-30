from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4

from domain.enums.incident_enums import IncidentSeverity, IncidentStatus
from domain.exceptions.incident_exceptions import InvalidIncidentTransitionError


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Incident:
    title: str
    service: str
    environment: str
    severity: IncidentSeverity
    error_log: str = ""
    status: IncidentStatus = IncidentStatus.OPEN
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)

    def transition_status(self, new_status: IncidentStatus) -> None:
        if self.status == IncidentStatus.RESOLVED and new_status == IncidentStatus.OPEN:
            raise InvalidIncidentTransitionError(self.status.value, new_status.value)
        self.status = new_status
        self.updated_at = utc_now()

    def update_details(
        self,
        *,
        title: str | None = None,
        severity: IncidentSeverity | None = None,
        error_log: str | None = None,
    ) -> None:
        if title is not None:
            self.title = title
        if severity is not None:
            self.severity = severity
        if error_log is not None:
            self.error_log = error_log
        self.updated_at = utc_now()
