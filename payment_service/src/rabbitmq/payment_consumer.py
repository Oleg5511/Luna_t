from __future__ import annotations

from faststream.rabbit import RabbitBroker, RabbitMessage

from core.logger import get_logger
from core.settings import get_settings
from handlers.payment_handler import payment_handler_service
from rabbitmq.faststream_broker import rabbit_dlq, rabbit_payments_new, rabbit_retry

config = get_settings()
logger = get_logger()

try:
    max_retries = int(getattr(config, "rabbit_max_retries", "3") or 3)
except (TypeError, ValueError):
    max_retries = 3


def _retry_count(headers: dict | None) -> int:
    if not headers:
        return 0
    v = headers.get("x-retry-count", 0)
    if v is None:
        return 0
    if isinstance(v, bytes):
        v = v.decode()
    return int(v)


def attach_payment_consumer(broker: RabbitBroker) -> None:
    @broker.subscriber(rabbit_payments_new)
    async def handle_payment_message(body: dict, message: RabbitMessage) -> None:
        try:
            await payment_handler_service.handle_message(body)
        except Exception:
            logger.exception("Payment consumer handler error.")
            retries = _retry_count(message.headers)
            if retries < max_retries:
                await broker.publish(body,
                                     queue=rabbit_retry,
                                     headers={"x-retry-count": retries + 1},
                                     persist=True,)
            else:
                logger.debug("Sending to DLQ: %s", body)
                await broker.publish(body, queue=rabbit_dlq, persist=True)
