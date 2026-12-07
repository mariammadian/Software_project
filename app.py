"""
Builds the whole application in one place (composition root).

This is the only file that picks the real classes: JSON storage, the
system clock, the simulated notifier and the simulated payment gateway.
Everything else only knows the interfaces, so the tests can build the
same app with in-memory parts instead.
"""
from controllers.account_controller import AccountController
from controllers.enforcement_controller import EnforcementController
from controllers.parking_controller import ParkingController
from controllers.permit_controller import PermitController
from models.parking import ParkingZone
from models.users import ParkingAdmin, SecurityOfficer, Student, FacultyMember, SystemAdmin
from repository.repository import Repository
from services.clock import Clock
from services.notifier import Notifier
from services.payment_gateway import PaymentGateway
from services.security import hash_password


class App:
    def __init__(self, repo: Repository, clock: Clock, notifier: Notifier, gateway: PaymentGateway):
        self.repo = repo
        self.clock = clock
        self.notifier = notifier
        self.gateway = gateway
        self.accounts = AccountController(repo, clock, notifier)
        self.permits = PermitController(repo, clock, notifier, gateway)
        self.parking = ParkingController(repo, clock, notifier)
        self.enforcement = EnforcementController(repo, clock, notifier, gateway)


def seed_demo_data(repo: Repository) -> None:
    """
    First run only: creates the staff accounts, 3 parking zones and 2 demo
    members, so the app can be tried straight away. Passwords are all 'pass123'.
    """
    if repo.all("users"):
        return
    pw = hash_password("pass123")

    def uid():
        return repo.next_id("users")

    repo.add("users", SystemAdmin(admin_id="SA-1", user_id=uid(), name="System Admin",
                                  email="sysadmin@cu.edu.eg", phone_number="01000000001",
                                  password_hash=pw))
    repo.add("users", ParkingAdmin(staff_id="PA-1", user_id=uid(), name="Parking Admin",
                                   email="parkingadmin@cu.edu.eg", phone_number="01000000002",
                                   password_hash=pw))
    repo.add("users", SecurityOfficer(security_id="SO-1", user_id=uid(), name="Security Officer",
                                      email="security@cu.edu.eg", phone_number="01000000003",
                                      password_hash=pw))
    repo.add("users", Student(student_id="20256031", user_id=uid(), name="Demo Student",
                              email="student@stud.cu.edu.eg", phone_number="01000000004",
                              password_hash=pw))
    repo.add("users", FacultyMember(staff_id="F-100", department="Computer Science", user_id=uid(),
                                    name="Demo Faculty", email="faculty@cu.edu.eg",
                                    phone_number="01000000005", password_hash=pw))

    for name, capacity in [("Zone A - Main Gate", 50), ("Zone B - Library", 30),
                           ("Zone C - Staff", 20)]:
        repo.add("zones", ParkingZone(repo.next_id("zones"), name, capacity))
    repo.save()
