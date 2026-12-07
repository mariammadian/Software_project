"""
Data management (Phase 3 requirement 3).

Repository is the interface the controllers depend on (Dependency
Inversion). InMemoryRepository keeps objects in dictionaries (used by
the tests). JsonRepository extends it and saves everything to a local
JSON file, so data is kept after the program closes.
Changing to SQLite later would only mean adding one more subclass.
"""
import json
import os
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Callable, Dict, List, Optional

from models.base import dt_to_str
from models.enforcement import Fine, FineSchedule, Violation
from models.parking import GateEntryLog, ParkingZone, VisitorPass
from models.payment import Payment
from models.permit import Permit, PermitApplication
from models.users import User
from models.vehicle import Vehicle

# collection name -> (class used to load it, name of its ID attribute)
COLLECTIONS: Dict[str, tuple] = {
    "users": (User, "user_id"),
    "vehicles": (Vehicle, "vehicle_id"),
    "applications": (PermitApplication, "application_id"),
    "permits": (Permit, "permit_id"),
    "payments": (Payment, "payment_id"),
    "zones": (ParkingZone, "zone_id"),
    "visitor_passes": (VisitorPass, "pass_id"),
    "gate_logs": (GateEntryLog, "log_id"),
    "violations": (Violation, "violation_id"),
    "fines": (Fine, "fine_id"),
}

ID_PREFIXES = {
    "users": "U", "vehicles": "V", "applications": "APP", "permits": "PRM",
    "payments": "PAY", "zones": "Z", "visitor_passes": "VP", "gate_logs": "LOG",
    "violations": "VIO", "fines": "FN",
}


class Repository(ABC):
    @abstractmethod
    def add(self, collection: str, item) -> None: ...

    @abstractmethod
    def get(self, collection: str, item_id: str): ...

    @abstractmethod
    def all(self, collection: str) -> list: ...

    @abstractmethod
    def find(self, collection: str, condition: Callable) -> list: ...

    @abstractmethod
    def next_id(self, collection: str) -> str: ...

    @abstractmethod
    def fine_schedule(self) -> FineSchedule: ...

    @abstractmethod
    def audit(self, actor: str, action: str, details: str, when: datetime) -> None: ...

    @abstractmethod
    def audit_log(self) -> List[dict]: ...

    @abstractmethod
    def save(self) -> None: ...


class InMemoryRepository(Repository):
    def __init__(self, fine_schedule: Optional[FineSchedule] = None):
        self._data: Dict[str, Dict[str, object]] = {name: {} for name in COLLECTIONS}
        self._counters: Dict[str, int] = {name: 0 for name in COLLECTIONS}
        self._fine_schedule = fine_schedule or FineSchedule()
        self._audit: List[dict] = []

    def add(self, collection: str, item) -> None:
        id_attr = COLLECTIONS[collection][1]
        self._data[collection][getattr(item, id_attr)] = item

    def get(self, collection: str, item_id: str):
        return self._data[collection].get(item_id)

    def all(self, collection: str) -> list:
        return list(self._data[collection].values())

    def find(self, collection: str, condition: Callable) -> list:
        return [item for item in self._data[collection].values() if condition(item)]

    def next_id(self, collection: str) -> str:
        self._counters[collection] += 1
        return f"{ID_PREFIXES[collection]}{self._counters[collection]:03d}"

    def fine_schedule(self) -> FineSchedule:
        return self._fine_schedule

    def audit(self, actor: str, action: str, details: str, when: datetime) -> None:
        """NFR2 (vi) and NFR5: record who changed what, and when."""
        self._audit.append({"when": dt_to_str(when), "actor": actor, "action": action,
                            "details": details})

    def audit_log(self) -> List[dict]:
        return list(self._audit)

    def save(self) -> None:
        """Nothing to save: everything is already in memory."""


class JsonRepository(InMemoryRepository):
    def __init__(self, file_path: str):
        super().__init__()
        self._file_path = file_path
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self._file_path):
            return
        with open(self._file_path, encoding="utf-8") as f:
            raw = json.load(f)
        for name, (cls, _) in COLLECTIONS.items():
            for item in raw.get(name, []):
                self.add(name, cls.from_dict(item))
        self._counters.update(raw.get("counters", {}))
        if raw.get("fine_schedule"):
            self._fine_schedule = FineSchedule(raw["fine_schedule"])
        self._audit = raw.get("audit", [])

    def save(self) -> None:
        folder = os.path.dirname(self._file_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        raw = {name: [item.to_dict() for item in self.all(name)] for name in COLLECTIONS}
        raw["counters"] = self._counters
        raw["fine_schedule"] = self._fine_schedule.to_dict()
        raw["audit"] = self._audit
        with open(self._file_path, "w", encoding="utf-8") as f:
            json.dump(raw, f, indent=2, ensure_ascii=False)
