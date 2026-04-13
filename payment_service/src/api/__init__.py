from fastapi import APIRouter
from api.public import router_V1 as public_router

router = APIRouter(
    prefix="/api",
)

router.include_router(public_router)
