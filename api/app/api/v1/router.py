from fastapi import APIRouter

from app.api.v1 import auth, health, organizations, projects, repositories, users, workspace

router = APIRouter(prefix="/api/v1")
for module in (health, auth, users, organizations, projects, repositories, workspace):
    router.include_router(module.router)
