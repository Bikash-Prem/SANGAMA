"""What an anonymous visitor can reach. Production exposes only the public product surface."""

from __future__ import annotations

import pytest

from tests.helpers import World, client

PROD = dict(env="prod", dev_header_auth=False, storage_provider="memory")


def test_prod_hides_api_docs_and_schema():
    c = client(World(), **PROD)
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert c.get(path).status_code == 404, path


def test_dev_keeps_api_docs():
    c = client(World())
    assert c.get("/openapi.json").status_code == 200


def test_prod_metrics_need_the_token(monkeypatch):
    monkeypatch.delenv("SANGAMA_METRICS_TOKEN", raising=False)
    c = client(World(), **PROD)
    assert c.get("/metrics").status_code == 404  # no token configured: endpoint is off
    monkeypatch.setenv("SANGAMA_METRICS_TOKEN", "t0ken")
    c = client(World(), **PROD)
    assert c.get("/metrics").status_code == 401
    assert c.get("/metrics", headers={"Authorization": "Bearer t0ken"}).status_code == 200


@pytest.mark.parametrize("path", ["/v1/orders", "/v1/makers", "/v1/catalog", "/v1/board", "/v1/quality/queue",
                                  "/v1/admin/flags", "/v1/makers/maker1/earnings", "/v1/signals/x"])
def test_prod_private_routes_need_sign_in(path):
    c = client(World(), **PROD)
    assert c.get(path).status_code == 401
    # dev identity headers are ignored outside dev
    assert c.get(path, headers={"X-Role": "admin", "X-Actor-Id": "admin1"}).status_code == 401


def test_prod_has_no_dev_routes():
    c = client(World(), **PROD)
    assert c.post("/v1/dev/demo/reset", headers={"Idempotency-Key": "k"}).status_code == 404
    assert c.get("/v1/dev/otp-outbox", params={"login": "x"}).status_code == 404


def test_public_capacity_is_cdn_cacheable_and_revalidates():
    c = client(World())
    r = c.get("/v1/public/capacity")
    assert r.status_code == 200
    assert "s-maxage" in r.headers["cache-control"] and "public" in r.headers["cache-control"]
    tag = r.headers["etag"]
    r2 = c.get("/v1/public/capacity", headers={"If-None-Match": tag})
    assert r2.status_code == 304 and r2.headers["etag"] == tag and not r2.content


def test_private_responses_are_never_shared_caches():
    w = World()
    c = client(w)
    r = c.get("/v1/orders", headers={"X-Role": "buyer", "X-Actor-Id": "buyer1"})
    cc = r.headers.get("cache-control", "")
    assert "public" not in cc and ("private" in cc or "no-store" in cc)
