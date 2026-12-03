from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProjectRoleTemplateBinding(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: str
    project_id: str | None = None
    user_id: str | None = None
    user_principal_id: str | None = None
    role_template_id: str | None = None


class ProjectRoleTemplateBindingList(BaseModel):
    data: list[ProjectRoleTemplateBinding] = Field(default_factory=list)
