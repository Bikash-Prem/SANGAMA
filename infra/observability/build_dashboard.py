"""Generate the Grafana dashboard JSON (dashboards as code). Run after changing panels:

    python infra/observability/build_dashboard.py
"""

import json
from pathlib import Path

DS = {"type": "prometheus", "uid": "prom"}


def panel(i, title, targets, unit="short", x=0, y=0, w=12, h=8):
    return {"id": i, "type": "timeseries", "title": title, "datasource": DS,
            "gridPos": {"x": x, "y": y, "w": w, "h": h}, "fieldConfig": {"defaults": {"unit": unit}, "overrides": []},
            "targets": [{"refId": chr(65 + n), "expr": e, "legendFormat": lg} for n, (e, lg) in enumerate(targets)]}


LAT = 'histogram_quantile({q}, sum by (le) (rate(sangama_http_request_seconds_bucket{{route!~"/v1/stream.*"}}[5m])))'
PANELS = [
    panel(1, "Requests per second by route", [("sum by (route) (rate(sangama_http_requests_total[5m]))", "{{route}}")],
          "reqps", 0, 0),
    panel(2, "5xx error ratio (SLO: 99.5% success over 28 days)",
          [('sum(rate(sangama_http_requests_total{status=~"5.."}[5m])) / '
            "clamp_min(sum(rate(sangama_http_requests_total[5m])), 1e-9)", "5xx")], "percentunit", 12, 0),
    panel(3, "Latency p50 / p95 / p99 (SLO: p95 < 300 ms)",
          [(LAT.format(q=0.5), "p50"), (LAT.format(q=0.95), "p95"), (LAT.format(q=0.99), "p99")], "s", 0, 8),
    panel(4, "Guard decisions (refusal rate is a pilot stop criterion)",
          [("sum by (decision) (rate(sangama_guard_decisions_total[1h]))", "{{decision}}")], "short", 12, 8),
    panel(5, "Mandate call completion time (median)",
          [("histogram_quantile(0.5, sum by (le) (rate(sangama_mandate_completion_seconds_bucket[1h])))", "median")],
          "s", 0, 16),
    panel(6, "Orders settled on time vs late",
          [("sum by (on_time) (increase(sangama_orders_settled_total[1d]))", "on time = {{on_time}}")], "short", 12, 16),
    panel(7, "Queue depth, outbox lag, dead letters",
          [("max(sangama_queue_depth)", "queue"), ("sangama_outbox_unpublished", "outbox"),
           ("sangama_dead_letters", "dead letters")], "short", 0, 24),
    panel(8, "Adapter circuits open", [("max by (adapter) (sangama_circuit_open)", "{{adapter}}")], "short", 12, 24),
]
DASHBOARD = {"uid": "sangama-pilot", "title": "SANGAMA pilot", "schemaVersion": 39, "version": 1, "refresh": "30s",
             "time": {"from": "now-24h", "to": "now"}, "tags": ["sangama"], "panels": PANELS,
             "description": "SLOs and pilot stop criteria. Business panels show synthetic data unless collected in the field."}

if __name__ == "__main__":
    out = Path(__file__).parent / "grafana" / "dashboards" / "sangama.json"
    out.write_text(json.dumps(DASHBOARD, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out} ({len(PANELS)} panels)")
