from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from clients.rancher import RancherClient
from domain.user import User
from services.auth_service import AuthService
from services.sandbox_service import SandboxService


def get_rancher_client(request: Request) -> RancherClient:
    return request.app.state.rancher_client


def get_sandbox_service(request: Request) -> SandboxService:
    return request.app.state.sandbox_service


def get_auth_service(request: Request) -> AuthService:
    return request.app.state.auth_service


def get_optional_user(request: Request) -> User | None:
    user: User | None = getattr(request.state, "user", None)
    return user


def get_current_user(request: Request) -> User:
    user = get_optional_user(request)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Требуется аутентификация",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


RancherClientDep = Annotated[RancherClient, Depends(get_rancher_client)]
SandboxServiceDep = Annotated[SandboxService, Depends(get_sandbox_service)]
AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
CurrentUserDep = Annotated[User, Depends(get_current_user)]
OptionalUserDep = Annotated[User | None, Depends(get_optional_user)]
