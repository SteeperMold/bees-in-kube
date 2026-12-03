from typing import Annotated

from fastapi import Depends, Request

from clients.rancher import RancherClient

from services.sandbox_service import SandboxService


def get_rancher_client(request: Request) -> RancherClient:
    return request.app.state.rancher_client


def get_sandbox_service(request: Request) -> SandboxService:
    return request.app.state.sandbox_service


RancherClientDep = Annotated[RancherClient, Depends(get_rancher_client)]

SandboxServiceDep = Annotated[SandboxService, Depends(get_sandbox_service)]