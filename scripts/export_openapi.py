"""Generate docs/openapi.json and docs/API.md from the live FastAPI app (no DB needed).

    python scripts/export_openapi.py          # write
    python scripts/export_openapi.py --check  # CI: fail if committed spec drifted
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("SANGAMA_NO_DEFAULT_APP", "1")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

ROOT = Path(__file__).resolve().parents[1]


def build_spec() -> dict:
    import secrets

    from adapters.payments_sandbox import SandboxPayments
    from api.app import create_app
    from common.config import Settings
    from db.session import make_sessionmaker
    from services import Sangama

    cfg = Settings(env="test", database_url="sqlite://", signing_key=b"k" * 32, field_key=secrets.token_bytes(32),
                   pii_pepper=b"p", jwt_secret=b"j" * 32, public_base_url="https://api.sangama.example")
    from common import crypto

    crypto.configure(cfg.field_key, cfg.pii_pepper)
    svc = Sangama(make_sessionmaker("sqlite://"), cfg.signing_key, SandboxPayments())
    return create_app(svc, cfg).openapi()


def render_markdown(spec: dict) -> str:
    out = [f"# SANGAMA API {spec['info']['version']}", "",
           "Generated from `docs/openapi.json` by `scripts/export_openapi.py`. Do not edit by hand.", "",
           spec["info"].get("description", ""), "",
           "## Conventions", "",
           "- Base path `/v1`. Breaking changes ship as `/v2`; `/v1` stays supported for 12 months after.",
           "- Auth: `Authorization: Bearer <access token>` (15 min). Refresh with `POST /v1/auth/refresh`.",
           "- Every mutating call needs `Idempotency-Key` (<=120 chars). A retry with the same key and body returns "
           "the first response with `idempotent_replay: true`; the same key with a different body is `409`.",
           "- Errors are RFC 9457 `application/problem+json`: `type`, `title`, `status`, `detail`, `code`, "
           "`trace_id`, `instance`.",
           "- Lists use cursor pagination: `?limit=` and `?cursor=` from `next_cursor`.",
           "- `GET /v1/orders/{id}` returns a weak `ETag`; send `If-None-Match` for `304`, and `If-Match` on "
           "`accept` for optimistic concurrency (`412` if stale).",
           "- Live updates: `GET /v1/stream/orders/{id}` and `/v1/stream/board` (Server-Sent Events).",
           "- Webhooks: `POST /v1/webhooks/{telephony|whatsapp|payments}` with `X-Sangama-Timestamp`, "
           "`X-Sangama-Signature: v1=<hmac>`, `X-Sangama-Event-Id`; 300 s replay window.",
           "- Rate limits: token bucket per IP and per user; `429` with `Retry-After`.", ""]
    by_tag: dict[str, list[str]] = {}
    for path, ops in sorted(spec["paths"].items()):
        for method, op in ops.items():
            tag = (op.get("tags") or ["other"])[0]
            summary = op.get("summary", "")
            by_tag.setdefault(tag, []).append(f"| `{method.upper()}` | `{path}` | {summary} |")
    for tag, rows in by_tag.items():
        out += [f"## {tag}", "", "| Method | Path | Summary |", "|---|---|---|", *rows, ""]
    return "\n".join(out)


def main() -> int:
    spec = build_spec()
    text = json.dumps(spec, indent=2, sort_keys=True) + "\n"
    md = render_markdown(spec) + "\n"
    spec_path, md_path = ROOT / "docs" / "openapi.json", ROOT / "docs" / "API.md"
    if "--check" in sys.argv:
        ok = spec_path.exists() and spec_path.read_text(encoding="utf-8") == text
        print("openapi up to date" if ok else "openapi drift: run scripts/export_openapi.py")
        return 0 if ok else 1
    spec_path.write_text(text, encoding="utf-8")
    md_path.write_text(md, encoding="utf-8")
    print(f"wrote {spec_path} ({len(spec['paths'])} paths) and {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
