"""OpenTelemetry tracing. Exports OTLP/HTTP when OTEL_EXPORTER_OTLP_ENDPOINT is set; otherwise off."""

from __future__ import annotations


def setup_tracing(app, cfg) -> bool:
    if not cfg.otel_endpoint:
        return False
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    provider = TracerProvider(resource=Resource.create({"service.name": "sangama-api", "deployment.environment": cfg.env}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=f"{cfg.otel_endpoint}/v1/traces")))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app, excluded_urls="healthz,readyz,metrics")
    return True


def tracer():
    from opentelemetry import trace

    return trace.get_tracer("sangama")
