import logging
from collections.abc import Awaitable, Callable
from functools import partial
from http import HTTPStatus

from clients.exceptions import RancherError
from clients.models.binding import ProjectRoleTemplateBinding
from clients.models.namespace import Namespace
from clients.models.project import RancherProject
from clients.rancher import RancherClient
from services.exceptions import SandboxNotFoundError

logger = logging.getLogger(__name__)

SANDBOX_ID_LABEL = "bees-in-kube/sandbox-id"
PROJECT_MEMBER_ROLE = "project-member"


class SandboxService:
    def __init__(self, rancher: RancherClient, cluster_id: str = "local") -> None:
        self._rancher = rancher
        self._cluster_id = cluster_id

    async def delete_sandbox(self, sandbox_id: str) -> None:
        label_selector = f"{SANDBOX_ID_LABEL}={sandbox_id}"

        project = await self._find_project(sandbox_id, label_selector)
        namespaces = await self._find_namespaces(sandbox_id, project.id, label_selector)
        bindings = await self._find_bindings(project.id)
        user_id = await self._find_user_id(project.name, bindings)

        for binding in bindings:
            await self._delete_resource(
                sandbox_id,
                "project role binding",
                partial(self._rancher.delete_project_role_template_binding, binding.id),
            )

        for namespace in namespaces:
            await self._delete_resource(
                sandbox_id,
                "namespace",
                partial(self._rancher.delete_namespace, self._cluster_id, namespace.id),
            )

        if user_id is not None:
            await self._delete_resource(
                sandbox_id,
                "user",
                partial(self._rancher.delete_user, user_id),
            )

        await self._delete_resource(
            sandbox_id,
            "project",
            partial(self._rancher.delete_project, project.id),
        )

    async def _find_project(
        self,
        sandbox_id: str,
        label_selector: str,
    ) -> RancherProject:
        projects = await self._rancher.list_projects(self._cluster_id, label_selector)
        project = next(
            (item for item in projects if item.labels.get(SANDBOX_ID_LABEL) == sandbox_id),
            None,
        )

        if project is None:
            raise SandboxNotFoundError(sandbox_id)

        return project

    async def _find_namespaces(
        self,
        sandbox_id: str,
        project_id: str,
        label_selector: str,
    ) -> list[Namespace]:
        labeled = await self._rancher.list_namespaces(self._cluster_id, label_selector)
        project_namespaces = await self._rancher.list_namespaces(
            self._cluster_id,
            project_id=project_id,
        )

        found = {
            namespace.id: namespace
            for namespace in labeled
            if namespace.labels.get(SANDBOX_ID_LABEL) == sandbox_id
            and namespace.project_id == project_id
        }
        # Даже если метка на namespace потерялась, проект уже проверен по label.
        for namespace in project_namespaces:
            if namespace.project_id == project_id:
                found.setdefault(namespace.id, namespace)

        return list(found.values())

    async def _find_bindings(self, project_id: str) -> list[ProjectRoleTemplateBinding]:
        bindings = await self._rancher.list_project_role_template_bindings(project_id)
        return [item for item in bindings if item.project_id == project_id]

    @staticmethod
    def _user_id_from_binding(binding: ProjectRoleTemplateBinding) -> str | None:
        if binding.user_id:
            return binding.user_id

        # В некоторых версиях Rancher пользователь приходит как local://u-xxxxx.
        if binding.user_principal_id and "://" in binding.user_principal_id:
            return binding.user_principal_id.split("://", 1)[1]

        return None

    async def _find_user_id(
        self,
        username: str,
        bindings: list[ProjectRoleTemplateBinding],
    ) -> str | None:
        users = await self._rancher.list_users()
        user = next((item for item in users if item.username == username), None)
        if user is None:
            return None

        bound_user_ids = {
            user_id
            for binding in bindings
            if binding.role_template_id == PROJECT_MEMBER_ROLE
            and (user_id := self._user_id_from_binding(binding)) is not None
        }
        if bound_user_ids and user.id not in bound_user_ids:
            logger.warning(
                "Sandbox user %s is not bound to the project, skipping user deletion",
                username,
            )
            return None

        return user.id

    async def _delete_resource(
        self,
        sandbox_id: str,
        resource: str,
        delete: Callable[[], Awaitable[None]],
    ) -> None:
        try:
            await delete()
        except RancherError as exc:
            if exc.status_code == HTTPStatus.NOT_FOUND:
                logger.info("Sandbox %s: %s already deleted", sandbox_id, resource)
                return

            logger.warning(
                "Sandbox %s: failed to delete %s (Rancher status %s)",
                sandbox_id,
                resource,
                exc.status_code,
            )
            raise
