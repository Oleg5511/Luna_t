import asyncio
import contextlib
import logging
import random
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from http import HTTPStatus

import httpx
import pytz
import uvicorn
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from fastapi import FastAPI, HTTPException
from fastapi.responses import ORJSONResponse
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from core.logger import get_logger
from core.otel_config import configure_tracing, instrument_app
from core.settings import get_settings
from api import router
from rabbitmq.faststream_broker import ensure_rabbit_topology, get_broker
from rabbitmq.outbox_dispatcher import flush_pending_outbox, outbox_flush_loop

config = get_settings()
logger = get_logger()

scheduler = AsyncIOScheduler(timezone=pytz.timezone("Europe/Moscow"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Инициализация настроек до запуска сервиса"""
    broker = get_broker()
    await broker.start()
    await ensure_rabbit_topology(broker)
    try:
        await flush_pending_outbox()
    except Exception:
        logger.exception("Initial outbox flush failed")

    outbox_stop = asyncio.Event()
    outbox_task = asyncio.create_task(outbox_flush_loop(outbox_stop))

    yield

    outbox_stop.set()
    outbox_task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await outbox_task
    await broker.close()


app = FastAPI(
    title=config.project_name,
    docs_url=None if not config.is_debug_mode else "/payment_service/api/openapi",
    openapi_url="/payment_service/openapi.json",
    default_response_class=ORJSONResponse,
    description=config.project_description,
    version=config.project_version,
    lifespan=lifespan,
    debug=config.is_debug_mode,
)

instrument_app(app)

origins = ["*"]


@app.middleware("http")
async def catch_exceptions_middleware(request: Request, call_next):
    try:
        return await call_next(request)
    except HTTPException as http_e:
        return JSONResponse(status_code=http_e.status_code, content={"detail": http_e.detail}, )
    except Exception as e:
        logger.exception(e)
        return JSONResponse(status_code=HTTPStatus.BAD_REQUEST,
                            content={"detail": "Something goes wrong. We already work on it."}, )


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=config.base_port,
        workers=1,
        log_level=logging.DEBUG,
    )
