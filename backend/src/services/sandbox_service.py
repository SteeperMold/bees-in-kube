import asyncio
import logging
import secrets
import string
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import partial
from http import HTTPStatus

import yaml

from clients.exceptions import RancherError
from clients.models.binding import ProjectRoleTemplateBinding
from clients.models.namespace import Namespace
from clients.models.project import RancherProject
from clients.rancher import RancherClient
from domain.user import User, UserRole
from services.exceptions import SandboxAccessDeniedError, SandboxNotFoundError

logger = logging.getLogger(__name__)

SANDBOX_ID_LABEL = "bees-in-kube/sandbox-id"
CREATED_AT_LABEL = "bees-in-kube/created-at"
OWNER_ID_LABEL = "bees-in-kube/owner-id"
OWNER_ROLE_LABEL = "bees-in-kube/owner-role"
SANDBOX_NAME_ANNOTATION = "bees-in-kube/name"
OWNER_NAME_ANNOTATION = "bees-in-kube/owner-name"
SANDBOX_DESCRIPTION_ANNOTATION = "bees-in-kube/description"
ANONYMOUS_OWNER_ID = "anonymous"
PROJECT_MEMBER_ROLE = "project-member"
SANDBOX_STATUSES = ("ready", "provisioning", "removing", "failed")


@dataclass(frozen=True)
class Sandbox:
    id: str
    name: str
    owner: str
    description: str | None
    status: str
    namespace: str
    endpoint: str
    kubeconfig: str
    created_at: datetime


@dataclass(frozen=True)
class SandboxPage:
    items: list[Sandbox]
    total: int
    offset: int
    limit: int
    counts_by_status: dict[str, int]

    @property
    def has_more(self) -> bool:
        return self.offset + len(self.items) < self.total


class SandboxError(Exception):
    def __init__(self, message: str, status_code: int = 500) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass
class _CreatedResources:
    project_id: str | None = None
    namespace_id: str | None = None
    user_id: str | None = None
    binding_id: str | None = None


