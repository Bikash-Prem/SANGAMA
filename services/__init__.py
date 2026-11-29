"""Application services for SANGAMA, one module per bounded context.

``Sangama`` composes them into the single facade used by the HTTP API,
the IVR/WhatsApp workers and the agents. Modules share plumbing through
``ServiceBase`` (transactions, idempotency, events, projections, locks).
"""

from services.base import ServiceBase
from services.catalog import CatalogMixin
from services.errors import Clock, Conflict, FakeClock, Invalid, NotFound, PreconditionFailed, ServiceError
from services.jobs import JobsMixin
from services.makers import MakersMixin
from services.mandates import MandatesMixin
from services.orders import OrdersMixin
from services.production import ProductionMixin
from services.reporting import ReportingMixin


class Sangama(ReportingMixin, JobsMixin, ProductionMixin, OrdersMixin, MandatesMixin, MakersMixin, CatalogMixin,
              ServiceBase):
    """The modular monolith's application facade."""


__all__ = ["Sangama", "Clock", "FakeClock", "Conflict", "Invalid", "NotFound", "PreconditionFailed", "ServiceError"]
