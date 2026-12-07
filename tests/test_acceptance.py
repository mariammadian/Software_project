"""
Automated acceptance tests (Phase 3 bonus).

Each test matches one acceptance test from Phase 2, Section 10
(AT1 to AT11), so every functional requirement FR1 to FR11 is covered.
Run with:  pytest -v
"""
from datetime import timedelta

import pytest

from controllers.base_controller import ParkingError
from models.enums import (AccessDecision, ApplicationStatus, DenyReason, FineStatus,
                          PassStatus, PermitStatus, PermitType)
from tests.conftest import START


def emails_to(app, address):
    return [n for n in app.notifier.outbox if n.channel == "EMAIL" and n.to == address]


# ---------------------------------------------------------------- AT1 / FR1
def test_AT1_register_vehicle_with_valid_data(app, student):
    v = app.accounts.register_vehicle(student, "ABC", "1234", "Kia Cerato", "White",
                                      "plate.jpg", "car.jpg")
    assert v in app.accounts.vehicles_of(student)          # shows in the user's list
    assert emails_to(app, student.email)                    # confirmation sent


def test_AT1_rejects_missing_fields_wrong_format_duplicates_and_third_vehicle(app, student):
    with pytest.raises(ParkingError, match="mandatory"):
        app.accounts.register_vehicle(student, "ABC", "1234", "Kia", "White", "plate.jpg", "")
    with pytest.raises(ParkingError, match="Egyptian format"):
        app.accounts.register_vehicle(student, "ABCD", "12345", "Kia", "White", "p.jpg", "c.jpg")
    app.accounts.register_vehicle(student, "ABC", "1234", "Kia", "White", "p.jpg", "c.jpg")
    with pytest.raises(ParkingError, match="already registered"):
        app.accounts.register_vehicle(student, "abc", "1234", "Kia", "White", "p.jpg", "c.jpg")
    app.accounts.register_vehicle(student, "XY", "77", "Fiat", "Red", "p.jpg", "c.jpg")
    with pytest.raises(ParkingError, match="maximum of 2"):
        app.accounts.register_vehicle(student, "QW", "88", "BMW", "Black", "p.jpg", "c.jpg")


# ---------------------------------------------------------------- AT2 / FR2
def test_AT2_apply_for_permit_saves_pending(app, student, vehicle):
    application = app.permits.apply(student, vehicle.vehicle_id, PermitType.STUDENT)
    assert application.status == ApplicationStatus.PENDING
    assert application.vehicle_id == vehicle.vehicle_id


def test_AT2_only_one_open_application_per_vehicle(app, student, vehicle):
    app.permits.apply(student, vehicle.vehicle_id, PermitType.STUDENT)
    with pytest.raises(ParkingError, match="open application"):
        app.permits.apply(student, vehicle.vehicle_id, PermitType.STUDENT)


def test_AT2_student_cannot_pick_faculty_permit(app, student, vehicle):
    with pytest.raises(ParkingError):
        app.permits.apply(student, vehicle.vehicle_id, PermitType.FACULTY)


# ---------------------------------------------------------------- AT3 / FR3
def test_AT3_parking_admin_approves_application(app, student, parking_admin, vehicle):
    application = app.permits.apply(student, vehicle.vehicle_id, PermitType.STUDENT)
    app.permits.approve(parking_admin, application.application_id)
    assert application.status == ApplicationStatus.APPROVED_AWAITING_PAYMENT


def test_AT3_reject_needs_a_reason_and_only_admin_can_decide(app, student, parking_admin, vehicle):
    application = app.permits.apply(student, vehicle.vehicle_id, PermitType.STUDENT)
    with pytest.raises(ParkingError):
        app.permits.approve(student, application.application_id)    # RBAC
    with pytest.raises(ParkingError, match="reason"):
        app.permits.reject(parking_admin, application.application_id, "  ")
    app.permits.reject(parking_admin, application.application_id, "Plate picture is blurry")
    assert application.status == ApplicationStatus.REJECTED


# ---------------------------------------------------------------- AT4 / FR4
def test_AT4_applicant_gets_decision_email_within_5_minutes(app, student, parking_admin, vehicle):
    application = app.permits.apply(student, vehicle.vehicle_id, PermitType.STUDENT)
    app.permits.approve(parking_admin, application.application_id)
    mail = [n for n in emails_to(app, student.email) if "approved" in n.subject.lower()]
    assert mail
    assert mail[-1].sent_at - app.clock.now() <= timedelta(minutes=5)


# ---------------------------------------------------------------- AT5 / FR5
def test_AT5_reminders_and_expiry(app, student, active_permit):
    expiry_day = active_permit.expires_at

    # 7 days before expiry -> reminder email
    app.clock.set(expiry_day.replace(hour=9, minute=0) - timedelta(days=7))
    app.permits.run_daily_check()
    assert any("7 days" in n.subject for n in emails_to(app, student.email))
    assert active_permit.status == PermitStatus.ACTIVE

    # on the expiry day -> second reminder, still ACTIVE before 11:59 PM
    app.clock.set(expiry_day.replace(hour=9, minute=0))
    app.permits.run_daily_check()
    assert any("expires today" in n.subject for n in emails_to(app, student.email))
    assert active_permit.status == PermitStatus.ACTIVE

    # at 11:59 PM on the expiry date -> EXPIRED
    app.clock.set(expiry_day)
    app.permits.run_daily_check()
    assert active_permit.status == PermitStatus.EXPIRED


# ---------------------------------------------------------------- AT6 / FR6
def test_AT6_free_spaces_update_on_entry_and_exit(app, student, active_permit):
    zone = app.parking.get_zone("Z001")
    n = zone.free_spaces
    decision, _, _ = app.parking.gate_entry("ABC 1234", "car.jpg", student.university_id, 1, "Z001")
    assert decision == AccessDecision.ALLOW
    assert app.parking.get_zone("Z001").free_spaces == n - 1
    app.parking.vehicle_left("Z001")
    assert app.parking.get_zone("Z001").free_spaces == n


