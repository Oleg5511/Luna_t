import json
import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum
from http import HTTPStatus

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from starlette.requests import Request

from core.logger import get_logger
from db.data_access_level import PostgresService, postgres_service
from models.payment_models import Outbox, Payment
from rabbitmq.outbox_dispatcher import flush_pending_outbox
from schemas.payment_schema.payment_schemas import PostPaymentSchema, ResponsePaymentSchema
from services.base_service import BaseService

logger = get_logger()


def _json_default(o):
    if isinstance(o, Decimal):
        return str(o)
    if isinstance(o, uuid.UUID):
        return str(o)
    if isinstance(o, datetime):
        return o.isoformat()
    if isinstance(o, Enum):
        return o.value
    raise TypeError(
        f"Object of type {o.__class__.__name__} is not JSON serializable"
    )


def _outbox_payload_from_payment(p: Payment) -> dict:
    return json.loads(json.dumps(p.to_dict(), default=_json_default))


class PaymentService(BaseService):
    service_name = "payment_service"

    def __init__(self, postgres_service: PostgresService):
        super().__init__(postgres_service, )

    async def create_payment(
            self,
            request: Request,
            payment: PostPaymentSchema,
            idempotency_key: str,
    ):
        try:
            existing = await postgres_service.base_get_by_attrs(
                model=Payment, filters={"idempotency_key": idempotency_key}
            )
            if existing:
                return ResponsePaymentSchema(
                    payment_id=existing.id,
                    status=existing.status or "pending",
                    created_at=existing.created_at,
                )

            row = payment.to_dict()
            data = {**row,
                    "status": "pending",
                    "idempotency_key": idempotency_key, }

            p: Payment | None = None
            async with postgres_service.get_session() as session:
                try:
                    p = Payment(**data)
                    session.add(p)
                    await session.flush()
                    ob = Outbox(payload=_outbox_payload_from_payment(p))
                    session.add(ob)
                    await session.commit()
                    await session.refresh(p)
                except IntegrityError:
                    await session.rollback()
                    existing = await postgres_service.base_get_by_attrs(model=Payment,
                                                                        filters={"idempotency_key": idempotency_key})
                    if existing:
                        return ResponsePaymentSchema(payment_id=existing.id,
                                                     status=existing.status or "pending",
                                                     created_at=existing.created_at, )

                    logger.debug("Write to db error (integrity).")
                    raise HTTPException(status_code=HTTPStatus.BAD_REQUEST, detail="Payment error.")

            try:
                await flush_pending_outbox()
            except Exception:
                logger.exception("Outbox flush after create failed")

            return ResponsePaymentSchema(payment_id=p.id,
                                         status=p.status or "pending",
                                         created_at=p.created_at,)

        except HTTPException as he:
            raise he
        except Exception as e:
            raise e

    async def get_payment(self, payment_id: uuid.UUID):
        payment = await postgres_service.base_get_by_attrs(
            model=Payment, filters={"id": payment_id}
        )
        if not payment:
            raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail="Payment not found.")
        return payment

payment_service = PaymentService(postgres_service=postgres_service)
