"""Application services for SANGAMA, one module per bounded context.

``Sangama`` composes them into the single facade used by the HTTP API,
the IVR/WhatsApp workers and the agents. Modules share plumbing through
``ServiceBase`` (transactions, idempotency, events, projections, locks).
"""

import secrets

from adapters.sms import MockSms
from services.advance import AdvanceMixin
from services.base import ServiceBase
from services.buyers import BuyersMixin
from services.catalog import CatalogMixin, FlagsMixin
from services.errors import Clock, Conflict, FakeClock, Invalid, NotFound, PreconditionFailed, ServiceError
from services.identity import IdentityMixin, OidcVerifier
from services.jobs import JobsMixin
from services.listings import ListingsMixin
from services.makers import MakersMixin
from services.mandates import MandatesMixin
from services.onboarding import OnboardingMixin
from services.order_mandates import OrderMandatesMixin
from services.orders import OrdersMixin
from services.portal import PortalMixin
from services.production import ProductionMixin
from services.radio import RadioMixin
from services.reporting import ReportingMixin
from services.reviews import ReviewsMixin
from services.seller import SellerMixin
from services.shop import ShopMixin


class Sangama(AdvanceMixin, RadioMixin, ReviewsMixin, OrderMandatesMixin, ListingsMixin, OnboardingMixin, SellerMixin, ShopMixin, BuyersMixin, PortalMixin, IdentityMixin, ReportingMixin, JobsMixin, ProductionMixin, OrdersMixin, MandatesMixin, MakersMixin,
              CatalogMixin, FlagsMixin, ServiceBase):
    """The modular monolith's application facade."""

    def __init__(self, sm, signing_key, payments, clock=None, *, sms=None, jwt_secret=None,
                 access_ttl_s: int = 900, refresh_ttl_s: int = 30 * 24 * 3600, **kw):
        super().__init__(sm, signing_key, payments, clock, **kw)
        self.configure_identity(sms or MockSms(), jwt_secret or secrets.token_bytes(32), access_ttl_s, refresh_ttl_s)


__all__ = ["Sangama", "OidcVerifier", "Clock", "FakeClock", "Conflict", "Invalid", "NotFound", "PreconditionFailed", "ServiceError"]
