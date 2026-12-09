"""Service errors (mapped to RFC 9457 problem+json by the API) and the clock port."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


class ServiceError(Exception):
    status = 400
    code = "bad_request"


class NotFound(ServiceError):
    status = 404
    code = "not_found"


class Conflict(ServiceError):
    status = 409
    code = "conflict"


class Invalid(ServiceError):
    status = 422
    code = "invalid"


class Unavailable(ServiceError):
    """A provider we depend on (SMS, payments) failed; the caller may retry later."""

    status = 503
    code = "unavailable"


class PreconditionFailed(ServiceError):
    status = 412
    code = "precondition_failed"


class Clock:
    def now(self) -> datetime:
        return datetime.now(timezone.utc)


@dataclass
class FakeClock(Clock):
    current: datetime

    def now(self) -> datetime:
        return self.current

    def advance(self, **kw) -> None:
        self.current = self.current + timedelta(**kw)
