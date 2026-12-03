from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SandboxResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: str
    namespace: str
    endpoint: str
    kubeconfig: str
    created_at: datetime
