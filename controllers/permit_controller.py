"""
PermitController: FR2 (apply), FR3 (decide), FR4 (decision email),
FR5 (expiry and reminders) and FR10 (permit payment).
"""
from typing import List

import config
from controllers.base_controller import BaseController, ParkingError
from models.enums import ApplicationStatus, PaymentCategory, PermitStatus, PermitType
from models.payment import Payment
from models.permit import Permit, PermitApplication
from models.users import CampusMember, ParkingAdmin, SystemAdmin, User
from repository.repository import Repository
from services.clock import Clock
from services.notifier import Notifier
from services.payment_gateway import PaymentGateway

_OPEN_STATUSES = (ApplicationStatus.PENDING, ApplicationStatus.APPROVED_AWAITING_PAYMENT)


class PermitController(BaseController):
    def __init__(self, repo: Repository, clock: Clock, notifier: Notifier, gateway: PaymentGateway):
        super().__init__(repo, clock, notifier)
        self._gateway = gateway

    # ---------- FR2: apply ----------
    def apply(self, member: User, vehicle_id: str, permit_type: PermitType) -> PermitApplication:
        self._require_role(member, CampusMember)
        vehicle = self._repo.get("vehicles", vehicle_id)
        if vehicle is None or vehicle.owner_id != member.user_id:
            raise ParkingError("Please choose one of your registered vehicles.")
        if permit_type != member.get_permit_type():
            raise ParkingError(f"As a {member.get_role().value.lower()} you can only apply for a "
                               f"{member.get_permit_type().value} permit.")
        if self._repo.find("applications",
                           lambda a: a.vehicle_id == vehicle_id and a.status in _OPEN_STATUSES):
            raise ParkingError("This vehicle already has an open application.")
        if self.active_permit_for_vehicle(vehicle_id):
            raise ParkingError("This vehicle already has an ACTIVE permit.")

        app = PermitApplication(self._repo.next_id("applications"), member.user_id, vehicle_id,
                                permit_type, self._now())
        self._repo.add("applications", app)
        self._save(member, "APPLY_PERMIT", f"{app.application_id} for {vehicle_id}")
        return app

    def applications_of(self, member: User) -> List[PermitApplication]:
        return self._repo.find("applications", lambda a: a.applicant_id == member.user_id)

    def pending_applications(self) -> List[PermitApplication]:
        return self._repo.find("applications", lambda a: a.is_pending())

    # ---------- FR3 + FR4: decide and email ----------
    def _get_application(self, application_id: str) -> PermitApplication:
        app = self._repo.get("applications", application_id)
        if app is None:
            raise ParkingError("Application not found.")
        return app

    def approve(self, admin: User, application_id: str) -> PermitApplication:
        self._require_role(admin, ParkingAdmin)
        app = self._get_application(application_id)
        try:
            app.approve(self._now())
        except ValueError as e:
            raise ParkingError(str(e))
        applicant = self._repo.get("users", app.applicant_id)
        self._notifier.send_email(
            applicant.email, "Permit application approved",
            f"Your application {app.application_id} was approved. Please pay the "
            f"{self.fee_for(app):.2f} EGP fee to get your permit.", self._now())
        self._save(admin, "APPROVE_APPLICATION", app.application_id)
        return app

    def reject(self, admin: User, application_id: str, reason: str) -> PermitApplication:
        self._require_role(admin, ParkingAdmin)
        app = self._get_application(application_id)
        try:
            app.reject(reason, self._now())
        except ValueError as e:
            raise ParkingError(str(e))
        applicant = self._repo.get("users", app.applicant_id)
        self._notifier.send_email(
            applicant.email, "Permit application rejected",
            f"Your application {app.application_id} was rejected. Reason: {app.rejection_reason}",
            self._now())
        self._save(admin, "REJECT_APPLICATION", f"{app.application_id}: {app.rejection_reason}")
        return app

    # ---------- FR10: pay the permit fee ----------
    @staticmethod
    def fee_for(app: PermitApplication) -> float:
        return config.PERMIT_FEES_EGP[app.permit_type.value]

    def pay_permit_fee(self, member: User, application_id: str) -> Permit:
        self._require_role(member, CampusMember)
        app = self._get_application(application_id)
        if app.applicant_id != member.user_id:
            raise ParkingError("This application isn't yours.")
        if app.status != ApplicationStatus.APPROVED_AWAITING_PAYMENT:
            raise ParkingError("You can only pay for an APPROVED (AWAITING PAYMENT) application.")

        amount = self.fee_for(app)
        payment = Payment(self._repo.next_id("payments"), member.user_id,
                          PaymentCategory.PERMIT_FEE, app.application_id, amount)
        result = self._gateway.charge(amount, f"Permit fee {app.application_id}")
        self._repo.add("payments", payment)
        if not result.success:
            payment.fail()
            self._save(member, "PERMIT_PAYMENT_FAILED", payment.payment_id)
            raise ParkingError(f"Payment failed: {result.message} The application is still "
                               f"waiting for payment.")

        now = self._now()
        payment.complete(result.reference, now)
        app.mark_paid()
        permit = Permit.issue(self._repo.next_id("permits"), app, now)
        self._repo.add("permits", permit)
        self._notifier.send_email(
            member.email, "Your parking permit and receipt",
            f"Permit {permit.permit_id} is ACTIVE until {permit.expires_at:%d %b %Y}. "
            f"{payment.receipt_text()}", now)
        self._save(member, "PERMIT_PAYMENT", f"{payment.payment_id} -> {permit.permit_id}")
        return permit

    # ---------- permits ----------
    def permits_of(self, member: User) -> List[Permit]:
        return self._repo.find("permits", lambda p: p.holder_id == member.user_id)

    def permits_for_vehicle(self, vehicle_id: str) -> List[Permit]:
        return self._repo.find("permits", lambda p: p.vehicle_id == vehicle_id)

    def active_permit_for_vehicle(self, vehicle_id: str):
        now = self._now()
        valid = [p for p in self.permits_for_vehicle(vehicle_id) if p.is_valid(now)]
        return valid[0] if valid else None

    # ---------- FR5: daily check for reminders and expiry ----------
    def run_daily_check(self, actor: User = None) -> dict:
        """
        Plays the Scheduler (Timer) actor from UC5. Sends the reminder
        7 days before expiry and on the expiry day, and marks permits
        EXPIRED once 11:59 PM on the expiry date has passed.
        """
        if actor is not None:
            self._require_role(actor, SystemAdmin)
        now = self._now()
        summary = {"reminders": 0, "expired": 0}
        for permit in self._repo.all("permits"):
            if permit.status != PermitStatus.ACTIVE:
                continue
            holder = self._repo.get("users", permit.holder_id)
            days_left = permit.days_left(now)

            if days_left == config.REMINDER_DAYS_BEFORE_EXPIRY and not permit.reminder_already_sent("7_DAYS"):
                self._notifier.send_email(holder.email, "Your permit expires in 7 days",
                                          f"Permit {permit.permit_id} expires on "
                                          f"{permit.expires_at:%d %b %Y}.", now)
                permit.mark_reminder_sent("7_DAYS")
                summary["reminders"] += 1

            if days_left <= 0 and not permit.reminder_already_sent("EXPIRY_DAY"):
                self._notifier.send_email(holder.email, "Your permit expires today",
                                          f"Permit {permit.permit_id} expires today at 11:59 PM.", now)
                permit.mark_reminder_sent("EXPIRY_DAY")
                summary["reminders"] += 1

            if now >= permit.expires_at:
                permit.expire()
                summary["expired"] += 1
        self._save(actor, "DAILY_CHECK", f"{summary}")
        return summary
