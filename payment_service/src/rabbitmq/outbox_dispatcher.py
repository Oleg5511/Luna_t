from __future__ import annotations

import asyncio
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from core.logger import get_logger
from db.data_access_level import postgres_service
from models.payment_models import Outbox
from rabbitmq.faststream_broker import get_broker, rabbit_payments_new, ensure_rabbit_topology

logger = get_logger()


async def flush_pending_outbox(limit: int = 50) -> None:
    broker = get_broker()
    async with postgres_service.get_session() as session:
        try:
            result = await session.execute(
                select(Outbox)
                .where(Outbox.published_at.is_(None))
                .order_by(Outbox.created_at)
                .limit(limit)
                .with_for_update(skip_locked=True)
            )
            rows = result.scalars().all()
            for row in rows:
                await broker.publish(
                    row.payload,
                    queue=rabbit_payments_new,
                    persist=True,
                )
                row.published_at = datetime.utcnow()
            await session.commit()
        except SQLAlchemyError:
            await session.rollback()
            logger.exception("Outbox flush DB error")
            raise
        except Exception:
            await session.rollback()
            logger.exception("Outbox flush error")
            raise


async def outbox_flush_loop(stop: asyncio.Event, interval_sec: float = 5.0) -> None:
    broker = get_broker()
    await ensure_rabbit_topology(broker)
    while not stop.is_set():
        try:
            await flush_pending_outbox()
        except Exception:
            logger.exception("Periodic outbox flush failed")
        try:
            await asyncio.wait_for(stop.wait(), timeout=interval_sec)
        except asyncio.TimeoutError:
            continue
