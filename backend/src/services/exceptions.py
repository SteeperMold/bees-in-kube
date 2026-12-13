class SandboxNotFoundError(Exception):
    def __init__(self, sandbox_id: str) -> None:
        super().__init__(f"Sandbox {sandbox_id} not found")
        self.sandbox_id = sandbox_id


class SandboxAccessDeniedError(Exception):
    def __init__(self, sandbox_id: str) -> None:
        super().__init__(f"Access to sandbox {sandbox_id} is denied")
        self.sandbox_id = sandbox_id


class EmailAlreadyRegisteredError(Exception):
    """Email уже занят зарегистрированным пользователем или администратором."""


class InvalidCredentialsError(Exception):
    """Неверная пара email/пароль."""


class AuthenticationError(Exception):
    """Access-токен не позволяет идентифицировать пользователя."""
