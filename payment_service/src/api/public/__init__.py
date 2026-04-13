from fastapi import APIRouter

from .payment_api import router as payment_api

router_V1 = APIRouter(prefix="/v1", )
router_V1.include_router(payment_api)
