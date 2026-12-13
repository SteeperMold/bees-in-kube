from dataclasses import dataclass
from enum import StrEnum


class UserRole(StrEnum):
    """Роль пользователя портала."""

    USER = "user"
    ADMIN = "admin"


@dataclass(frozen=True, slots=True)
class User:
    """Пользователь портала, независимый от способа хранения."""

    id: str
    email: str
    name: str
    role: UserRole
