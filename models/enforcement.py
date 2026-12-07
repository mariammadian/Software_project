"""
Violation, Fine and FineSchedule (FR9, FR11).
FineSchedule is new in the refined design (fix 6): FR9 says the fine
comes from a schedule the university writes, so it gets its own class.
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import config
from models.base import dt_to_str, str_to_dt
from models.enums import FineStatus


class FineSchedule:
    def __init__(self, amounts: Optional[Dict[str, float]] = None):
        self._amounts = dict(amounts or config.DEFAULT_FINE_SCHEDULE_EGP)

    def violation_types(self) -> List[str]:
        return list(self._amounts.keys())

    def amount_for(self, violation_type: str) -> float:
        if violation_type not in self._amounts:
            raise ValueError(f"'{violation_type}' is not in the fine schedule.")
        return self._amounts[violation_type]

    def to_dict(self) -> dict:
        return dict(self._amounts)


class Violation:
    def __init__(self, violation_id: str, plate_number: str, violation_type: str,
                 violation_time: datetime, recorded_by: str, vehicle_id: Optional[str] = None):
        self._violation_id = violation_id
        self._plate_number = plate_number
        self._violation_type = violation_type
        self._violation_time = violation_time
        self._recorded_by = recorded_by
        self._vehicle_id = vehicle_id

    @property
    def violation_id(self) -> str:
        return self._violation_id

    @property
    def plate_number(self) -> str:
        return self._plate_number

    @property
    def violation_type(self) -> str:
        return self._violation_type

    @property
    def violation_time(self) -> datetime:
        return self._violation_time

    @property
    def vehicle_id(self) -> Optional[str]:
        return self._vehicle_id

    def create_fine(self, fine_id: str, schedule: FineSchedule, recorded_at: datetime,
                    payer_id: Optional[str]) -> "Fine":
        """FR9: amount from the schedule, due 14 days after it is recorded, UNPAID."""
        amount = schedule.amount_for(self._violation_type)
        due = recorded_at + timedelta(days=config.FINE_DUE_DAYS)
        return Fine(fine_id, self._violation_id, payer_id, amount, due)

    def to_dict(self) -> dict:
        return {"violation_id": self._violation_id, "plate_number": self._plate_number,
                "violation_type": self._violation_type,
                "violation_time": dt_to_str(self._violation_time),
                "recorded_by": self._recorded_by, "vehicle_id": self._vehicle_id}

    @staticmethod
    def from_dict(d: dict) -> "Violation":
        return Violation(d["violation_id"], d["plate_number"], d["violation_type"],
                         str_to_dt(d["violation_time"]), d["recorded_by"], d.get("vehicle_id"))


class Fine:
    def __init__(self, fine_id: str, violation_id: str, payer_id: Optional[str], amount: float,
                 due_date: datetime, status: FineStatus = FineStatus.UNPAID):
        self._fine_id = fine_id
        self._violation_id = violation_id
        self._payer_id = payer_id
        self._amount = amount
        self._due_date = due_date
        self._status = status

    @property
    def fine_id(self) -> str:
        return self._fine_id

    @property
    def violation_id(self) -> str:
        return self._violation_id

    @property
    def payer_id(self) -> Optional[str]:
        return self._payer_id

    @property
    def amount(self) -> float:
        return self._amount

    @property
    def due_date(self) -> datetime:
        return self._due_date

    @property
    def status(self) -> FineStatus:
        return self._status

    def is_paid(self) -> bool:
        return self._status == FineStatus.PAID

    def is_overdue(self, now: datetime) -> bool:
        return not self.is_paid() and now > self._due_date

    def mark_paid(self) -> None:
        if self.is_paid():
            raise ValueError("This fine is already paid.")
        self._status = FineStatus.PAID

    def __str__(self) -> str:
        return (f"[{self._fine_id}] {self._amount:.2f} EGP - {self._status.value} - "
                f"due {self._due_date:%d %b %Y}")

    def to_dict(self) -> dict:
        return {"fine_id": self._fine_id, "violation_id": self._violation_id,
                "payer_id": self._payer_id, "amount": self._amount,
                "due_date": dt_to_str(self._due_date), "status": self._status.value}

    @staticmethod
    def from_dict(d: dict) -> "Fine":
        return Fine(d["fine_id"], d["violation_id"], d.get("payer_id"), d["amount"],
                    str_to_dt(d["due_date"]), FineStatus(d["status"]))
