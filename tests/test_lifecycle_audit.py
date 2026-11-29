import pytest
from sqlalchemy import text

from core.audit import GENESIS, event_hash, verify_chain
from core.lifecycle import TRANSITIONS, IllegalTransition, check_transition
from core.lifecycle import OrderState as S
from db import eventstore
from db.models import AppendOnlyViolation, EventRecord
from tests.helpers import ADMIN, T0, World


def test_allowed_transitions():
    for a, b in [(S.REQUESTED, S.SOURCING), (S.SOURCING, S.QUOTED), (S.QUOTED, S.APPROVED),
                 (S.APPROVED, S.IN_PRODUCTION), (S.IN_PRODUCTION, S.QUALITY_CHECK),
                 (S.QUALITY_CHECK, S.SETTLED), (S.IN_PRODUCTION, S.RE_PLANNING),
                 (S.RE_PLANNING, S.IN_PRODUCTION), (S.SOURCING, S.LAPSED)]:
        check_transition(a, b)


@pytest.mark.parametrize("a,b", [(S.REQUESTED, S.SETTLED), (S.SOURCING, S.APPROVED), (S.QUOTED, S.IN_PRODUCTION),
                                 (S.SETTLED, S.SOURCING), (S.LAPSED, S.QUOTED), (S.APPROVED, S.LAPSED),
                                 (S.RE_PLANNING, S.SETTLED)])
def test_illegal_transitions(a, b):
    with pytest.raises(IllegalTransition):
        check_transition(a, b)


def test_terminal_states_have_no_exits():
    assert TRANSITIONS[S.SETTLED] == frozenset() and TRANSITIONS[S.LAPSED] == frozenset()


def _world_with_events():
    w = World()
    w.makers(2)
    w.order(qty=50)
    return w


def test_chain_verifies():
    w = _world_with_events()
    r = w.svc.verify_audit(ADMIN)
    assert r["ok"] and r["checked"] > 5


def test_each_event_links_to_previous():
    w = _world_with_events()
    with w.svc.sm() as s:
        events = eventstore.all_events(s)
    assert events[0].prev_hash == GENESIS
    for prev, cur in zip(events, events[1:]):
        assert cur.prev_hash == prev.hash


def test_edit_detected():
    w = _world_with_events()
    with w.svc.sm() as s:
        # Bypass the ORM guard with raw SQL, as an attacker with DB access would.
        s.execute(text("UPDATE events SET data = '{\"qty\": 9999}' WHERE seq = 3"))
        s.commit()
    r = w.svc.verify_audit(ADMIN)
    assert not r["ok"] and r["first_bad_seq"] == 3


def test_delete_detected():
    w = _world_with_events()
    with w.svc.sm() as s:
        # FK from the outbox blocks a plain delete; an attacker with DB access can turn it off.
        s.execute(text("PRAGMA foreign_keys=OFF"))
        s.execute(text("DELETE FROM events WHERE seq = 2"))
        s.commit()
        s.execute(text("PRAGMA foreign_keys=ON"))
    r = w.svc.verify_audit(ADMIN)
    assert not r["ok"] and r["first_bad_seq"] == 3


def test_outbox_fk_blocks_plain_delete():
    w = _world_with_events()
    from sqlalchemy.exc import IntegrityError
    with w.svc.sm() as s, pytest.raises(IntegrityError):
        s.execute(text("DELETE FROM events WHERE seq = 2"))


def test_orm_refuses_update_and_delete():
    w = _world_with_events()
    with w.svc.sm() as s:
        e = s.get(EventRecord, 1)
        e.type = "FORGED"
        with pytest.raises(AppendOnlyViolation):
            s.flush()
        s.rollback()
        s.delete(s.get(EventRecord, 1))
        with pytest.raises(AppendOnlyViolation):
            s.flush()


def test_verify_chain_pure():
    class E:
        def __init__(self, seq, prev):
            self.seq, self.stream, self.type, self.data = seq, "s", "T", {"n": seq}
            self.actor, self.at, self.trace_id, self.prev_hash = "a", T0.isoformat(), "t", prev
            self.hash = event_hash(seq, "s", "T", self.data, "a", self.at, "t", prev)

    e1 = E(1, GENESIS)
    e2 = E(2, e1.hash)
    assert verify_chain([e1, e2]).ok
    assert not verify_chain([e2, e1]).ok
