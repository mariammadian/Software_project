"""
PermitApplication and Permit (FR2, FR3, FR5, FR10).

The state changes follow state diagram 14.1:
PENDING -> APPROVED (AWAITING PAYMENT) -> payment -> Permit ACTIVE -> EXPIRED
PENDING -> REJECTED
"""
from datetime import datetime, timedelta
from typing import List, Optional

import config
from models.base import dt_to_str, end_of_day, str_to_dt
from models.enums import ApplicationStatus, PermitStatus, PermitType


class PermitApplication:
    def __init__(self, application_id: str, applicant_id: str, vehicle_id: str,
                 permit_type: PermitType, submitted_at: datetime,
                 status: ApplicationStatus = ApplicationStatus.PENDING,
                 rejection_reason: str = "", decided_at: Optional[datetime] = None):
        self._application_id = application_id
        self._applicant_id = applicant_id
        self._vehicle_id = vehicle_id
        self._permit_type = permit_type
        self._submitted_at = submitted_at
        self._status = status
        self._rejection_reason = rejection_reason
        self._decided_at = decided_at

    @property
    def application_id(self) -> str:
        return self._application_id

    @property
    def applicant_id(self) -> str:
        return self._applicant_id

    @property
    def vehicle_id(self) -> str:
        return self._vehicle_id

    @property
    def permit_type(self) -> PermitType:
        return self._permit_type

    @property
    def status(self) -> ApplicationStatus:
        return self._status

    @property
    def rejection_reason(self) -> str:
        return self._rejection_reason

    @property
    def submitted_at(self) -> datetime:
        return self._submitted_at

    def is_pending(self) -> bool:
        return self._status == ApplicationStatus.PENDING

    def approve(self, now: datetime) -> None:
        if not self.is_pending():
            raise ValueError("Only PENDING applications can be approved.")
        self._status = ApplicationStatus.APPROVED_AWAITING_PAYMENT
        self._decided_at = now

    def reject(self, reason: str, now: datetime) -> None:
        if not self.is_pending():
            raise ValueError("Only PENDING applications can be rejected.")
        if not reason.strip():
            raise ValueError("A rejection must have a reason.")
        self._status = ApplicationStatus.REJECTED
        self._rejection_reason = reason.strip()
        self._decided_at = now

    def mark_paid(self) -> None:
        if self._status != ApplicationStatus.APPROVED_AWAITING_PAYMENT:
            raise ValueError("Only an approved application can be paid.")
        self._status = ApplicationStatus.PAID

    def __str__(self) -> str:
        text = (f"[{self._application_id}] vehicle {self._vehicle_id} - {self._permit_type.value}"
                f" - {self._status.value}")
        if self._rejection_reason:
            text += f" (reason: {self._rejection_reason})"
        return text

    def to_dict(self) -> dict:
        return {
            "application_id": self._application_id, "applicant_id": self._applicant_id,
            "vehicle_id": self._vehicle_id, "permit_type": self._permit_type.value,
            "submitted_at": dt_to_str(self._submitted_at), "status": self._status.value,
            "rejection_reason": self._rejection_reason, "decided_at": dt_to_str(self._decided_at),
        }

    @staticmethod
    def from_dict(d: dict) -> "PermitApplication":
        return PermitApplication(d["application_id"], d["applicant_id"], d["vehicle_id"],
                                 PermitType(d["permit_type"]), str_to_dt(d["submitted_at"]),
                                 ApplicationStatus(d["status"]), d.get("rejection_reason", ""),
                                 str_to_dt(d.get("decided_at")))


class Permit:
    def __init__(self, permit_id: str, application_id: str, holder_id: str, vehicle_id: str,
                 permit_type: PermitType, issued_at: datetime, expires_at: datetime,
                 status: PermitStatus = PermitStatus.ACTIVE,
                 reminders_sent: Optional[List[str]] = None):
        self._permit_id = permit_id
        self._application_id = application_id
        self._holder_id = holder_id
        self._vehicle_id = vehicle_id
        self._permit_type = permit_type
        self._issued_at = issued_at
        self._expires_at = expires_at
        self._status = status
        self._reminders_sent = reminders_sent or []

    @classmethod
    def issue(cls, permit_id: str, application: PermitApplication, payment_date: datetime) -> "Permit":
        """FR10: ACTIVE from the payment, expires 150 days after the payment date at 11:59 PM."""
        expires_at = end_of_day(payment_date + timedelta(days=config.PERMIT_VALIDITY_DAYS))
        return cls(permit_id, application.application_id, application.applicant_id,
                   application.vehicle_id, application.permit_type, payment_date, expires_at)

    @property
    def permit_id(self) -> str:
        return self._permit_id

    @property
    def holder_id(self) -> str:
        return self._holder_id

    @property
    def vehicle_id(self) -> str:
        return self._vehicle_id

    @property
    def status(self) -> PermitStatus:
        return self._status

    @property
    def issued_at(self) -> datetime:
        return self._issued_at

    @property
    def expires_at(self) -> datetime:
        return self._expires_at

    def is_valid(self, now: datetime) -> bool:
        return self._status == PermitStatus.ACTIVE and now < self._expires_at

    def expire(self) -> None:
        self._status = PermitStatus.EXPIRED

    def days_left(self, now: datetime) -> int:
        return (self._expires_at.date() - now.date()).days

    def reminder_already_sent(self, tag: str) -> bool:
        return tag in self._reminders_sent

    def mark_reminder_sent(self, tag: str) -> None:
        self._reminders_sent.append(tag)

    def __str__(self) -> str:
        return (f"[{self._permit_id}] vehicle {self._vehicle_id} - {self._permit_type.value} - "
                f"{self._status.value} - expires {self._expires_at:%d %b %Y %I:%M %p}")

    def to_dict(self) -> dict:
        return {
            "permit_id": self._permit_id, "application_id": self._application_id,
            "holder_id": self._holder_id, "vehicle_id": self._vehicle_id,
            "permit_type": self._permit_type.value, "issued_at": dt_to_str(self._issued_at),
            "expires_at": dt_to_str(self._expires_at), "status": self._status.value,
            "reminders_sent": list(self._reminders_sent),
        }

    @staticmethod
    def from_dict(d: dict) -> "Permit":
        return Permit(d["permit_id"], d["application_id"], d["holder_id"], d["vehicle_id"],
                      PermitType(d["permit_type"]), str_to_dt(d["issued_at"]),
                      str_to_dt(d["expires_at"]), PermitStatus(d["status"]),
                      d.get("reminders_sent", []))
