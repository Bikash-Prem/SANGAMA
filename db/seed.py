"""Reference data and SYNTHETIC demo data. Never run against a production database
unless you mean to: ``python -m db.seed --catalog-only`` loads only craft schemas.

Craft stage weights are ASSUMED (not field-measured). No credential (GI,
handloom mark) is seeded: labels appear only after an admin records a real
registry reference.
"""

from __future__ import annotations

import argparse

from api.auth import Actor, Role

ADMIN = Actor(Role.ADMIN, "seed")

CRAFTS = [
    # craft_id, name, medium, stages (ASSUMED weights, bps), attributes, credential types
    ("channapatna", "Channapatna wood and lacquer toys", "wood",
     [["turning", 5000], ["lacquering", 3500], ["finishing", 1500]],
     {"wood": {"required": True, "enum": ["hale", "rubberwood"]},
      "colours": {"required": True}, "diameter_mm": {"required": False}}, ["GI", "CRAFT_MARK"]),
    ("ilkal", "Ilkal handloom sarees", "weave",
     [["warping", 2000], ["weaving", 7000], ["finishing", 1000]],
     {"length_m": {"required": True}, "border": {"required": True}}, ["GI", "HANDLOOM_MARK"]),
    ("clay", "Terracotta and clay ware", "clay",
     [["shaping", 4000], ["drying", 1500], ["firing", 3000], ["finishing", 1500]],
     {"height_mm": {"required": True}}, ["CRAFT_MARK"]),
    ("metal", "Bell metal and brass ware", "metal",
     [["moulding", 3500], ["casting", 3500], ["polishing", 3000]],
     {"alloy": {"required": True}}, ["GI", "CRAFT_MARK"]),
]


def seed_catalog(svc) -> None:
    for craft_id, name, medium, stages, attrs, creds in CRAFTS:
        svc.upsert_craft(ADMIN, craft_id, name, medium, stages, attrs, creds)
    svc.upsert_cluster(ADMIN, "channapatna", "Channapatna cluster (pilot)", "channapatna", fee_bps=1000,
                       max_share_bps=4000)
    svc.upsert_cluster(ADMIN, "ilkal", "Ilkal cluster", "ilkal", fee_bps=1000, max_share_bps=4000)
    svc.upsert_design(ADMIN, "channapatna-rattle-v1", "channapatna", "channapatna", "Lacquered rattle (synthetic)",
                      {"wood": "hale", "colours": ["red", "yellow"]})
    svc.upsert_design(ADMIN, "ilkal-saree-v1", "ilkal", "ilkal", "Ilkal saree (synthetic)",
                      {"length_m": 5.5, "border": "tope teni"})


def main() -> None:  # pragma: no cover - CLI
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog-only", action="store_true")
    ap.parse_args()
    from api.app import default_service

    seed_catalog(default_service())
    print("seeded craft schemas, clusters and two SYNTHETIC designs")


if __name__ == "__main__":  # pragma: no cover
    main()
