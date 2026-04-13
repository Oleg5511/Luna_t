import datetime
import uuid
from sqlalchemy import Column, UUID, TIMESTAMP, Index
from sqlalchemy.orm import declarative_base, declared_attr

Base = declarative_base()


class BaseModelMixin(Base):
    __abstract__ = True
    id = Column(UUID(as_uuid=True), primary_key=True, nullable=False, default=uuid.uuid4)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.datetime.utcnow)
    updated_at = Column(TIMESTAMP, nullable=False, default=datetime.datetime.utcnow,
                        onupdate=datetime.datetime.utcnow, )

    @declared_attr
    def __table_args__(cls):
        return (Index(f"ix_{cls.__name__.lower()}_created_at", cls.created_at),
                Index(f"ix_{cls.__name__.lower()}_id", cls.id))

    def to_dict(self, except_: list[str] | None = None):
        """Преобразует объект модели в словарь."""
        except_ = set(except_ or [])
        return {column.name: getattr(self, column.name) for column in self.__table__.columns
                if column.name not in except_}
