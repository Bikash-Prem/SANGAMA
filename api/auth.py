"""Role-based access control.

Pilot stand-in for authentication: the caller identifies with headers
``X-Role`` and ``X-Actor-Id``. Real auth (OTP for makers via IVR, OIDC for
buyers and coordinators) replaces ``actor_from_headers`` only; the permission
table and every check below stay the same. This is listed in LIMITS.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Role(str, Enum):
    BUYER = "buyer"
    MAKER = "maker"
    COORDINATOR = "coordinator"
    ADMIN = "admin"
    SYSTEM = "system"  # voice/IVR worker, background jobs


R = Role

PERMISSIONS: dict[str, frozenset[Role]] = {
    "maker.register": frozenset({R.COORDINATOR, R.ADMIN}),
    "mandate.draft": frozenset({R.MAKER, R.SYSTEM}),
    "mandate.confirm": frozenset({R.MAKER, R.SYSTEM}),
    "mandate.read_own": frozenset({R.MAKER}),
    "mandate.revoke": frozenset({R.MAKER}),
    "order.request": frozenset({R.BUYER}),
    "shop.order": frozenset({R.BUYER}),
    "review.write": frozenset({R.BUYER}),
    "review.reply": frozenset({R.MAKER}),
    "review.report": frozenset({R.BUYER, R.MAKER, R.COORDINATOR}),
    "review.moderate": frozenset({R.COORDINATOR, R.ADMIN}),
    "shop.manage": frozenset({R.COORDINATOR, R.ADMIN}),
    "shop.sell": frozenset({R.MAKER, R.COORDINATOR, R.ADMIN}),
    # Sell on SANGAMA: an applicant is a buyer account until a coordinator verifies them in person.
    "sell.apply": frozenset({R.BUYER, R.MAKER}),
    "sell.verify": frozenset({R.COORDINATOR}),
    "sell.suspend": frozenset({R.ADMIN}),
    "listing.own": frozenset({R.MAKER}),
    "listing.review": frozenset({R.COORDINATOR}),
    # Order mandates: one maker's agreement on one order.
    "omandate.read_own": frozenset({R.MAKER}),
    "omandate.sign": frozenset({R.MAKER}),
    "omandate.issue": frozenset({R.COORDINATOR}),
    "omandate.read_staff": frozenset({R.COORDINATOR, R.ADMIN}),
    "omandate.read_buyer": frozenset({R.BUYER}),
    "order.read_buyer": frozenset({R.BUYER}),
    "order.accept": frozenset({R.BUYER}),
    "order.revise": frozenset({R.BUYER}),
    "order.quote": frozenset({R.COORDINATOR, R.SYSTEM}),
    "order.read_board": frozenset({R.COORDINATOR, R.ADMIN}),
    "order.start_production": frozenset({R.COORDINATOR}),
    "order.replan": frozenset({R.COORDINATOR}),
    "order.start_qc": frozenset({R.COORDINATOR}),
    "order.qc_result": frozenset({R.COORDINATOR}),
    "order.propose_adjustment": frozenset({R.COORDINATOR}),
    "order.settle": frozenset({R.COORDINATOR}),
    "maker.approve_line": frozenset({R.MAKER}),
    "maker.checkin": frozenset({R.MAKER, R.SYSTEM}),
    "maker.withdraw": frozenset({R.MAKER}),
    "maker.decide_adjustment": frozenset({R.MAKER}),
    "maker.read_own": frozenset({R.MAKER}),
    "jobs.run": frozenset({R.SYSTEM, R.COORDINATOR, R.ADMIN}),
    "audit.verify": frozenset({R.ADMIN, R.COORDINATOR}),
    "metrics.read": frozenset({R.ADMIN, R.COORDINATOR}),
    "maker.read_profile": frozenset({R.COORDINATOR, R.ADMIN}),
    "privacy.manage": frozenset({R.ADMIN}),
    "admin.catalog": frozenset({R.ADMIN}),
    "advance.pay": frozenset({R.BUYER}),
    "advance.read": frozenset({R.BUYER, R.COORDINATOR, R.ADMIN}),
    "radio.read": frozenset({R.MAKER, R.COORDINATOR, R.ADMIN}),
    "signals.read": frozenset({R.MAKER, R.COORDINATOR, R.ADMIN}),
    "quality.submit": frozenset({R.MAKER, R.SYSTEM}),
    "quality.review": frozenset({R.COORDINATOR}),
    "passport.create": frozenset({R.COORDINATOR, R.ADMIN}),
    "deadletter.manage": frozenset({R.ADMIN}),
    "admin.users": frozenset({R.ADMIN}),
    "admin.flags": frozenset({R.ADMIN}),
    "voice.handle": frozenset({R.SYSTEM}),
    "agent.dialogue": frozenset({R.BUYER, R.COORDINATOR}),
    "maker.earnings": frozenset({R.MAKER, R.COORDINATOR}),
    "maker.contact": frozenset({R.MAKER, R.COORDINATOR, R.ADMIN}),
    "dev.demo": frozenset({R.COORDINATOR, R.ADMIN}),  # dev/test deployments only (routes absent elsewhere)
}


@dataclass(frozen=True)
class Actor:
    role: Role
    actor_id: str
    cluster: str | None = None  # coordinators are scoped to one cluster (row-level access)

    @property
    def label(self) -> str:
        return f"{self.role.value}:{self.actor_id}"


class Forbidden(Exception):
    pass


def require(actor: Actor, permission: str) -> None:
    if actor.role not in PERMISSIONS[permission]:
        raise Forbidden(f"{actor.role.value} may not {permission}")


def require_self(actor: Actor, maker_id: str) -> None:
    """A maker acts only for herself. SYSTEM (IVR) acts on the caller's verified number."""
    if actor.role is Role.MAKER and actor.actor_id != maker_id:
        raise Forbidden("a maker may act only on her own records")


def actor_from_headers(role: str | None, actor_id: str | None) -> Actor:
    if not role or not actor_id:
        raise Forbidden("X-Role and X-Actor-Id headers are required")
    try:
        return Actor(Role(role), actor_id)
    except ValueError as exc:
        raise Forbidden(f"unknown role {role!r}") from exc
