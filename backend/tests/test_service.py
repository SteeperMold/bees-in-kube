from http import HTTPStatus

import pytest

from clients.models.binding import ProjectRoleTemplateBinding
from clients.models.kubeconfig import Kubeconfig
from clients.models.namespace import Namespace
from clients.models.project import RancherProject
from clients.models.user import User as RancherUser
from domain.user import User, UserRole
from services.exceptions import SandboxAccessDeniedError
from services.sandbox_service import (
    ANONYMOUS_OWNER_ID,
    OWNER_ID_LABEL,
    OWNER_NAME_ANNOTATION,
    OWNER_ROLE_LABEL,
    SANDBOX_DESCRIPTION_ANNOTATION,
    SANDBOX_ID_LABEL,
    SANDBOX_NAME_ANNOTATION,
    SandboxError,
    SandboxService,
)

SANDBOX_ID = "sb-12345678"
PROJECT_ID = "local:p-test"
PROJECT_NAME = "sandbox-12345678"
DEFAULT_LIST_LIMIT = 20

KUBECONFIG = """apiVersion: v1
clusters:
- name: local
  cluster:
    server: https://rancher:443/k8s/clusters/local
"""


class FakeRancherClient:
    def __init__(self) -> None:
        self.created_project_labels: dict[str, str] = {}
        self.created_project_annotations: dict[str, str] = {}
        self.projects: list[RancherProject] = []
        self.deleted_project_ids: list[str] = []
        self.deleted_namespace_ids: list[str] = []
        self.deleted_binding_ids: list[str] = []
        self.deleted_user_ids: list[str] = []
        self.password_updates: list[tuple[str, str]] = []
        self.project_labels = {
            SANDBOX_ID_LABEL: SANDBOX_ID,
            OWNER_ID_LABEL: "user-1",
        }

    def _project(self) -> RancherProject:
        return RancherProject(
            id=PROJECT_ID,
            cluster_id="local",
            name=PROJECT_NAME,
            description="test project",
            labels=self.project_labels,
            annotations={
                SANDBOX_NAME_ANNOTATION: "display-name",
                OWNER_NAME_ANNOTATION: "Owner Name",
                SANDBOX_DESCRIPTION_ANNOTATION: "Sandbox description",
            },
            state="active",
            transitioning="no",
        )

    def _namespace(self) -> Namespace:
        return Namespace(
            id="ns-1",
            project_id=PROJECT_ID,
            name=PROJECT_NAME,
            description=None,
            labels={SANDBOX_ID_LABEL: SANDBOX_ID},
            state="active",
            transitioning="no",
        )

    async def create_project(
        self,
        cluster_id: str,
        name: str,
        description: str | None = None,
        labels: dict[str, str] | None = None,
        annotations: dict[str, str] | None = None,
    ) -> RancherProject:
        self.created_project_labels = dict(labels or {})
        self.created_project_annotations = dict(annotations or {})
        return self._project()

    async def create_namespace(
        self,
        cluster_id: str,
        name: str,
        project_id: str,
        labels: dict[str, str] | None = None,
    ) -> Namespace:
        return self._namespace()

    async def get_namespace(self, cluster_id: str, namespace_id: str) -> Namespace:
        return self._namespace()

    async def create_user(
        self,
        username: str,
        password: str,
        must_change_password: bool,
        enabled: bool,
    ) -> RancherUser:
        return RancherUser(
            id="u-1",
            name=username,
            username=username,
            enabled=enabled,
            must_change_password=must_change_password,
        )

    async def create_project_role_binding(
        self,
        project_id: str,
        user_id: str,
        role_template_id: str = "project-member",
    ) -> ProjectRoleTemplateBinding:
        return ProjectRoleTemplateBinding(
            id="prtb-1",
            project_id=project_id,
            user_id=user_id,
            role_template_id=role_template_id,
        )

    async def login(self, username: str, password: str) -> str:
        return "user-token"

    async def generate_kubeconfig(self, cluster_id: str, user_token: str) -> Kubeconfig:
        return Kubeconfig(config=KUBECONFIG)

    async def set_user_password(self, user_id: str, password: str) -> None:
        self.password_updates.append((user_id, password))

    async def list_projects(
        self,
        cluster_id: str,
        label_selector: str | None = None,
    ) -> list[RancherProject]:
        return self.projects or [self._project()]

    async def list_namespaces(
        self,
        cluster_id: str,
        label_selector: str | None = None,
        project_id: str | None = None,
    ) -> list[Namespace]:
        return [self._namespace()]

    async def list_project_role_template_bindings(
        self,
        project_id: str,
    ) -> list[ProjectRoleTemplateBinding]:
        return [
            ProjectRoleTemplateBinding(
                id="prtb-1",
                project_id=project_id,
                user_id="u-1",
                role_template_id="project-member",
            )
        ]

    async def list_users(self) -> list[RancherUser]:
        return [
            RancherUser(
                id="u-1",
                name=PROJECT_NAME,
                username=PROJECT_NAME,
                enabled=True,
                must_change_password=False,
            )
        ]

    async def delete_project_role_template_binding(self, binding_id: str) -> None:
        self.deleted_binding_ids.append(binding_id)

    async def delete_namespace(self, cluster_id: str, namespace_id: str) -> None:
        self.deleted_namespace_ids.append(namespace_id)

    async def delete_user(self, user_id: str) -> None:
        self.deleted_user_ids.append(user_id)

    async def delete_project(self, project_id: str) -> None:
        self.deleted_project_ids.append(project_id)


