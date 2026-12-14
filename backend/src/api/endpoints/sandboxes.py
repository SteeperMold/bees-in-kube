import logging
from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Response, status

from api.deps import CurrentUserDep, OptionalUserDep, SandboxServiceDep
from api.schemas.sandbox import (
    KubeconfigResponse,
    SandboxCreateRequest,
    SandboxItem,
    SandboxListResponse,
    SandboxResponse,
)
from clients.exceptions import RancherError
from services.exceptions import SandboxAccessDeniedError, SandboxNotFoundError
from services.sandbox_service import SandboxError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sandboxes", tags=["Sandboxes"])


@router.get("", response_model=SandboxListResponse)
async def list_sandboxes(  # noqa: PLR0913, PLR0917
    service: SandboxServiceDep,
    q: Annotated[str | None, Query(max_length=100)] = None,
    sandbox_status: Annotated[
        str | None,
        Query(alias="status", max_length=32),
    ] = None,
    sort_by: Annotated[
        str,
        Query(pattern=r"^(created_at|name|status)$"),
    ] = "created_at",
    sort_order: Annotated[
        str,
        Query(pattern=r"^(asc|desc)$"),
    ] = "desc",
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> SandboxListResponse:
    try:
        page = await service.list_sandboxes(
            query=q,
            status=sandbox_status,
            sort_by=sort_by,
            sort_order=sort_order,
            offset=offset,
            limit=limit,
        )
    except RancherError as exc:
        logger.warning("Sandbox listing failed in Rancher API (status %s)", exc.status_code)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Не удалось получить список песочниц из-за ошибки Rancher API",
        ) from exc

    return SandboxListResponse(
        items=[SandboxItem.model_validate(item) for item in page.items],
        total=page.total,
        offset=page.offset,
        limit=page.limit,
        has_more=page.has_more,
        counts_by_status=page.counts_by_status,
    )


@router.get("/{sandbox_id}", response_model=SandboxItem)
async def get_sandbox(
    sandbox_id: Annotated[
        str,
        Path(min_length=1, max_length=63, pattern=r"^[a-z0-9-]+$"),
    ],
    service: SandboxServiceDep,
) -> SandboxItem:
    try:
        sandbox = await service.get_sandbox(sandbox_id)
    except SandboxNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Песочница не найдена",
        ) from exc
    except RancherError as exc:
        logger.warning(
            "Sandbox %s lookup failed in Rancher API (status %s)",
            sandbox_id,
            exc.status_code,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Не удалось получить песочницу из-за ошибки Rancher API",
        ) from exc

    return SandboxItem.model_validate(sandbox)


@router.post("", response_model=SandboxResponse, status_code=status.HTTP_201_CREATED)
async def create_sandbox(
    payload: SandboxCreateRequest,
    service: SandboxServiceDep,
    user: OptionalUserDep,
) -> SandboxResponse:
    try:
        sandbox = await service.create_sandbox(
            name=payload.name,
            actor=user,
            owner_name=payload.owner,
            description=payload.description,
        )

    except SandboxError as error:
        status_code = (
            status.HTTP_503_SERVICE_UNAVAILABLE
            if error.status_code == HTTPStatus.BAD_GATEWAY
            else error.status_code
        )
        raise HTTPException(status_code=status_code, detail=str(error)) from error

    return SandboxResponse.model_validate(sandbox)


@router.get("/{sandbox_id}/kubeconfig", response_model=KubeconfigResponse)
async def get_kubeconfig(
    sandbox_id: Annotated[
        str,
        Path(min_length=1, max_length=63, pattern=r"^[a-z0-9-]+$"),
    ],
    service: SandboxServiceDep,
    user: CurrentUserDep,
) -> KubeconfigResponse:
    try:
        kubeconfig = await service.get_kubeconfig(sandbox_id, actor=user)
    except SandboxNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Песочница не найдена",
        ) from exc
    except SandboxAccessDeniedError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав для получения kubeconfig этой песочницы",
        ) from exc
    except RancherError as exc:
        logger.warning(
            "Sandbox %s kubeconfig generation failed in Rancher API (status %s)",
            sandbox_id,
            exc.status_code,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Не удалось получить kubeconfig из-за ошибки Rancher API",
        ) from exc
    except SandboxError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    return KubeconfigResponse(kubeconfig=kubeconfig)


@router.delete("/{sandbox_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_sandbox(
    sandbox_id: Annotated[
        str,
        Path(min_length=1, max_length=63, pattern=r"^[a-z0-9-]+$"),
    ],
    service: SandboxServiceDep,
    user: CurrentUserDep,
) -> Response:
    try:
        await service.delete_sandbox(sandbox_id, actor=user)
    except SandboxNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Песочница не найдена",
        ) from exc
    except SandboxAccessDeniedError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав для удаления этой песочницы",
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
