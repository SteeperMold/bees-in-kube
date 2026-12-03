class SandboxNotFoundError(Exception):
    def __init__(self, sandbox_id: str) -> None:
        super().__init__(f"Sandbox {sandbox_id} not found")
        self.sandbox_id = sandbox_id
