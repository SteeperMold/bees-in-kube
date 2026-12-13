from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from uuid import uuid4

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import HashVerificationError, UnknownHashError

from domain.user import User, UserRole

_password_hasher = PasswordHash.recommended()


class TokenType(StrEnum):
    ACCESS = "access"
    REFRESH = "refresh"


@dataclass(frozen=True, slots=True)
class TokenPair:
    access_token: str
    refresh_token: str


@dataclass(frozen=True, slots=True)
class TokenClaims:
    subject: str
    email: str
    role: UserRole
    token_type: TokenType


class TokenValidationError(Exception):
    """Токен отсутствует, повреждён, просрочен или имеет неверный тип."""


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password, password_hash)
    except (HashVerificationError, UnknownHashError):
        return False


class JwtService:
    """Выпуск и проверка JWT access/refresh токенов."""

    def __init__(
        self,
        *,
        secret: str,
        algorithm: str,
        access_token_ttl: timedelta,
        refresh_token_ttl: timedelta,
    ) -> None:
        self._secret = secret
        self._algorithm = algorithm
        self._access_token_ttl = access_token_ttl
        self._refresh_token_ttl = refresh_token_ttl

    def create_token_pair(self, user: User) -> TokenPair:
        now = datetime.now(UTC)
        return TokenPair(
            access_token=self._encode(user, TokenType.ACCESS, now),
            refresh_token=self._encode(user, TokenType.REFRESH, now),
        )

    def decode(self, token: str, expected_type: TokenType) -> TokenClaims:
        try:
            payload = jwt.decode(
                token,
                self._secret,
                algorithms=[self._algorithm],
                options={"require": ["exp", "iat", "sub", "type"]},
            )
        except jwt.InvalidTokenError as error:
            raise TokenValidationError("Некорректный или просроченный токен") from error

        try:
            claims = TokenClaims(
                subject=str(payload["sub"]),
                email=str(payload["email"]),
                role=UserRole(payload["role"]),
                token_type=TokenType(payload["type"]),
            )
        except (KeyError, ValueError, TypeError) as error:
            raise TokenValidationError("В токене отсутствуют обязательные поля") from error

        if not claims.subject or not claims.email:
            raise TokenValidationError("В токене отсутствуют обязательные поля")

        if claims.token_type is not expected_type:
            raise TokenValidationError("Неверный тип токена")

        return claims

    def _encode(self, user: User, token_type: TokenType, now: datetime) -> str:
        ttl = self._access_token_ttl if token_type is TokenType.ACCESS else self._refresh_token_ttl
        payload = {
            "sub": user.id,
            "email": user.email,
            "role": user.role.value,
            "type": token_type.value,
            "iat": now,
            "exp": now + ttl,
            "jti": uuid4().hex,
        }

        return jwt.encode(payload, self._secret, algorithm=self._algorithm)
