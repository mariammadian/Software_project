"""
AccountController: logging in, creating accounts, and FR1 (vehicle registration).
"""
from typing import List

import config
from controllers.base_controller import BaseController, ParkingError
from models.enums import Role
from models.users import (CampusMember, FacultyMember, ParkingAdmin, SecurityOfficer,
                          Student, SystemAdmin, User)
from models.vehicle import Vehicle, normalize_plate
from services.security import hash_password


class AccountController(BaseController):

    # ---------- login ----------
    def login(self, email: str, password: str) -> User:
        matches = self._repo.find("users", lambda u: u.email == email.lower().strip())
        if not matches:
            raise ParkingError("Wrong email or password.")
        user = matches[0]
        now = self._now()
        if user.is_locked(now):
            raise ParkingError(f"Account locked after {config.MAX_FAILED_LOGINS} failed logins. "
                               f"Try again after {user.locked_until:%I:%M %p}.")
        ok = user.login(email, password, now)
        self._repo.save()  # keep the failed-login count
        if not ok:
            if user.is_locked(now):
                raise ParkingError(f"Too many failed logins. Account locked for "
                                   f"{config.LOCKOUT_MINUTES} minutes.")
            raise ParkingError("Wrong email or password.")
        return user

    # ---------- accounts ----------
    def _check_new_account(self, name: str, email: str, password: str) -> None:
        if not name.strip() or not email.strip() or not password:
            raise ParkingError("Name, email and password are all required.")
        if len(password) < 6:
            raise ParkingError("Password must be at least 6 characters.")
        if self._repo.find("users", lambda u: u.email == email.lower().strip()):
            raise ParkingError("An account with this email already exists.")

    def sign_up_member(self, role: Role, name: str, email: str, phone: str, password: str,
                       university_id: str, department: str = "") -> CampusMember:
        """Stands in for the University Accounts System: creates a Student or Faculty account."""
        self._check_new_account(name, email, password)
        if not email.lower().strip().endswith(".edu.eg"):
            raise ParkingError("Please use your university email (ending in .edu.eg).")
        if not university_id.strip():
            raise ParkingError("University ID is required.")
        common = dict(user_id=self._repo.next_id("users"), name=name.strip(), email=email,
                      phone_number=phone.strip(), password_hash=hash_password(password))
        if role == Role.STUDENT:
            user = Student(student_id=university_id.strip(), **common)
        elif role == Role.FACULTY:
            user = FacultyMember(staff_id=university_id.strip(),
                                 department=department.strip() or "N/A", **common)
        else:
            raise ParkingError("Only Students and Faculty members can sign up.")
        self._repo.add("users", user)
        self._save(user, "SIGN_UP", f"{user.get_role().value} account {user.user_id}")
        return user

    def create_staff_account(self, admin: User, role: Role, name: str, email: str, phone: str,
                             password: str, staff_id: str) -> User:
        """System Admin creates Parking Admin and Security Officer accounts."""
        self._require_role(admin, SystemAdmin)
        self._check_new_account(name, email, password)
        common = dict(user_id=self._repo.next_id("users"), name=name.strip(), email=email,
                      phone_number=phone.strip(), password_hash=hash_password(password))
        if role == Role.PARKING_ADMIN:
            user = ParkingAdmin(staff_id=staff_id, **common)
        elif role == Role.SECURITY_OFFICER:
            user = SecurityOfficer(security_id=staff_id, **common)
        else:
            raise ParkingError("Staff accounts can only be Parking Admin or Security Officer.")
        self._repo.add("users", user)
        self._save(admin, "CREATE_STAFF", f"{role.value} account {user.user_id}")
        return user

    def all_users(self) -> List[User]:
        return self._repo.all("users")

    # ---------- FR1: vehicle registration ----------
    def register_vehicle(self, member: User, plate_letters: str, plate_number: str, model: str,
                         colour: str, plate_picture: str, car_picture: str) -> Vehicle:
        self._require_role(member, CampusMember)
        if not member.has_university_email():
            raise ParkingError("Only users with a university email can register a vehicle.")

        vehicle = Vehicle("", member.user_id, plate_letters, plate_number, model, colour,
                          plate_picture, car_picture, self._now())
        if not vehicle.has_all_fields():
            raise ParkingError("All fields are mandatory: plate letters, plate numbers, model, "
                               "colour, plate picture and car picture.")
        if not vehicle.is_valid_plate():
            raise ParkingError("The plate doesn't follow the Egyptian format "
                               "(1 to 3 letters and 1 to 4 numbers).")
        if self.find_vehicle_by_plate(vehicle.plate):
            raise ParkingError("This vehicle is already registered.")
        if len(self.vehicles_of(member)) >= config.MAX_VEHICLES_PER_USER:
            raise ParkingError(f"You reached the maximum of {config.MAX_VEHICLES_PER_USER} vehicles.")

        vehicle = Vehicle(self._repo.next_id("vehicles"), member.user_id, plate_letters,
                          plate_number, model, colour, plate_picture, car_picture, self._now())
        self._repo.add("vehicles", vehicle)
        self._notifier.send_email(member.email, "Vehicle registered",
                                  f"Your vehicle {vehicle.plate} was registered successfully.",
                                  self._now())
        self._save(member, "REGISTER_VEHICLE", f"{vehicle.vehicle_id} {vehicle.plate}")
        return vehicle

    def vehicles_of(self, member: User) -> List[Vehicle]:
        return self._repo.find("vehicles", lambda v: v.owner_id == member.user_id)

    def find_vehicle_by_plate(self, plate: str):
        key = normalize_plate(plate)
        found = self._repo.find("vehicles", lambda v: v.plate_key == key)
        return found[0] if found else None
