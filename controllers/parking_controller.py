"""
ParkingController: FR6 (free spaces), FR7 (visitor pass) and FR8 (gate entry).

The ALLOW/DENY rules live in gate_entry() (fix 7 in the refined design):
one place decides, so the gate view and the tests get the same answer.
"""
from typing import List, Optional, Tuple

import config
from controllers.base_controller import BaseController, ParkingError
from models.enums import AccessDecision, DenyReason, PassStatus
from models.parking import GateEntryLog, ParkingZone, VisitorPass
from models.users import SecurityOfficer, SystemAdmin, User
from models.vehicle import normalize_plate


class ParkingController(BaseController):

    # ---------- zones (set up by the System Admin) ----------
    def configure_zone(self, admin: User, zone_name: str, total_capacity: int,
                       zone_id: Optional[str] = None) -> ParkingZone:
        self._require_role(admin, SystemAdmin)
        if not zone_name.strip():
            raise ParkingError("Zone name is required.")
        if total_capacity <= 0:
            raise ParkingError("Capacity must be at least 1.")
        existing = self._repo.get("zones", zone_id) if zone_id else None
        if existing:
            used = existing.total_capacity - existing.free_spaces
            zone = ParkingZone(existing.zone_id, zone_name.strip(), total_capacity,
                               max(0, total_capacity - used))
        else:
            zone = ParkingZone(self._repo.next_id("zones"), zone_name.strip(), total_capacity)
        self._repo.add("zones", zone)
        self._save(admin, "CONFIGURE_ZONE", str(zone))
        return zone

    # ---------- FR6: free spaces ----------
    def zones(self) -> List[ParkingZone]:
        return self._repo.all("zones")

    def get_zone(self, zone_id: str) -> ParkingZone:
        zone = self._repo.get("zones", zone_id)
        if zone is None:
            raise ParkingError(f"Zone {zone_id} doesn't exist.")
        return zone

    def vehicle_left(self, zone_id: str) -> ParkingZone:
        """The gate hardware reports a car leaving: one more free space, right away."""
        zone = self.get_zone(zone_id)
        zone.update_free_spaces(+1)
        self._repo.save()
        return zone

    # ---------- FR7: visitor pass ----------
    def issue_visitor_pass(self, officer: User, visitor_name: str, plate_number: str,
                           zone_id: str) -> VisitorPass:
        self._require_role(officer, SecurityOfficer)
        if not visitor_name.strip() or not plate_number.strip() or not zone_id.strip():
            raise ParkingError("Visitor name, plate number and zone are all required.")
        self.get_zone(zone_id)
        now = self._now()
        plate = normalize_plate(plate_number)
        if any(p.is_valid(now) for p in self._passes_for(plate)):
            raise ParkingError("This plate already has a valid visitor pass today.")
        visitor_pass = VisitorPass(self._repo.next_id("visitor_passes"), visitor_name.strip(),
                                   plate, zone_id, officer.user_id, now)
        self._repo.add("visitor_passes", visitor_pass)
        self._save(officer, "ISSUE_VISITOR_PASS", str(visitor_pass))
        return visitor_pass

    def _passes_for(self, plate_key: str) -> List[VisitorPass]:
        return self._repo.find("visitor_passes", lambda p: p.plate_number == plate_key)

    def expire_visitor_passes(self) -> int:
        now = self._now()
        count = 0
        for p in self._repo.all("visitor_passes"):
            if p.status == PassStatus.ACTIVE and not p.is_valid(now):
                p.expire_pass()
                count += 1
        self._repo.save()
        return count

    def visitor_passes(self) -> List[VisitorPass]:
        return self._repo.all("visitor_passes")

    # ---------- FR8: gate entry validation ----------
    def gate_entry(self, plate_number: str, car_picture: str, driver_id: str,
                   people_count: int, zone_id: str) -> Tuple[AccessDecision, Optional[DenyReason], GateEntryLog]:
        """
        Called with what the gate hardware sends. Replies ALLOW only if:
          (a) the plate is registered under the driver's ID, only the driver
              is in the car, and the permit is ACTIVE, or
          (b) the plate has a visitor pass that hasn't expired.
        Every attempt is logged.
        """
        zone = self.get_zone(zone_id)
        now = self._now()
        plate = normalize_plate(plate_number)
        decision, reason, person = self._decide(plate, driver_id.strip(), people_count, now)

        if decision == AccessDecision.ALLOW:
            zone.update_free_spaces(-1)  # FR6: the count changes as the car goes in

        log = GateEntryLog(self._repo.next_id("gate_logs"), plate, driver_id.strip(), people_count,
                           zone_id, decision, now, reason, person)
        self._repo.add("gate_logs", log)
        self._repo.save()
        return decision, reason, log

    def _decide(self, plate: str, driver_id: str, people: int, now):
        passes = self._passes_for(plate)
        valid_pass = next((p for p in passes if p.is_valid(now)), None)
        if valid_pass:
            return AccessDecision.ALLOW, None, f"Visitor: {valid_pass.visitor_name}"

        vehicles = self._repo.find("vehicles", lambda v: v.plate_key == plate)
        if not vehicles:
            if passes:
                return AccessDecision.DENY, DenyReason.VISITOR_PASS_EXPIRED, f"Visitor: {passes[-1].visitor_name}"
            return AccessDecision.DENY, DenyReason.NO_VALID_PERMIT_OR_PASS, ""

        vehicle = vehicles[0]
        owner = self._repo.get("users", vehicle.owner_id)
        if owner.university_id != driver_id:
            return AccessDecision.DENY, DenyReason.DRIVER_MISMATCH, owner.name
        if people > config.MAX_PEOPLE_IN_CAR:
            return AccessDecision.DENY, DenyReason.EXTRA_PASSENGERS, owner.name

        permits = self._repo.find("permits", lambda p: p.vehicle_id == vehicle.vehicle_id)
        if any(p.is_valid(now) for p in permits):
            return AccessDecision.ALLOW, None, owner.name
        if permits:
            return AccessDecision.DENY, DenyReason.PERMIT_EXPIRED, owner.name
        return AccessDecision.DENY, DenyReason.NO_VALID_PERMIT_OR_PASS, owner.name

    def gate_logs(self) -> List[GateEntryLog]:
        return self._repo.all("gate_logs")
