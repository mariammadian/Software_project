"""
EnforcementController: FR9 (record violation, calculate fine, SMS) and FR11 (pay a fine).
"""
from datetime import datetime
from typing import List, Optional, Tuple

from controllers.base_controller import BaseController, ParkingError
from models.enforcement import Fine, Violation
from models.enums import PaymentCategory
from models.payment import Payment
from models.users import CampusMember, SecurityOfficer, User
from models.vehicle import normalize_plate
from repository.repository import Repository
from services.clock import Clock
from services.notifier import Notifier
from services.payment_gateway import PaymentGateway


class EnforcementController(BaseController):
    def __init__(self, repo: Repository, clock: Clock, notifier: Notifier, gateway: PaymentGateway):
        super().__init__(repo, clock, notifier)
        self._gateway = gateway

    def violation_types(self) -> List[str]:
        return self._repo.fine_schedule().violation_types()

    # ---------- FR9 ----------
    def record_violation(self, officer: User, plate_number: str, violation_type: str,
                         violation_time: Optional[datetime] = None) -> Tuple[Violation, Fine]:
        self._require_role(officer, SecurityOfficer)
        if not plate_number.strip():
            raise ParkingError("Plate number is required.")
        if violation_type not in self.violation_types():
            raise ParkingError("Please pick a violation type from the fine schedule.")

        now = self._now()
        plate = normalize_plate(plate_number)
        found = self._repo.find("vehicles", lambda v: v.plate_key == plate)
        vehicle = found[0] if found else None
        owner = self._repo.get("users", vehicle.owner_id) if vehicle else None

        violation = Violation(self._repo.next_id("violations"), plate, violation_type,
                              violation_time or now, officer.user_id,
                              vehicle.vehicle_id if vehicle else None)
        fine = violation.create_fine(self._repo.next_id("fines"), self._repo.fine_schedule(), now,
                                     owner.user_id if owner else None)
        self._repo.add("violations", violation)
        self._repo.add("fines", fine)

        if owner:
            self._notifier.send_sms(
                owner.phone_number,
                f"Parking violation: {violation_type}. Fine {fine.amount:.2f} EGP, "
                f"due {fine.due_date:%d %b %Y}.", now)
        self._save(officer, "RECORD_VIOLATION", f"{violation.violation_id} -> {fine.fine_id}")
        return violation, fine

    # ---------- FR11 ----------
    def fines_of(self, member: User) -> List[Fine]:
        return self._repo.find("fines", lambda f: f.payer_id == member.user_id)

    def all_fines(self) -> List[Fine]:
        return self._repo.all("fines")

    def violation_for(self, fine: Fine) -> Violation:
        return self._repo.get("violations", fine.violation_id)

    def pay_fine(self, member: User, fine_id: str) -> Payment:
        self._require_role(member, CampusMember)
        fine = self._repo.get("fines", fine_id)
        if fine is None or fine.payer_id != member.user_id:
            raise ParkingError("Fine not found in your list.")
        if fine.is_paid():
            raise ParkingError("This fine is already PAID.")

        payment = Payment(self._repo.next_id("payments"), member.user_id, PaymentCategory.FINE,
                          fine.fine_id, fine.amount)
        result = self._gateway.charge(fine.amount, f"Fine {fine.fine_id}")
        self._repo.add("payments", payment)
        if not result.success:
            payment.fail()
            self._save(member, "FINE_PAYMENT_FAILED", payment.payment_id)
            raise ParkingError(f"Payment failed: {result.message} The fine is still UNPAID.")

        now = self._now()
        payment.complete(result.reference, now)
        fine.mark_paid()
        self._notifier.send_email(member.email, "Fine payment receipt", payment.receipt_text(), now)
        self._save(member, "FINE_PAYMENT", f"{payment.payment_id} for {fine.fine_id}")
        return payment
