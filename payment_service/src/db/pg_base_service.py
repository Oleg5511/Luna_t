from collections.abc import Callable
from sqlalchemy.orm import DeclarativeMeta
from abc import ABC
from core.logger import get_logger
from db.postgres_session import dsn
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

logger = get_logger()

class BaseService(ABC):
    def __init__(self, session_factory: Callable[[], AsyncSession] = None):
        self._session_factory = session_factory
        self.engine = create_async_engine(dsn, echo=False, future=True)


