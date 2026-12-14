from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SandboxItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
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
