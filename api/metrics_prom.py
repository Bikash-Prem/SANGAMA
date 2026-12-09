"""Prometheus metrics. Route templates (not raw paths) as labels to bound cardinality."""

from __future__ import annotations

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, generate_latest

REGISTRY = CollectorRegistry()

HTTP_REQUESTS = Counter("sangama_http_requests_total", "HTTP requests", ["method", "route", "status"], registry=REGISTRY)
HTTP_LATENCY = Histogram("sangama_http_request_seconds", "HTTP latency", ["method", "route"], registry=REGISTRY,
                         buckets=(0.01, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5, 1, 2, 5, 10))
GUARD_DECISIONS = Counter("sangama_guard_decisions_total", "Guard decisions", ["decision", "proposer"], registry=REGISTRY)
TRANSITIONS_REJECTED = Counter("sangama_transitions_rejected_total", "Illegal transitions refused", registry=REGISTRY)
MANDATE_COMPLETION = Histogram("sangama_mandate_completion_seconds", "Draft to keypad confirm", registry=REGISTRY,
                               buckets=(10, 30, 60, 120, 300, 600, 1800))
ORDERS_SETTLED = Counter("sangama_orders_settled_total", "Settled orders", ["on_time"], registry=REGISTRY)
QUEUE_DEPTH = Gauge("sangama_queue_depth", "Pending jobs", ["queue"], registry=REGISTRY)
DEAD_LETTERS = Gauge("sangama_dead_letters", "Jobs in the dead-letter table", registry=REGISTRY)
OUTBOX_LAG = Gauge("sangama_outbox_unpublished", "Outbox rows not yet published", registry=REGISTRY)
CIRCUIT_OPEN = Gauge("sangama_circuit_open", "1 if an adapter circuit is open", ["adapter"], registry=REGISTRY)
SSE_SUBSCRIBERS = Gauge("sangama_sse_subscribers", "Open SSE streams", registry=REGISTRY)


def observe_scope(scope, status: int, seconds: float) -> None:
    """Label by the matched route template (bounded cardinality), never by the raw path."""
    template = getattr(scope.get("route"), "path", "unmatched")
    HTTP_REQUESTS.labels(scope["method"], template, str(status)).inc()
    HTTP_LATENCY.labels(scope["method"], template).observe(seconds)


def render() -> bytes:
    from common.resilience import all_breakers

    for name, state in all_breakers().items():
        CIRCUIT_OPEN.labels(name).set(1 if state == "open" else 0)
    return generate_latest(REGISTRY)
