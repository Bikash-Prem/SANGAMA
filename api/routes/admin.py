"""/v1/admin: catalog, users, flags, privacy requests, jobs, dead letters, audit, metrics."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select

from api import schemas as sc
from api.auth import Actor, Role, require
from api.deps import actor, idem, svc
from api.fastjson import FastJSONRoute
from db.models import DataRequest, DeadLetter
from services import FakeClock, Sangama

router = APIRouter(prefix="/v1/admin", tags=["admin"], route_class=FastJSONRoute)


@router.put("/crafts/{craft_id}")
def craft(craft_id: str, body: sc.Craft, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.upsert_craft(a, craft_id, body.name, body.medium, [list(x) for x in body.stages], body.attributes,
                          body.credential_types)


@router.put("/clusters/{cluster_id}", summary="Cluster settings, including the coordinator fee")
def cluster(cluster_id: str, body: sc.Cluster, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.upsert_cluster(a, cluster_id, body.name, body.craft_id, body.fee_bps, body.max_share_bps)


@router.put("/designs/{design_class}")
def design(design_class: str, body: sc.Design, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.upsert_design(a, design_class, body.craft_id, body.cluster_id, body.name, body.attributes)


@router.post("/credentials", status_code=201)
def credential(body: sc.Credential, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.add_credential(a, body.subject_type, body.subject_id, body.kind, body.registry_ref)


@router.post("/users", status_code=201)
def staff_user(body: sc.StaffUser, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.create_staff_user(a, body.role, body.login, body.cluster, body.org)


@router.post("/users/{user_id}/deactivate")
def deactivate(user_id: str, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.deactivate_user(a, user_id)


@router.get("/flags")
def flags(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    require(a, "admin.flags")
    return s.flags()


@router.put("/flags/{key}")
def set_flag(key: str, body: sc.Flag, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.set_flag(a, key, body.enabled, body.rollout_pct)


@router.post("/buyers/export", summary="DPDP right to information: everything held about one buyer")
def export_buyer(body: sc.BuyerLogin, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.export_buyer(a, body.login)


@router.post("/buyers/erase", summary="DPDP right to erasure for a buyer")
def erase_buyer(body: sc.BuyerLogin, a: Actor = Depends(actor), k: str = Depends(idem), s: Sangama = Depends(svc)):
    return s.erase_buyer(a, body.login, idem_key=k)


@router.get("/data-requests")
def data_requests(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    require(a, "privacy.manage")
    with s.tx() as session:
        return {"items": [{"request_id": r.request_id, "maker_id": r.maker_id, "kind": r.kind, "status": r.status,
                           "created_at": r.created_at.isoformat()}
                          for r in session.execute(select(DataRequest).order_by(DataRequest.created_at.desc())
                                                   .limit(200)).scalars()]}


@router.get("/dead-letters")
def dead_letters(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    require(a, "deadletter.manage")
    with s.tx() as session:
        return {"items": [{"id": d.id, "task": d.task, "error": d.error[:500], "attempts": d.attempts,
                           "at": d.at.isoformat(), "replayed": d.replayed}
                          for d in session.execute(select(DeadLetter).order_by(DeadLetter.id.desc()).limit(200)).scalars()]}


@router.post("/jobs/run-due")
def run_due(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.run_due_jobs(a)


@router.get("/audit/verify")
def audit(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.verify_audit(a)


@router.get("/metrics/pilot", summary="Pilot stop-criteria metrics from persisted analytics")
def pilot(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.pilot_metrics(a)


@router.get("/metrics/process")
def process_metrics(a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    return s.metrics_snapshot(a)


@router.post("/dev/clock/advance", include_in_schema=False)
def advance(body: sc.AdvanceClock, request: Request, a: Actor = Depends(actor), s: Sangama = Depends(svc)):
    if a.role is not Role.ADMIN or not isinstance(s.clock, FakeClock) or request.app.state.settings.is_hosted:
        raise HTTPException(404, "not available")
    s.clock.advance(days=body.days, hours=body.hours)
    return {"now": s.clock.now().isoformat()}
