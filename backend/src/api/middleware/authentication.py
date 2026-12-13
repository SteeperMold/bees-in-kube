from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from services.exceptions import AuthenticationError


class AuthenticationMiddleware(BaseHTTPMiddleware):
    """Проверяет Bearer access-токен и кладёт пользователя в request.state.user."""

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        request.state.user = None

        if request.method == "OPTIONS":
            return await call_next(request)

        authorization = request.headers.get("Authorization")
        if not authorization:
            return await call_next(request)

        scheme, separator, token = authorization.partition(" ")
        token = token.strip()

        if not separator or scheme.lower() != "bearer" or not token:
            return self._unauthorized()

        try:
            request.state.user = await request.app.state.auth_service.authenticate_access_token(
                token
            )
        except AuthenticationError:
            return self._unauthorized()

        return await call_next(request)

    @staticmethod
    def _unauthorized() -> JSONResponse:
        return JSONResponse(
            status_code=401,
            content={"detail": "Некорректный или просроченный access-токен"},
            headers={"WWW-Authenticate": "Bearer"},
        )
