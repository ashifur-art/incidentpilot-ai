from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from application.dtos.incident_dtos import (
    IncidentCreateDTO,
    IncidentResponseDTO,
    IncidentUpdateDTO,
)
from application.use_cases.incident_use_cases import IncidentUseCases
from domain.entities.user import User
from domain.enums.incident_enums import IncidentSeverity, IncidentStatus
from domain.enums.user_enums import UserRole
from domain.exceptions.incident_exceptions import (
    ForbiddenIncidentAccessError,
    IncidentNotFoundError,
)
from infrastructure.database.session import get_db_session
from infrastructure.repositories.incident_repository_impl import IncidentRepositoryImpl
from presentation.api.v1.dependencies.auth import get_current_user, require_roles

router = APIRouter(prefix="/incidents", tags=["incidents"])


def get_incident_use_cases(
    session: AsyncSession = Depends(get_db_session),
) -> IncidentUseCases:
    repo = IncidentRepositoryImpl(session)
    return IncidentUseCases(repo)


@router.post(
    "",
    response_model=IncidentResponseDTO,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.RESPONDER, UserRole.ADMIN))],
)
async def create_incident(
    payload: IncidentCreateDTO,
    current_user: User = Depends(get_current_user),
    use_cases: IncidentUseCases = Depends(get_incident_use_cases),
) -> IncidentResponseDTO:
    incident = await use_cases.create_incident(payload, created_by=current_user.id)
    return IncidentResponseDTO.model_validate(incident)


@router.get(
    "",
    response_model=list[IncidentResponseDTO],
    dependencies=[Depends(require_roles(UserRole.VIEWER, UserRole.RESPONDER, UserRole.ADMIN))],
)
async def list_incidents(
    severity: IncidentSeverity | None = Query(default=None),
    status_filter: IncidentStatus | None = Query(default=None, alias="status"),
    use_cases: IncidentUseCases = Depends(get_incident_use_cases),
) -> list[IncidentResponseDTO]:
    items = await use_cases.list_incidents(severity=severity, status=status_filter)
    return [IncidentResponseDTO.model_validate(item) for item in items]


@router.get(
    "/{incident_id}",
    response_model=IncidentResponseDTO,
    dependencies=[Depends(require_roles(UserRole.VIEWER, UserRole.RESPONDER, UserRole.ADMIN))],
)
async def get_incident(
    incident_id: UUID,
    use_cases: IncidentUseCases = Depends(get_incident_use_cases),
) -> IncidentResponseDTO:
    try:
        incident = await use_cases.get_incident(incident_id)
    except IncidentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return IncidentResponseDTO.model_validate(incident)


@router.patch(
    "/{incident_id}",
    response_model=IncidentResponseDTO,
    dependencies=[Depends(require_roles(UserRole.RESPONDER, UserRole.ADMIN))],
)
async def update_incident(
    incident_id: UUID,
    payload: IncidentUpdateDTO,
    current_user: User = Depends(get_current_user),
    use_cases: IncidentUseCases = Depends(get_incident_use_cases),
) -> IncidentResponseDTO:
    try:
        incident = await use_cases.update_incident(
            incident_id,
            payload,
            actor_id=current_user.id,
            actor_role=current_user.role,
        )
    except IncidentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ForbiddenIncidentAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return IncidentResponseDTO.model_validate(incident)


@router.delete(
    "/{incident_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_roles(UserRole.RESPONDER, UserRole.ADMIN))],
)
async def delete_incident(
    incident_id: UUID,
    current_user: User = Depends(get_current_user),
    use_cases: IncidentUseCases = Depends(get_incident_use_cases),
) -> None:
    try:
        await use_cases.delete_incident(
            incident_id,
            actor_id=current_user.id,
            actor_role=current_user.role,
        )
    except IncidentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ForbiddenIncidentAccessError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

