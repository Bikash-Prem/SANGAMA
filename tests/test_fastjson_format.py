"""The fast JSON path keeps the same wire format as before (ISO times, plain enums, UTF-8)."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from uuid import UUID

from api.auth import Role
from api.fastjson import render


def test_values_are_encoded_as_clients_expect():
    body = render({"at": datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc), "on": date(2026, 12, 31),
                   "id": UUID(int=1), "role": Role.BUYER, "kn": "ಕನ್ನಡ", "rows": [(1, 2)]}, 200, None).body
    assert json.loads(body) == {"at": "2026-12-01T09:00:00+00:00", "on": "2026-12-31",
                                "id": "00000000-0000-0000-0000-000000000001", "role": "buyer",
                                "kn": "ಕನ್ನಡ", "rows": [[1, 2]]}
    assert "ಕನ್ನಡ".encode() in body and b" " not in body.split(b'"kn"')[0]
