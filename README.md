# Campus Parking Management System, Phase 3 prototype

SCS251 Fundamentals of Software Engineering, Team T15 (TA Dina Amr, Dr. Lamia Abo Zaid)

## Team T15

| Name | Student ID | Sections |
|---|---|---|
| Nour Ahmed Nabil | 20257005 | README + refined class diagram |
| Jomana Mohamed Mahmoud | 20255008 | Manual testing FR2 to FR5, FR10 |
| Alia Yehia Khalaf Ibrahim | 20255106 | Manual testing FR6 to FR8 |
| Mariam Mohamed Madian (Team Leader) | 20256031 | Generating the code, manual testing FR1, FR9, FR11, checking the pytest bonus runs, repo + final check |
| Ziad Mohamed Bakri | 20255060 | No Phase 3 contribution |


A console app in Python that implements the design from Phase 1 and Phase 2. It follows MVC, saves its data to a local JSON file, and has automated tests for all 11 acceptance tests from Section 10.

## How to run

You need Python 3.9 or newer.

```bash
python main.py
```

The first run creates `data/parking_data.json` with demo accounts and 3 parking zones. Delete that file any time you want to start fresh.

### Demo accounts (password for all: `pass123`)

| Role | Email | University ID |
|---|---|---|
| System Admin | sysadmin@cu.edu.eg | |
| Parking Admin | parkingadmin@cu.edu.eg | |
| Security Officer | security@cu.edu.eg | |
| Student | student@stud.cu.edu.eg | 20256031 |
| Faculty member | faculty@cu.edu.eg | F-100 |

New students and faculty can sign up from the start menu with any email ending in `.edu.eg`.

## How to run the tests

```bash
pip install pytest
pytest -v
```

`tests/test_acceptance.py` has 19 tests. Each one is named after the acceptance test it checks (AT1 to AT11), so every FR is covered, plus the account lockout rule (NFR2) and saving and reloading the JSON file.

## A full walkthrough to try

1. Log in as the student, register a vehicle (for example `ABC` / `1234`), then apply for a STUDENT permit.
2. Log in as the parking admin and approve it. The approval email is printed on screen.
3. Log in as the student again and pay the fee. The permit becomes ACTIVE for 150 days.
4. From the start menu open the gate simulator, pick Zone A, enter plate `ABC 1234`, driver ID `20256031`, 1 person. You get ALLOW and the zone loses one free space.
5. Try again with a different driver ID or 2 people to see DENY with its reason.
6. Log in as the security officer, issue a visitor pass, and record a violation on `ABC 1234`. The SMS is printed.
7. Log in as the student and pay the fine.
8. Log in as the system admin, move the demo clock forward about 143 days, and run the daily check to see the expiry reminder.

## Project structure

```
campus_parking/
  main.py                  starts the app
  app.py                   builds the app and seeds the demo data
  config.py                business rules and team-set values (fees, fines, limits)
  models/                  M: data classes and their own rules
    users.py               User, CampusMember, Student, FacultyMember, ParkingAdmin, SecurityOfficer, SystemAdmin
    vehicle.py             Vehicle
    permit.py              PermitApplication, Permit
    payment.py             Payment
    parking.py             ParkingZone, VisitorPass, GateEntryLog
    enforcement.py         Violation, Fine, FineSchedule
    enums.py               every status as an enum
  controllers/             C: business logic
    account_controller.py      login, sign up, FR1
    permit_controller.py       FR2, FR3, FR4, FR5, FR10
    parking_controller.py      FR6, FR7, FR8
    enforcement_controller.py  FR9, FR11
  views/                   V: console screens only, no rules
  services/                outside systems behind interfaces (clock, email/SMS, payment gateway, password hashing)
  repository/              data storage (in memory and JSON file)
  tests/                   pytest acceptance tests
  Class diagram refined/   refined design (open the .drawio in draw.io)
  Manual tests/            manual test log and screenshots for AT1 to AT11
```

## Where each FR is in the code

| FR | What | Code |
|---|---|---|
| FR1 | Vehicle registration | `AccountController.register_vehicle` |
| FR2 | Permit application | `PermitController.apply` |
| FR3 | Permit decision | `PermitController.approve`, `reject` |
| FR4 | Decision email | inside `approve` and `reject` |
| FR5 | Expiry and reminders | `PermitController.run_daily_check` |
| FR6 | Free spaces | `ParkingZone.update_free_spaces`, `ParkingController.gate_entry`, `vehicle_left` |
| FR7 | Visitor pass | `ParkingController.issue_visitor_pass` |
| FR8 | Gate entry | `ParkingController.gate_entry` |
| FR9 | Violation and fine | `EnforcementController.record_violation`, `Violation.create_fine` |
| FR10 | Permit payment | `PermitController.pay_permit_fee` |
| FR11 | Fine payment | `EnforcementController.pay_fine` |

## OOP principles

| Principle | Where |
|---|---|
| Encapsulation | Every model keeps its data in private attributes (`_name`) and exposes read-only properties. State only changes through methods with rules, for example `PermitApplication.approve()` refuses anything that isn't PENDING. |
| Inheritance | `User` is the parent of all 5 roles. `CampusMember` sits between `User` and `Student` / `FacultyMember`. Every view inherits `BaseView` and every controller inherits `BaseController`. |
| Polymorphism | `get_role()`, `get_permit_type()` and `university_id` give a different answer for each user type. The start menu uses `get_role()` to open the right screen, and the gate uses `university_id` without caring if it's a student or faculty member. |
| Abstraction | `User`, `CampusMember`, `BaseView`, `Repository`, `Notifier`, `PaymentGateway` and `Clock` are abstract classes that can't be created directly. |

## SOLID principles

| Principle | Where |
|---|---|
| Single responsibility | Each controller owns one area. `FineSchedule` only knows amounts. Views only print and read input. |
| Open/closed | Fees and fine amounts live in `config.py`. A new notifier, gateway or storage type is a new subclass, with no edits to the controllers. |
| Liskov substitution | A `Student` or `FacultyMember` works anywhere a `CampusMember` is expected. `InMemoryRepository` and `JsonRepository` are interchangeable. |
| Interface segregation | `Notifier`, `PaymentGateway`, `Clock` and `Repository` are small, separate interfaces. |
| Dependency inversion | Controllers receive their repository, clock, notifier and gateway from `app.py`. The tests pass in-memory versions of the same interfaces. |

## Values the team set (Phase 1, Section 5.3)

The scenario doesn't give fees or fine amounts, so we set them in `config.py`:

- Permit fee: 1500 EGP for students, 1000 EGP for faculty
- Fines: 500 EGP no valid permit, 300 EGP restricted zone, 250 EGP blocking another vehicle, 1000 EGP disabled space
- Max 2 vehicles per user, permit valid 150 days from payment, fine due in 14 days, visitor pass valid until 11:59 PM the same day

## Things the prototype simulates

These are external systems and out of scope (Phase 1, Section 2.2), so they are simulated:

- Email and SMS: printed on screen and kept in a list (`SimulatedNotifier`)
- Payment gateway: always succeeds in the app, and the tests also try a failed payment (`SimulatedGateway`)
- Gate hardware: the "Gate hardware simulator" menu sends what a camera would send
- University Accounts System: the sign-up screen
- Scheduler (UC5): the System Admin runs the daily check from the menu
- Password hashing uses PBKDF2 from Python's standard library. The SRS names Argon2id, which needs an extra package; only `services/security.py` would change.
- The app is a console program, so HTTPS/TLS and MFA from NFR2 don't apply to it. Role-based access, hashed passwords, the 5-attempt lockout and the audit log are implemented.
