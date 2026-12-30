from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from application.dtos.triage_dtos import IncidentTriageResponseDTO
from application.use_cases.incident_triage_use_cases import IncidentTriageUseCases
from domain.enums.user_enums import UserRole
from domain.exceptions.incident_exceptions import IncidentNotFoundError
from infrastructure.ai.structured_triage_adapter import StructuredRuleTriageAdapter
from infrastructure.database.session import get_db_session
from infrastructure.repositories.incident_repository_impl import IncidentRepositoryImpl
from presentation.api.v1.dependencies.auth import require_roles

router = APIRouter(prefix="/incidents", tags=["triage"])


def get_incident_triage_use_cases(
    session: AsyncSession = Depends(get_db_session),
) -> IncidentTriageUseCases:
    repo = IncidentRepositoryImpl(session)
    triage_service = StructuredRuleTriageAdapter()
    return IncidentTriageUseCases(repo=repo, triage_service=triage_service)


@router.post(
    "/{incident_id}/triage",
    response_model=IncidentTriageResponseDTO,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_roles(UserRole.RESPONDER, UserRole.ADMIN))],
)
async def triage_incident(
    incident_id: UUID,
    use_cases: IncidentTriageUseCases = Depends(get_incident_triage_use_cases),
) -> IncidentTriageResponseDTO:
    try:
        result = await use_cases.triage_incident(incident_id)
    except IncidentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return IncidentTriageResponseDTO(
        incident_id=incident_id,
        summary=result.summary,
        root_cause=result.root_cause,
        suggested_severity=result.suggested_severity,
        next_steps=result.next_steps,
        confidence=result.confidence,
    )


