import asyncio
import re
import secrets
import string
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from clients.exceptions import RancherError
from clients.rancher import RancherClient
import logging
logger = logging.getLogger(__name__)

@dataclass(frozen=True)
class Sandbox:
    id: str
    status: str
    namespace: str
    endpoint: str
    kubeconfig: str
    created_at: datetime


class SandboxError(Exception):
    def __init__(self, message: str, status_code: int = 500) -> None:
        super().__init__(message)
        self.status_code = status_code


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

    async def create_sandbox(self) -> Sandbox:
        short_id = uuid.uuid4().hex[:8]

        sandbox_id = f"sb-{short_id}"
        resource_name = f"sandbox-{short_id}"

        created_at = datetime.now(UTC)

        labels = {
            "bees-in-kube/sandbox-id": sandbox_id,
            "bees-in-kube/created-at": str(int(created_at.timestamp())),
            "bees-in-kube/owner": resource_name,
        }

        password = self._generate_password()

        project_id: str | None = None
        namespace_id: str | None = None

        try:
            project = await self._rancher.create_project(
                cluster_id=self._cluster_id,
                name=resource_name,
                description=f"Bees-In-Kube sandbox {sandbox_id}",
                labels=labels,
            )

            project_id = project.id

            namespace = await self._rancher.create_namespace(
                cluster_id=self._cluster_id,
                name=resource_name,
                project_id=project_id,
                labels=labels,
            )

            namespace_id = namespace.id
            await self._wait_for_namespace(namespace_id)

            user = await self._rancher.create_user(
                username=resource_name,
                password=password,
                must_change_password=False,
                enabled=True,
            )

            await self._rancher.create_project_role_binding(
                project_id=project_id,
                user_id=user.id,
                role_template_id="project-member",
            )

            user_token = await self._rancher.login(resource_name, password)

            kubeconfig = await self._rancher.generate_kubeconfig(
                self._cluster_id, user_token
            )

            if self._endpoint:
                endpoint = f"{self._endpoint}/k8s/clusters/{self._cluster_id}"

                config = self._replace_server(kubeconfig.config, endpoint)
            else:
                config = kubeconfig.config
                
                endpoint = self._extract_server(config)

            return Sandbox(
                id=sandbox_id,
                status="ready",
                namespace=resource_name,
                endpoint=endpoint,
                kubeconfig=config,
                created_at=created_at,
            )
        
        except RancherError as error:
            logger.error("Rancher error: %s (status=%s)", error, error.status_code)
            if error.status_code == 409:
                raise SandboxError("Ресурс песочницы уже существует", 409) from error
            
            if error.status_code == 422:
                raise SandboxError("Rancher отклонил параметры создания песочницы", 422) from error
            
            if error.status_code in {400, 401, 403, 404}:
                raise SandboxError("Rancher не смог создать песочницу", 502) from error
            
            raise SandboxError("Rancher временно недоступен", 503) from error
        
        except SandboxError:
            raise
        
        except Exception as error:
            logger.exception("Sandbox creation failed")
            raise SandboxError("Не удалось создать песочницу") from error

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
    def _replace_server(config: str, endpoint: str) -> str:
        server_line = f"    server: {endpoint}"

        updated, count = re.subn(
            r"(?m)^\s*server:\s*\S+\s*$",
            server_line,
            config,
            count=1,
        )

        if count != 1:
            raise SandboxError("Rancher вернул некорректный kubeconfig")
        
        return updated

    @staticmethod
    def _extract_server(config: str) -> str:
        match = re.search(r"(?m)^[ \t]*server:[ \t]*\"?([^\s\"]+)\"?", config)

        if match is None:
            raise SandboxError("Rancher вернул некорректный kubeconfig")

        return match.group(1)

    @staticmethod
    def _generate_password() -> str:
        alphabet = string.ascii_letters + string.digits + "-_!@"
        
        return "".join(secrets.choice(alphabet) for _ in range(32))