def _user(user_id: str = "user-1", role: UserRole = UserRole.USER) -> User:
    return User(
        id=user_id,
        email=f"{user_id}@example.com",
        name=user_id,
        role=role,
    )


@pytest.mark.anyio
async def test_create_sandbox_uses_registered_name_for_user() -> None:
    rancher = FakeRancherClient()
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    sandbox = await service.create_sandbox(
        name="api-gateway-dev",
        actor=_user(),
        owner_name="someone-else",
        description="Изолированный стенд для проверки API",
    )

    assert sandbox.name == "api-gateway-dev"
    assert sandbox.owner == "user-1"
    assert sandbox.description == "Изолированный стенд для проверки API"
    assert sandbox.status == "ready"
    assert rancher.created_project_labels[OWNER_ID_LABEL] == "user-1"
    assert rancher.created_project_labels[OWNER_ROLE_LABEL] == "user"
    assert rancher.created_project_annotations[SANDBOX_NAME_ANNOTATION] == "api-gateway-dev"
    assert rancher.created_project_annotations[OWNER_NAME_ANNOTATION] == "user-1"
    assert (
        rancher.created_project_annotations[SANDBOX_DESCRIPTION_ANNOTATION]
        == "Изолированный стенд для проверки API"
    )


@pytest.mark.anyio
async def test_create_sandbox_records_anonymous_owner() -> None:
    rancher = FakeRancherClient()
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    sandbox = await service.create_sandbox(
        name="anonymous-sandbox",
        owner_name="Гость",
    )

    assert sandbox.name == "anonymous-sandbox"
    assert sandbox.owner == "Гость"
    assert sandbox.description is None
    assert rancher.created_project_labels[OWNER_ID_LABEL] == ANONYMOUS_OWNER_ID
    assert rancher.created_project_labels[OWNER_ROLE_LABEL] == "anonymous"


@pytest.mark.anyio
async def test_anonymous_sandbox_requires_owner_name() -> None:
    rancher = FakeRancherClient()
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    with pytest.raises(SandboxError) as error:
        await service.create_sandbox(name="anonymous-sandbox")

    assert error.value.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert rancher.created_project_labels == {}


@pytest.mark.anyio
async def test_admin_sandbox_uses_requested_owner_name() -> None:
    rancher = FakeRancherClient()
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    sandbox = await service.create_sandbox(
        name="admin-created-sandbox",
        actor=_user("admin", UserRole.ADMIN),
        owner_name="Alice",
    )

    assert sandbox.owner == "Alice"


@pytest.mark.anyio
async def test_admin_sandbox_requires_owner_name() -> None:
    rancher = FakeRancherClient()
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    with pytest.raises(SandboxError) as error:
        await service.create_sandbox(
            name="admin-created-sandbox",
            actor=_user("admin", UserRole.ADMIN),
        )

    assert error.value.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


@pytest.mark.anyio
async def test_list_sandboxes_reads_metadata_from_rancher() -> None:
    rancher = FakeRancherClient()
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    page = await service.list_sandboxes()

    assert page.total == 1
    assert page.offset == 0
    assert page.limit == DEFAULT_LIST_LIMIT
    assert page.has_more is False
    assert page.counts_by_status["ready"] == 1

    sandbox = page.items[0]
    assert sandbox.id == SANDBOX_ID
    assert sandbox.name == "display-name"
    assert sandbox.owner == "Owner Name"
    assert sandbox.description == "Sandbox description"
    assert sandbox.status == "ready"
    assert sandbox.namespace == PROJECT_NAME


