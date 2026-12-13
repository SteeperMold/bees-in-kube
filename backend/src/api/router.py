from fastapi import APIRouter

from api.endpoints import auth, rancher, sandboxes, system

api_router = APIRouter()

api_router.include_router(system.router)
api_router.include_router(auth.router)
api_router.include_router(rancher.router)
api_router.include_router(sandboxes.router)
