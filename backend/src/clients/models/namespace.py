from pydantic import BaseModel, Field

from clients.models.general import ResourceBase, ResourceStates


class NamespaceBase(ResourceBase):
    # В кластере есть системные namespace без проекта, Rancher отдаёт projectId = null.
    project_id: str | None = None


class NamespaceCreate(NamespaceBase):
    project_id: str


class Namespace(NamespaceBase, ResourceStates):
    id: str


class NamespaceList(BaseModel):
    data: list[Namespace] = Field(default_factory=list)