@pytest.mark.anyio
async def test_list_sandboxes_filters_by_query_and_status() -> None:
    rancher = FakeRancherClient()
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    assert (await service.list_sandboxes(query="display")).total == 1
    assert (await service.list_sandboxes(query="missing")).total == 0
    assert (await service.list_sandboxes(status="ready")).total == 1
    assert (await service.list_sandboxes(status="failed")).total == 0


@pytest.mark.anyio
async def test_get_sandbox_returns_sandbox_details() -> None:
    rancher = FakeRancherClient()
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    sandbox = await service.get_sandbox(SANDBOX_ID)

    assert sandbox.id == SANDBOX_ID
    assert sandbox.name == "display-name"


@pytest.mark.anyio
async def test_owner_can_regenerate_kubeconfig() -> None:
    rancher = FakeRancherClient()
    service = SandboxService(
        rancher=rancher,  # type: ignore[arg-type]
        external_endpoint="https://localhost:8443",
    )

    kubeconfig = await service.get_kubeconfig(SANDBOX_ID, actor=_user())

    assert rancher.password_updates[0][0] == "u-1"
    assert "TemporaryKubeconfigPassword" not in kubeconfig
    assert "https://localhost:8443/k8s/clusters/local" in kubeconfig


@pytest.mark.anyio
async def test_foreign_user_cannot_regenerate_kubeconfig() -> None:
    rancher = FakeRancherClient()
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    with pytest.raises(SandboxAccessDeniedError):
        await service.get_kubeconfig(SANDBOX_ID, actor=_user("another-user"))

    assert rancher.password_updates == []


@pytest.mark.anyio
async def test_admin_cannot_regenerate_foreign_kubeconfig() -> None:
    rancher = FakeRancherClient()
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    with pytest.raises(SandboxAccessDeniedError):
        await service.get_kubeconfig(SANDBOX_ID, actor=_user("admin", UserRole.ADMIN))

    assert rancher.password_updates == []


@pytest.mark.anyio
async def test_owner_can_delete_sandbox() -> None:
    rancher = FakeRancherClient()
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    await service.delete_sandbox(SANDBOX_ID, actor=_user())

    assert rancher.deleted_project_ids == [PROJECT_ID]
    assert rancher.deleted_namespace_ids == ["ns-1"]
    assert rancher.deleted_binding_ids == ["prtb-1"]
    assert rancher.deleted_user_ids == ["u-1"]


@pytest.mark.anyio
async def test_user_cannot_delete_foreign_sandbox() -> None:
    rancher = FakeRancherClient()
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    with pytest.raises(SandboxAccessDeniedError):
        await service.delete_sandbox(SANDBOX_ID, actor=_user("another-user"))

    assert rancher.deleted_project_ids == []


@pytest.mark.anyio
async def test_admin_can_delete_foreign_sandbox() -> None:
    rancher = FakeRancherClient()
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    await service.delete_sandbox(
        SANDBOX_ID,
        actor=_user("admin", UserRole.ADMIN),
    )

    assert rancher.deleted_project_ids == [PROJECT_ID]


@pytest.mark.anyio
async def test_anonymous_sandbox_can_be_deleted_only_by_admin() -> None:
    rancher = FakeRancherClient()
    rancher.project_labels[OWNER_ID_LABEL] = ANONYMOUS_OWNER_ID
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    with pytest.raises(SandboxAccessDeniedError):
        await service.delete_sandbox(SANDBOX_ID, actor=_user())

    await service.delete_sandbox(
        SANDBOX_ID,
        actor=_user("admin", UserRole.ADMIN),
    )

    assert rancher.deleted_project_ids == [PROJECT_ID]


@pytest.mark.anyio
async def test_legacy_sandbox_without_owner_can_be_deleted_only_by_admin() -> None:
    rancher = FakeRancherClient()
    rancher.project_labels.pop(OWNER_ID_LABEL)
    service = SandboxService(rancher=rancher)  # type: ignore[arg-type]

    with pytest.raises(SandboxAccessDeniedError):
        await service.delete_sandbox(SANDBOX_ID, actor=_user())

    await service.delete_sandbox(
        SANDBOX_ID,
        actor=_user("admin", UserRole.ADMIN),
    )

    assert rancher.deleted_project_ids == [PROJECT_ID]
