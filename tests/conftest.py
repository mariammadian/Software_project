"""
Shared test setup. Every test gets a fresh app with in-memory storage,
a clock the test controls, a notifier that records messages instead of
sending them, and a payment gateway that succeeds unless told to fail.
"""
from datetime import datetime

import pytest

from app import App, seed_demo_data
from repository.repository import InMemoryRepository
from services.clock import FixedClock
from services.notifier import SimulatedNotifier
from services.payment_gateway import SimulatedGateway

START = datetime(2026, 12, 10, 10, 0, 0)  # a Thursday morning


@pytest.fixture
def app():
    repo = InMemoryRepository()
    seed_demo_data(repo)
    return App(repo, FixedClock(START), SimulatedNotifier(echo=False), SimulatedGateway())


def _login(app, email):
    return app.accounts.login(email, "pass123")


@pytest.fixture
def student(app):
    return _login(app, "student@stud.cu.edu.eg")


@pytest.fixture
def faculty(app):
    return _login(app, "faculty@cu.edu.eg")


@pytest.fixture
def parking_admin(app):
    return _login(app, "parkingadmin@cu.edu.eg")


@pytest.fixture
def officer(app):
    return _login(app, "security@cu.edu.eg")


@pytest.fixture
def sys_admin(app):
    return _login(app, "sysadmin@cu.edu.eg")


@pytest.fixture
def vehicle(app, student):
    """AT1 output, reused by later tests."""
    return app.accounts.register_vehicle(student, "ABC", "1234", "Kia Cerato", "White",
                                         "plate.jpg", "car.jpg")


@pytest.fixture
def approved_app(app, student, parking_admin, vehicle):
    """An application that reached APPROVED (AWAITING PAYMENT)."""
    from models.enums import PermitType
    application = app.permits.apply(student, vehicle.vehicle_id, PermitType.STUDENT)
    app.permits.approve(parking_admin, application.application_id)
    return application


@pytest.fixture
def active_permit(app, student, approved_app):
    return app.permits.pay_permit_fee(student, approved_app.application_id)