# ---------------------------------------------------------------- AT7 / FR7
def test_AT7_visitor_pass_valid_until_1159_pm_same_day(app, officer):
    p = app.parking.issue_visitor_pass(officer, "Dr. Guest", "XYZ 55", "Z002")
    assert p.is_valid(app.clock.now())
    assert p.expires_at == START.replace(hour=23, minute=59, second=0)

    app.clock.set(START.replace(hour=23, minute=59))
    app.parking.expire_visitor_passes()
    assert p.status == PassStatus.EXPIRED


# ---------------------------------------------------------------- AT8 / FR8
def test_AT8_gate_allows_active_permit_and_logs_attempt(app, student, active_permit):
    decision, reason, log = app.parking.gate_entry("ABC1234", "car.jpg", student.university_id, 1, "Z001")
    assert decision == AccessDecision.ALLOW and reason is None
    assert log in app.parking.gate_logs()
    assert log.plate_number == "ABC1234" and log.person == student.name
    assert log.timestamp == app.clock.now()


def test_AT8_gate_deny_reasons(app, student, officer, active_permit):
    p = app.parking
    assert p.gate_entry("ABC 1234", "c.jpg", "SOMEONE-ELSE", 1, "Z001")[1] == DenyReason.DRIVER_MISMATCH
    assert p.gate_entry("ABC 1234", "c.jpg", student.university_id, 2, "Z001")[1] == DenyReason.EXTRA_PASSENGERS
    assert p.gate_entry("NOPE 1", "c.jpg", "X", 1, "Z001")[1] == DenyReason.NO_VALID_PERMIT_OR_PASS

    p.issue_visitor_pass(officer, "Guest", "VIS 9", "Z001")
    assert p.gate_entry("VIS 9", "c.jpg", "X", 3, "Z001")[0] == AccessDecision.ALLOW
    app.clock.advance(timedelta(days=1))
    assert p.gate_entry("VIS 9", "c.jpg", "X", 1, "Z001")[1] == DenyReason.VISITOR_PASS_EXPIRED

    app.clock.set(active_permit.expires_at + timedelta(minutes=1))
    assert p.gate_entry("ABC 1234", "c.jpg", student.university_id, 1, "Z001")[1] == DenyReason.PERMIT_EXPIRED


# ---------------------------------------------------------------- AT9 / FR9
def test_AT9_recording_violation_creates_fine_and_sms(app, student, officer, vehicle):
    _, fine = app.enforcement.record_violation(officer, "ABC 1234", "Parking without a valid permit")
    assert fine.status == FineStatus.UNPAID
    assert fine.amount == app.repo.fine_schedule().amount_for("Parking without a valid permit")
    assert fine.due_date == app.clock.now() + timedelta(days=14)
    sms = [n for n in app.notifier.outbox if n.channel == "SMS" and n.to == student.phone_number]
    assert sms and "Parking without a valid permit" in sms[-1].body


# ---------------------------------------------------------------- AT10 / FR10
def test_AT10_pay_permit_fee_issues_active_permit(app, student, approved_app):
    assert app.permits.fee_for(approved_app) == 1500.0
    permit = app.permits.pay_permit_fee(student, approved_app.application_id)
    assert permit.status == PermitStatus.ACTIVE
    assert permit.expires_at.date() == (app.clock.now() + timedelta(days=150)).date()
    ids = [p.permit_id for p in app.repo.all("permits")]
    assert len(ids) == len(set(ids))                          # unique ID
    assert any("receipt" in n.subject.lower() for n in emails_to(app, student.email))


def test_AT10_failed_payment_keeps_application_waiting(app, student, approved_app):
    app.gateway.should_succeed = False
    with pytest.raises(ParkingError, match="Payment failed"):
        app.permits.pay_permit_fee(student, approved_app.application_id)
    assert approved_app.status == ApplicationStatus.APPROVED_AWAITING_PAYMENT
    assert app.permits.permits_of(student) == []


# ---------------------------------------------------------------- AT11 / FR11
def test_AT11_view_and_pay_fine(app, student, officer, vehicle):
    _, fine = app.enforcement.record_violation(officer, "ABC 1234", "Blocking another vehicle")
    assert fine in app.enforcement.fines_of(student)
    app.enforcement.pay_fine(student, fine.fine_id)
    assert fine.status == FineStatus.PAID
    assert any("receipt" in n.subject.lower() for n in emails_to(app, student.email))
    with pytest.raises(ParkingError, match="already PAID"):
        app.enforcement.pay_fine(student, fine.fine_id)


# ---------------------------------------------------------------- NFR2 / data
def test_NFR2_account_locks_after_5_failed_logins(app):
    for _ in range(5):
        with pytest.raises(ParkingError):
            app.accounts.login("student@stud.cu.edu.eg", "wrong")
    with pytest.raises(ParkingError, match="locked"):
        app.accounts.login("student@stud.cu.edu.eg", "pass123")
    app.clock.advance(timedelta(minutes=16))
    assert app.accounts.login("student@stud.cu.edu.eg", "pass123")


def test_json_repository_keeps_data_after_restart(tmp_path, student):
    from models.enums import Role
    from repository.repository import JsonRepository
    from app import seed_demo_data
    path = tmp_path / "data.json"
    repo = JsonRepository(str(path))
    seed_demo_data(repo)
    reopened = JsonRepository(str(path))
    assert len(reopened.all("users")) == len(repo.all("users"))
    assert {u.get_role() for u in reopened.all("users")} == set(Role)
