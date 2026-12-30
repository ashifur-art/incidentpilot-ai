from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID

from domain.enums.user_enums import UserRole


@dataclass(frozen=True)
class TokenPayload:
    user_id: UUID
    email: str
    role: UserRole


class TokenService(ABC):
    @abstractmethod
    def create_access_token(self, *, user_id: UUID, email: str, role: UserRole) -> str:
        raise NotImplementedError

    @abstractmethod
    def decode_access_token(self, token: str) -> TokenPayload:
        raise NotImplementedError
