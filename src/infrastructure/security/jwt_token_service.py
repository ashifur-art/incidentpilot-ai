from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt

from app.config import get_settings
from application.interfaces.token_service import TokenPayload, TokenService
from domain.enums.user_enums import UserRole


class JwtTokenService(TokenService):
    def __init__(
        self,
        secret_key: str | None = None,
        algorithm: str | None = None,
        ttl_minutes: int | None = None,
    ) -> None:
        settings = get_settings()
        self._secret = secret_key or getattr(settings, "jwt_secret_key", "dev-change-me-secret-key")
        self._algorithm = algorithm or getattr(settings, "jwt_algorithm", "HS256")
        self._ttl_minutes = (
            ttl_minutes
            if ttl_minutes is not None
            else getattr(settings, "jwt_access_token_expire_minutes", 30)
        )

    def create_access_token(self, *, user_id: UUID, email: str, role: UserRole) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": str(user_id),
            "email": email,
            "role": role.value,
            "iat": now,
            "exp": now + timedelta(minutes=self._ttl_minutes),
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def decode_access_token(self, token: str) -> TokenPayload:
        data = jwt.decode(token, self._secret, algorithms=[self._algorithm])
        return TokenPayload(
            user_id=UUID(str(data["sub"])),
            email=str(data["email"]),
            role=UserRole(str(data["role"])),
        )
