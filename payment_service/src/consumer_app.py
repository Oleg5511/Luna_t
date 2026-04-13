from faststream import FastStream

from rabbitmq.faststream_broker import ensure_rabbit_topology, get_broker
from rabbitmq.payment_consumer import attach_payment_consumer

broker = get_broker()
attach_payment_consumer(broker)

app = FastStream(broker)


@app.after_startup
async def _declare_topology() -> None:
    await ensure_rabbit_topology(broker)
