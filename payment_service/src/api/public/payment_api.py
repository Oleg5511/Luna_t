import asyncio
from typing import Literal, Annotated
import uuid
from fastapi import APIRouter, Query, HTTPException, Path, Depends
from starlette.requests import Request
from core.logger import timed, get_logger
from dependency.dependency import api_key_dependency, idempotency_key_header

from schemas.payment_schema.payment_schemas import PostPaymentSchema
from services.payment_service import payment_service

router = APIRouter(prefix="/payments", tags=["Public Payments V1"])
logger = get_logger()


@router.post("/",
             status_code=202,
             dependencies=[Depends(api_key_dependency)])
async def create_payment_api(request: Request,
                             payment: PostPaymentSchema,
                             idempotency_key: str = Depends(idempotency_key_header)):
    return await payment_service.create_payment(
        request=request,
        payment=payment,
        idempotency_key=idempotency_key,
    )


@router.get("/{payment_id}", dependencies=[Depends(api_key_dependency)])
async def get_payment_api(
    payment_id: Annotated[uuid.UUID, Path(description="Идентификатор платежа", title="payment_id")],
):
    return await payment_service.get_payment(payment_id=payment_id)
