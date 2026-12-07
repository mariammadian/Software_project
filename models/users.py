"""
User hierarchy from the class diagram (Section 11):

    User (abstract)
     |-- CampusMember (abstract)
     |     |-- Student
     |     |-- FacultyMember
     |-- ParkingAdmin
     |-- SecurityOfficer
     |-- SystemAdmin

Abstraction: User and CampusMember can't be created directly.
Inheritance: every role reuses User's login and contact data.
Polymorphism: get_role() and get_permit_type() give a different
answer for each subclass, and the menus use that to pick the screen.
Encapsulation: all attributes are private (_name) with read-only
properties, and the password hash is never exposed.
"""
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Optional

import config
from models.base import dt_to_str, str_to_dt
from models.enums import PermitType, Role
from services.security import verify_password


class User(ABC):
    def __init__(self, user_id: str, name: str, email: str, phone_number: str,
                 password_hash: str, failed_logins: int = 0,
                 locked_until: Optional[datetime] = None):
        self._user_id = user_id
        self._name = name
        self._email = email.lower().strip()
        self._phone_number = phone_number
        self._password_hash = password_hash
        self._failed_logins = failed_logins
        self._locked_until = locked_until

    # ---- read-only properties (encapsulation) ----
    @property
    def user_id(self) -> str:
        return self._user_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def email(self) -> str:
        return self._email

    @property
    def phone_number(self) -> str:
        return self._phone_number

    @property
    def locked_until(self) -> Optional[datetime]:
        return self._locked_until

    # ---- behaviour ----
    def is_locked(self, now: datetime) -> bool:
        return self._locked_until is not None and now < self._locked_until

    def login(self, email: str, password: str, now: datetime) -> bool:
        """Checks the password and applies the NFR2 lockout rule."""
        if self.is_locked(now):
            return False
        if email.lower().strip() == self._email and verify_password(password, self._password_hash):
            self._failed_logins = 0
            self._locked_until = None
            return True
        self._failed_logins += 1
        if self._failed_logins >= config.MAX_FAILED_LOGINS:
            self._locked_until = now + timedelta(minutes=config.LOCKOUT_MINUTES)
            self._failed_logins = 0
        return False

    @abstractmethod
    def get_role(self) -> Role:
        """Each subclass says which role it is (polymorphism, used for RBAC)."""

    def describe(self) -> str:
        return f"{self._name} ({self.get_role().value}) - {self._email}"

    # ---- saving ----
    def to_dict(self) -> dict:
        return {
            "role": self.get_role().value,
            "user_id": self._user_id,
            "name": self._name,
            "email": self._email,
            "phone_number": self._phone_number,
            "password_hash": self._password_hash,
            "failed_logins": self._failed_logins,
            "locked_until": dt_to_str(self._locked_until),
        }

    @staticmethod
    def _base_args(d: dict) -> dict:
        return dict(user_id=d["user_id"], name=d["name"], email=d["email"],
                    phone_number=d["phone_number"], password_hash=d["password_hash"],
                    failed_logins=d.get("failed_logins", 0),
                    locked_until=str_to_dt(d.get("locked_until")))

    @staticmethod
    def from_dict(d: dict) -> "User":
        """Rebuilds the right subclass from the saved role (factory)."""
        role = Role(d["role"])
        base = User._base_args(d)
        if role == Role.STUDENT:
            return Student(student_id=d["student_id"], **base)
        if role == Role.FACULTY:
            return FacultyMember(staff_id=d["staff_id"], department=d["department"], **base)
        if role == Role.PARKING_ADMIN:
            return ParkingAdmin(staff_id=d["staff_id"], **base)
        if role == Role.SECURITY_OFFICER:
            return SecurityOfficer(security_id=d["security_id"], **base)
        if role == Role.SYSTEM_ADMIN:
            return SystemAdmin(admin_id=d["admin_id"], **base)
        raise ValueError(f"Unknown role {role}")


class CampusMember(User, ABC):
    """A Student or Faculty member: the people who register vehicles and hold permits."""

    @abstractmethod
    def get_permit_type(self) -> PermitType:
        """The permit type this member is allowed to apply for."""

    @property
    @abstractmethod
    def university_id(self) -> str:
        """The ID on the member's university card. The gate compares it with the driver's ID (FR8)."""

    def has_university_email(self) -> bool:
        return self._email.endswith(".edu.eg")


class Student(CampusMember):
    def __init__(self, student_id: str, **kwargs):
        super().__init__(**kwargs)
        self._student_id = student_id

    @property
    def student_id(self) -> str:
        return self._student_id

    @property
    def university_id(self) -> str:
        return self._student_id

    def get_role(self) -> Role:
        return Role.STUDENT

    def get_permit_type(self) -> PermitType:
        return PermitType.STUDENT

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["student_id"] = self._student_id
        return d


class FacultyMember(CampusMember):
    def __init__(self, staff_id: str, department: str, **kwargs):
        super().__init__(**kwargs)
        self._staff_id = staff_id
        self._department = department

    @property
    def staff_id(self) -> str:
        return self._staff_id

    @property
    def department(self) -> str:
        return self._department

    @property
    def university_id(self) -> str:
        return self._staff_id

    def get_role(self) -> Role:
        return Role.FACULTY

    def get_permit_type(self) -> PermitType:
        return PermitType.FACULTY

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["staff_id"] = self._staff_id
        d["department"] = self._department
        return d


class ParkingAdmin(User):
    def __init__(self, staff_id: str, **kwargs):
        super().__init__(**kwargs)
        self._staff_id = staff_id

    def get_role(self) -> Role:
        return Role.PARKING_ADMIN

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["staff_id"] = self._staff_id
        return d


class SecurityOfficer(User):
    def __init__(self, security_id: str, **kwargs):
        super().__init__(**kwargs)
        self._security_id = security_id

    def get_role(self) -> Role:
        return Role.SECURITY_OFFICER

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["security_id"] = self._security_id
        return d


class SystemAdmin(User):
    def __init__(self, admin_id: str, **kwargs):
        super().__init__(**kwargs)
        self._admin_id = admin_id

    def get_role(self) -> Role:
        return Role.SYSTEM_ADMIN

    def to_dict(self) -> dict:
        d = super().to_dict()
        d["admin_id"] = self._admin_id
        return d
