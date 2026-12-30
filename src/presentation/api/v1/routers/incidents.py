from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from application.dtos.incident_dtos import IncidentCreateDTO, IncidentResponseDTO, IncidentUpdateDTO
from application.use_cases.incident_use_cases import IncidentUseCases
from domain.entities.user import User
from domain.enums.incident_enums import IncidentSeverity, IncidentStatus
from domain.enums.user_enums import UserRole
from domain.exceptions.incident_exceptions import IncidentNotFoundError, InvalidIncidentTransitionError
from infrastructure.database.session import get_db_session
from infrastructure.repositories.incident_repository_impl import IncidentRepositoryImpl
from presentation.api.v1.dependencies.auth import require_roles

router = APIRouter(prefix="/incidents", tags=["Incidents"])


def get_incident_use_cases(session: AsyncSession = Depends(get_db_session)) -> IncidentUseCases:
    repo = IncidentRepositoryImpl(session)
    return IncidentUseCases(repo)


@router.post("", response_model=IncidentResponseDTO, status_code=status.HTTP_201_CREATED)
async def create_incident(
    payload: IncidentCreateDTO,
    _: User = Depends(require_roles(UserRole.RESPONDER, UserRole.ADMIN)),
    use_cases: IncidentUseCases = Depends(get_incident_use_cases),
) -> IncidentResponseDTO:
    return await use_cases.create_incident(payload)


@router.get("", response_model=list[IncidentResponseDTO])
async def list_incidents(
    severity: IncidentSeverity | None = Query(default=None),
    status_filter: IncidentStatus | None = Query(default=None, alias="status"),
    _: User = Depends(require_roles(UserRole.VIEWER, UserRole.RESPONDER, UserRole.ADMIN)),
    use_cases: IncidentUseCases = Depends(get_incident_use_cases),
) -> list[IncidentResponseDTO]:
    return await use_cases.list_incidents(severity=severity, status=status_filter)


@router.get("/{incident_id}", response_model=IncidentResponseDTO)
async def get_incident(
    incident_id: UUID,
    _: User = Depends(require_roles(UserRole.VIEWER, UserRole.RESPONDER, UserRole.ADMIN)),
    use_cases: IncidentUseCases = Depends(get_incident_use_cases),
) -> IncidentResponseDTO:
    try:
        return await use_cases.get_incident(incident_id)
    except IncidentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch("/{incident_id}", response_model=IncidentResponseDTO)
async def update_incident(
    incident_id: UUID,
    payload: IncidentUpdateDTO,
    _: User = Depends(require_roles(UserRole.RESPONDER, UserRole.ADMIN)),
    use_cases: IncidentUseCases = Depends(get_incident_use_cases),
) -> IncidentResponseDTO:
    try:
        return await use_cases.update_incident(incident_id, payload)
    except IncidentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidIncidentTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete("/{incident_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_incident(
    incident_id: UUID,
    _: User = Depends(require_roles(UserRole.ADMIN)),
    use_cases: IncidentUseCases = Depends(get_incident_use_cases),
) -> None:
    try:
        await use_cases.delete_incident(incident_id)
    except IncidentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
