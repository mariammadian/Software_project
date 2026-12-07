"""Screens for the Parking Admin (FR3), Security Officer (FR7, FR9) and System Admin."""
from datetime import timedelta

from models.enums import Role
from views.console import BaseView, ask, ask_int, choose, show_list, success


class ParkingAdminView(BaseView):
    def title(self):
        return "Parking Admin menu"

    def options(self):
        return [
            ("Review pending applications (FR3)", self.review),
            ("All applications", self.all_applications),
        ]

    def review(self):
        pending = self.app.permits.pending_applications()
        app = choose("PENDING applications:", pending, self._describe)
        if app is None:
            return
        decision = ask("Approve or reject? (a/r)").lower()
        if decision == "a":
            self.app.permits.approve(self.user, app.application_id)
            success(f"{app.application_id} is APPROVED (AWAITING PAYMENT). The applicant was emailed.")
        elif decision == "r":
            reason = ask("Reason for rejection")
            self.app.permits.reject(self.user, app.application_id, reason)
            success(f"{app.application_id} is REJECTED. The applicant was emailed the reason.")

    def _describe(self, app):
        applicant = self.app.repo.get("users", app.applicant_id)
        vehicle = self.app.repo.get("vehicles", app.vehicle_id)
        return f"{app} | {applicant.describe()} | {vehicle}"

    def all_applications(self):
        show_list("All applications:", self.app.repo.all("applications"))


class SecurityOfficerView(BaseView):
    def title(self):
        return "Security Officer menu"

    def options(self):
        return [
            ("Issue a visitor pass (FR7)", self.issue_pass),
            ("Record a violation (FR9)", self.record_violation),
            ("Visitor passes", self.passes),
            ("Gate entry log (FR8)", self.gate_log),
            ("All fines", self.fines),
        ]

    def issue_pass(self):
        name = ask("Visitor name")
        plate = ask("Plate number")
        zone = choose("Pick the zone:", self.app.parking.zones())
        if zone is None:
            return
        p = self.app.parking.issue_visitor_pass(self.user, name, plate, zone.zone_id)
        success(f"Visitor pass issued: {p}")

    def record_violation(self):
        plate = ask("Plate number")
        vtype = choose("Violation type:", self.app.enforcement.violation_types(),
                       lambda t: f"{t} ({self.app.repo.fine_schedule().amount_for(t):.2f} EGP)")
        if vtype is None:
            return
        _, fine = self.app.enforcement.record_violation(self.user, plate, vtype)
        if fine.payer_id:
            success(f"Fine created: {fine}. The owner got an SMS.")
        else:
            success(f"Fine created: {fine}. This plate isn't registered, so no SMS was sent.")

    def passes(self):
        self.app.parking.expire_visitor_passes()
        show_list("Visitor passes:", self.app.parking.visitor_passes())

    def gate_log(self):
        show_list("Gate entry log:", self.app.parking.gate_logs())

    def fines(self):
        show_list("All fines:", self.app.enforcement.all_fines())


class SystemAdminView(BaseView):
    def title(self):
        return "System Admin menu"

    def options(self):
        return [
            ("Add or edit a parking zone", self.configure_zone),
            ("Create a staff account", self.create_staff),
            ("List users", self.list_users),
            ("Run the daily check now (FR5 reminders and expiry)", self.daily_check),
            ("Move the demo clock forward (for testing)", self.move_clock),
            ("Audit log (NFR2)", self.audit_log),
        ]

    def configure_zone(self):
        zones = self.app.parking.zones()
        show_list("Current zones:", zones)
        zone_id = ask("Zone ID to edit (leave empty to add a new zone)") or None
        name = ask("Zone name")
        capacity = ask_int("Total capacity", minimum=1)
        zone = self.app.parking.configure_zone(self.user, name, capacity, zone_id)
        success(f"Saved: {zone}")

    def create_staff(self):
        role = choose("Role:", [Role.PARKING_ADMIN, Role.SECURITY_OFFICER], lambda r: r.value)
        if role is None:
            return
        user = self.app.accounts.create_staff_account(
            self.user, role, ask("Name"), ask("Email"), ask("Phone"), ask("Password"), ask("Staff ID"))
        success(f"Account created: {user.describe()}")

    def list_users(self):
        show_list("Users:", [u.describe() for u in self.app.accounts.all_users()])

    def daily_check(self):
        result = self.app.permits.run_daily_check(self.user)
        expired_passes = self.app.parking.expire_visitor_passes()
        success(f"{result['reminders']} reminder(s) sent, {result['expired']} permit(s) expired, "
                f"{expired_passes} visitor pass(es) expired.")

    def move_clock(self):
        clock = self.app.clock
        if not hasattr(clock, "advance"):
            print("  This clock can't be moved.")
            return
        days = ask_int("Move forward how many days", minimum=0)
        hours = ask_int("And how many hours", minimum=0)
        clock.advance(timedelta(days=days, hours=hours))
        success(f"Demo time is now {clock.now():%d %b %Y %I:%M %p}")

    def audit_log(self):
        entries = self.app.repo.audit_log()[-30:]
        show_list("Last 30 audit entries:",
                  [f"{e['when']} | {e['actor']} | {e['action']} | {e['details']}" for e in entries])
