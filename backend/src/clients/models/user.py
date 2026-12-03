from pydantic import BaseModel, Field

from clients.models.general import ResourceBase


class UserBase(ResourceBase):
    username: str
    enabled: bool
    must_change_password: bool = Field(default=False)


class UserCreate(UserBase):
    password: str = Field(min_length=12)


class User(UserBase):
    id: str


class UserList(BaseModel):
    data: list[User] = Field(default_factory=list)
