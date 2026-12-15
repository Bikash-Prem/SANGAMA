"""Crafts (craft-specific schemas), clusters (fee, share cap), designs and credentials.

No label such as "handmade", "GI" or "handloom" is ever shown unless a
credential record backs it (see ``labels_for``).
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.auth import Actor, require
from db.models import ClusterRecord, CraftRecord, CredentialRecord, DesignRecord
from services.base import ServiceBase, new_id
from services.errors import Conflict, Invalid, NotFound

# Label -> credential kind required. A label with no credential is never rendered.
LABEL_REQUIRES = {
    "GI": "GI",
    "Handloom": "HANDLOOM_MARK",
    "Handmade": "CRAFT_MARK",
}


def _validate_stages(stages: list) -> list[list]:
    if not stages:
        raise Invalid("a craft needs at least one production stage")
    names, total = set(), 0
    out = []
    for item in stages:
        name, w = str(item[0]), int(item[1])
        if not name or name in names or w <= 0:
            raise Invalid("stage names must be unique and weights positive")
        names.add(name)
        total += w
        out.append([name, w])
    if total != 10000:
        raise Invalid(f"stage weights must sum to 10000 basis points, got {total}")
    return out


class CatalogMixin(ServiceBase):
    def upsert_craft(self, actor: Actor, craft_id: str, name: str, medium: str, stages: list,
                     attributes: dict | None = None, credential_types: list | None = None) -> dict:
        require(actor, "admin.catalog")
        stages = _validate_stages(stages)
        with self.tx() as s:
            c = s.get(CraftRecord, craft_id)
            if c is None:
                c = CraftRecord(craft_id=craft_id)
                s.add(c)
            c.name, c.medium, c.stages = name, medium, stages
            c.attributes = attributes or {}
            c.credential_types = credential_types or []
            return {"craft_id": craft_id, "stages": stages}

    def upsert_cluster(self, actor: Actor, cluster_id: str, name: str, craft_id: str,
                       fee_bps: int = 1000, max_share_bps: int = 4000) -> dict:
        require(actor, "admin.catalog")
        if not 0 <= fee_bps <= 5000 or not 0 < max_share_bps <= 10000:
            raise Invalid("fee 0-5000 bps, share 1-10000 bps")
        with self.tx() as s:
            if s.get(CraftRecord, craft_id) is None:
                raise NotFound("craft not found")
            c = s.get(ClusterRecord, cluster_id) or ClusterRecord(cluster_id=cluster_id)
            c.name, c.craft_id, c.fee_bps, c.max_share_bps = name, craft_id, fee_bps, max_share_bps
            s.merge(c)
            return {"cluster_id": cluster_id, "fee_bps": fee_bps, "max_share_bps": max_share_bps}

    def upsert_design(self, actor: Actor, design_class: str, craft_id: str, cluster_id: str, name: str,
                      attributes: dict | None = None) -> dict:
        require(actor, "admin.catalog")
        with self.tx() as s:
            craft = s.get(CraftRecord, craft_id)
            if craft is None or s.get(ClusterRecord, cluster_id) is None:
                raise NotFound("craft or cluster not found")
            attributes = attributes or {}
            required = [k for k, spec in (craft.attributes or {}).items() if spec.get("required")]
            missing = [k for k in required if k not in attributes]
            if missing:
                raise Invalid(f"design is missing required {craft_id} attributes: {missing}")
            d = s.get(DesignRecord, design_class) or DesignRecord(design_class=design_class)
            d.craft_id, d.cluster_id, d.name, d.attributes = craft_id, cluster_id, name, attributes
            s.merge(d)
            self.__dict__.get("_design_names", {}).pop(design_class, None)
            return {"design_class": design_class}

    def add_credential(self, actor: Actor, subject_type: str, subject_id: str, kind: str, registry_ref: str) -> dict:
        require(actor, "admin.catalog")
        if not registry_ref.strip():
            raise Invalid("a credential needs a registry reference (registration or certificate number)")
        with self.tx() as s:
            cid = new_id("cred")
            s.add(CredentialRecord(credential_id=cid, subject_type=subject_type, subject_id=subject_id, kind=kind,
                                   registry_ref=registry_ref, verified_by=actor.label, verified_at=self.clock.now()))
            return {"credential_id": cid}

    def labels_for(self, s: Session, design_class: str) -> list[dict]:
        """Labels backed by a current credential. Everything else is omitted, never implied."""
        now = self.clock.now()
        creds = s.execute(select(CredentialRecord).where(
            CredentialRecord.subject_type == "design", CredentialRecord.subject_id == design_class)).scalars()
        kinds = {c.kind: c for c in creds if c.expires_at is None or c.expires_at > now}
        out = []
        for label, kind in LABEL_REQUIRES.items():
            if kind in kinds:
                out.append({"label": label, "proof": "credential-verified", "registry_ref": kinds[kind].registry_ref})
        return out

    def catalog(self, actor: Actor) -> dict:
        with self.tx() as s:
            photos = self.listing_photo_urls(s)  # type: ignore[attr-defined]
            return {
                "crafts": [{"craft_id": c.craft_id, "name": c.name, "medium": c.medium, "stages": c.stages,
                            "attributes": c.attributes, "credential_types": c.credential_types}
                           for c in s.execute(select(CraftRecord)).scalars()],
                "clusters": [{"cluster_id": c.cluster_id, "name": c.name, "craft_id": c.craft_id,
                              "fee_bps": c.fee_bps, "max_share_bps": c.max_share_bps}
                             for c in s.execute(select(ClusterRecord)).scalars()],
                "designs": [{"design_class": d.design_class, "craft_id": d.craft_id, "cluster_id": d.cluster_id,
                             "name": d.name, "attributes": d.attributes, "labels": self.labels_for(s, d.design_class),
                             "photo": photos.get(d.design_class)}
                            for d in s.execute(select(DesignRecord).where(DesignRecord.active.is_(True))).scalars()],
            }


__all__ = ["CatalogMixin", "LABEL_REQUIRES", "Conflict"]


# --------------------------------------------------------------------------- feature flags
import zlib  # noqa: E402

from db.models import FeatureFlag  # noqa: E402


class FlagsMixin(ServiceBase):
    def set_flag(self, actor: Actor, key: str, enabled: bool, rollout_pct: int = 100) -> dict:
        require(actor, "admin.flags")
        with self.tx() as s:
            f = s.get(FeatureFlag, key) or FeatureFlag(key=key)
            f.enabled, f.rollout_pct = enabled, rollout_pct
            s.merge(f)
            return {"key": key, "enabled": enabled, "rollout_pct": rollout_pct}

    def flags(self) -> dict[str, dict]:
        with self.tx() as s:
            return {f.key: {"enabled": f.enabled, "rollout_pct": f.rollout_pct}
                    for f in s.execute(select(FeatureFlag)).scalars()}

    def flag_enabled(self, key: str, subject: str = "") -> bool:
        """Deterministic percentage rollout: the same subject always gets the same answer."""
        with self.tx() as s:
            f = s.get(FeatureFlag, key)
            if f is None or not f.enabled:
                return False
            return (zlib.crc32(f"{key}:{subject}".encode()) % 100) < f.rollout_pct
