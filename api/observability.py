"""Structured logs, trace IDs and the pilot's stop-criteria metrics.

In-process counters for the pilot; export to Prometheus/OpenTelemetry later
without changing call sites.
"""

from __future__ import annotations

import json
import logging
import statistics
import uuid
from collections import Counter
from contextvars import ContextVar
from dataclasses import dataclass, field

trace_id_var: ContextVar[str] = ContextVar("trace_id", default="")


def new_trace_id() -> str:
    return uuid.uuid4().hex


def current_trace_id() -> str:
    return trace_id_var.get() or new_trace_id()


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        out = {
            "level": record.levelname,
            "msg": record.getMessage(),
            "logger": record.name,
            "trace_id": trace_id_var.get(),
        }
        extra = getattr(record, "fields", None)
        if extra:
            out.update(extra)
        return json.dumps(out, default=str)


log = logging.getLogger("sangama")
if not log.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(JsonFormatter())
    log.addHandler(_h)
    log.setLevel(logging.INFO)
    log.propagate = False


def info(msg: str, **fields) -> None:
    log.info(msg, extra={"fields": fields})


@dataclass
class Metrics:
    guard_decisions: Counter = field(default_factory=Counter)
    transitions_rejected: int = 0
    mandate_completion_s: list[float] = field(default_factory=list)
    on_time: Counter = field(default_factory=Counter)  # "on_time" / "late"
    forecasts: list[tuple[float, bool]] = field(default_factory=list)  # (p_on_time, outcome)
    queue_depth: Counter = field(default_factory=Counter)

    def snapshot(self) -> dict:
        total = sum(self.guard_decisions.values())
        refused = total - self.guard_decisions.get("APPROVED", 0)
        forecast_error = (
            statistics.fmean((p - float(y)) ** 2 for p, y in self.forecasts) if self.forecasts else None
        )
        delivered = sum(self.on_time.values())
        return {
            "guard_decisions": dict(self.guard_decisions),
            "guard_refusal_rate": (refused / total) if total else None,
            "transitions_rejected": self.transitions_rejected,
            "mandate_completion_median_s": statistics.median(self.mandate_completion_s) if self.mandate_completion_s else None,
            "on_time_rate": (self.on_time["on_time"] / delivered) if delivered else None,
            "forecast_brier": forecast_error,
            "label": "pilot metrics from this process; not field data unless collected in the field",
        }
