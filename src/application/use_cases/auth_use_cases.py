from application.dtos.auth_dtos import TokenResponseDTO, UserLoginDTO, UserRegisterDTO, UserResponseDTO
from application.interfaces.password_hasher import PasswordHasher
from application.interfaces.token_service import TokenService
from application.interfaces.user_repository import UserRepository
from domain.entities.user import User
from domain.enums.user_enums import UserRole
from domain.exceptions.auth_exceptions import DuplicateEmailError, InactiveUserError, InvalidCredentialsError


class AuthUseCases:
    def __init__(
        self,
        user_repo: UserRepository,
        password_hasher: PasswordHasher,
        token_service: TokenService,
    ) -> None:
        self._users = user_repo
        self._hasher = password_hasher
        self._tokens = token_service

    async def register(self, payload: UserRegisterDTO) -> UserResponseDTO:
        normalized_email = payload.email.strip().lower()
        existing = await self._users.get_by_email(normalized_email)
        if existing is not None:
            raise DuplicateEmailError(normalized_email)

        user = User(
            email=normalized_email,
            full_name=payload.full_name.strip(),
            hashed_password=self._hasher.hash(payload.password),
            role=UserRole.VIEWER,
            is_active=True,
        )
        created = await self._users.create(user)
        return UserResponseDTO.model_validate(created)

    async def login(self, payload: UserLoginDTO) -> TokenResponseDTO:
        normalized_email = payload.email.strip().lower()
        user = await self._users.get_by_email(normalized_email)
        if user is None or not self._hasher.verify(payload.password, user.hashed_password):
            raise InvalidCredentialsError()

        if not user.is_active:
            raise InactiveUserError()

        token = self._tokens.create_access_token(
            user_id=user.id,
            email=user.email,
            role=user.role,
        )
        return TokenResponseDTO(access_token=token)
