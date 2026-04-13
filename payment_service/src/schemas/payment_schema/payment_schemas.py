import enum
from datetime import datetime, timedelta
import uuid
from decimal import Decimal
from typing import Any

from pydantic import HttpUrl, Field

from core.logger import get_logger
from schemas.base_schema import BaseSchema

from schemas.payment_schema.literals import *

logger = get_logger()


class PostPaymentSchema(BaseSchema):
    amount: Decimal
    currency: CURRENCY
    description: str
    meta_data: dict[str, Any] = Field(default_factory=dict)
    webhook_url: str

class ResponsePaymentSchema(BaseSchema):
    payment_id: uuid.UUID
    status: PAYMENT_STATUS
    created_at: datetime
