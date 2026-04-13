import asyncio
import random
import uuid
from datetime import datetime

from core.settings import get_settings
from db.data_access_level import PostgresService, postgres_service
from core.logger import get_logger
from helpers.request_helpers import post_request
from models.payment_models import Payment

from services.base_service import BaseService

config = get_settings()
logger = get_logger()


class PaymentHandlerService(BaseService):
    service_name = "payment_handler_service"

    def __init__(self, postgres_service: PostgresService):
        super().__init__(postgres_service, )

    async def send_with_retry(self, url: str,
                              body: dict,
                              post_request,
                              max_retries: int = 3,
                              timeout: int = 10,
                              ):
        last_error = None

        for attempt in range(1, max_retries + 1):
            try:
                response, curl_command = await post_request(url=url,
                                                            method="POST",
                                                            body=body,
                                                            timeout=timeout, )

                status = getattr(response, "status", None) or getattr(response, "status_code", None)
                if status and status >= 400:
                    logger.warning("Attempt %s failed: HTTP status %s", attempt, status)
                    raise Exception(f"HTTP error: {status}")

                return response, curl_command

            except Exception as e:
                last_error = e
                if attempt < max_retries:
                    delay = (2 ** (attempt - 1)) + random.uniform(0, 0.5)
                    await asyncio.sleep(delay)
        raise last_error

    async def handle_message(self, data: dict):
        try:
            async def simulate_payment():
                await asyncio.sleep(random.uniform(2, 5))
                if random.random() < 0.9:
                    return "succeeded"
                return "failed"

            raw_id = data.get("id")
            if not raw_id:
                raise ValueError("Payment ID is missing.")
            try:
                payment_id = raw_id if isinstance(raw_id, uuid.UUID) else uuid.UUID(str(raw_id))
            except (ValueError, TypeError) as e:
                raise ValueError("Invalid payment ID.") from e

            payment_row = await postgres_service.base_get_by_attrs(
                model=Payment, filters={"id": payment_id}
            )
            if not payment_row:
                raise ValueError(f"Payment not found: {payment_id}")

            terminal = {"succeeded", "failed"}
            current = payment_row.status
            if current in terminal:
                status = current
                logger.info(
                    "Payment %s already %s, skipping simulation (idempotent redelivery)",
                    payment_id,
                    status,
                )
            else:
                status = await simulate_payment()
                await postgres_service.base_update(
                    model=Payment,
                    patch_data={"status": status, "processed_at": datetime.utcnow()},
                    filters={"id": payment_id},
                )
                logger.info(f"Payment {payment_id} processed with {status=}")
                if status == "failed":
                    logger.warning(f"Payment {payment_id} failed")
                payment_row = await postgres_service.base_get_by_attrs(
                    model=Payment, filters={"id": payment_id}
                )
                if not payment_row:
                    raise ValueError(f"Payment not found: {payment_id}")
            body = payment_row.to_dict()
            wh_url = payment_row.webhook_url or data.get("webhook_url")
            response, curl_command = await self.send_with_retry(url=wh_url,
                                                                body=body,
                                                                post_request=post_request,
                                                                max_retries=3,
                                                                timeout=10, )
            logger.info(f"Webhook sent: {response}")

        except Exception as e:
            logger.exception(f"Error processing payment message: {e}")
            raise


payment_handler_service = PaymentHandlerService(postgres_service=postgres_service)
