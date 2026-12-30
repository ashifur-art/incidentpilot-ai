import pytest

from domain.entities.incident import Incident
from domain.enums.incident_enums import IncidentSeverity, IncidentStatus
from domain.exceptions.incident_exceptions import InvalidIncidentTransitionError


def test_incident_defaults_and_update():
    inc = Incident(
        title="502 Bad Gateway",
        service="payment-api",
        environment="production",
        severity=IncidentSeverity.CRITICAL,
        error_log="Database connection timeout.",
    )
    assert inc.status == IncidentStatus.OPEN
    inc.update_details(title="502 DB Timeout")
    assert inc.title == "502 DB Timeout"


def test_cannot_reopen_resolved_incident():
    inc = Incident(
        title="502 Bad Gateway",
        service="payment-api",
        environment="production",
        severity=IncidentSeverity.HIGH,
    )
    inc.transition_status(IncidentStatus.RESOLVED)
    with pytest.raises(InvalidIncidentTransitionError):
        inc.transition_status(IncidentStatus.OPEN)
