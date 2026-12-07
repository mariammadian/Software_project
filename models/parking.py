"""
ParkingZone (FR6), VisitorPass (FR7) and GateEntryLog (FR8).
"""
from datetime import datetime
from typing import Optional

from models.base import dt_to_str, end_of_day, str_to_dt
from models.enums import AccessDecision, DenyReason, PassStatus


class ParkingZone:
    def __init__(self, zone_id: str, zone_name: str, total_capacity: int,
                 free_spaces: Optional[int] = None):
        if total_capacity <= 0:
            raise ValueError("A zone needs a capacity of at least 1.")
        self._zone_id = zone_id
        self._zone_name = zone_name
        self._total_capacity = total_capacity
        self._free_spaces = total_capacity if free_spaces is None else free_spaces

    @property
    def zone_id(self) -> str:
        return self._zone_id

    @property
    def zone_name(self) -> str:
        return self._zone_name

    @property
    def total_capacity(self) -> int:
        return self._total_capacity

    @property
    def free_spaces(self) -> int:
        return self._free_spaces

    def update_free_spaces(self, change: int) -> None:
        """-1 when a car enters, +1 when it leaves. Never below 0 or above capacity."""
        self._free_spaces = max(0, min(self._total_capacity, self._free_spaces + change))

    def __str__(self) -> str:
        return f"[{self._zone_id}] {self._zone_name}: {self._free_spaces} free of {self._total_capacity}"

    def to_dict(self) -> dict:
        return {"zone_id": self._zone_id, "zone_name": self._zone_name,
                "total_capacity": self._total_capacity, "free_spaces": self._free_spaces}

    @staticmethod
    def from_dict(d: dict) -> "ParkingZone":
        return ParkingZone(d["zone_id"], d["zone_name"], d["total_capacity"], d["free_spaces"])


class VisitorPass:
    def __init__(self, pass_id: str, visitor_name: str, plate_number: str, zone_id: str,
                 issued_by: str, issued_at: datetime, expires_at: Optional[datetime] = None,
                 status: PassStatus = PassStatus.ACTIVE):
        self._pass_id = pass_id
        self._visitor_name = visitor_name
        self._plate_number = plate_number
        self._zone_id = zone_id
        self._issued_by = issued_by
        self._issued_at = issued_at
        # FR7: valid until 11:59 PM the same day
        self._expires_at = expires_at or end_of_day(issued_at)
        self._status = status

    @property
    def pass_id(self) -> str:
        return self._pass_id

    @property
    def visitor_name(self) -> str:
        return self._visitor_name

    @property
    def plate_number(self) -> str:
        return self._plate_number

    @property
    def zone_id(self) -> str:
        return self._zone_id

    @property
    def issued_at(self) -> datetime:
        return self._issued_at

    @property
    def expires_at(self) -> datetime:
        return self._expires_at

    @property
    def status(self) -> PassStatus:
        return self._status

    def is_valid(self, now: datetime) -> bool:
        return self._status == PassStatus.ACTIVE and now < self._expires_at

    def expire_pass(self) -> None:
        self._status = PassStatus.EXPIRED

    def __str__(self) -> str:
        return (f"[{self._pass_id}] {self._visitor_name} - {self._plate_number} - zone {self._zone_id}"
                f" - {self._status.value} until {self._expires_at:%d %b %Y %I:%M %p}")

    def to_dict(self) -> dict:
        return {"pass_id": self._pass_id, "visitor_name": self._visitor_name,
                "plate_number": self._plate_number, "zone_id": self._zone_id,
                "issued_by": self._issued_by, "issued_at": dt_to_str(self._issued_at),
                "expires_at": dt_to_str(self._expires_at), "status": self._status.value}

    @staticmethod
    def from_dict(d: dict) -> "VisitorPass":
        return VisitorPass(d["pass_id"], d["visitor_name"], d["plate_number"], d["zone_id"],
                           d["issued_by"], str_to_dt(d["issued_at"]), str_to_dt(d["expires_at"]),
                           PassStatus(d["status"]))


class GateEntryLog:
    """FR8: every gate attempt is logged with date, time, plate, user or visitor, and decision."""

    def __init__(self, log_id: str, plate_number: str, driver_id: str, passenger_count: int,
                 zone_id: str, decision: AccessDecision, timestamp: datetime,
                 deny_reason: Optional[DenyReason] = None, person: str = ""):
        self._log_id = log_id
        self._plate_number = plate_number
        self._driver_id = driver_id
        self._passenger_count = passenger_count
        self._zone_id = zone_id
        self._decision = decision
        self._timestamp = timestamp
        self._deny_reason = deny_reason
        self._person = person  # the user's name or the visitor's name

    @property
    def log_id(self) -> str:
        return self._log_id

    @property
    def decision(self) -> AccessDecision:
        return self._decision

    @property
    def deny_reason(self) -> Optional[DenyReason]:
        return self._deny_reason

    @property
    def plate_number(self) -> str:
        return self._plate_number

    @property
    def timestamp(self) -> datetime:
        return self._timestamp

    @property
    def person(self) -> str:
        return self._person

    def __str__(self) -> str:
        reason = f" ({self._deny_reason.value})" if self._deny_reason else ""
        who = self._person or "unknown"
        return (f"[{self._log_id}] {self._timestamp:%d %b %Y %I:%M:%S %p} - {self._plate_number} - "
                f"{who} - zone {self._zone_id} - {self._decision.value}{reason}")

    def to_dict(self) -> dict:
        return {"log_id": self._log_id, "plate_number": self._plate_number,
                "driver_id": self._driver_id, "passenger_count": self._passenger_count,
                "zone_id": self._zone_id, "decision": self._decision.value,
                "timestamp": dt_to_str(self._timestamp),
                "deny_reason": self._deny_reason.value if self._deny_reason else None,
                "person": self._person}

    @staticmethod
    def from_dict(d: dict) -> "GateEntryLog":
        reason = DenyReason(d["deny_reason"]) if d.get("deny_reason") else None
        return GateEntryLog(d["log_id"], d["plate_number"], d["driver_id"], d["passenger_count"],
                            d["zone_id"], AccessDecision(d["decision"]), str_to_dt(d["timestamp"]),
                            reason, d.get("person", ""))
