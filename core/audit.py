"""Hash-chained audit log: pure functions.

Each event's hash covers its own content and the previous event's hash, so
editing, deleting or reordering any past event breaks every hash after it.
Storage lives in db/eventstore.py; this module only defines the chain.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

GENESIS = "0" * 64


def canonical(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")


def event_hash(
    seq: int, stream: str, type_: str, data: dict, actor: str, at: str, trace_id: str, prev_hash: str
) -> str:
    body = {
        "seq": seq, "stream": stream, "type": type_, "data": data,
        "actor": actor, "at": at, "trace_id": trace_id, "prev": prev_hash,
    }
    return hashlib.sha256(canonical(body)).hexdigest()


@dataclass(frozen=True)
class ChainCheck:
    ok: bool
    checked: int
    first_bad_seq: int | None = None
    reason: str = ""


def verify_chain(events: Iterable[Any]) -> ChainCheck:
    """``events`` in seq order, each with seq, stream, type, data, actor, at, trace_id, prev_hash, hash."""
    prev = GENESIS
    expected_seq = 1
    n = 0
    for e in events:
        n += 1
        if e.seq != expected_seq:
            return ChainCheck(False, n, e.seq, f"gap or reorder: expected seq {expected_seq}")
        if e.prev_hash != prev:
            return ChainCheck(False, n, e.seq, "prev_hash does not match previous event")
        recomputed = event_hash(e.seq, e.stream, e.type, e.data, e.actor, e.at, e.trace_id, e.prev_hash)
        if recomputed != e.hash:
            return ChainCheck(False, n, e.seq, "content does not match hash (edited)")
        prev = e.hash
        expected_seq += 1
    return ChainCheck(True, n)
