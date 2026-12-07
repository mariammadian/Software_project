"""
Every status in the system is an enum instead of a free String
(refined class diagram, fix 3). This stops typos like "Pendng"
and matches the states in the Phase 2 state diagrams (Section 14).
"""
from enum import Enum


class Role(Enum):
    STUDENT = "STUDENT"
    FACULTY = "FACULTY"
    PARKING_ADMIN = "PARKING_ADMIN"
    SECURITY_OFFICER = "SECURITY_OFFICER"
    SYSTEM_ADMIN = "SYSTEM_ADMIN"


class PermitType(Enum):
    STUDENT = "STUDENT"
    FACULTY = "FACULTY"


class ApplicationStatus(Enum):
    PENDING = "PENDING"
    APPROVED_AWAITING_PAYMENT = "APPROVED (AWAITING PAYMENT)"
    REJECTED = "REJECTED"
    PAID = "PAID"  # payment done, permit issued


class PermitStatus(Enum):
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"


class PassStatus(Enum):
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"


class FineStatus(Enum):
    UNPAID = "UNPAID"
    PAID = "PAID"


class PaymentStatus(Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class PaymentCategory(Enum):
    PERMIT_FEE = "PERMIT_FEE"
    FINE = "FINE"


class AccessDecision(Enum):
    ALLOW = "ALLOW"
    DENY = "DENY"


class DenyReason(Enum):
    """The only DENY reasons allowed by FR8 and the Section 4 glossary."""
    NO_VALID_PERMIT_OR_PASS = "NO VALID PERMIT OR PASS"
    PERMIT_EXPIRED = "PERMIT EXPIRED"
    VISITOR_PASS_EXPIRED = "VISITOR PASS EXPIRED"
    DRIVER_MISMATCH = "DRIVER MISMATCH"
    EXTRA_PASSENGERS = "EXTRA PASSENGERS"
