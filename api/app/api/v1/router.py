from fastapi import APIRouter

from app.api.v1 import (
    agents,
    assistants,
    auth,
    conversations,
    health,
    organizations,
    projects,
    repositories,
    users,
    workspace,
)

router = APIRouter(prefix="/api/v1")
for module in (
    health,
    auth,
    users,
    organizations,
    projects,
    repositories,
    workspace,
    agents,
    assistants,
    conversations,
):
    router.include_router(module.router)
