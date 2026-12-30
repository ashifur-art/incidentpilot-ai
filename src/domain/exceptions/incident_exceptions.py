class DomainError(Exception):
    """Base exception for domain rule violations."""


class IncidentNotFoundError(DomainError):
    def __init__(self, incident_id: str) -> None:
        super().__init__(f"Incident with id '{incident_id}' was not found.")
        self.incident_id = incident_id


class InvalidIncidentTransitionError(DomainError):
    def __init__(self, current_status: str, target_status: str) -> None:
        super().__init__(
            f"Cannot transition incident status from '{current_status}' to '{target_status}'."
        )
        self.current_status = current_status
        self.target_status = target_status
