import logging
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response, status

from api.deps import SandboxServiceDep
from api.schemas.sandbox import SandboxResponse
from clients.exceptions import RancherError
from services.exceptions import SandboxNotFoundError
from services.sandbox_service import SandboxError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sandboxes", tags=["Sandboxes"])


@router.post("", response_model=SandboxResponse, status_code=status.HTTP_201_CREATED)
async def create_sandbox(service: SandboxServiceDep) -> SandboxResponse:
    try:
        sandbox = await service.create_sandbox()

    except SandboxError as error:
        status_code = 503 if error.status_code == 502 else error.status_code
        raise HTTPException(status_code=status_code, detail=str(error)) from error

    return SandboxResponse.model_validate(sandbox)


@router.delete("/{sandbox_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_sandbox(
        sandbox_id: Annotated[
            str,
            Path(min_length=1, max_length=63, pattern=r"^[a-z0-9-]+$"),
        ],
        service: SandboxServiceDep,
) -> Response:
    try:
        await service.delete_sandbox(sandbox_id)
    except SandboxNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Песочница не найдена",
        ) from exc
    except RancherError as exc:
        logger.warning(
            "Sandbox %s deletion failed in Rancher API (status %s)",
            sandbox_id,
            exc.status_code,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Не удалось удалить песочницу из-за ошибки Rancher API",
        ) from exc
    except Exception:
        logger.exception("Unexpected error while deleting sandbox %s", sandbox_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Внутренняя ошибка при удалении песочницы",
        ) from None

    return Response(status_code=status.HTTP_204_NO_CONTENT)
