from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SandboxCreateRequest(BaseModel):
    """Данные, которые пользователь передаёт при создании песочницы."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    owner: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=1000)


class SandboxItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    owner: str
    description: str | None
    status: str
    namespace: str
    endpoint: str
    created_at: datetime


class SandboxResponse(SandboxItem):
    kubeconfig: str


class KubeconfigResponse(BaseModel):
    kubeconfig: str


class SandboxListResponse(BaseModel):
    items: list[SandboxItem]
    total: int
    offset: int
    limit: int
    has_more: bool
    counts_by_status: dict[str, int]
