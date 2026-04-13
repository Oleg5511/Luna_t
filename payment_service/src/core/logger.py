import asyncio
import logging
import time
import traceback
from contextlib import asynccontextmanager

from core.settings import get_settings

logger: logging.Logger | None = None

config = get_settings()


LOGGER_LEVEL = logging.DEBUG if config.is_debug_mode else logging.INFO


def push_notification(exc: Exception | None, record: logging.LogRecord):
    """Функция-хук, вызывается на exception"""

    async def _send():
        if exc:
            tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
            error_name = type(exc).__name__

        else:
            print("Функция X вызвана без exception")
            print("Сообщение:", record.getMessage())
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(_send())
    except RuntimeError:
        asyncio.run(_send())


class CallbackHandler(logging.Handler):
    def emit(self, record: logging.LogRecord):
        if record.levelno >= logging.ERROR:
            exc = record.exc_info[1] if record.exc_info else None
            push_notification(exc, record)


def get_logger():
    """
    Возвращает глобальный логгер
    """
    global logger
    if not logger:
        logger = logging.getLogger("app_logger")
        logger.setLevel(LOGGER_LEVEL)

        formatter = logging.Formatter(
            "| %(asctime)s | [%(levelname)s | %(filename)s:%(lineno)s] %(message)s"
        )

        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)

        callback_handler = CallbackHandler()

        if logger.hasHandlers():
            logger.handlers.clear()

        logger.addHandler(stream_handler)
        logger.addHandler(callback_handler)

    return logger


logger = get_logger()


@asynccontextmanager
async def timed(name: str):
    start = time.perf_counter()
    yield
    elapsed = time.perf_counter() - start
    logger.debug(f"TIMED: {name} took {elapsed:.3f}s")
