import asyncio
import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from core.database import SessionFactory
from core.security import (
    JwtService,
    TokenPair,
    TokenType,
    TokenValidationError,
    hash_password,
    verify_password,
)
from domain.user import User, UserRole
from models.user import UserModel
from services.exceptions import (
    AuthenticationError,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
)

ADMIN_USER_ID = "admin"
_DUMMY_PASSWORD = "dummy-password-for-timing-equalization"


@dataclass(frozen=True, slots=True)
class AdminConfig:
    """Учётные данные единственного администратора из окружения."""

    email: str
    password: str
    name: str


@dataclass(frozen=True, slots=True)
class AuthResult:
    user: User
    tokens: TokenPair


class AuthService:
    """Регистрация, вход и проверка access-токенов."""

    def __init__(
        self,
        *,
        session_factory: SessionFactory,
        jwt_service: JwtService,
        admin: AdminConfig,
    ) -> None:
        self._session_factory = session_factory
        self._jwt_service = jwt_service
        self._admin_email = self._normalize_email(admin.email)
        self._admin_password_hash = hash_password(admin.password)
        self._admin_name = admin.name
        self._dummy_password_hash = hash_password(_DUMMY_PASSWORD)

    async def signup(self, *, email: str, password: str, name: str) -> AuthResult:
        normalized_email = self._normalize_email(email)
        normalized_name = name.strip()

        if normalized_email == self._admin_email:
            raise EmailAlreadyRegisteredError

        password_hash = await asyncio.to_thread(hash_password, password)
        user_model = UserModel(
            id=uuid.uuid4(),
            email=normalized_email,
            name=normalized_name,
            password_hash=password_hash,
            role=UserRole.USER.value,
        )

        async with self._session_factory() as session:
            existing = await session.scalar(
                select(UserModel.id).where(UserModel.email == normalized_email)
            )
            if existing is not None:
                raise EmailAlreadyRegisteredError

            session.add(user_model)
            try:
                await session.commit()
            except IntegrityError as error:
                await session.rollback()
                raise EmailAlreadyRegisteredError from error

        user = user_model.to_domain()
        return AuthResult(user=user, tokens=self._jwt_service.create_token_pair(user))

    async def login(self, *, email: str, password: str) -> AuthResult:
        normalized_email = self._normalize_email(email)

        if normalized_email == self._admin_email:
            if not await asyncio.to_thread(
                verify_password,
                password,
                self._admin_password_hash,
            ):
                raise InvalidCredentialsError
            return self._build_result(self._admin_user())

        user_model = await self._get_user_by_email(normalized_email)
        if user_model is None:
            # Выполняем проверку даже для несуществующего email, чтобы
            # время ответа не позволяло перечислять зарегистрированных пользователей.
            await asyncio.to_thread(
                verify_password,
                password,
                self._dummy_password_hash,
            )
            raise InvalidCredentialsError

        if not await asyncio.to_thread(
            verify_password,
            password,
            user_model.password_hash,
        ):
            raise InvalidCredentialsError

        return self._build_result(user_model.to_domain())

    async def authenticate_access_token(self, token: str) -> User:
        try:
            claims = self._jwt_service.decode(token, TokenType.ACCESS)
        except TokenValidationError as error:
            raise AuthenticationError from error

        if claims.role is UserRole.ADMIN:
            if claims.subject != ADMIN_USER_ID or claims.email != self._admin_email:
                raise AuthenticationError
            return self._admin_user()

        try:
            user_id = uuid.UUID(claims.subject)
        except ValueError as error:
            raise AuthenticationError from error

        user_model = await self._get_user_by_id(user_id)
        if user_model is None:
            raise AuthenticationError

        user = user_model.to_domain()
        if user.role is not UserRole.USER:
            # Администратор существует только в конфигурации окружения.
            raise AuthenticationError

        return user

    def _build_result(self, user: User) -> AuthResult:
        return AuthResult(user=user, tokens=self._jwt_service.create_token_pair(user))

    def _admin_user(self) -> User:
        return User(
            id=ADMIN_USER_ID,
            email=self._admin_email,
            name=self._admin_name,
            role=UserRole.ADMIN,
        )

    async def _get_user_by_email(self, email: str) -> UserModel | None:
        async with self._session_factory() as session:
            return await session.scalar(select(UserModel).where(UserModel.email == email))

    async def _get_user_by_id(self, user_id: uuid.UUID) -> UserModel | None:
        async with self._session_factory() as session:
            return await session.get(UserModel, user_id)

    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.strip().lower()
