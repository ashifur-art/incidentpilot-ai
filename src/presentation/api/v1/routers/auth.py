from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from application.dtos.auth_dtos import TokenResponseDTO, UserLoginDTO, UserRegisterDTO, UserResponseDTO
from application.use_cases.auth_use_cases import AuthUseCases
from domain.entities.user import User
from domain.exceptions.auth_exceptions import DuplicateEmailError, InactiveUserError, InvalidCredentialsError
from infrastructure.database.session import get_db_session
from infrastructure.repositories.user_repository_impl import UserRepositoryImpl
from infrastructure.security.jwt_token_service import JwtTokenService
from infrastructure.security.password_hasher_impl import BcryptPasswordHasher

router = APIRouter(prefix="/auth", tags=["Auth"])


def get_auth_use_cases(session: AsyncSession = Depends(get_db_session)) -> AuthUseCases:
    return AuthUseCases(
        user_repo=UserRepositoryImpl(session),
        password_hasher=BcryptPasswordHasher(),
        token_service=JwtTokenService(),
    )


@router.post("/register", response_model=UserResponseDTO, status_code=status.HTTP_201_CREATED)
async def register(
    payload: UserRegisterDTO,
    use_cases: AuthUseCases = Depends(get_auth_use_cases),
) -> UserResponseDTO:
    try:
        return await use_cases.register(payload)
    except DuplicateEmailError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/login", response_model=TokenResponseDTO)
async def login(
    payload: UserLoginDTO,
    use_cases: AuthUseCases = Depends(get_auth_use_cases),
) -> TokenResponseDTO:
    try:
        return await use_cases.login(payload)
    except InvalidCredentialsError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except InactiveUserError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


@router.post("/token", response_model=TokenResponseDTO, include_in_schema=False)
async def oauth2_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    use_cases: AuthUseCases = Depends(get_auth_use_cases),
) -> TokenResponseDTO:
    return await login(UserLoginDTO(email=form_data.username, password=form_data.password), use_cases)