class SandboxService:
    def __init__(
        self,
        rancher: RancherClient,
        external_endpoint: str | None = None,
        cluster_id: str = "local",
        namespace_timeout: float = 120.0,
        poll_interval: float = 2.0,
    ) -> None:
        self._rancher = rancher
        self._endpoint = external_endpoint.rstrip("/") if external_endpoint else None
        self._cluster_id = cluster_id
        self._namespace_timeout = namespace_timeout
        self._poll_interval = poll_interval

    def _prepare_kubeconfig(self, config: str) -> tuple[str, str]:
        """Возвращает (kubeconfig, endpoint). Подменяет адрес, если задан внешний."""
        try:
            data = yaml.safe_load(config)
            clusters = data["clusters"]
            first_server = clusters[0]["cluster"]["server"]
        except (yaml.YAMLError, KeyError, IndexError, TypeError) as error:
            raise SandboxError("Rancher вернул некорректный kubeconfig") from error

        if not self._endpoint:
            return config, first_server

        endpoint = self._build_endpoint()

        for cluster in clusters:
            cluster["cluster"]["server"] = endpoint

        return yaml.safe_dump(data, sort_keys=False), endpoint

    def _build_endpoint(self) -> str:
        if not self._endpoint:
            return ""

        return f"{self._endpoint}/k8s/clusters/{self._cluster_id}"

    async def list_sandboxes(  # noqa: PLR0913
        self,
        *,
        query: str | None = None,
        status: str | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        offset: int = 0,
        limit: int = 20,
    ) -> SandboxPage:
        projects = await self._rancher.list_projects(self._cluster_id)
        sandboxes = [
            self._sandbox_from_project(project)
            for project in projects
            if project.labels.get(SANDBOX_ID_LABEL)
        ]

        counts_by_status = dict.fromkeys(SANDBOX_STATUSES, 0)
        for sandbox in sandboxes:
            counts_by_status[sandbox.status] = counts_by_status.get(sandbox.status, 0) + 1

        filtered = sandboxes
        normalized_query = (query or "").strip().lower()
        if normalized_query:
            filtered = [
                sandbox for sandbox in filtered if self._matches_query(sandbox, normalized_query)
            ]

        if status and status != "all":
            filtered = [sandbox for sandbox in filtered if sandbox.status == status]

        if sort_by == "name":
            filtered.sort(key=lambda sandbox: sandbox.name.lower())
        elif sort_by == "status":
            filtered.sort(key=lambda sandbox: sandbox.status)
        else:
            filtered.sort(key=lambda sandbox: sandbox.created_at)

        if sort_order != "asc":
            filtered.reverse()

        total = len(filtered)
        items = filtered[offset : offset + limit]

        return SandboxPage(
            items=items,
            total=total,
            offset=offset,
            limit=limit,
            counts_by_status=counts_by_status,
        )

    async def get_sandbox(self, sandbox_id: str) -> Sandbox:
        project = await self._find_project(sandbox_id, f"{SANDBOX_ID_LABEL}={sandbox_id}")
        return self._sandbox_from_project(project)

    async def get_kubeconfig(self, sandbox_id: str, actor: User) -> str:
        project = await self._find_project(sandbox_id, f"{SANDBOX_ID_LABEL}={sandbox_id}")
        self._ensure_can_get_kubeconfig(sandbox_id, project, actor)

        bindings = await self._find_bindings(project.id)
        user_id = await self._find_user_id(project.name, bindings)
        if user_id is None:
            logger.warning("Sandbox %s has no project member user", sandbox_id)
            raise SandboxError("Не удалось получить kubeconfig песочницы", 503)

        password = self._generate_password()
        await self._rancher.set_user_password(user_id, password)
        user_token = await self._rancher.login(project.name, password)
        kubeconfig = await self._rancher.generate_kubeconfig(self._cluster_id, user_token)
        config, _ = self._prepare_kubeconfig(kubeconfig.config)
        return config

    def _sandbox_from_project(self, project: RancherProject) -> Sandbox:
        sandbox_id = project.labels[SANDBOX_ID_LABEL]
        description = project.annotations.get(SANDBOX_DESCRIPTION_ANNOTATION)
        if description is None and project.description:
            description = project.description
            if description.startswith("Bees-In-Kube sandbox "):
                description = None

        return Sandbox(
            id=sandbox_id,
            name=project.annotations.get(SANDBOX_NAME_ANNOTATION) or project.name,
            owner=(
                project.annotations.get(OWNER_NAME_ANNOTATION)
                or project.labels.get(OWNER_ID_LABEL)
                or ANONYMOUS_OWNER_ID
            ),
            description=description,
            status=self._project_status(project),
            namespace=project.name,
            endpoint=self._build_endpoint(),
            kubeconfig="",
            created_at=self._project_created_at(project),
        )

    @staticmethod
    def _matches_query(sandbox: Sandbox, query: str) -> bool:
        haystack = " ".join(
            filter(
                None,
                (
                    sandbox.id,
                    sandbox.name,
                    sandbox.owner,
                    sandbox.description,
                    sandbox.namespace,
                ),
            )
        )
        return query in haystack.lower()

    @staticmethod
    def _project_status(project: RancherProject) -> str:
        if project.transitioning == "error" or project.state in {"error", "failed"}:
            return "failed"

        if project.state == "removing":
            return "removing"

        if project.transitioning == "yes" or project.state != "active":
            return "provisioning"

        return "ready"

    @staticmethod
    def _project_created_at(project: RancherProject) -> datetime:
        raw_value = project.labels.get(CREATED_AT_LABEL)
        if raw_value:
            try:
                return datetime.fromtimestamp(int(raw_value), tz=UTC)
            except ValueError:
                logger.warning("Sandbox project %s has invalid created-at label", project.id)

        return datetime.now(UTC)

    async def delete_sandbox(self, sandbox_id: str, actor: User) -> None:
        label_selector = f"{SANDBOX_ID_LABEL}={sandbox_id}"

        project = await self._find_project(sandbox_id, label_selector)
        self._ensure_can_delete(sandbox_id, project, actor)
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

    @staticmethod
    def _ensure_can_delete(sandbox_id: str, project: RancherProject, actor: User) -> None:
        if actor.role is UserRole.ADMIN:
            return

        if project.labels.get(OWNER_ID_LABEL) != actor.id:
            raise SandboxAccessDeniedError(sandbox_id)

    @staticmethod
    def _ensure_can_get_kubeconfig(
        sandbox_id: str,
        project: RancherProject,
        actor: User,
    ) -> None:
        if project.labels.get(OWNER_ID_LABEL) != actor.id:
            raise SandboxAccessDeniedError(sandbox_id)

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

    async def create_sandbox(
        self,
        *,
        name: str,
        actor: User | None = None,
        owner_name: str | None = None,
        description: str | None = None,
    ) -> Sandbox:
        sandbox_name = name.strip()
        resolved_owner = self._resolve_owner_name(actor, owner_name)
        description = description or None
        short_id = uuid.uuid4().hex[:8]

        sandbox_id = f"sb-{short_id}"
        resource_name = f"sandbox-{short_id}"

        created_at = datetime.now(UTC)

        labels = {
            SANDBOX_ID_LABEL: sandbox_id,
            CREATED_AT_LABEL: str(int(created_at.timestamp())),
            "bees-in-kube/owner": resource_name,
            OWNER_ID_LABEL: actor.id if actor else ANONYMOUS_OWNER_ID,
            OWNER_ROLE_LABEL: actor.role.value if actor else "anonymous",
        }
        annotations = {
            SANDBOX_NAME_ANNOTATION: sandbox_name,
            OWNER_NAME_ANNOTATION: resolved_owner,
        }
        if description is not None:
            annotations[SANDBOX_DESCRIPTION_ANNOTATION] = description

        password = self._generate_password()

        created = _CreatedResources()

        try:
            project = await self._rancher.create_project(
                cluster_id=self._cluster_id,
                name=resource_name,
                description=f"Bees-In-Kube sandbox {sandbox_id}",
                labels=labels,
                annotations=annotations,
            )

            created.project_id = project.id

            namespace = await self._rancher.create_namespace(
                cluster_id=self._cluster_id,
                name=resource_name,
                project_id=project.id,
                labels=labels,
            )

            created.namespace_id = namespace.id
            await self._wait_for_namespace(namespace.id)

            user = await self._rancher.create_user(
                username=resource_name,
                password=password,
                must_change_password=False,
                enabled=True,
            )

            created.user_id = user.id

            binding = await self._rancher.create_project_role_binding(
                project_id=project.id,
                user_id=user.id,
                role_template_id="project-member",
            )

            created.binding_id = binding.id

            user_token = await self._rancher.login(resource_name, password)

            kubeconfig = await self._rancher.generate_kubeconfig(self._cluster_id, user_token)

            config, endpoint = self._prepare_kubeconfig(kubeconfig.config)

            return Sandbox(
                id=sandbox_id,
                name=sandbox_name,
                owner=resolved_owner,
                description=description,
                status="ready",
                namespace=resource_name,
                endpoint=endpoint,
                kubeconfig=config,
                created_at=created_at,
            )

        except asyncio.CancelledError:
            # Клиент отключился / запрос отменён: убираем за собой и пробрасываем отмену.
            # shield — чтобы повторная отмена не оборвала cleanup на полпути.
            await asyncio.shield(self._cleanup_created(sandbox_id, created))
            raise

        except Exception as error:
            if isinstance(error, SandboxError):
                logger.error("Sandbox %s creation failed: %s", sandbox_id, error)
            else:
                logger.exception("Sandbox %s creation failed", sandbox_id)

            # Cleanup никогда не бросает исключений, исходная ошибка не теряется.
            await self._cleanup_created(sandbox_id, created)

            if isinstance(error, SandboxError):
                raise

            raise self._to_sandbox_error(error) from error

    @staticmethod
    def _resolve_owner_name(actor: User | None, owner_name: str | None) -> str:
        """Обычный пользователь не может подменить имя из профиля."""
        if actor is not None and actor.role is UserRole.USER:
            return actor.name

        if not owner_name or not owner_name.strip():
            raise SandboxError(
                "Укажите имя владельца песочницы",
                HTTPStatus.UNPROCESSABLE_ENTITY,
            )

        return owner_name.strip()

    @staticmethod
    def _to_sandbox_error(error: Exception) -> SandboxError:
        """Безопасное для клиента представление ошибки (без деталей Rancher)."""
        if isinstance(error, RancherError):
            if error.status_code == HTTPStatus.CONFLICT:
                return SandboxError(
                    "Ресурс песочницы уже существует",
                    HTTPStatus.CONFLICT,
                )

            if error.status_code == HTTPStatus.UNPROCESSABLE_ENTITY:
                return SandboxError(
                    "Rancher отклонил параметры создания песочницы",
                    HTTPStatus.UNPROCESSABLE_ENTITY,
                )

            if error.status_code in {400, 401, 403, 404}:
                return SandboxError("Rancher не смог создать песочницу", 502)

            return SandboxError("Rancher временно недоступен", 503)

        return SandboxError("Не удалось создать песочницу")

    async def _cleanup_created(
        self,
        sandbox_id: str,
        created: _CreatedResources,
    ) -> None:
        steps: list[tuple[str, Callable[[], Awaitable[None]]]] = []

        if created.binding_id is not None:
            steps.append(
                (
                    "project role binding",
                    partial(
                        self._rancher.delete_project_role_template_binding,
                        created.binding_id,
                    ),
                )
            )

        if created.namespace_id is not None:
            steps.append(
                (
                    "namespace",
                    partial(
                        self._rancher.delete_namespace,
                        self._cluster_id,
                        created.namespace_id,
                    ),
                )
            )

        if created.user_id is not None:
            steps.append(
                (
                    "user",
                    partial(self._rancher.delete_user, created.user_id),
                )
            )

        if created.project_id is not None:
            steps.append(
                (
                    "project",
                    partial(self._rancher.delete_project, created.project_id),
                )
            )

        for resource, delete in steps:
            try:
                await self._delete_resource(sandbox_id, resource, delete)
            except RancherError:
                pass
            except Exception:
                logger.exception(
                    "Sandbox %s: unexpected error while cleaning up %s",
                    sandbox_id,
                    resource,
                )

    async def _wait_for_namespace(self, namespace_id: str) -> None:
        loop = asyncio.get_running_loop()

        deadline = loop.time() + self._namespace_timeout

        while loop.time() < deadline:
            namespace = await self._rancher.get_namespace(self._cluster_id, namespace_id)

            if namespace.state == "active" and namespace.transitioning == "no":
                return

            if namespace.transitioning == "error" or namespace.state == "removing":
                raise SandboxError("Rancher не смог подготовить namespace", 503)

            await asyncio.sleep(self._poll_interval)

        raise SandboxError("Истекло время ожидания готовности namespace", 503)

    @staticmethod
    async def _delete_resource(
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

    @staticmethod
    def _generate_password() -> str:
        alphabet = string.ascii_letters + string.digits + "-_!@"

        return "".join(secrets.choice(alphabet) for _ in range(32))
