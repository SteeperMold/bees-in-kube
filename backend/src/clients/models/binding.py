from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class ProjectRoleTemplateBindingCreate(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    project_id: str
    user_id: str
    role_template_id: str


class ProjectRoleTemplateBinding(ProjectRoleTemplateBindingCreate):
    id: str