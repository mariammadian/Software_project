"""
Payment (FR10, FR11). One class covers both permit fees and fines,
told apart by its category. Card details are never stored here:
the external gateway handles them (Section 5.2, PCI DSS).
"""
from datetime import datetime
from typing import Optional

from models.base import dt_to_str, str_to_dt
from models.enums import PaymentCategory, PaymentStatus


class Payment:
    def __init__(self, payment_id: str, payer_id: str, category: PaymentCategory,
                 reference_id: str, amount: float,
                 status: PaymentStatus = PaymentStatus.PENDING,
                 gateway_ref: str = "", paid_at: Optional[datetime] = None):
        if amount <= 0:
            raise ValueError("A payment amount must be more than 0 EGP.")
        self._payment_id = payment_id
        self._payer_id = payer_id
        self._category = category
        self._reference_id = reference_id  # application ID or fine ID
        self._amount = amount
        self._status = status
        self._gateway_ref = gateway_ref
        self._paid_at = paid_at

    @property
    def payment_id(self) -> str:
        return self._payment_id

    @property
    def payer_id(self) -> str:
        return self._payer_id

    @property
    def category(self) -> PaymentCategory:
        return self._category

    @property
    def reference_id(self) -> str:
        return self._reference_id

    @property
    def amount(self) -> float:
        return self._amount

    @property
    def status(self) -> PaymentStatus:
        return self._status

    @property
    def paid_at(self) -> Optional[datetime]:
        return self._paid_at

    def complete(self, gateway_ref: str, paid_at: datetime) -> None:
        self._status = PaymentStatus.COMPLETED
        self._gateway_ref = gateway_ref
        self._paid_at = paid_at

    def fail(self) -> None:
        self._status = PaymentStatus.FAILED

    def receipt_text(self) -> str:
        return (f"Receipt {self._payment_id}: {self._amount:.2f} EGP for "
                f"{self._category.value} {self._reference_id}, paid "
                f"{self._paid_at:%d %b %Y %I:%M %p} (gateway ref {self._gateway_ref})")

    def to_dict(self) -> dict:
        return {
            "payment_id": self._payment_id, "payer_id": self._payer_id,
            "category": self._category.value, "reference_id": self._reference_id,
            "amount": self._amount, "status": self._status.value,
            "gateway_ref": self._gateway_ref, "paid_at": dt_to_str(self._paid_at),
        }

    @staticmethod
    def from_dict(d: dict) -> "Payment":
        return Payment(d["payment_id"], d["payer_id"], PaymentCategory(d["category"]),
                       d["reference_id"], d["amount"], PaymentStatus(d["status"]),
                       d.get("gateway_ref", ""), str_to_dt(d.get("paid_at")))
