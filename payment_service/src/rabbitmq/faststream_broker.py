from __future__ import annotations

from faststream.rabbit import RabbitBroker, RabbitQueue

from core.settings import get_settings

config = get_settings()

QUEUE_DLQ = "payments.dlq"
QUEUE_RETRY = "payments.retry"
QUEUE_PAYMENTS_NEW = "payments.new"

_retry_delay_ms = config.rabbit_retry_delay_ms
try:
    parsed = int(str(getattr(config, "rabbit_retry_delay_ms", "5000") or "5000"))
    if parsed >= 1000:
        _retry_delay_ms = parsed
except (TypeError, ValueError):
    pass

rabbit_dlq = RabbitQueue(QUEUE_DLQ, durable=True)

rabbit_retry = RabbitQueue(QUEUE_RETRY,
                           durable=True,
                           arguments={"x-message-ttl": _retry_delay_ms,
                                      "x-dead-letter-exchange": "",
                                      "x-dead-letter-routing-key": QUEUE_PAYMENTS_NEW, }, )

rabbit_payments_new = RabbitQueue(QUEUE_PAYMENTS_NEW,
                                  durable=True,
                                  arguments={"x-dead-letter-exchange": "",
                                             "x-dead-letter-routing-key": QUEUE_DLQ, },)

_broker: RabbitBroker | None = None


def get_broker() -> RabbitBroker:
    global _broker
    if _broker is None:
        _broker = RabbitBroker(config.rabbit_url)
    return _broker


async def ensure_rabbit_topology(broker: RabbitBroker) -> None:
    await broker.declare_queue(rabbit_dlq)
    await broker.declare_queue(rabbit_retry)
    await broker.declare_queue(rabbit_payments_new)
