"""OpenTelemetry tracing. Off unless an OTLP address or Langfuse keys are set.

Langfuse receives the same spans through its OpenTelemetry address, so it needs no second library.
Spans hold names, durations, token counts and models. They never hold prompts, code or answers.
"""

import base64

from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from app.core.config import get_settings


def exporters() -> list[OTLPSpanExporter]:
    settings = get_settings()
    found = []
    if settings.otel_endpoint:
        found.append(OTLPSpanExporter(endpoint=f"{settings.otel_endpoint.rstrip('/')}/v1/traces"))
    if settings.langfuse_public_key and settings.langfuse_secret_key:
        pair = f"{settings.langfuse_public_key}:{settings.langfuse_secret_key.get_secret_value()}"
        found.append(
            OTLPSpanExporter(
                endpoint=f"{settings.langfuse_host.rstrip('/')}/api/public/otel/v1/traces",
                headers={"Authorization": f"Basic {base64.b64encode(pair.encode()).decode()}"},
            )
        )
    return found


def setup_tracing(service: str) -> TracerProvider | None:
    targets = exporters()
    if not targets:
        return None
    provider = TracerProvider(
        resource=Resource.create({"service.name": service, "deployment.environment.name": get_settings().environment})
    )
    for exporter in targets:
        provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    return provider


def trace_requests(app: FastAPI, provider: TracerProvider) -> None:
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider, excluded_urls="health")
