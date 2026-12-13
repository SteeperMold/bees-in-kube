from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

import models.user  # noqa: F401  # регистрирует ORM-модели в metadata
from core.base import Base


class Database:
    """Подключение к БД и фабрика асинхронных сессий."""

    def __init__(self, url: str, *, echo: bool = False) -> None:
        engine_options: dict[str, Any] = {
            "echo": echo,
            "pool_pre_ping": True,
        }

        if url.startswith("sqlite"):
            engine_options["connect_args"] = {"check_same_thread": False}
            if ":memory:" in url:
                # In-memory SQLite должна жить в одном соединении на весь тест.
                engine_options["poolclass"] = StaticPool

        self._engine = create_async_engine(url, **engine_options)
        self.session_factory = async_sessionmaker(self._engine, expire_on_commit=False)

    async def create_schema(self) -> None:
        """Создаёт таблицы, если их ещё нет.

        Для MVP миграции не нужны: схема создаётся при старте приложения.
        """
        async with self._engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    async def dispose(self) -> None:
        await self._engine.dispose()


SessionFactory = async_sessionmaker[AsyncSession]
