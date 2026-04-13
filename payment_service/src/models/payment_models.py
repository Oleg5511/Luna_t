from sqlalchemy import Column, String, Index, Numeric, TIMESTAMP
from sqlalchemy.dialects.postgresql import JSONB

from models.base_model import BaseModelMixin, Base


class Payment(BaseModelMixin):
    __tablename__ = "payment"
    __table_args__ = (Index("idx_payment", "id"),
                      {"schema": "payment"},)

    amount = Column(Numeric(10, 2), nullable=False, comment="Сумма")
    currency = Column(String, nullable=False, comment="Валюта")
    description = Column(String, nullable=True, comment="Описание")
    meta_data = Column(JSONB, nullable=True, comment="Описание")
    status = Column(String, nullable=True, comment="Описание")
    idempotency_key = Column(String, nullable=True, comment="Описание", unique=True)
    webhook_url = Column(String, nullable=True, comment="Описание")
    processed_at = Column(TIMESTAMP, nullable=True, comment="Время завершения обработки")


class Outbox(BaseModelMixin):
    __tablename__ = "outbox"
    __table_args__ = ({"schema": "payment"},)

    payload = Column(JSONB, nullable=False, comment="Тело события для RabbitMQ")
    published_at = Column(TIMESTAMP, nullable=True, comment="Время успешной публикации")

