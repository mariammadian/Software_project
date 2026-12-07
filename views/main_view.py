"""
Start screen, sign up, and the gate hardware simulator.

After login, the right menu is picked from the user's role (polymorphism:
get_role() answers differently for each User subclass).
"""
from controllers.base_controller import ParkingError
from models.enums import AccessDecision, Role
from views.console import ask, ask_int, choose, error, header, show_list, success
from views.member_view import MemberView
from views.staff_views import ParkingAdminView, SecurityOfficerView, SystemAdminView

VIEW_FOR_ROLE = {
    Role.STUDENT: MemberView,
    Role.FACULTY: MemberView,
    Role.PARKING_ADMIN: ParkingAdminView,
    Role.SECURITY_OFFICER: SecurityOfficerView,
    Role.SYSTEM_ADMIN: SystemAdminView,
}


class MainView:
    def __init__(self, app):
        self.app = app

    def run(self) -> None:
        while True:
            header(f"Campus Parking Management System   [{self.app.clock.now():%d %b %Y %I:%M %p}]")
            print("  1. Log in")
            print("  2. Sign up (Student or Faculty)")
            print("  3. Gate hardware simulator (FR6, FR8)")
            print("  4. Free spaces per zone (FR6)")
            print("  0. Exit")
            pick = ask("Choose")
            try:
                if pick == "1":
                    self.login()
                elif pick == "2":
                    self.sign_up()
                elif pick == "3":
                    GateSimulatorView(self.app).run()
                elif pick == "4":
                    show_list("Free spaces right now:", self.app.parking.zones())
                elif pick == "0":
                    print("Goodbye.")
                    return
                else:
                    error("Invalid choice.")
            except ParkingError as e:
                error(str(e))

    def login(self) -> None:
        user = self.app.accounts.login(ask("Email"), ask("Password"))
        success(f"Welcome, {user.name}.")
        VIEW_FOR_ROLE[user.get_role()](self.app, user).run()

    def sign_up(self) -> None:
        role = choose("I am a:", [Role.STUDENT, Role.FACULTY], lambda r: r.value.title())
        if role is None:
            return
        name = ask("Full name")
        email = ask("University email")
        phone = ask("Phone number")
        password = ask("Password (6+ characters)")
        uni_id = ask("Student ID" if role == Role.STUDENT else "Staff ID")
        department = ask("Department") if role == Role.FACULTY else ""
        user = self.app.accounts.sign_up_member(role, name, email, phone, password, uni_id, department)
        success(f"Account created for {user.describe()}. You can log in now.")


class GateSimulatorView:
    """Plays the external Automated Entry Gate System: sends what a gate camera would send."""

    def __init__(self, app):
        self.app = app

    def run(self) -> None:
        header("Gate hardware simulator")
        print("  1. A car arrives at the gate (entry)")
        print("  2. A car leaves a zone (exit)")
        print("  0. Back")
        pick = ask("Choose")
        if pick == "1":
            self.entry()
        elif pick == "2":
            self.exit()

    def _pick_zone(self):
        return choose("Which zone's gate?", self.app.parking.zones())

    def entry(self) -> None:
        zone = self._pick_zone()
        if zone is None:
            return
        plate = ask("Plate number (as the camera reads it)")
        picture = ask("Car picture file")
        driver_id = ask("Driver's ID (university ID on the card, or anything for a visitor)")
        people = ask_int("Number of people in the car", minimum=1)
        decision, reason, log = self.app.parking.gate_entry(plate, picture, driver_id, people, zone.zone_id)
        if decision == AccessDecision.ALLOW:
            success(f"ALLOW. Barrier opens. {self.app.parking.get_zone(zone.zone_id)}")
        else:
            error(f"DENY: {reason.value}")
        print(f"  Logged: {log}")

    def exit(self) -> None:
        zone = self._pick_zone()
        if zone is None:
            return
        zone = self.app.parking.vehicle_left(zone.zone_id)
        success(f"Exit recorded. {zone}")
