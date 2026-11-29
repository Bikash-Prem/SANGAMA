"""Dashboards and alerts as code must only reference metrics the app actually exports."""

import json
import re
from pathlib import Path

from api import metrics_prom

ROOT = Path(__file__).resolve().parents[1]


def exported() -> set[str]:
    names = set()
    suffixes = {"counter": ["_total"], "histogram": ["_bucket", "_sum", "_count"], "gauge": [""]}
    for m in metrics_prom.REGISTRY.collect():  # labelled metrics with no samples yet still count
        names.add(m.name)
        names.update(m.name + suf for suf in suffixes.get(m.type, []))
    return names


def referenced(text: str) -> set[str]:
    return set(re.findall(r"\bsangama_[a-z_]+", text))


def test_alert_rules_reference_real_metrics():
    used = referenced((ROOT / "infra/observability/alerts.yml").read_text())
    assert used and used <= exported(), used - exported()


def test_dashboard_references_real_metrics():
    dash = json.loads((ROOT / "infra/observability/grafana/dashboards/sangama.json").read_text())
    used = set()
    for p in dash["panels"]:
        for t in p["targets"]:
            used |= referenced(t["expr"])
    assert used and used <= exported(), used - exported()


def test_alerts_point_at_runbooks():
    text = (ROOT / "infra/observability/alerts.yml").read_text()
    anchors = set(re.findall(r'RUNBOOKS\.md#([a-z0-9-]+)', text))
    runbook = (ROOT / "docs/RUNBOOKS.md").read_text().lower()
    for a in anchors:
        title = a.split("-", 1)[1].replace("-", " ")
        assert title in runbook, a


def test_logs_are_json_with_trace_id(capsys):
    import logging

    from api.observability import JsonFormatter, trace_id_var

    token = trace_id_var.set("abc123")
    try:
        rec = logging.LogRecord("sangama", logging.INFO, __file__, 1, "hello", None, None)
        rec.fields = {"order_id": "ord_1"}
        out = json.loads(JsonFormatter().format(rec))
    finally:
        trace_id_var.reset(token)
    assert out == {"level": "INFO", "msg": "hello", "logger": "sangama", "trace_id": "abc123", "order_id": "ord_1"}
