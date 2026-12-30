from uuid import UUID


class IncidentNotFoundError(Exception):
    def __init__(self, incident_id: UUID) -> None:
        self.incident_id = incident_id
        super().__init__(f"Incident not found: {incident_id}")


class ForbiddenIncidentAccessError(Exception):
    def __init__(self, incident_id: UUID, user_id: UUID) -> None:
        self.incident_id = incident_id
        self.user_id = user_id
        super().__init__(
            f"User {user_id} is not allowed to modify or delete incident {incident_id}"
        )
