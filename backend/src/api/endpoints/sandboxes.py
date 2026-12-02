from fastapi import APIRouter, HTTPException, status

from api.deps import RancherClientDep
from api.schemas.sandbox import SandboxResponse
from core.settings import get_settings
from services.sandbox_service import SandboxError, SandboxService

router = APIRouter(prefix="/sandboxes", tags=["Sandboxes"])


@router.post("", response_model=SandboxResponse, status_code=status.HTTP_201_CREATED)
async def create_sandbox(client: RancherClientDep) -> SandboxResponse:
    settings = get_settings()

    service = SandboxService(
        rancher=client,
        external_endpoint=f"https://localhost:{settings.RANCHER_PORT}",
        cluster_id=settings.RANCHER_CLUSTER_ID,
        namespace_timeout=settings.SANDBOX_NAMESPACE_TIMEOUT,
        poll_interval=settings.SANDBOX_POLL_INTERVAL,
    )

    try:
        sandbox = await service.create_sandbox()
    except SandboxError as error:
        status_code = 503 if error.status_code == 502 else error.status_code
        raise HTTPException(status_code=status_code, detail=str(error)) from error
    
    return SandboxResponse.model_validate(sandbox)
