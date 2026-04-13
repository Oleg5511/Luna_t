from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.sampling import TraceIdRatioBased
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

from opentelemetry.propagate import set_global_textmap
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

from core.settings import get_settings

config = get_settings()


def configure_tracing(service_name: str):
    resource = Resource(
        attributes={
            "service.name": service_name,
        }
    )

    tracer_provider = TracerProvider(resource=resource, sampler=TraceIdRatioBased(0.9))
    trace.set_tracer_provider(tracer_provider)

    otlp_exporter = OTLPSpanExporter(
        endpoint=config.tempo_config,
        insecure=True,
    )

    span_processor = BatchSpanProcessor(otlp_exporter)
    tracer_provider.add_span_processor(span_processor)

    # Ставим глобальный пропагатор до инструментирования!
    set_global_textmap(TraceContextTextMapPropagator())


def instrument_app(app):
    # Инструментируем библиотеки
    FastAPIInstrumentor.instrument_app(app)
    RequestsInstrumentor().instrument()  # Обязательно после установки пропагатора
    RedisInstrumentor().instrument()
    SQLAlchemyInstrumentor().instrument()
    HTTPXClientInstrumentor().instrument()
