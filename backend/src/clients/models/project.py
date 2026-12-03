from pydantic import BaseModel, Field

from clients.models.general import ResourceBase, ResourceStates


class RancherProjectBase(ResourceBase):
    cluster_id: str


class RancherProjectCreate(RancherProjectBase):
    pass


class RancherProject(RancherProjectBase, ResourceStates):
    id: str


class RancherProjectList(BaseModel):
    data: list[RancherProject] = Field(default_factory=list)
