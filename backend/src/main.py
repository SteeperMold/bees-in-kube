from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import timedelta

from fastapi import FastAPI

from api.middleware.authentication import AuthenticationMiddleware
from api.router import api_router
from clients.rancher import RancherClient
from core.database import Database
from core.security import JwtService
from core.settings import Settings, get_settings
from services.auth_service import AdminConfig, AuthService
from services.sandbox_service import SandboxService


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        database = Database(app_settings.DATABASE_URL)
        await database.create_schema()

        rancher_client = RancherClient(
            base_url=app_settings.RANCHER_BASE_URL,
            api_token=app_settings.RANCHER_API_TOKEN,
            timeout=app_settings.RANCHER_TIMEOUT,
            verify_ssl=app_settings.RANCHER_VERIFY_SSL,
        )
        jwt_service = JwtService(
            secret=app_settings.JWT_SECRET.get_secret_value(),
            algorithm=app_settings.JWT_ALGORITHM,
            access_token_ttl=timedelta(minutes=app_settings.ACCESS_TOKEN_TTL_MINUTES),
            refresh_token_ttl=timedelta(days=app_settings.REFRESH_TOKEN_TTL_DAYS),
        )
        auth_service = AuthService(
            session_factory=database.session_factory,
            jwt_service=jwt_service,
            admin=AdminConfig(
                email=str(app_settings.ADMIN_EMAIL),
                password=app_settings.ADMIN_PASSWORD.get_secret_value(),
                name=app_settings.ADMIN_NAME,
            ),
        )

        app.state.database = database
        app.state.rancher_client = rancher_client
        app.state.auth_service = auth_service
        app.state.sandbox_service = SandboxService(
            rancher=rancher_client,
            external_endpoint=app_settings.RANCHER_PUBLIC_URL,
            cluster_id=app_settings.RANCHER_CLUSTER_ID,
            namespace_timeout=app_settings.SANDBOX_NAMESPACE_TIMEOUT,
            poll_interval=app_settings.SANDBOX_POLL_INTERVAL,
        )

        try:
            yield
        finally:
            await rancher_client.close()
            await database.dispose()

    application = FastAPI(title=app_settings.APP_TITLE, lifespan=lifespan)
    application.add_middleware(AuthenticationMiddleware)
    application.include_router(api_router, prefix="/api/v1")

    return application


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
