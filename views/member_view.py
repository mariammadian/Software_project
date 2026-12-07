"""Screens for a Student or Faculty member (FR1, FR2, FR6, FR10, FR11)."""
from models.enums import ApplicationStatus, FineStatus, PermitType
from views.console import BaseView, ask, choose, show_list, success


class MemberView(BaseView):
    def title(self):
        return f"{self.user.get_role().value.title()} menu"

    def options(self):
        return [
            ("Register a vehicle (FR1)", self.register_vehicle),
            ("My vehicles", self.my_vehicles),
            ("Apply for a permit (FR2)", self.apply_permit),
            ("My applications and permits", self.my_permits),
            ("Pay permit fee (FR10)", self.pay_permit),
            ("Free spaces per zone (FR6)", self.free_spaces),
            ("My fines (FR11)", self.my_fines),
            ("Pay a fine (FR11)", self.pay_fine),
        ]

    def register_vehicle(self):
        print("\nEnter the vehicle details. All fields are required.")
        letters = ask("Plate letters (e.g. ABC or أ ب ج)")
        numbers = ask("Plate numbers (e.g. 1234)")
        model = ask("Car model")
        colour = ask("Colour")
        plate_pic = ask("Plate picture file (e.g. plate.jpg)")
        car_pic = ask("Car picture file (e.g. car.jpg)")
        vehicle = self.app.accounts.register_vehicle(self.user, letters, numbers, model, colour,
                                                     plate_pic, car_pic)
        success(f"Vehicle registered: {vehicle}")

    def my_vehicles(self):
        show_list("Your vehicles:", self.app.accounts.vehicles_of(self.user))

    def apply_permit(self):
        vehicles = self.app.accounts.vehicles_of(self.user)
        if not vehicles:
            print("\n  You have no vehicles yet. Please register a vehicle first.")
            return
        vehicle = choose("Pick a vehicle:", vehicles)
        if vehicle is None:
            return
        permit_type = choose("Pick the permit type:", list(PermitType), lambda t: t.value)
        if permit_type is None:
            return
        app = self.app.permits.apply(self.user, vehicle.vehicle_id, permit_type)
        success(f"Application saved: {app}")

    def my_permits(self):
        show_list("Your applications:", self.app.permits.applications_of(self.user))
        show_list("Your permits:", self.app.permits.permits_of(self.user))

    def pay_permit(self):
        waiting = [a for a in self.app.permits.applications_of(self.user)
                   if a.status == ApplicationStatus.APPROVED_AWAITING_PAYMENT]
        app = choose("Approved applications waiting for payment:", waiting,
                     lambda a: f"{a} - fee {self.app.permits.fee_for(a):.2f} EGP")
        if app is None:
            return
        fee = self.app.permits.fee_for(app)
        if ask(f"Pay {fee:.2f} EGP now? (y/n)").lower() != "y":
            return
        permit = self.app.permits.pay_permit_fee(self.user, app.application_id)
        success(f"Payment done. Your permit: {permit}")

    def free_spaces(self):
        show_list("Free spaces right now:", self.app.parking.zones())

    def my_fines(self):
        fines = self.app.enforcement.fines_of(self.user)
        print("\nYour fines:")
        if not fines:
            print("  (none)")
        for f in fines:
            v = self.app.enforcement.violation_for(f)
            print(f"  {f} - {v.violation_type} on {v.violation_time:%d %b %Y %I:%M %p}")

    def pay_fine(self):
        unpaid = [f for f in self.app.enforcement.fines_of(self.user) if f.status == FineStatus.UNPAID]
        fine = choose("Unpaid fines:", unpaid)
        if fine is None:
            return
        if ask(f"Pay {fine.amount:.2f} EGP now? (y/n)").lower() != "y":
            return
        self.app.enforcement.pay_fine(self.user, fine.fine_id)
        success("Fine paid. Status is now PAID.")
